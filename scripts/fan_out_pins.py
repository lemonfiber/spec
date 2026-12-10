#!/usr/bin/env python3
"""Bring a consumer's stale pins forward, so the bump is opened rather than owed — OPS-R48.

`workflow_pins.py` says a pin is behind. This writes the bump it asks for. They
are two halves of one answer and they read it with one reader: every function
that decides *what is stale* is imported from the gate rather than written again
here, so the fan-out cannot leave behind something the gate would name. It
moves more than the gate names, and earlier, for the reason below.

**A repository is bumped when one of its pins is due, and then every pin moves.**
A pin is due when its own workflow or a script it runs moved — the rule
`workflow-pins` measures by, for the reason given there — or when it has gone
past half of either limit `hygiene`'s pin check holds it to: more than half of
`STALE_COMMITS` behind `main`, or older than half of `STALE_DAYS`. The check
refuses a pin past the whole of either limit whatever its file did, and the
next spec merge is what takes it there, so a pin moved only once it is refused
is moved after every pull request in its repository has already failed on it.
Half is the room the bump has to merge in. Both limits are read from
`hygiene.yml`, where the check keeps them, so the two cannot drift apart: the
copy in the checkout this script sits in, never one a path on the command line
leads to.

Once a repository has a pin due, every pin it holds on the spec moves to the
tag, in the one pull request opened anyway. A pin left behind because nothing of
its own moved ages towards the same limit beside the ones that did, and reaches
it on a day no tag happened to name its file. A pin already at the tag, or at a
revision the tag does not reach, is left where it is: a bump never moves a pin
backwards.

**The comment carries the tag, and that is not decoration.** Dependabot's
`github-actions` updater compares versions; a pin whose trailing comment names no
tag gives it nothing to be newer than. A bump that moved the revision and left
the comment behind would silence the bot that is the second half of keeping these
current.

**The revision is read from the tag, and never from `HEAD`.** The number and the
revision written beside it are one fact, so they are read from one place. Taking
the revision from whatever the spec checkout was sitting on agrees with the tag
in exactly one case — a fan-out fired the moment the tag was cut — and disagrees
silently in the case the dispatch input exists for, which is bringing everything
up to a number published earlier.

**A check group the gates no longer know leaves the caller with the pin.** The
gates refuse a caller whose `checks` or `skip` names a group they do not know,
so a bump moving `gates.yml` past a group's removal drops that name from both
lists in the same commit, and touches nothing else in the caller (OPS-R92). What
the gates know is read from `gates.yml` at the tag, its plan step's `KNOWN`,
and from nowhere else.

**A verdict caller is granted what the verdict asks for.** A reusable job holds
no permission its caller's job does not grant, so a bump moving `pin-only.yml`
to a revision whose job asks for another permission rewrites the `permissions`
of each job calling it to exactly what that job asks for at the tag, in the same
commit, and touches nothing else in the caller (Q-R83). What the job asks for is
read from `pin-only.yml` at the tag and from nowhere else.

Usage:
  fan_out_pins.py --repo <consumer checkout> --spec <spec checkout with tags> --tag vX.Y.Z
  fan_out_pins.py --consumers
  fan_out_pins.py --reach < <the app installation's repositories, one per line>

Rewrites files in place and prints what it touched. The caller decides what to do
about it by looking at the checkout, which is the one account of what happened
that cannot disagree with itself.

Exit 0 = the question was asked and answered, whether or not anything was
rewritten. Exit 2 = **could not ask** — no spec checkout, a tag this checkout
does not hold, a pin it cannot resolve, or, under `--reach`, an installation
that lists nothing or holds none of the map. Never 1: a consumer with nothing
stale is the ordinary case and the commonest one, and a script that failed on it
would teach its caller to ignore the code that means something went wrong.
"""

from __future__ import annotations

import argparse
import dataclasses
import os
import pathlib
import re
import sys
import time
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).parent))

# `_git` crosses from the gate deliberately, on the same terms as the readers
# below: these two files are one answer in two halves, and a second way to run
# git against a checkout is a second way for them to disagree about one.
import orgs
from workflow_pins import _git, commits_between, pins_under

