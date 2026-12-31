#!/usr/bin/env python3
"""What a first-party plugin's Dockerfile stands in for, whether a built part's
revision may ship: only once its own image is pinned — ARCH-R285; and what its image is
built on — ARCH-R446, OPS-R91.

    first_pin.py ships --repository <owner/name> [--directory .]
    first_pin.py stands-in --repository <owner/name> [--directory .]
    first_pin.py pinned --repository <owner/name> [--directory .]
    first_pin.py base --repository <owner/name> [--directory .]

`base` prints `base=<image>:<tag>` for `$GITHUB_OUTPUT`, the image and tag the
`Dockerfile`'s last `FROM` names, or `base=` where it names no tag or there is no
`Dockerfile`. It reads no manifest, since an image built apart from the plugin that
runs it has none beside it. It is the release a published image is built on, which
`manifest-pin` moves `built_on.release` and the proofs expecting it to.

`stands-in` prints what the image the `Dockerfile` builds stands in for when the live
pass records: `adapter` where a service fronts one, or where the service whose id is the
plugin's speaks a contract itself and runs the image the repository builds; `built` where
no service speaks a contract and the service whose id is the plugin's runs the image the
repository builds; `built unpinned` where no service speaks a contract and that service runs exactly the
image and digest the `Dockerfile`'s last `FROM` names, a tag between them aside; and
nothing otherwise, or where there is no `Dockerfile`.

`pinned` prints `<image>@<digest>`, one to a line, of each service the image the
`Dockerfile` builds does not stand in for: those the live pass records from their pin.

A part whose tree holds a `Dockerfile` builds the image its service whose id is the
plugin's runs. Until the first pin of that image merges, its manifest names the
upstream image the `Dockerfile` builds on, which lacks what the `Dockerfile` adds for the
posture lemonfiber runs it under. Such a revision is recorded from the image it builds,
and ships nothing: it is refused here wherever that service runs the image the
`Dockerfile`'s last `FROM` names, at any digest, and not the image it builds.

The image a repository builds is the one its name says (REPO-R112, `orgs.py`):
`lemonfiber/lemonfiber-<id>` builds `ghcr.io/lemonfiber/<id>`, an upstream rebuilt for
the plugin `<id>`, and `lemonfiber-plugins/<id>` builds `ghcr.io/lemonfiber-plugins/<id>`,
the plugin's own image, which its adapter runs where it has one.

A tree with no `Dockerfile`, or whose service of the plugin's id runs any other image,
is not refused: an adapter's `Dockerfile` builds on a base its upstream does not run.

`--directory` names a directory under the working directory, and its `plugin.toml` and
`Dockerfile` are read only where each resolves beneath it.

`ships` prints nothing where the revision may ship. Exit 0 = it may, or `stands-in`
answered, 1 = it may not (named on standard error), 2 = usage or a manifest that cannot
be read.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import orgs

REFERENCE = re.compile(
    r"(?P<image>(?:[^@/:]+(?::\d+)?/)?[^@:]+)(?::(?P<tag>[^@/]+))?(?:@(?P<digest>sha256:[0-9a-f]{64}))?"
)


def last_from(dockerfile: str) -> re.Match[str] | None:
    """The image reference the last `FROM` of `dockerfile` names, flags and a stage name
    aside, or none where it names none."""
    stages = [
        line.split()[1:]
        for line in dockerfile.splitlines()
        if line.split()[:1] and line.split()[0].upper() == "FROM"
    ]
    words = [word for word in (stages[-1] if stages else []) if not word.startswith("--")]
    return REFERENCE.fullmatch(words[0]) if words else None


def built_on(dockerfile: str) -> tuple[str, str | None] | None:
    """The image and digest the last `FROM` of `dockerfile` names, or none where it names
    no image reference."""
    found = last_from(dockerfile)
    return (found["image"], found["digest"]) if found else None


def base_of(dockerfile: str | None) -> str:
    """`<image>:<tag>` as the last `FROM` of `dockerfile` names them; empty where it names
    no tag or there is no `Dockerfile`."""
    found = last_from(dockerfile) if dockerfile is not None else None
    return f"{found['image']}:{found['tag']}" if found and found["tag"] else ""


def unshipped(manifest: dict, dockerfile: str | None, own: str) -> str | None:
    """Why a revision whose manifest is `manifest` and whose `Dockerfile` is `dockerfile`,
    building the image `own`, may not ship, or none where it may."""
    if dockerfile is None:
        return None
    plugin = manifest.get("plugin", {}).get("id", "")
    base = built_on(dockerfile)
    for service in manifest.get("service", []):
        image = service.get("image", "")
        if service.get("id") != plugin or image == own or base is None or image != base[0]:
            continue
        return (
            f"service {plugin} runs {image}, the image its Dockerfile builds on, not {own}, "
            "the image it builds: this revision ships nothing until the first pin of that "
            "image merges"
        )
    return None


def speaks_itself(service: dict, plugin: str, own: str) -> bool:
    """Whether `service` is the plugin's own, speaks a contract and runs the image `own`."""
    return service.get("id") == plugin and bool(service.get("speaks")) and service.get("image") == own


