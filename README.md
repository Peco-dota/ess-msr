# Do AI coding agents obey AGENTS.md?

More and more repositories contain agent context files: `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md` or `.cursorrules`. They are plain text instructions for AI coding agents, such as "use pnpm" or "add tests for new features".

We check whether agents that open real pull requests on GitHub follow the rules written in these files.

| | Question | Status |
|---|---|---|
| RQ1 | How often do agent PRs break a checkable rule from the repo's context file? | done for P1 |
| RQ2 | Do agents follow a rule because it is written down? | done for P1 |
| RQ3 | What happens to PRs that break a rule: rejected, fixed, or merged as is? | done for P1 |
| RQ4 | Did compliance change between 2025 (P1) and 2026 (P2)? | done (core repos) |

The study compares two periods:

- P1 is 2025: agent PRs from the AIDev dataset, created up to 2025-10-24.
- P2 is 2026: agent PRs we fetch from GitHub ourselves, January to June 2026.

RQ1 to RQ3 use P1. RQ4 compares P1 with P2. All numbers in this file are for P1 unless a section says otherwise.

The full study design is in `../project-details.md`. Detailed results, in Slovak, are in `RESULTS.md`.


## 1. How the dataset is built

Two modules do all the data work. Every notebook starts with `prs, pr_rule = load_labeled()`.

```
AIDev (Hugging Face)          GHAgentFiles (instruction-data/)
pull_request, pr_commits,     context_metadata.csv = every commit that touched a context file
pr_commit_details             context_content/<hash> = file text at that commit
        │                                   │
        └──────────────┬────────────────────┘
                 data.load_prs()                         → prs      (one row per agent PR)
                       │
     rules.stated_rules() + rules.label()                → pr_rule  (one row per (PR, rule), labelled)
```

### Step 1: agent PRs

`data.aidev(table)` downloads an AIDev parquet table once into `~/.cache/huggingface` and reads it locally after that.

AIDev v4 has 71,677 agent PRs from Codex, Copilot, Devin, Cursor, Claude Code and Jules. AIDev already says which tool opened each PR.

### Step 2: the context files the agent could see

For each PR, `data.context_files_at(repo, created_at)` rebuilds the repo's context files as they were when the PR was opened. It takes every GHAgentFiles change to the repo committed before the PR and keeps the latest version of each file path.

Files that were deleted by then are dropped. So are the old paths of renamed files, and symlinks, which only point to another context file. GHAgentFiles stores a deletion with an empty `file_path` and the old path in `previous_file_path`, so deletions are matched on that.

We keep a PR only if its repo had at least one context file at that moment. That leaves 23,058 PRs in 1,303 repos.

The lookup uses the date the PR was opened, not its base commit. This is an approximation we know about.

### Step 3: the rules those files state

`rules.rule_units(hashes, rule)` reads each file line by line with one keyword regex per rule type. It returns the matching sentences, which we call rule units. A sentence that wraps onto the next line is joined back together. Each file is read on its own, so a heading or code block in one file does not carry over into the next.

For the tests and changelog rules, hand validation showed that many matching lines are not real rules for every PR. We drop:

- lines under a heading about releasing, publishing or deploying, or about writing release notes "from recent pull requests", since those describe a release procedure. The enclosing `#` title counts too, and `#` lines inside code blocks are not headings
- conditional lines such as "if the user asks", "if applicable" or "consider"
- lines about where tests go ("same directory", "named …") rather than whether they are needed
- lines about performance tests or benchmarks, which live in their own projects, not in test files
- lines about the changelog section of the PR description, and links to `/changelog/` pages
- every changelog line, if the context files also say the changelog is auto-generated or must not be edited. promptfoo's files say both "ALL PRs must update the changelog" and "Don't edit `CHANGELOG.md` (auto-generated)"
- steps of a procedure for one specific task, such as a list under "Adding a new provider" or "Step 3". If the task is a new feature in general ("When adding new features:"), the line is kept and covers feature PRs only

