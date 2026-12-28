#!/usr/bin/env python3
"""A pin takes full releases alone where a repository's releases decide (REPO-R98).

`upstream_releases.py` reads the list, whole or not at all, and `upstream_pins.py` takes
by it: a pre-release and a tag not listed are passed over and named, and nothing is taken
where the list cannot be read or is of something else. Without a repository named
a tag is taken as it is spelled, and nothing asks for a release.

Stdlib unittest and PyYAML. No registry and no API is asked.
Run:  python3 scripts/test_upstream_releases.py
"""

from __future__ import annotations

import io
import json
import os
import pathlib
import sys
import unittest
import urllib.error
from unittest import mock

import yaml

SCRIPTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import upstream_pins  # noqa: E402
import upstream_releases  # noqa: E402

WORKFLOWS = SCRIPTS.parent / ".github/workflows"
UPSTREAM = "MediaBrowser/Emby.Releases"
IMAGE = "docker.io/emby/embyserver"
BETA, NEXT_BETA, STABLE = "4.11.0.28", "4.11.0.29", "4.11.1.0"
OLD, NEW = "sha256:" + "0" * 64, "sha256:" + "a" * 64
BOTH = {("linux", "amd64"), ("linux", "arm64")}
MANIFEST = {"service": [{"id": "emby", "image": IMAGE, "digest": OLD, "tag": BETA}]}
FIRST = f"{upstream_releases.API}{UPSTREAM}/releases?per_page=20"
SECOND = "https://api.github.com/repositories/1/releases?per_page=20&page=2"


def release(tag: str, prerelease: object = False, draft: object = False) -> dict:
    return {"tag_name": tag, "prerelease": prerelease, "draft": draft}


class Listed(unittest.TestCase):
    """What a repository's releases are read as."""

    def answers(self, *replies) -> mock.Mock:
        """GitHub answering each page in turn, a page and its `Link` header or an error."""
        said = [
            one if isinstance(one, Exception) else (json.dumps(one[0]).encode(), {"link": one[1]})
            for one in replies
        ]
        patched = mock.patch.object(upstream_releases.registry, "fetch", side_effect=said)
        asked = patched.start()
        self.addCleanup(patched.stop)
        return asked

    def test_each_release_is_read_as_full_or_not_and_a_draft_as_none(self):
        asked = self.answers(
            ([release(BETA, True), release(NEXT_BETA, draft=True)], f'<{SECOND}>; rel="next"'),
            ([release("4.10.3.0"), release("4.9.0.0", None), {"tag_name": "4.8.0.0"}], ""),
        )
        self.assertEqual(
            upstream_releases.listed(UPSTREAM), ({BETA: False, "4.10.3.0": True, "4.9.0.0": False}, "")
        )
        self.assertEqual([call.args[0] for call in asked.call_args_list], [FIRST, SECOND])

    def test_a_token_is_sent_only_where_there_is_one(self):
        for held, sent in (({"GH_TOKEN": "t"}, "Bearer t"), ({"GH_TOKEN": ""}, None)):
            with self.subTest(held=held), mock.patch.dict(os.environ, held):
                asked = self.answers(([], ""))
                upstream_releases.listed(UPSTREAM)
                self.assertEqual(asked.call_args.args[1].get("Authorization"), sent)

    def test_a_list_that_cannot_be_read_whole_lists_nothing_and_says_why(self):
        page = [release(STABLE)]
        gone = urllib.error.HTTPError(FIRST, 404, "Not Found", None, io.BytesIO())
        for replies, said in (
            ((gone,), "it answered 404 Not Found"),
            ((urllib.error.URLError("no route"),), "it could not be reached: no route"),
            ((TimeoutError("timed out"),), "could not be read: timed out"),
            ((json.JSONDecodeError("no", "", 0),), "it answered with something that is not JSON"),
            ((({"message": "no"}, ""),), "it answered with something that is no list of releases"),
            (((["no"], ""),), "it answered with something that is no list of releases"),
            (((page, f'<{SECOND}>; rel="next"'), gone), "it answered 404 Not Found"),
            (((page, '<https://elsewhere.example/2>; rel="next"'),), "off GitHub's API; not followed"),
            (
                ((page, f'<{SECOND}>; rel="next"'),) * upstream_releases.MAX_PAGES,
                f"ran past {upstream_releases.MAX_PAGES} pages",
            ),
        ):
            with self.subTest(said=said):
                self.answers(*replies)
                found, problem = upstream_releases.listed(UPSTREAM)
                self.assertEqual(found, {})
                self.assertIn(said, problem)

    def test_what_is_no_repository_is_never_asked_for(self):
        asked = self.answers()
        for named in ("Emby.Releases", "a/b/c", "a/..", "../b", "a/b?x=1", ""):
            with self.subTest(named=named):
                self.assertIn("is not a repository", upstream_releases.listed(named)[1])
        asked.assert_not_called()


