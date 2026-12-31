#!/usr/bin/env python3
"""Release readiness gate — OPS-R34, OPS-R74, OPS-R102, OPS-R103.

A version is releasable only when every locked goal is satisfied, and a goal is
satisfied only when BOTH hold:

  1. a merged commit in a searched repository cites its ID in a `Spec:` trailer,
     or the row recording it names the commit it landed in, and
  2. a searched repository's tracker records it done: a `[[requirement]]` row in
     the `status.toml` at that repository's root whose state is `done`
     (`status_check.py` has the format), and no searched repository's tracker
     records it in another state. A `partial` or `open` row in any of them holds
     the goal open, and the verdict names the repository holding it. Where the
     manifest names the repositories with a share in the goal (`shares.py`), each
     of them has such a row, and the verdict names every one that has none.

With `--words` it asks a third thing: that no such row is older than the words of
the requirement it records (`stale_done.py`). A version in flight is refused for one,
since its goals are frozen by then; one still being built has them named, so nobody
meets them first on the day of the tag.

Citation without a tick is work in flight; a tick without a citation is an
unauditable claim. Requiring both is the defence in depth OPS-R34 specifies.

Each searched repository's tracker is read from its checkout, so naming the
repositories is naming the trackers. `--status` reads a tracker still kept as
Markdown tables, which the binary's was until it moved to one row per
requirement; a done row there names its requirements in a column or a range like
`C1-R1..R12`, and may name its commit as ``landed in `<sha>` ``.

Usage:
  gate.py --manifest <versions/X.toml> \\
          --repo <name>=<path> [--repo <name>=<path> ...] \\
          [--status <path to IMPLEMENTATION-STATUS.md>] [--words <spec checkout, whole history>]

Exit 0 = every goal satisfied (releasable); 1 = goals unmet, a tracker row naming a
commit no searched history holds, or a done older than its words (each named); 2 = usage, or a tracker
that cannot be read.

**It warns of one thing**: a repository the version ships whose tracker is not read and
whose manifest does not say why (OPS-R104). A tag is cut only where the gate prints no
error and no warning (OPS-R70), so it holds the tag and leaves the verdict on the goals as
it is. Whatever else it finds wrong is an error that refuses the verdict: a row naming a
commit nobody has is a record nobody can check, whether or not the goal it names is met
another way.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import pathlib
import subprocess
import sys
import tomllib

import manifest_repos
import shares
import stale_done
import status_check
import tracker
from manifest_repos import unjudgeable
from paths import within_cwd
from patterns import CITE, IN_FLIGHT, LANDED, RANGE
from patterns import SPEC_TRAILER as TRAILER


def git(path: pathlib.Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def refuse_shallow(name: str, path: pathlib.Path, lost: str) -> None:
    if git(path, "rev-parse", "--is-shallow-repository").strip() != "false":
        print(f"::error::{name} is a shallow clone — {lost}")
        raise SystemExit(2)


def cited_ids(repo_paths: dict[str, pathlib.Path]) -> set[str]:
    """Every requirement ID cited in a `Spec:` trailer on any target repo."""
    found: set[str] = set()
    for name, path in repo_paths.items():
        # A truncated history can only lose citations, and it loses the oldest
        # first — so the verdict would drift as commits land, and a goal proven
        # once would come undone by unrelated work.
        refuse_shallow(name, path, "its oldest citations are missing")
        for trailer in TRAILER.findall(git(path, "log", "--format=%B")):
            found.update(CITE.findall(trailer))
    return found


def done_rows(status: pathlib.Path) -> list[tracker.Row]:
    """Every tracker row whose status column says finished.

    By column, because by line is a search of the text rather than a reading of
    the row: a `◐` row explaining that something is not done yet holds the tick
    character, and read that way it marks that something done. `tracker.py` has
    the four times this went wrong.

    A table with no status column is refused rather than skipped. Nothing in it
    can be told done from not-done, and a gate that stops looking reports
    success about the part it could read.
    """
    lines = status.read_text(encoding="utf-8").splitlines()

    for number in tracker.statusless(lines):
        print(
            f"::error::{status}:{number}: this table names no "
            f"{' or '.join(tracker.STATUS_COLUMNS)} column, so no row in it can be "
            "read as done or not done"
        )
        raise SystemExit(2)

    return [row for row in tracker.rows(lines) if row is not None and row.done]


def claimed(row: tracker.Row) -> set[str]:
    """Every ID a done row names, ranges expanded.

    The whole row, prose included, which is deliberate: a deliverable naming
    what it rests on is ordinary. `status_lint.unclaimed` is what refuses an ID
    on a ticked row that no ticked row claims in a column of its own.
    """
    found: set[str] = set(CITE.findall(row.line))
    for prefix, lo, hi in RANGE.findall(row.line):
        found.update(f"{prefix}-R{n}" for n in range(int(lo), int(hi) + 1))
    return found


def done_ids(status: pathlib.Path) -> set[str]:
    """IDs the tracker marks done — named directly or spanned by a range."""
    done: set[str] = set()
    for row in done_rows(status):
        done.update(claimed(row))
    return done


def trackers(repo_paths: dict[str, pathlib.Path]) -> list[status_check.Row]:
    """Every row of every searched repository's tracker.

    A repository keeping none contributes nothing and is named, so a run that
    found no tracker where one was expected says so. One that cannot be read
    stops the gate rather than being read as empty: a tracker nobody could read
    reports success about nothing.
    """
    rows: list[status_check.Row] = []
    for name, path in repo_paths.items():
        try:
            found = status_check.load(path, name)
        except status_check.Unreadable as broken:
            for line in str(broken).splitlines():
                print(f"::error::{line}")
            raise SystemExit(2) from broken
        if found is None:
            print(f"{name}: no tracker in the per-requirement shape")
            continue
        rows += found
    return rows


def holders(rows: list[status_check.Row]) -> dict[str, list[str]]:
    """Each requirement a searched tracker records in a state other than done, and
    the repositories recording it so."""
    held: dict[str, list[str]] = {}
    for row in rows:
        if not row.done:
            held.setdefault(row.id, []).append(row.repo)
    return held


def tracked_done(rows: list[status_check.Row], legacy: set[str] | None = None) -> set[str]:
    """Requirements recorded done, by a per-requirement tracker or on the Markdown
    tracker's done rows (`legacy`), and recorded in no other state by any searched
    tracker: one repository's `partial` holds open what another records done."""
    return ({row.id for row in rows if row.done} | (legacy or set())) - holders(rows).keys()


