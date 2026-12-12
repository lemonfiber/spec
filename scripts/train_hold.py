#!/usr/bin/env python3
"""An upstream pin waits while a train tag waits for its own pin — REPO-R98, OPS-R91.

A train tags a first-party plugin at the version its manifest declares, and the image
that tag publishes is built from that commit: an adapter writes the release and digest
of the upstream it fronts into itself from the manifest there. The catalogue takes the
plugin at the merge of the train's own pin of that image, so an upstream pin merged
between the tag and that pin puts a manifest in the bundle whose upstream the published
image does not list, and the install refuses it. A published tag never moves (OPS-R90),
so nothing built afterwards can repair it; the only guard is that no upstream pin
merges in that window.

`held` says whether the window is open for a repository: it carries the tag
`v<version>` of the version its manifest declares, no pull request from the train's pin
branches has merged since that tag's commit, and the core carries no tag of that version
yet. The core's tags are read over git, since the token is the plugin repository's
alone. `upstream-pin` arms a pull request only where the window is closed, and disarms
it where it is open.

`disarm` switches off auto-merge on every open upstream pin pull request of a
repository, on the repository's own `upstream-pin/` branches; `execute-version` runs it
for each repository it has just tagged, so a pull request armed before the tag waits too.
The next `upstream-pins` run arms it again once the window has closed.

Usage:
  train_hold.py held --repo <owner/name> --manifest <plugin.toml>
  train_hold.py disarm --repo <owner/name>

`held` prints `held=yes` or `held=no` on standard output, the reason on standard error.
`disarm` names each pull request it disarmed. Exit 0 where the forge answered, 2 where the
arguments are malformed or the forge could not be read or written.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable

#: The branches a train's own pin of a plugin's image is proposed on (OPS-R91).
TRAIN_PIN_BRANCHES = ("release/adapter-pin", "release/image-pin")

#: The prefix of every upstream pin's rolling branch (REPO-R98).
UPSTREAM_PIN_PREFIX = "upstream-pin/"

#: The repository whose tag of a version ends that version's train.
CORE = "lemonfiber"

#: The most pull requests one listing asks for.
PER_PAGE = 100

SLUG = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._][A-Za-z0-9._-]*\Z")
VERSION = re.compile(r"\A[0-9]+\.[0-9]+\.[0-9]+\Z")

DISARM = "mutation($id: ID!) { disablePullRequestAutoMerge(input: {pullRequestId: $id}) { clientMutationId } }"

Api = Callable[..., object]
Remote = Callable[[str, str], bool]


def gh(method: str, path: str, payload: dict | None = None) -> object:
    """One call through `gh api`, the payload as JSON on its standard input."""
    args = ["gh", "api", "--method", method, path]
    if payload is not None:
        args += ["--input", "-"]
    done = subprocess.run(
        args,
        input=json.dumps(payload) if payload is not None else None,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout) if done.stdout.strip() else {}


def remote_tagged(repo: str, tag: str) -> bool:
    """Whether the public repository `repo` carries `tag`, read over git, which no token scopes."""
    done = subprocess.run(
        ["git", "ls-remote", "--tags", f"https://github.com/{repo}", f"refs/tags/{tag}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return any(line.endswith(f"\trefs/tags/{tag}") for line in done.stdout.splitlines())


def tagged(repo: str, tag: str, api: Api) -> str:
    """The commit `repo` carries `tag` at, or nothing where it carries no such tag."""
    refs = api("GET", f"repos/{repo}/git/matching-refs/tags/{tag}")
    for ref in refs if isinstance(refs, list) else []:
        if ref.get("ref") == f"refs/tags/{tag}":
            return ref["object"]["sha"]
    return ""


def pinned_since(repo: str, since: str, api: Api) -> bool:
    """Whether a pull request from one of the train's pin branches merged after `since`."""
    owner = repo.split("/", 1)[0]
    for branch in TRAIN_PIN_BRANCHES:
        pulls = api("GET", f"repos/{repo}/pulls?state=closed&head={owner}:{branch}&per_page={PER_PAGE}")
        for pull in pulls if isinstance(pulls, list) else []:
            merged = pull.get("merged_at")
            if merged and merged > since:
                return True
    return False


def held(repo: str, version: str, api: Api, remote: Remote = remote_tagged) -> tuple[bool, str]:
    """Whether a train tag of `version` in `repo` still waits for its own pin, and why."""
    tag = f"v{version}"
    commit = tagged(repo, tag, api)
    if not commit:
        return False, f"{repo} carries no {tag}"
    owner = repo.split("/", 1)[0]
    if remote(f"{owner}/{CORE}", tag):
        return False, f"{owner}/{CORE} carries {tag}, so the {version} train is over"
    since = api("GET", f"repos/{repo}/commits/{commit}")["commit"]["committer"]["date"]
    if pinned_since(repo, since, api):
        return False, f"the train's pin of {repo}'s {tag} has merged"
    return True, (
        f"{repo} carries {tag} at {commit[:8]} and the train's pin of the image it published has not "
        f"merged: an upstream pin merged now would put a manifest in the bundle whose upstream that image does not list"
    )


def disarmed(repo: str, api: Api) -> list[int]:
    """Every open upstream pin pull request of `repo`'s own, with auto-merge switched off."""
    pulls = api("GET", f"repos/{repo}/pulls?state=open&per_page={PER_PAGE}")
    done = []
    for pull in pulls if isinstance(pulls, list) else []:
        head = pull.get("head") or {}
        if not (head.get("ref") or "").startswith(UPSTREAM_PIN_PREFIX):
            continue
        if (head.get("repo") or {}).get("full_name") != repo or not pull.get("auto_merge"):
            continue
        answer = api("POST", "graphql", {"query": DISARM, "variables": {"id": pull["node_id"]}})
        if isinstance(answer, dict) and answer.get("errors"):
            raise subprocess.CalledProcessError(1, "gh api graphql", stderr=json.dumps(answer["errors"]))
        done.append(pull["number"])
    return done


def declared(manifest: pathlib.Path) -> str:
    """The version the manifest declares, or nothing where it declares none."""
    version = tomllib.loads(manifest.read_text(encoding="utf-8")).get("plugin", {}).get("version", "")
    return version if isinstance(version, str) and VERSION.match(version) else ""


def main(argv: list[str] | None = None, api: Api = gh, remote: Remote = remote_tagged) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    asked = parser.add_subparsers(dest="asked", required=True)
    one = asked.add_parser("held")
    one.add_argument("--repo", required=True)
    one.add_argument("--manifest", required=True, type=pathlib.Path)
    two = asked.add_parser("disarm")
    two.add_argument("--repo", required=True)
    args = parser.parse_args(argv)
    if not SLUG.match(args.repo):
        print(f"'{args.repo}' is not a repository", file=sys.stderr)
        return 2
    try:
        if args.asked == "disarm":
            for number in disarmed(args.repo, api):
                print(f"{args.repo}#{number} disarmed: a train tag waits for its own pin")
            return 0
        version = declared(args.manifest)
        if not version:
            print("held=no")
            print(f"{args.manifest} declares no version", file=sys.stderr)
            return 0
        waits, why = held(args.repo, version, api, remote)
        print(f"held={'yes' if waits else 'no'}")
        print(why, file=sys.stderr)
        return 0
    except (subprocess.CalledProcessError, KeyError, OSError, tomllib.TOMLDecodeError) as failure:
        print(f"the forge could not be read or written: {getattr(failure, 'stderr', '') or failure}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
