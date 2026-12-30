# Contract: undoing a change, on the web API

**Status:** Accepted

Part of the [web API contract](web-api.md): how a surface reads what undoing a change would do,
and agrees to one that deletes files.

## The read and the act

```
GET  /api/history
POST /api/actions/undo
```

Each change `GET /api/history` lists carries `deletes_files`, whether undoing it deletes files,
and a deletion is an entry of its own.

`undo` is answered with a job, and so is its rehearsal; what it came to, a refusal included, is
read from that job. Asked with `dry_run`, it answers what it would delete and an `offer`, and puts
nothing back. Sent again for the same run, named by `at`, with that `offer` and without `dry_run`,
it is the yes. A refusal names each title and its number of files in its detail.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1101** | The rehearsal of an undo that deletes files MUST answer `deletes`, one entry for each thing asked for with its `target`, `unit`, `title`, `reference`, `files` and `bytes`, and `uncounted` in place of a number that could not be read, and the `offer` it was read under. `POST /api/actions/undo` MUST take that `offer`; without it such an undo MUST be refused as `UNDO-6` with status 409, and with one that no longer holds as `UNDO-7` with status 400, as every offer that no longer holds is, both when the job is read, with nothing put back, and each naming in its detail every title with its number of files. An `offer` without `at` MUST be refused at once as a missing argument. What such an undo came to MUST carry `deletes` too, and each entry whose curator was asked MUST carry `became` with its `outcome`: `gone`; `kept`, with the `files` and `bytes` that still stand there; or `unread`, with `why`. The history MUST carry a deletion as an entry of its own, with the same shape under `deleted`. Each change in the history whose undo deletes files MUST carry `deletes_files` as true, and as false once the ask was taken back. An undo that deletes none MUST ask for no `offer`. |

## Related

- [E4](../../10-functional/features/e-maintenance/e4-rollback.md) — undoing a change
- [capability-contracts-music-and-books](capability-contracts-music-and-books.md) — what a curator is asked for a member, and how an ask is undone
