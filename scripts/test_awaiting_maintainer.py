#!/usr/bin/env python3
"""The maintainer flag, shown refusing to go up (OPS-R26, OPS-R27).

`awaiting-maintainer.yml` labels a pull request a maintainer needs to act on, and
herald posts each labelled pull request to the private maintainer channel. In
lemonfiber `ci` supplies eleven of the nineteen checks `main` requires, so one
workflow's conclusion says nothing while `build`, `codeql`, `sonar` or
`release-workflow` is still running or has failed. A gate nobody has watched
decline is a gate nobody knows works, so this puts it in front of each of those
states and checks that it declines.

It drives the step as CI drives it: the shell is read out of the committed YAML
through a YAML parser, so it is the literal text that runs, and `gh` is replaced
on a PATH prefix by a stub that answers with a chosen set of workflow runs and a
chosen set of required checks. What is asserted is the label call that was or was
not made — the flag itself, not a proxy for it.

The case that matters most is the one an obvious fix would get wrong. "No pending
and no failing checks" is also true in the gap between a push and the creation of
the other workflows' runs, when nothing has started. `test_a_workflow_with_no_run
_yet_holds` is that gap: every check that has reported is green, and the gate
still refuses, because a workflow the caller triggers on has no run at this commit.

Stdlib unittest plus PyYAML (the parser is the point — a hand-rolled reader would
be testing a different string than CI runs).
Run:  python3 scripts/test_awaiting_maintainer.py
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml

HERE = pathlib.Path(__file__).resolve().parent
WORKFLOW = HERE.parent / ".github" / "workflows" / "awaiting-maintainer.yml"
VERDICT = HERE.parent / ".github" / "workflows" / "pin-only-verdict.yml"
ASKED = "fedcba9876543210fedcba9876543210fedcba98"
STEP = "Toggle label"
LABEL = "awaiting-maintainer"

# A caller's file as the fleet writes it: the trigger list is the wait list, so
# this fixture is what decides which workflows the gate holds for. lemonfiber's
# five, which between them supply all nineteen checks its `main` requires.
CALLER = """name: awaiting-maintainer
on:
  workflow_run:
    workflows: [ci, build, codeql, sonar, release-workflow]
    types: [completed]
  pull_request_review:
    types: [submitted]
  pull_request:
    types: [closed]
jobs:
  awaiting:
    uses: lemonfiber/spec/.github/workflows/awaiting-maintainer.yml@main
"""

# The same file with the list written as a block sequence. Valid YAML, and not
# something this gate's reader will guess at.
CALLER_BLOCK = """name: awaiting-maintainer
on:
  workflow_run:
    workflows:
      - ci
      - build
    types: [completed]
"""

CALLER_EMPTY = """name: awaiting-maintainer
on:
  workflow_run:
    workflows: []
    types: [completed]
"""

# Stand in for gh. Every call is logged so a test can ask what was asked, and the
# answers come from files named in the environment. Dispatch is on the URL and on
# the --jq expression together, because two of the calls read the same URL.
GH_STUB = """#!/usr/bin/env python3
import json, os, sys

args = sys.argv[1:]
log = os.environ.get("GH_LOG")
if log:
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(" ".join(args) + "\\n")


def answer(var, default=""):
    path = os.environ.get(var, "")
    if not path:
        sys.stdout.write(default)
        return
    with open(path, encoding="utf-8") as fh:
        sys.stdout.write(fh.read())


if args[:2] == ["pr", "edit"]:
    sys.exit(int(os.environ.get("GH_EDIT_RC", "0")))

if args[:2] == ["pr", "list"]:
    for number in json.loads(os.environ.get("GH_CLOSED", "[]")):
        sys.stdout.write(str(number) + "\\n")
    sys.exit(0)

if args[:2] == ["pr", "view"]:
    sys.stdout.write(os.environ.get("GH_MERGE", "CLEAN") + "\\n")
    sys.exit(0)

