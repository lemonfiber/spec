# ADR-0070: Code that is not about a media stack comes from Lunarlight

**Status:** Accepted
**Date:** 2026-12-21
**Decided:** 2026-12-20 and 2026-12-21, by the maintainer, Wessel Verheij, item by item: which parts move, what Lunarlight builds first, that it is pinned by commit, and that the move is `0.25.0`, between `0.24.0` and `1.0.0`.

**Amended** 2027-01-01, by the maintainer: a part moves as soon as Lunarlight holds what it needs, in whichever version is being built, rather than in `0.25.0` alone, which is the version by which every part has moved. Lunarlight is now under `MIT OR Apache-2.0`; the decision was looked at again for that, as "Revisit if" asks, and stands.

## Context

A good part of lemonfiber is not about a media stack. It reads cron lines, withholds
credentials, writes files whole, verifies signatures, checks device keys and serves HTTP.
Some of it exists several times over: the outbound client five times, the atomic write four,
the certificate pins three.

[Lunarlight](https://github.com/nightworksio/lunarlight) holds the same kind of component,
by the same maintainer and under the same licence, for several projects, each with test
vectors every implementation answers. Part of what lemonfiber needs is there now. Another
part is there with a gap, and a few parts of lemonfiber are complete and general enough to
move there.

Lunarlight has published no release. It builds at a newer Rust than lemonfiber's, and its
ports have another shape than the core's.

## Decision

**lemonfiber takes its general code from Lunarlight and keeps none of its own beside it.**
[The Lunarlight page](../../20-architecture/lunarlight.md) lists the parts, what each waits
for and what may change for an operator.

- **Pinned by commit** until Lunarlight publishes a release.
- **lemonfiber takes Lunarlight's ports** rather than carrying a bridge for each part.
- **One part at a time**, each landing with the existing tests of its behaviour unchanged.
- **A missing piece is built in Lunarlight**, not worked round here.
- **A version of its own**, `0.25.0`. `0.24.0` is the last that adds features, and `1.0.0`
  releases what `0.25.0` shipped.

## Alternatives considered

| Option | Why it lost |
|--------|-------------|
| **Keep the code here** | Every defect is fixed here and there, and here in as many places as there are copies |
| **Move it into a crate shared by lemonfiber's own repositories** | It removes the copies and leaves two projects maintaining the same component |
| **Bridge Lunarlight's ports to the core's** | Every part then carries an adapter, and the code that was to go is replaced by code that joins |
| **Move inside `0.24.0`** | That version already changes the container engine; a regression would have two large causes to choose from |
| **Move after `1.0.0`** | It would replace this much code beneath interfaces that have just been promised not to move |
| **Wait for a published release of Lunarlight** | A commit is as exact as a release, and waiting gains nothing a pin does not give |

## Consequences

### Positive

- A fix in one place reaches every project that uses the component.
- `1.0.0` ships a smaller codebase that has had a release of its own to settle in.

### Negative

- `1.0.0` comes one version later.
- Parts wait on work in another repository. A part whose wait outlasts the version is moved
  to a later one or dropped from the list, by the maintainer.
- lemonfiber's minimum Rust version follows Lunarlight's.

### Neutral

- A few settings are read differently. The page lists each, and the doctor names a saved
  schedule that changes.

## Revisit if

- Lunarlight changes its licence, or a component's direction no longer fits what lemonfiber
  needs of it.
- A part needs lemonfiber's own terms in Lunarlight to work. It is then not general, and
  belongs here.
