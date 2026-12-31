#!/usr/bin/env python3
"""No version ships a requirement it has not finished — OPS-R54.

`gate.py` asks whether every locked goal is *satisfied*: cited by a merged commit
and ticked in the tracker. This asks the prior question about the same goals — is
each of them **built** — and answers it from the feature catalogue, which is where
the project records how far a thing has got.

It reads per requirement rather than per feature, and that is the whole of the
rule's mechanism. The first cut of this gate asked whether every *feature* a
version touches is finished, which is what OPS-R54's sentence used to say. Nothing
could satisfy it: partial locking is the norm here rather than the exception — 23
of 25 manifests lock only part of at least one feature, and `0.1.0` locks two of
B1's fifteen — so a feature spanning two versions can never be finished when the
first of them ships. The rule now asks about what a version actually carries.

Two states answer for the whole feature, and the tracker answers for the rest:

  planned, withdrawn  none of it is built, so no subset is
  building, built,    the tracker is asked, requirement by requirement, and a
  shipped             requirement it does not tick is not built

`built` and `shipped` used to answer for every requirement on their own. They
cannot: a requirement added to a finished feature is not built by being added,
and D6 and G5 said `shipped` while the decline address 0.17.0 locks in them was
built nowhere. `status_lint.py` refuses a finished feature with an unticked
requirement (OPS-R73); this asks the tracker anyway, so the gate does not rest on
that check having run.

A `planned` feature with ticked requirements is refused here even though
`gate.py` would pass them, because a catalogue calling a feature untouched and a
tracker calling its requirements done cannot both be right.

Two silences are refused rather than tolerated, because both would read as a pass:

  * a catalogue that reads as empty — a wrong working directory, a moved tree —
    would find no unfinished requirement and report success about nothing;
  * a `maturity` vocabulary that no longer holds the names this rule is written
    in, which is how a schema rename turns a gate off without touching it.

The tracker is every searched repository's `status.toml`, read from the
checkouts `--repo` names exactly as `gate.py` reads them, and `--status` adds a
tracker still kept as Markdown tables.

It also refuses a version touching a feature with a requirement no manifest in the
train locks. Nothing would ever ask about that requirement, and the only run in a
position to notice is one already looking at the feature. A tag is cut only where
the gate prints no error and no warning (OPS-R70), so this is a refusal naming each
requirement, not a warning beside a pass.

A requirement declared as waiting for a version is not such a hole: the list that
declares it is `check_goal_coverage.declared()`, read here rather than copied, so
one entry answers both gates and the entry that check refuses once it stops being
true stops excusing anything here too. Each one is named in the report with why it
waits. A requirement declared waiting that this version locks is held to built like
every other goal it locks; a declaration excuses only being locked nowhere.

Usage:
  check_no_stubs.py --version X.Y.Z --repo <name>=<path> [...]
                    [--status <IMPLEMENTATION-STATUS.md>] [--spec <dir>]

Every path is resolved against the working directory and has to lie inside it, as
`gate.py`'s are. `--spec` names the specification's checkout the catalogue and the
version manifests are read from, `.` where it is not given, so a release gate can
run this from the tree it tags with the same `--repo` list it hands `gate.py`.

Exit 0 = every requirement the version locks is built, and every requirement of the
features it touches is locked by some version; 1 = named ones are not; 2 = the
question could not be answered.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tomllib

import catalogue
import shares
from check_goal_coverage import declared
from gate import done_ids, load_shares, parse_repos, recorded, tracked_done, trackers, within_cwd
from manifest_repos import VERSIONS_DIR, manifest_for, unjudgeable
from patterns import REQ_DEF, REQ_RETIRED_ROW

#: Maturities that claim every requirement the feature defines, which the tracker
#: still answers for one requirement at a time.
FINISHED = ("built", "shipped")
#: Maturities that answer for none of them.
UNSTARTED = ("planned", "withdrawn")
#: The one that answers for some, and says nothing about which.
PARTWAY = "building"


def vocabulary_holds(known: set[str]) -> str | None:
    """Whether the catalogue still spells the states this rule is written in."""
    wanted = (*FINISHED, *UNSTARTED, PARTWAY)
    missing = [name for name in wanted if name not in known]
    if missing:
        return (
            f"the frontmatter schema's `maturity` no longer offers "
            f"{', '.join(missing)}, so this rule is written in words the "
            "catalogue does not use — OPS-R54 and the schema have to be "
            "reconciled before this can decide anything"
        )
    return None


def requirements_of(path: str) -> set[str]:
    """Every requirement a feature doc defines, headstones left out.

    A row kept only to retire a number is not a requirement, and OPS-R30 forbids
    one being a goal — so the orphan refusal below, which names requirements no
    manifest locks, would name every withdrawn number for ever and ask for the one
    thing no manifest is allowed to give. `check_goal_coverage` and
    `check_stageable` each made this mistake and each was fixed; this was the third
    reader of the same rows and the only one still counting them.
    """
    with open(path, encoding="utf-8") as doc:
        text = doc.read()
    return set(REQ_DEF.findall(text)) - set(REQ_RETIRED_ROW.findall(text))


def locked_everywhere() -> set[str]:
    """Every requirement any manifest in the train locks.

    Read across the whole directory rather than from the one manifest, because the
    question it answers is about the other manifests: a requirement no version
    locks is one no release gate will ever ask about, and the only place anybody
    would notice is a run that is already looking at the feature holding it.
    """
    found: set[str] = set()
    for path in VERSIONS_DIR.glob("*.toml"):
        if path.stem == "TEMPLATE":
            continue
        found.update(tomllib.loads(path.read_text(encoding="utf-8")).get("goals", []))
    return found


def unfinished(goals: list[str], front: dict, done: set[str]) -> list[str]:
    """Which of one feature's locked goals are not built, in the order given."""
    if front.get("maturity") in (*FINISHED, PARTWAY):
        return [goal for goal in goals if goal not in done]
    return list(goals)


