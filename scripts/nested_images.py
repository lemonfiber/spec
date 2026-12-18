#!/usr/bin/env python3
"""The images a plugin's repository builds for its other services — REPO-R112.

A first-party plugin's repository may build, for each service of its plugin whose
upstream publishes no image, one image from that upstream's source, named after the
service under the repository's own: `ghcr.io/lemonfiber-plugins/<id>/<service>`. Each is
built from `images/<service>/Dockerfile`, whose `ARG VERSION=<release>` names the
upstream release it builds. `nested-image` publishes it from each commit on main that
changes `images/<service>/`, one digest under two tags, `main-<first 12 of the commit>`
and `<release>-<first 12 of the commit>`, neither ever moved; the manifest pins the
second, so its `tag` names the upstream release (OPS-R90).

`settle` answers, as JSON, one entry per image the push publishes: every image under
`images/` where `--changed` is not given, and otherwise those whose directory holds a
path standard input names, one a line. An image is built before `plugin.toml` names it, so
a service's first image is published before the change pinning its digest. It refuses a
directory named as no service may be or after the repository's own image, one naming a
service of `plugin.toml` whose `image` names another, and a Dockerfile naming no release.

    nested_images.py settle --repository <owner>/<name> [--changed < <paths>]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tomllib

import orgs

IMAGES = "images"
DOCKERFILE = "Dockerfile"
VERSION = re.compile(r"(?m)^ARG\s+VERSION=(\S+)\s*$")
COMMIT = 12
TAG = re.compile(rf"^[A-Za-z0-9_][A-Za-z0-9_.-]{{0,{127 - 1 - COMMIT}}}$")
ADAPTER = "-adapter"


class Refused(Exception):
    """Why an image under `images/` is not one the repository may build."""


def release(dockerfile: str) -> str:
    """The upstream release `dockerfile` builds, as its `ARG VERSION=` names it."""
    named = VERSION.findall(dockerfile)
    if len(named) != 1:
        raise Refused(f"names {len(named)} upstream releases in ARG VERSION=, and builds one")
    if not TAG.match(named[0]):
        raise Refused(f"names {named[0]!r} in ARG VERSION=, which with the commit beside it is no tag")
    return named[0]


def plugin_of(repository: str) -> tuple[str, str]:
    """The image `repository` publishes, and the plugin it is."""
    own = orgs.image_of(repository)
    if own is None or not own.startswith(f"{orgs.HOST}/{orgs.PLUGINS_ORG}/"):
        raise Refused(f"{repository} is not a plugin's repository in {orgs.PLUGINS_ORG}")
    return own, own.rsplit("/", 1)[-1]


def built(directory: pathlib.Path, own: str, services: dict[str, dict]) -> dict[str, str]:
    """The image `directory` under `images/` builds, with what names it."""
    service = directory.name
    at = f"{IMAGES}/{service}"
    if directory.is_symlink() or not directory.is_dir():
        raise Refused(f"{at} is not a directory")
    plugin = own.rsplit("/", 1)[-1]
    if service in (plugin, plugin + ADAPTER):
        raise Refused(f"{at} names the service that runs {own}, the repository's own image")
    if not orgs.NAME.match(service):
        raise Refused(f"{at} is named as no service may be")
    image = f"{own}/{service}"
    if service in services and (runs := services[service].get("image")) != image:
        raise Refused(f"{at} builds {image}, and service {service} runs {runs}")
    dockerfile = directory / DOCKERFILE
    if dockerfile.is_symlink() or not dockerfile.is_file():
        raise Refused(f"{at} holds no {DOCKERFILE}")
    try:
        version = release(dockerfile.read_text(encoding="utf-8"))
    except Refused as refused:
        raise Refused(f"{at}/{DOCKERFILE} {refused}") from None
    return {"service": service, "context": at, "image": image, "release": version}


def settled(root: pathlib.Path, repository: str, changed: list[str] | None) -> list[dict[str, str]]:
    """Each image under `root/images/` the push publishes, with what names it."""
    own, _ = plugin_of(repository)
    manifest = tomllib.loads((root / "plugin.toml").read_text(encoding="utf-8"))
    services = {str(one.get("id")): one for one in manifest.get("service", [])}
    beneath = root / IMAGES
    directories = sorted(beneath.iterdir()) if beneath.is_dir() else []
    return [
        built(directory, own, services)
        for directory in directories
        if changed is None or any(path.startswith(f"{IMAGES}/{directory.name}/") for path in changed)
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    asked = parser.add_subparsers(dest="asked", required=True)
    settle = asked.add_parser("settle")
    settle.add_argument("--repository", required=True)
    settle.add_argument("--changed", action="store_true")
    args = parser.parse_args(argv)
    changed = [line for line in sys.stdin.read().splitlines() if line] if args.changed else None
    try:
        print(json.dumps(settled(pathlib.Path("."), args.repository, changed)))
    except Refused as refused:
        print(f"::error::{refused} (REPO-R112)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
