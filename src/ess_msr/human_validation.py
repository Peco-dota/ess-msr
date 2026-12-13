"""Blind validation sheets (see `validation/CODEBOOK.md`): two model annotators label every row, a person checks a sample.

Annotator sheets hide what our pipeline decided; the answers are in `*_key.csv`, joined on `row_id` when scoring.
PRs from earlier samples, including round 1 (`validation/round1/`, which the current checkers were fixed from),
are left out, so this sample is held out.
Existing files are never overwritten, so filled-in labels are safe.

    uv run python -m ess_msr.human_validation
"""

import pandas as pd

from ess_msr.data import ROOT
from ess_msr.p2_prs import listing, load_p2_labeled
from ess_msr.rules import load_labeled, rule_units

OUT = ROOT / "validation"
SEED = 3  # round 1 used 2
ROUND1 = OUT / "round1"
TOOLS = ["Claude_Code", "Copilot", "Cursor", "Devin", "OpenAI_Codex"]
PER_TOOL, HUMANS = 20, 30
CHECKER_CELLS = {  # rule -> PRs per label, per period
    "required_tests": {"violated": 15, "complied": 10, "not_applicable": 10},
    "changelog": {"violated": 15, "complied": 10, "not_applicable": 10},
    "commit_format": {"violated": 15, "complied": 10},
}
MAX_FILES = 60


def used_before():
    """(url, rule) pairs already in the earlier, tuning samples."""
    pairs = set()
    for name in ["validation_sample", "validation_sample_v2", "validation_sample_p2", "package_manager_violations"]:
        old = pd.read_csv(OUT / f"{name}.csv")
        url = old.get("pr_url", old.get("html_url"))
        rule = old["rule"] if "rule" in old else ["package_manager"] * len(old)
        pairs |= set(zip(url, rule))
    round1 = pd.read_csv(ROUND1 / "checker_A.csv")
    return pairs | set(zip(round1.html_url, round1.rule))


def detection_sheet():
    prs = listing()
    prs = prs[(prs.window == "jan_jun") & ~prs.html_url.isin(pd.read_csv(ROUND1 / "detection_A.csv").html_url)]
    sample = pd.concat(
        [prs[prs.agent == tool].sample(PER_TOOL, random_state=SEED) for tool in TOOLS]
        + [prs[prs.agent.isna() & ~prs.user.str.endswith("[bot]")].sample(HUMANS, random_state=SEED)]
    ).sample(frac=1, random_state=SEED)
    sample["row_id"] = [f"d{i:03d}" for i in range(len(sample))]
    sample["agent"] = sample.agent.fillna("human")
    key = sample[["row_id", "agent", "user", "branch"]]
    sheet = sample[["row_id", "html_url", "repo", "title"]].assign(hand_label="", note="")
    return sheet, key


def checker_sheet():
    _, p1 = load_labeled()
    _, p2 = load_p2_labeled()
    p1 = p1.assign(period="P1")
    p2 = p2.assign(period="P2")
    rows = pd.concat([p1, p2], ignore_index=True)
    done = used_before()
    rows = rows[[(url, rule) not in done for url, rule in zip(rows.html_url, rows.rules)]]
    rows = rows[~rows.html_url.isin(pd.read_csv(ROUND1 / "checker_A.csv").html_url)]  # whole round-1 PRs, any rule

    picked = []
    for period in ["P1", "P2"]:
        for rule, cells in CHECKER_CELLS.items():
            for lab, n in cells.items():
                cell = rows[(rows.period == period) & (rows.rules == rule) & (rows.label == lab)]
                picked.append(cell.sample(min(n, len(cell)), random_state=SEED))
    sample = pd.concat(picked).sample(frac=1, random_state=SEED)
    sample["row_id"] = [f"c{i:03d}" for i in range(len(sample))]

    def files(changed):
        changed = sorted(changed)
        more = f"\n… +{len(changed) - MAX_FILES} more (see PR)" if len(changed) > MAX_FILES else ""
        return "\n".join(changed[:MAX_FILES]) + more

    sheet = pd.DataFrame({
        "row_id": sample.row_id,
        "period": sample.period,
        "rule": sample.rules,
        "html_url": sample.html_url,
        "title": sample.title,
        "rule_sentences": [" ||| ".join(rule_units(tuple(h), r)) for h, r in zip(sample.context_hashes, sample.rules)],
        "commit_messages": ["\n".join(m[:20]) for m in sample.commit_messages],
        "changed_files": [files(c) for c in sample.changed_files],
        "rule_ok": "", "hand_label": "", "note": "",
    })
    key = sample[["row_id", "period", "rules", "label", "agent"]].rename(columns={"rules": "rule"})
    return sheet, key


def write(name, sheet, key):
    paths = [OUT / f"{name}_{s}.csv" for s in ["A", "B", "key"]]
    if any(p.exists() for p in paths):
        print("kept existing", name, "sheets")
        return
    sheet.to_csv(paths[0], index=False)
    sheet.to_csv(paths[1], index=False)
    (OUT / "blank").mkdir(exist_ok=True)
    sheet.to_csv(OUT / "blank" / f"{name}.csv", index=False)  # pristine copy: the human sheet is built from it  # B gets every row: annotators are models, extra rows cost nothing
    key.to_csv(paths[2], index=False)
    print(f"wrote {name}: A {len(sheet)} rows, B the same")


