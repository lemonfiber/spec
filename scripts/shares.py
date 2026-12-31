"""Which repositories have a share in a goal — OPS-R103.

A tracker's `done` says that its own repository's share is built. A version's manifest
may name, under `[shares]`, every repository with a share in one of its goals; the goal
is then held open until each of them records it done. A goal it names none for is done where
one searched repository records it done and none records it in another state (OPS-R74).
"""

from __future__ import annotations

SHARES = "shares"


def of(data: dict) -> dict[str, list[str]]:
    """Each goal the manifest names repositories for, and those repositories."""
    return data.get(SHARES, {})


def faults(data: dict) -> list[str]:
    """What is wrong with the shares a manifest names: a goal it does not lock, or a
    value that is not a list of repositories, each named once."""
    named = of(data)
    if not isinstance(named, dict):
        return [f"{SHARES} is not a table of goals"]
    goals = set(data.get("goals", []))
    found = []
    for goal, repos in named.items():
        if goal not in goals:
            found.append(f"{SHARES} names {goal}, which is not one of its goals")
        if not (isinstance(repos, list) and repos and all(isinstance(repo, str) and repo for repo in repos)):
            found.append(f"{SHARES} names no list of repositories for {goal}")
        elif len(set(repos)) != len(repos):
            found.append(f"{SHARES} names a repository twice for {goal}")
    return found


def missing(named: dict[str, list[str]], recorded: dict[str, set[str]]) -> dict[str, list[str]]:
    """Each goal with the repositories that have a share in it and no row for it.

    `recorded` is each requirement with the repositories whose tracker holds a row for
    it, in whatever state. A repository nobody searched is in none of them, so it holds
    the goal open too."""
    lacking = {
        goal: [repo for repo in repos if repo not in recorded.get(goal, set())]
        for goal, repos in named.items()
    }
    return {goal: repos for goal, repos in lacking.items() if repos}
