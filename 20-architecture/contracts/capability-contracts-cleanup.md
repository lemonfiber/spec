# Contract: library cleanup

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): how the core chooses what may be
removed from the library from the household's own watching and asking, the plan it answers
before anything is removed, how a plan is confirmed once and checked again at apply, how a
curator deletes an item's files and keeps wanting it, and how cleanup is proved
([H6](../../10-functional/features/h-glue/h6-library-cleanup.md)). Its requirements are listed
under [Requirements](#requirements) below.

## What may be removed

The core chooses; no cleanup service stands between it and the library. It reads watching from
its own record of playback ([the playback statistics page](capability-contracts-playback.md))
and asking from the request service, and an item is a candidate only where all of these hold
(`H6-R1`, `H6-R8`):

- it has been played at least once, by anybody;
- no play of it by anybody is within `LEMONFIBER_CLEANUP_IDLE_DAYS`, a whole number from 30 to
  3650 and 180 where none is recorded;
- no member has a part-way play of it within that window; a part-way play older than the window
  counts as abandoned and protects nothing;
- no request for it is open, and no member who asked for it has left it unfinished within the
  window.

An item nobody has played is never a candidate, however old: deciding on age alone is what this
exists to replace. A series or a collection is judged item by item and answered
whole, each item with its own evidence, and is never removed wholesale on one member's match
(`H6-R13`). Where the record of playback cannot be read, or its proof is not `working`, no
candidate is chosen and the plan is refused, never drawn from age instead (`H6-R7`).

The evidence a candidate carries names nobody: the household's last play of it and how many
plays were finished, never which member, and a child's plays are counted the same way and never
shown apart (`H6-R9`).

## The plan

`cleanup-plan` answers a plan: each candidate with the space it reclaims, the rule that chose it
and its evidence, and the plan's id, the SHA-256 of the candidates with each one's files, sizes
and evidence (`H6-R2`). Where nothing is a candidate it answers so, never an empty plan to confirm
(`H6-R15`). `cleanup-apply` takes the id and draws the plan again before it removes anything:
where the candidates differ in any way, it removes nothing and is refused with
`CLEANUP.PLAN_CHANGED`, answering the plan as it now stands, to be confirmed afresh (`H6-R3`,
`H6-R11`). An id is spent once it has been applied, and one spent or never drawn is refused with
`CLEANUP.NO_SUCH_PLAN`. Each item is journalled before its files are deleted, naming what went,
when, the rule and the evidence (`H6-R4`), and a file already gone by other means is answered
`already-gone`, never as a failed deletion (`H6-R12`).

When the storage survey answers `space-critical` (`C5`), the core draws a
plan and raises an alert that one is ready; it never applies one (`H6-R10`).

## How a curator removes it

`library.curate` declares `delete_files` from minor `7`, taking a kind and the curator's id of a
title, and deleting that title's files while keeping it followed, so the curator reads it as
missing and wanted again and the request that brought it stays answered (`H6-R5`). `remove`,
which stops following a title, is never what cleanup asks.

## The proof

The proof holds where the playback statistics' proof is `working`, the request service and every
curator answer with the keys the core holds, and a plan can be drawn (`H6-R6`). It is `unproven`,
naming which did not hold, otherwise, and `unknown` where they could not be asked.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R539** | The core MUST choose cleanup candidates itself from its record of playback and the request service, and MUST answer an item a candidate only where it has been played at least once, no play of it is within `LEMONFIBER_CLEANUP_IDLE_DAYS`, a whole number from 30 to 3650 and 180 where none is recorded, no member has a part-way play of it within that window, no request for it is open, and no member who asked for it has left it unfinished within the window. A part-way play older than the window MUST count as abandoned. An item nobody has played MUST NOT be a candidate. A series or collection MUST be judged item by item and answered whole, each item with its own evidence. |
| **ARCH-R540** | Where the record of playback cannot be read or its proof is not `working`, the core MUST choose no candidate and MUST refuse the plan with `CLEANUP.NO_WATCH_DATA` (`409`), naming why. A candidate's evidence MUST name no member, a child included: the household's last play of it and how many plays were finished. |
| **ARCH-R541** | A plan MUST carry each candidate with the space it reclaims, the rule that chose it and its evidence, and an id that is the SHA-256 of the candidates with each one's files, sizes and evidence; with no candidate it MUST answer that nothing matches. Applying a plan MUST draw it again first and, where the candidates differ in any way, remove nothing and be refused with `CLEANUP.PLAN_CHANGED` (`409`), answering the plan as it stands. An id applied once, or never drawn, MUST be refused with `CLEANUP.NO_SUCH_PLAN` (`404`). Each item MUST be journalled, naming what went, when, the rule and the evidence, before its files are deleted, and a file already gone MUST be answered `already-gone`. |
| **ARCH-R542** | `library.curate@1` MUST declare `delete_files` from minor `7`, taking a kind and the curator's id of a title, deleting that title's files and keeping it followed, so it reads as missing and wanted again; cleanup MUST NOT ask `remove`. |
| **ARCH-R543** | Where the storage survey answers `space-critical`, the core MUST draw a cleanup plan and raise an alert that one is ready, and MUST NOT apply it. The core's proof of cleanup MUST answer `working` only where the playback statistics' proof is `working`, the request service and every curator answer with the keys the core holds and a plan can be drawn; otherwise `unproven`, naming which did not hold, and `unknown` where they could not be asked. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [H6](../../10-functional/features/h-glue/h6-library-cleanup.md) — library cleanup
- [Playback statistics](capability-contracts-playback.md) — the record of watching cleanup decides from
- [C5](../../10-functional/features/c-trust/c5-storage.md) — the storage survey whose `space-critical` draws a plan
- [The web API's automations](web-api-the-automations.md) — the read and the actions that serve it
