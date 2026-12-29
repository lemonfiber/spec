#!/usr/bin/env python3
"""What the unrequired-check survey refuses, driven against a stubbed forge.

Nothing here talks to GitHub. The three readers — the repository list, a
repository's required contexts, and the check names its pull requests produced —
are replaced, so what is exercised is the arithmetic and each way a repository can
fail to answer.

The register itself is read from the real file in one test, because an exemption
with no reason is the defect the register exists to prevent and a fixture would
not notice it.

Stdlib unittest, no dependencies.
Run:  python3 scripts/test_check_required.py
"""

from __future__ import annotations

import io
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import check_required

EXEMPT = [
    {"name": "labeler / label", "why": "reports"},
    {"prefix": "mutation (", "why": "shards"},
]


def wrote(text: str) -> pathlib.Path:
    where = pathlib.Path(tempfile.mkdtemp()) / "required-checks.toml"
    where.write_text(text, encoding="utf-8")
    return where


class TheRegisterOnDisk(unittest.TestCase):
    def test_every_entry_in_the_real_register_carries_a_reason(self):
        held = check_required.register()
        self.assertTrue(held.exempt)
        for entry in (*held.exempt, *held.empty):
            self.assertTrue(entry["why"].strip(), entry)

    def test_the_complement_legs_are_registered(self):
        registered = {check_required.said_of(entry) for entry in check_required.register().exempt}
        self.assertIn("gate / not-a-pull-request", registered)
        self.assertIn("CodeQL", registered)


class TheRegister(unittest.TestCase):
    def refused(self, text: str) -> str:
        where = wrote(text)
        with self.assertRaises(check_required.Unanswerable) as why:
            check_required.register(where)
        return str(why.exception)

    def test_a_register_that_is_not_there_refuses(self):
        with self.assertRaises(check_required.Unanswerable) as why:
            check_required.register(pathlib.Path("/nowhere/required-checks.toml"))
        self.assertIn("is not here", str(why.exception))

    def test_a_register_exempting_nothing_refuses(self):
        self.assertIn("exempts nothing", self.refused("# nothing here\n"))

    def test_an_entry_with_no_reason_refuses(self):
        good = '[[exempt]]\nname = "x"\nwhy = "r"\n'
        self.assertIn("'x' carries no reason", self.refused('[[exempt]]\nname = "x"\n'))
        self.assertIn(
            "'lemonfiber/a' carries no reason",
            self.refused(good + '[[empty]]\nrepository = "lemonfiber/a"\n'),
        )

    def test_an_exemption_naming_neither_a_check_nor_a_prefix_refuses(self):
        self.assertIn("neither a check nor a prefix", self.refused('[[exempt]]\nwhy = "because"\n'))

    def test_an_exemption_reaching_an_organisation_nobody_surveys_refuses(self):
        for place in ("lemonfibre", "nightworksio/herald"):
            with self.subTest(place):
                said = self.refused(f'[[exempt]]\nname = "x"\nin = "{place}"\nwhy = "r"\n')
                self.assertIn(f"'x' reaches '{place}'", said)

    def test_an_empty_entry_naming_no_repository_refuses(self):
        good = '[[exempt]]\nname = "x"\nwhy = "r"\n'
        for entry in ('why = "r"\n', 'repository = "recorded"\nwhy = "r"\n'):
            with self.subTest(entry):
                self.assertIn("names no repository", self.refused(good + "[[empty]]\n" + entry))

    def test_exemptions_and_empty_repositories_are_kept_apart(self):
        held = check_required.register(
            wrote(
                '[[exempt]]\nname = "a"\nwhy = "r"\n[[exempt]]\nprefix = "b ("\nin = "lemonfiber/spec"\nwhy = "r"\n'
                '[[empty]]\nrepository = "lemonfiber/c"\nwhy = "r"\n'
            )
        )
        self.assertEqual([check_required.said_of(e) for e in held.exempt], ["a", "b ("])
        self.assertEqual([e["repository"] for e in held.empty], ["lemonfiber/c"])


