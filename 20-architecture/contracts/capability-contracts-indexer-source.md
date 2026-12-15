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
the filler of `indexer.search` through `add_indexer`. The core names that indexer itself,
`lemonfiber: <plugin>/<service>`: the id of the plugin that brought the source's service and that
service's id, or `lemonfiber: <service>` for a service the stack ships. Where two sources
resolve to one name, letter case aside, neither is registered and the wiring pass names both, so
no source's pass changes another's indexer. The name `identity` answers never names what the core
registers, so a source cannot take the name of an indexer the indexer search already holds.
`add_indexer` adds a Torznab indexer by its name, address, key and categories under the tag the
core owns, `lemonfiber-source`, or brings the one it holds by that name to what it was given
where that one carries the tag. One it holds by that name without the tag was not added by the
core, and it is left as it is. It takes `dry_run`
and answers `added`, `changed`, `unchanged` or `untagged`, changing nothing given `dry_run`. The
operator copies no address or key between web interfaces.

The core hands on only an address at the source service's own host and port on the stack's
network, as the core knows them: the service's id and the port it declares it listens on. A
source answering any other address stays unregistered, and the wiring pass says so, naming the
source and the host and port it answered, so a source cannot point the indexer search, and the
key, at another service.

`add_indexer` is declared from minor `3` of `indexer.search@1`. Where the indexer search
declares a lower minor, or answers `unsupported` or `untagged`, the source stays unregistered and
the wiring pass says so, naming the source and the indexer search. A source that does not answer
leaves what the indexer search holds as it is.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R910** | `indexer.source@1` MUST declare `identity` and `torznab` from minor `0`: `identity` answering the source's name for itself and the version it reports; `torznab` answering the Torznab API it serves, its address as reachable on the stack's network, the key that API takes, and each Torznab category it serves by number, at least one. The core MUST NOT write the key into any log, report or answer of its own. |
| **ARCH-R911** | From minor `3`, `indexer.search@1` MUST declare `add_indexer`, taking a Torznab indexer by its name, address, key, categories and tag, and `dry_run`: adding it under that tag to the indexers it searches, or bringing the Torznab indexer it holds by that name to what it was given where that indexer carries the tag, and answering `added`, `changed` or `unchanged`. A Torznab indexer it holds by that name that does not carry the tag MUST be left as it is, answering `untagged`. Given `dry_run` it MUST change nothing. |
| **ARCH-R912** | On every wiring pass the core MUST hand each filler of `indexer.source` to the filler of `indexer.search` through `add_indexer`, with what `torznab` answered, named `lemonfiber: <plugin>/<service>` after the id of the plugin that brought the source's service and that service's id (`lemonfiber: <service>` for a service the stack ships), never by the name `identity` answers or a name the operator knows the service by, under the tag `lemonfiber-source`. The core MUST NOT hand on an address whose host and port are not the source service's own on the stack's network, as the core knows them; such a source MUST be left unregistered and the pass MUST say so, naming the source and the host and port it answered. Where the filler of `indexer.search` declares a minor below `3` or answers `unsupported` or `untagged`, the source MUST be left unregistered and the pass MUST say so, naming the source and the indexer search; where two sources resolve to one name, letter case aside, neither MUST be registered and the pass MUST say so, naming both; where the source does not answer, what the indexer search holds MUST be left as it is. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [Cross-seeding](capability-contracts-cross-seed.md) — `feeds`, the read of every indexer's Torznab feed
