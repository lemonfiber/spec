# Repo: `sdk-ts`

**Status:** Accepted

The TypeScript client for lemonfiber's web API, packaged as `@lemonfiber/sdk-ts`.
Consumers take it as a commit-pinned git dependency; registry publication waits on
a stable major, as it does for [`sdk-php`](sdk-php.md). TypeScript, Hippocratic 3.0.

**Implements:** the client half of the
[web API contract](../20-architecture/contracts/web-api.md).

---

## What this repo is

A **library with no user interface and no server**. It speaks the
[web API](../20-architecture/contracts/web-api.md) and exposes it as typed calls,
a typed event stream, and a typed error. It is the first thing any consumer of the
API should reach for, and the only thing `lemonfiber-web` uses to talk to the core.

Named for the language rather than the product
([ADR-0013](../00-overview/decisions/0013-an-sdk-owns-the-api-client.md)), so
`sdk-python` and `sdk-rust` need no renaming. Each is a peer implementation of one
specification. **The spec is the reference**; an SDK that disagrees with the
contract is wrong.

## What it owns

| Piece | Obligation |
|---|---|
| `envelope` | The `{ api_version, kind, data }` shape, and refusing a version it cannot speak (`ARCH-R46`, `ARCH-R55`) |
| `client` | One method per endpoint, mirroring the commands (`ARCH-R47`) |
| `actions` | `POST /api/actions/<name>`, and following a job to completion (`ARCH-R48`) |
| `events` | The stream: heartbeat detection (`ARCH-R50`), resumption, and marking pre-gap values stale (`ARCH-R51`) |
| `problem` | The error model, in the language [G2](../10-functional/features/g-ux/g2-plain-language.md) requires |

Also the token: supplied by the caller, sent as a header, never placed in a URL
(`ARCH-R52`).

And the address: **loopback only**, with no pinned exception. `ARCH-R99` lets a
client reach a non-loopback stack when it holds a certificate pin, and
[`sdk-php`](sdk-php.md) takes that up for the companion. This one does not, and
the reason is where it runs: a browser cannot resolve a name, has no pin to be
given, and is the party `ARCH-R60`'s DNS-rebinding reasoning is about. The two
SDKs are peers of one contract rather than copies of each other
([ADR-0025](../00-overview/decisions/0025-nothing-leaves-this-machine-unpinned.md)),
and this is the first place that distinction does work.

The caller's own `fetch` resolves the name, so this client judges the name and not what it
resolves to: `localhost` anywhere, and a name under it in a browser alone (`ARCH-R999`).

## What it must not own

- **Rendering.** No DOM, no components, no framework dependency. A consumer that
  is not a browser must be able to use it.
- **Policy.** It reports what the core said. Deciding what to do about a stuck
  download is the core's job, and displaying it is the surface's.
- **State beyond the stream.** It does not cache, reconcile or invent. A figure it
  has not been given is one it does not have.

## Versioning

Two numbers doing different jobs, and conflating them is the mistake to avoid:

- **The package** carries semver. Ordinary software, ordinary breaking changes.
- **`api_version`** is a monotonic integer describing the wire
  ([ARCH-R2](../20-architecture/contracts/versioning.md)).

The package declares which `api_version` it speaks. Many package versions may speak
one wire version. That declaration is what `ARCH-R54` validates against the binary
at build time, surfaced through the application that embeds it.

## Quality bar

The same standards as [`lemonfiber-web`](lemonfiber-web.md): 100% coverage across
lines, statements, branches and functions; `strict` TypeScript with
`noUncheckedIndexedAccess` and `exactOptionalPropertyTypes`; `typescript-eslint`
`strictTypeChecked` with no warnings tolerated; no escape hatches.

Three obligations are specific to a published library: **no runtime dependencies**
without a recorded reason, since a client library's dependency tree becomes every
consumer's problem; **a changelog**, since people pin it; and **a
backward-compatibility check**, so a breaking change fails the build rather than
surprising a consumer.

The check reads the surface API Extractor reports for each entry point
`package.json` exports, built from the pull request's head, from its base and from
the commit [`lemonfiber-web`](lemonfiber-web.md) pins (`REPO-R103`). A name an
entry point stops reporting, a member a type stops holding, a declaration or
member whose text changed and a union that lost a member are breaks; a
declaration, a member or a union member that only arrived is not. A break the
base already makes is the base's, and a title with `!` after its type declares
one.

## Requirements

| ID | Requirement |
|----|-------------|
| **REPO-R103** | Every pull request that changes code MUST run a backward-compatibility check comparing the API Extractor report of each entry point `package.json` exports with the same report built from the commit `lemonfiber-web`'s default branch pins, and MUST fail where the head breaks that surface in a way its base does not and the title does not declare a break with `!` after its type. A removed entry point, declaration or member, a declaration or member whose text changed, and a union that lost a member MUST each count as a break. A pin that cannot be read and a report that cannot be built MUST fail the check. |

## Related

- [ADR-0013](../00-overview/decisions/0013-an-sdk-owns-the-api-client.md) — why it exists and why it is separate
- [web-api.md](../20-architecture/contracts/web-api.md) — the contract it implements
- [lemonfiber-web.md](lemonfiber-web.md) — its first consumer
