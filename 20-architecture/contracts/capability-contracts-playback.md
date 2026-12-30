# Contract: playback statistics

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): what the core asks a media server
of what is played on it, how the core records each member's viewing in its own store and
reconciles the devices that report it badly, what it keeps while members' history is off or a
member has hidden theirs, and how the record is proved against real data
([H8](../../10-functional/features/h-glue/h8-stats.md)). Its requirements are listed under
[Requirements](#requirements) below.

## What the media server is asked

The core records viewing history itself; no statistics service stands between it and the media
server. `media.serve` declares two reads from minor `11`. `sessions` answers each session
playing now: the session's id, the account it plays under, the item, the position and the
runtime, whether it is paused, and the device and client. `played` answers a page of the plays
the server's playback reporting holds since an instant, oldest first, or that the server keeps
no such reporting. A filler that does not declare minor `11` is recorded from nothing, and the
statistics read `unconfigured`, saying the media server does not answer what is played on it.

## The record

The core asks `sessions` every 30 seconds while a filler of `media.serve` is settled, and keeps
what it hears in its own walled store, beside nothing any service holds (`H8-R1`, `H8-R6`).
The asking is a job: `lemonfiber playback-stats record`, which the machine's service manager
hosts once it is installed with `lemonfiber hosting install playback`, and which checks in at
each wake under `lemonfiber:job:playback`
([ADR-0062](../../00-overview/decisions/0062-a-job-checks-in-to-the-outside-watcher-over-its-contract.md)).
Where nothing hosts it, nothing is recorded, and the statistics say the recorder is not hosted
rather than read as a household that watched nothing (`B10-R16`). The store is one file a day
in lemonfiber's own data directory, holding that day's plays by session id and its totals,
listed by `lemonfiber stored` and removed by `lemonfiber forget`.
One session id is one play, however often it is heard and whichever client repeats it, so a
duplicated or overlapping session is never counted twice (`H8-R9`). A session paused longer
than ten minutes counts no time after the first ten, so a pause left open does not read as
hours of viewing (`H8-R10`). A play's completion is the furthest position heard over the
runtime, `finished` from 90 % on, and `unknown` where the device reported no position at all,
never assumed watched or unwatched (`H8-R7`, `H8-R8`).

Backfill asks `played` a page at a time from the oldest play the core does not yet hold, one
page every few seconds, so years of history never block or exhaust the host, and a backfill
stopped part-way resumes where it stopped (`H8-R3`, `H8-R11`). The recorder backfills between
its wakes until it holds the newest play; asking for a backfill has it look again at its next
wake, as after the server's playback reporting was turned on. Where the server keeps no
playback reporting, the statistics read `forward-only`: only what was heard since the core
began listening is held, and the horizon says so rather than a history that begins quietly in
the middle (`N11-R1`).

What is kept is kept for `LEMONFIBER_PLAYBACK_KEEP_DAYS`, a whole number from 1 to 3650 and 365
where none is recorded; each play, and each day's total, goes once it is older than that, a
day's file going whole.

## Whose it is

Each play is kept under the member whose account it played under (`H8-R4`). A member's own
history is theirs alone; the operator is answered whether the record works and no title anybody
watched (`H8-R15`). Where `LEMONFIBER_MEMBER_HISTORY` is `off`, the core keeps nothing per
member: each play is counted into a day's totals that name nobody, and every play kept per
member before stays as it was, answered to nobody, until it goes with its age or the operator
deletes it (`H8-R16`). Deleting takes the member and the item off every play kept, leaving each
day's totals, and asks a yes of its own (`H8-R18`). A member who hides
theirs is answered none of it, and nobody else is either, until they show it again; what is
hidden is still kept and still counted into the totals (`H8-R17`). A child's plays are kept
under the same rules as an adult's and are never answered to anybody but that child (`H8-R5`).

## The proof

The proof queries back from the core's own store the most recent play it recorded, by its
session id, and holds its item and account against what `sessions` or `played` said of it
(`H8-R2`). It is `working` where they agree, `unproven` until a play has been recorded, saying
so, and `unknown` where the store or the media server could not be asked.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R533** | `media.serve@1` MUST declare `sessions` from minor `11`, answering each session playing now with its id, the account it plays under, the item, the position and the runtime where the server reports them, whether it is paused, and the device and client; and `played` from minor `11`, taking an instant and how many at most and answering the plays the server's playback reporting holds since that instant, oldest first, each with the account, the item, when it started, the furthest position and the runtime where reported, and the device, or answering that the server keeps no playback reporting. |
| **ARCH-R534** | The core MUST record viewing history in its own walled store, asking `sessions` every 30 seconds from the hosted job `lemonfiber playback-stats record`, which checks in under `lemonfiber:job:playback`, while a filler of `media.serve` that declares minor `11` is settled, and MUST NOT hand what it records to any service or send it off the machine. It MUST count one play per session id, MUST count no time a session spent paused after its first ten minutes paused, and MUST answer a play's completion as the furthest position over the runtime, `finished` from 90 % on, and `unknown` where no position was reported. |
| **ARCH-R535** | The core MUST backfill from `played` a page at a time, from the oldest play it does not hold, pausing between pages, and MUST resume a stopped backfill where it stopped; where the server keeps no playback reporting, it MUST answer the statistics `forward-only` with the instant it began listening as the horizon. It MUST delete each play, and each day's total, older than `LEMONFIBER_PLAYBACK_KEEP_DAYS`, a whole number from 1 to 3650 and 365 where none is recorded, refusing a value outside that with a message naming the setting. |
| **ARCH-R536** | Where `LEMONFIBER_MEMBER_HISTORY` is `off`, the core MUST keep no play under any member, MUST count each play only into a day's totals that name no member, a play begun before it was turned off included, MUST keep no account and no item of the play recorded last, and MUST NOT change or delete a play kept per member before. While a member has hidden their history, the core MUST answer it to nobody, that member included, and MUST still keep it and count it into the totals. |
| **ARCH-R537** | The core's proof of playback statistics MUST query back from its own store the most recent play it recorded, by its session id, and MUST answer `working` only where its item and account agree with what the media server said of it; `unproven`, saying so, until a play has been recorded; and `unknown` where the store or the media server could not be asked. The statistics' state MUST be `unconfigured` where no filler of `media.serve` declares minor `11`, `verifying` while the proof is not `working`, `degraded` while the media server does not answer, with the last-known figures marked as such, `forward-only` where the server keeps no playback reporting, `backfilled` once a backfill has reached the newest play, and `ingesting` otherwise. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H8](../../10-functional/features/h-glue/h8-stats.md) — playback statistics
- [N11](../../10-functional/features/n-companion/n11-the-record.md) — the record's horizon on the companion
- [The web API's automations](web-api-the-automations.md) — the reads and the actions that serve it