def grouped(goals: list[str]) -> dict[str, list[str]]:
    """The goals by the feature each names, in first-seen order."""
    found: dict[str, list[str]] = {}
    for goal in goals:
        found.setdefault(goal.partition("-R")[0], []).append(goal)
    return found


def by_number(requirements: set[str]) -> list[str]:
    """Requirements in the order their numbers run, not the order their text sorts."""
    return sorted(requirements, key=lambda one: int(one.partition("-R")[2]))


def feature_lines(
    feature: str, locked: list[str], front: dict, defines: set[str], short: list[str]
) -> list[str]:
    """What one feature's locked goals come to: how many are built, and which are not."""
    scope = f"{len(locked)} of its {len(defines)}"
    built = len(locked) - len(short)
    summary = (
        f"  {'✗' if short else '✓'} {feature:4} "
        f"{front.get('maturity')!s:9} locks {scope:9} requirements, "
        f"{built} of them built   {front.get('title', '')}"
    )
    lines = [summary]
    if short:
        lines.append(f"      not built: {', '.join(short)}")
        if front.get("maturity") in FINISHED:
            lines.append(
                f"      the catalogue calls {feature} "
                f"`{front.get('maturity')}` and the tracker does not "
                "tick these, so it is `building` again (OPS-R73)"
            )
    return lines


def closing(
    elsewhere: list[str], orphans: list[str], stubs: list[str], waits: dict[str, list[str]]
) -> tuple[int, list[str]]:
    """The exit code, and the lines that end the report and say why."""
    lines: list[str] = []
    if elsewhere:
        lines.append("  · outside the feature catalogue, not OPS-R54's subject: " + ", ".join(elsewhere))
    for note, ids in waits.items():
        lines.append(f"  · locked by no manifest, declared waiting ({note}): {', '.join(ids)}")
    if orphans:
        lines.append("")
        lines.append(
            f"::error::not releasable — {len(orphans)} requirement(s) of the "
            "features this version touches are locked by no manifest in the "
            "train, so no release gate would ever ask about them; lock each in "
            f"a version: {', '.join(orphans)}"
        )
    if stubs:
        lines.append(
            f"\n::error::not releasable — {len(stubs)} requirement(s) this "
            f"version locks are not built: {', '.join(stubs)}"
        )
    if stubs or orphans:
        return 1, lines
    lines.append("\nno-stubs: every requirement this version locks is built.")
    return 0, lines


def verdict(
    goals: list[str],
    features: dict[str, dict],
    done: set[str],
    elsewhere_locked: set[str],
    waiting: dict[str, str],
) -> tuple[int, list[str]]:
    """The gate's exit code and the lines explaining it.

    Identifiers outside the feature namespaces are reported rather than dropped.
    `0.10.0` locks six `ARCH-R` goals, which name no feature and never could; a
    gate that passes over them in silence is one nobody can tell from a gate that
    looked at them and approved. `waiting` is each requirement declared as waiting
    for a version, with why; it excuses a requirement from being locked nowhere and
    from nothing else.
    """
    is_feature = re.compile(catalogue.id_pattern()).fullmatch
    lines: list[str] = []
    stubs: list[str] = []
    orphans: list[str] = []
    elsewhere: list[str] = []
    waits: dict[str, list[str]] = {}

    for feature, locked in grouped(goals).items():
        if not is_feature(feature):
            elsewhere.append(feature)
            continue
        front = features.get(feature)
        if front is None:
            print(
                f"::error::goal names {feature}, which the feature catalogue "
                "does not hold — the manifest and the catalogue disagree"
            )
            return 2, []
        defines = requirements_of(front["path"])
        short = unfinished(locked, front, done)
        stubs.extend(short)
        for one in by_number(defines - elsewhere_locked):
            if one in waiting:
                waits.setdefault(waiting[one], []).append(one)
            else:
                orphans.append(one)
        lines.extend(feature_lines(feature, locked, front, defines, short))

    code, ending = closing(elsewhere, orphans, stubs, waits)
    return code, lines + ending


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--repo", action="append", default=[], metavar="name=path")
    ap.add_argument("--status")
    ap.add_argument("--spec", default=".")
    args = ap.parse_args()

    if not (args.repo or args.status):
        print(
            "::error::no --repo and no --status, so there is no tracker to read and "
            "every requirement would be called unbuilt for want of looking"
        )
        return 2
    repos = parse_repos(args.repo) if args.repo else {}
    status = within_cwd(args.status) if args.status else None
    os.chdir(within_cwd(args.spec))

    path = manifest_for(args.version)
    if not path.is_file():
        print(f"::error::no manifest at {path}")
        return 2
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if problem := unjudgeable(data, path.name):
        print(f"::error::{problem}")
        return 2
    goals = data.get("goals", [])

    rows = trackers(repos)
    legacy: set[str] = set()
    if status is not None:
        if not status.is_file():
            print(f"::error::no tracker at {status}")
            return 2
        legacy = done_ids(status)
    done = tracked_done(rows, legacy) - shares.missing(load_shares(path), recorded(rows)).keys()

    features = catalogue.features()
    if not features:
        print(
            f"::error::no feature docs under {catalogue.FEATURE_DOCS} — run this "
            "from the specification's root"
        )
        return 2
    if complaint := vocabulary_holds(catalogue.enum("maturity")):
        print(f"::error::{complaint}")
        return 2

    code, lines = verdict(goals, features, done, locked_everywhere(), declared())
    if lines:
        print(f"no-stubs: {path.name} — the {len(goals)} requirements it locks\n")
        print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
