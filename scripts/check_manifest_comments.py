#!/usr/bin/env python3
"""A version's reasons say why a goal is in it, never how far it has got, and stand on one page.

Where a goal stands is the trackers' to say, and the release gate reads it there
(OPS-R74). A comment that says it as well is a second record of the same fact,
typed by hand into a file nothing compares with the work, and it goes stale the
day the work moves: 0.18.0's comment listed which architecture rows were built,
cited, part met and not met, and by the time anyone read it most of the list
was wrong.

So a reason is refused for a sentence that names a requirement and says it is
built, met, done or partial, or that names where one landed. The list is narrow
on purpose, because the same words have other uses a manifest needs:

  * `built on`, `built against`, `built from` and `built upon` say what a thing
    rests on, not whether it is finished;
  * a sentence that names no requirement is about something else — "the web
    surface is where these are built" says where work happens.

The reasons stand on `<version>-why.md` beside the manifest. A manifest whose version is
not released carries none of its own, so there is one place for them: its comment lines
say how many goals it locks, where the page is and what writes `[pins]`, and nothing
else. After a value stands no comment, but for the name the roadmap gives the milestone. A
manifest released before the page existed keeps its reasons as comments.

Usage:  check_manifest_comments.py [--root PATH]
Exit 0 = every reason is in its place and none states progress; 1 = named ones do not;
2 = no manifest is there, or PATH is outside the working directory.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tomllib

from paths import within_cwd
from patterns import CITE

VERSIONS = "70-operations/versions"

#: What the page of reasons is called, beside the manifest of its version.
PAGE = "-why.md"
#: The states after which a manifest is a record and is left as it is.
RELEASED = frozenset({"released", "yanked"})
#: The comment lines a manifest not yet released may carry, but for the one naming its page.
KEPT = re.compile(
    r"\d+ goals(?:\.|, seeded from the roadmap milestones? this version serves;)"
    r"|frozen at stage-version \(OPS-R30\)\."
    r"|\[pins\] is written by release-finalize at publish \(OPS-R35\); left out while planned\."
)
#: Where the milestones are named, and how: `## M11 — Ecosystem glue`.
ROADMAP = "00-overview/roadmap.md"
MILESTONE = re.compile(r"^## (?P<id>M\d+) — (?P<name>.+)$", re.MULTILINE)
#: A line with a comment after what it says, a `#` inside a string not being one.
AFTER = re.compile(r"""(?P<said>(?:[^"'#]|"(?:\\.|[^"\\])*"|'[^']*')*)#(?P<words>.*)""")
#: A requirement said to be in a state: `is built`, `are not met`, `is part met`.
STATE = re.compile(
    r"\b(?:is|are|was|were)\s+(?:(?:not|now|already|all|both|part|partly|partially)\s+)*"
    r"(?P<word>built|met|done|partial)\b(?!\s+(?:on|against|from|upon)\b)",
    re.IGNORECASE,
)
#: Where a requirement landed, which is a tracker row's `landed`.
LANDED = re.compile(r"\blanded\s+in\b", re.IGNORECASE)
#: How much of a sentence a refusal quotes.
QUOTED = 160
#: Where one sentence ends and the next begins, inside a comment block.
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`(])")


def blocks(text: str) -> list[list[tuple[int, str]]]:
    """Each run of comment lines, as (line number, the comment's words) pairs."""
    found: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    for number, line in enumerate([*text.splitlines(), ""], start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            current.append((number, stripped.lstrip("#").strip()))
        elif current:
            found.append(current)
            current = []
    return found


def reasons(page: str) -> list[list[tuple[int, str]]]:
    """Each paragraph and each list item of a page, as `blocks` gives a manifest's comments."""
    found: list[list[tuple[int, str]]] = []
    fresh = True
    for number, line in enumerate(page.splitlines(), start=1):
        stripped = line.strip()
        if stripped and (fresh or stripped.startswith("- ")):
            found.append([])
        if stripped:
            found[-1].append((number, stripped.removeprefix("- ")))
        fresh = not stripped
    return found


def named(version: str) -> str:
    """The comment line that says where a version's reasons are."""
    return f"Why it holds what it holds is on {version}{PAGE}, and never here (OPS-R79)."


def behind(path: pathlib.Path, text: str, milestones: dict[str, str]) -> list[str]:
    """Each comment that follows a value, but for the milestone's own name."""
    faults = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = AFTER.fullmatch(line)
        if not match or not match["said"].strip():
            continue
        words = match["words"].strip()
        milestone = tomllib.loads(match["said"]).get("milestone") if match["said"].startswith("milestone") else None
        if milestone is None or milestones.get(milestone) != words:
            faults.append(
                f'{path.name}:{number}: "{words[:QUOTED]}" stands after a value. Only the name '
                f"{ROADMAP} gives the milestone may, after `milestone` (OPS-R79)."
            )
    return faults


def misplaced(path: pathlib.Path, text: str, milestones: dict[str, str]) -> list[str]:
    """What keeps a manifest not yet released from having its reasons in one place."""
    if path.stem == "TEMPLATE" or tomllib.loads(text).get("status") in {None, *RELEASED}:
        return []
    page, pointer = path.with_name(path.stem + PAGE), named(path.stem)
    said = [pair for block in blocks(text) for pair in block]
    faults = [
        f'{path.name}:{number}: "{words[:QUOTED]}" is a comment of its own. The reasons of a '
        f"version not yet released stand on {page.name} (OPS-R79)."
        for number, words in said
        if words and words != pointer and not KEPT.fullmatch(words)
    ]
    faults += behind(path, text, milestones)
    if pointer not in [words for _, words in said]:
        faults.append(f'{path.name}: no comment line reads "{pointer}" (OPS-R79).')
    if not page.is_file():
        faults.append(f"{path.name}: {page.name} is not there, so nothing says why (OPS-R79).")
    return faults


def sentences(block: list[tuple[int, str]]) -> list[tuple[str, int, list[tuple[int, int]]]]:
    """Each sentence in one comment block, with where it starts in the joined text and
    which line each part of that text came from."""
    joined, starts = "", []
    for number, words in block:
        starts.append((len(joined), number))
        joined += words + " "
    found, offset = [], 0
    for sentence in SENTENCE.split(joined.strip()):
        at = joined.index(sentence, offset)
        offset = at + len(sentence)
        found.append((sentence, at, starts))
    return found


def claims(said: list[list[tuple[int, str]]]) -> list[tuple[int, str, str]]:
    """Each sentence stating a goal's progress: the line its words are on, the words,
    and the sentence."""
    found = []
    for block in said:
        for sentence, at, starts in sentences(block):
            match = CITE.search(sentence) and (STATE.search(sentence) or LANDED.search(sentence))
            if not match:
                continue
            where = at + match.start()
            line = max(number for start, number in starts if start <= where)
            quoted = sentence if len(sentence) <= QUOTED else sentence[:QUOTED].rstrip() + "…"
            found.append((line, match.group(0), quoted))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = within_cwd(args.root)
    manifests = sorted((root / VERSIONS).glob("*.toml"))
    if not manifests:
        print(f"::error::no manifests under {root / VERSIONS}")
        return 2
    faults = []
    pages = sorted((root / VERSIONS).glob("*" + PAGE))
    read = [(path, blocks(path.read_text(encoding="utf-8"))) for path in manifests]
    read += [(path, reasons(path.read_text(encoding="utf-8"))) for path in pages]
    roadmap = root / ROADMAP
    names = MILESTONE.findall(roadmap.read_text(encoding="utf-8")) if roadmap.is_file() else []
    for path in manifests:
        text = path.read_text(encoding="utf-8")
        faults += [f"{VERSIONS}/{fault}" for fault in misplaced(path, text, dict(names))]
    for path, said in read:
        for line, words, sentence in claims(said):
            faults.append(
                f'{path.relative_to(root)}:{line}: "{words}" says how far a goal '
                f'has got, in "{sentence}". A reason says why a goal '
                "is in the version; where it stands is its repository's "
                "status.toml (OPS-R79)."
            )
    for fault in faults:
        print(f"::error::{fault}")
    if faults:
        return 1
    print(f"manifest comments: {len(manifests)} manifests and {len(pages)} pages say why, not how far.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
