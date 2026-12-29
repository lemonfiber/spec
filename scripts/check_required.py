#!/usr/bin/env python3
"""A check that runs on a pull request and is not required is a defect — Q-R68.

Branch protection is the only thing that can refuse a merge. A check that runs
and is not a required context cannot: it goes red, it is read as a verdict, and
the merge happens anyway. Eight pull requests merged red in one afternoon that
way, and the estate could not tell, because nothing anywhere compares what runs
against what blocks.

This does. For every repository in the organisation it reads the required
contexts and the check names its recently merged pull requests produced, and
refuses a name that ran, does not block, and is not in the register beside this
file.

In a repository that calls the shared gates, only the pull requests merged
since its `gates.yml` landed are read: one merged before ran the separate
callers that file replaced.

Merged, because a pull request runs the workflows on its own branch. A merged
one's are the workflows `main` now runs. A pull request closed unmerged may have
run an experiment that never landed, and its names would be refused for a check
that runs nowhere.

**It is the register, not this file, that carries the judgement.** Which jobs
report rather than judge is a decision somebody made about a workflow, and it
belongs where a maintainer can read the reason. What belongs here is the
arithmetic, and the refusal when a register entry stops being true: an exemption
matching nothing is a mute wearing a register's clothes.

A repository must also allow auto-merge. The release train arms each bump it
opens to merge itself once its required checks pass (OPS-R48), and in a
repository that does not allow it the bump is opened and then waits for a person,
with every pull request there red on the pin until somebody notices.

A repository that cannot be judged is a finding with its name on it, and every
other repository is judged all the same:

- its `main` is not protected, or no required check is set there;
- it has no `main`;
- its protection could not be read, which is not a repository with nothing
  unrequired;
- it produced no check names at all, so what runs there is unknown rather than
  covered;
- its auto-merge setting is one the token cannot see, which is not a repository
  that allows it.

Two kinds of repository are set aside, and each run names them: an archived one,
which takes no pull request, and one the register says holds no branch yet. The
second is a finding from the day it holds one.

The register is held to what is there as well. An exemption that matched no check
anywhere it reaches holds open a door that is no longer there, and so does an entry
naming a repository the organisation does not hold. An organisation listing no
repository at all refuses the run.

Run:  python3 scripts/check_required.py
      python3 scripts/check_required.py --owner lemonfiber-plugins
      python3 scripts/check_required.py --repo lemonfiber/spec
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import re
import subprocess
import sys
import tomllib
from typing import NamedTuple

import orgs

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTER = ROOT / "70-operations" / "required-checks.toml"

# How many recently merged pull requests each repository is asked about. Enough
# that a path-filtered workflow which ran on one of them is seen, few enough that
# the answer is about the repository as it is now.
SAMPLED = 6

# How many merged pull requests are listed to find SAMPLED among those merged
# since the repository took the shared gates, and how many are read before an
# exemption is said to match nothing.
LISTED = 50

# The caller of the shared checks. A pull request merged before it landed ran
# the separate callers it replaced, whose names no protection requires any more.
GATES = ".github/workflows/gates.yml"

# How many repositories are surveyed at once. One at a time, the whole
# organisation took longer than the job's 30 minutes.
SURVEYED_AT_ONCE = 8

# Whether a repository lets a pull request be armed to merge itself, read over
# GraphQL: the REST field answers the release train's token with nothing.
AUTO_MERGE = (
    "query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { autoMergeAllowed } }"
)


# What the forge answers in place of a branch's required checks, and what each means.
UNPROTECTED = {
    "Branch not protected": (
        "is not protected: nothing refuses a merge into its `main`, whatever a check says. "
        "Protect it (70-operations/setup-registry.md, step 6)."
    ),
    "Required status checks not enabled": (
        "protects `main` and requires no check there, so no check can refuse a merge. "
        "Set its required checks (70-operations/setup-registry.md, step 6)."
    ),
    "Branch not found": (
        "has no `main`, so there is no protection to read. Give it one, archive it, or, "
        "where nothing was ever pushed to it, name it under [[empty]] in "
        "70-operations/required-checks.toml with the reason it is there."
    ),
    "HTTP 403": (
        "answered HTTP 403 for its branch protection: the token this runs with needs the "
        "repository permission Administration: read, and without it nothing can say "
        "whether a check there blocks a merge."
    ),
}


class Unanswerable(Exception):
    """The question could not be asked. Never the same as a clean answer."""


class Register(NamedTuple):
    """What the register says: the exempt checks, and the repositories holding no branch."""

    exempt: list[dict]
    empty: list[dict]


def said_of(entry: dict) -> str:
    """The check an exemption names, by its whole name or a prefix."""
    return entry.get("name") or entry.get("prefix") or ""


def register(path: pathlib.Path = REGISTER) -> Register:
    """The register, each entry with the reason it is there."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as gone:
        raise Unanswerable(
            f"{path} is not here, so every check in the organisation would be "
            "read as unexempt and this check would refuse all of them"
        ) from gone

    held = Register(data.get("exempt", []), data.get("empty", []))
    if not held.exempt:
        raise Unanswerable(
            f"{path} exempts nothing, so either every notification job in the "
            "organisation is now required or this register has been emptied"
        )

    for entry in held.exempt:
        if not said_of(entry):
            raise Unanswerable(f"an exemption in {path} names neither a check nor a prefix")
        if entry.get("in", orgs.CORE_ORG).split("/", 1)[0] not in orgs.ORGS:
            raise Unanswerable(
                f"the exemption for {said_of(entry)!r} reaches {entry['in']!r}, which is "
                "neither an organisation surveyed here nor a repository of one"
            )
    for entry in held.empty:
        if entry.get("repository", "").split("/", 1)[0] not in orgs.ORGS:
            raise Unanswerable(f"an [[empty]] entry in {path} names no repository as owner/name")
    for entry in (*held.exempt, *held.empty):
        if not entry.get("why"):
            raise Unanswerable(
                f"the entry for {said_of(entry) or entry['repository']!r} carries no "
                "reason. An entry without one cannot be reviewed, which is how a mute "
                "outlives the thing it was for"
            )
    return held


