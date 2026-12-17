#!/usr/bin/env python3
"""Which organisation holds a repository, and which repository builds an image — ADR-0067.

Two organisations hold every repository `30-repos/repos.toml` lists: `lemonfiber`, and
`lemonfiber-plugins` for every first-party plugin (REPO-R94). A name is unique across
both, so the registry is read by name and says the organisation in `org`, `lemonfiber`
where it says none.

An image lemonfiber builds names the repository it is built in (REPO-R112):

- `ghcr.io/lemonfiber/lemonfiber` is built in `lemonfiber/lemonfiber`;
- `ghcr.io/lemonfiber/<id>` is built in `lemonfiber/lemonfiber-<id>`;
- `ghcr.io/lemonfiber-plugins/<id>`, and `ghcr.io/lemonfiber-plugins/<id>/<service>` under it,
  are built in `lemonfiber-plugins/<id>`;

and every other image is an upstream's, built in no repository of either organisation.

Usage:
  orgs.py full-name <name>...    prints `<org>/<name>` for each, in the order given
  orgs.py names --org <org>      prints every registered name the organisation holds
  orgs.py home --core <owner> <name>...
                                 prints `<owner>/<name>` for each: the plugins'
                                 organisation where the registry places it there,
                                 `<owner>` otherwise
  orgs.py image <owner/name>     prints the image the repository builds, or nothing,
                                 GitHub's spelling of the name aside
Exit 0 = printed, 1 = a name the registry does not hold, 2 = usage.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys
import tomllib

REGISTRY = pathlib.Path("30-repos/repos.toml")
#: The registry's two tables: the map this specification governs, and the rest.
TABLES = ("repo", "ungoverned")

#: The organisation holding the core, the specification and every repository but the
#: first-party plugins', and the one a registry entry naming no `org` is in.
CORE_ORG = "lemonfiber"
#: The organisation holding every first-party plugin's repository (REPO-R94).
PLUGINS_ORG = "lemonfiber-plugins"
ORGS = (CORE_ORG, PLUGINS_ORG)

#: Where both organisations publish the images they build.
HOST = "ghcr.io"
#: The core's repository, whose image is named for it.
CORE = "lemonfiber"
#: What a repository in `lemonfiber` building a service's image is called before its id.
IMAGE_REPOSITORY = "lemonfiber-"
#: A repository's or an image's last part: lowercase words joined by single dashes.
NAME = re.compile(r"\A[a-z0-9]+(?:-[a-z0-9]+)*\Z")


class Unknown(LookupError):
    """A name the registry holds in neither table."""


def load(path: pathlib.Path = REGISTRY) -> dict:
    """The registry as read from `path`."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def entries(registry: dict) -> list[dict]:
    """Every entry of both tables."""
    return [entry for table in TABLES for entry in registry.get(table, []) if isinstance(entry, dict)]


def org_of(registry: dict, name: str, core: str = CORE_ORG) -> str:
    """The organisation holding the repository `name`, `core` where the entry names none."""
    for entry in entries(registry):
        if entry.get("name") == name:
            return str(entry.get("org", core))
    raise Unknown(f"{REGISTRY} holds no repository named {name!r}")


def full_name(registry: dict, name: str) -> str:
    """`<org>/<name>` for the repository `name`."""
    return f"{org_of(registry, name)}/{name}"


def names_in(registry: dict, org: str) -> list[str]:
    """Every registered name `org` holds, in the registry's order."""
    return [str(entry["name"]) for entry in entries(registry) if str(entry.get("org", CORE_ORG)) == org]


def home(registry: dict, name: str, core: str) -> str:
    """`<owner>/<name>`: the plugins' organisation where the registry places `name` there,
    `core` otherwise."""
    placed = any(entry.get("name") == name and entry.get("org") == PLUGINS_ORG for entry in entries(registry))
    return f"{PLUGINS_ORG if placed else core}/{name}"


def built_in(image: str) -> str | None:
    """`<owner>/<name>` of the repository `image` is built in, its tag and digest aside, or
    none where it is an upstream's."""
    reference = image.split("@", 1)[0]
    last = reference.rsplit("/", 1)[-1]
    if ":" in last:
        reference = reference[: len(reference) - len(last)] + last.split(":", 1)[0]
    host, _, path = reference.partition("/")
    owner, _, name = path.partition("/")
    if host == HOST and owner == PLUGINS_ORG:
        name, nested, service = name.partition("/")
        if NAME.match(name) and (not nested or NAME.match(service)):
            return f"{PLUGINS_ORG}/{name}"
        return None
    if host != HOST or not NAME.match(name):
        return None
    if owner == CORE_ORG:
        return f"{CORE_ORG}/{CORE if name == CORE else IMAGE_REPOSITORY + name}"
    return None


def image_of(repository: str) -> str | None:
    """The image the repository `<owner>/<name>` builds, or none where it builds none by
    the naming rule: a repository in `lemonfiber` named other than the core or
    `lemonfiber-<id>`, or one in neither organisation."""
    owner, _, name = repository.partition("/")
    if not NAME.match(name):
        return None
    if owner == PLUGINS_ORG:
        return f"{HOST}/{PLUGINS_ORG}/{name}"
    if owner == CORE_ORG and name == CORE:
        return f"{HOST}/{CORE_ORG}/{CORE}"
    if owner == CORE_ORG and name.startswith(IMAGE_REPOSITORY) and NAME.match(name[len(IMAGE_REPOSITORY):]):
        return f"{HOST}/{CORE_ORG}/{name[len(IMAGE_REPOSITORY):]}"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    asked = parser.add_subparsers(dest="asked", required=True)
    full = asked.add_parser("full-name")
    full.add_argument("names", nargs="+")
    held = asked.add_parser("names")
    held.add_argument("--org", required=True, choices=ORGS)
    homes = asked.add_parser("home")
    homes.add_argument("--core", required=True)
    homes.add_argument("names", nargs="+")
    image = asked.add_parser("image")
    image.add_argument("repository")
    args = parser.parse_args(argv)
    if args.asked == "image":
        print(image_of(args.repository.lower()) or "")
        return 0
    registry = load()
    if args.asked == "home":
        print("\n".join(home(registry, name, args.core) for name in args.names))
        return 0
    if args.asked == "names":
        print("\n".join(names_in(registry, args.org)))
        return 0
    try:
        print("\n".join(full_name(registry, name) for name in args.names))
    except Unknown as unknown:
        print(f"::error::{unknown}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