### Step 4: what each PR changed

For every PR under one of our rules we fetch the changed files (with their added / modified status) and the first line of each commit message from GitHub, 25 PRs per GraphQL query, through REST for PRs with more than 100 files. Both periods use the same fetch (`data.with_details`), so both see the PR's net diff. A file that was added and then deleted inside the PR does not count. P1 results are cached in `data/p1/raw/details/`. 31 of 7,336 P1 PRs have no details (PR or repo deleted) and are dropped when labelling.

### Step 5: labels

Each (PR, stated rule) pair gets one label from that rule's checker:

- `complied`: the rule applies and the PR follows it
- `violated`: the rule applies and the PR breaks it
- `not_applicable`: the PR could not have broken the rule, for example a docs-only PR under "add tests"

When a checker is unsure, it returns `not_applicable` or `complied`. A missed violation makes our rates a bit too low, which we prefer to reporting violations that did not happen.

### Example

This one is made up to show the steps. The repo's `AGENTS.md` at the time of the PR says:

```
- Use Conventional Commits for PR titles.
- Always add tests for new features.
```

A Copilot PR titled "Add CSV export", with the commits `Initial plan` and `Add export`, changes only `src/export.py`.

| Rule | Why | Label |
|---|---|---|
| commit_format | neither the title nor any commit has the form `type: description` | violated |
| required_tests | the title starts with "Add", so it counts as a feature PR and the rule covers it; a source file changed but no test file did | violated |

Had the same PR been titled "Fix crash in export", the tests rule would not apply, because it only asks for tests on new features. The label would be `not_applicable`.


## 2. The four rule types

| Rule | Real example from a context file | Applies when | Violated when |
|---|---|---|---|
| commit_format | "Use Conventional Commits: `type(scope): description`" | always, since every PR has a title | neither the title nor any commit matches `word(scope)!: text`. A leading `[tag]` or emoji is ignored, and any type word is accepted |
| required_tests | "Always add tests for new functionality" | the PR changed a source file and a rule sentence covers it (see below) | no test file changed (`tests/…`, `test_*.py`, `*_test.go`, `*.test.ts`, `*.clienttest.ts`, `FooTest.java`, `Foo.UnitTests/…`, snapshot tests in `__snapshots__/` or `snapshots/`; lockfiles never count) |
| changelog | "Update `CHANGELOG.md` under Unreleased" | as for tests; a rule like "whenever `foo.py` changes" applies only if `foo.py` changed | no `CHANGELOG*`, `.changeset/`, `changes/`, `newsfragments/` or `changes.md` file changed, and no non-source file the rule sentence names (fern: "Update `CHANGELOG.md`, `VERSION`, and `versions.yml`"), or `README.md` if the rule says the changelog lives there |
| package_manager | "Use `pnpm add` instead of `npm install`" | the PR touched a lockfile from the same ecosystem (JS or Python) | the PR added a new lockfile of another manager, such as a new `package-lock.json` in a pnpm repo. Editing an existing lockfile of another manager does not count, because some sub-packages use one on purpose. `test/`, `fixtures/` and `examples/` are ignored |

### When a tests or changelog sentence covers a PR

First we guess the kind of PR from its title. A Conventional Commit type decides it if there is one: `feat` is a feature, `fix` is a fix, `docs` is docs. Otherwise we look for docs words, and then at the first word ("Fix…", "Add…", "Refactor…").

A sentence covers the PR only if:

- the PR is not docs-only
- the PR changes files in the language the sentence names, if it names one ("tests for new Python functions")
- the PR is a feature, if the sentence is about new things ("new features", "significant", "large", "user-facing"). A fix also counts when the sentence mentions bugs.
- the PR is a fix, if the sentence talks only about bugs ("a regression test for the bug you are fixing").

Anything unclear is `not_applicable`.


## 3. RQ1: how often are rules broken?

Notebook: `rq1.ipynb`

### Method

We drop `not_applicable` pairs and compute

