---
id: D5
title: Disk space management
kind: feature
area: D
audience: operator
status: accepted
maturity: building
labels: [storage]
requires: [B5]
relates: [C5, C7, D2]
---

# D5 — Disk space management

**Status:** Accepted · **Audience:** Operator · **Area:** D — Content & household

---

## Purpose

Stop the disk filling, and make it obvious what's consuming it.

A media stack's natural trajectory is to fill any disk given to it. Nothing in
the default configuration pushes back: the \*arrs acquire what they're told to,
downloads accumulate, torrents seed indefinitely, and unpacked archives leave
copies behind.

A full disk is the worst common failure because it breaks everything at once —
downloads stall, imports fail, service databases can't write, and some corrupt.
Recovery is manual and the cause is often unclear.

## Behaviour

### Projection, not just measurement

Free space is a lagging indicator. What matters is free space against **what's
already committed** — the queue, active downloads, and seeding obligations.

Warning arrives when exhaustion is predicted, not when it happens.

### Consumption is attributed

"You have 40 GB free" prompts the question the operator can't easily answer:
*what's using the rest?* So it's broken down by category, and by the things that
are actually reclaimable:

| Category | Reclaimable? |
|----------|-------------|
| Library, by media type | Only by deleting content |
| Active downloads | No — in progress |
| Completed downloads still seeding | Yes, at the cost of ratio |
| Completed downloads no longer needed | **Yes — usually the easy win** |
| Orphaned files unknown to any \*arr | **Yes — pure waste** |
| Extracted archives where the source remains | **Yes** |
| Service data and logs | Marginally |

The three marked as easy wins are typically where a surprisingly large amount of
space has quietly gone.

### Cleanup is suggested, never automatic

lemonfiber identifies reclaimable space and offers to reclaim it. It does not
delete anything on its own. Automatic deletion of media is unacceptable — the
operator may have obtained something irreplaceable, and no heuristic is worth
that risk.

Seeding torrents get special care: removing them affects ratio and standing on
private trackers, which can carry real consequences. Never removed without the
tracker implication stated.

### Hardlink awareness prevents wrong answers

With hardlinks working, a file appearing in both `downloads/` and `media/`
occupies space **once**. Naive summation double-counts it and produces both wrong
totals and misleading cleanup suggestions.

Space accounting must be inode-aware, or every figure it reports is wrong on a
correctly configured system.

### Thresholds escalate

| Level | Behaviour |
|-------|-----------|
| Advisory | Noted on the dashboard |
| Warning | Notified; cleanup suggested |
| Critical | Notified urgently; pausing new acquisitions offered |
| Exhausted | Acquisitions halted to protect service databases |

Halting at exhaustion is a safety measure: a database that cannot write may
corrupt, turning a space problem into a data-loss problem.

### On the companion

The attribution table is the answer, and `N12-R6` requires what is consuming
space shown by those categories rather than as a file listing
([N12](../n-companion/n12-making-room.md)). A listing is what an operator has
*instead* of an answer, and a phone is the worst place to be handed one.

*Cleanup is suggested, never automatic* needs saying twice here, because a
surface can undo it by arrangement alone. `N12-R4` forbids the app pre-selecting
candidates or proposing a set to remove, and `N12-R9` forbids it removing
anything on its own initiative, including on a threshold. A checkbox that arrives
already ticked is a proposal, and *Critical* delivered as a notification with a
button beside it is the threshold doing the deciding.

The reclaimable column is a standing rather than a flag. `N12-R1` requires
*never imported*, *seeding* and *left alone* kept apart instead of flattened;
`N12-R2` requires a seeding candidate's ratio shown with it; and `N12-R3`
requires what removing it would cost shown *with the candidate*, not only in a
confirmation. The tracker implication this feature insists on has to be readable
at the moment of choosing, not at the moment of agreeing. Stopping seeding and
removing are different acts with different costs, and `N12-R7` requires them
shown as different.

Removal is agreed to explicitly and is not reachable as one undifferentiated
action (`N12-R5`). A rehearsed removal is labelled as a rehearsal and never
reported as space freed (`N12-R8`). And space that could not be read is told
apart from space that is comfortable (`N12-R10`) — on a dashboard, silence and
good news look the same.

## States

