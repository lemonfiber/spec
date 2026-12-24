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
the last of what it waits for or the next start of a form that holds it, runs one routine:
start it with what starts beside it, wait for each to answer its health, ask `claim` of every
speaker fronting it, then ask the proofs it owes. A part somebody else holds is reported and
left as it is. A part that start could not claim is stopped again, since a part nobody claimed
answers whoever on the network registers first: a settings change refuses as `LIFE-18`, a
form's start names it under `unclaimed` and leaves the rest of the form running, and the next
start of a form that holds it tries again. A part found running and not lemonfiber's is taken
through the same routine by the next start that addresses it. A seed or a reset whose claim
leaves a part still open is stopped the same way and reports the claim as failed; the seed or
the reset then fails, and `LIFE-18` stays the refusal of a start. A part claimed against an account outside
the house that still waits for the operator's code is stopped the same way on a seed or a
reset, and left running at install, an install `up` performs included; a later start stops it.
A part lemonfiber recorded as claimed whose adapter cannot confirm who holds it within the
patience is left running and named as one that could not be checked, by a start, a seed or a
reset alike, and its record is kept; a seed or a reset still fails. One unresponsive adapter
never takes a long-claimed service down at boot, on an update or on a seed. Where stopping a part it could not claim fails too, so
that the part is still running, the act, the start, the seed or the reset raises `LIFE-19`
instead, naming why it could not be stopped. Trackarr is such a part: it waits for its announce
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
| **ARCH-R329** | The core MUST ask `claim` of every service speaking `owner.claim@1` at install's first run and on every seed, waiting out `Settling` within its patience, MUST report a part `Open` after a claim it recorded as drift, stopping it again as `ARCH-R982` says where that claim leaves it so, and a part `Theirs` as refused naming the plugin's secret, MUST ask the operator for the code a part claimed against an account outside the house takes where that part is `Open` and no code entered within its `lapses_s` is held, and MUST report it `Open` naming that code where the operator gives none, at install as on a seed and a reset, leaving it running at install, an install a start performs included, and stopping it again on a seed or a reset, or a later start, as `ARCH-R982` says, MUST give such a part no household route through the front door and no member access through the identity source or the stream guard while `owner` answers anything but `Ours`, bringing them up on the seed whose claim makes it `Ours` and taking them down on one that finds it `Open` again, MUST ask `owner` of every speaker in one doctor check, and reset MUST put a claim back. |
| **ARCH-R982** | A first start of a service is a start that starts or addresses a service `ARCH-R351` held back, or one owed a proof under `ARCH-R958`, once nothing it waits for from the operator is missing: the act that gives the last of what it waits for, where `ARCH-R980` lets that act start it, or else the next start of a form that holds it, which is `up`, `start`, the streamed start, the start at login or a scheduled start. A service is first-started where either it is owed a proof or a service speaking `owner.claim@1` that `fronts` it finds its part `Open`, and either it was not running before that start or that start addresses it while a service speaking `owner.claim@1` that `fronts` it finds its part anything but `Ours`, so a part left running unclaimed is claimed or stopped by the next start that addresses it. Where a part lemonfiber recorded as claimed (`ARCH-R329`) is brought up or addressed by a start, or claimed by a seed or a reset, and its holder cannot be confirmed within the patience, its adapter answering an error, answering that it is unavailable or still `Settling` when the patience runs out, or not able to be asked, that start, seed or reset MUST leave it running, MUST NOT change that record, and MUST name it in its report as one it could not check, with its service, its adapter and why; a start MUST NOT refuse for it, and a seed or a reset MUST report its claim as one it could not check, a wiring that failed, and MUST exit non-zero as a failed seed does, never as `LIFE-18` or `LIFE-19`; such a part is stopped only where it answers `Open` and the claim then fails. lemonfiber MUST change its record of a part to one that is not lemonfiber's only on a definite answer, `Open` or `Theirs`, and never on one it could not confirm. A part lemonfiber has not recorded as claimed whose holder cannot be confirmed is not held, and is stopped as this requirement says. An answer that the adapter is unavailable is never final: the start waits within the patience as it waits out `Settling`. Where a start performs an install (`ARCH-R298`), that start MUST NOT judge again a part the install left `Open` awaiting the code an account outside the house takes: `ARCH-R329` governs it as at any install; any later start, seed or reset that finds it `Open` with no code given MUST stop it as this requirement says, naming the code. Every first start MUST run one routine: start the service with each service `ARCH-R979` starts with it, owed services among them; wait, within install's patience, until each answers its health; ask `claim` of every service speaking `owner.claim@1` that `fronts` one of them, waiting out `Settling` as install's first run does; then ask every proof `ARCH-R958` says is owed. Where a part is `Theirs`, the start MUST report it as `ARCH-R329` does and leave it running. Where a part is still `Open`, its claim failed, or its adapter did not answer, other than a part lemonfiber recorded as claimed whose holder it could not confirm, the start MUST stop again that service and each service it started with it and MUST keep every value the operator gave; a settings change or a secret entered MUST then refuse as `LIFE-18` (`UNCLAIMED_STOPPED`) where every such service was stopped, naming the service, its adapter and why, with the remedy naming that the next start of a form that holds it claims it again once that cause is fixed; a start of a form MUST name each such service, its adapter and why in its report's `unclaimed`, MUST leave every other service of the form running, and MUST exit as `LIFE-18` does where every such service was stopped. Where stopping any such service fails too, so that a part lemonfiber could not claim is still running, the act or the start MUST raise `LIFE-19` (`UNCLAIMED_RUNNING`) in place of `LIFE-18` and exit as a failure, naming each such service, its adapter, why it could not be claimed and why it could not be stopped (`unstopped`), and `LIFE-18` MUST be raised only where every such part was stopped. The next start of a form that holds a service stopped unclaimed MUST be a first start of it again. Where a claim lemonfiber asks outside a first start, as a seed or a reset asks one, leaves a part still `Open`, or leaves a part lemonfiber has not recorded as claimed held by neither lemonfiber nor somebody else once `Settling` has been waited out within its patience, still `Settling` or its adapter not answering, whether `claim` answered it held, asked for the upstream to be started again, went unanswered or was refused, or a seed or a reset finds a part claimed against an account outside the house still `Open` because the operator gave no code, so that no claim is asked (`ARCH-R329`), lemonfiber MUST stop that service again with each service `ARCH-R979` starts with it and MUST report the claim as failed, saying why; a seed or a reset MUST then exit non-zero as a failed seed does, and never as `LIFE-18`, which stays the refusal of a start; the reset's offer (`C9-R16`) MUST name each part it could not claim back, a reading of it that names one MUST change nothing and exit as a reading with reverts pending does, and a reset whose parts it could not claim back differ from the offer it was given MUST be refused as one whose offer moved (`STACK-13`); where stopping it fails too, a seed or a reset MUST raise `LIFE-19`, naming the service and why it could not be stopped. Install's first run stops no part a claim leaves unheld: there `ARCH-R329` alone applies. No start, seed or reset MAY leave running a part it found unclaimed and could not claim; a part lemonfiber recorded as claimed whose holder it could not confirm was not found unclaimed, and the part an install a start performed left awaiting its code is governed by `ARCH-R329`. A rehearsal of any of these MUST name each claim and each proof it would ask, and MUST ask none. |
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
