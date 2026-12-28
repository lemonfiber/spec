#!/usr/bin/env python3
"""Pull images, asking a registry that did not answer again.

    pull_images.py <reference>...
    pull_images.py -            the references on standard input, one to a line

A registry that says it holds no such image is taken at its word at once. One that puts
the pull off, or does not answer, is asked again as `imagetools` does.

Exit 0 = this machine holds every image, 1 = one is not published or its registry did
not answer, 2 = usage or what is no image reference.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import imagetools


def main(argv: list[str] | None = None) -> int:
    """Pull every image named, stopping at the first that could not be."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("references", nargs="+", metavar="reference")
    named = parser.parse_args(argv).references
    if named == ["-"]:
        named = sys.stdin.read().split()
    try:
        for reference in named:
            print(imagetools.pulled(reference).strip())
    except imagetools.Unfit as why:
        print(f"::error::{why}", file=sys.stderr)
        return 2
    except (imagetools.Absent, imagetools.Unanswered) as why:
        print(f"::error::{why}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
