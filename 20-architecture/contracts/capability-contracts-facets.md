# Contract: the facets the core asks of every speaker

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): the two contracts that say
something about a part beside the capability it fills, which the core asks of every service
that speaks them. Its requirements are listed under [Requirements](#requirements) below.

## Facets the core asks of every provider

Two contracts say something about a part beside the capability it fills, and the core
asks each of every service that speaks it, never choosing among fillers ([ADR-0053](../../00-overview/decisions/0053-a-part-claimed-first-is-claimed-over-a-contract-and-an-indexer-source-is-pulled-over-its-own.md)).

**A part that belongs to whoever claims it first is claimed over `owner.claim@1`.**
`owner()` answers `Open`, `Settling`, `Ours` or `Theirs`, and `claim()` claims an `Open`
part with the credential in the adapter's `upstream.json`, answering what it then is, or
`205` where the upstream takes the claim only once it restarts, as Plex reads the token a
claim writes into its preferences only when it starts. The core then restarts that
upstream as for any `205` (`ARCH-R341`) and asks `owner()` again, counting the part
claimed only once it answers `Ours`. It
changes nothing that is `Ours` or `Theirs`, and the credential, the plugin's minted
secret, or for a part claimed against an account outside the house the code the operator
enters for it, never crosses a call (`ARCH-R328`, `ARCH-R364`). The core asks `claim` at install's first run
and on every seed, waiting out `Settling` within its patience; a part `Open` after a claim
it recorded is drift, and a part `Theirs` is refused naming the plugin's secret. A part
claimed against an account outside the house that is `Open` and holds no code the
operator entered is reported `Open` naming that code, at install as on a seed, and is
kept off the household while it is anything but `Ours`: no route through the front door,
no member reaching it through the identity source or the stream guard. A seed whose claim
makes it `Ours` brings its routes up, and one that finds it `Open` again takes them down.
One doctor check asks `owner()` of every speaker, and reset puts a claim back
(`ARCH-R329`).
A part held back until the operator gives what it needs (`ARCH-R351`) is not running at
install's first run, so nothing claims it there. Whatever first starts it, the act that gives
the last of what it waits for or a later start of a form that holds it, asks `claim` of every
speaker fronting it as soon as it answers, before the part's owed proofs. A part somebody
else holds is reported and left as it is. A part that start could not claim is stopped again,
since a part nobody claimed answers whoever on the network registers first, and the next
start of a form that holds it tries again. Trackarr is such a part: it waits for its announce
URL, and the start that follows that URL is the first that could claim it (`ARCH-R982`).
`lemonfiber plugin record` asks `claim` before any other case (`ARCH-R330`).
`claimed_by()` answers the outside account a part claimed against one is `Ours` through:
on Plex, the plex.tv account id that claimed it. A part that is not `Ours` answers none,
and one claimed with the plugin's own secret answers `unsupported`. It is `owner.claim@1`'s
from minor `1`, and the core applies it to the gate's Plex route in `owner` mode
(`ARCH-R382`).
From minor `2`, `opt_out()` opts the account a part is claimed through out of each optional
collection of the household's data the outside service keeps, reads each back, and answers
each it does not hold. Claiming Plex opts the account whose code it exchanged out of the
playback data and library statistics plex.tv keeps on it. A miss never fails the claim: the
core asks `opt_out()` once the part is `Ours` and on every doctor run, reports each opt-out
not held as a finding naming plex.tv's answer, and clears it on the run that reads both
back as held (`ARCH-R960`).

**A curator that reads its indexers from an aggregator is told it over `indexer.pull@1`.**
`aggregators()` lists the aggregators it reads from, and `add_aggregator` adds one by
name, address, protocol and key, the protocol being the aggregator's native API
(`ARCH-R332`). Where the indexer's app sync serves a curator's media, the indexer is told
about the curator; otherwise, and where the indexer answers `unsupported` to its app
sync, a curator speaking `indexer.pull@1` is told about the indexer whose native API
matches, and the curator answering `unsupported` leaves the two unpaired.
While it records, `lemonfiber plugin record` answers the aggregator at the host the case
names in its native API (`ARCH-R333`).
From minor `1`, `pull()` asks the curator to read its indexers again from every
aggregator it already reads from. Seed asks it of a curator it finds already reading from
the aggregator, so an indexer added to the aggregator later reaches the curator on the
next seed rather than never (`ARCH-R415`).

Each speaker's conformance proves its facet, so neither has a substitute. A facet is spoken and never provided: no filler is chosen for it, so it has no entry in the capability vocabulary (`ARCH-R331`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R328** | `owner.claim@1` MUST declare `owner`, answering `Open`, `Settling`, `Ours` or `Theirs`, and `claim`, which claims an `Open` part with the credential in the adapter's `upstream.json` and answers what the part then is, and MUST NOT change a part that is `Ours` or `Theirs`; `claim` MAY answer `205` where the upstream takes the claim only once it restarts, and the core MUST then restart the service the adapter `fronts` as [ARCH-R341](capability-contracts.md) says, ask `owner` again, and count the part claimed only once it answers `Ours`; the credential MUST be the plugin's minted secret, or, for a part claimed against an account outside the house, the secret declaring `lapses_s` the operator entered for it (`ARCH-R364`), and MUST NOT cross a call. |
| **ARCH-R329** | The core MUST ask `claim` of every service speaking `owner.claim@1` at install's first run and on every seed, waiting out `Settling` within its patience, MUST report a part `Open` after a claim it recorded as drift and a part `Theirs` as refused naming the plugin's secret, MUST ask the operator for the code a part claimed against an account outside the house takes where that part is `Open` and no code entered within its `lapses_s` is held, and MUST report it `Open` naming that code where the operator gives none, at install as on a seed, MUST give such a part no household route through the front door and no member access through the identity source or the stream guard while `owner` answers anything but `Ours`, bringing them up on the seed whose claim makes it `Ours` and taking them down on one that finds it `Open` again, MUST ask `owner` of every speaker in one doctor check, and reset MUST put a claim back. |
| **ARCH-R982** | Whatever first starts a service `ARCH-R351` held back, the act that gives the last of what it waits for or a later start of a form that holds it, MUST, once that service answers its health, ask `claim` of every service speaking `owner.claim@1` that `fronts` it, before it asks any proof `ARCH-R958` says is owed, waiting out `Settling` within its patience as install's first run does. Where a part is `Theirs` after that claim, that start MUST report it as `ARCH-R329` reports it and leave it running. Where a part is still `Open` after that claim, or the claim fails, or the adapter asked does not answer, that start MUST stop again the service and each service it started with it, keep every value the operator gave, and refuse with `LIFE-18` (`UNCLAIMED_STOPPED`), naming the service, its adapter and why, with the remedy naming that the next start of a form that holds it claims it again once that cause is fixed, and that next start MUST start and claim it the same way; no start MAY leave running a part that it could not claim. A rehearsal of that act or that start MUST name the claim among what it would do. |
| **ARCH-R330** | `lemonfiber plugin record` MUST ask `claim` of a service whose adapter speaks `owner.claim@1` before any other case, handing a secret declaring `lapses_s` its `recorded_with` stand-in, so the claim of a part claimed against an account outside the house records the upstream's refusal of that code. |
| **ARCH-R364** | A `[[secret]]` declaring `lapses_s` MUST be entered by the operator, unshown, only at an act that asks `claim` of the part it claims while that part is `Open`, MUST reach the adapter fronting its service through `upstream` alone, and MUST be removed from the secret store and from `upstream.json` once that claim answers or once `lapses_s` seconds have passed since it was entered, whichever is first; the adapter MUST read the credential its upstream writes for itself after the claim from the configuration directory it shares ([ARCH-R339](plugin-manifest-service.md)), and that credential MUST NOT cross a call. |
| **ARCH-R382** | `owner.claim@1` MUST declare `claimed_by` from minor `1`, answering, for a part claimed against an account outside the house, that account's id at the outside service once `owner` answers `Ours`, and none before. It MUST answer `unsupported` for a part claimed with the plugin's own secret. |
| **ARCH-R960** | `owner.claim@1` MUST declare `opt_out` from minor `2`, which, for a part claimed against an account outside the house, asks the outside service under the token the part holds to opt that account out of each optional collection of the household's data it keeps, reads each back, and answers each it does not read back as held, by name, with the status and answer the outside service gave, never a token; it answers none where it reads every one back as held, and `unsupported` for a part claimed with the plugin's own secret. On Plex, `claim`, once plex.tv has exchanged the operator's code for the account's token, and `opt_out`, under the token Plex's preferences hold, MUST ask plex.tv `PUT /api/v2/user/privacy` with the form fields `optOutPlayback=1` and `optOutLibraryStats=1`, then `GET /api/v2/user/privacy`, and read an opt-out back as held only where that answer holds it `true`; a call that fails or an answer not holding both MUST NOT fail the claim, which writes the token as every claim does. The core MUST ask `opt_out` of every service speaking `owner.claim@1` from minor `2` whose `owner` answers `Ours`, once a claim makes it so and on every doctor run, MUST report each opt-out it answers as a doctor finding naming the part, the opt-out and the outside service's answer and saying in plain words that the account still shares that data, MUST report nothing for it where `opt_out` answers none, so a later run that reads both back clears the finding, MUST say so where a filler answers it `unsupported`, and MUST NOT call an opt-out held that `opt_out` did not read back. |
| **ARCH-R415** | From minor `1`, `indexer.pull@1` MUST declare `pull`, asking the curator to read its indexers again from every aggregator it already reads from, at once; seed MUST ask `pull` of a curator it finds already reading from the aggregator with a key, so an indexer added to the aggregator after the curator was told about it reaches the curator on the next seed, MUST NOT ask it in a rehearsal, MUST report the pair wired as before where the curator answers `unsupported`, and MUST report it unreached in the curator's own words where `pull` fails otherwise. |
| **ARCH-R331** | `owner.claim` and `indexer.pull` are facets: each MUST be asked by the core of every service that speaks it and MUST NOT be chosen among fillers, MUST be proved by its speakers' conformance, and has no substitute; a facet MUST be spoken and MUST NOT be provided, so it has no entry in the capability vocabulary, and a manifest naming one in `provides` MUST be refused by name. |
| **ARCH-R332** | `indexer.pull@1` MUST declare `aggregators`, listing the aggregators a curator reads its indexers from, and `add_aggregator`, adding one by name, address, protocol and key, the protocol being the aggregator's native API. |
| **ARCH-R333** | Where an indexer's app sync serves a curator's media, the core MUST tell the indexer about the curator; otherwise, and where the indexer answers `unsupported` to its app sync, it MUST tell a curator speaking `indexer.pull@1` about the indexer whose native API matches, and MUST leave the two unpaired where the curator answers `unsupported`; while it records, `lemonfiber plugin record` MUST answer the aggregator at the host the case names in its native API. |

## Related

- [ADR-0053](../../00-overview/decisions/0053-a-part-claimed-first-is-claimed-over-a-contract-and-an-indexer-source-is-pulled-over-its-own.md)
- [capability-contracts.md](capability-contracts.md): every other contract, how a contract is spoken, versioned and proven
- [capability-contracts-indexer-source.md](capability-contracts-indexer-source.md): the indexer source a curator is paired with
