#!/usr/bin/env python3
"""Refuse a pull request that changes how its checks run, unless it only moves spec's pins — Q-R83.

A repository's checks are its workflows, and the workflows a pull request runs
are the pull request's own: it can rewrite what its checks do, or which it runs,
and still report each one green. So this runs from the default branch, on
`workflow_run` after the repository's relay ran on `pull_request` (Q-R84),
reads the pull request through the API as data, checks nothing out of it, and
posts its verdict on the head. It fails a pull request that
changes anything under `.github/workflows/` or `.github/actions/`, unless the only change in each such
file is a pin of a lemonfiber/spec workflow moving forward along spec's `main`,
with the version written beside it. Anything else is a change to the checks,
which a maintainer approves by choice: such a pull request passes once it
carries the `workflows-approved` label for the change its head makes.

The approval is read from the forge's own records and never from a commit:
the label is on the pull request now; the last time it was added was by an
account holding the admin or maintain role on the repository; and it is bound
to the change the branch made when it was added. Nothing records that change:
it is read again, from the forge, every time. A fast-forward push leaves no
record of its time on a pull request, and a commit's dates are the pusher's to
write, so the head the branch had then is read from the relay's runs, each
of which the forge creates with the head it was started for: the newest run at
or before the label was added names it. The branch must have held that head
for `--quiet` seconds, `QUIET` unless given, before the label, and the first
run at or after the label, the one the label started, must be for it, so a push racing the label is never
what was approved. What that head
changed against its merge base, every path of the tree and not only the two
directories, since an approved workflow may run a script anywhere in it, must be
what the head being judged changes: the same object and mode at the merge base
and at the head, path by path, read from git's trees and never from a rendered
diff. A push that leaves the change as it was, a rebase onto a `main` that did
not touch what the pull request changes say, keeps the approval; a push that
changes it, a head the forge can no longer return, a change of the pull
request's base after the label, or the label's removal voids it, and this fails
again until a maintainer adds the label again. The head is read again once the
approval is read.

The change is read against the merge base, so a pull request is judged on what
it changes and not on what `main` has changed since it branched, and it is read
from git's trees at both commits, not from the pull request's file list, which
the forge stops at 3,000 files. Those two directories are what decides which
checks run and from where; everything else a workflow runs out of the tree is
the change under review, run by checks the base branch chose.

Usage, from a `workflow_run` the relay's run started:
  pin_only.py --repo <owner/name> --head <the run's head commit>
              (--number <pull request> | --source <owner/name> --branch <head branch>)
              --relay <the relay's path> [--label <name>] [--quiet <seconds>]
              [--check <name> [--post status|check] [--details <address>]]

`--source` and `--branch` find the pull request from what the forge set on the
run (`run_pull.py`). `--check` posts the verdict under that name on the head,
which is what branch protection requires: as a commit status by default, or as
a check run with `--post check`.

A commit status is what this run's token posts, because a check run it posts is
filed under the first of GitHub Actions' check suites on the head, which is
often the relay's first run; once the relay has run again on the same head, the
forge reads only the newest suite of that workflow, and the verdict filed in the
older one is never counted. A status belongs to no suite. A check run is what an
App posts, `--post check`: an App's check runs share one suite on a head, which
nothing supersedes.

Exit 0 when the head changes no workflow, moves only spec's pins forward, or
carries the approval, when no open pull request has the head, and, with
`--check`, once the verdict is posted whatever it is; 1 when it changes a
workflow otherwise, or the pull request's head is no longer that commit; 2 when
the forge could not be read, the head is not a commit, the relay is not a
workflow's path, or the verdict could not be posted.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import subprocess
import sys
import urllib.parse
from collections.abc import Callable

import run_pull
import yaml

#: Where what a repository's checks run is written.
GUARDED = (".github/workflows/", ".github/actions/")

#: The repository whose workflows a pin names, and its branch a pin moves along.
SPEC, MAIN = "lemonfiber/spec", "main"

#: A pin of one of spec's workflows, with the version a tag names beside it.
PIN = re.compile(
    r"(?P<path>lemonfiber/spec/\S+?)@(?P<sha>[0-9a-f]{40})(?P<version>[ \t]*#[ \t]*v\d+(?:\.\d+)*)?"
)

#: The label a maintainer adds to approve the change a pull request makes to the checks.
APPROVED = "workflows-approved"

#: The roles whose label approves: the label is the merge decision, so a role that may label and not
#: administer the repository, triage or a bot's, does not approve.
APPROVERS = ("admin", "maintain")

#: The most pages of a list read before the list is called too long to judge.
PAGES = run_pull.PAGES

#: Items in one page of a list.
PER_PAGE = run_pull.PER_PAGE

#: The relay's path in the repository, as `--relay` and `github.event.workflow_run.path` give it.
RELAY_PATH = run_pull.RELAY_PATH

#: The verdict where no open pull request has the head, so there is nothing to judge or post.
NO_PULL = 3

#: The longest summary a check run's output holds.
SUMMARY = 65535

#: The longest description a commit status holds.
DESCRIPTION = 140

#: How a verdict is posted: as a commit status, or as a check run.
POSTS = ("status", "check")

#: What a verdict's title says, by the verdict's exit code.
TITLES = {
    0: "Only spec's pins move, or a maintainer approved the change",
    1: "A change to the checks, not approved",
    2: "The pull request could not be read, so it was not judged",
}

#: One call to the forge's REST API through `gh`: the arguments, and the answer
#: as JSON, or as text where `raw` is asked for.
Api = Callable[[list[str], bool], object]


def gh(args: list[str], raw: bool = False) -> object:
    """One REST call through `gh`."""
    accept = ["-H", "Accept: application/vnd.github.raw"] if raw else []
    done = subprocess.run(["gh", "api", *accept, *args], capture_output=True, text=True, check=True)
    return done.stdout if raw else json.loads(done.stdout)


def guarded(path: str) -> bool:
    """Whether a path is one that decides what the checks run: in either directory, or either itself."""
    return path.startswith(GUARDED) or f"{path}/" in GUARDED


def pins(text: str) -> tuple[str, list[tuple[str, str]]]:
    """A file with each spec pin replaced by its workflow's path alone, and the pins in order."""
    found: list[tuple[str, str]] = []

    def strip(match: re.Match) -> str:
        found.append((match["path"], match["sha"]))
        return f"{match['path']}@"

    return PIN.sub(strip, text), found


