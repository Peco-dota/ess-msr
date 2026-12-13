"""Fetch and prepare data: AIDev agent PRs (Hugging Face), GHAgentFiles context-file history (`instruction-data/`),
and the changed files + commit messages of PRs from GitHub (`with_details`, used for both periods)."""

import json
import subprocess
from functools import cache
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parents[2]
CONTEXT_DATA = ROOT / "instruction-data"
P1_DETAILS = ROOT / "data" / "p1" / "raw" / "details"


def aidev(table, columns=None, version="v4"):
    """One AIDev table, e.g. aidev("pr_reviews", ["pr_id", "body"])."""
    # ponytail: whole file goes to the HF cache (~/.cache/huggingface) on first use (~1.6 GB for v4), later runs read it locally
    path = hf_hub_download("hao-li/AIDev", f"{table}.parquet", repo_type="dataset", revision=version)
    return pd.read_parquet(path, columns=columns)


def with_repo(prs):
    """Add a lowercase `owner/name` repo column (joins with GHAgentFiles) and parse created_at."""
    prs["repo"] = prs.repo_url.str.replace("https://api.github.com/repos/", "").str.lower()
    prs["created_at"] = pd.to_datetime(prs.created_at, utc=True)
    return prs


@cache
def context_history():
    """GHAgentFiles context-file changes, one DataFrame per repo."""
    changes = pd.read_csv(CONTEXT_DATA / "context_metadata.csv", low_memory=False)
    changes["repo"] = changes.repository.str.lower()
    changes["date"] = pd.to_datetime(changes.commit_date, unit="s", utc=True)
    changes = changes[~changes.symbolic_link]  # symlinks just point to another context file
    return {repo: group for repo, group in changes.groupby("repo")}


@cache
def crawled_until():
    """repo -> last commit GHAgentFiles saw. After it the context-file state is unknown (matters for P2)."""
    repos = pd.read_csv(CONTEXT_DATA / "repositories.csv", usecols=["name", "lastCommit"])
    return dict(zip(repos.name.str.lower(), pd.to_datetime(repos.lastCommit, utc=True)))


def context_files_at(repo, when):
    """Hashes of the latest version of each context file in `repo` committed before `when`."""
    history = context_history().get(repo)
    if history is None:
        return []

    before = history[history.date < when]
    before = before.assign(path=before.file_path.fillna(before.previous_file_path))  # deletions only carry the old path

    latest = before.sort_values("date").groupby("path").tail(1)
    latest = latest[latest.git_change_type != "D"]

    # a renamed file still shows its old path as alive -> drop old paths, unless the path was re-created after the rename
    last_rename = before[before.git_change_type == "R"].groupby("previous_file_path").date.max().to_dict()
    renamed_away = [path in last_rename and last_rename[path] > date for path, date in zip(latest.path, latest.date)]
    latest = latest[~pd.Series(renamed_away, index=latest.index, dtype=bool)]  # a Series: an empty list would select columns

    return list(latest.file_hash.dropna())  # some renames have no stored content


@cache
def read_file(file_hash):
    with open(CONTEXT_DATA / "context_content" / file_hash, encoding="utf-8", errors="replace") as f:
        return f.read()


def context_text(hashes):
    return "\n".join(read_file(h) for h in hashes)


def load_prs():
    """Agent PRs whose repo had a context file when the PR was opened, with `context_hashes` (context files in effect)."""
    prs = with_repo(aidev("pull_request", ["id", "agent", "title", "state", "created_at", "merged_at", "repo_url", "html_url"]))
    total = len(prs)
    prs["context_hashes"] = [context_files_at(repo, when) for repo, when in zip(prs.repo, prs.created_at)]
    prs = prs[prs.context_hashes.str.len() > 0].copy()
    print(f"{len(prs)} of {total} agent PRs in {prs.repo.nunique()} repos had a context file")
    return prs


# ---------------------------------------------------------------------------------------------------------------------
# Changed files and commit messages from GitHub, the same way for P1 and P2. AIDev's `pr_commit_details` lists the files
# of every commit, including commits that merge `main` into the PR branch, so P1 uses GitHub's net diff too.

BATCH = 25  # PRs per GraphQL query
DETAILS_QUERY = """query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { %s } }"""
DETAILS_FIELDS = """pullRequest(number: %d) { files(first: 100) { totalCount nodes { path changeType } }
                                                 commits(first: 100) { nodes { commit { messageHeadline } } } }"""


def rest_files(repo, number):
    """All changed files of a PR with > 100 files (GraphQL pages them; REST --paginate is simpler for these few)."""
    result = subprocess.run(["gh", "api", f"repos/{repo}/pulls/{number}/files", "--paginate", "--jq", ".[] | [.filename, .status]"],
                            capture_output=True, text=True)
    try:
        return [json.loads(line) for line in result.stdout.splitlines()] if result.returncode == 0 else None
    except json.JSONDecodeError:
        return None


