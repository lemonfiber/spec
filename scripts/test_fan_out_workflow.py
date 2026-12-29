#!/usr/bin/env python3
"""The fan-out's own shell, shown doing it — OPS-R48, Q-R66.

`test_fan_out_pins.py` covers the rewrite. The half that decides *what happens to
a repository* is shell inside `fan-out-pins.yml`: clone it, measure it, branch,
commit, push, open the pull request, and decide whether the run failed. None of
that is Python and none of it was exercised by anything.

This drives that step as CI drives it. The script is read out of the committed
YAML through a YAML parser, so what runs here is the literal text that runs
there — an edit to the workflow that breaks the loop fails this rather than
being found by a tag six weeks later. `gh` is replaced on a PATH prefix by a stub
that clones a fixture, answers whether a pull request already exists, records
the ones it is asked to open, and answers the API calls the bump's commit is made
with. `git` is the real one, except for `push`, which is intercepted and logged:
the step makes its commit through the API so GitHub signs it, and a push is
exactly what it must never do.

The case worth the most is the last one. The step says every repository is
visited even after one of them fails, because stopping at the first would leave
the rest of the organisation red for a reason having nothing to do with them.
That is a claim about a loop, and a loop is exactly the thing that quietly stops
being true.

Stdlib unittest plus PyYAML (the parser is the point — a hand-rolled reader would
be testing a different string than CI runs).
Run:  python3 scripts/test_fan_out_workflow.py
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import textwrap
import unittest

import fan_out_pins
import yaml

HERE = pathlib.Path(__file__).resolve().parent
WORKFLOW = HERE.parent / ".github" / "workflows" / "fan-out-pins.yml"
JOB = "fan-out-pins"
STEP = "Open the bump wherever one is owed"
REACH = "Who holds a pin, and which of them the app can reach"
#: The `id` of the mint whose token opens the bumps; the other mint only lists.
WRITER = "token"
#: The one sign-off a bump's commit and its body carry.
SIGN_OFF = "Signed-off-by: lemonfiber release <release@lemonfiber.app>"
#: The column GitHub wraps a squash message's body to.
SQUASH_WIDTH = 72
#: The trailers GitHub carries from a squashed commit into its squash.
TRAILERS = ("Signed-off-by:", "Co-authored-by:")


def signed_off(text: str) -> list[str]:
    """Every line of `text` that starts a sign-off."""
    return [line for line in text.splitlines() if line.startswith("Signed-off-by:")]


def squashed(body: str, message: str) -> str:
    """The squash GitHub writes from `body` for a commit with `message`: the body
    wrapped to its width, then each of the commit's trailers it does not hold whole."""
    wrapped = "\n".join(
        textwrap.fill(line, SQUASH_WIDTH, break_long_words=False, break_on_hyphens=False) if line else ""
        for line in body.splitlines()
    )
    held = set(wrapped.splitlines())
    added = [line for line in message.splitlines() if line.startswith(TRAILERS) and line not in held]
    return "\n".join([wrapped, *added])