def forward(old: str, new: str, api: Api) -> str | None:
    """Why moving a pin from `old` to `new` is not a move forward along spec's main, or None."""
    behind = api([f"repos/{SPEC}/compare/{old}...{new}"], False)
    if behind["status"] != "ahead":
        return f"{new[:8]} is not ahead of {old[:8]} ({behind['status']})"
    landed = api([f"repos/{SPEC}/compare/{new}...{MAIN}"], False)
    if landed["status"] not in ("ahead", "identical"):
        return f"{new[:8]} is not on {SPEC} {MAIN} ({landed['status']})"
    return None


#: A whole `uses:` value naming one of spec's workflows at a commit.
USES = re.compile(r"\Alemonfiber/spec/(?P<path>\S+)@(?P<sha>[0-9a-f]{40})\Z")

#: The files read as YAML, where a pin may move. Any other file under the
#: guarded directories may not change at all.
YAML_FILES = (".yml", ".yaml")


class Unsafe(ValueError):
    """YAML whose meaning two readers could disagree about."""


class Strict(yaml.SafeLoader):
    """A loader that refuses what lets one text mean two things: an anchor, an
    alias, a merge key, a key given twice and an explicit tag."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise Unsafe("an alias")
        event = self.peek_event()
        if getattr(event, "anchor", None):
            raise Unsafe(f"the anchor &{event.anchor}")
        if getattr(event, "tag", None) not in (None, "!"):
            raise Unsafe(f"the tag {event.tag}")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        seen = []
        for key, _ in node.value:
            if key.tag == "tag:yaml.org,2002:merge":
                raise Unsafe("a merge key")
            name = self.construct_object(key, deep=True)
            if name in seen:
                raise Unsafe(f"the key {name!r} twice")
            seen.append(name)
        return super().construct_mapping(node, deep)


def strict(text: str) -> object:
    """One YAML document, read by `Strict`."""
    loader = Strict(text)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def at_uses(where: tuple) -> bool:
    """Whether a place in a workflow is a job's `uses` or a step's."""
    return (len(where) == 3 and where[0] == "jobs" and where[2] == "uses") or (
        len(where) == 5
        and where[0] == "jobs"
        and where[2] == "steps"
        and isinstance(where[3], int)
        and where[4] == "uses"
    )


Differences = tuple[list[tuple], list[tuple[str, str, str]]]


def children(before: object, after: object) -> list[tuple[object, object, object]] | None:
    """The matching parts of two mappings or two lists, each as (key, before, after),
    or None where the two are not containers of the same shape."""
    if isinstance(before, dict) and isinstance(after, dict) and list(before) == list(after):
        return [(key, before[key], after[key]) for key in before]
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [(index, *pair) for index, pair in enumerate(zip(before, after, strict=True))]
    return None


def differences(before: object, after: object, where: tuple = ()) -> Differences:
    """Where two parsed workflows differ, other than a spec pin at a `uses`, and the pins that moved."""
    parts = children(before, after)
    if parts is not None:
        found: Differences = ([], [])
        for key, old_part, new_part in parts:
            elsewhere, moved = differences(old_part, new_part, (*where, key))
            found[0].extend(elsewhere)
            found[1].extend(moved)
        return found
    if isinstance(before, dict | list):
        # Two containers of another shape, which `children` would have paired.
        return [where], []
    if type(before) is type(after) and before == after:
        return [], []
    old = USES.match(before) if isinstance(before, str) else None
    new = USES.match(after) if isinstance(after, str) else None
    if at_uses(where) and old and new and old["path"] == new["path"]:
        return [], [(f"lemonfiber/spec/{old['path']}", old["sha"], new["sha"])]
    return [where], []


def judged(path: str, before: str, after: str, api: Api) -> list[str]:
    """What, in one changed file, is not a spec pin moving forward.

    Two readings, and both must agree. The text, with each pin's commit and
    version taken out, must be the same, so nothing a reader could parse
    differently has changed. And the two documents, each read by `Strict`, must
    differ only in a spec pin at a job's or a step's `uses`, so no commit that
    moved sits in a script, a string or anywhere else Actions reads as other
    than a workflow to call.
    """
    if not path.endswith(YAML_FILES):
        return [f"{path} changes, and only a workflow's spec pins may"]
    (shape_before, pinned_before), (shape_after, pinned_after) = pins(before), pins(after)
    if shape_before != shape_after or [p for p, _ in pinned_before] != [p for p, _ in pinned_after]:
        return [f"{path} changes more than spec's pins"]
    written = sorted(
        (p, was, now) for (p, was), (_, now) in zip(pinned_before, pinned_after, strict=True) if was != now
    )
    try:
        old, new = strict(before), strict(after)
    except (Unsafe, yaml.YAMLError) as unsafe:
        return [
            f"{path} holds YAML two readers could take differently ({unsafe}), so no change to it is judged a pin"
        ]
    elsewhere, moved = differences(old, new)
    if elsewhere:
        places = ", ".join(".".join(str(part) for part in place) or "the document" for place in elsewhere)
        return [f"{path} changes more than spec's pins, at {places}"]
    if sorted(moved) != written:
        # A commit that moved in the text and at no `uses`, in a comment say.
        return [f"{path} moves a spec commit somewhere Actions does not read as a workflow to call"]
    problems = []
    for workflow, was, now in moved:
        why = forward(was, now, api)
        if why:
            problems.append(f"{path} moves {workflow}: {why}")
    return problems


Incomplete = run_pull.Incomplete


def guarded_tree(repo: str, commit: str, api: Api) -> dict[str, tuple[str, str]]:
    """Every entry under the guarded directories at a commit: path to (mode, object).

    Read from git's own trees rather than the pull request's file list, which
    the forge stops at 3,000 files: a change listed past that would never be
    looked at. A tree the forge answers only in part is refused, never read as
    whole.
    """
    root = api([f"repos/{repo}/git/trees/{commit}"], False)
    if root.get("truncated"):
        raise Incomplete(f"the tree at {commit[:8]} came back truncated")
    github = next((one for one in root["tree"] if one["path"] == ".github"), None)
    if github is None:
        return {}
    if github["type"] != "tree":
        return {".github": (github["mode"], github["sha"])}
    below = api([f"repos/{repo}/git/trees/{github['sha']}?recursive=1"], False)
    if below.get("truncated"):
        raise Incomplete(f".github at {commit[:8]} came back truncated")
    return {
        f".github/{one['path']}": (one["mode"], one["sha"])
        for one in below["tree"]
        if guarded(f".github/{one['path']}") and one["type"] != "tree"
    }


#: The modes of a file git checks out as a file, rather than a link or a submodule.
FILE_MODES = ("100644", "100755")

#: Seconds the branch must have held the approved head before the label was added.
QUIET = run_pull.QUIET

#: An entry of git's tree: its mode and the object it names; None where the path is absent.
Entry = tuple[str, str] | None


def whole_tree(repo: str, commit: str, api: Api) -> dict[str, tuple[str, str]]:
    """Every file, link and submodule at a commit: path to (mode, object), refused where truncated."""
    answer = api([f"repos/{repo}/git/trees/{commit}?recursive=1"], False)
    if answer.get("truncated"):
        raise Incomplete(f"the tree at {commit[:8]} came back truncated")
    return {one["path"]: (one["mode"], one["sha"]) for one in answer["tree"] if one["type"] != "tree"}


def made(repo: str, base: str, commit: str, api: Api) -> dict[str, tuple[Entry, Entry]]:
    """Every path `commit` changes against its merge base with `base`, as (entry there, entry here).

    Read from git's trees as objects and modes, never as a diff of text: two
    changes are the same only where every path names the same objects at the
    merge base and at the head, so nothing a rendering of a change leaves out or
    normalises can make two changes read alike.
    """
    root = api([f"repos/{repo}/compare/{base}...{commit}"], False)["merge_base_commit"]["sha"]
    before, after = whole_tree(repo, root, api), whole_tree(repo, commit, api)
    return {
        path: (before.get(path), after.get(path))
        for path in sorted(set(before) | set(after))
        if before.get(path) != after.get(path)
    }


class Moved(ValueError):
    """The pull request's head is no longer the commit this run was started for."""


