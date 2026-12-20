#!/usr/bin/env python3
"""The images a plugin's repository builds for its other services — REPO-R112, REPO-R113.

A first-party plugin's repository may build, for each service of its plugin whose
upstream publishes no image, one image from that upstream's source (REPO-R112), and, for
a service whose upstream publishes one, one image built on that upstream image at a
release pinned by digest, with the repository's own patches applied (REPO-R113). Either
is named after the service under the repository's own: `ghcr.io/lemonfiber-plugins/<id>/<service>`,
the service `<id>` included where the repository builds an adapter, since that runs as
`<id>-adapter`. Each is built from `images/<service>/Dockerfile`, whose `ARG VERSION=<release>`
names the upstream release it builds; a Dockerfile whose last `FROM` takes its tag from
that release patches the upstream image it names, which it pins by digest.
`nested-image` publishes it from each commit on main that changes `images/<service>/`, one
digest under two tags, `main-<first 12 of the commit>` and `<release>-<first 12 of the
commit>`, neither ever moved; the manifest pins the second, so its `tag` names the
upstream release (OPS-R90).

`settle` answers, as JSON, one entry per image the push publishes: every image under
`images/` where `--changed` is not given, and otherwise those whose directory holds a
path standard input names, one a line. An image is built before `plugin.toml` names it, so
a service's first image is published before the change pinning its digest, and a service
may run the upstream image its patched image is built on until then. It refuses a
directory named as no service may be or after the repository's own image, one naming a
service of `plugin.toml` whose `image` names another, a Dockerfile naming no release, and
a patched image pinning no upstream image by digest.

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
from patterns import DIGEST

IMAGES = "images"
DOCKERFILE = "Dockerfile"
VERSION = re.compile(r"(?m)^ARG\s+VERSION=(\S+)\s*$")
FROM = re.compile(r"(?im)^FROM\s+(?:--\S+\s+)*(\S+)")
RELEASED = re.compile(r":\$(?:\{VERSION\}|VERSION\b)")
PINNED = re.compile(
    r"\A(?P<image>[^\s:@/]+(?::\d+)?(?:/[^\s:@/]+)*):(?P<tag>[^\s:@/]+)@(?P<digest>sha256:[0-9a-f]{64})\Z"
)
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


def base(dockerfile: str, version: str) -> dict[str, str] | None:
    """The upstream image `dockerfile` patches, with the tag and digest it pins, where its
    last `FROM` takes the release's tag; None where it builds from source."""
    stages = FROM.findall(dockerfile)
    if not stages or not RELEASED.search(stages[-1]):
        return None
    pinned = PINNED.match(RELEASED.sub(f":{version}", stages[-1]))
    if pinned is None or pinned["tag"] != version:
        raise Refused(f"patches {stages[-1]}, which pins no image by its release and digest")
    if orgs.built_in(pinned["image"]) is not None:
        raise Refused(f"patches {pinned['image']}, an image lemonfiber builds, not an upstream's")
    return {"image": pinned["image"], "tag": version, "digest": pinned["digest"]}


def patched(dockerfile: str, version: str) -> str | None:
    """The upstream image `dockerfile` patches, where its last `FROM` takes the release's tag."""
    based = base(dockerfile, version)
    return based["image"] if based else None


def rebased(dockerfile: str, tag: str, digest: str) -> str:
    """`dockerfile`, which patches an upstream image, built on that image at `tag` and
    `digest` instead: its one `ARG VERSION=` and the digest its last `FROM` pins moved,
    and nothing else."""
    was = base(dockerfile, release(dockerfile))
    if was is None:
        raise Refused("patches no upstream image, so it has no base to move")
    if not TAG.match(tag) or not DIGEST.match(digest):
        raise Refused(f"cannot be moved to {tag!r} at {digest!r}")
    named = VERSION.search(dockerfile)
    written = f"{dockerfile[: named.start(1)]}{tag}{dockerfile[named.end(1) :]}"
    last = list(FROM.finditer(written))[-1]
    stage = written[last.start(1) : last.end(1)]
    moved = stage.replace(f"@{was['digest']}", f"@{digest}")
    return f"{written[: last.start(1)]}{moved}{written[last.end(1) :]}"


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
    if service == plugin + ADAPTER or (service == plugin and plugin + ADAPTER not in services):
        raise Refused(f"{at} names the service that runs {own}, the repository's own image")
    if not orgs.NAME.match(service):
        raise Refused(f"{at} is named as no service may be")
    dockerfile = directory / DOCKERFILE
    if dockerfile.is_symlink() or not dockerfile.is_file():
        raise Refused(f"{at} holds no {DOCKERFILE}")
    text = dockerfile.read_text(encoding="utf-8")
    try:
        version = release(text)
        upstream = patched(text, version)
    except Refused as refused:
        raise Refused(f"{at}/{DOCKERFILE} {refused}") from None
    image = f"{own}/{service}"
    if service in services and (runs := services[service].get("image")) not in {image, upstream} - {None}:
        raise Refused(f"{at} builds {image}, and service {service} runs {runs}")
    built_on = f"{upstream}:{version}" if upstream else ""
    return {"service": service, "context": at, "image": image, "release": version, "built_on": built_on}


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
        print(f"::error::{refused} (REPO-R112, REPO-R113)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