if args[:2] == ["pr", "checks"]:
    answer("GH_CHECKS")
    sys.stderr.write(os.environ.get("GH_CHECKS_ERR", ""))
    sys.exit(int(os.environ.get("GH_CHECKS_RC", "0")))

if args[0] == "api":
    jq = args[args.index("--jq") + 1] if "--jq" in args else ""
    url = [a for a in args[1:] if not a.startswith("-")]
    url = [u for u in url if u != jq and not u.startswith("Accept:")]
    url = url[0] if url else ""
    if "/contents/" in url:
        if os.environ.get("GH_CALLER_RC", "0") != "0":
            sys.stderr.write("gh: Not Found (HTTP 404)\\n")
            sys.exit(int(os.environ["GH_CALLER_RC"]))
        answer("GH_CALLER")
        sys.exit(0)
    if "/actions/runs" in url:
        answer("GH_RUNS", "[]")
        sys.exit(0)
    if "/actions/workflows" in url:
        listed = json.loads(os.environ.get("GH_WORKFLOWS", "[]"))
        sys.stdout.write(json.dumps([{"workflows": [{"name": n} for n in listed]}]))
        sys.exit(0)
    if url.endswith("/pulls"):
        sys.stdout.write(os.environ.get("GH_PR", "") + "\\n")
        sys.exit(0)
    if url.endswith("/reviews"):
        sys.stdout.write(os.environ.get("GH_APPROVED", "0") + "\\n")
        sys.exit(0)
    if "author_association" in jq:
        sys.stdout.write(os.environ.get("GH_ASSOC", "CONTRIBUTOR") + "\\n")
        sys.exit(0)
    if "labels" in jq:
        for name in json.loads(os.environ.get("GH_LABELS", "[]")):
            sys.stdout.write(name + "\\n")
        sys.exit(0)

sys.stderr.write("gh stub: nothing answers " + " ".join(args) + "\\n")
sys.exit(64)
"""


def step_script() -> str:
    """The `run:` text of the toggle step, as the parser hands it to the runner."""
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    named = [s for s in workflow["jobs"]["toggle"]["steps"] if s["name"] == STEP]
    return named[0]["run"]


def triggers_of(path: pathlib.Path) -> dict:
    """A workflow's `on:` block, which PyYAML reads under the boolean it is in YAML 1.1."""
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    return workflow.get("on", workflow.get(True))


def declared_triggers() -> list[str]:
    """The workflows this repo's own copy triggers on, read the same way."""
    return list(triggers_of(WORKFLOW)["workflow_run"]["workflows"])


def runs(**named: str) -> str:
    """A paginated-and-slurped `actions/runs` answer: workflow name → state.

    A value of "running" is a run that has not completed; anything else is a
    conclusion. A workflow left out has no run at this commit at all, which is
    the state the race window is made of.
    """
    listed = []
    for index, (name, state) in enumerate(named.items()):
        listed.append(
            {
                "name": name,
                "run_started_at": f"2026-09-05T10:0{index}:00Z",
                "status": "in_progress" if state == "running" else "completed",
                "conclusion": None if state == "running" else state,
            }
        )
    return json.dumps([{"workflow_runs": listed}])


def checks(**named: str) -> str:
    """A `gh pr checks --required --json name,bucket` answer: name → bucket."""
    return json.dumps([{"name": n, "bucket": b} for n, b in named.items()])


ALL_GREEN_RUNS = runs(
    ci="success",
    build="success",
    codeql="success",
    sonar="success",
    **{"release-workflow": "success"},
)
ALL_GREEN_CHECKS = checks(
    **{
        "spec-check / spec-check": "pass",
        "check": "pass",
        "deny": "pass",
        "sonar": "pass",
        "gate / gate": "pass",
        "analyze (rust)": "pass",
        "release-workflow": "pass",
    }
)