def current(repo: str, number: int, head: str, api: Api) -> dict:
    """The pull request, refused where its head has moved past the commit being judged."""
    pull = api([f"repos/{repo}/pulls/{number}"], False)
    if pull["head"]["sha"] != head:
        raise Moved(
            f"the pull request's head is {pull['head']['sha'][:8]}, not {head[:8]}, the commit this run "
            "was started for; the run started for its head judges it"
        )
    return pull


def problems(repo: str, number: int, head: str, api: Api) -> tuple[list[str], int]:
    """What the head commit changes that is not a spec pin moving forward, and how many files it moves.

    Every read names `head`, the commit the event this run answers was for, and
    never a branch, so what is judged is that commit whatever is pushed while
    the run reads. The verdict is a check on that commit, and branch protection
    asks for the check on the head it would merge: a push after a pass starts
    a run for the new head, and the old pass is on a commit that is no longer
    the head.
    """
    pull = current(repo, number, head, api)
    base = api([f"repos/{repo}/compare/{pull['base']['sha']}...{head}"], False)["merge_base_commit"]["sha"]
    before, after = guarded_tree(repo, base, api), guarded_tree(repo, head, api)
    found: list[str] = []
    moved = 0
    for path in sorted(set(before) | set(after)):
        if path not in after:
            found.append(f"{path} is removed")
        elif path not in before:
            found.append(f"{path} is added")
        elif before[path] == after[path]:
            continue
        elif before[path][0] != after[path][0] or after[path][0] not in FILE_MODES:
            found.append(f"{path} changes its mode from {before[path][0]} to {after[path][0]}")
        else:
            old = api([f"repos/{repo}/git/blobs/{before[path][1]}"], True)
            new = api([f"repos/{repo}/git/blobs/{after[path][1]}"], True)
            said = judged(path, str(old), str(new), api)
            found += said
            moved += not said
    current(repo, number, head, api)
    return found, moved


