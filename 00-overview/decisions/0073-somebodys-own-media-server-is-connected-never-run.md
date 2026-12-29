# ADR-0073: Somebody's own media server is connected, never run

**Status:** Accepted
**Date:** 2026-12-29
**Decided:** 2026-12-29. The user decided that somebody's own media server can be connected in 0.20.0, a Jellyfin 10 with a warning; main decided how.
**Supersedes:** [ADR-0007](0007-dual-mode-jellyfin.md)
**Amends:** [ADR-0054](0054-a-media-server-credential-crosses-the-stack-only-over-tls-the-core-pins.md): who serves the internal TLS port where lemonfiber does not run the media server.

## Context

ADR-0007 let the platform decide who might use a Jellyfin outside Docker, and nothing ever
connected such a server.

## Decision

**A media server lemonfiber does not run is connected at an address the operator gives,
and left as it was apart from what connecting it needs.**

1. **It may stand anywhere the operator's own address reaches, on every platform.**
   lemonfiber proves the address and builds none.
2. **A program of lemonfiber's own, the line, stands in the project under the service's id
   in place of its image.** It carries requests to that one address and nowhere else, and
   serves the internal TLS port with the certificate the core makes, so `ARCH-R345` holds
   for every service inside the stack.
3. **lemonfiber administers it through an account of its own**, made once the operator lets
   it in, and never keeps a credential of theirs.
4. **What it may do there is a fixed list.** Whatever is not on the list is refused.
5. **Disconnecting takes back what lemonfiber made** and names what stays.

The rules are on [the page on somebody's own media server](../../20-architecture/somebodys-own-media-server.md).

## Alternatives considered

| Option | Why it lost |
|---|---|
| **Each service reaches the server by itself** | Three ways out of the stack, and three places for its certificate. |
| **A key alone** | Seerr's first setup asks for a name and a password, and a key is no smaller right. |
| **Joining the network of somebody's container** | It ties lemonfiber to a project that is not its own. |

## Consequences

### Positive

- A household keeps the server it has, with its accounts and what everybody watched.
- Hardware encoding outside Docker, on macOS and Windows, needs no setting of its own.

### Negative

- lemonfiber cannot start, update or back up such a server, and what goes wrong there is
  the operator's to put right.
- Two programs of lemonfiber's own come with it: the line, and the one that runs beside a
  server on another machine that answers unencrypted.

### Neutral

- A stack that runs its own media server is not affected.

## Revisit if

- A media server offers a right smaller than an administrator's that covers what lemonfiber
  does there.