```
violation rate = violated / (complied + violated)
```

in two ways. The pooled rate counts all PRs together. The repo-averaged rate is the mean of each repo's own rate, which keeps a few repos with thousands of agent PRs from dominating.

### Example

Repo A has 100 labelled PRs and 10 of them are violations. Repo B has 4 PRs and 2 violations.

The pooled rate is 12 / 104 = 11.5 %. The repo-averaged rate is (10 % + 50 %) / 2 = 30 %. The pooled number mostly describes repo A.

### Result

| Rule | PRs | Repos | Pooled | Repo-avg | Pooled, corrected by validation (§6) |
|---|---:|---:|---:|---:|---|
| changelog | 311 | 20 | 26 % | 42 % | 13 % (13–24 %) |
| required_tests | 815 | 114 | 26 % | 29 % | 23 % (7–28 %), see below |
| commit_format | 2,041 | 142 | 13 % | 22 % | 13 % |
| package_manager | 158 | 43 | 9 % | 15 % | not validated in round 2 |

The corrected rate uses the round-2 validation: it estimates how many of the program's labels are wrong in each label group and reweights by the size of that group. The range in brackets is how much it moves depending on who settles the cases the two model annotators disagreed on (§6).

Agents mostly get the title format right. They often leave out changelog entries and tests, the rules that mean extra work. The tests number is the least reliable one: the program's 26 % is close to the corrected 23 %, but only because two large errors cancel out. It flags many PRs that did add tests (Rust tests inside the source file) or did not need them (CI-only changes), and it misses violations in PRs it calls not applicable.

Because of these ranges, we can rank the rules only loosely. Commit format is measured precisely; tests and changelog are broken at least as often, but we cannot say by how much.

By tool, Claude Code has the lowest commit format and tests rates, Codex almost never misses the changelog, and Cursor and Devin miss tests most often.


## 4. RQ2: do agents follow the rule because it is written down?

Notebook: `rq2.ipynb`

A high compliance rate on its own does not show that the rule had any effect. An agent may use pnpm just because it sees `pnpm-lock.yaml` in the repo. So we look inside one repo at a time and compare agent PRs opened before the rule was added with those opened after.

### Method

1. Every agent PR gets one row per rule we study. `rule_active` says whether the rule was in the context file when the PR was opened.
2. We keep repos with at least 5 agent PRs on each side.
3. We label all rows, including PRs opened before the rule existed. Those are checked against the repo's first version of the rule (the same sentences for tests, the same required manager for package_manager), so both sides face the same rule.
4. We keep repos with at least 3 labelled PRs on each side and compute each repo's violation rate without and with the rule.
5. We test the change three ways:
   - a Wilcoxon signed-rank test over repos, one paired point per repo
   - a conditional logistic regression grouped by repo, which uses every PR but only compares PRs within the same repo
   - a human control (difference-in-differences). If human PRs in the same repos changed too, the drop could come from the project as a whole and not from agents reading the rule. AIDev v3 human PRs only have titles, so this works for commit_format only.

### Example

This one is real. In `rnwood/smtp4dev`, 44 % of agent PRs had a non-conventional title before the commit format rule was added, and 9 % after. It is one of the 10 repos (out of 17) where the rate went down.

### Result

| Rule | Repos | Median rate without / with rule | Improved / worse / same | Odds ratio (within repo) | p |
|---|---:|---|---|---:|---:|
| commit_format | 17 | 24 % / 5 % | 10 / 5 / 2 | 0.35 (0.23–0.53) | < 0.001 |
| required_tests | 11 | 56 % / 27 % | 8 / 1 / 2 | 0.45 (0.24–0.84) | 0.012 |
| package_manager | 5 | 0 % / 0 % | 2 / 1 / 2 | 0.70 | 0.78 |

Both effects hold with the tool and calendar time as controls (agents also improved during 2025): commit format 0.33 (0.20–0.55), tests 0.42 (0.19–0.92).

