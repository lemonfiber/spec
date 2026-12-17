# Contract: cross-seeding

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of a cross-seed
tool, the filler of `torrent.crossseed`, how a pass is started and read, why a link across two
filesystems is refused before a pass is asked, and how the wiring is proved against real data
([H1](../../10-functional/features/h-glue/h1-cross-seed.md)). Its requirements are listed under
[Requirements](#requirements) below.

## Wiring it

The core hands the tool what it reaches, so the operator copies no credential between web
interfaces (`H1-R2`). `use_client` takes the torrent client by its host, port, the protocol it
speaks and its credential, and `use_indexers` takes every indexer's torznab feed by name, URL as
the tool reaches it on the stack's network, and key, the list replacing what the tool holds.
Each takes `dry_run` and answers `unchanged`, `changed` or `on-restart`, the last where the tool
takes it up only once it starts again, and the core then restarts the tool and its rehearsal
sibling; given `dry_run`, it answers what it would change and changes nothing. The feeds are read from the filler of `indexer.search`, which
answers them from minor `2`; below that, the core wires no indexers and says why. The core
settles both on every wiring pass, as it settles a curator's download client.

## A pass

`search` starts one pass over the data the torrent client holds, against every indexer the tool
is wired to, and answers at once; a pass can take hours, so its progress is read, never waited
on. Given `dry_run`, the pass adds nothing and answers each match it would add as `would-add`.
`pass` answers the last pass, or the one running: when it started and ended, whether it was a
dry run, and each indexer it asked, `answered` or `failed` with why, one failing indexer never
ending the pass (`H1-R11`). `matches` answers what that pass decided for each local item: each
match `added` with the link it formed, as a hardlink or a symlink, `near-miss` with the layout
difference, `partial` with the pieces missing, `skipped` with the exclusion or the tracker it
already seeds on, or `refused` with the two paths that are not on one filesystem (`H1-R3`,
`H1-R9`, `H1-R10`, `H1-R12`). A near-miss or a partial the tool links into the torrent client seeds only where the item
holds every piece and otherwise stays there paused, for the operator to resume or remove; it
is never counted among the matches.

## One filesystem

A hardlink cannot cross a device boundary, and a copy would defeat the point (`H1-R4`, `H1-R5`).
`paths` answers the directory the tool links its matches into and every source root it searches
the data of, as the upstream sees them. The core resolves each through the service's mounts and
asks its own storage survey (`C5`) whether the link directory and each source root share one
filesystem; where one does not, it refuses the search with `XSEED.CROSS_DEVICE`, naming both
paths, and asks nothing. The tool refuses a link across a device boundary for any item all the
same, and that item reads `refused`.

## A credential that stops being taken

`credentials` answers the torrent client's credential and each indexer's, `accepted` or
`refused` with why. While the torrent client's is refused, the tool adds nothing, the core
refuses a search that is not a dry run with `XSEED.HALTED` and reads the client as halted, and additions start again
only once the proof has run with it accepted (`H1-R13`).

## Proving it

`proved` searches again a local item the tool has already matched and answers the item, the
indexer that matched it, and the source file and its link, each with its device and inode, or
nothing where it has matched no item yet. The core reads `ready`, `credentials` and `proved`,
and holds the proof `working` only where the upstream answers, the client and every indexer
are accepted, the search answered the match, and the link shares the device and the inode of
its source (`H1-R6`, `H1-R7`). Anything short of that is `unproven`, saying which, and never
ready (`H1-R8`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R523** | `torrent.crossseed@1` MUST declare `search`, `pass` and `matches` from minor `0`, beside `use_client` and `use_indexers` (`ARCH-R551`): `search` taking `dry_run` and starting one pass over the data the torrent client holds against every indexer the tool is wired to, answering at once, or answering `busy` while a pass runs; `pass` answering the last pass, or the one running, with when it started, when it ended or none, whether it was a dry run, and each indexer it asked, `answered` or `failed` with why, a failed indexer never ending the pass; and `matches` answering, for that pass, each local item and each match it decided, `added` with the link formed and whether it is a hardlink or a symlink, `would-add` on a dry run, `near-miss` with the layout difference, `partial` with the pieces missing, `skipped` with the exclusion or the tracker it already seeds on, or `refused` with the two paths that are not on one filesystem. A dry run MUST add nothing. The tool MUST resume a `near-miss` or a `partial` it leaves in the torrent client only where the item holds every piece, so it downloads none of the pieces the item does not hold (`H1-R4`, `H1-R10`). |
| **ARCH-R551** | `torrent.crossseed@1` MUST declare `use_client` and `use_indexers` from minor `0`, and `release.announce@1` MUST declare `use_destinations` from minor `0`: `use_client` taking the torrent client's host, port, protocol and credential; `use_indexers` taking each indexer's torznab feed by name, URL and key; and `use_destinations` taking each download client and curator by name, protocol, host, port and credential, and a curator with the media it files; each list replacing what the tool holds, each taking `dry_run` and answering `unchanged`, `changed` or `on-restart`, changing nothing given `dry_run`, and the core restarting the tool, and its `rehearsal` sibling (`ARCH-R554`), where it answers `on-restart`. The core MUST settle them on every wiring pass, from the filler of `torrent.download`, the feeds the filler of `indexer.search` answers, and every curator, reporting each as already wired, wired, would wire or not wired with why, so that the operator copies no credential between web interfaces (`H1-R2`, `H2-R2`). |
| **ARCH-R552** | From minor `2`, `indexer.search@1` MUST declare `feeds`, answering each enabled indexer's torznab feed by name, its URL as reachable on the stack's network, and the key it takes. Where the filler of `indexer.search` speaks a minor below `2`, the core MUST wire no indexers into a cross-seed tool and MUST say why. |
| **ARCH-R524** | `torrent.crossseed@1` MUST declare `credentials` and `proved` from minor `0`: `credentials` answering the torrent client's credential and each indexer's, `accepted` or `refused` with why; and `proved` searching again a local item the tool has already matched and answering the item, the indexer that matched it, and the source file and its link, each with its device and inode, or none where it has matched no item. While the client's credential is refused, the tool MUST add nothing. |
| **ARCH-R525** | `torrent.crossseed@1` MUST declare `paths` from minor `0`, answering the directory the tool links its matches into and every source root it searches, as the upstream sees them; the core MUST resolve each through the service's mounts and, before it asks `search` without `dry_run`, ask its storage survey (`C5`) whether the link directory and each source root share one filesystem, and MUST refuse the search with `XSEED.CROSS_DEVICE`, naming both paths, and ask nothing where one does not. |
| **ARCH-R526** | The core's proof of cross-seeding MUST read `ready`, `credentials` and `proved`, and MUST answer `working` only where the upstream answers, the client and every indexer are `accepted`, `proved` answered a match, and the link shares the device and the inode of its source; otherwise `unproven`, saying which did not hold, and `unknown` where they could not be asked. The automation's state MUST be `unproven` while the proof is not `working`, never `ready`; `searching` while a pass runs; `degraded` while the client or an indexer is refused or failed its last pass; `seeding` where the last pass added a match; `no-match` where it ended adding none; and `ready` otherwise. While the client's credential is not `accepted`, the core MUST refuse a search without `dry_run` with `XSEED.HALTED` and answer additions halted, until the proof has run with it accepted. |
| **ARCH-R532** | A filler whose tool cannot take `dry_run` per request MUST answer a `search` given `dry_run` from a rehearsal instance beside it, a sibling its adapter configures (`ARCH-R554`): one that saves what it matches to a scratch directory of its own and adds nothing to any client, with every data root mounted read-only (`ARCH-R553`), searching each indexer under the same rate limits as the instance that adds; and a test MUST prove that a dry run adds nothing to any client. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H1](../../10-functional/features/h-glue/h1-cross-seed.md) — cross-seeding
- [C5](../../10-functional/features/c-trust/c5-storage.md) — the storage survey the one-filesystem check asks
- [The web API's automations](web-api-the-automations.md) — the read and the actions that serve it