def listed(path: str, api: Api, key: str | None = None) -> list[dict]:
    """Every item of a list the forge pages, refused where it runs past `PAGES` pages."""
    return run_pull.listed(path, lambda one: api(one, False), key)


def role(repo: str, login: str, api: Api) -> str:
    answer = api([f"repos/{repo}/collaborators/{urllib.parse.quote(login, safe='')}/permission"], False)
    return answer.get("role_name") or "none"


def approval(
    repo: str, pull: dict, head: str, workflow: str, api: Api, label: str = APPROVED, quiet: int = QUIET
) -> str | None:
    """Why the pull request carries no approval for what `head` changes, or None where it does.

    `workflow` is the relay's file. Its runs for the pull request's branch are
    the forge's record of each head the branch had: a push starts one, and so
    does every label. The forge, not the pull request, stamps each run with its
    head and time; a relay the branch rewrote to start no run leaves the
    approval unconfirmed.
    """
    if label not in [one["name"] for one in pull["labels"]]:
        return f"it carries no `{label}` label"
    number = pull["number"]
    events = listed(f"repos/{repo}/issues/{number}/timeline", api)
    moves = [e for e in events if e["event"] in ("labeled", "unlabeled") and e["label"]["name"] == label]
    if not moves or moves[-1]["event"] != "labeled":
        return f"no event on it says when `{label}` was added"
    who = (moves[-1].get("actor") or {}).get("login")
    if not who or role(repo, who, api) not in APPROVERS:
        return f"`{label}` was added by {who or 'nobody the forge names'}, who does not maintain {repo}"
    at = moves[-1]["created_at"]
    source = pull["head"]["repo"]["full_name"]
    runs = run_pull.relay_runs(repo, workflow, source, pull["head"]["ref"], lambda one: api(one, False))
    labelled = run_pull.labelled_head(runs, events, at, label, quiet)
    if isinstance(labelled, str):
        return labelled
    approved, since = labelled
    print(
        f"::notice::`{label}` was added at {at} on {approved}, which held the branch from {since}; "
        f"the approval is for the change that commit makes (Q-R83)."
    )
    if approved == head:
        return None
    base = pull["base"]["sha"]
    try:
        then = made(repo, base, approved, api)
    except subprocess.CalledProcessError:
        return f"{approved[:8]}, its head when `{label}` was added at {at}, cannot be read, so what was approved is unknown"
    if then != made(repo, base, head, api):
        return f"what {head[:8]} changes is not what {approved[:8]} changed when `{label}` was added at {at}"
    return None


