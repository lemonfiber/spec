#!/usr/bin/env python3
"""A `done` older than the requirement's own words is not a done — OPS-R102.

A requirement's words grow and the row that records it keeps its old `done`, so a
goal reads as met by work that never had the new words in front of it. For each goal
a searched repository records `done`, the row is read as it stands and as it stood
when the words last changed. One that reads the same in both was judged against
other words, and is stale.

Two things settle a stale row:

  * the row changes, as it does in the pull request that brings the new evidence;
  * somebody reads the evidence there again and finds that it holds the new words
    too, and `70-operations/still-met.toml` says so:

        [[met]]
        id    = "B1-R4"
        repo  = "lemonfiber"
        words = "3f2a90c41b7de885"
        read  = "crates/lemonfiber/src/start.rs::a_start_names_what_waits"
        why   = "the test already waited for the second service the words now name"

    `words` is the digest of the words that were read, so the entry stops counting
    once they change again. `read` names the test or the code that was read, and has
    to be there: an entry that only says a requirement is met is refused.

The address behind a link and white space are no words: a page that moved changes
nothing a repository promised.

What it cannot see: a row somebody changed for another reason counts as looked at
again. And code that landed before the words that ask for it is named here although it
holds them, which is what an entry is for.

`gate.py` refuses a version in flight for a stale row. The nightly report asks the same
of the version after the last released one, whose goals can still move:

  stale_done.py --repo <name>=<checkout, whole history> [--repo ...]

Run from the spec checkout, which holds its whole history. Prints Markdown. Exit 0 =
asked, whatever was found; 2 = it could not be.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass

import status_check
from paths import within_cwd
from patterns import ordered

#: Where requirements are defined.
PAGES = ("10-functional", "20-architecture", "30-repos", "70-operations")

#: The entries that settle a stale row by reading it again.
STILL_MET = pathlib.Path("70-operations/still-met.toml")

#: The states of a version nobody works on any more.
OVER = ("released", "yanked")

FIELDS = ("id", "repo", "words", "read", "why")

ROW = re.compile(r"^\|\s*\*\*([A-Z]+\d*-R\d+)\*\*\s*\|(.*)$")
ADDRESS = re.compile(r"\]\([^)]*\)")
DIGEST_LENGTH = 16


@dataclass(frozen=True)
class Stale:
    """One goal a repository records done on a row older than its words."""

    id: str
    repo: str
    words: str
    changed: str

    def __str__(self) -> str:
        return (
            f"{self.id}: {self.repo} records it done on a row from before its words changed "
            f"in {self.changed}. Change the row with the evidence that holds them, or name "
            f"what was read again in {STILL_MET}, for words {self.words}"
        )


def git(path: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, text=True, check=True
    ).stdout


def plain(words: str) -> str:
    """A row's words without the addresses its links lead to and its white space."""
    return " ".join(ADDRESS.sub("]", words).split())


def digest(words: str) -> str:
    return hashlib.sha256(plain(words).encode()).hexdigest()[:DIGEST_LENGTH]


def last_changed(spec: pathlib.Path) -> dict[str, tuple[int, str, str]]:
    """When each requirement's words last changed on the spec's own line of history,
    in which commit, and the digest of what they became.

    Read newest first, and one commit at a time: a row that moved to another page
    leaves one file and joins another in the same commit, with the same words.
    """
    found: dict[str, tuple[int, str, str]] = {}
    head: tuple[int, str] | None = None
    before: dict[str, str] = {}
    after: dict[str, str] = {}

    def settle() -> None:
        for ident, words in after.items():
            if head and ident not in found and digest(words) != before.get(ident):
                found[ident] = (*head, digest(words))

    log = git(
        spec, "log", "--first-parent", "-m", "-p", "-U0", "--format=commit %ct %h", "--", *PAGES
    )
    for line in log.splitlines():
        if line.startswith("commit "):
            settle()
            _, when, sha = line.split()
            head, before, after = (int(when), sha), {}, {}
        elif line[:1] in "+-" and (row := ROW.match(line[1:])):
            if line[0] == "+":
                after[row[1]] = row[2]
            else:
                before[row[1]] = digest(row[2])
    settle()
    return found