def recorded(rows: list[status_check.Row]) -> dict[str, set[str]]:
    """Each requirement with the repositories whose tracker holds a row for it."""
    found: dict[str, set[str]] = {}
    for row in rows:
        found.setdefault(row.id, set()).add(row.repo)
    return found


def tracked_landed(
    rows: list[status_check.Row], repo_paths: dict[str, pathlib.Path]
) -> tuple[set[str], list[str]]:
    """Done requirements whose row names a commit in its own repository's history,
    and a fault for each done row naming one that history does not hold.

    Checked against the repository the row sits in, which is the only one a
    commit it names can be in: the same rule `landed_ids` applies to a Markdown
    row, scoped to where the row was written.
    """
    landed: set[str] = set()
    faults: list[str] = []
    for row in rows:
        if not (row.done and row.landed):
            continue
        if reachable(repo_paths[row.repo], row.landed):
            landed.add(row.id)
        else:
            faults.append(
                f"{row.repo} records {row.id} as landed in {row.landed}, and "
                "its history has no such commit: name the commit it merged as "
                "on that repository's main, or drop `landed` from the row"
            )
    return landed, faults


def landed_ids(status: pathlib.Path, repo_paths: dict[str, pathlib.Path]) -> tuple[set[str], list[str]]:
    """IDs on a done row that names the merged commit which finished them.

    The narrow way out of a real dead end. A merged commit cannot gain a `Spec:`
    trailer, so a change that closed several requirements under one trailer leaves
    the rest uncitable for ever — and a later commit citing them without advancing
    them is precisely the unauditable claim the two arms exist to refuse.

    So a row may name the commit instead, and the naming is **checked**: the sha has
    to resolve to a commit that is an ancestor of a searched repository's head. A row
    naming something that is not in the history carries nothing and is a fault, which
    is what keeps this from becoming a way to tick anything by writing eight
    characters.

    `git show <sha>` is the audit. That is the whole of why it is a commit rather
    than a pull request number: one can be checked here, offline, against the
    artefact itself; the other is a question for the forge.
    """
    landed: set[str] = set()
    faults: list[str] = []
    for row in done_rows(status):
        shas = LANDED.findall(row.line)
        if not shas:
            continue
        if not any(reachable(path, sha) for sha in shas for path in repo_paths.values()):
            faults.append(
                f"{status} names {', '.join(shas)} as where a done row's goals "
                "landed, and no searched repository has that commit: name the "
                "merged commit, or drop it from the row"
            )
            continue
        landed.update(claimed(row))
    return landed, faults


