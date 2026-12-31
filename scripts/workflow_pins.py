#!/usr/bin/env python3
"""A pin on a shared workflow says how far behind it is — Q-R68.

Every repository that runs one of this repository's reusable workflows pins it
to an exact commit. Q-R68 has a check fail a pull request where such a pin is
behind, naming the commits it has not taken, once a commit it has not taken has
been on `main` for longer than the window `pin_window.py` holds. Until then the
commit is a warning naming it and the hour it becomes a refusal: the release
train's bump takes it in that time, and a repository taking two pins at once is
not left with two bumps each red on the pin only the other moves.

**What a pin holds.** The workflow file, the workflows it calls from this
repository, the scripts they run and the modules those import from beside them.
Every one of these workflows checks this repository out at the commit it was
called at and runs its scripts from there, so a change to `spec_check.py`
reaches a consumer when its pin moves. A pin is measured against the history of
those files and nothing else. Measured against the default branch instead,
every pin in the organisation is behind for most of every day, and a check that
is always red is a check that stops being required.

**Dependabot needs a version to compare.** Its `github-actions` updater proposes
a bump when a newer tag exists; a pin whose trailing comment names no tag gives
it nothing to be newer than. `publish-pin-tag.yml` cuts the tag that makes the
comparison possible, and the comment beside each pin is what carries it.
"""

from __future__ import annotations

import ast
import pathlib
import re
import subprocess
import sys
import time
from typing import NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).parent))

import pin_window

# `uses: lemonfiber/spec/.github/workflows/<name>.yml@<sha>`, with whatever
# comment follows. Only this repository's workflows: a pin on somebody else's
# action is Dependabot's business and it can do that one.
PIN = re.compile(
    r"uses:\s*lemonfiber/spec/\.github/workflows/(?P<workflow>[\w.-]+\.yml)@(?P<sha>[0-9a-f]{40})"
)

# Any call of one of this repository's workflows, whatever follows the `@`. A
# branch, a tag, or a placeholder a template left behind names no commit, and a
# call naming none runs whatever that name points at on the day it runs (Q-R56).
# A step's or a job's own key only: a comment showing how a call is written is
# not one.
CALL = re.compile(
    r"(?m)^[ \t]*(?:-[ \t]*)?uses:\s*lemonfiber/spec/\.github/workflows/"
    r"(?P<workflow>[\w.-]+\.yml)@(?P<ref>[^\s#]*)"
)

# A script a workflow runs out of this repository's checkout, however the path to
# it starts: `.spec-tooling/scripts/x.py`, `"$scripts/x.py"`, or this repository's
# own `scripts/x.py`.
SCRIPT = re.compile(r"(?<![\w.-])scripts/(?P<name>[\w-]+\.py)\b")

# Another of this repository's workflows that a workflow calls, which runs from
# the same commit.
CALLED = re.compile(r"uses:\s*\./\.github/workflows/(?P<name>[\w.-]+\.ya?ml)")

# A commit, as a revision this hands to `git`: forty hex characters and the whole
# of the string.
#
# Nothing today can reach `git` failing it — the pattern above matches only such
# a string, and `rev-parse` answers only with one. It is here because an argument
# beginning with `-` is an *option* to git rather than a revision, and the
# distance between "no caller does that" and "no caller can" is one line.
REVISION = re.compile(r"\A[0-9a-f]{40}\Z")

# How many commit subjects a refusal prints before it stops. A pin fifty-seven
# behind would otherwise bury its own message, and the point of naming them is
# that somebody reads them.
NAMED = 10


class Missed(NamedTuple):
    """One commit a pin has not taken: when it reached `main`, and how it is named."""

    committed: int
    line: str


def clock() -> int:
    """The time a run measures the window against, in seconds since the epoch."""
    return int(time.time())


def pins_in(text: str) -> list[tuple[str, str]]:
    """Every pin on one of this repository's workflows, as (workflow, sha)."""
    return [(m.group("workflow"), m.group("sha")) for m in PIN.finditer(text)]


def pins_under(root: pathlib.Path) -> dict[tuple[str, str], list[str]]:
    """The same across a repository's workflows, against the files naming each.

    Keyed by the pin rather than by the file, because a repository pins the same
    revision in several places and a refusal repeating itself once per file is
    one somebody stops reading.
    """
    found: dict[tuple[str, str], list[str]] = {}

    for path in sorted(root.glob(".github/workflows/*.yml")):
        for pin in pins_in(path.read_text(encoding="utf-8")):
            found.setdefault(pin, []).append(str(path))

    return found


def unpinned_under(root: pathlib.Path) -> list[str]:
    """Every call of one of this repository's workflows naming no commit, as `file: workflow@ref`."""
    return [
        f"{path}: {call.group('workflow')}@{call.group('ref')}"
        for path in sorted(root.glob(".github/workflows/*.yml"))
        for call in CALL.finditer(path.read_text(encoding="utf-8"))
        if not REVISION.match(call.group("ref"))
    ]