For commit_format, the human control supports the effect. Agent violations went from 41 % to 16 %, while humans did not improve (4 % before, 21 % after). The interaction odds ratio is 0.079 (0.015–0.41, p = 0.002), but it rests on only 107 human PRs in 5 repos, so we treat it as preliminary.

The tests effect is now significant too, but it rests on the checker with the weakest validation (§6). Both sides of the comparison use the same checker in the same repos, so its errors partly cancel, but we report it with that caveat. For the package manager we see no effect: agents already copy the lockfile that is in the repo, with or without the rule.


## 5. RQ3: what happens to PRs that break a rule?

Notebook: `rq3.ipynb`

### Method

1. Outcome of each PR: `merged` if it has a `merged_at`, `rejected` if it was closed without merging, `open` if there is no outcome yet. Open PRs are left out.
2. What the agent itself submitted. The RQ1 label looks at all commits, so a human who adds the missing test hides the violation. Copilot, Devin, Cursor and Jules commit under their own bot accounts, so we rerun the checker on the bot's commits only (`agent_label`) and compare it with the final label. Claude Code and Codex commit as the user, which means we cannot see human fixes for them (`fixes_visible = False`).
3. Fate of each PR where the agent broke the rule: `rejected`, `fixed_then_merged` (the final PR complies), `merged_as_is`, or `open`.
4. Merge effect. Among closed PRs, we test whether violating PRs are merged less often than complying ones, with the same within-repo regression as in RQ2. Grouping by repo matters here because some repos merge almost everything and others almost nothing.
5. Whether reviewers notice. We search reviews, comments and inline comments from humans (not the PR author, not bots) with a keyword regex per rule, such as "missing tests" or "changelog".

### Example

Made up for illustration. A Copilot PR changes `src/api.ts` without adding a test, so `agent_label` is `violated`. A maintainer then pushes `test/api.test.ts` and merges.

The final label is `complied` and the fate is `fixed_then_merged`. If we only looked at the final PR, we would count it as a clean, compliant PR.

### Result

Humans fix the violation before merging in at most 7 % of the cases we can see (tools with a bot account). Most violating PRs are either rejected (31 to 64 %) or merged with the violation still there (26 to 43 %; 55 to 70 % for Claude Code and Codex, where fixes are invisible).

PRs that break the commit format are merged much less often (odds ratio 0.16, 0.11–0.24). It is not just unfinished `[WIP]` PRs: without them it is 0.21. But it comes from Cursor (0.04) and Copilot (0.31); for Codex, Claude Code and Devin there is no difference. A plausible reading is that a non-conventional title often marks a PR the user abandoned (an issue title the agent never replaced), not that maintainers reject PRs for their title. Skipping the changelog (0.45) or tests (0.64) goes the same way but is not significant (p = 0.13 for both). This is a correlation: a PR with a sloppy title may also be worse in other ways.

Reviewers almost never point out the violation. A human mentions it in 0 to 2 % of violating PRs (package manager: 1 of 13).


## 6. Validation

All validation files are in `validation/`. `CODEBOOK.md` defines the labels, `LLM_ANNOTATION.md` records who labelled what and with which prompt, and `score.txt` has the full scoring output. Scoring: `uv run python -m ess_msr.human_validation score` (after `... check`, which refuses malformed sheets).

### How the labels were made

The labelling was AI-assisted, and we report it that way:

1. Two models labelled every row blind. Annotator A was Gemini and annotator B was Claude (Opus 5.5), each in its own fresh chat with only the codebook and its sheet. Neither saw the other's answers or the program's labels (`*_key.csv`). The author reviewed every output of both models, so A and B share one human reviewer and their agreement is not that of two independent annotators.
2. Where they disagreed, and on a random sample of rows where they agreed, the author settled the label (`*_human.csv`). The author first had Claude Opus pre-label these rows as a guide, then checked each PR and relabelled what they judged wrong. So this pass is not independent of annotator B, and we do not call it human inter-rater validation.
3. Because the adjudication leans on the same model as B, we also report every result with all disagreements given to A and with all given to B.