def reachable(path: pathlib.Path, sha: str) -> bool:
    """Whether this repository holds that commit, in the history it has now."""
    try:
        git(path, "merge-base", "--is-ancestor", sha, "HEAD")
    except subprocess.CalledProcessError:
        return False
    return True


def load_goals(manifest: pathlib.Path) -> list[str]:
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    if problem := unjudgeable(data, str(manifest)):
        print(f"::error::{problem}")
        raise SystemExit(2)
    return data.get("goals", [])


def load_shares(manifest: pathlib.Path) -> dict[str, list[str]]:
    """The repositories the manifest names for each goal, refusing a table that cannot
    be read as that."""
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    if wrong := shares.faults(data):
        for one in wrong:
            print(f"::error::{manifest}: {one}")
        raise SystemExit(2)
    return shares.of(data)


def parse_repos(specs: list[str]) -> dict[str, pathlib.Path]:
    """Where citations are read from, refusing a run that names nowhere.

    A gate handed no repository finds no trailer anywhere and calls every goal
    uncited — a full sheet of refusals that reads as work nobody has done, from a
    run that never looked. `load_goals` refuses an empty goal set not marked
    stable for the same reason, and the asymmetry was the hole: a manifest locking
    nothing could not be answered, and a search of nothing could.
    """
    if not specs:
        print(
            "::error::no --repo given, so there is nowhere to read citations from "
            "and every goal would be called unmet for want of looking"
        )
        raise SystemExit(2)
    repos: dict[str, pathlib.Path] = {}
    for spec in specs:
        if "=" not in spec:
            print(f"::error::--repo wants name=path, got {spec!r}")
            raise SystemExit(2)
        name, _, raw = spec.partition("=")
        repos[name] = within_cwd(raw)
    return repos


def evaluate(
    goals: list[str],
    cited: set[str],
    done: set[str],
    landed: set[str] | None = None,
    held: dict[str, list[str]] | None = None,
    missing: dict[str, list[str]] | None = None,
) -> list[dict]:
    """Each goal's two arms, which way the first of them was satisfied, and the
    repositories whose tracker holds it open, or that have a share in it and no row.

    `landed` is kept apart from `cited` in the result rather than folded into it, so
    a reader can see which goals rest on the exception. An exception nobody can count
    is one that spreads.
    """
    landed = landed or set()
    held = held or {}
    missing = missing or {}
    return [
        {
            "id": g,
            "cited": g in cited or g in landed,
            "by": "trailer" if g in cited else ("landed" if g in landed else None),
            "done": g in done and g not in missing,
            "held_in": held.get(g, []),
            "missing_in": missing.get(g, []),
        }
        for g in goals
    ]


def render_human(name: str, repos: list[str], results: list[dict]) -> None:
    print(f"gate: {name} — {len(results)} goals across {', '.join(repos)}\n")
    for r in results:
        ok = r["cited"] and r["done"]
        how = {"trailer": "yes    ", "landed": "landed ", None: "NO     "}[r.get("by")]
        held = f"  held open by {', '.join(r['held_in'])}" if r.get("held_in") else ""
        held += f"  no row in {', '.join(r['missing_in'])}" if r.get("missing_in") else ""
        print(
            f"  {'✓' if ok else '✗'} {r['id']:12}  cited={how} tracked-done={'yes' if r['done'] else 'NO '}{held}"
        )


