# Notifications & maintainer automation

**Status:** Accepted

How the project talks to two audiences without anyone doing it by hand: the
**public** (releases and build activity, in the community server) and the
**maintainers** (the queue of things that need a human decision).

Everything here posts through Discord **incoming webhooks** — no bot to host.
Releases, the build log and the pull requests awaiting a maintainer are announced
by [herald](https://github.com/nightworksio/herald), NightWorksIO's announcer,
from one config: `herald/herald.toml` in `lemonfiber/.github`, which that
repository's `herald` workflow polls every thirty minutes. Where that
repository's variable `HERALD_HOST` is `worker`, the workflow starts nothing and
a Cloudflare Worker deployed from the same config, by its `herald-worker`
workflow, polls on the same minutes instead, and answers at
`herald.lemonfiber.app`. Every other maintainer notice — a
stalled train, a pin fan-out that went wrong, a version staged or releasable —
is an event the shared workflow that finds it sends herald: the reusable
`herald-notice.yml` dispatches that repository's `herald-event` workflow with
the event, and herald announces it from the same config. No workflow posts to
a webhook itself. Every integration is **dormant
until the secrets it reads exist**, so a fork or a fresh clone never fails for
lacking one.

---

## The three channels

| Channel | Audience | Posts | Secret |
|---------|----------|-------|--------|
| `#releases` | public | A version the train released: one post naming every repository tagged with it, with the core's notes | `DISCORD_ANNOUNCE_WEBHOOK` |
| `#build-log` | public | The runs the build log's scope takes ([below](#what-the-build-log-carries)), and each version of an image the organisation publishes | `DISCORD_BUILD_WEBHOOK` |
| `#awaiting-maintainer-action` | maintainers (private) | Items needing a decision: triage, review, main-branch breakage, and each code scanning, Dependabot or secret scanning alert raised or reopened in a repository | `DISCORD_MAINTAINERS_WEBHOOK` |

Release pings an **opt-in role** rather than `@everyone`: the role's id is
written in `herald/herald.toml`, and the announcement mentions it and nobody
else. People who want release notifications self-assign the role.

A version is one post, not one per repository. The train tags its services and
plugins before the core (`OPS-R86`), so herald gathers every repository's
release of one version and posts them together when the core's Release is
published, or after two days where it never is; a repository that tags the
version after the post is edited into it. A tag of the core waits up to a day
for its Release, which cargo-dist publishes once its build finishes, so the post
carries the Release's notes. A pre-release (`OPS-R61`) is told by its version
alone and goes to the maintainer channel instead (`OPS-R63`).

`#releases` is a **Forum** channel, so each release is its own thread — the
announcement opens it (role ping and link on that first post), and a long
changelog continues as replies inside the same thread rather than flooding the
channel. That also makes each release a place to discuss it. `#build-log` and
`#awaiting-maintainer-action` stay plain text channels and post normally.

## The public address

The channels above are how the project talks outward. The way *in* is a single
address — <https://discord.nightworks.io> — a redirect NightWorks controls, and
the only form any published link takes.

An invite code is not a stable identifier. It can expire, be revoked, or be
regenerated, and when it is, every link carrying it dies at once: in READMEs, in
forks, in release notes already published, in repository metadata nobody thinks
to re-check. The code itself is fine. Publishing it is what makes it fragile.

The redirect moves that fragility somewhere it can be repaired. The invite code
then exists in exactly one place — whatever the redirect resolves to — and
replacing it is one edit rather than a sweep of every repository. This has
already failed once here: five repositories carried a `homepageUrl` pointing at a
superseded invite long after the documented link had moved on, because metadata
is not where anyone looks when they update a link.

A link checker cannot catch this. Discord answers *any* invite path with 200,
including codes that never existed, so a dead invite is indistinguishable from a
live one over HTTP. The check is therefore on the text rather than the response:
the shared `hygiene` workflow refuses a tracked file containing an invite code.

## What the build log carries

`#build-log` is the public record of what the branches and releases did, and of
every pull request that went red. A pull request's green run is not in it: that
answer is already on the pull request, and pull requests are pushed far more
often than `main` moves, so posting them buries the runs a reader comes to the
channel for. A run cancelled
because a newer push replaced it is not a failure and is not posted either.

Which runs it carries is one setting, `scope` in `herald/build-log.toml` of
`lemonfiber/.github`, and `quiet` where the file does not set it:

| `scope` | Runs for a push to `main`, a tag, a release, a schedule or a dispatch | Pull request runs that failed, timed out or could not start |
|---------|-----------------------------------------------------------------------|--------------------------------------------------------------|
| `quiet` | every one, except those of a workflow `leave_out` names | every one, except those of a workflow `leave_out` names |
| `every-run` | every one | every one |
| `failures-and-releases` | those that failed, timed out or could not start, and every finished run of a workflow `releases` names | every one |

`leave_out` names `codeql`, `stale`, `scorecard` and `sonar`, and `releases`
names `release`, where the file names none.

herald reads the runs of every repository `30-repos/repos.toml` lists on each
poll, and posts a run by what started it and how it ended: one poll's runner
answers for every run of the organisation, and no run starts a runner of its own
to be posted. An image's version is posted by its version tag; the moving tags
`latest`, `main-<commit>` (`OPS-R90`) and `sha256-…` are never posted.

## Secrets, safety, and forks

The webhook URLs are org-level secrets (`--visibility all`). Two rules keep them
safe, both checkable:

1. **No secret reaches fork-PR code.** Notifiers trigger on `workflow_run`, on
   base-repo events (`issues`, `pull_request_review`, `push`, release) or on a
   schedule — never on `pull_request` from a fork, where a contributor's code
   could read the secret.
2. **No injection.** Every dynamic value (issue title, branch, commit message)
   is passed through `env:` into `jq --arg`, or read by herald from the forge's
   API, never interpolated into a shell line.

They live in one place to audit: the `herald`, `herald-event` and
`herald-worker` workflows with the config they read in `lemonfiber/.github`. A
shared workflow holds no webhook. It starts `herald-event` with a token of the
notice App, which is installed on `lemonfiber/.github` alone and holds Actions:
write alone; `herald-notice` mints it for that repository only, and only for a
run of the default branch that a pull request did not start. herald keeps
herald reads the organisation's repositories as the GitHub App
`lemonfiber-herald`, which holds read permissions alone and is installed on
every repository; its private key is `lemonfiber/.github`'s secret
`HERALD_APP_KEY`, and herald keeps each installation token it mints sealed in
its store for the hour the token is good. herald keeps
what it has posted on that repository's `herald-state` branch, or in the
Worker's D1 database where it runs there, each record sealed with
`HERALD_STORE_KEY`, so a record nobody sealed with it reads as corrupt rather
than as something already posted. The Worker is deployed only once its
Cloudflare secrets and database exist.

## The maintainer queue

Two labels encode "a maintainer needs to act", applied by automation so the queue
is a saved search, not a memory game:

| Label | Applied when | Removed when |
|-------|-------------|--------------|
| `needs-triage` | An issue is opened or reopened | A maintainer triages it (by hand) |
| `awaiting-maintainer` | Every check the branch requires has passed on the PR and no approving review has landed | The PR is reviewed, or the PR closes |

`awaiting-maintainer` skips PRs opened **by a maintainer** — a maintainer's own PR
is not awaiting one — and a head a maintainer pushed, which a maintainer is
already acting on. Only someone with write access can push a branch to the
repository, so a completed run on such a branch, started by a person rather than
a bot, is skipped by a job-level `if:` before a runner is assigned, and so is a
run that did not succeed, which cannot complete the required set. Runs from a
fork and runs a bot started are evaluated in full. As non-maintainers begin contributing, their green PRs surface
automatically. The live queue is
`is:open label:needs-triage,awaiting-maintainer`.

"Passes CI" is not a workflow called `ci`. In lemonfiber that workflow supplies
eleven of the nineteen checks `main` requires; `check` and `deny` come from
`build`, the CodeQL analyses and the open-alert gate from `codeql`, `sonar` and
`gate / gate` from `sonar`, and `release-workflow` from its own file. A flag raised on one
workflow's conclusion is raised while the compile is still running, and the
maintainer channel is told a pull request is ready that is not. So the flag is
raised on the required set and on nothing narrower, and it waits for every
workflow that supplies a member of that set — otherwise whichever finishes last
finds nobody asking.

A closed pull request is not awaiting a maintainer, and neither is a merged one.
Because the queue is scoped to `is:open`, a flag left behind does not distort the
queue itself — it survives on the closed PR permanently instead, so any
label-filtered history reads as though that work shipped unreviewed, and
reopening restores a flag that no longer describes the PR's state. The label
therefore clears on closure as well as on review, merged or not.

The label is the decision and the post follows it. herald watches the open pull
requests carrying `awaiting-maintainer` and posts each to
`#awaiting-maintainer-action` at the first poll that finds it flagged, and again
once it has waited a day and three days with nobody acting on it. The same
channel takes herald's other private posts: an issue newly opened in any
repository `30-repos/repos.toml` lists, a pre-release, a milestone of the
core closed, the train's release view turning ready (read once a day at 09:00
Europe/Amsterdam over the open `v*` milestones), and a new version of an upstream
image a service builds on (`caddy`, `linuxserver/sonarr`) or of an SDK on its
registry (npm, Packagist, PyPI and crates.io, each waiting for its first
version).