def relay_file(given: str) -> str | None:
    """The relay's file, from `--relay`; None, said, where it is not a workflow's path."""
    relay = RELAY_PATH.fullmatch(given)
    if not relay:
        print(f"::error::--relay {given!r} is not a workflow's path, so the relay's runs cannot be read")
        return None
    return relay["file"]


def said(found: list[str], moved: int, unapproved: str | None, label: str = APPROVED) -> int:
    """The verdict on what the pull request changes, printed, and its exit code."""
    if found and unapproved is None:
        for change in found:
            print(f"::notice::{change}, and a maintainer approved it with `{label}` (Q-R83).")
        return 0
    if found:
        for change in found:
            print(
                f"::error::{change}. A change to what the checks run is merged by a maintainer, "
                f"not by this check (Q-R83)."
            )
        print(
            f"::error::A maintainer approves it by adding `{label}` for the change it makes, and that has "
            f"not happened: {unapproved}."
        )
        return 1
    if moved:
        print(f"{moved} workflow file(s) change only spec's pins, each moving forward along {SPEC} {MAIN}.")
    else:
        print("No workflow or action changes.")
    return 0


def verdict(args: argparse.Namespace, workflow: str, api: Api) -> int:
    """The verdict on the pull request, printed, and its exit code."""
    try:
        if args.number is None:
            pull = run_pull.pull_of_run(
                args.repo, args.source, args.branch, args.head, lambda one: api(one, False)
            )
            if pull is None:
                print(f"No open pull request has the head {args.head[:8]} on {args.source} {args.branch}.")
                return NO_PULL
            args.number = pull["number"]
        found, moved = problems(args.repo, args.number, args.head, api)
        unapproved = (
            approval(
                args.repo,
                current(args.repo, args.number, args.head, api),
                args.head,
                workflow,
                api,
                args.label,
                args.quiet,
            )
            if found
            else None
        )
        if found:
            current(args.repo, args.number, args.head, api)
    except Moved as moved_on:
        print(f"::error::{moved_on}.")
        return 1
    except run_pull.Ambiguous as ambiguous:
        print(f"::error::{ambiguous}.")
        return 1
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        UnicodeDecodeError,
        KeyError,
        TypeError,
        Incomplete,
    ) as broken:
        detail = getattr(broken, "stderr", "") or broken
        print(
            f"::error::The pull request could not be read, so nothing says its checks are its base's: {detail}"
        )
        return 2
    return said(found, moved, unapproved, args.label)


