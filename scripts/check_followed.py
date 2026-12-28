#!/usr/bin/env python3
"""The bundle follows every plugin the train tags and the bundle pins — OPS-R86.

The train tags a plugin's repository, that tag's image is pinned by a pull request
there, and once it merges a workflow of that repository asks the catalogue to move the
bundle's pin, by calling `first-party-bundle.yml`. A repository without that workflow is
tagged and published all the same and its pin never moves, which nothing says until the
core cannot be tagged, with every image tag cut and none of them movable.

So each plugin the embedded bundle pins and the train tags is asked, in the checkout the
train tags from, for one workflow calling it:

- at a commit whose `first-party-bundle.yml` is the one this checkout holds, since an
  older one may not answer in that repository;
- with the pin its own release opens: `adapter` where it calls `adapter-release.yml`,
  and `image` otherwise.

Usage:
  check_followed.py --core <core checkout>

Run from the spec checkout, with its history, and each repository cloned under
`checkouts/<repo>`.

Exit 0 = the bundle follows every one, 1 = one it does not, or it could not be read,
2 = usage.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import subprocess
import sys

import embedded_bundle
import manifest_repos
import orgs
from paths import within_cwd

CHECKOUTS = pathlib.Path("checkouts")
WORKFLOWS = ".github/workflows"
FOLLOWER = f"{WORKFLOWS}/first-party-bundle.yml"
ADAPTER_RELEASE = f"lemonfiber/spec/{WORKFLOWS}/adapter-release.yml@"

#: A job calling the workflow, at a commit, and the `pin` it hands it.
CALL = re.compile(
    rf"^ +uses: *lemonfiber/spec/{re.escape(FOLLOWER)}@(?P<commit>\S+)[^\n]*\n(?: +with: *\n +pin: *(?P<pin>\S+))?",
    re.MULTILINE,
)
COMMIT = re.compile(r"\A[0-9a-f]{40}\Z")


def held_at(commit: str) -> str | None:
    """The workflow as this repository held it at `commit`, or none where it cannot be read."""
    if commit != "HEAD" and not COMMIT.match(commit):
        return None
    shown = subprocess.run(["git", "show", f"{commit}:{FOLLOWER}"], capture_output=True, text=True, check=False)
    return shown.stdout if shown.returncode == 0 else None


def unfollowed(checkout: pathlib.Path) -> str | None:
    """Why the bundle does not follow the plugin of the repository at `checkout`, or none."""
    if not checkout.is_dir():
        return "it has no checkout to read"
    texts = [path.read_text(encoding="utf-8") for path in sorted((checkout / WORKFLOWS).glob("*.yml"))]
    calls = [call for text in texts for call in CALL.finditer(text)]
    if len(calls) != 1:
        return f"{len(calls)} jobs of its workflows call {pathlib.Path(FOLLOWER).name}, not one"
    commit, pin = calls[0]["commit"], calls[0]["pin"]
    if held_at(commit) != held_at("HEAD"):
        return f"it calls {pathlib.Path(FOLLOWER).name} at {commit[:12]}, which is not the one main holds"
    opened = "adapter" if any(ADAPTER_RELEASE in text for text in texts) else "image"
    if pin != opened:
        return f"it follows the pin {pin!r}, and its release opens {opened!r}"
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--core", required=True)
    core = within_cwd(ap.parse_args(argv).core)
    try:
        _, bundle = embedded_bundle.read(core)
    except embedded_bundle.Unread as why:
        print(f"::error::{why}")
        return 1
    pinned = {str(pin.get("id")) for pin in embedded_bundle.pins(bundle)}
    asked = [name for name, plugin in manifest_repos.train_plugins(orgs.load()).items() if plugin in pinned]
    said = [(name, unfollowed(CHECKOUTS / name)) for name in asked]
    wrong = [f"{name}: {why}" for name, why in said if why is not None]
    for problem in wrong:
        print(f"::error::{problem}")
    if wrong:
        print("::error::the bundle would not take what these publish; nothing is tagged (OPS-R86)")
        return 1
    print(f"the bundle follows each of the {len(asked)} plugins it pins and the train tags.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