| State | Meaning |
|-------|---------|
| `ample` | Comfortable headroom |
| `advisory` | Below comfortable, not urgent |
| `warning` | Projected to exhaust within the horizon |
| `critical` | Nearly exhausted |
| `exhausted` | Full; acquisitions halted |
| `unknown` | Usage cannot be determined |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Hardlinks in use | Count shared inodes once. Report logical and physical usage distinctly. |
| Data root on a different volume from service config | Track both; either filling causes failure. |
| Network volume reporting stale figures | Report the reading time; don't present cached figures as live. |
| Space freed externally | Re-evaluate promptly; clear the condition. |
| Seeding torrents dominate usage | Report separately with the ratio implication, never bundled with generic cleanup. |
| Very large single item | Highlight it — a 90 GB remux is often unintentional. |
| Snapshots or versioning on the filesystem | Deletion may not free space immediately. State it where detectable. |
| Quota rather than physical limit | Report the effective limit, not the underlying device size. |
| Multiple libraries on one volume | Attribute per library so the operator knows where growth is. |
| Cleanup would break seeding | State the ratio consequence and require confirmation. |
| Orphaned files that are intentional | Respect the unmanaged marker from [C7](../c-trust/c7-queue-health.md). |
| Disk fills mid-import | Halt, report the partial state, and offer cleanup before retrying. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **D5-R1** | Exhaustion MUST be projected from committed content, not reported only when free space is low. |
| **D5-R2** | Space accounting MUST be inode-aware so hardlinked content is counted once. |
| **D5-R3** | Logical and physical usage MUST be reported distinctly where they differ. |
| **D5-R4** | Consumption MUST be attributed by category, identifying what is reclaimable. |
| **D5-R5** | lemonfiber MUST NOT delete media automatically under any threshold. |
| **D5-R6** | Cleanup affecting seeding torrents MUST state the ratio consequence and require confirmation. |
| **D5-R7** | Thresholds MUST escalate, and exhaustion MUST halt new acquisitions to protect service databases. |
| **D5-R8** | Both the data root and the service config volume MUST be monitored. Where the services' configuration and databases are on another disk than the films, the doctor and `status` MUST judge it as they judge the films' disk, at the same limits; where both are one disk, it MUST be said once. The warning MUST name the disk, and what stops first as it fills: the installed service with the highest `needs_free_mib`, with that figure; where none declares one, that the services cannot write their databases. Where less is free than a service declares, the doctor MUST fail rather than warn, and say that the service runs on until it is restarted and does not come back then. |
| **D5-R9** | Stale readings from network volumes MUST be reported with their reading time. |
| **D5-R10** | Space freed externally MUST clear the condition promptly. |
| **D5-R11** | Filesystem quotas MUST be reported in preference to underlying device capacity. |
| **D5-R12** | Unusually large individual items MUST be highlighted. |
| **D5-R13** | A disk filling mid-import MUST halt, report the partial state, and offer cleanup before retry. |
| **D5-R14** | Files marked intentionally unmanaged MUST NOT be reported as orphaned waste. |
| **D5-R15** | A service MAY declare in its plugin's manifest, as `needs_free_mib`, how much must be free for it to start; a manifest that declares zero MUST be refused. Before an act stops or restarts a service that declares `needs_free_mib`, lemonfiber MUST read what is free on each disk that service writes on, and MUST refuse with nothing stopped where it is less, naming the service, the disk, how much is needed and how much is free. What the act itself writes to that disk counts as used, at the moment it holds the most there before the service starts again: an undo or a restore that sets data aside and puts other data back holds both at once, and is judged by that and not by what is left when it is done. An act that asks for a yes MAY be carried out where that yes is given to this as well; none is added for it. `stop` MUST NOT be refused, and MUST say that the service does not start again until there is room. Where what is free on a disk cannot be read, the act MUST NOT be refused for it, and MUST say before it stops anything which disk could not be read and how much the service needs there. |

## Related

- [C5 Storage management](../c-trust/c5-storage.md) — the underlying filesystem contract
- [C7 Queue health](../c-trust/c7-queue-health.md) — orphan detection
- [D2 Quality presets](d2-quality-presets.md) — the largest lever on consumption
- [B5 Notifications](../b-running/b5-notifications.md)
