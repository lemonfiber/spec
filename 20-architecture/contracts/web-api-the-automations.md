# Contract: the web API's automations

**Status:** Accepted

Part of the [web API contract](web-api.md): the automations a stack runs beside its services
(cross-seeding, announce-driven grabbing, quality-profile sync, library cleanup, playback
statistics and the metrics pipeline), the one answer each gives to whether it works, and what a
member is answered of their own viewing. The requirements it describes are listed with the rest
of the contract's, under [Requirements](web-api.md#requirements), but for those
[below](#requirements).

## One answer to whether it works

Each of these proves its wiring against real data rather than trusting it
([H1](../../10-functional/features/h-glue/h1-cross-seed.md),
[H2](../../10-functional/features/h-glue/h2-autobrr.md),
[H3](../../10-functional/features/h-glue/h3-quality-sync.md),
[H6](../../10-functional/features/h-glue/h6-library-cleanup.md),
[H8](../../10-functional/features/h-glue/h8-stats.md),
[K1](../../10-functional/features/k-observability/k1-metrics.md)). What each proves differs;
the answer it gives does not. Every read of an automation carries `proof` in one shape, the
same type in the artefact for all six, so a client words it once and an automation added later
is worded the same way:

```json
{ "state": "unproven", "checked": 1795563600, "against": "the sonarr instance",
  "why": "the scores written were not read back" }
```

`state` is `working` where the proof held against real data, `unproven` where it has not held
yet, and `unknown` where it could not be told. `checked` is the instant the proof last ran, and
is absent where it never has. `against` names what it ran against: the local item, the announce
line, the instance, the session or the target. `why` says, in the operator's words, why one is
not `working`, and is absent where it is (`ARCH-R458`).

A proof that has not run is `unproven`, not `unknown`: nothing has shown it works, and that is
something the stack can tell. `unknown` is the stack being unable to tell at all, a proof that
could not be run or read, and is never shown as working.

## What the automation is doing

```
GET /api/automations
```

The `automations` envelope `lemonfiber automations --json` prints: each automation this stack
runs, by what it runs, with `kind` (`cross-seed`, `announce`, `quality-sync`, `cleanup`,
`playback-stats` or `metrics`), its `name`, and its `proof`. An automation the stack does not
run is not listed, not even as off: a list of everything that could be is a list mostly of
things the operator never chose. A stack runs quality-profile sync wherever a filler of
`quality.sync` is settled, Recyclarr or Configarr, and the list names it by that filler's
service id; until a read-back of the scores it wrote has run (`H3-R4`), its proof is
`unproven`, saying nothing has read them back yet. It is the operator's: an operator session and a key whose
scope reaches reads are answered, and a member session and a key scoped to a member are
refused (`ARCH-R459`).

## Cross-seeding and announce-driven grabbing

```
GET /api/cross-seed     POST /api/actions/cross-seed-search     POST /api/actions/cross-seed-prove
GET /api/announce       POST /api/actions/announce-reload       POST /api/actions/announce-replay
                        POST /api/actions/announce-prove
                        POST /api/actions/announce-filter-save
                        POST /api/actions/announce-filter-switch
                        POST /api/actions/announce-filter-remove
```

Each automation has its own read beside `/api/quality`, and `/api/automations` stays the
one line each. `/api/cross-seed` answers the state, the proof, the last pass with each
indexer it asked, what it matched for each local item, and whether the torrent client's
credential is taken or additions are halted (`ARCH-R514`). A search starts a pass and
answers at once, so a pass hours long is read rather than waited on; a dry run adds
nothing and reads `would-add` (`ARCH-R515`). `/api/announce` answers the state, the
proof, each channel with how long it has been quiet, each filter with its cap and
whether it is `capped` or `silent`, each match held, and the lines left unparsed, none
of them folded into healthy or failed (`ARCH-R516`). A replay answers the decision and
never grabs (`ARCH-R517`). The three filter actions make, switch and remove the filters
lemonfiber keeps, each saved only with a limit, and are the operator's session alone
(`ARCH-R1089`). Both reads, and the actions beside them, are the operator's, and each is
refused with `AUTOMATION.NOT_RUN` where the stack does not run the automation: what a
stack does not run is not listed, and asking for it is not asking for a read that does
not exist (`ARCH-R518`). What the core asks of the tools behind them is on [the
cross-seeding page](capability-contracts-cross-seed.md) and [the announce
page](capability-contracts-announce.md).

## Playback statistics

```
GET /api/playback-stats     POST /api/actions/playback-stats-backfill
                            POST /api/actions/playback-stats-prove
                            POST /api/actions/playback-stats-forget
```

`/api/playback-stats` answers the operator whether the record of viewing works and nothing of
what anybody watched: the state (`unconfigured`, `verifying`, `ingesting`, `backfilled`,
`forward-only` or `degraded`), the proof, whether the recorder is hosted, when a session was last heard, the backfill's horizon
and how far it has come, how many days are kept, and each day's totals of plays and hours, which
name nobody (`H8-R14`, `H8-R15`, `ARCH-R537`). A backfill is asked of the recorder, answered at
once and read, never waited on; the proof queries the most recent play back from the core's own store.
Forgetting deletes the viewing history kept per member and keeps the totals: without `confirm` it
deletes nothing and answers how many plays would go (`H8-R18`). All four are the operator's, as
`lemonfiber playback-stats show`, `backfill`, `prove` and `forget` are (`ARCH-R538`).

## Library cleanup

```
GET /api/cleanup        POST /api/actions/cleanup-plan      POST /api/actions/cleanup-apply
                        POST /api/actions/cleanup-prove
```

`/api/cleanup` answers the state, the proof, the plan last drawn with each candidate's space,
rule and evidence, which names nobody, and what the last apply removed, kept or found already
gone (`H6-R2`, `H6-R12`). `cleanup-plan` draws a plan and answers it with its id; `cleanup-apply`
takes that id, draws the plan again and removes only where nothing changed, refusing with
`CLEANUP.PLAN_CHANGED` and the plan as it stands where anything did (`H6-R3`, `H6-R11`), and
refusing with `CLEANUP.HELD` while the operator holds cleanup (`ARCH-R543`). All four
are the operator's, as `lemonfiber cleanup show`, `plan`, `apply` and `prove` are (`ARCH-R544`).

## The metrics pipeline

```
GET /api/metrics                        POST /api/actions/metrics-regenerate
GET /api/metrics/dashboards/{name}?…    POST /api/actions/metrics-prove
```

`/api/metrics` answers the state, the proof, each target as `up`, `down` or `unmonitored` with
the series it declares that are missing, each dashboard with the panels that resolve nothing,
whether a renderer is settled and whether what it holds has drifted, the days kept, the bytes
held and the projected growth (`K1-R5` to `K1-R12`, `ARCH-R549`). `/api/metrics/dashboards/{name}`
answers one dashboard as data, each panel with its series over `range`, whole seconds from 300 to
the days kept and 86400 where none is given, at most 500 points a series, for the web surface to
draw (`ARCH-R547`). Regenerating writes the targets and the dashboards again from the stack's
definition and puts back what was changed by hand; the proof runs the pipeline's checks. All four
are the operator's, as `lemonfiber metrics show`, `regenerate` and `prove` are (`ARCH-R550`).

## What a member watched

```
GET /api/watched        POST /api/actions/watched-hide
```

`/api/watched` answers a member session, and a key scoped to a member, with that member's own
viewing history and nobody else's: each title, when it was watched and how far through, in the
household's words, and `begins`, where the record's history begins. It is refused to an operator session and to a `read` or `act` key, because
the operator is answered whether the statistics work, on `/api/automations`, and never what
anybody watched (`H8-R15`). Where the operator has turned members' history off with
`LEMONFIBER_MEMBER_HISTORY`, nothing is kept per member while it is off, and it answers that
it is off and lists nothing, what was kept before included (`H8-R16`).

`watched-hide` takes `hidden`, `true` or `false`, and is taken from a member session alone. While
a member's history is hidden, `/api/watched` answers them that it is hidden and lists nothing,
until they show it again (`H8-R17`, `ARCH-R460`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1089** | `POST /api/actions/announce-filter-save` MUST take a filter whole and the id of the one it replaces, or none for a new one, with the revision `GET /api/announce` gave that one, and, where that is one lemonfiber did not make, a `confirm` without which it answers `takes-over` with what `ARCH-R1088` says before the yes and keeps nothing; `announce-filter-switch` an id, that revision and whether it is on; and `announce-filter-remove` an id, that revision and a `confirm` without which it answers `unconfirmed` and removes nothing. Each MUST take `dry_run`, answer the warning of `ARCH-R1087` as a field of its own, on a rehearsal too, refuse as `ARCH-R1087` and `ARCH-R1088` say, a filter that is gone with `ANNOUNCE.NO_SUCH_FILTER`, and answer the `announce` envelope with the filter as the watcher then holds it, or with why it is kept and not yet handed over. `lemonfiber announce filter show`, `add`, `edit`, `on`, `off` and `remove` MUST do the same, `edit` taking a condition away as well as giving one. All three MUST be taken from an operator session alone, and refused to a member session and to every key. |

## Related

- [The web API](web-api.md) — the contract this page is part of
- [Playback statistics](capability-contracts-playback.md) — the record these reads answer from
- [Library cleanup](capability-contracts-cleanup.md) — how candidates are chosen and removed
- [Metrics](capability-contracts-metrics.md) — what is scraped, kept and drawn
- [N26](../../10-functional/features/n-companion/n26-what-the-glue-is-doing.md) — the companion's screens for these
