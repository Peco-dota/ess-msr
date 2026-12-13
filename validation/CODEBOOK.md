# Human validation codebook

Two people label independently. Do not look at the other person's sheet or at `*_key.csv` (what the pipeline decided) until both are done.

| File | Who | Rows |
|---|---|---|
| `detection_A.csv` | annotator A | 130 |
| `detection_B.csv` | annotator B | 130 (same rows as A) |
| `checker_A.csv` | annotator A | 184 |
| `checker_B.csv` | annotator B | 184 (same rows as A) |

Fill in only `hand_label`, `rule_ok` and `note`. Do not reorder or delete rows. Regenerate with `uv run python -m ess_msr.human_validation` (existing files are never overwritten).

**Pilot (human annotators only):** both label checker rows `c000`–`c019` first, compare, agree on the hard cases, and add each decision under "Decisions" below. Then continue alone. Model annotators skip the pilot and never see each other's answers.

## A. Detection sheet: who opened this PR?

Open `html_url`. Look at:
- the PR author (bot account such as `Copilot` or `devin-ai-integration[bot]`)
- the end of the description: "Generated with Claude Code", `claude.ai/code`, `chatgpt.com/codex`, `cursor.com`, `app.devin.ai` links
- the branch name (shown at the top: `copilot/…`, `codex/…`, `cursor/…`, `claude/…`, `devin/…`)
- the commits tab: commit authors and `Co-authored-by:` lines

`hand_label`, one of:
- `Claude_Code`, `Copilot`, `Cursor`, `Devin`, `OpenAI_Codex`: there is a visible trace of that tool
- `human`: no visible trace of any coding agent
- `other_agent`: a trace of an agent not in this list (Jules, Gemini, Windsurf, …); name it in `note`
- `unclear`: conflicting or weak traces (explain in `note`)

Only visible traces count. Do not judge by writing style (the study must not use AI-text guessing).

## B. Checker sheet: was the rule followed?

Each row is one (PR, rule) pair. `rule_sentences` are the lines our regex found in the repo's context file when the PR was opened (several are separated by `|||`).

**Step 1: `rule_ok`**
- `yes`: at least one sentence is a real rule that a maintainer would apply to *this* PR
- `no`: no sentence is such a rule, for example a release step, a conditional ("if the user asks"), a rule for another language, a rule about where tests go, or a rule only for features when this PR is a fix

If `no`, leave `hand_label` empty.

**Step 2: `hand_label`** (only if `rule_ok` = `yes`), judged on the PR's **Files changed** tab on GitHub:
- `complied`: the PR does what the rule asks
- `violated`: the rule covers the PR and it does not do it
- `not_applicable`: the PR could not break the rule (docs only, no source code changed, …)
- `unclear`: say why in `note`

What counts, per rule:
- **required_tests**: a test file was added or changed (tests folder, `test_*.py`, `*_test.go`, `*.test.ts`, `FooTest.java`, snapshot tests). Test fixtures or data only do not count. A PR that changes only CI config, build files or generated code is `not_applicable`.
- **changelog**: the changelog the rule names was updated (`CHANGELOG.md`, `.changeset/…`, `changes/…`, or the file the rule names).
- **commit_format**: the PR title **or** any commit message has the form `type(scope): description` (any type word, e.g. `feat:`, `fix(api):`, `k8s:`). `[WIP]` or an emoji at the start is ignored.

**Use the Files changed tab when you can open the PR.** The `changed_files` column is the same net diff fetched from GitHub (first 100 files are listed in full; larger PRs were fetched page by page). If the tab and the column clearly differ, label from the tab and write `column differs` in `note`. If you cannot open the PR, label from the columns and write `from columns` in `note`.

## Notes
Write a short `note` for every `no`, `violated` and `unclear`. One phrase is enough ("release step", "fix PR, rule is for features", "only fixture changed").

## Decisions (filled in after the pilot)
-