class TheMatching(unittest.TestCase):
    def test_a_named_check_is_exempt(self):
        self.assertIsNotNone(check_required.exempt("labeler / label", EXEMPT))

    def test_a_prefixed_check_is_exempt(self):
        self.assertIsNotNone(check_required.exempt("mutation (kernel)", EXEMPT))

    def test_anything_else_is_not(self):
        self.assertIsNone(check_required.exempt("build", EXEMPT))
        self.assertIsNone(check_required.exempt("labeler / label too", EXEMPT))

    def test_an_exemption_reaches_the_place_it_names_and_no_other(self):
        for place, reached in (
            (None, {"lemonfiber/spec", "lemonfiber/brand", "lemonfiber-plugins/spec"}),
            ("lemonfiber", {"lemonfiber/spec", "lemonfiber/brand"}),
            ("lemonfiber/spec", {"lemonfiber/spec"}),
        ):
            entry = {"name": "x"} | ({"in": place} if place else {})
            for repo in ("lemonfiber/spec", "lemonfiber/brand", "lemonfiber-plugins/spec"):
                with self.subTest(place=place, repo=repo):
                    self.assertIs(check_required.reaches(entry, *repo.split("/")), repo in reached)


class TheRefusal(unittest.TestCase):
    def test_it_names_the_repository_and_every_check(self):
        said = check_required.refusal("lemonfiber/brand", ["check", "analyze"])
        self.assertIn("lemonfiber/brand", said)
        self.assertIn("check", said)
        self.assertIn("analyze", said)

    def test_it_says_what_the_defect_is_and_both_ways_out(self):
        said = check_required.refusal("lemonfiber/brand", ["check"])
        self.assertIn("the merge happens anyway", said)
        self.assertIn("required contexts", said)
        self.assertIn("required-checks.toml", said)

    def test_it_warns_against_naming_a_matrix_leg(self):
        self.assertIn("run-time matrix", check_required.refusal("lemonfiber/brand", ["x"]))