def older_than_words(
    a: argparse.Namespace, manifest: pathlib.Path, rows: list, repos: dict[str, pathlib.Path]
) -> tuple[list[str], bool]:
    """Each done row older than its requirement's words, each entry that cannot settle
    one, and whether the version is far enough along to be refused for them."""
    if not a.words:
        return [], False
    spec = within_cwd(a.words)
    refuse_shallow("the specification", spec, "when its words last changed cannot be told")
    found, faults = stale_done.stale(spec, load_goals(manifest), rows, repos)
    status = tomllib.loads(manifest.read_text(encoding="utf-8")).get("status")
    return [str(one) for one in found] + faults, status in IN_FLIGHT


def say_what_is_not_read(manifest: pathlib.Path) -> None:
    """Each repository the version ships whose tracker nothing here reads: with the reason
    its manifest gives, or as a warning where it gives none (OPS-R104)."""
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    if not manifest_repos.owes_reading(data):
        return
    for name, reason in manifest_repos.not_read(data).items():
        print(f"{name}: not read, {reason}")
    registry = tomllib.loads(manifest_repos.REGISTRY.read_text(encoding="utf-8"))
    missing = manifest_repos.unread(data, registry)
    if missing:
        print(
            f"::warning::{len(missing)} repositories {manifest.name} ships are not read, "
            f"and it does not say why (OPS-R104): {', '.join(missing)}"
        )


def judge(
    a: argparse.Namespace,
) -> tuple[pathlib.Path, list[str], list[dict], list[str], list[str], bool]:
    """The manifest, the repositories searched, each goal's two arms, every tracker row
    naming a commit no searched history holds, and every done older than its words with
    whether that refuses the version."""
    manifest = within_cwd(a.manifest)
    named = load_shares(manifest)
    repos = parse_repos(a.repo)
    say_what_is_not_read(manifest)
    rows = trackers(repos)
    legacy: set[str] = set()
    landed, faults = tracked_landed(rows, repos)
    if a.status:
        status = within_cwd(a.status)
        legacy = done_ids(status)
        more, wrong = landed_ids(status, repos)
        landed |= more
        faults += wrong
    done = tracked_done(rows, legacy)
    goals = load_goals(manifest)
    lacking = shares.missing(named, recorded(rows))
    results = evaluate(goals, cited_ids(repos), done, landed, holders(rows), lacking)
    print(f"{len(goals) - len(named)} of {len(goals)} goals name no repository with a share (OPS-R103)")
    stale, refused = older_than_words(a, manifest, rows, repos)
    return manifest, list(repos), results, faults, stale, refused


def say_what_refuses(unmet: list[str], faults: list[str], stale: list[str], refused: bool) -> None:
    """Each fault and each done older than its words, then what keeps the version from
    being released."""
    for fault in faults:
        print(f"::error::{fault}")
    for one in stale:
        print(f"::error::{one}" if refused else f"stale: {one}")
    if unmet:
        print(f"\n::error::not releasable — {len(unmet)} goal(s) unmet: {', '.join(unmet)}")
    if faults:
        print(
            f"\n::error::not releasable — {len(faults)} tracker row(s) name a commit "
            "no searched history holds"
        )
    if stale and refused:
        print(f"\n::error::not releasable — {len(stale)} done row(s) older than their words")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--repo", action="append", default=[], metavar="name=path")
    ap.add_argument("--status")
    ap.add_argument("--words")
    ap.add_argument("--format", choices=("human", "json"), default="human")
    a = ap.parse_args()

    # In JSON, standard output is the verdict a reader parses and nothing else, so
    # what the reading says on the way goes to standard error.
    said = sys.stderr if a.format == "json" else sys.stdout
    with contextlib.redirect_stdout(said):
        manifest, searched, results, faults, stale, refused = judge(a)
    unmet = [r["id"] for r in results if not (r["cited"] and r["done"])]
    releasable = not (unmet or faults or (stale and refused))

    if a.format == "json":
        for fault in faults:
            print(f"::error::{fault}", file=sys.stderr)
        for one in stale:
            print(f"stale: {one}", file=sys.stderr)
        print(
            json.dumps(
                {
                    "version": manifest.stem,
                    "releasable": releasable,
                    "goals": results,
                    "faults": faults,
                    "stale": stale,
                }
            )
        )
        return 0 if releasable else 1

    render_human(manifest.name, searched, results)
    say_what_refuses(unmet, faults, stale, refused)
    if not releasable:
        return 1
    print("\ngate: releasable — every goal satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
