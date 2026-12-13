# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Mining Software Repositories study: do AI coding agents that open GitHub PRs obey the rules written in the repo's agent context files (AGENTS.md, CLAUDE.md, copilot-instructions.md, .cursorrules)? Full study design (RQ1–RQ4, causal design, P1=2025/AIDev vs P2=2026/self-mined, threats to validity) is in `../project-details.md` (outside this git repo). How the dataset is built, the rule definitions, label semantics and RQ1–RQ3 methods are in `README.md`.

Current state: RQ1–RQ3 on P1 (AIDev) and RQ4 (P1 vs P2 in the core repos) are implemented (`rq1.ipynb` … `rq4.ipynb`). Validation round 2 (held out, after the checker fixes) is scored in `validation/score.txt`. It is AI-assisted (two models blind plus author adjudication with a Claude pre-label), so never call it human validation. Do not tune checkers on round-2 rows: that would need a round 3.

## Commands

Python 3.13, managed with **uv** (not conda/pip, despite the parent `.vscode/settings.json`).

```bash
uv sync                      # install deps incl. dev group (ipykernel)
uv run --with jupyterlab jupyter lab   # jupyterlab is not a dependency; or use VS Code with the .venv kernel
# headless run of one notebook:
uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/ess_msr/rq2.ipynb
uv run python -m ess_msr.rules   # assert-based self-check of the checkers (no data needed)
uv run python -m ess_msr.data    # self-check of context_files_at (renames, deletions)
uv run python -m ess_msr.human_validation           # write blind sheets (never overwrites)
uv run python -m ess_msr.human_validation check     # validate filled sheets
uv run python -m ess_msr.human_validation score     # agreement, human sheets (once), precision/recall/corrected rates
uv run python -m ess_msr.p2_prs  # picks the 50 core repos (writes data/p2/core_repos.txt) and lists their 2026 PRs (network)
```

There is no test suite or linter config; modules have assert-based self-checks in `__main__`.

## Architecture

Data fetching/preparation and rule checking live in plain modules; the notebooks only do the analysis of one question each and call `prs, pr_rule = load_labeled()`. Paths are resolved from the module location, so notebooks work from any CWD.

- `src/ess_msr/data.py` – fetching and preparing data
  1. **Load**: `aidev(table, columns, version)` downloads one AIDev parquet table into the Hugging Face cache once (`hf_hub_download`), then reads it locally. GHAgentFiles context-file history from `instruction-data/context_metadata.csv`. `with_repo()` lowercases repo names to join the two; symlinked context files are dropped.
  2. **Effective rule set**: `context_files_at(repo, when)` picks, per file path, the latest version committed before the PR's `created_at` (date-based, not base SHA), dropping deleted files and old paths of renames. GHAgentFiles deletion rows have an empty `file_path` (path is in `previous_file_path`). Returns content hashes; `read_file(hash)` reads `instruction-data/context_content/<file_hash>`.
  3. `load_prs()`: agent PRs that had a context file, with `context_hashes`.
  4. **GitHub details, shared by P1 and P2**: `with_details(prs, folder)` adds `changed_files`, `added_files`, `commit_messages` from the PR's net diff (`gh api graphql` in batches of 25, bisecting deleted PRs, REST for > 100 files), cached per repo (`data/p1/raw/details/`, `data/p2/raw/details/`).
- `src/ess_msr/rules.py` – rule detection and checkers
  1. **Rule detection**: `RULE_PATTERNS` keyword regexes run line by line over each context file separately (`file_units`). `rule_units(hashes, rule)` returns the matching sentences; for tests/changelog it drops lines under release headings, conditional lines, task-procedure steps (`TASK_SCOPE`), etc.; feature-scoped headings append " (new features)".
  2. **Checkers** (`CHECKERS` dict): one function per rule type, taking a PR row and returning `not_applicable` / `complied` / `violated`. Tests/changelog checkers also check the rule's scope against `pr_kind(title)` (feature/fix/docs/other/unknown) and take optional `units`, the package manager checker optional `required`, so RQ2 can pass the repo's rule for PRs opened before the rule existed. They are lenient by design: prefer missing a violation over inventing one (e.g. package manager only counts a *newly added* wrong lockfile; commit format passes if title *or any* commit matches).
  3. `label(prs)` → `pr_rule`; `load_labeled()` = `load_prs()` + `with_details` + `stated_rules` + `label`.
