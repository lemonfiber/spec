# Architecture Decision Records

**Status:** Accepted

An ADR captures a decision that was *contested* — where a reasonable engineer
could have chosen otherwise. It records the alternatives and why they lost, so
that revisiting the decision later starts from evidence rather than from scratch.

## Rules

1. **ADRs are immutable once Accepted.** To change a decision, write a new ADR
   that supersedes the old one and link both ways. The record of changing your
   mind is the valuable part.
2. **Only genuinely contested decisions get an ADR.** "We use `serde` for JSON"
   is not a decision, it's a default.
3. Numbers are permanent and never reused.

## Index

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-docker-compose-as-engine.md) | Docker Compose as the execution engine | Accepted |
| [0002](0002-profiles-and-forms.md) | Profiles are facts; forms are intent | Accepted |
| [0003](0003-rust-ratatui-for-cli.md) | Rust + Ratatui for the CLI/TUI | Accepted |
| [0006](0006-single-data-mount.md) | One `/data` mount, subdirectories beneath | Accepted |
| [0007](0007-dual-mode-jellyfin.md) | Jellyfin supports both Docker and native | Superseded by [0073](0073-somebodys-own-media-server-is-connected-never-run.md) |
| [0008](0008-hybrid-docker-access.md) | Compose CLI for writes, Docker API for reads | Accepted |
| [0009](0009-action-pinning.md) | Pin every action to a SHA, including our own reusables | Accepted |
| [0010](0010-engine-abstraction-for-v2.md) | A container engine is a v2 detail, not a v1 assumption | Proposed |
| [0011](0011-web-surface-as-a-fifth-repo.md) | The web surface is a fifth repo behind the JSON contract | Proposed |
| [0012](0012-web-assets-embedded-at-build-time.md) | The web surface ships inside the binary, as a pinned submodule | Proposed |
| [0013](0013-an-sdk-owns-the-api-client.md) | The API gets an SDK, and the SDK gets its own repo | Proposed |
| [0014](0014-one-generated-contract-for-every-sdk.md) | Every SDK generates its types from one artefact the server emits | Proposed |
| [0015](0015-docs-site-renders-what-it-does-not-own.md) | The documentation site renders content it does not own | Superseded by [0068](0068-lemonfiber-app-is-rendered-outside-the-organisation.md) |
| [0016](0016-dependabot-over-renovate.md) | Dependabot updates the dependencies, and the gate cites for it | Proposed |
| [0017](0017-the-companion-app-as-a-fourth-surface.md) | The companion app is a fourth surface, reached over the network | Accepted |
| [0018](0018-trusting-a-stack-over-the-local-network.md) | A paired fingerprint decides which machine the app will talk to | Accepted |
| [0019](0019-a-screen-paints-before-it-reaches-the-stack.md) | A screen paints what it knows before it reaches the stack | Accepted |
| [0020](0020-an-action-the-stack-did-not-receive-did-not-happen.md) | An action the stack did not receive did not happen | Proposed |
| [0021](0021-a-plugin-is-data-and-lemonfiber-writes-its-container.md) | A plugin is data, and lemonfiber writes its container | Proposed |
| [0022](0022-a-recipe-declares-pairs-not-lists.md) | A recipe declares pairs, not lists | Proposed |
| [0023](0023-a-pin-is-a-digest.md) | A pin is a digest, and a signature is a different question | Proposed |
| [0024](0024-what-opens-and-what-never-does.md) | Data about this installation opens; behaviour lemonfiber implements does not | Proposed |
| [0025](0025-nothing-leaves-this-machine-unpinned.md) | A pin is the certificate's digest, and it is what permits an address off this machine | Accepted |
| [0026](0026-a-screen-may-hold-the-stream.md) | A screen may hold the event stream, and holding it is its one read | Proposed |
| [0027](0027-a-member-plays-what-the-core-authorised.md) | A member plays what the core authorised, on the member's own account | Accepted |
| [0028](0028-a-supported-major-is-data-proved-by-its-own-recordings.md) | A supported major is data the stack declares, proved by its own recordings | Accepted |
| [0029](0029-a-household-service-declines-an-invitation-with-one-key.md) | A household service declines an invitation, holding one media-server key and nothing else | Accepted |
| [0030](0030-a-declared-failure-is-its-own-verdict.md) | An assertion declared to fail on a recording is reported as failing as declared | Accepted |
| [0031](0031-a-plugin-and-a-choice-are-web-writes-a-credential-is-not.md) | Installing a plugin and choosing a filler are web API writes; replacing a credential is not | Accepted |
| [0032](0032-the-request-service-reaches-the-arrs-through-a-gate.md) | The request service reaches the \*arrs and the media server through a gate, holding only the gate's tokens | Accepted |
| [0034](0034-a-catalogue-release-is-signed-with-a-key-the-binary-carries.md) | A catalogue release is signed with a key pair, and lemonfiber carries the public half | Accepted |
| [0035](0035-what-the-phone-keeps-and-how.md) | What the phone keeps, and how | Accepted |
| [0036](0036-a-plugin-may-come-from-any-source-the-command-takes.md) | A plugin may come from any source the command takes, over the web API too | Accepted |
| [0037](0037-an-integration-key-is-minted-where-the-operator-proves-themself.md) | An integration key is a credential the web API may mint, where the operator proves themself again | Accepted |
| [0038](0038-lemonfiber-ships-as-an-image-that-holds-the-hosts-docker.md) | lemonfiber ships as an image that holds the host's Docker | Accepted |
| [0039](0039-each-repository-records-what-it-built.md) | Each repository records what it built, one row per requirement | Accepted |
| [0040](0040-three-sites-each-with-one-reader.md) | Three sites, each for one reader, and the specification on the frontpage | Superseded by [0068](0068-lemonfiber-app-is-rendered-outside-the-organisation.md) |
| [0041](0041-every-part-is-a-plugin-and-the-core-speaks-contracts.md) | Every part is a plugin, and the core speaks contracts | Accepted |
| [0043](0043-the-core-writes-every-compose-entry-from-one-typed-service-model.md) | The core writes every Compose entry from one typed service model | Accepted |
| [0044](0044-a-phone-proves-the-operator-with-a-device-key.md) | A phone proves the operator with a device key, so it never holds the password | Accepted |
| [0046](0046-the-stores-are-filled-once-at-the-cutover-and-a-secret-never-enters-the-journal.md) | The stores are filled once, at the cutover, and a secret never enters the journal | Accepted |
| [0047](0047-a-phone-hears-its-stacks-without-a-vendors-push-service.md) | A phone hears its stacks without a vendor's push service, in the kinds the core declares | Accepted |
| [0048](0048-a-part-without-a-port-is-proved-by-running-its-own-program.md) | A part without a port is proved by running its own program | Accepted |
| [0050](0050-a-contract-hands-its-filler-all-it-enforces-and-reads-back-no-secret.md) | A contract hands its filler all it enforces, and reads back no secret | Accepted |
| [0051](0051-a-fresh-claimant-answers-its-probe-and-the-core-asks-what-nothing-else-does.md) | A fresh claimant answers its probe, and the core asks what nothing else does | Accepted |
| [0052](0052-a-curators-downloads-complete-into-one-folder-and-the-core-tells-each-part-what-it-holds.md) | A curator's downloads complete into one folder, and the core tells each part what it holds | Accepted |
| [0053](0053-a-part-claimed-first-is-claimed-over-a-contract-and-an-indexer-source-is-pulled-over-its-own.md) | A part claimed first is claimed over a contract, and an indexer source is pulled over its own | Accepted |
| [0054](0054-a-media-server-credential-crosses-the-stack-only-over-tls-the-core-pins.md) | A media server credential crosses the stack only over TLS the core pins | Accepted |
| [0055](0055-a-setting-names-the-values-its-service-accepts-and-what-each-needs.md) | A setting names the values its service accepts and what each needs | Accepted |
| [0056](0056-the-guarded-door-is-a-rust-service-that-checks-the-request-it-forwards.md) | The guarded door is a Rust service that checks the request it forwards | Accepted |
| [0057](0057-plex-serves-the-household-without-handing-out-its-owners-token.md) | Plex serves the household without handing out its owner's token, unless the operator opts in | Accepted |
| [0058](0058-a-plex-member-signs-in-by-plexs-own-code.md) | A Plex member signs in by Plex's own code, and what they may watch is said in Plex's terms | Accepted |
| [0059](0059-a-plugin-that-fails-its-own-recordings-neither-builds-nor-installs.md) | A plugin that fails its own recordings neither builds into the core nor installs | Accepted |
| [0060](0060-the-request-gate-asks-a-curator-over-its-contract.md) | The request gate asks a curator over its contract, and answers Emby beside Jellyfin and Plex | Accepted |
| [0061](0061-the-outside-watcher-is-a-capability-the-core-provisions.md) | The outside watcher is a capability the core provisions and reads | Accepted |
| [0062](0062-a-job-checks-in-to-the-outside-watcher-over-its-contract.md) | A job checks in to the outside watcher over its contract | Accepted |
| [0063](0063-the-queue-heals-by-strikes-over-the-curator-and-the-client.md) | The queue heals by strikes, over the curator and the client | Accepted |
| [0064](0064-no-workflow-runs-on-pull-request-target.md) | No workflow runs on `pull_request_target` | Accepted |
| [0065](0065-a-partial-share-holds-a-requirement-open.md) | A partial share holds a requirement open | Accepted |
| [0066](0066-a-tag-its-own-run-cannot-build-is-built-by-mains-pipeline.md) | A tag its own run cannot build is built by `main`'s pipeline | Accepted |
| [0067](0067-first-party-plugins-live-in-an-organisation-of-their-own.md) | First-party plugins live in an organisation of their own, named by their service | Accepted |
| [0068](0068-lemonfiber-app-is-rendered-outside-the-organisation.md) | `lemonfiber.app` is rendered outside the organisation, from its repositories | Accepted |
| [0069](0069-a-secret-a-service-waits-for-may-be-entered-over-the-web-api.md) | A secret a service waits for may be entered over the web API | Accepted |
| [0070](0070-code-that-is-not-about-a-media-stack-comes-from-lunarlight.md) | Code that is not about a media stack comes from Lunarlight | Accepted |
| [0071](0071-one-generator-reads-openapi-for-every-sdk.md) | One generator reads OpenAPI for every SDK | Accepted |
| [0072](0072-the-personal-link-opens-an-invited-account.md) | The personal link opens an invited account, and its name alone opens nothing | Accepted |
| [0073](0073-somebodys-own-media-server-is-connected-never-run.md) | Somebody's own media server is connected, never run | Accepted |
| [0074](0074-a-plugin-states-which-operations-it-offers.md) | A plugin states which operations it offers | Accepted |
| [0075](0075-the-operators-own-administrator-may-be-given-over-the-web-api.md) | The operator's own administrator of a service may be given over the web API | Accepted |

> **Not here:** licensing. It's a project-governance choice, not an
> architectural one — no component's design depends on it. See
> [licence rationale](../../90-appendix/license-rationale.md).

## Template

```markdown
# ADR-NNNN: <title>

**Status:** Proposed | Accepted | Superseded by ADR-NNNN
**Date:** YYYY-MM-DD

## Context
What forces are at play? What makes this non-obvious?

## Decision
What we're doing, stated plainly.

## Alternatives considered
| Option | Why it lost |

## Consequences
### Positive
### Negative
### Neutral

## Revisit if
Concrete conditions that would justify a new ADR.
```