# ---------------------------------------------------------------------------------------------------------------------
# Scoring. Two model annotators (A, B) label every row. Truth = their label where they agree; where they disagree, and on a
# random spot-check of agreed rows, a person labels blind in `<name>_human.csv`, and that label wins.
#
#     uv run python -m ess_msr.human_validation check       # checklist for every filled sheet, changes nothing
#     uv run python -m ess_msr.human_validation score       # scores + writes the human sheets once
SPOT_CHECK = {"checker": 20, "detection": 10}
ALLOWED = {
    "checker": {"complied", "violated", "not_applicable", "unclear"},  # after checker_label: rule_ok = no -> not_applicable
    "detection": set(TOOLS) | {"human", "other_agent", "unclear"},
}


def checker_label(sheet):
    """One label per row: `not_applicable` when the sentence is not a rule for this PR (`rule_ok` = no)."""
    rule_ok = sheet.rule_ok.str.strip().str.lower()
    return sheet.hand_label.str.strip().str.lower().where(rule_ok == "yes", "not_applicable").where(rule_ok.notna())


def detection_label(sheet):
    return sheet.hand_label.str.strip()


LABEL_OF = {"checker": checker_label, "detection": detection_label}
NEEDS_NOTE = {"violated", "unclear", "other_agent"}


def problems(name, suffix):
    """The LLM_ANNOTATION.md checklist for one filled sheet: (errors that stop scoring, warnings, labels by row_id).
    A and B must label every blank row; the human sheet may be partly done."""
    path = OUT / f"{name}_{suffix}.csv"
    if not path.exists():
        return [f"{path.name} does not exist"], [], None
    sheet = pd.read_csv(path, dtype=str)
    need = ["row_id", "hand_label"] + (["rule_ok"] if name == "checker" else [])
    if gone := [c for c in need if c not in sheet]:
        return [f"missing columns {gone}"], [], None
    blank = pd.read_csv(OUT / "blank" / f"{name}.csv", dtype=str).set_index("row_id")
    sheet = sheet.assign(row_id=sheet.row_id.str.strip()).set_index("row_id")
    if dup := sorted(set(sheet.index[sheet.index.duplicated()])):
        return [f"duplicate rows {dup}"], [], None
    errors, warnings = [], []
    if extra := sorted(set(sheet.index) - set(blank.index)):
        errors.append(f"row_ids not in the blank sheet {extra}")
    if suffix != "human" and (missing := sorted(set(blank.index) - set(sheet.index))):
        errors.append(f"missing rows {missing}")
    common = sheet.index.intersection(blank.index)
    if "html_url" in sheet and (moved := list(common[sheet.html_url[common].str.strip() != blank.html_url[common]])):
        errors.append(f"html_url differs from the blank sheet, label may sit on the wrong PR: {moved}")
    if suffix != "human" and not extra and list(sheet.index) != list(blank.index):
        warnings.append("rows are reordered (fine for scoring)")

    label = LABEL_OF[name](sheet)
    if name == "checker":
        rule_ok = sheet.rule_ok.str.strip().str.lower()
        if len(bad := rule_ok[rule_ok.notna() & ~rule_ok.isin(["yes", "no"])]):
            errors.append(f"rule_ok must be yes/no: {bad.to_dict()}")
            label[bad.index] = None
        if len(stray := sheet.hand_label[(rule_ok == "no") & sheet.hand_label.notna()]):
            warnings.append(f"hand_label filled although rule_ok = no (ignored): {list(stray.index)}")
    if len(bad := label[label.notna() & ~label.isin(ALLOWED[name])]):
        errors.append(f"labels outside the codebook: {bad.to_dict()}")
    if len(todo := label.index[label.isna()]):
        (warnings if suffix == "human" else errors).append(f"{len(todo)} unlabelled rows: {list(todo)}")
    no_note = label.isin(NEEDS_NOTE) | (name == "checker" and (sheet.rule_ok.str.strip().str.lower() == "no"))
    if "note" in sheet and len(missing_note := label.index[no_note & sheet.note.isna()]):
        warnings.append(f"no note on {len(missing_note)} rows that need one: {list(missing_note)}")
    return errors, warnings, label


def check():
    """Print the checklist for every sheet that exists; exit 1 on errors."""
    failed = False
    for name in LABEL_OF:
        for suffix in ["A", "B", "human"]:
            path = OUT / f"{name}_{suffix}.csv"
            if suffix == "human" and not path.exists():
                continue
            errors, warnings, label = problems(name, suffix)
            done = "" if label is None else f"{label.notna().sum()}/{len(label)} labelled  " + str(label.value_counts().to_dict())
            print(f"{'FAIL' if errors else 'ok  '} {path.name}  {done}")
            for line in errors:
                print("   ERROR  ", line)
            for line in warnings:
                print("   warning", line)
            failed |= bool(errors)
    return failed