class TheSurvey(unittest.TestCase):
    def survey(self, required, observed, only=None, widened=None, manual=(), archived=(), **held):
        """The verdict, where each repository's sampled pull requests produced `observed`,
        and the whole listed window produced `widened` (the same, where not given).

        A repository whose answer is a string cannot be read, and says so in it. `held`
        may give the register's `exempt` and `empty`, and the `branches` of the empty."""
        self.asked = []
        branches = held.get("branches", {})

        def told(answer):
            if isinstance(answer, str):
                raise check_required.Unanswerable(answer)
            return answer

        def seen(owner, name, since, sampled=check_required.SAMPLED):
            self.asked.append((name, sampled))
            return told((widened or observed)[name] if sampled == check_required.LISTED else observed[name])

        def merges(owner, name):
            return told(manual[name]) if isinstance(manual, dict) else name not in manual

        register = check_required.Register(held.get("exempt", EXEMPT), held.get("empty", []))
        live = sorted({*required, *branches})
        out = io.StringIO()
        with (
            mock.patch.object(check_required, "register", return_value=register),
            mock.patch.object(check_required, "repositories", return_value=(live, list(archived))),
            mock.patch.object(check_required, "branches_in", side_effect=lambda o, n: told(branches[n])),
            mock.patch.object(check_required, "required_in", side_effect=lambda o, n: told(required[n])),
            mock.patch.object(check_required, "gates_landed", return_value=None),
            mock.patch.object(check_required, "observed_in", side_effect=seen),
            mock.patch.object(check_required, "merges_itself", side_effect=merges),
        ):
            code = check_required.look("lemonfiber", only, out)
        return code, out.getvalue()

    def test_a_check_that_runs_and_does_not_block_is_refused(self):
        code, said = self.survey(
            {"brand": {"hygiene / typos"}},
            {"brand": {"hygiene / typos", "check", "labeler / label"}},
        )
        self.assertEqual(code, 1)
        self.assertIn("check", said)
        self.assertNotIn("hygiene / typos", said)

    def test_an_exempt_check_is_not_refused(self):
        code, said = self.survey(
            {"brand": {"hygiene / typos"}},
            {"brand": {"hygiene / typos", "labeler / label", "mutation (a)"}},
        )
        self.assertEqual(code, 0, said)
        self.assertIn("1 repositories", said)

    def test_an_exemption_matching_nothing_is_refused(self):
        code, said = self.survey(
            {"brand": {"hygiene / typos"}},
            {"brand": {"hygiene / typos", "labeler / label"}},
        )
        self.assertEqual(code, 1)
        self.assertIn("matched no check", said)
        self.assertIn("mutation (", said)

    def test_an_exemption_seen_only_past_the_sample_is_not_refused(self):
        code, said = self.survey(
            {"brand": {"hygiene / typos"}, "spec": {"hygiene / typos"}},
            {"brand": {"hygiene / typos", "labeler / label"}, "spec": {"hygiene / typos"}},
            widened={"brand": {"hygiene / typos"}, "spec": {"mutation (a)"}},
        )
        self.assertEqual(code, 0, said)
        self.assertIn(("spec", check_required.LISTED), self.asked)

    def test_the_window_is_read_only_until_every_exemption_has_matched(self):
        self.survey(
            {"brand": {"a"}, "spec": {"a"}},
            {"brand": {"a", "labeler / label"}, "spec": {"a"}},
            widened={"brand": {"mutation (a)"}, "spec": {"a"}},
        )
        self.assertEqual([n for n, sampled in self.asked if sampled == check_required.LISTED], ["brand"])

    def test_a_survey_matching_every_exemption_reads_no_further(self):
        self.survey({"brand": {"a"}}, {"brand": {"a", "labeler / label", "mutation (a)"}})
        self.assertNotIn(("brand", check_required.LISTED), self.asked)

    def test_one_repository_asked_alone_is_not_held_to_every_exemption(self):
        code, said = self.survey({"brand": {"a"}}, {"brand": {"a"}}, only="brand")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.asked, [("brand", check_required.SAMPLED)])

    def test_a_repository_that_does_not_allow_auto_merge_is_refused(self):
        code, said = self.survey(
            {"brand": {"a"}, "spec": {"a"}},
            {"brand": {"a", "labeler / label", "mutation (a)"}, "spec": {"a"}},
            manual=("brand",),
        )
        self.assertEqual(code, 1, said)
        self.assertIn("lemonfiber/brand does not allow auto-merge", said)
        self.assertNotIn("lemonfiber/spec does not allow", said)

    def test_one_repository_asked_alone_is_held_to_auto_merge_too(self):
        code, said = self.survey({"brand": {"a"}}, {"brand": {"a"}}, only="brand", manual=("brand",))
        self.assertEqual(code, 1, said)
        self.assertIn("does not allow auto-merge", said)

    def test_a_repository_that_cannot_be_read_is_a_finding_and_the_others_are_judged(self):
        for unread in ("required", "observed"):
            required = {"brand": {"a"}, "perses": {"a"}, "spec": {"a"}}
            observed = {"brand": {"a", "build"}, "perses": {"a"}, "spec": {"a", "lint"}}
            (required if unread == "required" else observed)["perses"] = "lemonfiber/perses said nothing"
            with self.subTest(unread):
                code, said = self.survey(required, observed)
                self.assertEqual(code, 1)
                self.assertIn("3 finding(s) in lemonfiber", said)
                self.assertIn("lemonfiber/perses said nothing", said)
                self.assertIn("lemonfiber/brand: 1 check(s)", said)
                self.assertIn("lemonfiber/spec: 1 check(s)", said)

    def test_a_repository_that_cannot_be_read_is_still_asked_whether_it_merges_itself(self):
        code, said = self.survey({"perses": "not protected"}, {"perses": {"a"}}, manual=("perses",))
        self.assertEqual(code, 1)
        self.assertIn("2 finding(s)", said)
        self.assertIn("lemonfiber/perses does not allow auto-merge", said)

    def test_an_auto_merge_setting_nobody_could_read_is_a_finding(self):
        ran = {"a", "labeler / label", "mutation (a)"}
        code, said = self.survey(
            {"brand": {"a"}, "spec": {"a"}},
            {"brand": ran, "spec": ran},
            manual={"brand": "unseen", "spec": True},
        )
        self.assertEqual(code, 1)
        self.assertIn("1 finding(s) in lemonfiber:\n\nunseen", said)

    def test_an_exemption_is_not_called_empty_while_a_repository_it_reaches_is_unread(self):
        exempt = [*EXEMPT, {"name": "x", "in": "lemonfiber/brand", "why": "r"}]
        code, said = self.survey({"brand": {"a"}, "spec": "unread"}, {"brand": {"a"}}, exempt=exempt)
        self.assertEqual(code, 1)
        self.assertIn("they reach: x.", said)
        self.assertNotIn("labeler", said)

    def test_a_window_that_cannot_be_read_is_a_finding(self):
        code, said = self.survey({"brand": {"a"}}, {"brand": {"a"}}, widened={"brand": "timed out"})
        self.assertEqual(code, 1)
        self.assertIn("still covers a check could not be read: timed out", said)

    def test_an_exemption_holds_only_in_the_place_it_names(self):
        exempt = [{"name": "check", "in": "lemonfiber/spec", "why": "r"}]
        ran = {"brand": {"a", "check"}, "spec": {"a", "check"}}
        code, said = self.survey({"brand": {"a"}, "spec": {"a"}}, ran, exempt=exempt)
        self.assertEqual(code, 1)
        self.assertIn("lemonfiber/brand: 1 check(s)", said)
        self.assertNotIn("lemonfiber/spec", said)

    def test_only_the_place_an_exemption_names_is_read_for_it(self):
        exempt = [{"name": "check", "in": "lemonfiber/spec", "why": "r"}]
        self.survey({"brand": {"a"}, "spec": {"a"}}, {"brand": {"a"}, "spec": {"a"}}, exempt=exempt)
        self.assertEqual([n for n, sampled in self.asked if sampled == check_required.LISTED], ["spec"])

    def test_an_exemption_of_the_other_organisation_is_not_asked_about(self):
        exempt = [
            {"name": "a", "why": "r"},
            {"name": "x", "in": "lemonfiber-plugins", "why": "r"},
            {"name": "y", "in": "lemonfiber-plugins/plex", "why": "r"},
        ]
        code, said = self.survey({"brand": set()}, {"brand": {"a"}}, exempt=exempt)
        self.assertEqual(code, 0, said)

    def test_a_check_that_runs_sometimes_is_named_and_not_refused_when_none_ran(self):
        exempt = [{"name": "images", "sometimes": True, "why": "r"}]
        code, said = self.survey({"brand": {"a"}}, {"brand": {"a"}}, exempt=exempt)
        self.assertEqual(code, 0, said)
        self.assertIn("on none read here: images", said)
        self.assertNotIn(("brand", check_required.LISTED), self.asked)

    def test_an_exemption_naming_a_repository_that_is_not_there_is_refused(self):
        exempt = [
            {"name": "a", "why": "r"},
            {"name": "x", "in": "lemonfiber/gone", "sometimes": True, "why": "r"},
        ]
        empty = [
            {"repository": "lemonfiber/old", "why": "r"},
            {"repository": "lemonfiber-plugins/elsewhere", "why": "r"},
        ]
        code, said = self.survey(
            {"brand": set()}, {"brand": {"a"}}, exempt=exempt, empty=empty, archived=("old",)
        )
        self.assertEqual(code, 1)
        self.assertIn("not in lemonfiber: lemonfiber/gone, lemonfiber/old.", said)

    def test_an_archived_repository_is_named_and_not_judged(self):
        ran = {"brand": {"a", "labeler / label", "mutation (a)"}}
        code, said = self.survey({"brand": {"a"}}, ran, archived=("old", "older"))
        self.assertEqual(code, 0, said)
        self.assertIn("not judged, archived: old, older", said)
        self.assertIn("1 repositories", said)

    def test_a_repository_registered_as_empty_is_named_and_not_judged(self):
        ran = {"brand": {"a", "labeler / label", "mutation (a)"}}
        empty = [{"repository": "lemonfiber/recorded", "why": "r"}]
        code, said = self.survey({"brand": {"a"}}, ran, empty=empty, branches={"recorded": []})
        self.assertEqual(code, 0, said)
        self.assertIn("as the register says: recorded", said)
        self.assertNotIn("recorded", [name for name, _ in self.asked])

    def test_a_repository_registered_as_empty_that_is_not_is_refused_and_judged(self):
        empty = [{"repository": "lemonfiber/recorded", "why": "r"}]
        for branches, said_so in (
            (["main", "x"], "holds a branch (main, x)"),
            ("gone quiet", "could not be read"),
        ):
            with self.subTest(said_so):
                code, said = self.survey(
                    {"recorded": {"a"}}, {"recorded": {"b"}}, empty=empty, branches={"recorded": branches}
                )
                self.assertEqual(code, 1)
                self.assertIn(said_so, said)
                self.assertIn("lemonfiber/recorded: 1 check(s)", said)
                self.assertNotIn("not judged", said)

    def test_one_repository_can_be_asked_about_on_its_own(self):
        code, said = self.survey(
            {"brand": {"a"}},
            {"brand": {"a", "labeler / label", "mutation (a)"}},
            only="brand",
        )
        self.assertEqual(code, 0, said)