#: `v1.0.7` and nothing else. The series carries no meaning beyond order, but it
#: is written into fourteen repositories, so what may be written is closed here
#: rather than trusted to the caller that assembled it.
TAG = re.compile(r"\Av\d+\.\d+\.\d+\Z")

#: The org's own map. `[[repo]]` is what this specification governs, and the
#: `[[ungoverned]]` table at its foot is the rest of the organisation; every
#: repository in either calls the shared workflows, so the fan-out visits both.
REGISTRY = pathlib.Path("30-repos/repos.toml")

#: This repository calls its own reusable workflows with `./`, so it holds no pin
#: on itself and a fan-out that visited it would open an empty pull request every
#: time a tag was cut.
ITSELF = "spec"

#: The step output `--reach` writes. `fan-out-pins.yml` reads it by name when it
#: mints the write token, and `test_fan_out_workflow.py` holds the two to one
#: spelling.
REACHABLE = "named"

#: The workflow whose pin check refuses a pin by distance or by age, and keeps
#: its two limits in its environment.
HYGIENE = pathlib.Path(".github/workflows/hygiene.yml")

#: The spec checkout this script sits in, whose `hygiene.yml` declares the limits.
ROOT = pathlib.Path(__file__).resolve().parent.parent

#: One of those limits as the check declares it: `STALE_COMMITS: "75"`.
LIMIT = re.compile(r'^[ \t]*(STALE_COMMITS|STALE_DAYS):[ \t]*"(\d+)"[ \t]*$', re.MULTILINE)

#: What the pin check measures distance from.
MAIN = "main"

#: Seconds in the days the pin check counts age in.
DAY = 86400

#: The shared gates. A caller names the check groups it runs, and skips, in its
#: `checks` and `skip` inputs, and the gates refuse a group they do not know.
GATES = "gates.yml"

#: Where `gates.yml` declares every group it knows: its plan step's `KNOWN`.
KNOWN = "KNOWN:"

#: A caller's `checks` or `skip` input, keyed.
KEYED = re.compile(r"^(?P<lead>[ \t]+(?P<key>checks|skip):)")

#: How a list with no groups in it is written.
EMPTY = ("", "''", '""')

#: What opens a YAML value that is not plain words on one line.
UNREAD = ("'", '"', "|", ">")

#: A job calling the shared gates at any revision.
CALLS_GATES = re.compile(rf"^[ \t]*uses:[ \t]*lemonfiber/spec/\.github/workflows/{re.escape(GATES)}@")


#: pin-only's verdict. A job calling it grants exactly what its own job asks for.
PIN_ONLY = "pin-only.yml"

#: The verdict's own job in `pin-only.yml`, whose permissions a caller grants.
VERDICT_JOB = "pin-only"

#: A job calling pin-only's verdict at any revision.
CALLS_PIN_ONLY = re.compile(rf"^[ \t]*uses:[ \t]*lemonfiber/spec/\.github/workflows/{re.escape(PIN_ONLY)}@")

#: One permission granted, as `scope: level`.
GRANT = re.compile(r"^(?P<lead>[ \t]+)(?P<scope>[a-z-]+):[ \t]*(?P<level>read|write|none)[ \t]*(?:#.*)?$")

#: How a job's permissions open, with each grant on a line of its own below.
PERMISSIONS = "permissions:"