def rows_at(path: pathlib.Path, when: int) -> dict[str, dict]:
    """Every row of a repository's tracker as it stood at a moment, by identifier.

    One that kept no tracker yet had no rows. One written in a shape this cannot read
    is read as none as well: every row it holds now was then written since.
    """
    commit = git(path, "rev-list", "-1", "--first-parent", f"--before={when}", "HEAD").strip()
    if not commit:
        return {}
    found: dict[str, dict] = {}
    names = git(
        path, "ls-tree", "-r", "--name-only", commit, "--", "status.toml", "status"
    ).splitlines()
    for name in names:
        try:
            tables = tomllib.loads(git(path, "show", f"{commit}:{name}")).get("requirement", [])
        except tomllib.TOMLDecodeError:
            continue
        found.update({t["id"]: t for t in tables if isinstance(t, dict) and "id" in t})
    return found


def same(row: status_check.Row, then: dict | None) -> bool:
    return then is not None and (
        row.state,
        row.evidence,
        row.landed,
    ) == (then.get("state"), tuple(then.get("evidence", [])), then.get("landed"))


def holds(repo: pathlib.Path, read: str) -> bool:
    """Whether what an entry says was read is there, the test it names included."""
    name, _, text = read.partition("::")
    target = repo / name
    if not target.resolve().is_relative_to(repo.resolve()) or not target.is_file():
        return False
    return text in target.read_text(encoding="utf-8")


def read_again(
    spec: pathlib.Path, repos: dict[str, pathlib.Path]
) -> tuple[set[tuple[str, str, str]], list[str]]:
    """What was read again and found met, as requirement, repository and digest, and
    what is wrong with the entries that say so."""
    source = spec / STILL_MET
    if not source.is_file():
        return set(), []
    settled: set[tuple[str, str, str]] = set()
    faults: list[str] = []
    data = tomllib.loads(source.read_text(encoding="utf-8"))
    for number, entry in enumerate(data.get("met", []), start=1):
        here = f"{STILL_MET}, entry {number}"
        missing = [f for f in FIELDS if not str(entry.get(f, "")).strip()]
        if missing or set(entry) - set(FIELDS):
            faults.append(f"{here}: takes {', '.join(FIELDS)}, each with something in it")
            continue
        repo = repos.get(entry["repo"])
        if repo is None:
            continue
        if not holds(repo, entry["read"]):
            faults.append(f"{here}: {entry['repo']} holds no {entry['read']}, so nothing was read")
            continue
        settled.add((entry["id"], entry["repo"], entry["words"]))
    return settled, faults


def stale(
    spec: pathlib.Path,
    goals: list[str],
    rows: list[status_check.Row],
    repos: dict[str, pathlib.Path],
) -> tuple[list[Stale], list[str]]:
    """Every goal recorded done on a row older than its words, and every entry that
    cannot settle one."""
    settled, faults = read_again(spec, repos)
    changed = last_changed(spec)
    wanted = set(goals)
    then: dict[tuple[str, int], dict[str, dict]] = {}
    found = []
    for row in rows:
        if not row.done or row.id not in wanted or row.id not in changed:
            continue
        when, sha, words = changed[row.id]
        if (row.id, row.repo, words) in settled:
            continue
        key = (row.repo, when)
        if key not in then:
            then[key] = rows_at(repos[row.repo], when)
        if same(row, then[key].get(row.id)):
            found.append(Stale(row.id, row.repo, words, sha))
    return found, faults


def next_version() -> dict | None:
    """The first version in train order that is not out yet."""
    found = [
        tomllib.loads(path.read_text(encoding="utf-8"))
        for path in pathlib.Path("70-operations/versions").glob("*.toml")
        if path.stem != "TEMPLATE"
    ]
    waiting = [one for one in found if one.get("status") not in OVER and one.get("goals")]
    return min(waiting, key=lambda one: ordered(one["version"]), default=None)


def report(version: str, found: list[Stale], faults: list[str]) -> str:
    lines = [f"## Done in {version}, on a row older than its words", ""]
    lines += [f"- {one}" for one in [*found, *faults]] or ["Nothing."]
    return "\n".join([*lines, ""])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", action="append", required=True, metavar="name=path")
    args = parser.parse_args()
    repos = {name: within_cwd(raw) for name, _, raw in (one.partition("=") for one in args.repo)}
    version = next_version()
    if version is None:
        print("No version is waiting, so there is nothing to ask this of.")
        return 0
    searched = {name: repos[name] for name in version.get("satisfied_in", []) if name in repos}
    try:
        rows = [row for name, path in searched.items() for row in status_check.load(path, name) or []]
        found, faults = stale(pathlib.Path(), version["goals"], rows, searched)
    except (
        status_check.Unreadable,
        subprocess.CalledProcessError,
        tomllib.TOMLDecodeError,
    ) as broken:
        print(f"::error::{broken}", file=sys.stderr)
        return 2
    print(report(version["version"], found, faults))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
