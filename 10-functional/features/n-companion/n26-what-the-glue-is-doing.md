---
id: N26
title: What the glue is doing
kind: feature
area: N
audience: both
status: accepted
maturity: building
priority: P3
labels: [mobile, verification, observability, stats, ux]
requires: [N1, H1, H2, H3, H6, H8, K1]
relates: [N2, N3, N4, N8, N11, N12, N16, N24, H4]
---

# N26 — What the glue is doing

**Status:** Accepted · **Audience:** Both · **Area:** N — Companion

---

## Purpose

Area H is the automation people bolt onto a media stack by hand — cross-seeding,
announce-driven grabbing, quality-profile sync, library cleanup, playback
statistics — and [K1](../k-observability/k1-metrics.md) is the metrics pipeline
beside it. Five of the six share one rule: **they prove the wiring rather than
trusting it**, and a configuration that has not proven itself is *not yet
proven*, never *working*. Cleanup has a gate in its place — a dry run, then a confirmation.

That rule is the one a small screen loses first. An automation that is running
looks, from a phone, exactly like one that is working, and every one of these
fails by looking fine. So what this page asks of the app is mostly the same
thing each time: show the proof, keep *not yet proven* apart from *working*, and
offer the acts each feature makes reachable without a terminal.

Queue self-healing ([H5](../h-glue/h5-queue-selfheal.md)) is not here:
[N16](n16-nobody-was-looking.md) already shows what it would do and did
(`N16-R8` to `N16-R11`), and keeps its acts off the app (`N16-R12`).

## Behaviour

### One answer to whether it works, everywhere on this page

Five of these end their wiring with a proof against real data — a match for a
real local item, a real announce line through a test filter, a read-back of the
scores that were written, a known recent play queried back, a series present in
the store. The stack gives every one of them in one shape (`ARCH-R458`), and the
app words it the same way each time: *working*, *not yet proven*, or *can't tell*,
with when it was last checked and against what. *Running* is never shown in its
place, and *can't tell* is never shown as working.

### What the automation is doing

The operator has one screen for all of it, *What the automation is doing*. It
lists the automations this stack runs, as the stack lists them (`ARCH-R459`), each
with its answer to whether it works, and each opens its own detail: the matches, the
channels, the sync, the candidates, the statistics pipeline, the metrics. An
automation the stack does not run is not on it, not even as off: the screen is
about what this stack is doing, not a catalogue of what it could.

### Cross-seeding: a match is the data, not the name

A candidate is a match only when the files, sizes and pieces agree
([H1](../h-glue/h1-cross-seed.md)). A near-miss — an extra folder, a stray small
file — is a near-miss, and a partial match is partial with its missing pieces
named. Neither is added as a seed, and neither is counted as one here. An indexer
that failed during a pass is named as failed for that pass while the others go
on; a client credential that failed its proof halts additions, and the app says
additions are halted rather than that nothing was found.

The operator can start a search, list what it matched and run the proof from here.

### Announce-driven grabbing: a quiet channel and a dead one are different

Each announce channel has a connection state and an idle time
([H2](../h-glue/h2-autobrr.md)). A disconnected watcher looks like a quiet night
until a missed release proves otherwise, so the app shows both, per channel, and
never shows a disconnected channel as watching.

A filter that has matched nothing over its window is a dead rule until shown
otherwise. A filter at its grab cap is holding, not failing. A match whose
destination was unreachable is held, not dropped. Each is shown as itself. The
operator can reload filters, replay an announce line through them, and run the
proof from here.

The operator makes, changes, switches and removes filters here too. The limit is asked
with every filter and never filled in, and the app says that a change made in the
watcher's own screen is overwritten.

### Quality-profile sync: the preview is the decision, and the read-back is the result

A sync is previewed before it is applied — every create, update and, where
pruning is on, every removal, with the score it changes
([H3](../h-glue/h3-quality-sync.md)). The app shows the preview and applies only
the plan that was previewed. Afterwards, success is what the read-back confirmed,
instance by instance: a write the service accepted and the read-back did not
find is a failure, and another tool rewriting the same instance is a conflict,
not a reason to apply again.

Why a release scores as it does is asked by its title and whether it is a series
or a film. The answer is the curator's own: each custom format the release
matches with what its quality profile gives it, their total, and where that total
stands against the profile's minimum and cutoff. A release no profile scores is
said to be unscored, never scored zero.

### Library cleanup: the evidence travels with the candidate

A cleanup candidate is chosen from what the household watched and asked for, and
carries the rule that chose it, the room it gives back and the evidence behind it
([H6](../h-glue/h6-library-cleanup.md)). The app shows all three with each
candidate, and shows only the evidence the stack gave: a child's viewing is not
evidence the stack gives, and the app has no other source. A series is shown as
its members, each with its own evidence, never as one row to delete. A
confirmation covers the plan it was given; where the stack re-presents a plan
because the candidates changed, it is a new plan asking for a new confirmation.

