# Project workflow

**Status:** Accepted

Branching, labels, milestones, and issue automation — the mechanics that make the
repos navigable and the same across all of them.

---

## Branching model — trunk-based

One long-lived branch, `main`, protected. Everything else is a short-lived branch
that merges via PR and disappears.

```mermaid
flowchart LR
    b["type/short-description"] -->|PR| main[main · protected]
    main -->|tag vX.Y.Z| rel[release]
```

| Rule | |
|------|--|
| `main` is protected | PR required, signed commits required, strict checks (incl. SonarCloud), linear history, conversation-resolution |
| No direct pushes to `main` | Except the admin override, recorded ([overrides](../50-governance/overrides.md)) |
| Branch names | `type/short-description` — `feat/health-gate`, `fix/vpn-port`, `docs/forms` |
| Branch lifetime | Short. Long-lived feature branches drift; break the work down instead |
| No `develop` branch | Trunk-based; releases are tags off `main`. The one exception: a `release/<version>` branch carrying a hotfix to an already-released version ([staging.md](staging.md), OPS-R33) |
| History | Signed commits, `Spec:` trailer ([governance](../50-governance/)) |

Types mirror the conventional-commit prefixes so branch, commit, and changelog
agree: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`.

## The canonical label set

The **same labels on every repo**, applied by script (not by hand, so they can't
drift). Colour-coded by kind.

| Label | Kind | Meaning |
|-------|------|---------|
| `bug` | type | Behaviour contradicts the spec |
| `enhancement` | type | New or improved behaviour |
| `documentation` | type | Docs only |
| `question` | type | A question, not yet actionable |
| `spec-change` | type | Requires or is a spec change first |
| `needs-spec` | triage | Accepted, but a spec change must land before implementation |
| `needs-triage` | triage | A new issue awaiting maintainer triage |
| `awaiting-maintainer` | triage | Green PR with no review — a maintainer needs to act |
| `dependencies` | type | Dependency update (Dependabot) |
| `major` | type | A major version bump — arrives on its own, never grouped |
| `security` | type | Security-relevant |
| `breaking-change` | flag | Changes a public contract; needs a major bump |
| `good first issue` | help | Small, well-scoped, newcomer-friendly |
| `help wanted` | help | Maintainers would welcome a contributor |
| `blocked` | status | Waiting on something else |
| `goals-change` | flag | Alters a staged or released version's locked goals; the `goals-change` check refuses such a change without it (OPS-R31) |
| `scope:next` | triage | Out of the current staged version's scope; routed to the next ([staging.md](staging.md), OPS-R42) |
| `wontfix` | resolution | Considered and declined |
| `duplicate` | resolution | Already tracked elsewhere |
| `brand` | area | Design system |
| `governance` | area | The rules of change |
| `adapters` | area | The code that talks to the outside world |
| `core` | area | The logic that renders nothing |
| `cli` | area | The command-line surface |
| `manifest` | area | The stack manifest — schema and validation |
| `stack` | area | The media stack the tool operates |
| `ci` | area | Pipelines, workflows, and release engineering |

Two labels are project-specific and load-bearing: **`spec-change`** and
**`needs-spec`** encode the canonical-spec workflow — an issue tagged `needs-spec`
cannot be implemented until its spec PR merges.

## Milestones

Milestones mirror the versions on the train, one per version, created by
automation: a pull request citing a version's locked goal is assigned that
version's milestone (`goal-automations.yml`). The roadmap's `M` milestones are
what each version serves, and the manifest names which.

## Issue automation

| Automation | What it does | Where |
|------------|--------------|-------|
| **Templates** | Route by the "does it behave as specced?" question | `.github` (inherited) |
| **spec-check** | Non-conforming PRs closed with guidance | reusable, in `spec` |
| **Dependabot** | Groups dependency updates; `spec-check` supplies its `GOV-R12` citation | `.github/dependabot.yml`, per repo |
| **Stale** | Marks inactive issues/PRs stale, then closes, with a grace period | one scheduled sweep in `spec`, over every repository |
| **DCO check** | Verifies the sign-off on every commit | reusable, in `spec` |
| **Squash message** | Holds the PR title and body to what the squash commit on `main` needs: a conventional subject, the `Spec:` line and each author's sign-off | reusable, in `spec` |
| **Commit-lint** | Enforces conventional-commit subjects for a clean changelog | reusable, in `spec` |
| **Auto-labeler** | Labels PRs by changed path | reusable, in `spec` |
| **Label sync** | Upserts the canonical label set into every repo | one scheduled sweep in `spec`, over every repository |
| **Triage** | Labels new issues `needs-triage` and assigns the covering maintainer | per repo → reusable |
| **Discord notify** | Maintainer notices: a stalled train, a pin fan-out that went wrong | reusable, in `spec` |
| **herald** | Release, build-log, new-issue and awaiting-maintainer posts | one scheduled poll in `lemonfiber/.github`, over every repository |

Release announcements, public build logging, and the maintainer action queue are
specified in [notifications.md](notifications.md).

The stale policy is deliberately gentle — a long grace period and an easy reopen —
because an aggressive stale bot on a young project closes real issues and reads as
hostile.

## Local checks before you push

A contributor should learn a PR is malformed at commit time, not after a CI
round-trip. Each repo ships a **pre-commit hook** (via the `lefthook` config
already present) that runs only the fast checks CI would otherwise block on:
formatting, DCO sign-off, the conventional-commit subject, the presence of a
`Spec:` citation, and typo/markdown lint. It deliberately does **not** re-run the
slow gates — the full test suite, the clippy matrix, coverage — which belong in
CI; duplicating them locally makes the hook slow enough that people disable it.
The hook is a courtesy that catches the preventable, not a second CI.

## Feature requests are spec changes

Restating the routing rule ([issue-routing](../50-governance/issue-routing.md))
because it shapes the workflow: a feature request is filed against `spec`, not an
implementation repo. It becomes a requirement first, then work.

## Who is working on what

**Opening a pull request is how work is claimed**, a draft one included, and its
`Spec:` lines say what it claims (`OPS-R77`). There is no other register: the
report of [where every version stands](staging.md#where-every-version-stands)
reads every open pull request in every repository a version is satisfied in and
shows each goal one cites as claimed, naming the pull request. Before starting a
goal, read it there; if it is claimed, coordinate with whoever holds that pull
request instead of opening a second one. A claim ends when its pull request
merges or closes.

## Requirements

| ID | Requirement |
|----|-------------|
| **OPS-R10** | The project MUST use a trunk-based model: one protected `main`, short-lived branches, PR-only merges. The sole exception is a `release/<version>` branch carrying a hotfix to an already-released version ([staging.md](staging.md), OPS-R33). |
| **OPS-R11** | Branch and commit types MUST share the conventional-commit vocabulary. |
| **OPS-R12** | The same canonical label set MUST exist on every repo, applied by automation rather than by hand. |
| **OPS-R13** | `spec-change` and `needs-spec` labels MUST exist and MUST reflect the canonical-spec workflow. |
| **OPS-R14** | Milestones MUST mirror the versions on the train, one per version, created by automation. |
| **OPS-R15** | A stale policy MUST have a generous grace period and an easy reopen path. |
| **OPS-R84** | The stale policy and the canonical label set MUST be applied to every repository from one scheduled workflow in the specification, not by a schedule in each repository. |
| **OPS-R21** | PR commit subjects MUST follow the conventional-commit format, enforced by a commit-lint check. |
| **OPS-R22** | PRs MUST be auto-labelled by changed path. |
| **OPS-R51** | Each repo MUST ship a pre-commit hook that runs the fast CI-blocking checks locally — formatting, DCO sign-off, conventional-commit subject, a `Spec:` citation, and typo/markdown lint — and MUST NOT duplicate the slow gates (tests, clippy, coverage). |
| **OPS-R77** | Work on a requirement MUST be claimed by opening a pull request, a draft one allowed, whose body or commits cite it in a `Spec:` line, and the report from `OPS-R76` MUST show every goal an open pull request cites as claimed, naming the pull request. A goal that report shows claimed MUST NOT be started in a second pull request without the claimant agreeing. |

## Related

- [releasing.md](releasing.md) — tags off `main`
- [staging.md](staging.md) — the release train and the OPS-R33 branch exception
- [50-governance/](../50-governance/) — the PR gate and issue routing
- [00-overview/roadmap.md](../00-overview/roadmap.md) — the milestones
