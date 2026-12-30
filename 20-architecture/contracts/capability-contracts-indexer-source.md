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
Torznab category it serves by number. The address is the one a query such as `t=caps` is sent to,
its path whole, since the indexer search asks it as it stands: Trackarr's is
`http://trackarr:3000/api/torznab/api`. A source that serves no category yet, as a Jackett
nobody added a tracker to, answers `unsupported` and says why, so it stays unregistered and the
pass reports it without failing. The key is a credential: the core hands it to the indexer
search and writes it into no log, report or answer of its own. It is one the source may issue
itself, as Trackarr makes the key of each of its accounts, so `torznab` names `/api_key` as a
place its answer holds a credential the upstream issues, and `lemonfiber plugin record` writes
it as `<redacted>` and holds a recording to that (`ARCH-R327`, `ARCH-R983`, `ARCH-R984`).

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
where that one carries the tag. An indexer that answers and holds no release yet, as a new
Trackarr, is added all the same; one that does not answer is refused. One it holds by that name without the tag was not added by the
core, and it is left as it is. It takes `dry_run`
and answers `added`, `changed`, `unchanged` or `untagged`, changing nothing given `dry_run`. The
operator copies no address or key between web interfaces.

The core hands on only an address at the source service's own host and port on the stack's
network, as the core knows them: the service's id and the port it declares it listens on. A
source answering any other address stays unregistered, and the wiring pass says so, naming the
source and the host and port it answered, so a source cannot point the indexer search, and the
key, at another service.

An indexer search may hand back no key it holds, as Prowlarr masks each, so the core never
reads one back. It keeps, for each source it registered, a keyed fingerprint of the key it last
handed on: an HMAC-SHA256 under a random key only the secret store holds, from which nobody
recovers the key. Where it keeps none for a source, or the key `torznab` answers no longer
matches the one it keeps, it asks `add_indexer` with `rekey`, which writes the key over the one
the indexer search holds and answers `changed`. `rekey` is `add_indexer`'s from minor `4`; where
the indexer search declares a lower minor and the key no longer matches, the wiring pass says the
indexer search may still hold the earlier key.

`add_indexer` is declared from minor `3` of `indexer.search@1`. Where the indexer search
does not offer it, or answers `not-known`, `unsupported` or `untagged`, the source stays
unregistered and the wiring pass says so, naming the source and the indexer search. A
source that does not answer leaves what the indexer search holds as it is.

## Taking one back out

A source the core no longer offers is taken back out of the indexer search: one held back
waiting for what only the operator gives (`ARCH-R926`), one whose plugin was removed, or one
that no longer fills `indexer.source`. From minor `5` the indexer search declares
`remove_indexer`, which removes the indexer it holds by a name where that indexer carries the
tag and leaves any other as it is, and the core asks it of each indexer it registered for such a
source, which it knows by the fingerprint it keeps, then forgets the fingerprint. It never asks
it of an indexer it did not register. Where the indexer search declares a lower minor, the
wiring pass says it still holds the indexer and how to cure it.

## The operator's own indexer

From minor `5`, `add_indexer` also takes `protocol`, `torrent` or `usenet`; one handed without
it is a `torrent` indexer. The core hands the operator's own indexer, `INDEXER_URL` and
`INDEXER_APIKEY`, to the indexer search the same way, named `lemonfiber: <host>` under the same
tag, with the categories the indexer's own `t=caps` answers and the protocol it serves:
`INDEXER_PROTOCOL`, which follows from the protocols the stack downloads over and is asked at
setup only where it downloads over both. Setting any of the three hands it on at once. A
third-party plugin's indexer search is handed it only once the operator approved
`INDEXER_APIKEY@<plugin>` for it ([`ARCH-R945`, `ARCH-R946`](plugin-manifest-secret.md)).

## What a claim of it shows

A service that speaks `indexer.source@1` is shown by its contract's conformance cases and binds
no probe for it. One that provides `indexer.source` and speaks no contract claims it with
`[[claim]]` and binds the two probes the vocabulary carries for it on the Torznab API it serves
(`F4-R3`, `ARCH-R109`):

