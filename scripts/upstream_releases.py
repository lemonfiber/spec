#!/usr/bin/env python3
"""Which releases an upstream's repository on GitHub lists, and which are full releases.

`upstream_pins.py` reads this for a plugin whose workflow names the repository, because
its upstream spells a pre-release exactly as it spells a release (REPO-R98). What the
repository says of a tag then decides: a release it marks as a pre-release is no full
release, and a draft is no release at all.

The list is read whole or not at all. A page that could not be read, or one more than
`MAX_PAGES` follows, answers why and lists nothing, so nobody chooses from half of it.

`GH_TOKEN`, where the environment holds one, is sent to GitHub's API alone, for its rate:
the list is public, and nothing here needs a right to anything.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error

import registry

API = "https://api.github.com/repos/"
#: An owner and a repository as GitHub names them, neither being `.` or `..`.
REPOSITORY = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9-]*/(?!\.{1,2}\Z)[A-Za-z0-9._-]+\Z")
#: The releases asked for in one page: each lists its files too, and `registry.fetch` bounds
#: a reply.
PAGE = 20
#: The pages followed before this gives up.
MAX_PAGES = 100

#: Each release by its tag, and whether it is a full one.
Releases = dict[str, bool]


def page(url: str) -> tuple[list[dict], str]:
    """The releases one page lists, and the page after it, empty where it is the last."""
    token = os.environ.get("GH_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body, answered = registry.fetch(url, headers)
    read = json.loads(body)
    if not isinstance(read, list) or not all(isinstance(one, dict) for one in read):
        raise ValueError("it answered with something that is no list of releases")
    return read, registry.next_page(answered.get("link", ""))


def listed(repository: str) -> tuple[Releases, str]:
    """Every release `repository` lists but its drafts, or why they could not be read."""
    if not REPOSITORY.match(repository):
        return {}, f"{registry.printable(repository)} is not a repository, as owner/name"
    found: Releases = {}
    url = f"{API}{repository}/releases?per_page={PAGE}"
    try:
        for _ in range(MAX_PAGES):
            read, url = page(url)
            for one in read:
                if one.get("draft") is False:
                    found[str(one.get("tag_name", ""))] = one.get("prerelease") is False
            if not url:
                return found, ""
            if not url.startswith(API) and not url.startswith("https://api.github.com/repositories/"):
                return {}, f"{repository} paged its releases off GitHub's API; not followed"
    except (OSError, ValueError) as error:
        return {}, f"the releases of {repository} could not be read: {why(error)}"
    return {}, f"the releases of {repository} ran past {MAX_PAGES} pages"


def why(error: Exception) -> str:
    """Why GitHub gave no list."""
    if isinstance(error, urllib.error.HTTPError):
        return f"it answered {error.code} {registry.printable(error.reason)}"
    if isinstance(error, urllib.error.URLError):
        return f"it could not be reached: {registry.printable(error.reason)}"
    if isinstance(error, (json.JSONDecodeError, UnicodeDecodeError)):
        return "it answered with something that is not JSON"
    return registry.printable(error)