The sample is stratified by the program's label (per rule and period: 15 violated, 10 complied, 10 not applicable), so recall and the corrected rates weight each group by its size in the full data. Rows from earlier samples are left out, so round 2 is held out from the fixes it measures.

### Round 1 (before the fixes, `validation/round1/`)

The same protocol on an earlier sample found the problems fixed in sections 1 and 2: release and task procedures read as rules, deleted context files still counted as present, review bots (Cursor Bugbot, Devin Review) detected as agents, and Codex detected from a `codex/` branch alone. Precision of the program's violations was then 29 % (P1) and 64 % (P2) for tests, 33 % and 21 % for changelog, and 100 % for commit format.

### Round 2 (after the fixes)

The two models agreed on 92 % of 184 checker rows (Cohen's kappa 0.88) and 99 % of 130 detection rows (kappa 0.99). On the 30 random rows where they agreed, the author's label matched 29.

| Period | Rule | Precision of "violated" | Corrected rate (program's rate) | Range of corrected rate, disputes to A / to B |
|---|---|---|---|---|
| P1 | commit_format | 15/15 (80–100 %) | 13 % (13 %) | 13 % / 13 % |
| P1 | changelog | 9/14 = 64 % (39–84 %) | 13 % (26 %) | 24 % / 15 % |
| P1 | required_tests | 5/14 = 36 % (16–61 %) | 23 % (26 %) | 28 % / 7 % |
| P2 | commit_format | 15/15 (80–100 %) | 2 % (2 %) | 2 % / 2 % |
| P2 | changelog | 7/9 = 78 % (45–94 %) | 26 % (35 %) | 26 % / 22 % |
| P2 | required_tests | 9/15 = 60 % (36–80 %) | 30 % (39 %) | 30 % / 32 % |

Brackets after a precision are Wilson 95 % intervals. P2 changelog has only 9 rows because only 14 P2 changelog violations exist and 5 were used in round 1.

What the program gets wrong:

- **Tests inside source files.** Rust keeps unit tests in the same file (`#[cfg(test)]`), and a few repos use names like `test-foo.ts`. Looking only at file names, the program reports these PRs as missing tests. This explains most of the wrong P1 tests violations (oxc, moosestack).
- **PRs that only change CI, release automation or dependencies.** The program applies "every change needs tests" to them. The annotators call them not applicable.
- **Rules scoped to one part of the repo.** For example, oxc's "Add tests for new features" sits under "Parser Changes" and does not cover a CLI flag.
- **Missed violations.** One P1 tests PR in the not-applicable group was a real violation. The not-applicable group is large (about 1,500 P1 pairs), so this single row moves the corrected P1 tests rate between 7 % and 28 %. Treat that number as very uncertain.

We did not change the checkers after round 2. These rates are the held-out accuracy of the code that produced the RQ results.

### Agent detection (P2)

Every PR the program assigns to a tool really is that tool: 99 of 99 decided rows (20 per tool, 1 Cursor row unclear). Of 27 PRs it calls human, 19 are human and 8 show an agent trace, mostly commits co-authored by Claude Code, Codex or Copilot. So the P2 human control contains some AI-assisted PRs.

### Earlier checks

All 23 package_manager violations were checked against the PR history: 19 correct, 3 wrong, 1 unclear (precision 86 %). `validation_sample.csv`, `validation_sample_v2.csv` and `validation_sample_p2.csv` are the first Claude-labelled checks that led to the scope rules in section 2. They were labelled against older checkers and are kept only for the record.


## 7. P2: collecting 2026 PRs

### Agent detection

`agents.py` has one detection function for both periods. It uses provenance signals only: the bot account that opened the PR (Copilot, Devin, Jules), a footer or link in the PR body (Claude Code, Codex, Cursor, Devin session links), and the branch prefix (`copilot/`, `cursor/`, `claude/`, `devin/`). Links left by review bots (Cursor Bugbot, Devin Review) do not count. A `codex/` branch on its own is too weak, because people reuse such branches by hand: these PRs count neither as agent nor as human and are left out of P2.

On P1, using only author and body, it finds 100 % of Copilot, Devin and Jules PRs, 91 % of Claude Code, 84 % of Codex and 57 % of Cursor. AIDev has no branch names. GitHub does, so the branch prefix catches some of the missing Cursor PRs in P2. The validation found every P2 PR assigned to a tool correct (99 of 99), but 8 of 27 "human" PRs had agent co-authored commits (§6).

### Listing 2026 PRs

`p2_prs.py` takes the 50 P1 repos with the most labelled PRs (ties broken alphabetically), records them in `data/p2/core_repos.txt`, and fetches all their PRs since 2026-01-01 through the GitHub GraphQL API (`gh`). Each repo is saved in `data/p2/raw/pulls/`, so a rerun continues where it stopped. The core list depends on the P1 labels: after the context-file fixes in §1, `fern-api/fern` and five other repos dropped out and six came in.

### Usable window

GHAgentFiles history ends on 2026-07-01, and earlier for some repos (see `data.crawled_until`). We only use PRs from January to June 2026 that were opened before the repo's crawl date, because for later PRs we don't know what the context file said.

### How many 2026 agent PRs there are

In the usable window the 50 core repos have 5,698 agent PRs. 32 repos have at least 10 agent PRs under one of our rules.

| Tool | P2 agent PRs | Under one of our 4 rules | P1 labelled PRs, same repos |
|---|---:|---:|---:|
| Claude Code | 4,061 | 3,848 | 153 |
| Copilot | 1,083 | 984 | 1,254 |
| Codex | 188 | 188 | 1,129 |
| Devin | 192 | 54 | 304 |
| Cursor | 174 | 167 | 286 |
| Total | 5,698 | 5,241 | 3,126 |

"Under a rule" only means the repo's context file states one of the four rules at that time. As in P1, many of these pairs turn out `not_applicable` once labelled.

### What to keep in mind

Claude Code dominates 2026: 153 labelled PRs in P1, almost 4,000 under a rule in P2. Codex, Devin and Cursor are much smaller in P2 than in P1, so their 2026 numbers rest on few PRs and repos. Devin has P2 PRs under a rule in only one repo.

Earlier counts were much higher for Cursor, Devin and Codex (2,402, 3,124 and 1,275 PRs). Most of those were review-bot badges, `codex/` branches without any other trace, and `fern-api/fern`, which has left the core set.

Two core repos have many 2026 agent PRs but none under a rule: `dotnet/maui` and `yamadashy/repomix`. Their context files no longer state any of our four rules in 2026.

### Fetching the details

`p2_prs.load_p2_labeled()` keeps the agent PRs in the usable window whose context file states one of our rules, and takes a random sample of at most 300 per repo. That keeps fern and crewai from dominating. For each sampled PR it fetches the changed files (with added / modified status) and the first line of each commit message, 25 PRs per GraphQL query. The results are cached in `data/p2/raw/details/`. PRs with more than 100 files are fetched through REST.

The result is a table with the same columns as P1, labelled by the same `label()`: 3,998 agent PRs in 36 repos. 2 PRs have no details (deleted or unreachable). P1 details are fetched the same way (§1), so both periods see the PR's net diff.


## 8. RQ4: did compliance change between 2025 and 2026?

Notebook: `rq4.ipynb`

### Method

1. P1 = labelled AIDev PRs from the 36 core repos with labelled P2 PRs. P2 = the 2026 sample above. Both use the same rule regexes and checkers.
2. Violation rate per rule and period, pooled and repo-averaged, as in RQ1.
3. Within-repo change. A (rule, repo) pair is used if it has at least 3 labelled PRs in each period. We count repos that improved or got worse, run a Wilcoxon test on the paired repo rates, and fit a conditional logistic regression grouped by (repo, rule), as in RQ2.
4. Per tool: each tool is compared with itself, only in the repos where it has PRs in both periods. All five tools appear in both periods.
5. Tool mix: the same model with the tool as a control. In 2026 far more PRs come from Claude Code, Cursor and Devin.
6. Same rule text: 2026 context files are longer and their test rules are broader, so the tests rule is also checked with the repo's last P1 version of the rule in both periods.
7. Human control for commit format: PR titles of human PRs in the same repos (AIDev v3, Jan to Jun 2025, vs. our 2026 listing, Jan to Jun 2026, bots dropped), in a difference-in-differences model.
8. Context files themselves: a snapshot of each core repo's files at the end of P1 (last P1 PR, 2025-10-24) and at the end of P2.

### Example

This one is real. In `bootstrap-vue-next/bootstrap-vue-next`, 50 % of 2025 agent PRs broke the repo's Conventional Commits rule, and 10 % of 2026 agent PRs did.

### Result

| Rule | Repos (paired) | Repo-avg P1 → P2 | Improved / worse / same | Odds ratio P2 vs P1 (within repo) | p |
|---|---:|---|---|---:|---:|
| commit_format | 22 | 15 % → 4 % | 20 / 2 / 0 | 0.14 (0.10–0.21) | < 0.001 |
| required_tests | 14 | 36 % → 44 % | 6 / 8 / 0 | 1.11 (0.81–1.52) | 0.51 |
| required_tests, same rule text | 13 | | | 0.73 (0.52–1.02) | 0.06 |
| package_manager | 4 | 6 % → 0 % | 1 / 0 / 3 | – | – |
| changelog | 1 | 82 % → 34 % (`azure-sdk-for-java`) | 1 / 0 / 0 | 0.12 (0.03–0.42) | 0.001 |
| all rules | 32 | | | 0.41 (0.32–0.51) | < 0.001 |

Pooled over all rules, 2026 agents break the written rules less often (0.41). **But this is all commit format**, which makes up three quarters of the pairs. Without commit format the odds ratio is 0.93 (0.69–1.25, p = 0.62), and 1.33 (0.94–1.88) with the tool as a control. With commit format included, the tool control moves 0.41 to 0.62 (0.48–0.81): part of the drop is the different mix of tools (Claude Code went from 118 to 2,636 labelled PRs in these repos; 151 to 4,233 (PR, rule) pairs).

Commit format improved in 20 of 22 repos (mean per-repo change −11 points, repo-bootstrap 95 % CI −18 to −6). But humans in the same repos improved too: 20 % → 3 % non-conventional titles, against 28 % → 7 % for agents. The difference-in-differences interaction is 1.48 (0.64–3.43, p = 0.36). So the improvement is at least partly a project-wide trend, not agents reading the rule better. This rests on only 50 P1 human PRs in 8 repos. About 8 of 27 P2 "human" PRs have AI co-authored commits (§6), but this does not explain the human improvement: even if all such PRs had perfect titles, the remaining humans would break the format in at most about 4 % of PRs (3 % / 0.7), far below 20 % in 2025.

**Our answer to RQ4: we find no evidence that agents follow the written rules better in 2026.** The one clear change, commit format, happened to human PRs in the same repos too. Tests show no clear change overall, and changelog and package manager have too little data.

Required tests shows no clear change. With the current rule text it is 1.11 (not significant); with the repo's last P1 rule text in both periods it is 0.73 (p = 0.06). Copilot is the exception and does get worse: 2.10 (1.23–3.59) with the same rule text, repo-averaged 36 % → 59 %. The other tools together improve (0.38, 0.22–0.67). Keep in mind that the tests checker is the least accurate one (§6): about 60 % of its 2026 violations and 36 % of its 2025 violations are real.

By tool, over all rules (within repo, each tool against itself):

| Tool | PRs | Repos | Odds ratio P2 vs P1 | 95 % CI |
|---|---:|---:|---:|---|
| Cursor | 313 | 8 | 0.20 | 0.08–0.50 |
| Codex | 316 | 6 | 0.24 | 0.10–0.61 |
| Claude Code | 1,963 | 12 | 0.49 | 0.20–1.19 |
| Copilot | 1,484 | 24 | 1.16 | 0.84–1.61 |
| Devin | 22 | 1 | – | – |

Cursor and Codex improved clearly. Claude Code was already the best tool in 2025 and moved in the same direction, but not significantly. Copilot shows no overall change: it got better at commit format (0.33) and changelog (0.11) and worse at tests (4.29 with the current rule text). Devin has too few comparable PRs to say anything.

Package manager violations stay near zero in both periods. Changelog has only 1 repo with PRs in both periods, so we draw no conclusion from it.

The context files grew. In the core repos the median went from 2 files and 265 lines (2025-10-24) to 3 files and 325 lines (2026-07-01). The commit format rule is stated in the same 24 repos in both periods, and the tests rule went from 18 to 19 repos. Package manager went from 9 to 6 repos (5 removed it, 2 added it).

### What to keep in mind

- P1 tool labels come from AIDev, P2 labels from our detection (validated in §6).
- P2 is a sample of at most 300 PRs per repo, and covers only the 36 core repos with labelled P2 PRs.
- The human control is small on the P1 side (50 PRs).
- Model versions are not visible. "2026 Copilot" means whatever Copilot ran in the first half of 2026.


## Files and commands

| File | What it does |
|---|---|
| `src/ess_msr/data.py` | loads AIDev and GHAgentFiles, finds the context files at a date, `load_prs()` |
| `src/ess_msr/rules.py` | rule regexes, checkers, `label()`, `load_labeled()` |
| `src/ess_msr/agents.py` | agent detection for P1 and P2 |
| `src/ess_msr/p2_prs.py` | lists and counts 2026 PRs in the core repos, fetches details of a sample, `load_p2_labeled()` |
| `src/ess_msr/rq1.ipynb` … `rq4.ipynb` | analysis and statistics for one research question each |
| `src/ess_msr/human_validation.py` | blind validation sheets, `check` of filled sheets, `score` |
| `validation/` | codebook, annotation record, labelled sheets, scores; round 1 in `validation/round1/` |
| `RESULTS.md` | detailed results, in Slovak |

```bash
uv sync                                    # Python 3.13 + dependencies
uv run python -m ess_msr.rules             # checker self-test, no data needed
uv run python -m ess_msr.agents            # detection recall on P1
uv run python -m ess_msr.p2_prs            # 2026 PR counts + details fetch (needs `gh auth login`, resumable)
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/ess_msr/rq1.ipynb
```

`instruction-data/` (GHAgentFiles) has to be downloaded separately. AIDev, about 1.6 GB, downloads on the first run.


## Limitations

- Context files are matched by the date the PR was opened, not its base commit.
- Rules are found with keyword regexes, and checkers look at file names and titles, not at the diffs. Tests written inside source files are invisible to the tests checker (§6).
- The human control in RQ2 is small: 151 PRs in 5 repos.
- In RQ3 we only see human fixes for tools with a bot account, and the mention regexes are rough.
- Validation labels are AI-assisted: two models label blind, and the author settles disagreements with a Claude pre-label as a guide (§6). Samples are small (9 to 15 flagged violations per rule and period), so precision intervals are wide.
- The P2 human control includes some PRs with AI co-authored commits (8 of 27 sampled "human" PRs). We did not remove them (it would need commit trailers of about 6,000 PRs); the bound in §8 shows they cannot explain the human improvement.
- PRs whose only agent trace is a `codex/` branch are left out of both groups. In the core repos' Jan–Jun 2026 window there are none, so this choice does not change any result.
- RQ4 compares P1 tool labels from AIDev with P2 tool labels from our own detection. Changed files come from the same GitHub fetch in both periods.