[N12](n12-making-room.md) already forbids the app proposing a set, pre-selecting,
or acting on a threshold (`N12-R4`, `N12-R9`).

### Playback statistics: whose, and how sure

What was watched, by whom and how far through is the household's most personal
record ([H8](../h-glue/h8-stats.md)). Whose statistics a person may see is the
core's answer for the identity signed in, and the app holds no rule of its own
about it (`N3-R2`).

A member sees their own viewing history, in plain words: what they watched, when,
and how far through, with nothing about how it was gathered. They can hide it, and
show it again. The operator sees whether the statistics work — the pipeline's
answer on *What the automation is doing* — and never what anybody watched, and can
turn members' history off for the whole household, which stops it being kept as well
as shown; a member is then told, in plain words, that it is off. Deleting what was kept
is another act, with another yes, said beforehand to be for good. A device that reports no progress gives *unknown*, not
*watched* and not *unwatched*. Somebody with no recorded playback is said to have
none rather than shown an empty chart, and a history that begins where backfill
could not reach says where it begins (`N11-R1`).

What somebody watched is never in a notification and never drawn behind the
lock.

### Subtitles: the finder's own answer, and nothing the household sees

The subtitle finder ([H4](../h-glue/h4-subtitles.md)) proves its wiring the same
way, and the operator sees it as the stack answers it (`ARCH-R487`): the finder
the stack names, its state, the languages the household wants, each provider with
its state, and the proof. A provider that is rate-limited says until when, and one
unavailable or refused says why. Each item missing a wanted language is listed with
the languages it misses, and a stack missing none says so. Fetching now, for every
item or for one, and running the proof are offered from here, and a fetch shows what
it came to per item: what was placed, in which language and from which provider,
what was not found and why, or that the finder did not answer. An item is never
shown as having its subtitles where nothing was placed.

All of it is the operator's. A member is never shown the finder, a provider or a
fetch.

### Metrics: the pipeline's proof is shown here; the dashboards are not

The metrics pipeline proves three things: each target answered the core's last scrape,
each service's series are present in the store, and each curated dashboard's
panels resolve against real data ([K1](../k-observability/k1-metrics.md)). The
app shows each, per target and per dashboard, with the remedy for each failure.
A running exporter is not a healthy target, a service with no exporter is
unmonitored rather than covered, and scraping while the store cannot be written
is not a healthy pipeline. The retention bound and the projected growth of the store
are shown. Regenerating targets and dashboards, and running the proof, are
offered from here.

**The dashboards themselves are not drawn in the app.** The core answers each one
as data and the web surface draws it, from files generated from the stack's
definition (`K1-R4`). Drawing them here too would mean the app holding a second
copy of every panel's query, which drifts from the first the day a dashboard is
regenerated, and the app renders the core's answers rather than keeping copies
of its own (`N1-R1`). The app offers opening them on the web surface, by the
address the core gives for it; it never builds one.

## States

| State | Meaning |
|-------|---------|
| Not yet proven | Wired, and the proof has not held or has not run. Never shown as working or running. |
| Working | The proof held against real data, with when and against what. |
| Holding | A cap or an unreachable destination is holding matches. Not failing. |
| Near-miss | A cross-seed candidate that differs in layout. Not a match. |
| Previewed | A sync or cleanup plan shown. Nothing applied. |
| Conflict | Another tool wrote the same instance. Not re-applied. |
| Unmonitored | A service with no exporter. Not covered. |
| Can't tell | The stack could not tell whether it works, or the state could not be read. Never shown as working. |

## Edge cases

- **A cross-seed pass where one indexer drops mid-way.** That indexer is failed
  for the pass; the matches the others found stand.
- **A filter authored to match everything.** Still capped; the cap is shown
  holding rather than the filter shown as healthy.
- **A catalogue source unreachable during a sync.** Nothing was applied, and the
  instance is shown untouched rather than partly synced.
- **A cleanup item removed by hand before the plan ran.** Already gone, not a
  failed deletion.
- **A member with no recorded playback.** Said, not charted as zero.
- **A target inside the VPN namespace.** Its state is the core's scrape of it,
  across the path it is scraped on; it is not shown down for being inside the tunnel.

## Requirements