def labels(name, annotator, row_ids):
    """One annotator's labels by row_id; refuses a sheet that fails the checklist."""
    errors, _, label = problems(name, annotator)
    assert not errors, f"{name}_{annotator}.csv: " + "; ".join(errors) + "  (run: ... human_validation check)"
    return label[row_ids]


def kappa(a, b):
    """Cohen's kappa of two label series."""
    observed = (a == b).mean()
    expected = sum(a.eq(x).mean() * b.eq(x).mean() for x in set(a) | set(b))
    return (observed - expected) / (1 - expected)


def consensus(name):
    """row_id -> truth, plus the annotator sheet for the human pass. Prints model agreement and model accuracy vs human."""
    blank = pd.read_csv(OUT / "blank" / f"{name}.csv", dtype=str)
    la, lb = (labels(name, s, blank.row_id) for s in "AB")  # matched on row_id, whatever order a model returned
    print(f"{name}: A (Gemini) vs B (Claude) agree on {(la == lb).mean():.0%} of {len(la)} rows, kappa {kappa(la, lb):.2f}")
    truth = la.where(la == lb, "disputed")

    human_path = OUT / f"{name}_human.csv"
    if not human_path.exists():  # blind: disputed rows + a random sample of agreed rows, mixed, no model labels shown
        agreed = truth[truth != "disputed"]
        agreed = agreed.sample(min(SPOT_CHECK[name], len(agreed)), random_state=SEED).index
        pick = blank[blank.row_id.isin(agreed) | blank.row_id.isin(truth[truth == "disputed"].index)].sample(frac=1, random_state=SEED)
        pick.assign(**{c: "" for c in ["rule_ok", "hand_label", "note"] if c in pick}).to_csv(human_path, index=False)
        print(f"  wrote {human_path.name}: {(truth == 'disputed').sum()} disputed + {len(agreed)} spot-check rows")
    errors, _, human = problems(name, "human")
    assert not errors, f"{human_path.name}: " + "; ".join(errors)
    human = human.dropna()
    if len(human):
        for model, model_labels in [("A", la), ("B", lb)]:
            print(f"  model {model} matches the human on {(model_labels[human.index] == human).mean():.0%} of {len(human)} rows")
        truth.update(human)
    print(f"  still disputed (excluded below): {(truth == 'disputed').sum()} rows")
    return truth


def score_checker():
    from statsmodels.stats.proportion import proportion_confint

    truth = consensus("checker")
    rows = pd.read_csv(OUT / "checker_key.csv")
    rows["truth"] = rows.row_id.map(truth)
    rows["rule_ok"] = rows.truth != "not_applicable"
    rows = rows[~rows.truth.isin(["disputed", "unclear"])]
    print("\nProgram label (rows) vs consensus label (columns):")
    print(pd.crosstab([rows.period, rows.rule, rows.label], rows.truth).to_string())

    # The sample is stratified by the program's label, so recall and rates are weighted by each stratum's population.
    p1, p2 = load_labeled()[1], load_p2_labeled()[1]
    population = pd.concat([p1.assign(period="P1"), p2.assign(period="P2")]).groupby(["period", "rules", "label"]).size()

    out = []
    for (period, rule), group in rows.groupby(["period", "rule"]):
        flagged = group[group.label == "violated"]
        tp = (flagged.truth == "violated").sum()
        low, high = proportion_confint(tp, len(flagged), method="wilson")
        est = {"violated": 0, "complied": 0}  # estimated population count of each true label
        for lab, stratum in group.groupby("label"):
            for t in est:
                est[t] += population[(period, rule, lab)] * (stratum.truth == t).mean()
        program_rate = population[(period, rule, "violated")] / population.loc[(period, rule)].drop("not_applicable", errors="ignore").sum()
        out.append({
            "period": period, "rule": rule,
            "precision": f"{tp}/{len(flagged)} = {tp / len(flagged):.0%} ({low:.0%}-{high:.0%})",
            "recall": f"{population[(period, rule, 'violated')] * tp / len(flagged) / est['violated']:.0%}",
            "rate_program": f"{program_rate:.0%}",
            "rate_corrected": f"{est['violated'] / (est['violated'] + est['complied']):.0%}",
        })
    print("\nChecker accuracy (recall and corrected rate weighted by population):")
    print(pd.DataFrame(out).to_string(index=False))


def score_detection():
    truth = consensus("detection")
    rows = pd.read_csv(OUT / "detection_key.csv")
    rows["truth"] = rows.row_id.map(truth)
    rows = rows[rows.truth != "disputed"]
    print("\nProgram label (rows) vs consensus label (columns):")
    print(pd.crosstab(rows.agent, rows.truth).to_string())
    decided = rows[rows.truth != "unclear"]
    print("\nPrecision per program label (unclear rows left out):")
    print((decided.agent == decided.truth).groupby(decided.agent).agg(["sum", "count", "mean"]).round(2).to_string())


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["check"]:
        sys.exit(check())
    if sys.argv[1:] == ["score"]:
        score_detection()
        print()
        score_checker()
    else:
        write("detection", *detection_sheet())
        write("checker", *checker_sheet())