#: Stands in for `gh`, answered by what was asked:
#:
#: `repo clone`  — lays down a checkout seeded from GH_FIXTURE, unless the
#:                 repository is named in GH_CLONE_FAILS.
#: `pr list`     — prints GH_OPEN, the open pull requests as `number branch`
#:                 lines, unless GH_LIST_FAILS is set.
#: `api --method` — the calls `rolling_pull_request.py` makes, the payload on
#:                 standard input logged after the call:
#:                 GET of the branch answers it at GH_AT, or the commit the
#:                 stubbed graphql makes; GET of the open pull requests answers
#:                 the GH_OPEN lines on the bump's branch, opened by GH_AUTHOR
#:                 at that same commit; PATCH of a pull request records the body,
#:                 unless GH_EDIT_FAILS is set; POST of a pull request records it
#:                 and answers #7, unless the repository is named in
#:                 GH_CREATE_FAILS.
#: `pr close`    — records the call, and refuses it where the repository is named
#:                 in GH_CLOSE_FAILS.
#: `api …/actions/runs?branch=…` — GH_RUNS, a JSON page of runs, through the
#:                 caller's own `--jq`, as gh applies it, unless the repository
#:                 is named in GH_RUNS_FAIL.
#: `run cancel`  — records the call.
#: `api graphql` — the commit: records the request on GH_COMMITS and prints a
#:                 new commit, unless GH_COMMIT_FAILS is set.
#: `api --method POST graphql` — a mutation `rolling_pull_request.py` makes,
#:                 arming or disarming: the payload recorded on GH_ARMED.
#: `api …/git/ref/heads/…` — whether a branch exists: yes only for the branches
#:                 named in GH_REFS_EXIST.
#: `api …/git/refs…` — a branch made, moved or removed: recorded on GH_REFS,
#:                 refused when GH_REF_FAILS is set.
#: `api`         — otherwise prints GH_INSTALLED as the installation's
#:                 repositories, one per line, unless GH_API_FAILS is set.
#:
#: The body of a pull request opened or edited is appended to GH_BODIES.
GH_STUB = """#!/bin/sh
set -eu
printf '%s\\n' "$*" >> "${GH_LOG}"

if [ "$*" = "api --method POST graphql --input -" ]; then
  cat >> "${GH_ARMED}"
  printf '\\n' >> "${GH_ARMED}"
  printf '{}\\n'
  exit 0
fi

OID=0123456789abcdef0123456789abcdef01234567
BOT=lemonfiber-release-train[bot]
case "$*" in
"api --method GET "*/git/ref/heads/*|"api --method GET "*/commits/*|"api --method GET "*/pulls\\?*|"api --method PATCH "*/pulls/*|"api --method POST "*/pulls" --input -")
  method=$3; path=$4
  full=$(printf '%s' "$path" | cut -d/ -f2-3)
  short=${full#*/}
  payload=""
  if [ "${5:-}" = "--input" ]; then payload=$(cat); printf '%s\\n' "$payload" >> "${GH_LOG}"; fi
  case "$method" in
  GET)
    case "$path" in
    */git/ref/heads/*) printf '{"object":{"sha":"%s"}}\\n' "${GH_AT:-$OID}" ;;
    */commits/*) printf '{"author":{"login":"%s"},"commit":{"verification":{"verified":true}}}\\n' "$BOT" ;;
    *)
      printf '%b' "${GH_OPEN:-}" | awk -v repo="$full" -v sha="$OID" -v by="${GH_AUTHOR:-$BOT}" '
        BEGIN { printf "[" }
        $2 == "ci/take-the-shared-workflows" {
          printf "%s{\\"number\\":%s,\\"node_id\\":\\"PR_%s\\",\\"state\\":\\"open\\",\\"user\\":{\\"login\\":\\"%s\\",\\"type\\":\\"Bot\\"},", (n++ ? "," : ""), $1, $1, by
          printf "\\"base\\":{\\"ref\\":\\"main\\"},\\"auto_merge\\":null,"
          printf "\\"head\\":{\\"ref\\":\\"%s\\",\\"sha\\":\\"%s\\",\\"repo\\":{\\"full_name\\":\\"%s\\"}}}", $2, sha, repo
        }
        END { print "]" }'
      ;;
    esac
    ;;
  PATCH)
    [ -z "${GH_EDIT_FAILS:-}" ] || exit 1
    printf '%s' "$payload" | python3 -c 'import json, sys; print(json.load(sys.stdin)["body"])' >> "${GH_BODIES}"
    printf '{}\\n'
    ;;
  POST)
    case " ${GH_CREATE_FAILS:-} " in *" ${short} "*) exit 1 ;; esac
    printf 'created %s\\n' "${short}" >> "${GH_CREATED}"
    printf '%s' "$payload" | python3 -c 'import json, sys; print(json.load(sys.stdin)["body"])' >> "${GH_BODIES}"
    printf '{"number":7,"node_id":"PR_7","state":"open","user":{"login":"%s","type":"Bot"},"base":{"ref":"main"},"auto_merge":null,' "$BOT"
    printf '"head":{"ref":"ci/take-the-shared-workflows","sha":"%s","repo":{"full_name":"%s"}}}\\n' "$OID" "$full"
    ;;
  esac
  exit 0
  ;;
esac

case "${2:-}" in
*/actions/runs\\?branch=*)
  short=${2#repos/*/}
  case " ${GH_RUNS_FAIL:-} " in *" ${short%%/*} "*) exit 1 ;; esac
  printf '%s' "${GH_RUNS:-}" | jq -r "$4"
  exit 0
  ;;
esac

case "$1 $2" in
"repo clone")
  named=$3
  short=${named#*/}
  at=$4
  case " ${GH_CLONE_FAILS:-} " in *" $short "*) exit 1 ;; esac
  mkdir -p "$at"
  cp -R "${GH_FIXTURE}/." "$at/"
  git -C "$at" init -q -b main
  git -C "$at" config user.email t@example.com
  git -C "$at" config user.name T
  git -C "$at" add -A
  git -C "$at" commit -qm "as it stands"
  exit 0
  ;;
"pr close")
  case " ${GH_CLOSE_FAILS:-} " in *" ${5#*/} "*) exit 1 ;; esac
  exit 0
  ;;
"pr list")
  [ -z "${GH_LIST_FAILS:-}" ] || exit 1
  printf '%b' "${GH_OPEN:-}"
  exit 0
  ;;
"api graphql")
  cat >> "${GH_COMMITS}"
  printf '\n' >> "${GH_COMMITS}"
  [ -z "${GH_COMMIT_FAILS:-}" ] || exit 1
  printf '0123456789abcdef0123456789abcdef01234567\n'
  exit 0
  ;;
"api "*)
  case "$*" in
  *git/ref/heads/*)
    branch=${2##*/git/ref/heads/}
    case " ${GH_REFS_EXIST:-} " in *" $branch "*) exit 0 ;; esac
    exit 1
    ;;
  *git/refs*)
    printf '%s\n' "$*" >> "${GH_REFS}"
    [ -z "${GH_REF_FAILS:-}" ] || exit 1
    exit 0
    ;;
  esac
  [ -z "${GH_API_FAILS:-}" ] || exit 1
  printf '%s' "${GH_INSTALLED:-}"
  exit 0
  ;;
esac
exit 0
"""