def posted(args: argparse.Namespace, code: int, text: str, api: Api) -> int:
    """The verdict posted under the name `--check` on the head; 0 once posted, 2 where it was not."""
    passed = code == 0
    if args.post == "status":
        what = "status"
        fields = {
            "state": "success" if passed else "failure",
            "context": args.check,
            "description": TITLES[code][:DESCRIPTION],
        }
        if args.details:
            fields["target_url"] = args.details
        request = ["--method", "POST", f"repos/{args.repo}/statuses/{args.head}"]
    else:
        what = "check run"
        lines = [line.split("::", 2)[-1] for line in text.splitlines() if line.strip()]
        fields = {
            "name": args.check,
            "head_sha": args.head,
            "status": "completed",
            "conclusion": "success" if passed else "failure",
            "output[title]": TITLES[code],
            "output[summary]": "\n\n".join(lines)[:SUMMARY] or "Nothing was said.",
        }
        if args.details:
            fields["details_url"] = args.details
        request = ["--method", "POST", f"repos/{args.repo}/check-runs"]
    for key, value in fields.items():
        request += ["-f", f"{key}={value}"]
    try:
        api(request, False)
    except (subprocess.CalledProcessError, json.JSONDecodeError) as broken:
        print(
            f"::error::The verdict could not be posted as `{args.check}` on {args.head[:8]}: {getattr(broken, 'stderr', '') or broken}"
        )
        return 2
    print(f"Posted `{args.check}` as a {what}, {'success' if passed else 'failure'}, on {args.head}.")
    return 0


def main(argv: list[str] | None = None, api: Api = gh) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True)
    parser.add_argument("--head", required=True, help="the head commit the run was started for")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--number", type=int, help="the pull request")
    which.add_argument("--source", help="the repository the head came from; --branch names the branch")
    parser.add_argument("--branch", help="the branch the head came from, with --source")
    parser.add_argument("--relay", required=True, help="the relay's path, whose runs record each head")
    parser.add_argument("--label", default=APPROVED, help="the label a maintainer approves a change with")
    parser.add_argument(
        "--quiet", type=int, default=QUIET, help="seconds a head is held before a label approves it"
    )
    parser.add_argument("--check", help="post the verdict under this name on the head")
    parser.add_argument(
        "--post", choices=POSTS, default=POSTS[0], help="post it as a commit status, or as a check run"
    )
    parser.add_argument("--details", help="the address the posted check run links to")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.head):
        print(f"::error::--head {args.head!r} is not a commit, so there is nothing to judge")
        return 2
    if args.source is not None and (not run_pull.REPOSITORY.fullmatch(args.source) or not args.branch):
        print(
            f"::error::--source {args.source!r} with --branch {args.branch!r} names no branch, so there is nothing to judge"
        )
        return 2
    workflow = relay_file(args.relay)
    if workflow is None:
        return 2
    if not args.check:
        code = verdict(args, workflow, api)
        return 0 if code == NO_PULL else code
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = verdict(args, workflow, api)
    sys.stdout.write(out.getvalue())
    if code == NO_PULL:
        return 0
    return posted(args, code, out.getvalue(), api)


if __name__ == "__main__":
    sys.exit(main())