# The only thing this file interpolates into a command line is a name: an
# organisation's and a repository's. Both are held to a shape before they reach
# one, at the point they are read rather than at the point they are used — a
# value that could begin with `-` would arrive as a *flag* and change what the
# command does rather than what it asks about. A leading dot is allowed because
# the organisation profile repository is called `.github`. Nothing today can produce one,
# because both come from the forge's own answer; the distance between "no caller
# does that" and "no caller can" is this pattern.
NAME = re.compile(r"\A[A-Za-z0-9.][A-Za-z0-9._-]*\Z")


def named(value: str, what: str) -> str:
    """`value`, if it is shaped like a name. Otherwise a refusal."""
    if not NAME.match(value):
        raise Unanswerable(
            f"{value!r} is not shaped like a {what}, so it is not something to "
            "ask the forge about. A value that could read as a flag would change "
            "what the command does rather than what it asks about"
        )
    return value


def _run(argv: list[str]) -> str:
    done = subprocess.run(argv, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise Unanswerable(f"`{' '.join(argv)}` failed: {done.stderr.strip()}")
    return done.stdout


def repositories(owner: str) -> tuple[list[str], list[str]]:
    """Every repository in the organisation that takes pull requests, and every archived
    one, read live rather than from a list.

    A registry would answer about the repositories somebody remembered to add,
    and a repository nothing surveys is exactly the one this check exists for.
    """
    raw = _run(
        [
            "gh",
            "api",
            "--paginate",
            "orgs/" + named(owner, "organisation") + "/repos?per_page=100",
            "--jq",
            r'.[] | "\(.name) \(.archived)"',
        ]
    )
    live, archived = [], []
    for line in raw.splitlines():
        name, _, is_archived = line.strip().partition(" ")
        if name:
            (archived if is_archived == "true" else live).append(named(name, "repository"))
    if not live:
        raise Unanswerable(
            f"no repository was listed for {owner}, so no protection was read "
            "and this run says nothing about any of them"
        )
    return sorted(live), sorted(archived)


def branches_in(owner: str, name: str) -> list[str]:
    """The repository's first branches, or none where nothing was ever pushed to it."""
    repo = named(owner, "organisation") + "/" + named(name, "repository")
    return _run(["gh", "api", f"repos/{repo}/branches", "--jq", ".[].name"]).split()


def required_in(owner: str, name: str) -> set[str]:
    """The contexts branch protection will refuse a merge over."""
    repo = named(owner, "organisation") + "/" + named(name, "repository")
    try:
        raw = _run(["gh", "api", f"repos/{repo}/branches/main/protection/required_status_checks"])
    except Unanswerable as why:
        for answer, meaning in UNPROTECTED.items():
            if answer in str(why):
                raise Unanswerable(f"{repo} {meaning}") from why
        raise Unanswerable(f"{repo}'s branch protection could not be read: {why}") from why
    return {c["context"] for c in json.loads(raw).get("checks", [])}


def merges_itself(owner: str, name: str) -> bool:
    """Whether the repository lets a pull request be armed to merge once its checks pass."""
    organisation, repository = named(owner, "organisation"), named(name, "repository")
    said = _run(
        [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={AUTO_MERGE}",
            "-f",
            f"owner={organisation}",
            "-f",
            f"name={repository}",
            "--jq",
            ".data.repository.autoMergeAllowed",
        ]
    ).strip()
    if said not in ("true", "false"):
        raise Unanswerable(
            f"{organisation}/{repository}'s auto-merge setting could not be read "
            f"(it answered {said or 'nothing'!r}), "
            "and an unread setting is not one that allows it"
        )
    return said == "true"


def gates_landed(owner: str, name: str) -> str | None:
    """When the repository's `main` first held the shared gates' caller, or None."""
    repo = named(owner, "organisation") + "/" + named(name, "repository")
    raw = _run(
        [
            "gh",
            "api",
            "--paginate",
            f"repos/{repo}/commits?path={GATES}&sha=main&per_page=100",
            "--jq",
            ".[].commit.committer.date",
        ]
    )
    dates = sorted(line.strip() for line in raw.splitlines() if line.strip())
    return dates[0] if dates else None


def observed_in(owner: str, name: str, sampled: int = SAMPLED, since: str | None = None) -> set[str]:
    """Every check name a repository's recently merged pull requests produced,
    counting only those merged at or after `since` where it is given.

    The pull requests are listed by number and date alone, and the checks are
    read for the sampled few: asking for every listed one's checks at once is a
    query the forge times out on.
    """
    repo = named(owner, "organisation") + "/" + named(name, "repository")
    raw = _run(
        [
            "gh",
            "pr",
            "list",
            "-R",
            repo,
            "--state",
            "merged",
            "--limit",
            str(LISTED),
            "--json",
            "number,mergedAt",
        ]
    )
    pulls = [p for p in json.loads(raw) if since is None or (p.get("mergedAt") or "") >= since]
    pulls.sort(key=lambda p: p.get("mergedAt") or "", reverse=True)
    names: set[str] = set()
    for pull in pulls[: int(sampled)]:
        read = json.loads(
            _run(["gh", "pr", "view", str(int(pull["number"])), "-R", repo, "--json", "statusCheckRollup"])
        )
        for run in read.get("statusCheckRollup") or []:
            name = run.get("name") or run.get("context")
            if name:
                names.add(name)
    if not names:
        after = f" merged since {since}" if since else ""
        raise Unanswerable(
            f"{repo} produced no check name on any of its last {sampled} merged "
            f"pull requests{after}, so what runs there is unknown rather than covered"
        )
    return names


def covers(entry: dict, check: str) -> bool:
    """Whether one register entry names `check`, by its whole name or a prefix."""
    return entry.get("name") == check or ("prefix" in entry and check.startswith(entry["prefix"]))


def reaches(entry: dict, owner: str, name: str) -> bool:
    """Whether an exemption holds in the repository: everywhere where it names no place,
    and otherwise in the organisation or the one repository it names."""
    return entry.get("in", owner) in (owner, f"{owner}/{name}")


def exempt(check: str, entries: list[dict]) -> dict | None:
    """The first of `entries` covering `check`, or None."""
    return next((entry for entry in entries if covers(entry, check)), None)


def unmatched(owner: str, repos: list[str], entries: list[dict]) -> list[dict]:
    """The entries covering no check on any of the last LISTED merged pull requests
    of any of `repos` they reach.

    Asked only of what the sampled survey matched nothing to. A check can be missing
    from the few pull requests the survey reads and be running all along, so an
    exemption is called empty only once the whole listed window has been read for it.
    """
    left = list(entries)
    for name in repos:
        asked = [entry for entry in left if reaches(entry, owner, name)]
        if not asked:
            continue
        seen = observed_in(owner, name, sampled=LISTED, since=gates_landed(owner, name))
        left = [
            entry for entry in left if entry not in asked or not any(covers(entry, check) for check in seen)
        ]
    return left


def refusal(repo: str, unrequired: list[str]) -> str:
    """What one repository's unrequired checks say."""
    return "\n".join(
        [
            (f"{repo}: {len(unrequired)} check(s) run on a pull request and cannot refuse one."),
            *(f"    {name}" for name in unrequired),
            "",
            (
                "  A check that runs and is not a required context goes red, is "
                "read as a verdict, and the merge happens anyway."
            ),
            "",
            (
                "  Either add each to this repository's required contexts, or "
                f"name it in {REGISTER.relative_to(ROOT)} with the reason it "
                "cannot be required."
            ),
            "",
            (
                "  Do not name a leg of a run-time matrix: the set of names "
                "moves, and a rule holding one silently stops covering anything."
            ),
        ]
    )


class Answer(NamedTuple):
    """What one repository answered: its findings, the exemptions that covered a check
    there, and whether its checks could be read at all."""

    findings: list[str]
    used: list[dict]
    read: bool


def survey(owner: str, name: str, entries: list[dict]) -> Answer:
    """One repository's findings. A question it cannot answer is one of them."""
    repo = f"{owner}/{name}"
    findings: list[str] = []
    used: list[dict] = []
    read = False
    try:
        required = required_in(owner, name)
        ran = observed_in(owner, name, since=gates_landed(owner, name))
    except Unanswerable as why:
        findings.append(str(why))
    else:
        read = True
        here = [entry for entry in entries if reaches(entry, owner, name)]
        unrequired = []
        for check in sorted(ran - required):
            entry = exempt(check, here)
            if entry is None:
                unrequired.append(check)
            else:
                used.append(entry)
        if unrequired:
            findings.append(refusal(repo, unrequired))
    try:
        if not merges_itself(owner, name):
            findings.append(
                f"{repo} does not allow auto-merge, so the release train's bump there is "
                "opened and never merges itself (OPS-R48). Turn on Settings → General → "
                "Allow auto-merge."
            )
    except Unanswerable as why:
        findings.append(str(why))
    return Answer(findings, used, read)


def empty_in(owner: str, held: Register, live: list[str]) -> tuple[list[str], list[str]]:
    """The repositories holding no branch, as the register says they do, and what is
    wrong with each entry whose repository holds one."""
    empty, findings = [], []
    for name in live:
        repo = f"{owner}/{name}"
        if not any(entry["repository"] == repo for entry in held.empty):
            continue
        try:
            branches = branches_in(owner, name)
        except Unanswerable as why:
            findings.append(f"{repo}'s branches could not be read: {why}")
            continue
        if branches:
            findings.append(
                f"{repo} is under [[empty]] in {REGISTER.relative_to(ROOT)} and holds a "
                f"branch ({', '.join(branches)}). Protect its `main`, and take the entry out."
            )
        else:
            empty.append(name)
    return empty, findings


def misplaced(owner: str, held: Register, live: list[str]) -> str | None:
    """The entries naming a repository the organisation does not hold, or None."""
    places = [e["repository"] for e in held.empty] + [e["in"] for e in held.exempt if "/" in e.get("in", "")]
    gone = sorted({p for p in places if p.startswith(f"{owner}/") and p.split("/", 1)[1] not in live})
    if not gone:
        return None
    return (
        f"{REGISTER.relative_to(ROOT)} names a repository that is archived or not in "
        f"{owner}: {', '.join(gone)}. Take its entries out."
    )


def unused_in(owner: str, repos: list[str], entries: list[dict]) -> list[str]:
    """The finding on `entries`, none of which covered a check the survey sampled."""
    try:
        unused = unmatched(owner, repos, entries)
    except Unanswerable as why:
        return [f"whether every exemption still covers a check could not be read: {why}"]
    if not unused:
        return []
    return [
        f"these exemptions matched no check in any repository of {owner} they reach: "
        + ", ".join(sorted(said_of(entry) for entry in unused))
        + f".\n  An exemption is a claim that a check exists and cannot be required. "
        "One that matches nothing holds a door open that is no longer there — take "
        f"it out of {REGISTER.relative_to(ROOT)}, or find out why the check stopped "
        "running."
    ]


def look(owner: str, only: str | None, out) -> int:
    held = register()
    entries = [e for e in held.exempt if e.get("in", owner).split("/", 1)[0] == owner]
    findings: list[str] = []

    if only is not None:
        repos = [only]
    else:
        live, archived = repositories(owner)
        empty, findings = empty_in(owner, held, live)
        if stray := misplaced(owner, held, live):
            findings.append(stray)
        repos = [name for name in live if name not in empty]
        for names, why in ((archived, "archived"), (empty, "holding no branch, as the register says")):
            if names:
                print(f"not judged, {why}: {', '.join(names)}", file=out)

    with concurrent.futures.ThreadPoolExecutor(max_workers=SURVEYED_AT_ONCE) as pool:
        answers = list(pool.map(lambda name: survey(owner, name, entries), repos))
    findings += [finding for answer in answers for finding in answer.findings]

    if only is None:
        unseen = [e for e in entries if not any(e in answer.used for answer in answers)]
        if occasional := [said_of(entry) for entry in unseen if entry.get("sometimes")]:
            print(f"run on some pull requests only, and on none read here: {', '.join(occasional)}", file=out)
        # Where a repository's checks could not be read, an exemption that reaches it
        # may cover one there. That repository is a finding already.
        unread = [name for name, answer in zip(repos, answers, strict=True) if not answer.read]
        findings += unused_in(
            owner,
            repos,
            [e for e in unseen if not e.get("sometimes") and not any(reaches(e, owner, n) for n in unread)],
        )

    if findings:
        print(f"{len(findings)} finding(s) in {owner}:\n", file=out)
        print("\n\n".join(findings), file=out)
        return 1

    print(
        f"every check running in {len(repos)} repositories is required or registered, "
        "and every one of them allows auto-merge",
        file=out,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", default="lemonfiber")
    parser.add_argument("--repo", default=None, help="one repository, as owner/name")
    args = parser.parse_args(argv)
    owner, _, only = args.repo.partition("/") if args.repo else (args.owner, "", None)

    try:
        return look(owner, only, sys.stderr)
    except Unanswerable as why:
        print(f"::error::{why}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
