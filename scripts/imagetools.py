"""How spec's scripts ask a registry what it holds, through `docker buildx imagetools
inspect`, and take an image from it, through `docker pull`.

A registry holds no such reference only where it says so: not found, manifest
unknown or name unknown. Any other failure is a registry that did not answer, a
rate limit, a server error or the network among them. It is asked again, waiting
longer each time, and at least as long as its `retry-after` names, up to
`LONGEST_WAIT_S`, and what it said is printed. Once every attempt has failed the
reference could not be checked, which no gate reports as unpublished. A registry that
refuses access is not asked again, and what it holds could not be checked either.
"""

from __future__ import annotations

import re
import subprocess
import sys
import time

#: How often a registry that did not answer is asked in all, how long the first wait
#: before asking again is, and what each wait is multiplied by for the next.
ATTEMPTS = 4
FIRST_WAIT_S = 5
BACKOFF = 3

#: The longest a registry's own `retry-after` is waited for before it is asked again.
LONGEST_WAIT_S = 120

#: A registry host or the first part of a repository path, each part beneath it, and a
#: tag, a digest or both, so nothing docker is given reads as an option.
FIRST = r"[a-z0-9]+(?:[.-][a-z0-9]+)*(?::[0-9]{1,5})?"
BENEATH = r"(?:/[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*)"
AT = r"(?=[:@])(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127})?(?:@sha256:[0-9a-f]{64})?"

#: An image reference beneath a registry, as `imagetools` is asked about one.
REFERENCE = re.compile(rf"\A{FIRST}{BENEATH}+{AT}\Z")

#: The same, or an image docker's default registry holds under one name, as `caddy` is.
PULLABLE = re.compile(rf"\A{FIRST}{BENEATH}*{AT}\Z")

#: How long a registry says to wait, as docker prints it: `157.237µs`, `1m3s`, or seconds,
#: and each count in it with its unit.
RETRY_AFTER = re.compile(r"retry-after:\s*([\w.]+)")
PART = re.compile(r"(\d+(?:\.\d+)?)([a-zµμ]*)", re.ASCII)
SECONDS = {"h": 3600, "m": 60, "s": 1, "": 1, "ms": 1e-3, "µs": 1e-6, "μs": 1e-6, "us": 1e-6, "ns": 1e-9}

#: What a registry says where it holds no such image, tag or digest.
ABSENT = re.compile(r"not found|manifest unknown|name unknown", re.IGNORECASE)

#: What a registry says where it refuses access, which asking again does not change.
REFUSED = re.compile(r"\bdenied\b|unauthorized|forbidden|authentication required", re.IGNORECASE)


class Absent(Exception):
    """The registry says it holds no such reference; the message is the last line it said."""


class Unfit(ValueError):
    """What was given is no image reference under a registry, at a tag or a digest."""


class Unanswered(Exception):
    """The registry did not say whether it holds a reference, however often it was asked."""


class Refused(Unanswered):
    """The registry refuses access to a reference, and does not say whether it holds it."""


def manifest(reference: str) -> str:
    """The index descriptor the registry answers for `reference`, as the JSON it printed."""
    return inspected(reference, "--format", "{{json .Manifest}}")


def raw(reference: str) -> str:
    """The manifest or index the registry holds at `reference`, as the JSON it holds."""
    return inspected(reference, "--raw")


def inspected(reference: str, *asking: str) -> str:
    """What `docker buildx imagetools inspect` prints for `reference` asked with `asking`."""
    if not REFERENCE.match(reference):
        raise Unfit(f"{reference!r} is no image reference under a registry, at a tag or a digest")
    return answered(reference, "docker", "buildx", "imagetools", "inspect", reference, *asking)


def pulled(reference: str) -> str:
    """The reference `docker pull` prints once this machine holds `reference`."""
    if not PULLABLE.match(reference):
        raise Unfit(f"{reference!r} is no image reference at a tag or a digest")
    return answered(reference, "docker", "pull", "--quiet", reference)


def retry_after(said: str) -> float:
    """The seconds a registry's `retry-after` names in `said`, and 0 where it names none."""
    named = RETRY_AFTER.search(said.lower())
    if not named:
        return 0
    parts = PART.findall(named[1])
    if "".join(count + unit for count, unit in parts) != named[1] or any(unit not in SECONDS for _, unit in parts):
        return 0
    return sum(float(count) * SECONDS[unit] for count, unit in parts)


def answered(reference: str, *command: str) -> str:
    """What `command` prints once the registry of `reference` answers it."""
    wait = FIRST_WAIT_S
    for attempt in range(1, ATTEMPTS + 1):
        asked = subprocess.run([*command], capture_output=True, text=True, check=False)
        if asked.returncode == 0:
            return asked.stdout
        said = (asked.stderr.strip() or asked.stdout.strip()).splitlines()
        last = said[-1] if said else f"exit {asked.returncode}"
        if ABSENT.search(" ".join(said)):
            raise Absent(last)
        if REFUSED.search(" ".join(said)):
            raise Refused(f"{reference} could not be checked: its registry refuses access ({last})")
        if attempt < ATTEMPTS:
            waits = max(wait, min(retry_after(" ".join(said)), LONGEST_WAIT_S))
            print(f"{reference}: {last}; asked again in {waits:g} s", file=sys.stderr)
            time.sleep(waits)
            wait *= BACKOFF
    raise Unanswered(
        f"{reference} could not be checked: its registry did not answer in {ATTEMPTS} attempts ({last})"
    )