The shared workflows' notices reach the same channel as herald events of
three kinds `herald/herald.toml` declares for the app `spec`:

| Kind | Sent by | Says |
|------|---------|------|
| `notice` | `train-stalled`, `required-checks`, `publish-pin-tag`, `fan-out-pins`, `gitleaks-history` | what stopped or went wrong, with the run that found it |
| `version-stage` | `stage-version`, `state` | a version staged with its goals locked, or releasable |
| `goals-change` | `goals-change` | a merged pull request that moved a staged or released version's goals, one line per version |

Each event carries an id, the same for the same notice, so herald posts it
once however often it is sent. A merged `goals-change` pull request is told
from a dispatch of `goals-change` on `main` for it, since a pull request's own
run tells nobody.

## Assignment

Assignment reads the [maintainers registry](maintainers.md) — no second source:

- **Issues** are assigned, on open, to the maintainer(s) whose scope covers the
  repo, read from the generated `.github/CODEOWNERS` (itself generated from
  `maintainers.toml`).
- **PRs** already request review from the owning maintainer by changed path, via
  CODEOWNERS — GitHub-native, no workflow.

So maintainership is edited in exactly one place ([maintainers.toml](maintainers.toml)),
and both review-routing and issue-assignment follow it.

## Requirements

| ID | Requirement |
|----|-------------|
| **OPS-R23** | A published release MUST announce to the public announcement channel, mentioning the opt-in role and never `@everyone`. The releases of one train version MUST be announced as one post. |
| **OPS-R24** | The build log's scope MUST be one setting of the announcer's config, `quiet` where it is not set. A workflow run for a push to a protected branch, a tag, a release, a schedule or a manual dispatch MUST post its completion status to the public build-log channel: under `every-run` each one; under `quiet` each one but those of the workflows the setting leaves out; under `failures-and-releases` each one that failed, timed out or could not start, and each finished run of a workflow the setting names as a release. So MUST a pull request's run that failed, timed out or could not start, except under `quiet` one of a workflow left out. A pull request's run that succeeded, was cancelled or was skipped MUST NOT be posted. A run MUST post by the announcer's next poll, which runs every thirty minutes, and MUST NOT start a runner of its own to be posted. |
| **OPS-R25** | A newly opened issue MUST be labelled `needs-triage` and assigned the covering maintainer from the generated CODEOWNERS. |
| **OPS-R26** | A PR on which *every* status check the base branch requires has concluded successfully, without an approving review, MUST be labelled `awaiting-maintainer`, unless its author is a maintainer or a maintainer pushed its head; the label MUST be removed once the PR is reviewed or closed. The flag MUST NOT be raised while a required check is pending or failing, nor before every workflow that supplies one has run. |
| **OPS-R27** | Items needing maintainer action MUST post to the private maintainer channel when its webhook is configured, and only through the announcer: a shared workflow MUST send its notice to herald as an event, and MUST NOT post to a webhook itself. A pull request flagged under `OPS-R26` MUST post there at the first poll that finds it flagged, and again once it has waited a day and three days with nobody acting on it. |
| **OPS-R28** | Every Discord integration MUST be gated on the presence of the secrets it reads, MUST NOT run in fork-PR context with a secret available, and MUST NOT interpolate event-derived text into a shell line. |
| **OPS-R53** | A notification body over Discord's embed limit MUST be split at block or line boundaries rather than truncated, a single line longer than the limit at a word; where the channel is a Forum, the overflow MUST post as replies within one thread and the role ping MUST ride only the opening message. |
| **OPS-R56** | Every published reference to the community server — documentation, repository metadata, site data, and issue-template contact links — MUST address it as `https://discord.nightworks.io`, and MUST NOT publish an invite code. CI MUST reject a tracked file containing one. |

## Related

- [maintainers.md](maintainers.md) — the registry these read from
- [project-workflow.md](project-workflow.md) — the canonical label set and branching model
- [releasing.md](releasing.md) — where the release announcement is triggered
- [50-governance/cross-repo-ci.md](../50-governance/cross-repo-ci.md) — the reusable-workflow model
- [40-quality/security.md](../40-quality/security.md) — the no-secret-in-fork-PR rule