- `src/ess_msr/agents.py` – `detect_agent(author, body, branch)`: shared P1/P2 agent detection from bot accounts, PR body signals and branch prefixes. Review bots (Cursor Bugbot, Devin Review) do not count. A `codex/` branch with no other signal is `ambiguous()` and dropped from P2. `python -m ess_msr.agents` prints recall on AIDev.
- `src/ess_msr/p2_prs.py` – lists 2026 PRs of the 50 core repos via `gh api graphql` (GraphQL bot logins are mapped to the REST/AIDev spelling), caches one JSON per repo in `data/p2/raw/pulls/` (resumable; `data/` is gitignored), and prints agent PR counts. Usable P2 window is Jan–Jun 2026 and before `data.crawled_until(repo)` (GHAgentFiles crawl date per repo). `main()` picks the core repos (top 50 P1 repos by labelled PRs, ties alphabetical) and records them in `data/p2/core_repos.txt`; `listing()` reads the cached lists of exactly those repos (agent + human PRs, no network; the cache can hold repos that left the core set). `load_p2_labeled()` samples ≤ `MAX_PRS_PER_REPO` (300) agent PRs per repo that are under a rule, adds details with `data.with_details`, and returns `prs, pr_rule` shaped like P1 (`id` = PR URL).
- `rq1.ipynb`: PRs per rule, violation rate = violated / (complied + violated), pooled and repo-averaged (each repo weighted equally), and per agent.
- `rq2.ipynb`: before/after the rule within a repo (Wilcoxon, conditional logit, human-control DiD). `rq3.ipynb`: fate of violating PRs, merge effect, reviewer mentions.
- `rq4.ipynb`: P1 vs P2 within (repo, rule) and per tool (conditional logit), tool-mix control, required_tests re-checked with the repo's last P1 rule text in both periods, commit-format human DiD (AIDev v3 humans vs 2026 listing humans, bots dropped), context-file snapshots. Needs `sys.setrecursionlimit` because `ConditionalLogit` recurses once per PR of a group.
- `human_validation.py`: blind validation sheets and scoring (see Commands). Codebook, prompts and record in `validation/CODEBOOK.md` and `validation/LLM_ANNOTATION.md`; `validation/blank/` keeps the pristine sheets the human pass is built from; round 1 (before the fixes) is archived in `validation/round1/`. Older Claude-labelled CSVs (`validation_sample*.csv`, `package_manager_violations.csv`) are kept for the record. Results are in `README.md` §6 and `RESULTS.md`.

Coupling to watch:
- RQ2's human control loads `AIDev@v3`, while everything else uses `AIDev@v4`.
- Changing the P1 labels can change the top-50 core repos: rerun `python -m ess_msr.p2_prs` (it fetches new repos) before `rq4`.
- Checker changes move every RQ: rerun `rq1`–`rq4` and update the numbers in `README.md` and `RESULTS.md`.
- `rq3.ipynb` has its own `BOT_AUTHORS` = **commit** author per tool (e.g. Cursor commits as `cursoragent`), unlike `agents.BOT_AUTHORS` = PR opener. Keep both in mind when changing detection.

`RESULTS.md` (in Slovak) is the written summary of RQ1–RQ3 numbers and rule examples; update it when results change.

When adding a rule type: add a detection regex to `RULE_PATTERNS`, a checker to `CHECKERS`, and document it in `README.md` §2.

## Data

`instruction-data/` (GHAgentFiles: `context_metadata.csv`, `repositories.csv`, ~185K content files named by hash) is gitignored and must be downloaded separately. AIDev tables are downloaded to `~/.cache/huggingface` on first use (~1.6 GB for v4), so the first run is slow and needs network.

Study constraints from `project-details.md` worth honoring: never use AI-generated-code classifiers for attribution; agent detection must be one shared module reused for P1 and P2; cache GitHub API responses and keep mining resumable; keep raw / intermediate / results data separated by period.