| ID | Requirement |
|----|-------------|
| **N26-R1** | Each automation MUST be shown with its proof as the stack gives it (`ARCH-R458`) — working, not yet proven, or can't tell, with when it was last checked and against what — and MUST NOT be shown as working, or as running, where the proof has not held (`H1-R8`, `H2-R6`, `H3-R5`, `H8-R2`, `K1-R14`). |
| **N26-R2** | The app MUST offer starting a cross-seed search, listing its matches and running its wiring proof (`H1-R14`). |
| **N26-R3** | A cross-seed near-miss and a partial match MUST each be shown as such, the partial one with its missing pieces, and neither MUST be counted as a match (`H1-R9`, `H1-R10`). |
| **N26-R4** | An indexer that failed during a pass MUST be named as failed for that pass, and a failed client credential MUST be shown as halting additions (`H1-R11`, `H1-R13`). |
| **N26-R5** | Each announce channel MUST be shown with its connection state and idle time, and a disconnected channel MUST NOT be shown as watching (`H2-R9`). |
| **N26-R6** | A filter that has matched nothing over its window, a filter holding at its cap, and a match held for an unreachable destination MUST each be shown as itself, and MUST NOT be flattened into healthy or failed (`H2-R7`, `H2-R11`, `H2-R13`). |
| **N26-R7** | The app MUST offer reloading filters, replaying an announce line through them, and running the wiring proof (`H2-R14`). |
| **N26-R8** | The app MUST offer previewing a quality-profile sync, showing every create, update and removal with its score change, and MUST offer applying only the plan that was previewed (`H3-R3`, `H3-R7`, `H3-R14`). |
| **N26-R9** | A sync MUST be shown as succeeded, instance by instance, only where the read-back confirmed it, and a conflict with another tool MUST be shown as a conflict (`H3-R4`, `H3-R10`, `H3-R11`). |
| **N26-R10** | A cleanup candidate MUST be shown with the rule that selected it, the space it reclaims and the evidence the stack gave, and the app MUST NOT show evidence from any other source (`H6-R2`, `H6-R9`). |
| **N26-R11** | A series or collection MUST be shown as its members, each with its evidence, and an item already removed by other means MUST be shown as already gone rather than as a failed deletion (`H6-R12`, `H6-R13`). |
| **N26-R12** | A confirmation MUST cover only the cleanup plan it was given; a plan the stack re-presents MUST be confirmed afresh, and a run with no candidates MUST be said to have none (`H6-R3`, `H6-R11`, `H6-R15`). |
| **N26-R13** | Whose playback statistics are shown MUST be the core's answer for the identity signed in, and the app MUST NOT hold a rule of its own about it (`H8-R4`, `N3-R2`). |
| **N26-R14** | Completion a device did not report MUST be shown as unknown, a person with no recorded playback MUST be said to have none, and where backfill is unavailable the app MUST say where the history begins (`H8-R3`, `H8-R8`, `H8-R13`, `N11-R1`). |
| **N26-R15** | What somebody watched MUST NOT appear in a notification or in anything drawn while the app is locked (`H8-R5`, `N4-R10`, `N4-R24`). |
| **N26-R16** | The metrics pipeline MUST be shown per target and per dashboard as up, series present and rendering, each failure with its remedy; a service with no exporter MUST be shown as unmonitored, and scraping while the store cannot be written MUST NOT be shown as healthy (`K1-R5`, `K1-R6`, `K1-R7`, `K1-R11`, `K1-R12`). |
| **N26-R17** | The metrics store's retention bound and projected growth MUST be shown (`K1-R9`). |
| **N26-R18** | The app MUST offer regenerating scrape targets and dashboards, and running the pipeline proof (`K1-R13`). |
| **N26-R19** | The app MUST NOT draw the metrics dashboards or their series, and MUST say that they are drawn on the web surface; it MUST offer opening them there by the address the core gives, and MUST NOT construct one. Drawing them would hold a second copy of every panel's query (`K1-R4`), and the app renders the core's answers rather than copies of them (`N1-R1`). |
| **N26-R20** | The operator MUST have one screen, *What the automation is doing*, listing the automations the stack runs (`ARCH-R459`) and no other, each with its proof and each opening its own detail; an automation the stack does not run MUST NOT be shown, not even as off. |
| **N26-R21** | A member MUST be shown their own viewing history in plain words — what they watched, when, and how far through — with nothing technical, and MUST be offered hiding it and showing it again (`H8-R15`, `H8-R17`, `ARCH-R460`). |
| **N26-R22** | The operator MUST be shown whether the playback statistics work and MUST NOT be shown what any member watched (`H8-R15`), and MUST be offered turning members' viewing history off, saying that while it is off no member's history is kept or shown and that what was kept before is not deleted (`H8-R16`); MUST be offered deleting what was kept as an act apart from it, saying before the yes how many plays go and that it cannot be undone (`H8-R18`); where it is off, a member MUST be told so in plain words. |
| **N26-R23** | The operator MUST be shown the subtitle finder as `GET /api/subtitles` answers it (`ARCH-R487`): the finder the stack names, its state (not set up, no language profile, not yet proven, ready, fetching, complete or degraded), the languages wanted, each provider with its state, whether it is in use, paid and needs an account, a rate-limited provider with until when and an unavailable or refused one with why, and the wiring's proof as `N26-R1` shows it; the finder MUST NOT be shown as working where its proof has not held (`ARCH-R458`). |
| **N26-R24** | Each item missing a wanted language MUST be shown, as the stack names it, with the languages it misses, and a stack missing none MUST be said to miss none (`ARCH-R487`). |
| **N26-R25** | The app MUST offer fetching subtitles now, for every item missing a language and for one item, and running the wiring proof (`ARCH-R485`, `ARCH-R487`); a fetch MUST be shown per item as what was placed, with its language and provider, what was not found, with why, or that the finder did not answer, with why, and an item MUST NOT be shown as having its subtitles where nothing was placed. |
| **N26-R26** | The subtitle finder's screen and its acts MUST be the operator's alone: no member screen reaches them, and no member is shown a finder, a provider or a fetch (`ARCH-R487`). |
| **N26-R27** | The operator MUST be offered entering a release's title and choosing a series or a film, and MUST be shown that release's score as `GET /api/quality` explains it (`ARCH-R480`, `ARCH-R481`): the curator and the quality profile that score it, each custom format it matches with the score the profile gives it, their total, the profile's minimum and cutoff, and whether the total is below the minimum, taken, or at the cutoff. A release no profile scores, or one the curator could not be asked about, MUST be said to be so, with why where the stack says why, and its total MUST NOT be shown as though it were scored. The explanation MUST be the operator's alone: no member screen reaches it. |
| **N26-R28** | The app MUST offer the operator, and no member, making, changing, switching and removing a filter (`H2-R15`, `ARCH-R1089`), choosing from the trackers, destinations and values the stack names. It MUST ask for the limit with every filter, `day` chosen and the number left empty, and MUST NOT send one without it. Beside the limit of a filter lemonfiber did not make it MUST say that a burst of matches can pass it, and beside a filter lemonfiber made that a change in the watcher's own screen is overwritten. Before the first save of a filter lemonfiber did not make it MUST say that a copy is made that is lemonfiber's own, that the original is switched off and stays in the watcher's own screen, and how many of its settings do not come along (`ARCH-R1088`). A filter without a limit MUST be marked as having none, one lemonfiber did not make MUST be shown as such, filters held because what counts for them is not running MUST be shown as grabbing nothing, with why, and removing one MUST ask a yes. |

