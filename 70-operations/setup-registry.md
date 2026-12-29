# Setup registry

**Status:** Accepted

Every one-time manual step to operate the org, in one place. Most of the project
runs from committed config; a handful of things **can't** be scaffolded because
they need a secret, an app install, or a UI toggle. Those are all here.

If you're standing the org up (or handing it over), this is the checklist.

---

## Why a registry

These steps are otherwise scattered across [tooling](../40-quality/tooling.md),
[releasing](releasing.md), and [ci-cd](../40-quality/ci-cd.md) as footnotes. A
maintainer shouldn't have to reconstruct them from six documents — a public
project should be operable from one page.

## The checklist

### Per-org (once)

| # | Step | Where | Needed for |
|---|------|-------|-----------|
| 1 | Verify `info@nightworks.io` as an account email | GitHub → Settings → Emails | Signed-commit attribution shows *Verified* |
| 2 | Register the SSH **signing** key | GitHub → Settings → SSH keys → *signing* | Commit signatures verify |
| 3 | **Uninstall** the **Renovate** GitHub App from the org | GitHub → Org → Settings → GitHub Apps | It is installed, has never opened a pull request, and is no longer read ([ADR-0016](../00-overview/decisions/0016-dependabot-over-renovate.md)) |
| 4 | Create the org's **SonarQube Cloud** org, linked to GitHub | sonarcloud.io | Code quality + coverage |
| 4a | Require a sign-off on web-based commits (`web_commit_signoff_required`) | GitHub → Org → Settings | A squash merge carries the merger's sign-off (`GOV-R29`) |
| 5 | Add org secrets `DISCORD_ANNOUNCE_WEBHOOK`, `DISCORD_BUILD_WEBHOOK`, `DISCORD_MAINTAINERS_WEBHOOK` (visibility: all) | GitHub → Org → Secrets → Actions | Release, build-log, and maintainer [notifications](notifications.md) |
| 5a | Create the GitHub App `lemonfiber-herald` with the repository permissions Actions, Checks, Contents, Issues, Pull requests, Commit statuses, Code scanning alerts, Dependabot alerts and Secret scanning alerts, each read-only, and no other, installed on every repository of the organisation, its client id written in `herald/herald.toml` of `lemonfiber/.github`; add repository secrets `HERALD_APP_KEY` (the App's private key), `HERALD_STORE_KEY` (a random key, such as `openssl rand -base64 32` prints) and `HERALD_PACKAGES_TOKEN` (a classic token holding `read:packages` alone, which GitHub asks for to list the organisation's images) to `lemonfiber/.github` | GitHub → Org → Settings → GitHub Apps; `lemonfiber/.github` → Settings → Secrets → Actions | herald's [notifications](notifications.md), which do not poll until all three exist |
| 5b | Move herald to its Cloudflare Worker: run `wrangler d1 create lemonfiber-herald` and set its id as the variable `HERALD_D1_DATABASE_ID`; add the secret `CLOUDFLARE_API_TOKEN` (Workers Scripts Edit and D1 Edit on the account; Workers Routes Edit, DNS Edit and Zone Read on the zone `lemonfiber.app`, where the Worker's custom domain `herald.lemonfiber.app` is made); add `lemonfiber/.github` to the repositories the org secret `CLOUDFLARE_ACCOUNT_ID` is shared with; then set the variable `HERALD_HOST` to `worker` | GitHub → `lemonfiber/.github` → Settings → Secrets and variables → Actions; Cloudflare | herald polls from the Worker in place of the `herald` workflow ([notifications](notifications.md)) |
| 5c | Create the GitHub App `lemonfiber-herald-notice` with the repository permission Actions: write and no other, no webhook, installed on `lemonfiber/.github` alone; add its private key as the org secret `HERALD_NOTICE_APP_KEY` and its client id as the org variable `HERALD_NOTICE_CLIENT_ID`, both shared with `lemonfiber/spec` | GitHub → Org → Settings → GitHub Apps; Org → Secrets and variables → Actions | The shared workflows' maintainer notices, which `herald-notice` sends herald by dispatching `herald-event` in `lemonfiber/.github`, and which say they were not sent until the key exists ([notifications](notifications.md)) |

### Per-repo (once each)

| # | Step | Repos | Needed for |
|---|------|-------|-----------|
| 6 | Branch protection: PR + signed commits + **strict** required checks (incl. SonarCloud), linear history, conversation-resolution, `enforce_admins` **on** | all | Governance is enforced, not advisory, and not exempt for the people who wrote it |
| 6a | Pin every required status check to the app that reports it — **outstanding**, see [the unpinned checks](#the-unpinned-required-checks-specifically) | all | A required check with no app behind it can be reported by anything that can write a status, so the requirement is decorative |
| 6b | A squash merge's commit message is the pull request's title and body (`squash_merge_commit_title: PR_TITLE`, `squash_merge_commit_message: PR_BODY`) | all | `main` keeps the body's `Spec:` line and sign-off, which `squash-message` holds the body to (`GOV-R62`) |
| 7 | Add `SONAR_TOKEN` secret | every repo with a Sonar job | The Sonar scan, and the `Q-R64` issue gate — which warns rather than fails where the secret is missing |
| 8 | Add a token that can push to `homebrew-tap` | `lemonfiber` | Release regenerates the formula, from `0.24.0` (`L1-R3`) |
| 9 | Add npm publish auth (`NPM_TOKEN`) | `brand` | Publishing `@lemonfiber/brand` |
| 9a | Add the catalogue signing key | `lemonfiber-plugins` | Signing catalogue releases (`F5-R3`), which is owed before `L1-R2` delivers signing for release artifacts ([ADR-0023](../00-overview/decisions/0023-a-pin-is-a-digest.md)) |
| 11 | Enable **private vulnerability reporting** | all | Security disclosure path |

### The unpinned required checks, specifically

**Outstanding**, on the repositories listed below rather than on a count that
goes stale. A required status check is stored as a context *and* an app id. With
an app id, only that app's report satisfies it. With `null`, any integration
that can write a commit status satisfies it — so the check is required in the
sense that something must report it, and not in the sense that the gate must
pass.

That is the whole of the exposure: these are governance checks, and a
governance check anything can answer is one nothing has to.

| Repo | Contexts with no app id |
|---|---|
| `lemonfiber` | `spec-check / spec-check`, `dco / dco` |
| `brand` | `spec-check / spec-check`, `dco / dco` |
| `homebrew-tap` | `spec-check / spec-check`, `dco / dco` |
| `spec` | `dco` |

Every other required check across the fleet carries `15368` (GitHub Actions), or
`12526` for the context SonarQube Cloud's own app posts. The unpinned ones are
the oldest, which is what a UI-typed context name produces: the API records the
app only when the protection is written through it or when GitHub can resolve a
report it has already seen.

It is not urgent — nothing else can currently report these contexts in these
repositories — and it is not fixable by committed config, which is why it is
here rather than in a workflow.

**The fix is a read-modify-write of the whole protection object**, per repo:
read `required_status_checks.checks`, set `app_id` to `15368` on the rows above,
and write the *complete* object back. The endpoint is a `PUT` that replaces
everything it is given, so a field omitted is a field switched off — read the
object again afterwards and diff it against the one you read first. `spec` is
the exception: `dco` there is the spec repo's own self-triggered job, so its
reporter is Actions like the rest.

### lemonfiber.app, specifically

lemonfiber.app — the roadmap, the documentation, the specification and the
contributor pages — is the site in `nightworksio/lemonfiber-euclid`, a project
outside this organisation. Its hosting, its domain and the redirects from the
addresses the organisation's earlier sites published are set up there, and no
repository here holds a step for them.

### The required-checks step, specifically

Step 6's "required checks" can only be set **after the first PR runs**, because a
reusable-workflow check reports its context name (e.g. `ci / spec-check`) only
once it has run. The sequence:

1. Open any PR against the repo.
2. Let CI run; note the exact check names that report.
3. Add those as required status checks (strict) on `main`.

Until this is done, a PR that *fails* `spec-check` can still be merged — the rule
is documented but not binding. Doing it is what makes governance real
([GOV-R2](../50-governance/canonical-spec.md)).

A new repository starts with no protection at all, whether it is made from
`lemonfiber-plugins/template` or empty: GitHub copies files into it, never
settings. Between making it and this step nothing in it says so. A pull request's
own checks could, since anyone may read whether a branch is protected. But the checks
a new repository is sure to run are the shared workflows, and a question added there
is one every repository asks on every pull request for the sake of a new one's first
day.

What finds it is `required-checks`, in this repository. It reads every repository
of both organisations from GitHub rather than from a list, every day and whenever
`30-repos/repos.toml` changes on `main`, and refuses by name each one whose `main`
is unprotected or requires no check, that has no `main`, or that it cannot read,
while it judges the others. A repository is left out in two cases only, and the run
names each: it is archived, or nothing was ever pushed to it and
[`required-checks.toml`](required-checks.toml) says why under `[[empty]]`. That
file also names every check that cannot be required, with the reason. Being named
there never makes a red one mergeable.

## What is NOT manual

Everything else is committed config and runs on its own: the reusable CI
workflows, the label set (applied by script), the community health files
(inherited from `.github`), the Dependabot config, the docs build, the
release pipeline. If a step isn't in the table above, it shouldn't need a human.

## Keeping this honest

Any new tool or workflow that needs a secret, an app, or a toggle **MUST** add a
row here in the same change ([Q-R60](../40-quality/tooling.md)). A setup step that
lives only in someone's memory is a setup step that gets lost.

A row is a step somebody has to take, not a claim that it was taken. Where a
step is known not to be in effect, its row says so and the section under it
carries what applying it needs, so the next person applies the step rather than
rediscovering it.

## Requirements

| ID | Requirement |
|----|-------------|
| **OPS-R7** | Every one-time manual setup step MUST be listed in this registry. |
| **OPS-R8** | A change introducing a step that needs a secret, app, or UI toggle MUST add its row here in the same change. |
| **OPS-R9** | Required status checks MUST be enabled on every repo's default branch once check names are known, so a failing `spec-check` blocks merge. |

## Related

- [releasing.md](releasing.md) — the release secrets (8, 9) in context
- [40-quality/tooling.md](../40-quality/tooling.md) — the tools these enable
- [50-governance/cross-repo-ci.md](../50-governance/cross-repo-ci.md) — what the required checks enforce