def query_prs(repo, numbers):
    """alias -> PR node (None = PR does not exist), or None if the request failed (network, rate limit, repo gone)."""
    owner, name = repo.split("/")
    query = DETAILS_QUERY % " ".join(f"pr{n}: " + DETAILS_FIELDS % n for n in numbers)
    result = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}"],
                            capture_output=True, text=True)
    if result.returncode == 0:
        try:
            return json.loads(result.stdout)["data"]["repository"]
        except (json.JSONDecodeError, KeyError, TypeError):  # empty or partial answer (e.g. a 502): retried on rerun
            print(f"  {repo}: bad response, skipped")
            return None
    if "Could not resolve to a PullRequest" not in result.stderr:
        print(f"  {repo}: request failed, {result.stderr.strip()[:120]}")
        return None
    if len(numbers) == 1:  # deleted PR
        return {f"pr{numbers[0]}": None}
    half = len(numbers) // 2  # one deleted PR fails the whole query: split until it is alone
    first, second = query_prs(repo, numbers[:half]), query_prs(repo, numbers[half:])
    return None if first is None or second is None else first | second


def fetch_details(repo, numbers, folder):
    """number (str) -> {"files": [[path, change]], "commits": [first lines]} or None (deleted PR). Cached per repo in `folder`."""
    path = folder / f"{repo.replace('/', '__')}.json"
    cached = json.loads(path.read_text()) if path.exists() else {}
    missing = [n for n in numbers if str(n) not in cached]
    for start in range(0, len(missing), BATCH):
        found = query_prs(repo, missing[start:start + BATCH])
        if found is None:  # network / timeout / repo gone: skip this batch, a rerun retries it
            continue
        for alias, pr in found.items():
            n = int(alias[2:])
            if pr is None:
                cached[str(n)] = None
                continue
            if not pr.get("files"):  # GitHub could not compute the diff: not cached, a rerun retries
                continue
            files = [[f["path"], f["changeType"].lower()] for f in pr["files"]["nodes"]]
            if pr["files"]["totalCount"] > len(files):
                files = rest_files(repo, n)
                if files is None:
                    continue
            cached[str(n)] = {"files": files, "commits": [c["commit"]["messageHeadline"] for c in pr["commits"]["nodes"]]}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cached))
    return cached


def with_details(prs, folder):
    """Add `changed_files` (set; None without details), `added_files` and `commit_messages` (first lines) from GitHub."""
    numbers = prs.html_url.str.extract(r"/pull/(\d+)")[0].astype(int)
    details = {}
    for i, (repo, group) in enumerate(numbers.groupby(prs.repo), 1):
        print(f"{i}/{prs.repo.nunique()} {repo}: details of {len(group)} PRs", end="\r")
        details |= {(repo, int(n)): d for n, d in fetch_details(repo, list(group), folder).items()}
    print()
    pr_details = [details.get((repo, n)) for repo, n in zip(prs.repo, numbers)]
    prs["changed_files"] = [{path for path, _ in d["files"]} if d else None for d in pr_details]
    prs["added_files"] = [{path for path, change in d["files"] if change == "added"} if d else set() for d in pr_details]
    prs["commit_messages"] = [d["commits"] if d else [] for d in pr_details]
    return prs


if __name__ == "__main__":  # uv run python -m ess_msr.data  -> self-check of context_files_at, no data needed
    rows = [  # (date, file_path, previous_file_path, change, hash)
        ("2025-01-01", "AGENTS.md", None, "A", "a1"),
        ("2025-01-01", ".cursorrules", None, "A", "c1"),
        ("2025-02-01", "docs/AGENTS.md", "AGENTS.md", "R", "a2"),  # renamed away
        ("2025-03-01", "AGENTS.md", None, "A", "a3"),  # re-created
        ("2025-04-01", None, ".cursorrules", "D", None),  # deletions carry only the old path
    ]
    history = pd.DataFrame(rows, columns=["date", "file_path", "previous_file_path", "git_change_type", "file_hash"])
    history["date"] = pd.to_datetime(history.date, utc=True)
    context_history.cache_clear()
    globals()["context_history"] = lambda: {"r": history}  # ponytail: test hook, replaces the cached loader
    at = lambda day: sorted(context_files_at("r", pd.Timestamp(day, tz="UTC")))
    assert at("2024-12-01") == []  # no file yet
    assert at("2025-01-15") == ["a1", "c1"]
    assert at("2025-02-15") == ["a2", "c1"]
    assert at("2025-03-15") == ["a2", "a3", "c1"]
    assert at("2025-04-15") == ["a2", "a3"]
    print("ok")
