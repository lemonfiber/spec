# Contract: an indexer source

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of an indexer
source, the filler of `indexer.source`, which serves a Torznab API of its own, and how the core
registers that API with the indexer search, the filler of `indexer.search`, so the curators
search it as they search every other indexer. Its requirements are listed under
[Requirements](#requirements) below.

## What it answers

`identity` answers the source's name for itself and the version it reports. `torznab` answers
the Torznab API it serves: its address on the stack's network, the key that API takes, and each
Torznab category it serves by number. The key is a credential: the core hands it to the indexer
search and writes it into no log, report or answer of its own.

## Registering it

On every wiring pass the core reads `torznab` of each filler of `indexer.source` and hands it to
the filler of `indexer.search` through `add_indexer`, named as `identity` names the source.
`add_indexer` adds a Torznab indexer by its name, address, key and categories, or brings the one
it holds by that name to what it was given; it takes `dry_run` and answers `added`, `changed` or
`unchanged`, changing nothing given `dry_run`. The operator copies no address or key between web
interfaces.

`add_indexer` is declared from minor `3` of `indexer.search@1`. Where the indexer search
declares a lower minor, or answers `unsupported`, the source stays unregistered and the wiring
pass says so, naming the source and the indexer search. A source that does not answer leaves
what the indexer search holds as it is.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R910** | `indexer.source@1` MUST declare `identity` and `torznab` from minor `0`: `identity` answering the source's name for itself and the version it reports; `torznab` answering the Torznab API it serves, its address as reachable on the stack's network, the key that API takes, and each Torznab category it serves by number, at least one. The core MUST NOT write the key into any log, report or answer of its own. |
| **ARCH-R911** | From minor `3`, `indexer.search@1` MUST declare `add_indexer`, taking a Torznab indexer by its name, address, key and categories, and `dry_run`: adding it to the indexers it searches, or bringing the Torznab indexer it holds by that name to what it was given, and answering `added`, `changed` or `unchanged`, changing nothing given `dry_run`. |
| **ARCH-R912** | On every wiring pass the core MUST hand each filler of `indexer.source` to the filler of `indexer.search` through `add_indexer`, with what `torznab` answered, named as `identity` names the source. Where the filler of `indexer.search` declares a minor below `3` or answers `unsupported`, the source MUST be left unregistered and the pass MUST say so, naming the source and the indexer search; where the source does not answer, what the indexer search holds MUST be left as it is. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [Cross-seeding](capability-contracts-cross-seed.md) — `feeds`, the read of every indexer's Torznab feed