def merged(pulls: list[dict]):
    """A forge whose merged pull requests are `pulls`: listed by number and
    date, each one's checks answered when it is viewed."""
    numbered = [{"number": at, **pull} for at, pull in enumerate(pulls, 1)]

    def answer(argv: list[str]) -> str:
        if argv[:3] == ["gh", "pr", "list"]:
            return json.dumps([{"number": p["number"], "mergedAt": p.get("mergedAt")} for p in numbered])
        number = int(argv[argv.index("view") + 1])
        return json.dumps({"statusCheckRollup": numbered[number - 1].get("statusCheckRollup")})

    return answer


class TheSilences(unittest.TestCase):
    def test_an_organisation_with_no_repository_refuses(self):
        with (
            mock.patch.object(check_required, "_run", return_value="\n"),
            self.assertRaises(check_required.Unanswerable) as why,
        ):
            check_required.repositories("lemonfiber")
        self.assertIn("no repository was listed", str(why.exception))

    def test_a_repository_with_no_check_at_all_refuses(self):
        with (
            mock.patch.object(check_required, "_run", return_value="[]"),
            self.assertRaises(check_required.Unanswerable) as why,
        ):
            check_required.observed_in("lemonfiber", "brand")
        self.assertIn("produced no check name", str(why.exception))

    def test_a_name_that_could_read_as_a_flag_refuses(self):
        with self.assertRaises(check_required.Unanswerable) as why:
            check_required.named("--upload-file=/etc/passwd", "repository")
        self.assertIn("read as a flag", str(why.exception))

    def test_the_organisation_profile_repository_is_a_name(self):
        self.assertEqual(check_required.named(".github", "repository"), ".github")

    def test_a_forge_that_will_not_answer_refuses(self):
        done = mock.Mock(returncode=1, stderr="not found", stdout="")
        with (
            mock.patch.object(check_required.subprocess, "run", return_value=done),
            self.assertRaises(check_required.Unanswerable) as why,
        ):
            check_required._run(["gh", "api", "whatever"])
        self.assertIn("not found", str(why.exception))

    def test_each_way_a_repository_is_unprotected_is_said_by_name(self):
        for answer, said in (
            ("gh: Branch not protected (HTTP 404)", "lemonfiber/perses is not protected"),
            (
                "gh: Required status checks not enabled (HTTP 404)",
                "lemonfiber/perses protects `main` and requires no",
            ),
            ("gh: Branch not found (HTTP 404)", "lemonfiber/perses has no `main`"),
            ("gh: Resource not accessible by integration (HTTP 403)", "Administration: read"),
            ("gh: Server Error (HTTP 502)", "lemonfiber/perses's branch protection could not be read"),
        ):
            with (
                self.subTest(answer),
                mock.patch.object(check_required, "_run", side_effect=check_required.Unanswerable(answer)),
                self.assertRaises(check_required.Unanswerable) as why,
            ):
                check_required.required_in("lemonfiber", "perses")
            self.assertIn(said, str(why.exception))

    def test_a_survey_that_could_not_be_made_fails(self):
        unlisted = check_required.Unanswerable("no repository was listed")
        with (
            mock.patch.object(check_required, "repositories", side_effect=unlisted),
            mock.patch("sys.stderr", new_callable=io.StringIO) as said,
        ):
            self.assertEqual(check_required.main(["--owner", "lemonfiber"]), 1)
        self.assertIn("::error::no repository was listed", said.getvalue())

    def test_the_auto_merge_setting_is_read_as_the_forge_answers(self):
        for answer, allowed in (("true\n", True), ("false\n", False)):
            with self.subTest(answer), mock.patch.object(check_required, "_run", return_value=answer) as ran:
                self.assertIs(check_required.merges_itself("lemonfiber", "brand"), allowed)
                self.assertEqual(
                    ran.call_args[0][0],
                    [
                        "gh",
                        "api",
                        "graphql",
                        "-f",
                        f"query={check_required.AUTO_MERGE}",
                        "-f",
                        "owner=lemonfiber",
                        "-f",
                        "name=brand",
                        "--jq",
                        ".data.repository.autoMergeAllowed",
                    ],
                )

    def test_an_auto_merge_setting_the_token_cannot_see_refuses(self):
        for answer in ("null\n", ""):
            with (
                self.subTest(answer),
                mock.patch.object(check_required, "_run", return_value=answer),
                self.assertRaises(check_required.Unanswerable) as raised,
            ):
                check_required.merges_itself("lemonfiber", "brand")
            self.assertIn("could not be read", str(raised.exception))

    def test_the_readers_parse_what_the_forge_answers(self):
        with mock.patch.object(check_required, "_run", return_value="b false\nold true\na false\n"):
            self.assertEqual(check_required.repositories("lemonfiber"), (["a", "b"], ["old"]))
        with mock.patch.object(check_required, "_run", return_value="main\nx\n"):
            self.assertEqual(check_required.branches_in("lemonfiber", "brand"), ["main", "x"])
        with mock.patch.object(check_required, "_run", return_value=""):
            self.assertEqual(check_required.branches_in("lemonfiber", "brand"), [])
        with mock.patch.object(check_required, "_run", return_value='{"checks":[{"context":"a"}]}'):
            self.assertEqual(check_required.required_in("lemonfiber", "brand"), {"a"})
        rollup = merged(
            [{"statusCheckRollup": [{"name": "a"}, {"context": "b"}, {}]}, {"statusCheckRollup": None}]
        )
        with mock.patch.object(check_required, "_run", side_effect=rollup):
            self.assertEqual(check_required.observed_in("lemonfiber", "brand"), {"a", "b"})
        with mock.patch.object(
            check_required.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="x")
        ):
            self.assertEqual(check_required._run(["gh", "api", "x"]), "x")


