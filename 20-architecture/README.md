# Architecture

**Status:** Accepted

How the system is put together, and why each structural choice is the one the
requirements demand.

---

## The rule this section is held to

**Every architectural decision here cites a requirement it satisfies.** A
technical choice justified by nothing is unjustified, and should be challenged in
review.

This is the practical form of writing the functional spec first: architecture is
written *against* [10-functional](../10-functional/), not alongside it. Where a
decision has no requirement behind it, one of two things is true — the
requirement is missing, or the decision is unnecessary. Both are worth finding.

## Contents

| Doc | Covers |
|-----|--------|
| [system-context.md](system-context.md) | What's inside, what's outside, trust zones, what crosses the boundary |
| [component-model.md](component-model.md) | Crate layout, the core/UI boundary, Docker access split, async model |
| [data-flow.md](data-flow.md) | Content pipeline, control flow, observation, seeding |
| [platform-matrix.md](platform-matrix.md) | The five cross-platform differences that actually bite |
| [somebodys-own-media-server.md](somebodys-own-media-server.md) | A media server the operator runs: what lemonfiber may do there, and the road to it |
| [lunarlight.md](lunarlight.md) | Which general code comes from Lunarlight, what each part waits for, and what may change for an operator |
| [contracts/stack-manifest.md](contracts/stack-manifest.md) | **`stack.toml`** — the stack lemonfiber assembles from the bundle, and a `--stack-dir` stack, full schema |
| [contracts/plugin-manifest.md](contracts/plugin-manifest.md) | **`plugin.toml`** — the lemonfiber ↔ plugin interface, and the Compose entry lemonfiber writes from it |
| [contracts/plugin-manifest-service.md](contracts/plugin-manifest-service.md) | **`plugin.toml` `[[service]]`** — each service a plugin runs, field by field |
| [contracts/plugin-manifest-service-environment.md](contracts/plugin-manifest-service-environment.md) | **`plugin.toml` a service's environment** — the four kinds of value a variable may hold |
| [contracts/plugin-manifest-service-network.md](contracts/plugin-manifest-service-network.md) | **`plugin.toml` whose network a service runs in** — inside another's, inside a fence, inside the guard it fronts, and the setting that can decide it |
| [contracts/plugin-manifest-proof.md](contracts/plugin-manifest-proof.md) | **`plugin.toml` `[[proof]]`** — what must hold before a plugin is installed |
| [contracts/plugin-manifest-validation.md](contracts/plugin-manifest-validation.md) | **`plugin.toml` validation** — the rules a manifest is held to, and what each refusal names |
| [contracts/plugin-manifest-recipe.md](contracts/plugin-manifest-recipe.md) | **`plugin.toml` `[[recipe]]`** — the ordered calls a plugin may declare, bounded by reading |
| [contracts/plugin-manifest-secret.md](contracts/plugin-manifest-secret.md) | **`plugin.toml` `[[secret]]` and `[[override]]`** — the secrets a plugin holds, minted ones included, and the bundled things it changes |
| [contracts/plugin-earlier-version.md](contracts/plugin-earlier-version.md) | **The earlier version of a plugin** — what an update keeps of the version it replaces, for how long, and what undoing the update puts back |
| [contracts/service-files.md](contracts/service-files.md) | **Copying a service's files** — how a backup, a restore and an update take a service's files out and put them back with their owners, and what a cut-off one leaves |
| [contracts/plugin-manifest-wiring.md](contracts/plugin-manifest-wiring.md) | **`plugin.toml` `[[wiring]]`** — how the stack's own proxy and dashboard reach one of a plugin's services |
| [contracts/capability-vocabulary.md](contracts/capability-vocabulary.md) | **`capability-vocabulary.json`** — what a service can do, what demonstrates it, and who may claim one |
| [contracts/capability-contracts.md](contracts/capability-contracts.md) | **Capability contracts** — what the core asks of whatever fills a capability, and how an adapter answers |
| [contracts/capability-contracts-request-gate.md](contracts/capability-contracts-request-gate.md) | **The request gate's routes** — what the filler of `request.gate` admits, what a curator and a member reach through it, and what a filler tells the core |
| [contracts/capability-contracts-live-tv.md](contracts/capability-contracts-live-tv.md) | **Live TV** — the pass a live stream's bytes are served on, what the core asks of a media server's live TV, and how live TV is answered over Plex |
| [contracts/capability-contracts-quality-sync.md](contracts/capability-contracts-quality-sync.md) | **The quality sync** — what the core asks of a quality sync and of the curators it holds to the household's preset, putting a preset back over a hand edit, and proving a sync from the curator's own answers |
| [contracts/capability-contracts-subtitles.md](contracts/capability-contracts-subtitles.md) | **Subtitles** — what the core asks of a subtitle finder: the household's language profile, the provider allow-list, the wiring proof with a test fetch the core picks, a member's flag and an orphaned subtitle removed |
| [contracts/capability-contracts-cross-seed.md](contracts/capability-contracts-cross-seed.md) | **Cross-seeding** — what the core asks of a cross-seeding tool, the filesystem it refuses to link across, and the proof |
| [contracts/capability-contracts-usenet-provider.md](contracts/capability-contracts-usenet-provider.md) | **The Usenet provider account** — the login the operator gave set on the Usenet client at the provider's host, read back without its password, and reported client by client |
| [contracts/capability-contracts-announce.md](contracts/capability-contracts-announce.md) | **Announce-driven grabbing** — what the core asks of an announce watcher, the replay that grabs nothing, and the proof |
| [contracts/capability-contracts-playback.md](contracts/capability-contracts-playback.md) | **Playback statistics** — what the media server is asked of what is played, the record the core keeps of each member's viewing, and the proof |
| [contracts/capability-contracts-cleanup.md](contracts/capability-contracts-cleanup.md) | **Library cleanup** — how the core chooses what may be removed, the plan confirmed once and checked again at apply, and the proof |
| [contracts/capability-contracts-metrics.md](contracts/capability-contracts-metrics.md) | **Metrics** — the exporter a service declares, the core's own store, dashboards answered as data, the optional renderer, and the proof |
| [contracts/extension-points.md](contracts/extension-points.md) | **`extension-points.json`** — where a plugin may add a row to a register lemonfiber already runs |
| [contracts/download-client.md](contracts/download-client.md) | Registering SABnzbd/qBittorrent into a Servarr app — the `fields` schema and per-app category |
| [contracts/prowlarr-application.md](contracts/prowlarr-application.md) | Registering a Servarr \*arr as a Prowlarr application — the `/api/v1` `fields` schema and per-media sync categories |
| [contracts/jellyfin-seerr-identity.md](contracts/jellyfin-seerr-identity.md) | Making Jellyfin Seerr's identity source — driving Jellyfin's first-run setup and Seerr's `auth/jellyfin` init |
| [contracts/certificates.md](contracts/certificates.md) | The certificate a program serves beyond its machine: operator files, ACME, a lemonfiber-made private root, or a pinned certificate of its own |
| [contracts/versioning.md](contracts/versioning.md) | Three version identifiers, compatibility, where skew is caught |
| [contracts/web-api.md](contracts/web-api.md) | What the web surface may ask for, how live state arrives, what guards it |
| [contracts/web-api-artefact.md](contracts/web-api-artefact.md) | **The web API artefact** — the generated contract, the refusals it lists, and how it reaches an SDK |
| [contracts/web-api-getting-in.md](contracts/web-api-getting-in.md) | **Getting in to the web API** — the per-run token, sessions, integration keys and the limit wrong answers meet |
| [contracts/web-api-live-state.md](contracts/web-api-live-state.md) | **The web API's live state** — the event stream, what reaches the operator and a member, and where a message goes |
| [contracts/web-api-settings.md](contracts/web-api-settings.md) | **The web API's settings** — what the operator sets for the services and the core, the closed list of the core's own, and the two writes that change them |
| [contracts/web-api-the-automations.md](contracts/web-api-the-automations.md) | **The web API's automations** — the one answer each automation gives to whether it works, the list of those a stack runs, and what a member watched |
| [contracts/web-api-the-catalogue.md](contracts/web-api-the-catalogue.md) | **The web API's view of the plugin catalogue** — what can be installed, and whether the catalogue was read, switched off or failed |
| [contracts/web-api-the-machine.md](contracts/web-api-the-machine.md) | **The web API's view of the machine** — what a stop would interrupt, how the surface is served, certificate included, what setup decided, and what the operator said to leave alone |
| [contracts/web-api-wire.md](contracts/web-api-wire.md) | **The web API on the wire** — the token's header, the address, the heartbeat, resumption, a job's outcome, an action sent again, the payload's type and how an instant is written |
| [contracts/design-tokens.md](contracts/design-tokens.md) | The `brand` → `lemonfiber-web` interface — the visual language as data the app consumes |

