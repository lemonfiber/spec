# ADR-0074: A plugin states which operations it offers

**Status:** Accepted
**Date:** 2026-12-30
**Decided:** 2026-12-29, by the user: the plugin states what it offers, and the minor it declares no longer decides that. Main decided how.
**Amends:** [ADR-0053](0053-a-part-claimed-first-is-claimed-over-a-contract-and-an-indexer-source-is-pulled-over-its-own.md): point 6. An operation an upstream cannot perform still answers `unsupported`, and the plugin says so beforehand.

## Context

A contract gains operations at minors, and an adapter declares the minor it knows. Where the
core has to know whether a plugin does something before it asks, it read that minor. A minor
says what an adapter has heard of, and an adapter that knows an operation can still refuse
it. Emby and Plex refuse letting a device in by its code. Ombi refuses signing everybody out,
at the same minor as operations it does answer. Read by the minor, each would be offered to
people and then refused.

## Decision

**A plugin states, for each contract it speaks, every operation it offers, and the core reads
that statement and nothing else to learn it.**

1. **An operation is offered unless it is always refused.** A refusal that depends on what is
   asked, or on the upstream's release, licence or settings, stays an answer to the call.
2. **It is written once, in the adapter.** The author lists what the adapter refuses and why.
   The adapter kit works out what is offered and gives the refusals itself.
3. **The manifest carries it**, and an install, an update and a proof compare the two.
4. **The recordings bear it out.** An offered operation no recording can show is named with
   the reason.
5. **A minor says what an adapter knows**, its operations and its fields, and no more.

The rules are on [the page on what a plugin offers](../../20-architecture/contracts/capability-contracts-offers.md).

## Alternatives considered

| Option | Why it lost |
|---|---|
| **The declared minor decides** | It promises what plugins refuse. An adapter would have to declare less than it knows to avoid that, and then loses the fields that came at the same minor. |
| **Offer it to everybody and refuse at the call** | A member is shown something that cannot work. |
| **Ask the operation to find out** | Many operations change something when they are asked. |
| **Optional groups in a contract** | A group fits only where plugins refuse the same operations together, and they do not. |

## Consequences

### Positive

- What a screen offers is what the plugin does.
- An adapter declares the minor it knows, and loses nothing by it.

### Negative

- Every adapter is built again to carry the statement.
- An installed plugin that states nothing offers nothing until it is updated.

### Neutral

- An operation still answers `unsupported` where it is asked and not offered.

## Revisit if

- What a plugin offers comes to depend on the upstream it finds, so that no statement made
  beforehand can be true.