@dataclasses.dataclass(frozen=True)
class Limits:
    """How far behind `main`, in commits and in days, a pin may be before the pin check refuses it."""

    commits: int
    days: int

    def halved(self) -> Limits:
        """Half of each limit, past which a pin is brought forward before the check refuses it."""
        return Limits(commits=self.commits // 2, days=self.days // 2)


#: Ends the multi-line `REACHABLE` output. A repository name is letters, digits,
#: `.`, `-` and `_`, and never holds a space, so no line of the list can be this.
DELIMITER = "END OF REACHABLE"


def consumers(registry: pathlib.Path = REGISTRY, org: str | None = None) -> list[str]:
    """Every repository on the map but this one, in `org` alone where one is named
    (ADR-0067), the map's in its order, then the rest.

    Read from the map rather than kept as a second list beside it. A fan-out with
    its own copy of the org visits fourteen repositories on the day somebody
    creates a fifteenth, and says nothing about the one it missed — which is the
    failure `repos.toml` was written to end for the README and is no better here.
    """
    named = tomllib.loads(registry.read_text(encoding="utf-8"))

    return [
        str(one["name"])
        for one in (*named.get("repo", []), *named.get("ungoverned", []))
        if str(one.get("name", "")) != ITSELF and (org is None or str(one.get("org", orgs.CORE_ORG)) == org)
    ]


def within_reach(named: list[str], installed: set[str]) -> tuple[list[str], list[str]]:
    """The consumers the app's installation holds, and the ones it does not.

    A token is minted for a list of repositories, and GitHub refuses the whole
    mint when one of them is absent from the installation. Minted for the map as
    it stands, one repository declared before it is created, or never given the
    app, costs every other repository its bump.

    Both lists keep the map's order.
    """
    return (
        [one for one in named if one in installed],
        [one for one in named if one not in installed],
    )


def reach(listed: str, registry: pathlib.Path = REGISTRY, org: str | None = None) -> int:
    """Answer the workflow's question of which consumers the fan-out can visit.

    `listed` is the installation's repositories, one name per line. The command
    line reads it from standard input rather than from a path it names, so there
    is no path for a caller to point anywhere else. The reachable ones go to the
    step's `REACHABLE` output, which the write token is minted for. Every one skipped is named twice — as a warning annotation and in
    the job summary — because a repository left behind in silence is the state
    this workflow exists to end.

    Exit 2 where the answer cannot be trusted: an installation that listed
    nothing, or a map with nothing on it the app can reach. The second matters
    beyond the count. An empty `repositories` input does not mint a token for no
    repositories; it mints one for every repository the app is installed on.
    """
    output = os.environ.get("GITHUB_OUTPUT")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")

    if not (output and summary):
        print(
            "::error::--reach writes the step's output and its summary, and the runner "
            "names no file for one of them. It is run by the workflow, not by hand."
        )
        return 2

    installed = {line.strip() for line in listed.splitlines() if line.strip()}

    if not installed:
        print(
            "::error::the app's installation listed no repositories, so which of the "
            "consumers exist and can be reached cannot be told from here."
        )
        return 2

    named = consumers(registry, org)
    reachable, skipped = within_reach(named, installed)

    if not reachable:
        print(
            f"::error::none of the {len(named)} repositories on the map is in the app's "
            "installation. Minting for an empty list would reach every repository the "
            "app holds, so nothing is minted."
        )
        return 2

    for one in skipped:
        print(
            f"::warning::{one} is on the map and not in the app's installation — it does "
            "not exist yet, or the app is not installed on it. Skipped: no bump was opened there."
        )

    print(f"::notice::{len(named)} repositories on the map, {len(reachable)} within the app's reach")

    with open(output, "a", encoding="utf-8") as out:
        out.write(f"{REACHABLE}<<{DELIMITER}\n" + "\n".join(reachable) + f"\n{DELIMITER}\n")

    if skipped:
        with open(summary, "a", encoding="utf-8") as said:
            said.write("### Skipped: on the map, not in the app's installation\n\n")
            said.writelines(f"- {one}\n" for one in skipped)
            said.write(
                "\nEach does not exist yet or does not have the app installed. Nothing was "
                "bumped there, and nothing will be until it does.\n\n"
            )

    return 0


def rewritten(text: str, workflow: str, was: str, now: str, tag: str) -> str:
    """One pin on one workflow, moved to `now` and re-labelled `tag`.

    Addressed by the pair rather than by the revision alone. A repository pins
    several workflows at the same commit and only some of their files have moved
    — rewriting by revision would carry the current ones forward too, which is
    the churn the per-file rule exists to avoid.

    The comment is replaced where there is one and added where there is not.
    Both occur: a pin added by hand tends to carry no tag, and it is exactly the
    pin Dependabot is then unable to propose a bump for.
    """
    named = re.escape(f"lemonfiber/spec/.github/workflows/{workflow}@{was}")

    # The comment is whatever follows on the line. It is replaced wholesale
    # rather than edited, because what is there is a tag name, and the tag name
    # is the thing that has changed.
    return re.sub(
        rf"(uses:\s*){named}(?:[ \t]*#[^\n]*)?",
        lambda m: f"{m.group(1)}lemonfiber/spec/.github/workflows/{workflow}@{now} # {tag}",
        text,
    )


def known_at(spec: pathlib.Path, named: str) -> frozenset[str] | None:
    """The check groups `gates.yml` knows at the revision `named`, read from its
    `KNOWN`, or `None` where that file or that list cannot be read once."""
    shown = _git(spec, "show", f"{named}:.github/workflows/{GATES}")

    return known_in(shown.stdout) if shown.returncode == 0 else None


def known_in(gates: str) -> frozenset[str] | None:
    """The check groups a `gates.yml` declares in its `KNOWN`, or `None` where it
    declares them other than once."""
    found = [
        line.strip()[len(KNOWN) :].split()
        for line in gates.splitlines()
        if line[:1] in (" ", "\t") and line.strip().startswith(KNOWN)
    ]

    return frozenset(found[0]) if len(found) == 1 else None


def pruned(text: str, known: frozenset[str]) -> tuple[str, list[str]] | None:
    """`text` with every group `known` does not hold dropped from the `checks`
    and `skip` of each job calling the shared gates, and what was dropped.

    The gates refuse a caller naming a group they do not know, so a bump that
    moved the pin past a group's removal and left the name would fail every pull
    request in the repository. Nothing else in the file is touched. An absent or
    empty list is left as it is. `None` where a list is written in a form this
    does not read, or where every group `checks` names would go, since an empty
    `checks` runs whatever the gates default to rather than nothing.
    """
    lines = text.splitlines(keepends=True)
    said: list[str] = []

    for at, indent in [(n, _indent(line)) for n, line in enumerate(lines) if CALLS_GATES.match(line)]:
        for n in _job(lines, at, indent):
            if _indent(lines[n]) <= indent or not KEYED.match(lines[n]):
                continue
            kept = _kept(lines[n], known)
            if kept is None:
                return None
            lines[n], dropped = kept
            said.extend(dropped)

    return "".join(lines), said


def asked_at(spec: pathlib.Path, named: str) -> dict[str, str] | None:
    """What the verdict's job asks for at the revision `named`, or `None` where
    `pin-only.yml` or its job's permissions cannot be read there."""
    shown = _git(spec, "show", f"{named}:.github/workflows/{PIN_ONLY}")

    return asked_in(shown.stdout) if shown.returncode == 0 else None


def asked_in(workflow: str) -> dict[str, str] | None:
    """The permissions the verdict's job in a `pin-only.yml` asks for, each on a
    line of its own under the job's `permissions:`, or `None` where it asks for
    none that way."""
    lines = workflow.splitlines()
    heads = [n for n, line in enumerate(lines) if line == f"  {VERDICT_JOB}:"]
    if len(heads) != 1:
        return None
    body = range(heads[0] + 1, len(lines))
    opened = next((n for n in body if lines[n] == f"    {PERMISSIONS}"), None)
    if opened is None or any(lines[n].strip() and _indent(lines[n]) <= 2 for n in range(heads[0] + 1, opened)):
        return None
    asked = _grants(lines, opened, 4)

    return asked or None


def granted(text: str, asked: dict[str, str]) -> tuple[str, bool] | None:
    """`text` with the `permissions` of each job calling pin-only's verdict set
    to exactly `asked`, and whether any changed.

    Nothing else in the file is touched. `None` where such a job grants nothing,
    or grants in a form this does not read, since a job granting less than the
    verdict asks for fails every pull request in the repository.
    """
    lines = text.splitlines(keepends=True)
    changed = False

    for at, indent in [(n, _indent(line)) for n, line in enumerate(lines) if CALLS_PIN_ONLY.match(line)]:
        opened = [
            n for n in _job(lines, at, indent) if _indent(lines[n]) == indent and lines[n].strip() == PERMISSIONS
        ]
        if len(opened) != 1:
            return None
        has = _grants([line.rstrip("\n") for line in lines], opened[0], indent)
        if not has:
            return None
        if has == asked:
            continue
        end = opened[0] + 1 + len(has)
        lead = GRANT.match(lines[opened[0] + 1].rstrip("\n"))["lead"]
        lines[opened[0] + 1 : end] = [f"{lead}{scope}: {level}\n" for scope, level in sorted(asked.items())]
        changed = True

    return "".join(lines), changed


def _grants(lines: list[str], opened: int, indent: int) -> dict[str, str]:
    """The grants on the lines below a `permissions:` at line `opened`, indented
    past `indent`; empty where any line there is not one."""
    found: dict[str, str] = {}
    for line in lines[opened + 1 :]:
        if not line.strip() or _indent(line) <= indent:
            break
        grant = GRANT.match(line)
        if grant is None or grant["scope"] in found:
            return {}
        found[grant["scope"]] = grant["level"]
    return found


def _job(lines: list[str], at: int, indent: int) -> range:
    """The lines of the job whose `uses` is at line `at`, indented `indent`."""
    start, end = at, at + 1
    while start > 0 and (not lines[start - 1].strip() or _indent(lines[start - 1]) >= indent):
        start -= 1
    while end < len(lines) and (not lines[end].strip() or _indent(lines[end]) >= indent):
        end += 1
    return range(start, end)


def _kept(line: str, known: frozenset[str]) -> tuple[str, list[str]] | None:
    """One `checks` or `skip` line with the groups `known` does not hold taken
    out, and what was said of it; `None` where it cannot be read or `checks`
    would be left empty."""
    body = line.rstrip("\n")
    keyed = KEYED.match(body)
    value, hashed, comment = body[keyed.end() :].partition("#")
    written = value.strip()
    if written[:1] in UNREAD and written not in EMPTY:
        return None
    words = [] if written in EMPTY else written.split()
    kept = [word for word in words if word in known]
    if kept == words:
        return line, []
    if keyed["key"] == "checks" and not kept:
        return None
    tail = value[len(value.rstrip()) :] + hashed + comment if hashed else ""
    gone = " ".join(word for word in words if word not in known)
    return f"{keyed['lead']} {' '.join(kept) or EMPTY[1]}{tail}{line[len(body) :]}", [
        f"{keyed['key']} drops {gone}"
    ]


def _indent(line: str) -> int:
    """How far a line is indented."""
    return len(line) - len(line.lstrip(" \t"))


def commit_named_by(spec: pathlib.Path, tag: str) -> str | None:
    """The revision `tag` names in this checkout, or `None` where it names none.

    **Read from the tag, never from `HEAD`.** This used to be `head_of(spec)`,
    and the two agree only in the one case the caller happens to run most: a
    fan-out fired by `publish-pin-tag` runs against a checkout of `main` at the
    instant the tag was cut from it. A dispatch naming an older number runs
    against a `main` that has moved, and the pin written there would carry that
    number beside a revision the number does not name — which is the one thing
    `workflow-pins` cannot catch, because the file it compares is the same file.
    """
    asked = _git(spec, "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}")

    return asked.stdout.strip() if asked.returncode == 0 else None


def limits_in(spec: pathlib.Path) -> Limits | None:
    """The pin check's two limits, as `hygiene.yml` in the checkout at `spec` declares them.

    `None` where either is missing or declared twice: a fan-out that guessed a
    limit would bump by a rule the check does not hold.
    """
    try:
        declared = LIMIT.findall((spec / HYGIENE).read_text(encoding="utf-8"))
    except OSError:
        return None

    found = dict(declared)

    if len(declared) != 2 or set(found) != {"STALE_COMMITS", "STALE_DAYS"}:
        return None

    return Limits(commits=int(found["STALE_COMMITS"]), days=int(found["STALE_DAYS"]))


def past(spec: pathlib.Path, pin: str, limits: Limits, now: int) -> bool | None:
    """Whether `pin` is more commits behind `main`, or more days old, than `limits` allow.

    Measured as the pin check measures it: the commits `main` has and the pin does
    not, and whole days since the pin's commit. `None` where either could not be
    read.
    """
    behind = _git(spec, "rev-list", "--count", f"{pin}..{MAIN}")
    dated = _git(spec, "show", "-s", "--format=%ct", pin)

    if behind.returncode != 0 or dated.returncode != 0:
        return None

    days = (now - int(dated.stdout.strip())) // DAY

    return int(behind.stdout.strip()) > limits.commits or days > limits.days


def due(spec: pathlib.Path, workflow: str, pin: str, named: str, limits: Limits, now: int) -> bool | None:
    """Whether one pin asks for a bump: its own files moved, or it is past half of either limit.

    `None` where either could not be read.
    """
    missed = commits_between(spec, pin, named, workflow)
    nearing = past(spec, pin, limits.halved(), now)

    if missed is None or nearing is None:
        return None

    return bool(missed) or nearing


def _gates_known(text: str, spec: pathlib.Path, named: str, tag: str) -> tuple[str, str] | None:
    """A gates caller moved to `named` with what the gates there no longer know
    dropped from its lists (OPS-R92), and what to say of it; `None` where the
    gates or the caller's lists could not be read."""
    known = known_at(spec, named)
    cleared = pruned(text, known) if known is not None else None

    if cleared is None:
        return None

    after, dropped = cleared

    return after, "".join(f"; {line}, which {GATES} at {tag} does not know" for line in dropped)


def _verdict_granted(text: str, spec: pathlib.Path, named: str, tag: str) -> tuple[str, str] | None:
    """A verdict caller moved to `named` granting what the verdict there asks
    for (Q-R83), and what to say of it; `None` where either could not be read."""
    asked = asked_at(spec, named)
    set_to = granted(text, asked) if asked is not None else None

    if set_to is None:
        return None

    after, changed = set_to
    said = ", ".join(f"{scope}: {level}" for scope, level in sorted(asked.items()))

    return after, f"; its job now grants {said}, as {PIN_ONLY} at {tag} asks" if changed else ""


def _moved(
    path: pathlib.Path, workflow: str, sha: str, named: str, tag: str, spec: pathlib.Path
) -> str | None:
    """One file's pin on `workflow` moved from `sha` to `named`, and the line
    saying so; `None` where it could not be rewritten.

    A pin the reader found and this could not rewrite is a disagreement between
    two halves that must agree. Louder than a silent skip, which would ship a
    branch that does not fix what it claims to.
    """
    before = path.read_text(encoding="utf-8")
    after = rewritten(before, workflow, sha, named, tag)

    if after == before:
        return None

    if workflow == GATES:
        cleared = _gates_known(after, spec, named, tag)
    elif workflow == PIN_ONLY:
        cleared = _verdict_granted(after, spec, named, tag)
    else:
        cleared = (after, "")

    if cleared is None:
        return None

    path.write_text(cleared[0], encoding="utf-8")

    return f"{path}: {workflow} {sha[:8]} -> {named[:8]} ({tag}){cleared[1]}"


def bring_forward(
    repo: pathlib.Path,
    spec: pathlib.Path,
    tag: str,
    named: str,
    limits: Limits,
    now: int,
) -> tuple[list[str], str] | None:
    """Move every pin in `repo` to `named` once any one of them is due, returning what moved and to where.

    `named` is the revision `tag` names, resolved by the caller so that the
    number and the revision written beside it cannot come from two places.

    `None` where the question could not be asked, which the caller reports rather
    than treating as a repository with nothing to do. The two are indistinguishable
    from the outside and only one of them is good news.
    """
    pins = sorted(pins_under(repo).items())
    asked = [due(spec, workflow, sha, named, limits, now) for (workflow, sha), _ in pins]

    if None in asked:
        return None

    moved: list[str] = []

    if not any(asked):
        return moved, named

    for (workflow, sha), where in pins:
        if sha == named:
            continue

        reached = _git(spec, "merge-base", "--is-ancestor", sha, named)

        if reached.returncode == 1:
            continue

        if reached.returncode != 0:
            return None

        # Unique, and that is not tidiness. The reader lists a file once per
        # occurrence, so a file calling the same workflow from two jobs is named
        # twice — and the first rewrite replaces both, leaving the second pass
        # with nothing to change and the refusal below to raise about it.
        for name in dict.fromkeys(where):
            said = _moved(pathlib.Path(name), workflow, sha, named, tag, spec)

            if said is None:
                return None

            moved.append(said)

    return moved, named


def main() -> int:
    parsed = argparse.ArgumentParser(description=__doc__)
    parsed.add_argument("--repo", help="the consumer checkout")
    parsed.add_argument("--spec", help="a spec checkout holding the tag")
    parsed.add_argument("--tag", help="the published number; its revision is read from it")
    parsed.add_argument(
        "--consumers",
        action="store_true",
        help="print every governed repository but this one, and do nothing else",
    )
    parsed.add_argument(
        "--reach",
        action="store_true",
        help="read the app installation's repositories from standard input; write which consumers "
        "it holds to the step's output, name the rest, and do nothing else",
    )
    parsed.add_argument(
        "--org", choices=orgs.ORGS, help="with --consumers or --reach, the consumers in this organisation alone"
    )
    args = parsed.parse_args()

    if args.consumers:
        print("\n".join(consumers(org=args.org)))
        return 0

    if args.reach:
        return reach(sys.stdin.read(), org=args.org)

    if not (args.repo and args.spec and args.tag):
        print("::error::--repo, --spec and --tag are all required to bump a pin.")
        return 2

    if not TAG.match(args.tag):
        print(
            f"::error::{args.tag!r} is not a pin tag. The comment beside a pin is what "
            "Dependabot compares, so it carries the published `vN.N.N` and nothing else."
        )
        return 2

    spec = pathlib.Path(args.spec)
    repo = pathlib.Path(args.repo)

    # Asked before the tag is, so that "there is no checkout here" is never
    # reported as "that number was never published". They are different faults
    # with different cures, and one sentence covering both sends the reader to
    # the wrong one.
    if not spec.is_dir():
        print(
            f"::error::there is no spec checkout at {spec}. A fan-out that could not "
            "ask must not report a repository as current."
        )
        return 2

    # Refused rather than fallen back from. A fan-out that could not find the
    # number and wrote whatever the checkout was sitting on would put a pin in
    # every consumer whose comment names one revision and whose `@` names
    # another, and both halves would look right on their own.
    named = commit_named_by(spec, args.tag)

    if named is None:
        print(
            f"::error::{args.tag} is not a tag in {spec}. The revision a pin "
            "carries is read from the tag, so a checkout without it — a clone "
            "that fetched no tags, or a number never published — cannot say "
            "what this bump should point at."
        )
        return 2

    limits = limits_in(ROOT)

    if limits is None:
        print(
            f"::error::{HYGIENE} in {ROOT} does not declare STALE_COMMITS and STALE_DAYS "
            "once each. The pin check refuses a pin by those two limits, so a fan-out "
            "that cannot read them cannot bring forward what the check would refuse."
        )
        return 2

    brought = bring_forward(repo, spec, args.tag, named, limits, int(time.time()))

    if brought is None:
        print(
            f"::error::could not read the pins in {repo} against the spec checkout at "
            f"{spec}, or the check groups its gates caller lists against those {GATES} "
            "knows at the tag. A shallow clone cannot answer how far behind a pin is, a "
            "list written other than as plain words on one line is not read, and a "
            "fan-out that could not ask must not report a repository as current."
        )
        return 2

    moved, at = brought

    if not moved:
        print(f"{repo}: every pin holds the newest revision of the workflow it names")
        return 0

    print(f"{repo}: brought {len(moved)} pin(s) forward to {at[:8]}")
    for line in moved:
        print(f"    {line}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