#: Stands in for `git`, passing everything through to the real one except a
#: push. The step pushes to a URL it builds rather than to `origin`, so there is
#: no local remote a test could point at; intercepting is the only way to run the
#: step's own text without reaching the network.
GIT_STUB = """#!/bin/sh
set -eu
for word in "$@"; do
  if [ "$word" = "push" ]; then
    printf '%s\\n' "$*" >> "${GIT_PUSH_LOG}"
    if [ -n "${GIT_PUSH_FAILS:-}" ]; then
      case " ${GIT_PUSH_FAILS} " in *" any "*) exit 1 ;; esac
    fi
    exit 0
  fi
done
exec "${REAL_GIT}" "$@"
"""


def the_step(named: str = STEP) -> str:
    """The step's shell, read out of the committed workflow."""
    return a_step(named)["run"]


def a_step(named: str) -> dict:
    described = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))

    for step in described["jobs"][JOB]["steps"]:
        if step.get("name") == named:
            return step

    raise AssertionError(f"no step named {named!r} in {WORKFLOW}")


def the_mints() -> list[dict]:
    """Every app token the job asks for, in the order it asks."""
    described = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))

    return [
        one
        for one in described["jobs"][JOB]["steps"]
        if str(one.get("uses", "")).startswith("actions/create-github-app-token")
    ]


def a_pin(workflow: str, sha: str) -> str:
    return f"jobs:\n  one:\n    uses: lemonfiber/spec/.github/workflows/{workflow}@{sha} # v1.0.1\n"


