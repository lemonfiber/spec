#!/usr/bin/env python3
"""The ports a first-party plugin publishes, held to be its own among every other's — REPO-R122.

    ports.py --repository <owner/name> [--directory .] [--base <commit>] [--pull-head <commit>]

One port answers for one service, and a lemonfiber refuses a plugin publishing a port the
stack it ships holds. That reads the plugins the bundle pins and no other, so two
first-party plugins one operator may run side by side can still publish one port. Here
every port a change has `plugin.toml` publish, by a service's `port` or a `publish`, is held
to the ones every other first-party plugin publishes on its repository's `main`, and one
that another holds is refused naming both. A port the manifest published at the commit the
change is made on is not the change's, so a change adding none asks nobody and is stopped by
no other repository. Where that commit cannot be read (`spoken.py`), every port is held. A service whose `replaces` names the other takes its
place and so its port, and is no clash.

The other plugins are the ones `30-repos/repos.toml`, beside this script's directory,
lists: every repository in `lemonfiber-plugins`, and each that builds a stack service's
image. One holding no `plugin.toml` publishes nothing. One that cannot be read is asked
again, over half a minute, and then leaves the question unanswered, which fails. Each is one
request to raw.githubusercontent.com, with no token, since every repository is public.

Exit 0 = every port the change adds is this plugin's alone, 1 = one is not (each named on standard error),
2 = usage, or a manifest that cannot be read.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time
import tomllib
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import orgs
import spoken

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = "plugin.toml"
HELD_AT = "https://raw.githubusercontent.com/{repository}/main/" + MANIFEST
#: How long it waits before each further try, in seconds.
WAITS = (2, 4, 8, 16)
AT_ONCE = 8


class Unread(Exception):
    """Why a manifest could not be read."""


def others(registry: dict, repository: str) -> list[str]:
    """`<org>/<name>` of every other repository a first-party plugin may be held in."""
    held = [
        f"{entry.get('org', orgs.CORE_ORG)}/{entry['name']}"
        for entry in orgs.entries(registry)
        if entry.get("org") == orgs.PLUGINS_ORG or "service" in entry
    ]
    return [one for one in held if one.lower() != repository.lower()]


def published(manifest: dict) -> list[tuple[int, dict]]:
    """Each port `manifest` publishes, with the service publishing it."""
    return [
        (port, service)
        for service in manifest.get("service", [])
        for port in (service.get("port"), *(row.get("port") for row in service.get("publish", [])))
        if port is not None
    ]


def before(directory: pathlib.Path, base: str, pull_head: str) -> set[int]:
    """Each port the manifest in `directory` published at the commit the change checked out
    there is made on, none where that cannot be read."""
    try:
        commit = spoken.base_of(directory, base, pull_head)
        shown = spoken.git(directory, "show", "--end-of-options", f"{commit}:./{MANIFEST}")
        return {port for port, _ in published(tomllib.loads(shown.stdout))}
    except (spoken.Unread, ValueError) as why:
        print(f"Every port is held, since what it published before is not read: {why}")
        return set()


def clashes(mine: list[tuple[int, dict]], theirs: dict, holder: str) -> list[str]:
    """Each port `mine` publishes that a service of `theirs`, held in `holder`, publishes too,
    neither taking the other's place."""
    return [
        f"service {one['id']} publishes {port}, the port {holder} publishes {other['id']} on, and one port "
        "answers for one service (REPO-R122)"
        for port, one in mine
        for taken, other in published(theirs)
        if port == taken and one.get("replaces") != other["id"] and other.get("replaces") != one["id"]
    ]


def fetched(repository: str) -> dict:
    """The manifest `repository` holds on its `main`, empty where it holds none."""
    for wait in (*WAITS, None):
        try:
            with urllib.request.urlopen(HELD_AT.format(repository=repository), timeout=30) as answer:
                return tomllib.loads(answer.read().decode("utf-8"))
        except (OSError, ValueError) as why:
            if isinstance(why, urllib.error.HTTPError) and why.code == 404:
                return {}
            said = why
        if wait is not None:
            time.sleep(wait)
    raise Unread(f"{repository}'s {MANIFEST} could not be read: {said}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repository", required=True)
    parser.add_argument("--directory", type=pathlib.Path, default=pathlib.Path())
    parser.add_argument("--base", default="")
    parser.add_argument("--pull-head", default="")
    args = parser.parse_args(argv)
    try:
        mine = tomllib.loads((args.directory / MANIFEST).read_text(encoding="utf-8"))
        kept = before(args.directory, args.base, args.pull_head)
        added = [(port, service) for port, service in published(mine) if port not in kept]
        if not added:
            print("It publishes no port it did not publish before.")
            return 0
        held = others(orgs.load(ROOT / orgs.REGISTRY), args.repository)
        with ThreadPoolExecutor(AT_ONCE) as reading:
            manifests = list(reading.map(fetched, held))
    except (OSError, ValueError, Unread) as why:
        print(f"::error::{why}", file=sys.stderr)
        return 2
    found = [one for holder, theirs in zip(held, manifests, strict=True) for one in clashes(added, theirs, holder)]
    for one in found:
        print(f"::error file={MANIFEST}::{one}", file=sys.stderr)
    if not found:
        ports = ", ".join(str(port) for port, _ in added)
        print(f"No other of {len(held)} first-party plugins publishes {ports}.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
