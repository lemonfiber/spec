# Repo: `adapter-kit-jellyfin`

**Status:** Proposed

What the adapters in front of Jellyfin and Emby share, written once: the client of a
server of their API family and the contracts as both answer them, a Rust library
neither publishes and each takes at an exact commit. Rust, Hippocratic 3.0. It serves
no contract of its own, builds no image and has no binary.

**Implements:** the shared half of `media.serve@1` and `identity.source@1`
([capability contracts](../20-architecture/contracts/capability-contracts.md)) for the
Jellyfin and Emby adapters, for
[F14-R15](../10-functional/features/f-extensibility/f14-every-part-is-a-plugin.md);
consumes `lemonfiber-adapter-kit`, `lemonfiber-ports` and `lemonfiber-contract` from
[`lemonfiber`](lemonfiber.md).

---

## Why this is a separate repo

Jellyfin and Emby speak one HTTP API family. Each signs its administrator in at
`/Users/AuthenticateByName` and holds a session token from it. Each answers the same
items, users, sessions, library, configuration and activity-log resources. They differ in
a handful of things: the header a session token is carried in, the shape of an id, and a
few paths and words. Written into each adapter, that is two copies of one client and of
much of two contracts' translation, and a fix to one would leave the other wrong with
nothing to say so. Held in one adapter, the other would depend on that adapter's
internals. Plex speaks an API of its own, so it takes nothing from here.

## The one property to remember

**One copy, taken by commit, each server told apart by its dialect.** Each adapter names
this repository in its `Cargo.toml` as a git dependency at an exact `rev`, the way it
takes `lemonfiber-adapter-kit` from the core. What one server says differently from the
other is a word its adapter hands the kit, never a second copy of the code that uses it.

## What's in it

```
adapter-kit-jellyfin/
└── src/
    ├── credential   the administrator's name and password the core writes for the
    │                adapter, read where it asks
    ├── client       the client of a server of the family: signing in as that
    │                administrator, the session kept and opened again once refused,
    │                requests, reads and pictures, and whether the server answers,
    │                each server told apart by its dialect
    └── item, library, …
                     media.serve and identity.source as Jellyfin and Emby answer
                     them alike, over that client, one module to each resource
```

What only one server answers, or answers in words of its own, stays in that server's
adapter, with its release, digest, settings and recorder.

## Maintenance

A change lands here with its tests, and reaches an adapter when that adapter's pin on
this repository moves. Moving an adapter's core commit moves this repository's first,
and the adapter then takes the kit commit naming the core commit it moves to. CI reuses
the shared workflows exactly as every other repository does (`Q-R56`).

## Requirements

| ID | Requirement |
|----|-------------|
| **REPO-R115** | The client the Jellyfin and Emby adapters share, which signs in as the server's administrator, keeps the session and makes the requests and reads, and `media.serve` and `identity.source` as Jellyfin and Emby answer them alike, MUST be written here once and MUST NOT be copied into either adapter. What only one server answers, or answers in words of its own, MUST stay in that server's adapter. |
| **REPO-R116** | An adapter MUST take this repository at an exact commit recorded as a git `rev` in its `Cargo.toml`, and nothing here is published to a package registry. This repository and every adapter taking it MUST name the same core commit for the core's crates, and moving an adapter's core commit MUST move this repository's first. |
| **REPO-R117** | This repository MUST serve no contract of its own, build no image and hold no adapter's release, digest, settings, recorder or recordings. What an adapter says it is and what it was recorded against stays in that adapter. |
| **REPO-R118** | Every module under `src/` MUST be covered by tests at 100% of lines, asked over a fake HTTP transport with no service running. |

**Affected repos** (`GOV-R7`): `lemonfiber-plugins/jellyfin`, `lemonfiber-plugins/emby`.

## Related

- [first-party plugins](first-party-plugins.md) — the two repositories that take it
- [adapter-kit-servarr](adapter-kit-servarr.md) — the same arrangement for the Servarr adapters
- [capability contracts](../20-architecture/contracts/capability-contracts.md) — `media.serve@1`, `identity.source@1`