def pinned(manifest: dict, dockerfile: str | None, own: str) -> list[str]:
    """The pin of each service the image `own`, which `dockerfile` builds, does not stand
    in for, as `<image>@<digest>`."""
    plugin = manifest.get("plugin", {}).get("id", "")
    stands = stands_in(manifest, dockerfile, own).split(" ")[0]

    def is_stood_in_for(service: dict) -> bool:
        if stands == "adapter":
            return "fronts" in service or speaks_itself(service, plugin, own)
        return stands == "built" and service.get("id") == plugin

    return [
        f"{one['image']}@{one['digest']}" for one in manifest.get("service", []) if not is_stood_in_for(one)
    ]


def stands_in(manifest: dict, dockerfile: str | None, own: str) -> str:
    """What the image `own`, which `dockerfile` builds, stands in for in a manifest `manifest`."""
    if dockerfile is None:
        return ""
    services = manifest.get("service", [])
    plugin = manifest.get("plugin", {}).get("id", "")
    ours = [one for one in services if one.get("id") == plugin]
    base = built_on(dockerfile)
    if any("fronts" in one for one in services):
        return "adapter"
    if any(one.get("speaks") for one in services):
        return "adapter" if any(speaks_itself(one, plugin, own) for one in services) else ""
    if any(one.get("image") == own for one in ours):
        return "built"
    if (
        base is not None
        and base[1] is not None
        and any((one.get("image"), one.get("digest")) == base for one in ours)
    ):
        return "built unpinned"
    return ""


def beneath(root: pathlib.Path, raw: str) -> pathlib.Path | None:
    """`raw` resolved, where it lies under `root`; none where it leads out of it."""
    path = (root / raw).resolve()
    return path if path.is_relative_to(root) else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("asked", choices=("ships", "stands-in", "pinned", "base"))
    parser.add_argument("--repository", required=True)
    parser.add_argument("--directory", default=".")
    asked = parser.parse_args(argv)
    root = beneath(pathlib.Path.cwd().resolve(), asked.directory)
    found = root and beneath(root, "plugin.toml")
    dockerfile = root and beneath(root, "Dockerfile")
    if not found or not dockerfile:
        print(f"{asked.directory} leads out of the working directory", file=sys.stderr)
        return 2
    text = dockerfile.read_text(encoding="utf-8") if dockerfile.is_file() else None
    if asked.asked == "base":
        print(f"base={base_of(text)}")
        return 0
    try:
        manifest = tomllib.loads(found.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as unread:
        print(f"plugin.toml could not be read: {unread}", file=sys.stderr)
        return 2
    own = orgs.image_of(asked.repository.lower())
    if own is None:
        print(f"{asked.repository} builds no image lemonfiber names (REPO-R112)", file=sys.stderr)
        return 2
    if asked.asked == "stands-in":
        print(stands_in(manifest, text, own))
        return 0
    if asked.asked == "pinned":
        print("".join(f"{one}\n" for one in pinned(manifest, text, own)), end="")
        return 0
    why = unshipped(manifest, text, own)
    if why is not None:
        print(why, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
