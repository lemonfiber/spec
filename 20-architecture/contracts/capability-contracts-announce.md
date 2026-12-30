# Contract: announce-driven grabbing

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks of an announce
watcher, the filler of `release.announce`, how its channels, filters and held matches are read,
how an announce line is replayed without a grab, and how the wiring is proved against a real
line ([H2](../../10-functional/features/h-glue/h2-autobrr.md)). Its requirements are listed under
[Requirements](#requirements) below.

## Wiring it

`use_destinations` takes every download client and curator the watcher may deliver to, by name,
the protocol it speaks, host, port and credential, and a curator with the media it files, the
list replacing what the watcher holds; it takes `dry_run` and answers `unchanged`, `changed` or
`on-restart`, the last where the watcher takes it up only once it starts again, changing nothing
given `dry_run`. The core restarts the watcher where it answers `on-restart`, and settles it on every wiring pass, so the operator copies no credential between web
interfaces (`H2-R2`). Each tracker's announce key is the operator's, entered once as a secret
setting of the watcher's plugin, which the adapter writes into the watcher.

## What it is watching

`channels` answers each announce channel the watcher is configured for, by its network and its
name, with the tracker it announces, `connected` or `disconnected`, and the instant it last
delivered a line, or none (`H2-R9`). `filters` answers each filter by name: whether it is
enabled, the destination it delivers to, its cap as grabs per window with the window's length,
or none, the grabs inside the window now, whether it holds at its cap, and the instant it last
matched, or none (`H2-R7`). `held` answers each match held, with its filter, its release, and
why: `capped`, or the destination that did not answer, with why (`H2-R13`). A watcher that
refuses a line at its filter's cap rather than holding it answers no match `capped`, and its cap
is read from `filters` alone. `unparsed` answers how many lines the watcher recorded as unparsed
and skipped since it started (`H2-R10`).
`destinations` answers each download destination's credential, `accepted` or `refused` with why,
by the name `use_destinations` gave it.

A filter that matched nothing over the silence window is `silent`, so a dead rule is seen
(`H2-R11`). The window is `LEMONFIBER_ANNOUNCE_SILENCE_DAYS`, seven days where none is recorded.

## Replaying a line

`reload` reads the filters again and answers those loaded. `replay` takes an announce line, the
tracker it was announced on and, optionally, one filter, and answers the decision the watcher
makes of it: the one filter that caught it, two catching it resolving to one (`H2-R12`), or for
each filter why it did not, or `unparsed`. It grabs nothing, ever: a replay is a question about
the filters, and a grab nobody watched arrive could breach a cap the line already counted
against (`H2-R7`, `H2-R8`). A watcher that cannot decide a line without grabbing it answers
`replay` `unsupported`.

## Proving it

`test_line` takes a tracker and runs a known announce line of it, one the watcher's own
definition of the tracker carries, through a filter of the test's own that wants that release,
grabbing nothing, and answers the line, the test's filter and the decision. It waits for no real
match and needs none of the operator's filters, so the core runs the proof by itself at the end of
every wiring pass, and again at each hourly wake while it does not hold. The core holds the proof
`working` only where the upstream answers, every destination is accepted, a tracker is set up and
each tracker's line is caught by the test's filter (`H2-R5`); anything short of that is
`unproven`, saying which, and never ready (`H2-R6`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R527** | `release.announce@1` MUST declare `channels`, `filters`, `held`, `unparsed` and `destinations` from minor `0`, beside `use_destinations` (`ARCH-R551`): `channels` answering each announce channel by its network and name, with the tracker it announces, `connected` or `disconnected`, and the instant it last delivered a line, or none; `filters` answering each filter by name, whether it is enabled, its destination, its cap as grabs per window with the window's length in seconds or none, the grabs inside the window now, whether it holds at its cap, and the instant it last matched or none; `held` answering each match held with its filter, its release, and `capped` where the watcher holds a match at its filter's cap, or the destination that did not answer with why, a watcher that refuses a line at its filter's cap rather than holding it answering no match `capped` and its cap read from `filters` alone; `unparsed` answering how many lines it recorded unparsed and skipped since it started; and `destinations` answering each download destination's credential, `accepted` or `refused` with why, by the name `use_destinations` gave it. |
| **ARCH-R528** | `release.announce@1` MUST declare `reload` and `replay` from minor `0` and `test_line` from minor `1`: `reload` reading the filters again and answering those loaded; `replay` taking an announce line, the tracker it was announced on and an optional filter, and answering the decision, the one filter that caught it, or for each filter why it did not, or `unparsed`, grabbing nothing and holding no cap against it, and answering `unsupported` where the watcher cannot decide a line without grabbing; and `test_line` taking a tracker and running a known announce line of it through a filter of the test's own that wants the release the line names, answering the line, that filter and the decision, or none where the watcher knows no line of that tracker, grabbing nothing, holding no cap against it, and leaving the operator's filters as they are. `last_matched` MUST leave `release.announce@1` without a new major (`ARCH-R211`). |
| **ARCH-R529** | The core MUST answer a filter `silent` where it is enabled and has matched nothing over the silence window, the days the operator records in `LEMONFIBER_ANNOUNCE_SILENCE_DAYS`, a whole number from 1 to 90, and seven where none is recorded, refusing a value outside that with a message naming the setting; a filter loaded less than a window ago MUST be judged from when it was loaded. |
| **ARCH-R530** | The core's proof of announce-driven grabbing MUST read `ready`, `destinations` and `channels`, ask `test_line` of each tracker the channels announce, and answer `working` only where the upstream answers, every destination is `accepted`, a tracker is set up and each tracker's line is caught by the test's filter; otherwise `unproven`, saying which did not hold, no tracker being set up included, and `unknown` where they could not be asked. A watcher that declares no minor `1` MUST be asked none of it and MUST read `unproven`, saying that it cannot be tested yet and which operation it does not declare. The core MUST run it by itself at the end of every wiring pass that is not a rehearsal, and at each hourly wake while it is not `working`, waiting for no real match. The automation's state MUST be `unproven` while the proof is not `working`, never `ready`; `disconnected` where no channel is connected; `degraded` where a channel is disconnected or a destination refused; `holding` where a filter holds at its cap; `watching` where a channel delivered a line in the last hour; and `ready` otherwise. |
| **ARCH-R531** | A filler whose watcher cannot decide a line without grabbing MUST answer `replay` and `test_line` from a decider beside it: a second instance of the watcher holding no download destination and reaching nothing outside the stack, its announce network kept enabled and unreachable so it never opens a second connection to a tracker, holding the operator's indexers and filters mirrored in the plugin's own state with every filter's actions replaced by one call back to the adapter naming the filter. The replay MUST be bounded in time, a line no filter called back for within the bound answering that no filter caught it; and a test MUST prove that a line a filter matches reaches no download client. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H2](../../10-functional/features/h-glue/h2-autobrr.md) — announce-driven grabbing
- [The web API's automations](web-api-the-automations.md) — the read and the actions that serve it