class Decided(unittest.TestCase):
    """What a pin takes where a repository's releases decide, and where none does."""

    def planned(self, published: dict[str, str], listed: tuple[dict, str] | None, manifest=None):
        """The plan over a registry publishing each tag at its digest, and `listed` read."""
        self.asked = mock.Mock(return_value=listed)
        with (
            mock.patch.object(upstream_pins.registry, "tags", lambda image: (list(published), "")),
            mock.patch.object(upstream_pins.registry, "resolve", lambda _, tag: (published[tag], BOTH, "")),
            mock.patch.object(upstream_pins.upstream_releases, "listed", self.asked),
        ):
            return upstream_pins.plan(manifest or MANIFEST, releases=UPSTREAM if listed else "")

    def test_a_pre_release_is_passed_over_and_the_newest_full_release_taken(self):
        published = {BETA: OLD, STABLE: NEW, "4.12.0.1": NEW}
        moves, problems, skipped = self.planned(
            published, ({BETA: False, STABLE: True, "4.12.0.1": False}, "")
        )
        self.assertEqual((moves[0]["to"]["tag"], problems), (STABLE, []))
        self.assertEqual(skipped, [f"{IMAGE}: 4.12.0.1 is not taken: {UPSTREAM} lists it as a pre-release"])
        self.asked.assert_called_once_with(UPSTREAM)

    def test_a_pinned_pre_release_stays_where_no_newer_full_release_is_listed(self):
        published = {"4.10.3.0": NEW, BETA: OLD, NEXT_BETA: NEW, STABLE: NEW}
        listed = {"4.10.3.0": True, BETA: False, NEXT_BETA: False}
        moves, problems, skipped = self.planned(published, (listed, ""))
        self.assertEqual((moves, problems), ([], []))
        self.assertEqual(
            skipped,
            [
                f"{IMAGE}: {STABLE} is not taken: {UPSTREAM} lists no release of it",
                f"{IMAGE}: {NEXT_BETA} is not taken: {UPSTREAM} lists it as a pre-release",
            ],
        )

    def test_a_rebuild_is_taken_of_a_full_release_alone(self):
        moves, _, skipped = self.planned({BETA: NEW}, ({BETA: False}, ""))
        self.assertEqual(moves, [])
        self.assertEqual(
            skipped, [f"{IMAGE}: the rebuild of {BETA} is not taken: {UPSTREAM} lists it as a pre-release"]
        )
        moves, problems, skipped = self.planned({BETA: NEW}, ({BETA: True}, ""))
        self.assertEqual((moves[0]["to"], problems, skipped), ({"tag": BETA, "digest": NEW}, [], []))

    def test_a_newer_full_release_is_taken_though_the_pinned_pre_release_is_gone_from_the_list(self):
        published = {"4.10.3.0": OLD, BETA: NEW, STABLE: NEW}
        moves, problems, skipped = self.planned(published, ({"4.10.3.0": True, STABLE: True}, ""))
        self.assertEqual((moves[0]["to"]["tag"], problems, skipped), (STABLE, [], []))
        moves, problems, skipped = self.planned({"4.10.3.0": OLD, BETA: NEW}, ({"4.10.3.0": True}, ""))
        self.assertEqual((moves, problems), ([], []))
        self.assertEqual(
            skipped, [f"{IMAGE}: the rebuild of {BETA} is not taken: {UPSTREAM} lists no release of it"]
        )

    def test_nothing_is_taken_where_the_releases_cannot_be_read_or_are_of_something_else(self):
        for listed, said in (
            (({}, "the releases could not be read"), "the releases could not be read"),
            (
                ({f"v{STABLE}": True, "5.0.0.0": True}, ""),
                f"{UPSTREAM} lists no release of any tag in its spelling and major",
            ),
        ):
            with self.subTest(said=said):
                moves, problems, skipped = self.planned({BETA: OLD, STABLE: NEW}, listed)
                self.assertEqual((moves, skipped), ([], []))
                self.assertEqual(problems, [f"{IMAGE}: {said}, so nothing is taken"])

    def test_the_releases_are_read_once_for_every_pin(self):
        other = {"id": "other", "image": "docker.io/emby/other", "digest": OLD, "tag": BETA}
        manifest = {"service": [*MANIFEST["service"], other]}
        moves, _, _ = self.planned({BETA: OLD, STABLE: NEW}, ({BETA: False, STABLE: True}, ""), manifest)
        self.assertEqual([move["to"]["tag"] for move in moves], [STABLE, STABLE])
        self.asked.assert_called_once()

    def test_with_no_repository_named_a_tag_is_taken_as_spelled_and_no_release_is_read(self):
        moves, problems, skipped = self.planned({BETA: OLD, NEXT_BETA: NEW}, None)
        self.assertEqual((moves[0]["to"]["tag"], problems, skipped), (NEXT_BETA, [], []))
        self.asked.assert_not_called()

    def test_the_job_that_commits_works_the_move_out_by_the_same_releases(self):
        text = f'[[service]]\nid = "emby"\nimage = "{IMAGE}"\ndigest = "{OLD}"\ntag = "{BETA}"\n'
        with (
            mock.patch.object(upstream_pins.registry, "tags", lambda image: ([NEXT_BETA], "")),
            mock.patch.object(upstream_pins.registry, "resolve", lambda _, tag: (OLD, BOTH, "")),
            mock.patch.object(
                upstream_pins.upstream_releases,
                "listed",
                mock.Mock(return_value=({BETA: False, NEXT_BETA: False}, "")),
            ),
            self.assertRaisesRegex(upstream_pins.Refused, "moves .* nowhere now"),
        ):
            upstream_pins.admitted(text, IMAGE, pathlib.Path("bump"), UPSTREAM)


