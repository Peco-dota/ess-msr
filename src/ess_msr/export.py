"""Write the data package for the paper: labelled (PR, rule) pairs of both periods + raw GitHub caches.

uv run python -m ess_msr.export   ->  dist/ess-msr-data.zip
No AIDev or GHAgentFiles content goes in: only our labels, GitHub data we mined, and context-file hashes.
"""
import json
import zipfile
from pathlib import Path

from ess_msr.p2_prs import load_p2_labeled
from ess_msr.rules import load_labeled

ROOT = Path(__file__).resolve().parents[2]
COLS = ["id", "html_url", "repo", "agent", "title", "state", "created_at", "merged_at",
        "rules", "label", "context_hashes", "changed_files", "added_files", "commit_messages"]

README = """Data for "Do AI Coding Agents Obey Their Context Files?" (code: https://github.com/Peco-dota/ess-msr, tag paper-v1)

p1_pr_rule.csv, p2_pr_rule.csv
  One row per (agent PR, rule type). P1 = AIDev v4 PRs (created up to 2025-10-24), P2 = our 2026 sample of the core repos.
  rules: rule type stated in the repo's context files when the PR was opened.
  label: complied / violated / not_applicable.
  context_hashes: GHAgentFiles file hashes of the context files in effect (content not included).
  changed_files, added_files, commit_messages: JSON lists from the PR's net diff (GitHub API).

raw/
  The GitHub API caches the pipeline reads (copy to data/ in the repo to rerun without network).
  p1/raw/details, p2/raw/details: PR details. p2/raw/pulls: 2026 PR lists of the core repos. p2/core_repos.txt.

Not included: AIDev (huggingface.co/datasets/hao-li/AIDev) and GHAgentFiles content; download them from their sources.
"""


def to_csv(pr_rule, path):
    df = pr_rule[[c for c in COLS if c in pr_rule.columns]].copy()
    for c in ["context_hashes", "changed_files", "added_files", "commit_messages"]:
        df[c] = df[c].map(lambda v: json.dumps(list(v)) if v is not None and not isinstance(v, float) else "")
    df.to_csv(path, index=False)


def main():
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    to_csv(load_labeled()[1], out / "p1_pr_rule.csv")
    to_csv(load_p2_labeled()[1], out / "p2_pr_rule.csv")
    zpath = out / "ess-msr-data.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", README)
        for name in ["p1_pr_rule.csv", "p2_pr_rule.csv"]:
            z.write(out / name, name)
        for f in sorted((ROOT / "data").rglob("*")):
            if f.is_file() and f.name != ".DS_Store":
                z.write(f, Path("raw") / f.relative_to(ROOT / "data"))
    print(zpath, f"{zpath.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