def _git(spec: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    """One read-only git command inside a checkout, addressed by absolute path.

    Resolved rather than passed through. A relative path is the ordinary case and
    fine either way; one beginning with `-` is an option to git rather than a
    directory, and resolving it makes it neither. The arguments after it are this
    file's own words and the revisions `REVISION` has already vouched for.
    """
    return subprocess.run(
        ["git", "-C", str(spec.resolve()), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def imported(source: str) -> set[str]:
    """The top-level module of every import in a script, wherever in it the import sits."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def held_by(spec: pathlib.Path, head: str, workflow: str) -> list[str]:
    """Every file a pin on `workflow` holds, as `head` has them.

    The workflow, the workflows it calls from here, the scripts any of them
    runs, and the modules beside those scripts that they import, followed to
    the end. A workflow or script `head` does not hold is still named, so a
    pin on one that was taken away is measured by the commit that took it; an
    import `head` does not hold beside the script is somebody else's module.
    """
    held: list[str] = []
    waiting = [(f".github/workflows/{workflow}", True)]
    while waiting:
        path, named = waiting.pop()
        if path in held:
            continue
        shown = _git(spec, "show", f"{head}:{path}")
        if shown.returncode != 0:
            if named:
                held.append(path)
            continue
        held.append(path)
        if path.endswith(".py"):
            waiting.extend((f"scripts/{name}.py", False) for name in imported(shown.stdout))
        else:
            waiting.extend((f"scripts/{m.group('name')}", True) for m in SCRIPT.finditer(shown.stdout))
            waiting.extend(
                (f".github/workflows/{m.group('name')}", True) for m in CALLED.finditer(shown.stdout)
            )
    return held


def commits_between(spec: pathlib.Path, pin: str, head: str, workflow: str) -> list[Missed] | None:
    """The commits `head` has and `pin` does not that changed what a pin on `workflow` holds.

    Narrowed to the files `held_by` names, because those are the whole of what
    a pin holds: the workflow runs its scripts from the commit it was called
    at, so a change to one reaches a consumer only when its pin moves. A pin
    behind by commits that cannot reach it is current, and a check that called
    it stale would be red on every pull request in the organisation for most
    of every day — which is how a check stops being required.

    `None` where the question could not be asked — a shallow checkout, a pin that
    is not a commit in this repository at all, or a pair that are not revisions.
    A gate that cannot ask is not a gate that passed, and the caller says so
    rather than reporting nothing.
    """
    if not (REVISION.match(pin) and REVISION.match(head)):
        return None

    asked = _git(
        spec,
        "log",
        "--no-color",
        "--format=%ct %h %s",
        f"{pin}..{head}",
        "--",
        *held_by(spec, head, workflow),
    )

    if asked.returncode != 0:
        return None

    return [
        Missed(int(committed), line)
        for committed, _, line in (said.partition(" ") for said in asked.stdout.splitlines() if said.strip())
    ]


def refusal(workflow: str, where: list[str], missed: list[str]) -> str:
    """What one stale pin says, including what it is holding back."""
    named = missed[:NAMED]
    more = len(missed) - len(named)

    behind = (
        f"::error::{workflow}, or a script it runs, has changed {len(missed)} time(s) "
        f"since the commit pinned in {', '.join(where)}."
    )

    said = [behind, "  It has not taken:", *(f"    {line}" for line in named)]

    if more:
        said.append(f"    … and {more} more, not listed here.")

    return "\n".join(said)


def waiting(workflow: str, where: list[str], missed: list[Missed]) -> str:
    """What one pin behind by commits still inside the window says, and when it becomes a refusal."""
    first = min(one.committed for one in missed)
    said = refusal(workflow, where, [one.line for one in missed]).replace("::error::", "::warning::", 1)
    return (
        f"{said}\n  Each has been on main for less than {pin_window.HOURS} hours; this pin is "
        f"refused from {pin_window.refused_at(first)} (Q-R68)."
    )


def head_of(spec: pathlib.Path) -> str | None:
    """The commit this repository's default branch is at, as the checkout has it.

    `None` where there is no checkout to ask, which is the first thing this runs
    and the first way it can be unable to answer.
    """
    if not spec.is_dir():
        return None

    asked = _git(spec, "rev-parse", "HEAD")

    return asked.stdout.strip() if asked.returncode == 0 else None


def main() -> int:
    root = pathlib.Path(".")
    spec = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".spec-canonical")

    unpinned = unpinned_under(root)
    if unpinned:
        print("\n".join(f"::error::{call} names no commit." for call in unpinned))
        print(
            "\nPin each call named above to the forty-character commit a tag of "
            "lemonfiber/spec carries, with that tag as its trailing comment (Q-R56)."
        )
        return 1

    head = head_of(spec)
    if head is None:
        print(f"::error::no spec checkout at {spec}, so no pin was checked.")
        return 2

    pinned = pins_under(root)
    if not pinned:
        print("no reusable workflow of this repository is pinned here; nothing to check")
        return 0

    now = clock()
    stale: list[str] = []
    warned: list[str] = []
    for (workflow, sha), where in sorted(pinned.items()):
        missed = commits_between(spec, sha, head, workflow)

        if missed is None:
            # A pin this checkout cannot resolve. Loud, and code 2: it is a
            # shallow clone or a commit that was rewritten away, and either is
            # this side's fault rather than the contributor's.
            print(
                f"::error::cannot resolve {sha[:8]} against the spec checkout at {spec}. "
                "A shallow clone cannot answer how far behind a pin is, and a gate "
                "that could not ask must not report that it asked."
            )
            return 2

        if any(not pin_window.waits(one.committed, now) for one in missed):
            stale.append(refusal(workflow, where, [one.line for one in missed]))
        elif missed:
            warned.append(waiting(workflow, where, missed))

    if warned:
        print("\n".join(warned))

    if stale:
        print("\n".join(stale))
        print(
            f"\nBump each pin named above to {head}, and set the trailing comment to "
            "the tag that revision carries. A pin holds its workflow and the scripts it "
            "runs, which are checked out at the pinned commit, so only a pin whose "
            "workflow or scripts have moved is named here, once one of those commits "
            f"has been on main for {pin_window.HOURS} hours (Q-R68)."
        )
        return 1

    if warned:
        print(
            f"\nEvery pin named above is behind only by commits on main for less than "
            f"{pin_window.HOURS} hours, which the release train's bump takes before then (Q-R68)."
        )
        return 0

    print(f"every pin holds the newest revision of the workflow it names and its scripts ({head[:8]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