class Workflows(unittest.TestCase):
    """The repository named reaches every job that works a move out, and is empty unless set."""

    def read(self, name: str) -> dict:
        return yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text())

    def test_the_input_is_optional_empty_and_handed_on(self):
        called = self.read("upstream-pins")
        for name in ("upstream-pins", "upstream-pin", "upstream-base"):
            with self.subTest(name=name):
                asked = self.read(name)[True]["workflow_call"]["inputs"]["releases"]
                self.assertEqual((asked["required"], asked["default"], asked["type"]), (False, "", "string"))
        for job in ("bump", "base"):
            self.assertEqual(called["jobs"][job]["with"]["releases"], "${{ inputs.releases }}")

    def test_every_step_that_works_a_move_out_names_it_and_only_reads(self):
        working = 0
        for name in ("upstream-pins", "upstream-pin", "upstream-base"):
            for job in self.read(name)["jobs"].values():
                for step in job.get("steps", []):
                    ran = step.get("run", "").replace("\\\n", " ")
                    if any(f"upstream_pins.py {one} " in ran for one in upstream_pins.DECIDING):
                        working += 1
                        self.assertIn('--releases "$RELEASES"', ran)
                        self.assertEqual(step["env"]["RELEASES"], "${{ inputs.releases }}")
                        self.assertEqual(step["env"]["GH_TOKEN"], "${{ github.token }}")
                        self.assertEqual(job.get("permissions", {"contents": "read"}), {"contents": "read"})
        self.assertEqual(working, len(upstream_pins.DECIDING))


if __name__ == "__main__":
    unittest.main()
