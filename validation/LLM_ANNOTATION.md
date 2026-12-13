# Model-assisted annotation, round 2

Annotator A = Gemini and annotator B = Claude. Each sheet is done in its own fresh chat, and the two models never see each other's answers or the `*_key.csv` files. The disputed rows plus a random sample of the agreed rows are then labelled by a human without AI (`checker_human.csv`, `detection_human.csv`).

## Record

| Sheet | Model (as named by the author) | Date | Rows done | How the author worked |
|---|---|---|---|---|
| `detection_A.csv` | Gemini "Neon 4" | 2026-12-09 | 130/130 | model labelled, author reviewed every output |
| `checker_A.csv` | Gemini "Neon 4" | 2026-12-09 | 184/184 | model labelled, author reviewed every output |
| `detection_B.csv` | Claude Opus 5.5 | 2026-12-09 | 130/130 | model labelled, author reviewed every output |
| `checker_B.csv` | Claude Opus 5.5 | 2026-12-09 | 184/184 | model labelled, author reviewed every output |
| `detection_human.csv` | Claude Opus 5.5 pre-label | 2026-12-09 | 11/11 | author used the pre-label as a guide, checked each PR, relabelled what was wrong |
| `checker_human.csv` | Claude Opus 5.5 pre-label | 2026-12-09 | 35/35 | same as above |

The app or interface each model ran in was not recorded. Because the adjudication pass was pre-labelled by the same model as annotator B, `score.txt` also reports every result with all disputed rows given to A and with all given to B.

Deviations from the prompts below (re-prompts, corrections, rows you fixed by hand):
- The human sheets were not labelled "without AI" as planned; see the table above.

## Prompts

Each chat gets **two files only**: `CODEBOOK.md` and its own sheet. Replace `<SHEET>` and `<OTHER>`:

| Chat | `<SHEET>` | `<OTHER>` |
|---|---|---|
| 1. Gemini | `detection_A.csv` | `B` |
| 2. Gemini | `checker_A.csv` | `B` |
| 3. Claude | `detection_B.csv` | `A` |
| 4. Claude | `checker_B.csv` | `A` |

### Detection sheet (chats 1 and 3)

```
You are an independent annotator in a software-engineering research study. Your job is to label pull requests by hand, following a fixed codebook.

FILES YOU MAY USE (only these two):
- CODEBOOK.md: the labelling rules; follow section A ("Detection sheet")
- <SHEET>: the sheet you label

FILES YOU MUST NOT OPEN, REQUEST OR SEARCH FOR, even if they are available to you:
- any file ending in _key.csv (it holds the answers you are being compared against)
- any file whose name contains _<OTHER> (another annotator's sheet)
- anything in a round1/ folder, any *_human.csv, and any validation_sample*.csv
- any source code of the study (src/, *.py, *.ipynb), README.md, RESULTS.md
If you notice you have access to a file system, read only the two allowed files. If you accidentally see one of the forbidden files, stop and tell me.

TASK
For every row, open html_url on GitHub and decide which coding agent, if any, opened the PR. Look only for visible traces, as listed in CODEBOOK.md: the author account, signatures or links in the PR description, the branch name, commit authors and Co-authored-by lines. Never judge by writing style or by whether the text "sounds like AI".

hand_label must be exactly one of: Claude_Code, Copilot, Cursor, Devin, OpenAI_Codex, human, other_agent, unclear
- other_agent: name the agent in note
- unclear: say why in note
- If you cannot open the PR page, set hand_label = unclear and note = "could not open". Do not guess from the title or repo.

Write a short note (one phrase) for every unclear and other_agent, and say which trace you used whenever it is not the author account (e.g. "branch codex/ + chatgpt.com/codex link").

OUTPUT
- Keep every row, in the same order, with the same row_id and the same columns. Fill only hand_label and note.
- Return valid CSV with a header. Quote any field that contains a comma.
- Work in batches of 25 rows. After each batch, output those rows as CSV and wait for me to say "next".
- Do not summarise or skip rows. If you are unsure, use unclear rather than guessing.
```

### Checker sheet (chats 2 and 4)

```
You are an independent annotator in a software-engineering research study. Your job is to check, by hand, whether AI-agent pull requests followed rules written in the repository's agent instruction file (AGENTS.md, CLAUDE.md, ...), following a fixed codebook.

FILES YOU MAY USE (only these two):
- CODEBOOK.md: the labelling rules; follow section B ("Checker sheet")
- <SHEET>: the sheet you label

FILES YOU MUST NOT OPEN, REQUEST OR SEARCH FOR, even if they are available to you:
- any file ending in _key.csv (it holds the answers you are being compared against)
- any file whose name contains _<OTHER> (another annotator's sheet)
- anything in a round1/ folder, any *_human.csv, and any validation_sample*.csv
- any source code of the study (src/, *.py, *.ipynb, especially rules.py), README.md, RESULTS.md
If you notice you have access to a file system, read only the two allowed files. If you accidentally see one of the forbidden files, stop and tell me.

TASK
Each row is one (pull request, rule) pair. rule_sentences are lines found in the repo's instruction file when the PR was opened (several are separated by |||). The rule column says what kind of rule it is meant to be (required_tests, changelog, commit_format).

Step 1, rule_ok: yes or no.
yes = at least one sentence is a real rule that a maintainer would apply to THIS PR. no = none is, e.g. a release step, a conditional ("if the user asks"), a rule for another language or another part of the repo, a rule about where tests go rather than that they must exist, or a feature-only rule when this PR is a fix. Read the PR title to judge the PR type.

Step 2, hand_label, only if rule_ok = yes (leave it empty if rule_ok = no). It must be exactly one of: complied, violated, not_applicable, unclear.
Open html_url and judge from the "Files changed" tab and the commit list, using the per-rule criteria in CODEBOOK.md:
- required_tests: was a real test file added or changed? Fixtures or test data alone do not count. A PR that only changes CI config, build files, docs or generated code is not_applicable.
- changelog: was the changelog the rule names updated?
- commit_format: does the PR title OR any commit message have the form type(scope): description? A leading [WIP] or emoji is ignored.
If you cannot open the PR, label from the title, commit_messages and changed_files columns and write "from columns" in note. If the Files changed tab clearly differs from the changed_files column, trust the tab and write "column differs".

Judge each row on its own evidence. Do not try to guess what an automatic tool decided, and do not lean towards any label.

Write a short note (one phrase) for every rule_ok = no, every violated and every unclear, e.g. "release step", "fix PR, rule is for features", "only fixture changed", "no test file in diff".

OUTPUT
- Keep every row, in the same order, with the same row_id and the same columns. Fill only rule_ok, hand_label and note.
- Return valid CSV with a header. Quote any field that contains a comma or a quote, and copy the other columns exactly as given (or return only row_id,rule_ok,hand_label,note if I ask for that).
- Work in batches of 20 rows. After each batch, output those rows as CSV and wait for me to say "next".
- Do not summarise or skip rows. If you are unsure, use unclear rather than guessing.
```

## Checklist before handing back

Automated: `uv run python -m ess_msr.human_validation check` (scoring refuses a sheet that fails it).


- [ ] Each sheet still has the same number of rows, in the same order (`row_id` d000… / c000…).
- [ ] `hand_label` uses only the allowed values (no typos, no extra spaces).
- [ ] `rule_ok` is `yes` or `no` on every checker row, and `hand_label` is empty wherever `rule_ok` = `no`.
- [ ] Only the four sheets were overwritten. The keys and the other annotator's sheet are untouched.