class TheLoop(unittest.TestCase):
    """What the step does to each repository it is given."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

        self.spec = self.root / "spec"
        (self.spec / "scripts").mkdir(parents=True)
        for name in (
            "fan_out_pins.py",
            "workflow_pins.py",
            "pin_window.py",
            "signed_pin_commit.py",
            "paths.py",
            "rolling_pull_request.py",
            "orgs.py",
        ):
            shutil.copy(HERE / name, self.spec / "scripts" / name)

        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")

        self.first = self.commit("one", "dco.yml")
        # The pin check's two limits, as the fan-out reads them from here.
        self.settled = self.commit('STALE_DAYS: "30"\nSTALE_COMMITS: "75"\n', "hygiene.yml")
        self.head = self.commit("two", "dco.yml")

        # Cut where CI cuts it. The step resolves `TAG` to a revision and the
        # script reads the revision from that tag, so a harness whose spec holds
        # no tags drives a run CI never has — and used to pass anyway, because
        # the script fell back to `HEAD` and `HEAD` happened to be right here.
        self.git("tag", "-a", "-m", "v1.0.9", "v1.0.9")

        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name, body in (("gh", GH_STUB), ("git", GIT_STUB)):
            where = self.bin / name
            where.write_text(body, encoding="utf-8")
            where.chmod(0o755)

        self.fixture = self.root / "fixture"
        self.fixture.mkdir()
        (self.fixture / ".github" / "workflows").mkdir(parents=True)

        self.log = self.root / "gh.log"
        self.created = self.root / "created.log"
        self.pushes = self.root / "pushes.log"
        self.summary = self.root / "summary.md"
        self.bodies = self.root / "bodies.md"
        self.commits = self.root / "commits.log"
        self.refs = self.root / "refs.log"
        self.armed = self.root / "armed.log"
        for where in (
            self.log,
            self.created,
            self.pushes,
            self.summary,
            self.bodies,
            self.commits,
            self.refs,
            self.armed,
        ):
            where.touch()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.spec), *args], check=True, capture_output=True)

    def commit(self, said: str, workflow: str) -> str:
        where = self.spec / ".github" / "workflows" / workflow
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text(said, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", workflow)
        got = subprocess.run(
            ["git", "-C", str(self.spec), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return got.stdout.strip()

    def pinning(self, text: str):
        (self.fixture / ".github" / "workflows" / "ci.yml").write_text(text, encoding="utf-8")

    def run_step(self, named: str = "alpha", **extra) -> subprocess.CompletedProcess:
        where = shutil.which("git")
        env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "REAL_GIT": where,
            "GH_TOKEN": "t",
            "APP": "lemonfiber-release-train",
            "OWNER": "lemonfiber",
            "TAG": "v1.0.9",
            "COMMIT": self.head,
            "NAMED": named,
            "SPEC": str(self.spec),
            "GH_FIXTURE": str(self.fixture),
            "GH_LOG": str(self.log),
            "GH_CREATED": str(self.created),
            "GIT_PUSH_LOG": str(self.pushes),
            "GH_BODIES": str(self.bodies),
            "GH_COMMITS": str(self.commits),
            "GH_REFS": str(self.refs),
            "GH_ARMED": str(self.armed),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            **extra,
        }

        return subprocess.run(["bash", "-e", "-c", the_step()], capture_output=True, text=True, env=env)

    # --- what it does -----------------------------------------------------

    def test_a_stale_pin_gets_a_pull_request(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn("created alpha", self.created.read_text(encoding="utf-8"))
        self.assertIn("opened:  alpha", self.summary.read_text(encoding="utf-8"))

    def test_the_bump_is_armed_to_merge_itself_at_the_commit_it_made(self):
        # OPS-R48: nobody presses the button on a bump `pin-only` has already
        # held to spec's pins moving forward.
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        armed = self.armed.read_text(encoding="utf-8")
        self.assertIn("enablePullRequestAutoMerge", armed)
        self.assertIn('"head": "0123456789abcdef0123456789abcdef01234567"', armed)
        self.assertIn("merges itself", self.bodies.read_text(encoding="utf-8"))

    def test_a_repository_with_nothing_stale_arms_nothing(self):
        self.pinning(a_pin("dco.yml", self.head))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.armed.read_text(encoding="utf-8"), "")

    def test_the_bump_is_committed_through_the_api_and_never_pushed(self):
        # Every consumer's `main` takes signed commits only, and GitHub signs a
        # commit it makes for the app. A commit made here and pushed is one no
        # repository could merge, which is what the first rolling run did.
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.pushes.read_text(encoding="utf-8"), "")
        made = self.commits.read_text(encoding="utf-8")
        self.assertIn('"branchName": "ci/take-the-shared-workflows-staging"', made)
        self.assertIn('"repositoryNameWithOwner": "lemonfiber/alpha"', made)
        self.assertIn('"headline": "ci(workflows): take the shared workflows at v1.0.9"', made)
        self.assertIn('"path": ".github/workflows/ci.yml"', made)

    def test_the_kept_branch_is_moved_to_the_commit_never_reset_to_main(self):
        # The bump is made on a staging branch placed at `main`, and the kept
        # branch is then moved to it, forced: a pull request whose head briefly
        # held no commits of its own would be closed by GitHub (OPS-R85).
        self.pinning(a_pin("dco.yml", self.first))

        self.run_step(GH_REFS_EXIST="ci/take-the-shared-workflows")

        moves = self.refs.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(moves), 3, moves)
        self.assertIn("--method POST repos/lemonfiber/alpha/git/refs", moves[0])
        self.assertIn("ref=refs/heads/ci/take-the-shared-workflows-staging", moves[0])
        self.assertIn(
            "--method PATCH repos/lemonfiber/alpha/git/refs/heads/ci/take-the-shared-workflows ",
            moves[1] + " ",
        )
        self.assertIn("sha=0123456789abcdef0123456789abcdef01234567 -F force=true", moves[1])
        self.assertIn(
            "--method DELETE repos/lemonfiber/alpha/git/refs/heads/ci/take-the-shared-workflows-staging",
            moves[2],
        )

    def test_a_repository_with_nothing_stale_gets_nothing(self):
        # `hygiene.yml` has not moved since the pin, so there is nothing owed
        # and a pull request would be an empty one.
        self.pinning(a_pin("hygiene.yml", self.settled))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.created.read_text(encoding="utf-8"), "")
        self.assertIn("current: alpha", self.summary.read_text(encoding="utf-8"))

    def test_an_open_bump_is_moved_and_retitled_rather_than_opened_beside(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_OPEN="5 ci/take-the-shared-workflows\\n9 feature/other\\n")

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.created.read_text(encoding="utf-8"), "")
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("api --method PATCH repos/lemonfiber/alpha/pulls/5 --input -", log)
        self.assertIn('"title": "ci(workflows): take the shared workflows at v1.0.9"', log)
        self.assertNotIn("pr close", log)
        self.assertIn("moved:   alpha", self.summary.read_text(encoding="utf-8"))

    def test_the_bump_is_titled_and_ended_as_its_squash_commit_needs(self):
        # A conventional title, and a body ending with the citation and a
        # sign-off, so `squash-message` holds nothing against it (GOV-R62).
        self.pinning(a_pin("dco.yml", self.first))

        self.run_step()

        self.assertIn(
            '"title": "ci(workflows): take the shared workflows at v1.0.9"',
            self.log.read_text(encoding="utf-8"),
        )
        body = self.bodies.read_text(encoding="utf-8").rstrip()
        self.assertIn("\n\nSpec: OPS-R48, OPS-R85, OPS-R92\n\n", body)
        self.assertTrue(body.endswith(SIGN_OFF))

    def test_the_squash_github_writes_keeps_exactly_one_sign_off(self):
        # GitHub writes an auto-merged squash from the body wrapped to 72 columns,
        # then adds each trailer of the squashed commit the message does not hold
        # whole. A sign-off longer than that is split, and the commit's is added
        # as a second one, which is what landed on `main` before.
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step()

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        body = self.bodies.read_text(encoding="utf-8").rstrip()
        made = [json.loads(line) for line in self.commits.read_text(encoding="utf-8").splitlines() if line]
        message = made[0]["variables"]["input"]["message"]["body"]
        self.assertEqual(signed_off(body), [SIGN_OFF])
        self.assertEqual(signed_off(message), [SIGN_OFF])
        self.assertEqual(signed_off(squashed(body, message)), [SIGN_OFF])

    def test_only_the_app_s_own_pull_requests_from_this_repository_are_its(self):
        # A fork's pull request whose branch is named like the bump must not be
        # retitled, closed or have its runs cancelled: the listing keeps only
        # what the app opened from the repository's own branches.
        self.pinning(a_pin("dco.yml", self.first))

        self.run_step()

        log = self.log.read_text(encoding="utf-8")
        listed = log[log.index("pr list") :]
        self.assertIn("isCrossRepository", listed)
        self.assertIn("select(.isCrossRepository | not)", listed)
        self.assertIn('select(.author.login == "app/" + env.APP)', listed)

    def test_the_bumps_branch_holding_somebody_elses_pull_request_is_refused(self):
        # What is open on the branch was not opened by the app, so it is edited
        # nowhere and the repository is refused (OPS-R87).
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_OPEN="5 ci/take-the-shared-workflows\\n", GH_AUTHOR="mallory")

        self.assertEqual(ran.returncode, 1)
        self.assertNotIn("--method PATCH", self.log.read_text(encoding="utf-8"))
        self.assertIn("opened by mallory", ran.stdout)
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))

    def test_a_branch_not_at_the_commit_just_made_is_refused(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_OPEN="5 ci/take-the-shared-workflows\\n", GH_AT="f" * 40)

        self.assertEqual(ran.returncode, 1)
        self.assertNotIn("--method PATCH", self.log.read_text(encoding="utf-8"))
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))

    def test_a_bump_opened_per_number_is_closed_pointing_at_the_one_kept(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(
            GH_OPEN="3 ci/take-the-shared-workflows-at-v1.0.8\\n4 feature/x\\n",
            GH_RUNS=json.dumps(
                {
                    "workflow_runs": [
                        {
                            "id": 111,
                            "status": "in_progress",
                            "head_repository": {"full_name": "lemonfiber/alpha"},
                        },
                        {"id": 112, "status": "queued", "head_repository": {"full_name": "lemonfiber/alpha"}},
                        {
                            "id": 113,
                            "status": "completed",
                            "head_repository": {"full_name": "lemonfiber/alpha"},
                        },
                        {
                            "id": 114,
                            "status": "in_progress",
                            "head_repository": {"full_name": "outsider/alpha"},
                        },
                    ]
                }
            ),
        )

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("pr close 3 --repo lemonfiber/alpha --delete-branch --comment Replaced by #7", log)
        self.assertNotIn("pr close 4", log)
        self.assertIn(
            "api repos/lemonfiber/alpha/actions/runs?branch=ci/take-the-shared-workflows-at-v1.0.8", log
        )
        self.assertIn("run cancel 111 --repo lemonfiber/alpha", log)
        self.assertIn("run cancel 112 --repo lemonfiber/alpha", log)
        self.assertNotIn("run cancel 113", log)
        # A fork's pull request from a branch of the same name keeps its runs.
        self.assertNotIn("run cancel 114", log)
        self.assertIn("closed alpha#3", ran.stdout)

    def test_a_current_repository_closes_the_bump_it_no_longer_needs(self):
        # `main` took every pin some other way, so the open bump proposes
        # nothing, and a per-number one is closed saying so.
        self.pinning(a_pin("hygiene.yml", self.settled))

        ran = self.run_step(
            GH_OPEN="5 ci/take-the-shared-workflows\\n3 ci/take-the-shared-workflows-at-v1.0.8\\n"
        )

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        log = self.log.read_text(encoding="utf-8")
        self.assertIn("pr close 5 --repo lemonfiber/alpha --delete-branch", log)
        self.assertIn(
            "pr close 3 --repo lemonfiber/alpha --delete-branch --comment `main` already holds", log
        )
        self.assertEqual(self.pushes.read_text(encoding="utf-8"), "")
        self.assertIn("current: alpha", self.summary.read_text(encoding="utf-8"))

    # --- what it refuses --------------------------------------------------

    def test_a_repository_that_could_not_be_cloned_fails_the_run(self):
        # Not silently skipped. A repository nobody could ask about is not a
        # repository that is current.
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_CLONE_FAILS="alpha")

        self.assertEqual(ran.returncode, 1)
        self.assertIn("could not be cloned", ran.stdout)
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))
        self.assertIn("no bump was opened in: alpha", ran.stdout)

    def test_a_bump_that_could_not_be_committed_fails_the_run(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_COMMIT_FAILS="1")

        self.assertEqual(ran.returncode, 1)
        self.assertIn("would not take the bump: the commit was not made", ran.stdout)
        self.assertEqual(self.created.read_text(encoding="utf-8"), "")
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))

    def test_open_pull_requests_that_could_not_be_listed_fail_the_run(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_LIST_FAILS="1")

        self.assertEqual(ran.returncode, 1)
        self.assertIn("open pull requests could not be listed", ran.stdout)
        self.assertEqual(self.pushes.read_text(encoding="utf-8"), "")

    def test_a_bump_that_would_not_take_its_new_title_fails_the_run(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_OPEN="5 ci/take-the-shared-workflows\\n", GH_EDIT_FAILS="1")

        self.assertEqual(ran.returncode, 1)
        self.assertIn("would not take the pull request", ran.stdout)
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))

    def test_a_pull_request_that_would_not_open_fails_the_run(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(GH_CREATE_FAILS="alpha")

        self.assertEqual(ran.returncode, 1)
        self.assertIn("would not take the pull request", ran.stdout)
        self.assertIn("refused: alpha", self.summary.read_text(encoding="utf-8"))

    # --- the claim the loop makes about itself ----------------------------

    def test_one_repository_failing_does_not_cost_the_others_their_bump(self):
        # The step says so in its own comment, and this is the only thing that
        # holds it to it. A command that ends the step, or a `break`, would
        # leave the rest of the organisation red for a reason of somebody
        # else's — which is the state the fan-out exists to end.
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(named="alpha\nbeta\ngamma", GH_CLONE_FAILS="alpha")

        self.assertEqual(ran.returncode, 1)

        created = self.created.read_text(encoding="utf-8")
        self.assertIn("created beta", created)
        self.assertIn("created gamma", created)

        said = self.summary.read_text(encoding="utf-8")
        self.assertIn("opened:  beta gamma", said)
        self.assertIn("refused: alpha", said)
        self.assertIn("not cleared away: none", said)

    def test_what_is_not_cleared_away_costs_no_bump_and_fails_the_run(self):
        # Closing a replaced pull request, and reading the runs to cancel, each of
        # them where a bump is opened and where `main` holds every pin already.
        old = "3 ci/take-the-shared-workflows-at-v1.0.8\\n"
        for pin, open_now, done in (
            (a_pin("dco.yml", self.first), old, "opened"),
            (a_pin("hygiene.yml", self.settled), "5 ci/take-the-shared-workflows\\n", "current"),
        ):
            for fails, why in (
                ("GH_RUNS_FAIL", "the runs of ci/"),
                ("GH_CLOSE_FAILS", "could not be closed"),
            ):
                with self.subTest(done=done, fails=fails):
                    self.pinning(pin)
                    self.summary.write_text("", encoding="utf-8")
                    ran = self.run_step(named="alpha\nbeta\ngamma", GH_OPEN=open_now, **{fails: "alpha beta"})

                    self.assertEqual(ran.returncode, 1, ran.stdout + ran.stderr)
                    said = self.summary.read_text(encoding="utf-8")
                    self.assertRegex(said, rf"- {done}: +alpha beta gamma\n")
                    self.assertIn("- refused: none", said)
                    self.assertIn("- not cleared away: alpha beta\n", said)
                    self.assertIn(why, ran.stdout)
                    self.assertIn("::error::something failed in: alpha beta.", ran.stdout)
                    self.assertNotIn("no bump was opened in", ran.stdout)

    def test_every_repository_something_failed_in_is_named_once_at_the_end(self):
        self.pinning(a_pin("dco.yml", self.first))

        ran = self.run_step(
            named="alpha\nbeta\ngamma\ndelta",
            GH_OPEN="3 ci/take-the-shared-workflows-at-v1.0.8\\n",
            GH_CLONE_FAILS="gamma",
            GH_CREATE_FAILS="alpha",
            GH_RUNS_FAIL="alpha beta",
        )

        self.assertEqual(ran.returncode, 1)
        self.assertIn("::error::no bump was opened in: alpha gamma.", ran.stdout)
        self.assertIn("::error::something failed in: alpha beta gamma.", ran.stdout)
        self.assertIn("created delta", self.created.read_text(encoding="utf-8"))


class WhoItCanReach(unittest.TestCase):
    """The step that decides which repositories the write token is minted for."""

    MAP = '[[repo]]\nname = "spec"\n\n[[repo]]\nname = "alpha"\n\n[[repo]]\nname = "unmade"\n\n[[repo]]\nname = "beta"\n'

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

        self.spec = self.root / "spec"
        (self.spec / "scripts").mkdir(parents=True)
        for name in (
            "fan_out_pins.py",
            "workflow_pins.py",
            "pin_window.py",
            "signed_pin_commit.py",
            "paths.py",
            "orgs.py",
        ):
            shutil.copy(HERE / name, self.spec / "scripts" / name)
        (self.spec / "30-repos").mkdir()
        (self.spec / "30-repos" / "repos.toml").write_text(self.MAP, encoding="utf-8")

        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.bin / "gh").write_text(GH_STUB, encoding="utf-8")
        (self.bin / "gh").chmod(0o755)

        self.log = self.root / "gh.log"
        self.output = self.root / "output"
        self.summary = self.root / "summary.md"
        for where in (self.log, self.output, self.summary):
            where.touch()

    def run_step(self, **extra) -> subprocess.CompletedProcess:
        env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "GH_TOKEN": "t",
            "GH_LOG": str(self.log),
            "RUNNER_TEMP": str(self.root),
            "GITHUB_OUTPUT": str(self.output),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "ORG": "lemonfiber",
            **extra,
        }

        return subprocess.run(
            ["bash", "-e", "-c", the_step(REACH)],
            capture_output=True,
            text=True,
            env=env,
            cwd=self.spec,
        )

    def test_a_repository_not_in_the_installation_is_skipped_and_named(self):
        ran = self.run_step(GH_INSTALLED="alpha\nbeta\nspec\n")

        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn("::warning::unmade is on the map and not in the app's installation", ran.stdout)
        self.assertIn("- unmade\n", self.summary.read_text(encoding="utf-8"))

        written = self.output.read_text(encoding="utf-8")
        self.assertIn(f"{fan_out_pins.REACHABLE}<<", written)
        self.assertIn("\nalpha\nbeta\n", written)
        self.assertNotIn("unmade", written)

    def test_it_asks_the_installation_and_reads_every_page(self):
        self.run_step(GH_INSTALLED="alpha\n")

        asked = self.log.read_text(encoding="utf-8")
        self.assertIn("/installation/repositories", asked)
        self.assertIn("--paginate", asked)

    def test_a_listing_that_fails_stops_the_run_before_any_mint(self):
        # Not read as an installation holding nothing. Under `pipefail` a failed
        # producer is easy to lose; the listing is captured and its exit tested.
        ran = self.run_step(GH_API_FAILS="1")

        self.assertNotEqual(ran.returncode, 0)
        self.assertIn("could not be listed", ran.stdout)
        # Stopped at the listing, not carried on to report an empty one.
        self.assertNotIn("listed no repositories", ran.stdout)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "")

    def test_an_installation_holding_none_of_the_map_fails_the_run(self):
        ran = self.run_step(GH_INSTALLED="somebody-elses\n")

        self.assertNotEqual(ran.returncode, 0)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "")


class TheStepIsTheOneThatRuns(unittest.TestCase):
    """Read from the committed YAML, so this cannot drift from CI."""

    def test_the_step_is_found_by_name_in_the_workflow(self):
        self.assertIn("scripts/rolling_pull_request.py", the_step())

    def test_the_workflow_declares_the_environment_the_step_reads(self):
        # A variable the step reads and the workflow does not pass is an empty
        # string under `set -u`… except that the step sets `-u` and would fail
        # loudly. This catches the rename before the tag does.
        described = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        step = next(one for one in described["jobs"][JOB]["steps"] if one.get("name") == STEP)

        for named in ("GH_TOKEN", "APP", "OWNER", "TAG", "COMMIT", "NAMED", "SPEC"):
            self.assertIn(named, step["env"])

    def test_the_token_asks_for_permission_to_write_a_workflow_file(self):
        # Every change this workflow makes is to a file under
        # `.github/workflows/`, and GitHub refuses that push from an app without
        # `workflows`, whatever else the token may do. Asked for by name so a
        # token that cannot do it fails at the mint — on 2026-09-22 one that was
        # not asked got as far as twelve rejected pushes, reported as twelve
        # repositories refusing a branch.
        minted = next(one for one in the_mints() if one.get("id") == WRITER)

        for asked in ("contents", "pull-requests", "workflows", "actions"):
            self.assertEqual(minted["with"][f"permission-{asked}"], "write")

    def test_the_write_token_is_minted_for_the_reachable_list_and_no_other(self):
        # The name is the script's constant, so the output it writes and the
        # output read here cannot be spelled two ways.
        minted = next(one for one in the_mints() if one.get("id") == WRITER)
        reached = a_step(REACH)

        self.assertEqual(
            minted["with"]["repositories"],
            f"${{{{ steps.{reached['id']}.outputs.{fan_out_pins.REACHABLE} }}}}",
        )

    def test_the_listing_token_reads_metadata_and_nothing_else(self):
        # It is the one token here scoped to the whole installation, which is
        # only tolerable because it can do nothing but read the list.
        listing = next(one for one in the_mints() if one.get("id") != WRITER)
        asked = {key: value for key, value in listing["with"].items() if key.startswith("permission-")}

        self.assertEqual(asked, {"permission-metadata": "read"})
        self.assertNotIn("repositories", listing["with"])
        self.assertEqual(
            a_step(REACH)["env"]["GH_TOKEN"],
            f"${{{{ steps.{listing['id']}.outputs.token }}}}",
        )

    def test_the_job_mints_two_tokens_and_no_third(self):
        # A third would be a token this file's two tests above say nothing about.
        self.assertEqual(len(the_mints()), 2)


#: Stands in for `gh` in the settle step: prints GH_TAGS, the refs the tag listing
#: answers, one per line, unless GH_TAGS_FAIL is set.
TAGS_STUB = """#!/bin/sh
set -eu
[ -z "${GH_TAGS_FAIL:-}" ] || exit 1
printf '%b' "${GH_TAGS:-}"
"""


class TheWait(unittest.TestCase):
    """A tag cut while another waits takes the bump from it (OPS-R48)."""

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        gh = self.bin / "gh"
        gh.write_text(TAGS_STUB, encoding="utf-8")
        gh.chmod(0o755)
        self.output = self.root / "output"
        self.output.touch()
        self.described = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))

    def settle(self, tag: str, **extra) -> subprocess.CompletedProcess:
        step = self.described["jobs"]["settle"]["steps"][0]
        env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "GITHUB_OUTPUT": str(self.output),
            "REPO": "lemonfiber/spec",
            "TAG": tag,
            **extra,
        }
        return subprocess.run(["bash", "-e", "-c", step["run"]], capture_output=True, text=True, env=env)

    def test_the_newest_number_goes_on(self):
        ran = self.settle("v1.0.10", GH_TAGS="refs/tags/v1.0.9\nrefs/tags/v1.0.10\nrefs/tags/v1.0.1\n")
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "newest=true\n")

    def test_a_number_cut_during_the_wait_takes_the_bump(self):
        ran = self.settle("v1.0.9", GH_TAGS="refs/tags/v1.0.9\nrefs/tags/v1.0.10\n")
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "newest=false\n")
        self.assertIn("v1.0.10 was cut while v1.0.9 waited", ran.stdout)

    def test_tags_that_cannot_be_listed_fail_the_wait(self):
        ran = self.settle("v1.0.9", GH_TAGS_FAIL="1")
        self.assertNotEqual(ran.returncode, 0)
        self.assertIn("could not be listed", ran.stdout)
        self.assertEqual(self.output.read_text(encoding="utf-8"), "")

    def test_the_wait_is_in_the_environment_and_only_where_asked(self):
        settle = self.described["jobs"]["settle"]
        self.assertEqual(settle["environment"], "fan-out")
        self.assertEqual(settle["if"], "inputs.settle")

    def test_the_fan_out_goes_on_unasked_or_for_the_newest_and_one_at_a_time(self):
        job = self.described["jobs"][JOB]
        self.assertEqual(job["needs"], "settle")
        self.assertIn("needs.settle.result == 'skipped'", job["if"])
        self.assertIn("needs.settle.outputs.newest == 'true'", job["if"])
        self.assertEqual(
            job["concurrency"], {"group": "fan-out-pins-${{ matrix.org }}", "cancel-in-progress": False}
        )

    def test_each_organisation_is_fanned_out_with_a_token_for_its_own_installation(self):
        job = self.described["jobs"][JOB]
        self.assertEqual(job["strategy"]["matrix"]["org"], ["lemonfiber", "lemonfiber-plugins"])
        self.assertIs(job["strategy"]["fail-fast"], False)
        minted = [
            one for one in job["steps"] if one.get("uses", "").startswith("actions/create-github-app-token@")
        ]
        self.assertEqual([one["with"]["owner"] for one in minted], ["${{ matrix.org }}"] * len(minted))
        self.assertEqual(a_step(REACH)["env"]["ORG"], "${{ matrix.org }}")
        self.assertIn('--org "$ORG"', a_step(REACH)["run"])
        self.assertNotIn("concurrency", self.described)

    def test_a_tag_the_train_cuts_settles_and_only_its_numbering_queues(self):
        published = yaml.safe_load((WORKFLOW.parent / "publish-pin-tag.yml").read_text(encoding="utf-8"))
        self.assertIs(published["jobs"]["fan-out"]["with"]["settle"], True)
        self.assertNotIn("concurrency", published)
        self.assertEqual(
            published["jobs"]["publish-pin-tag"]["concurrency"],
            {"group": "publish-pin-tag", "cancel-in-progress": False},
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