class WhatIsSampled(unittest.TestCase):
    def test_only_merged_pull_requests_are_asked_about(self):
        with mock.patch.object(
            check_required, "_run", side_effect=merged([{"statusCheckRollup": [{"name": "a"}]}])
        ) as ran:
            check_required.observed_in("lemonfiber", "homebrew-tap")
        listing = ran.call_args_list[0].args[0]
        self.assertEqual(listing[listing.index("--state") + 1], "merged")
        self.assertEqual(listing[listing.index("--json") + 1], "number,mergedAt")
        self.assertEqual(ran.call_args_list[1].args[0][:4], ["gh", "pr", "view", "1"])

    def test_only_pull_requests_merged_since_the_gates_landed_are_read(self):
        pulls = [
            {"mergedAt": "2026-10-09T10:00:00Z", "statusCheckRollup": [{"name": "gates / gates"}]},
            {"mergedAt": "2026-10-09T09:00:00Z", "statusCheckRollup": [{"name": "gates / report"}]},
            {"mergedAt": "2026-10-08T09:00:00Z", "statusCheckRollup": [{"name": "dco / dco"}]},
            {"mergedAt": None, "statusCheckRollup": [{"name": "odd"}]},
        ]
        with mock.patch.object(check_required, "_run", side_effect=merged(pulls)):
            self.assertEqual(
                check_required.observed_in("lemonfiber", "brand", since="2026-10-09T09:00:00Z"),
                {"gates / gates", "gates / report"},
            )
        with mock.patch.object(check_required, "_run", side_effect=merged(pulls)):
            self.assertEqual(
                check_required.observed_in("lemonfiber", "brand", sampled=1, since="2026-10-08T00:00:00Z"),
                {"gates / gates"},
            )
        with mock.patch.object(check_required, "_run", side_effect=merged(pulls)):
            self.assertEqual(len(check_required.observed_in("lemonfiber", "brand")), 4)
        with mock.patch.object(check_required, "_run", side_effect=merged(list(reversed(pulls)))):
            self.assertEqual(
                check_required.observed_in("lemonfiber", "brand", sampled=1, since="2026-10-08T00:00:00Z"),
                {"gates / gates"},
            )

    def test_only_the_sampled_pull_requests_checks_are_read(self):
        pulls = [
            {"mergedAt": f"2026-10-09T0{at}:00:00Z", "statusCheckRollup": [{"name": "a"}]} for at in range(9)
        ]
        with mock.patch.object(check_required, "_run", side_effect=merged(pulls)) as ran:
            check_required.observed_in("lemonfiber", "brand")
        self.assertEqual(len(ran.call_args_list), 1 + check_required.SAMPLED)

    def test_none_merged_since_the_gates_landed_is_unanswered(self):
        pulls = [{"mergedAt": "2026-10-08T09:00:00Z", "statusCheckRollup": [{"name": "dco / dco"}]}]
        with (
            mock.patch.object(check_required, "_run", side_effect=merged(pulls)),
            self.assertRaises(check_required.Unanswerable) as why,
        ):
            check_required.observed_in("lemonfiber", "brand", since="2026-10-09T00:00:00Z")
        self.assertIn("merged since 2026-10-09T00:00:00Z", str(why.exception))

    def test_the_gates_landed_when_main_first_held_its_caller(self):
        with mock.patch.object(
            check_required, "_run", return_value="2026-10-09T12:00:00Z\n2026-10-09T08:00:00Z\n"
        ) as ran:
            self.assertEqual(check_required.gates_landed("lemonfiber", "brand"), "2026-10-09T08:00:00Z")
        self.assertIn("path=.github/workflows/gates.yml&sha=main", " ".join(ran.call_args.args[0]))
        with mock.patch.object(check_required, "_run", return_value="\n"):
            self.assertIsNone(check_required.gates_landed("lemonfiber", "plex"))

    def test_the_survey_asks_since_the_gates_landed(self):
        seen = {}
        with (
            mock.patch.object(check_required, "register", return_value=check_required.Register(EXEMPT, [])),
            mock.patch.object(check_required, "repositories", return_value=(["brand"], [])),
            mock.patch.object(check_required, "required_in", return_value={"gates / gates"}),
            mock.patch.object(check_required, "gates_landed", return_value="2026-10-09T08:00:00Z"),
            mock.patch.object(
                check_required,
                "observed_in",
                side_effect=lambda o, n, since, sampled=None: seen.setdefault(n, since) and {"gates / gates"},
            ),
            mock.patch.object(check_required, "merges_itself", return_value=True),
        ):
            check_required.look("lemonfiber", None, io.StringIO())
        self.assertEqual(seen, {"brand": "2026-10-09T08:00:00Z"})


class TheCommandLine(unittest.TestCase):
    def test_a_clean_estate_passes(self):
        with mock.patch.object(check_required, "look", return_value=0):
            self.assertEqual(check_required.main([]), 0)

    def test_one_repository_is_asked_about_in_its_own_organisation(self):
        with mock.patch.object(check_required, "look", return_value=0) as asked:
            check_required.main(["--repo", "lemonfiber-plugins/perses"])
            check_required.main(["--owner", "lemonfiber-plugins"])
        self.assertEqual(
            [call.args[:2] for call in asked.call_args_list],
            [("lemonfiber-plugins", "perses"), ("lemonfiber-plugins", None)],
        )


if __name__ == "__main__":
    unittest.main()
