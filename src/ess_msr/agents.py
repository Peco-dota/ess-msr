"""Agent detection shared by P1 and P2: which agent tool opened a PR, from provenance signals only (no AI-text classifiers).

Signals mirror what identifies AIDev's agents: bot author accounts, PR body footers/links, and branch prefixes
(branch is not in AIDev, so it only adds recall on P2).
"""

import re

BOT_AUTHORS = {  # agent -> account that opens the PR and authors its commits
    "Copilot": "Copilot",
    "Devin": "devin-ai-integration[bot]",
    "Google_Jules": "google-labs-jules[bot]",
}
# Review bots post into PR bodies too and must not count: Cursor Bugbot (cursor.com/bugbot, /dashboard) and
# Devin Review (app.devin.ai/review). Co-authored-by trailers mark agent-assisted human work, not agent PRs.
BODY_SIGNALS = {
    "Claude_Code": r"Generated with \[?Claude Code|claude\.ai/code",
    "OpenAI_Codex": r"chatgpt\.com/codex",
    "Cursor": r"cursor\.com/(agents|background-agent|automations)\b|(Made with|written by) \[Cursor\]",
    "Devin": r"app\.devin\.ai/sessions/",
}
# `codex/` alone is left out: hand validation found no other Codex trace on 18 of 20 such PRs (human author, no link).
# ponytail: a sensitivity run can add it back; `ambiguous()` keeps those PRs out of the human group either way.
BRANCH_PREFIXES = {"copilot/": "Copilot", "cursor/": "Cursor", "claude/": "Claude_Code", "devin/": "Devin"}
WEAK_BRANCH_PREFIXES = ("codex/",)


def detect_agent(author, body="", branch=""):
    """Agent tool name, or None for a (probably) human PR. Bot account wins, then PR body, then branch prefix."""
    body = body if isinstance(body, str) else ""  # missing body is NaN in pandas, null in the API
    branch = branch if isinstance(branch, str) else ""
    for agent, login in BOT_AUTHORS.items():
        if author == login:
            return agent
    for agent, pattern in BODY_SIGNALS.items():
        if re.search(pattern, body, re.IGNORECASE):
            return agent
    for prefix, agent in BRANCH_PREFIXES.items():
        if branch.startswith(prefix):
            return agent
    return None


def ambiguous(agent, branch):
    """No agent detected, but a weak signal: neither an agent PR nor a clean human PR."""
    return agent is None and isinstance(branch, str) and branch.startswith(WEAK_BRANCH_PREFIXES)


if __name__ == "__main__":  # uv run python -m ess_msr.agents  -> recall on AIDev P1 (branch unknown there)
    from ess_msr.data import aidev

    assert detect_agent("dev", "> <sup>Written by [Cursor Bugbot](https://cursor.com/bugbot) [dashboard](https://cursor.com/dashboard)") is None
    assert detect_agent("dev", "Made with [Cursor](https://cursor.com)") == "Cursor"
    assert detect_agent("dev", '<a href="https://cursor.com/background-agent?bcId=1"><img alt="Open in Cursor"></a>') == "Cursor"
    assert detect_agent("dev", '<a href="https://app.devin.ai/review/fern/pull/1"><img alt="Open with Devin"></a>') is None
    assert detect_agent("dev", "Link to Devin run: https://app.devin.ai/sessions/abc") == "Devin"
    assert detect_agent("dev", "", "codex/fix-x") is None and ambiguous(None, "codex/fix-x")
    assert detect_agent("dev", "[Codex Task](https://chatgpt.com/codex/tasks/1)", "codex/fix-x") == "OpenAI_Codex"

    prs = aidev("pull_request", ["agent", "user", "body"])
    prs["detected"] = [detect_agent(u, b) for u, b in zip(prs.user, prs.body)]
    print("recall per agent (detected as the right tool):")
    print((prs.detected == prs.agent).groupby(prs.agent).mean().round(3))
    print("detected as a different tool:", ((prs.detected != prs.agent) & prs.detected.notna()).sum())