## Notes

**The contract serves part of this.** `GET /api/automations` lists what a stack
runs, each with its proof in one shape (`ARCH-R458`, `ARCH-R459`); `GET /api/quality`
and `quality-sync` serve the quality sync, and `GET /api/quality` asked with a release
and a media type explains that release's score (`ARCH-R480`, `ARCH-R481`); and `GET /api/subtitles`,
`subtitles-fetch` and `subtitles-prove` serve the subtitle finder (`ARCH-R487`).
Nothing names a cross-seed match, an announce channel, a cleanup candidate, a
playback or a metric. Every row that needs one of those waits on the contract, and
`N1-R17` stops the work until it carries what the row needs. Nearby envelopes are
not substitutes:

| Feature | Nearest envelope | Why it does not answer |
|---|---|---|
| `H1` | `stop-seeding` | One torrent's standing and ratio. Nothing about matches, near-misses or the proof |
| `H2` | — | Nothing |
| `H3` | `quality`: `customised`, `overwritten` | The preset's configuration and whether it was hand-edited. No diff of custom formats or scores, no read-back |
| `H6` | `space` | Candidates for reclaiming room by standing. Not chosen from watch data, and no rule or evidence |
| `H8` | `history` | The record of changes to the stack, not of playback |
| `K1` | `dashboard.telemetry` | Whether the dashboard screen is current. Not a metric, a target or a series |

`N26-R19` is the one exclusion on this page, and it is written as one because
parity is otherwise the rule (`N1-R2`). The pipeline's *proof* is offered here in
full; the *dashboards* are a bundled service's own screens, which no lemonfiber
surface draws.

## Related

- [N1](n1-companion-app.md) — parity, and rendering the core's answers
- [N12](n12-making-room.md) — removal, and what the app may not propose
- [N16](n16-nobody-was-looking.md) — queue self-healing
- [N11](n11-the-record.md) — a record's horizon
- [N3](n3-household-companion.md) — what a member sees
- [N4](n4-native-integration.md) — notifications and the lock
- [N24](n24-choosing-and-trying.md) — choosing a quality preset
- [H1](../h-glue/h1-cross-seed.md), [H2](../h-glue/h2-autobrr.md), [H3](../h-glue/h3-quality-sync.md), [H6](../h-glue/h6-library-cleanup.md), [H8](../h-glue/h8-stats.md) — the glue
- [K1](../k-observability/k1-metrics.md) — metrics and dashboards
- [The automations' contract](../../../20-architecture/contracts/web-api-the-automations.md) — the proof's one shape, and what a member watched