| Probe | Asks | Asked as | Answered by |
|---|---|---|---|
| `guarded` | a Torznab search presenting a key no account of the source holds | `none` | `400`, `401` or `403`, the status alone |
| `searched` | the same search, with the key the operator holds | `operator` | `200`, with a content type or the start of its body shown |

`guarded` is a refusal, which only the application answers, so its status is its evidence. The
key is a credential the core hands the indexer search, and a source answering a search for a
key nobody holds would answer anybody on the network. `searched` answers `200`, which a port
proxy cannot be told apart from by status alone, so the claimant shows the Torznab answer it
gives as XML, and a search finding nothing answers it, as a fresh source does
([probes](capability-vocabulary.md#probes)).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R910** | `indexer.source@1` MUST declare `identity` and `torznab` from minor `0`: `identity` answering the source's name for itself and the version it reports; `torznab` answering the Torznab API it serves, the address its queries are sent to, its path whole, as reachable on the stack's network, the key that API takes, and each Torznab category it serves by number, at least one. A source serving no category yet MUST answer `torznab` with `unsupported` and why. The core MUST NOT write the key into any log, report or answer of its own. |
| **ARCH-R984** | `torznab` MUST name `/api_key` as a place its answer holds a credential the upstream issues (`ARCH-R327`), so that `lemonfiber plugin record` writes the key a source answers with as `<redacted>` and holds it to its shape on `--check` (`ARCH-R983`), whether the operator gave it or the source made it. |
| **ARCH-R911** | From minor `3`, `indexer.search@1` MUST declare `add_indexer`, taking a Torznab indexer by its name, address, key, categories and tag, and `dry_run`: adding it under that tag to the indexers it searches, or bringing the Torznab indexer it holds by that name to what it was given where that indexer carries the tag, and answering `added`, `changed` or `unchanged`. A Torznab indexer it holds by that name that does not carry the tag MUST be left as it is, answering `untagged`. An indexer that answers its search with no release MUST be added or changed as any other; one the indexer search cannot reach MUST be refused, leaving none added. Given `dry_run` it MUST change nothing. |
| **ARCH-R912** | On every wiring pass the core MUST hand each filler of `indexer.source` to the filler of `indexer.search` through `add_indexer`, with what `torznab` answered, named `lemonfiber: <plugin>/<service>` after the id of the plugin that brought the source's service and that service's id (`lemonfiber: <service>` for a service the stack ships), never by the name `identity` answers or a name the operator knows the service by, under the tag `lemonfiber-source`. The core MUST NOT hand on an address whose host and port are not the source service's own on the stack's network, as the core knows them; such a source MUST be left unregistered and the pass MUST say so, naming the source and the host and port it answered. Where the filler of `indexer.search` does not offer `add_indexer`, or answers `not-known`, `unsupported` or `untagged`, the source MUST be left unregistered and the pass MUST say so, naming the source and the indexer search; where two sources resolve to one name, letter case aside, neither MUST be registered and the pass MUST say so, naming both; where the source does not answer, what the indexer search holds MUST be left as it is. |
| **ARCH-R916** | From minor `4`, `add_indexer` MUST take `rekey`: where it is true, a filler holding a Torznab indexer by that name under the tag MUST write the key it was given over the one it holds, whether or not it can read that one, and answer `changed`. The core MUST keep, for each filler of `indexer.source` it registered with each filler of `indexer.search`, a keyed fingerprint of the key it last handed on and saw answered `added`, `changed` or `unchanged`: an HMAC-SHA256 under a random key only the secret store holds (`ARCH-R276`), never the key or a fingerprint anybody without that key can compute. On every wiring pass the core MUST ask `add_indexer` with `rekey` true where it keeps no fingerprint for that source or the key `torznab` answers no longer matches the one it keeps, and false otherwise, MUST NOT read back the key the indexer search holds, and MUST NOT keep a fingerprint on a rehearsal. Where the filler of `indexer.search` declares a minor below `4` and the key no longer matches, the pass MUST say the indexer search may still hold the earlier key, naming the source and the indexer search. |
| **ARCH-R934** | From minor `5`, `add_indexer` MUST take `protocol`, `torrent` or `usenet`, naming the protocol the indexer's releases are fetched over. An indexer handed without `protocol` MUST be read as `torrent` (`ARCH-R914`). A filler MUST add a `usenet` indexer as a Newznab indexer and a `torrent` indexer as a Torznab one, and an indexer held by that name under the tag under the other protocol MUST be refused, never turned into the other. A filler that cannot hold a Newznab indexer MUST answer `unsupported` for a `usenet` one and add nothing. |
| **ARCH-R935** | From minor `5`, `indexer.search@1` MUST declare `remove_indexer`, taking an indexer's name, a tag and `dry_run`: removing the indexer it holds by that name where that indexer carries the tag and answering `removed`, answering `absent` where it holds none by that name, and answering `untagged` and removing nothing where the one it holds by that name does not carry the tag. Given `dry_run` it MUST change nothing and answer what it would. |
| **ARCH-R936** | On every wiring pass the core MUST ask the filler of `indexer.search` to `remove_indexer`, under the tag `lemonfiber-source`, each indexer it registered there that it no longer offers: a source held back under `ARCH-R926`, one whose plugin was removed or one that no longer fills `indexer.source`, and the operator's indexer under a host `INDEXER_URL` no longer names or after `INDEXER_URL` was cleared (`ARCH-R937`). It MUST ask it of no indexer it did not register, an indexer the operator added to the indexer search themselves among them: it knows the ones it registered by the fingerprint it keeps for each (`ARCH-R916`), never by name alone, and MUST forget that fingerprint once `removed` or `absent` is answered. Where the filler declares a minor below `5` or answers `not-known`, the pass MUST say the indexer search still holds the indexer, naming it, the indexer search and the cure: updating the indexer search's plugin, then `lemonfiber seed`. Where it declares minor `5` or above and does not offer `remove_indexer`, or answers `unsupported`, the pass MUST say that the indexer search still holds it and MUST name taking it out in the indexer search itself as the cure, never an update (`ARCH-R1091`). A rehearsal MUST ask with `dry_run` and keep the fingerprint. |
| **ARCH-R937** | On every wiring pass the core MUST hand the operator's indexer (`INDEXER_URL`, `INDEXER_APIKEY`) to the filler of `indexer.search` through `add_indexer`, named `lemonfiber: <host of INDEXER_URL>` under the tag `lemonfiber-source`, with `protocol` from `INDEXER_PROTOCOL` and the categories the indexer's own `t=caps` answers. Where caps cannot be read, the core MUST hand nothing and report why, never a guessed list. The key is put right through `rekey` and the keyed fingerprint of `ARCH-R916`. A filler below minor `5` is handed a `torrent` indexer only, and a `usenet` one is reported as not handed, naming the plugin's update and `lemonfiber seed`. |
| **ARCH-R938** | The operator's indexer MUST be read as `torrent` on a stack that downloads over torrent only, and as `usenet` on one that downloads over Usenet only, whatever `INDEXER_PROTOCOL` holds and without asking. On a stack that downloads over both, setup MUST ask which protocol the indexer given serves, with a sentence saying what the answer is for, and keep the answer under `INDEXER_PROTOCOL`; a reconfiguration that turns on the second protocol MUST name `INDEXER_PROTOCOL` among the settings it opens (`A4-R6`). Where both are on and `INDEXER_PROTOCOL` names neither, the wiring pass MUST hand the indexer to nothing and say so, naming `lemonfiber config set INDEXER_PROTOCOL`. `lemonfiber config set INDEXER_PROTOCOL` MUST refuse a value other than `torrent` or `usenet`, and on a stack that downloads over one protocol only, a value naming the other. |
| **ARCH-R939** | A `lemonfiber config set` of `INDEXER_URL`, `INDEXER_APIKEY` or `INDEXER_PROTOCOL` that is proven and written MUST hand the indexer to the filler of `indexer.search` at once. Its report MUST name the indexer aggregator as updated where `add_indexer` answered `added`, `changed` or `unchanged`, or as not updated with why, beside lemonfiber's own indexer check, and MUST NOT name it updated where it was not. `lemonfiber credential rotate` of the indexer key MUST name `lemonfiber config set INDEXER_APIKEY`. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [Cross-seeding](capability-contracts-cross-seed.md) — `feeds`, the read of every indexer's Torznab feed