class Gate(unittest.TestCase):
    """The step, run against a stubbed GitHub."""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.script = self.tmp / "step.sh"
        self.script.write_text(step_script(), encoding="utf-8")
        stubs = self.tmp / "stubs"
        stubs.mkdir()
        gh = stubs / "gh"
        gh.write_text(GH_STUB, encoding="utf-8")
        gh.chmod(0o755)
        self.stubs = stubs
        self.log = self.tmp / "gh.log"

    def file(self, name: str, text: str) -> str:
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_step(
        self,
        *,
        event="workflow_run",
        conclusion="success",
        review_state="",
        pr_number="",
        caller=CALLER,
        caller_rc=0,
        runs_json=ALL_GREEN_RUNS,
        checks_json=ALL_GREEN_CHECKS,
        checks_rc=0,
        checks_err="",
        labels=(),
        assoc="CONTRIBUTOR",
        approved="0",
        pr="41",
        edit_rc=0,
        merge="CLEAN",
        workflows=("ci", "build", "codeql", "sonar", "release-workflow"),
        closed=(),
        head_asked="",
    ):
        work = self.tmp / "work"
        work.mkdir(exist_ok=True)
        env = {
            "PATH": f"{self.stubs}{os.pathsep}{os.environ['PATH']}",
            "HOME": str(self.tmp),
            "GH_TOKEN": "not-a-real-token",
            "GH_REPO": "lemonfiber/lemonfiber",
            "EVENT": event,
            "CONCLUSION": conclusion,
            "HEAD_SHA": "0123456789abcdef0123456789abcdef01234567",
            "HEAD_ASKED": head_asked,
            "REVIEW_STATE": review_state,
            "PR_NUMBER": pr_number,
            "WORKFLOW_REF": (
                "lemonfiber/lemonfiber/.github/workflows/awaiting-maintainer.yml@refs/heads/main"
            ),
            "DEFAULT_BRANCH": "main",
            "LABEL": LABEL,
            "GH_LOG": str(self.log),
            "GH_PR": pr,
            "GH_ASSOC": assoc,
            "GH_APPROVED": approved,
            "GH_LABELS": json.dumps(list(labels)),
            "GH_CLOSED": json.dumps(list(closed)),
            "GH_CALLER_RC": str(caller_rc),
            "GH_CHECKS_RC": str(checks_rc),
            "GH_CHECKS_ERR": checks_err,
            "GH_EDIT_RC": str(edit_rc),
            "GH_MERGE": merge,
            "GH_WORKFLOWS": json.dumps(list(workflows)),
        }
        if caller is not None:
            env["GH_CALLER"] = self.file("caller.yml", caller)
        if runs_json is not None:
            env["GH_RUNS"] = self.file("runs.json", runs_json)
        if checks_json is not None:
            env["GH_CHECKS"] = self.file("checks.json", checks_json)
        done = subprocess.run(
            ["bash", str(self.script)],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        return done.returncode, done.stdout + done.stderr

    # --- what was actually done ---------------------------------------------

    def asked(self) -> str:
        return self.log.read_text(encoding="utf-8") if self.log.exists() else ""

    def assertFlagged(self, code, out, pr="41"):
        """The gate put the label on, which is what herald posts."""
        self.assertEqual(code, 0, out)
        self.assertIn(f"pr edit {pr} --add-label {LABEL}", self.asked())

    def assertNotFlagged(self, code, out):
        """The gate declined: no label went on, so herald has nothing to post."""
        self.assertEqual(code, 0, out)
        self.assertNotIn("--add-label", self.asked())

    # --- the fixtures have to be saying something ---------------------------

    def test_the_step_was_read_out_of_the_workflow(self):
        """Every case below runs this text. An empty read would pass them all."""
        script = step_script()
        self.assertIn("--add-label", script)
        self.assertIn("--required", script)
        self.assertGreater(len(script.splitlines()), 40)

    def test_the_stub_answers_every_call_the_step_makes(self):
        """A stub that exited 64 unnoticed would look like a gate that declined."""
        code, out = self.run_step()
        self.assertNotIn("gh stub: nothing answers", out)
        self.assertEqual(code, 0, out)

    # --- the green path, so the refusals below are refusals ------------------

    def test_everything_green_flags(self):
        code, out = self.run_step()
        self.assertFlagged(code, out)
        self.assertIn("7 required checks green", out)
        self.assertIn("CLEAN on the merge box", out)

    # --- what the rollup could not be asked ----------------------------------

    def test_a_merge_box_that_is_not_clean_holds(self):
        """`gh pr checks --required` returns the required checks that *reported*.
        Twelve green of fifteen required read as twelve, all green — and this
        step flagged a pull request on exactly that on 2026-09-13. The forge is
        asked instead, because knowing about a context that never arrived is
        `mergeStateStatus`'s whole job."""
        for state in ("BLOCKED", "BEHIND", "DIRTY", "DRAFT", "UNKNOWN"):
            with self.subTest(merge=state):
                self.setUp()
                code, out = self.run_step(merge=state)
                self.assertNotFlagged(code, out)
                self.assertIn(f"GitHub says {state}", out)

    def test_a_merge_box_with_nothing_in_it_holds(self):
        """`gh pr view` failing leaves the answer empty, and an empty answer is
        not a clean one."""
        code, out = self.run_step(merge="")
        self.assertNotFlagged(code, out)
        self.assertIn("GitHub says nothing", out)

    def test_the_merge_states_that_still_flag(self):
        """`UNSTABLE` is a non-required check that failed and `HAS_HOOKS` is
        clean with a repository hook to run — both merge, so both flag. Holding
        on either would be this gate refusing a pull request nothing is wrong
        with, which is the failure it trades against."""
        for state in ("CLEAN", "UNSTABLE", "HAS_HOOKS"):
            with self.subTest(merge=state):
                self.setUp()
                code, out = self.run_step(merge=state)
                self.assertFlagged(code, out)

    def test_it_asks_the_forge_about_the_pull_request_it_would_flag(self):
        """A `mergeStateStatus` read of some other pull request answers nothing
        about this one."""
        self.run_step(pr="41")
        self.assertIn("pr view 41 --json mergeStateStatus", self.asked())

    # --- a wait list nothing will ever answer to -----------------------------

    def test_a_waited_name_that_is_no_workflow_is_refused(self):
        """`workflow_run` matches a workflow's `name:`, not its filename, so a
        list written as `[ci.yml]` reads as "no run at this commit yet" forever.
        The flag never goes up and nothing says why — so it is refused, loudly,
        rather than held: holding is for something that is coming."""
        code, out = self.run_step(workflows=("ci", "build", "codeql", "sonar"))
        self.assertEqual(code, 1, out)
        self.assertIn("release-workflow", out)
        self.assertIn("name no workflow", out)
        self.assertNotIn("--add-label", self.asked())

    def test_every_unknown_name_is_named_at_once(self):
        """One refusal per run, with the whole list in it: a maintainer fixing
        them one per red run is a maintainer who stops reading."""
        code, out = self.run_step(workflows=("ci",))
        self.assertEqual(code, 1, out)
        for name in ("build", "codeql", "sonar", "release-workflow"):
            self.assertIn(name, out)

    def test_the_refusal_says_what_the_repository_does_have(self):
        """The fix is a name, and the names are not somewhere the reader of a red
        check can see without leaving it."""
        code, out = self.run_step(workflows=("ci", "build", "codeql", "sonar"))
        self.assertEqual(code, 1, out)
        self.assertIn("Workflows here:", out)
        self.assertIn("ci", out)

    def test_a_wait_list_every_name_of_which_is_a_workflow_passes_through(self):
        """The control. A refusal that fires on the correct case is worse than
        no refusal, because it blocks every repository at once."""
        code, out = self.run_step(workflows=("ci", "build", "codeql", "sonar", "release-workflow", "docs"))
        self.assertFlagged(code, out)

    def test_a_skipped_required_check_is_not_held_against_the_pull_request(self):
        code, out = self.run_step(checks_json=checks(**{"check": "pass", "deny": "skipping"}))
        self.assertFlagged(code, out)

    # --- the refusals, which are the whole reason the gate exists ------------

    def test_a_pending_required_check_holds(self):
        code, out = self.run_step(
            checks_json=checks(**{"check": "pending", "deny": "pass"}),
            checks_rc=8,
        )
        self.assertNotFlagged(code, out)
        self.assertIn("Holding #41: check (pending)", out)

    def test_a_failing_required_check_holds(self):
        code, out = self.run_step(
            checks_json=checks(**{"check": "fail", "deny": "pass"}),
            checks_rc=1,
        )
        self.assertNotFlagged(code, out)
        self.assertIn("Holding #41: check (fail)", out)

    def test_a_cancelled_required_check_holds(self):
        code, out = self.run_step(checks_json=checks(**{"check": "cancel"}))
        self.assertNotFlagged(code, out)
        self.assertIn("check (cancel)", out)

    def test_a_workflow_with_no_run_yet_holds(self):
        """The window an obvious fix flags in.

        Every check that has reported is green and none is pending, because the
        other workflows have not created their runs. Checks alone cannot tell
        this apart from a finished pull request; the trigger list can.
        """
        code, out = self.run_step(
            runs_json=runs(ci="success"),
            checks_json=checks(**{"spec-check / spec-check": "pass"}),
        )
        self.assertNotFlagged(code, out)
        self.assertIn("build(no run at this commit yet)", out)
        self.assertIn("codeql(no run at this commit yet)", out)
        self.assertIn("sonar(no run at this commit yet)", out)
        self.assertIn("release-workflow(no run at this commit yet)", out)

    def test_a_workflow_still_running_holds(self):
        code, out = self.run_step(
            runs_json=runs(
                ci="success",
                build="running",
                codeql="success",
                sonar="success",
                **{"release-workflow": "success"},
            )
        )
        self.assertNotFlagged(code, out)
        self.assertIn("build(still running)", out)

    def test_a_workflow_that_failed_holds(self):
        code, out = self.run_step(
            runs_json=runs(
                ci="success",
                build="failure",
                codeql="success",
                sonar="success",
                **{"release-workflow": "success"},
            )
        )
        self.assertNotFlagged(code, out)
        self.assertIn("build(failure)", out)

    def test_no_required_check_reported_holds(self):
        """gh answers "no checks reported" with an error and no JSON."""
        code, out = self.run_step(checks_json="", checks_rc=1, checks_err="no checks reported\n")
        self.assertNotFlagged(code, out)
        self.assertIn("No required check has reported on #41 yet", out)
        self.assertIn("no checks reported", out)

    def test_an_empty_required_check_list_holds(self):
        code, out = self.run_step(checks_json="[]")
        self.assertNotFlagged(code, out)
        self.assertIn("No required check has reported on #41 yet", out)

    def test_the_triggering_run_having_failed_holds(self):
        code, out = self.run_step(conclusion="failure")
        self.assertNotFlagged(code, out)
        self.assertIn("concluded failure", out)

    def test_a_maintainer_authored_pull_request_is_never_flagged(self):
        code, out = self.run_step(assoc="MEMBER")
        self.assertNotFlagged(code, out)
        self.assertIn("maintainer-authored", out)

    def test_an_approved_pull_request_is_never_flagged(self):
        code, out = self.run_step(approved="1")
        self.assertNotFlagged(code, out)
        self.assertIn("already approved", out)

    def test_an_approval_a_fork_s_review_could_not_clear_is_cleared_here(self):
        code, out = self.run_step(approved="1", labels=[LABEL, "size/s"])
        self.assertNotFlagged(code, out)
        self.assertIn(f"pr edit 41 --remove-label {LABEL}", self.asked())
        self.assertIn(f"took {LABEL} down", out)

    def test_an_approved_pull_request_without_the_label_is_left_alone(self):
        code, out = self.run_step(approved="1", labels=["size/s"])
        self.assertNotFlagged(code, out)
        self.assertNotIn("--remove-label", self.asked())

    def test_a_review_whose_token_cannot_write_says_so(self):
        code, out = self.run_step(
            event="pull_request_review", review_state="approved", pr_number="41", edit_rc=1
        )
        self.assertEqual(code, 0, out)
        self.assertIn(f"pr edit 41 --remove-label {LABEL}", self.asked())
        self.assertIn(f"{LABEL} stays until a run that can", out)

    def test_a_commit_on_no_pull_request_is_never_flagged(self):
        code, out = self.run_step(pr="")
        self.assertNotFlagged(code, out)
        self.assertIn("No pull request at", out)

    # --- run once per finishing workflow, flag once --------------------------

    def test_a_label_already_there_does_nothing(self):
        """Five workflows trigger this per commit, and re-runs bring it back."""
        code, out = self.run_step(labels=[LABEL, "size/s"])
        self.assertNotFlagged(code, out)
        self.assertIn("already carries", out)

    def test_another_label_is_not_mistaken_for_this_one(self):
        code, out = self.run_step(labels=["awaiting-maintainer-x", "needs-triage"])
        self.assertFlagged(code, out)

    # --- what it does when it cannot tell ------------------------------------

    def test_a_caller_file_it_cannot_read_fails_loudly(self):
        code, out = self.run_step(caller_rc=1)
        self.assertEqual(code, 1)
        self.assertIn("Could not read", out)
        self.assertNotIn("--add-label", self.asked())

    def test_a_trigger_list_that_is_not_one_bracketed_line_fails_loudly(self):
        code, out = self.run_step(caller=CALLER_BLOCK)
        self.assertEqual(code, 1)
        self.assertIn("exactly one bracketed line (found 0)", out)
        self.assertNotIn("--add-label", self.asked())

    def test_a_trigger_list_naming_nothing_fails_loudly(self):
        code, out = self.run_step(caller=CALLER_EMPTY)
        self.assertEqual(code, 1)
        self.assertIn("names no workflow to wait for", out)
        self.assertNotIn("--add-label", self.asked())

    def test_a_label_that_will_not_attach_fails_the_run(self):
        code, out = self.run_step(edit_rc=1)
        self.assertEqual(code, 1, out)
        self.assertNotIn("Flagged.", out)

    # --- it has to be asking the right thing ---------------------------------

    def test_it_waits_for_the_list_the_caller_declares(self):
        """The wait list is read from the file, not built into the gate.

        Same runs, a shorter declaration: what it holds for changes with the
        file, which is what makes the trigger list and the wait list one thing.
        """
        short = CALLER.replace("[ci, build, codeql, sonar, release-workflow]", "[ci, build]")
        code, out = self.run_step(caller=short, runs_json=runs(ci="success"))
        self.assertNotFlagged(code, out)
        self.assertIn("build(no run at this commit yet)", out)
        self.assertNotIn("sonar(", out)

    def test_it_reads_the_callers_file_on_the_default_branch(self):
        self.run_step()
        self.assertIn(
            "repos/lemonfiber/lemonfiber/contents/.github/workflows/awaiting-maintainer.yml?ref=main",
            self.asked(),
        )

    def test_it_asks_only_about_required_checks(self):
        self.run_step()
        self.assertIn("pr checks 41 --required", self.asked())

    def test_it_asks_about_this_commit(self):
        self.run_step()
        self.assertIn("head_sha=0123456789abcdef0123456789abcdef01234567", self.asked())

    def test_the_step_carries_no_workflow_expressions(self):
        """OPS-R28: event-derived text reaches the shell through the environment."""
        self.assertNotIn("${{", step_script())

    # --- a head the verdict asks about directly ------------------------------

    def test_a_head_asked_about_directly_is_read_in_full_and_flags(self):
        code, out = self.run_step(event="workflow_dispatch", conclusion="", head_asked=ASKED)
        self.assertFlagged(code, out)
        self.assertIn(f"head_sha={ASKED}", self.asked())
        self.assertIn(f"commits/{ASKED}/pulls", self.asked())
        self.assertNotIn("0123456789abcdef0123456789abcdef01234567", self.asked())

    def test_a_head_asked_about_directly_still_holds_on_a_pending_check(self):
        code, out = self.run_step(
            event="workflow_dispatch",
            conclusion="",
            head_asked=ASKED,
            checks_json=checks(**{"pin-only / pin-only": "pending", "check": "pass"}),
        )
        self.assertNotFlagged(code, out)
        self.assertIn("pin-only / pin-only (pending)", out)

    def test_anything_but_a_full_commit_id_is_refused_before_anything_is_asked(self):
        for given in (
            "",
            ASKED[:7],
            ASKED.upper(),
            ASKED + "0",
            ASKED[:-1] + "g",
            ASKED + "\n::warning::injected",
            "main",
        ):
            code, out = self.run_step(event="workflow_dispatch", conclusion="", head_asked=given)
            self.assertEqual(code, 1, given)
            self.assertIn("head_sha is not a full commit id", out, given)
            self.assertNotIn("injected", out, given)
            self.assertEqual(self.asked(), "", given)

    # --- clearing the flag ---------------------------------------------------

    def test_a_closed_pull_request_clears_the_label(self):
        code, out = self.run_step(event="pull_request", pr_number="41")
        self.assertEqual(code, 0, out)
        self.assertIn(f"pr edit 41 --remove-label {LABEL}", self.asked())

    def test_a_fork_s_close_says_the_next_run_takes_the_label_down(self):
        code, out = self.run_step(event="pull_request", pr_number="41", edit_rc=1)
        self.assertEqual(code, 0, out)
        self.assertIn("the next run that can takes awaiting-maintainer down", out)

    def test_a_finished_workflow_takes_the_label_off_closed_pull_requests(self):
        code, out = self.run_step(closed=(12, 13))
        self.assertEqual(code, 0, out)
        self.assertIn(f"pr list --state closed --label {LABEL}", self.asked())
        self.assertIn(f"pr edit 12 --remove-label {LABEL}", self.asked())
        self.assertIn("#13 is closed; took awaiting-maintainer down.", out)

    def test_a_closed_pull_request_this_token_cannot_edit_does_not_stop_the_run(self):
        code, out = self.run_step(closed=(12,), edit_rc=1, labels=(LABEL,))
        self.assertEqual(code, 0, out)
        self.assertNotIn("#12 is closed", out)

    def test_an_approving_review_clears_the_label(self):
        code, out = self.run_step(event="pull_request_review", review_state="approved", pr_number="41")
        self.assertEqual(code, 0, out)
        self.assertIn(f"pr edit 41 --remove-label {LABEL}", self.asked())

    def test_changes_requested_clears_the_label(self):
        code, out = self.run_step(
            event="pull_request_review",
            review_state="changes_requested",
            pr_number="41",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("--remove-label", self.asked())

    def test_a_comment_review_clears_nothing(self):
        code, out = self.run_step(event="pull_request_review", review_state="commented", pr_number="41")
        self.assertEqual(code, 0, out)
        self.assertNotIn("--remove-label", self.asked())


class ThisRepositoryWaitsForItsOwn(unittest.TestCase):
    """The spec repo self-triggers, so its own trigger list is a wait list too."""

    def test_it_triggers_on_more_than_one_workflow(self):
        """The defect was a list of one. A list of one cannot be complete here:
        `main` requires twenty-two checks and no single workflow supplies them."""
        self.assertGreater(len(declared_triggers()), 1, declared_triggers())

    def test_it_names_the_workflows_that_supply_this_repos_required_checks(self):
        """Read off `gh pr checks --required --json workflow` on a merged PR.

        A workflow missing from the trigger list never re-evaluates the gate, so
        the flag would wait forever on a check that had already gone green.
        """
        supplies = {
            "codeql",
            "commitlint",
            "coverage",
            "dco",
            "goals-change",
            "hygiene",
            "integrity",
            "security",
            "sonar",
            "squash-message",
            "workflow-pins",
        }
        self.assertEqual(supplies - set(declared_triggers()), set())

    def test_it_waits_for_the_workflows_that_decide_the_merge_box(self):
        """A workflow can gate a merge before its check is required.

        `codeql`'s `alerts` job refuses a branch an open alert stands against.
        It is not a required context here yet, so the set above does not reach
        it — and a gating workflow left out of the trigger list can be the last
        one to finish, with nothing afterwards to notice the pull request became
        mergeable. Naming it costs one more evaluation and means the list is
        already right on the day it becomes required.
        """
        self.assertIn("codeql", declared_triggers())

    def test_the_trigger_list_stays_the_one_bracketed_line_the_step_reads(self):
        shape = re.compile(r"^[ \t]*workflows:[ \t]*\[[^]]*\][ \t]*$", re.MULTILINE)
        self.assertEqual(len(shape.findall(WORKFLOW.read_text(encoding="utf-8"))), 1)

    def test_it_can_be_asked_about_one_head_directly(self):
        asked = triggers_of(WORKFLOW)["workflow_dispatch"]["inputs"]["head_sha"]
        self.assertEqual((asked["type"], asked["required"]), ("string", True))

    def test_the_verdict_is_not_waited_for_since_no_run_of_it_stands_at_a_head(self):
        self.assertNotIn("pin-only verdict", declared_triggers())


class TheVerdictAsksOnceItHasPosted(unittest.TestCase):
    """`pin-only verdict` runs on the default branch, so it asks for the head it judged."""

    def setUp(self):
        workflow = yaml.safe_load(VERDICT.read_text(encoding="utf-8"))
        self.jobs = workflow["jobs"]
        self.job = self.jobs["ask-the-gate"]

    def test_it_asks_after_the_verdict_and_only_then(self):
        self.assertEqual(self.job["needs"], "verdict")
        self.assertNotIn("always()", self.job["if"])

    def test_it_may_start_a_workflow_and_do_nothing_else(self):
        self.assertEqual(self.job["permissions"], {"actions": "write"})
        self.assertNotIn("actions", {k for k, v in self.jobs["verdict"]["permissions"].items() if v == "write"})

    def test_it_names_awaiting_maintainer_and_the_head_the_verdict_judged(self):
        (step,) = self.job["steps"]
        self.assertEqual(step["env"]["HEAD_SHA"], "${{ github.event.workflow_run.head_sha }}")
        self.assertEqual(step["env"]["GH_TOKEN"], "${{ github.token }}")
        self.assertIn("actions/workflows/awaiting-maintainer.yml/dispatches", step["run"])
        self.assertIn('"inputs[head_sha]=$HEAD_SHA"', step["run"])
        self.assertIn('ref="$DEFAULT_BRANCH"', step["run"])
        self.assertNotIn("${{", step["run"])

    def test_the_workflow_it_names_takes_that_head(self):
        self.assertIn("head_sha", triggers_of(WORKFLOW)["workflow_dispatch"]["inputs"])
        self.assertEqual(yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["name"], "awaiting-maintainer")


if __name__ == "__main__":
    unittest.main(verbosity=2)