## The `ARCH-R` namespace

Architectural requirements use `ARCH-R##`, alongside feature requirements
(`A2-R4`), governance rules (`GOV-R12`) and quality rules (`Q-R3`).

They exist because some obligations are structural rather than behavioural.
*"`lemonfiber-core` must not depend on any UI crate"* is not something a user
observes — but it's what makes *"surfaces are renderings, never capabilities"*
([G1-R2](../10-functional/features/g-ux/g1-interface-tiers.md)) true rather than
merely intended.

## The four structural decisions

Everything else follows from these:

### 1. Compose is the execution engine

Profiles are a Compose concept, and partial stacks are the product's core
proposition. Reimplementing them against the raw Docker API would mean
reimplementing Compose — and would break the guarantee that the stack runs
without lemonfiber at all.
→ [ADR-0001](../00-overview/decisions/0001-docker-compose-as-engine.md)

### 2. Reads and writes take different paths

Writes go through `docker compose` because profiles live there. Reads go through
the Docker API because a 1 Hz dashboard across 20 services cannot afford process
spawns. Neither path can serve both jobs.
→ [ADR-0008](../00-overview/decisions/0008-hybrid-docker-access.md)

### 3. The stack is data, not code

Services, profiles and forms are declared in `stack.toml`. Adding a service is a
data change with no Rust edit and no release — which is also what makes
third-party stacks possible.
→ [ADR-0002](../00-overview/decisions/0002-profiles-and-forms.md) ·
[stack-manifest](contracts/stack-manifest.md)

### 4. Logic cannot render

`lemonfiber-core` has no UI dependency of any kind. A surface cannot grow
behaviour of its own, because behaviour lives somewhere that cannot print.
→ [component-model](component-model.md#the-one-boundary-that-matters)

## Reading order

- **Implementing across the seam** → [stack-manifest](contracts/stack-manifest.md) → [versioning](contracts/versioning.md)
- **Working inside `lemonfiber`** → [component-model](component-model.md) → [data-flow](data-flow.md)
- **Chasing a platform bug** → [platform-matrix](platform-matrix.md)
- **Orienting** → [system-context](system-context.md)

## Related

- [00-overview/decisions](../00-overview/decisions/) — the contested choices
- [30-repos](../30-repos/) — per-repo detail below this level
- [40-quality](../40-quality/) — how the code is written
