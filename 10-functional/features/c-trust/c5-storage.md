---
id: C5
title: Storage & hardlink management
kind: feature
area: C
audience: operator
status: accepted
maturity: building
labels: [storage, verification]
relates: [A2, A4, C1, D5]
---

# C5 — Storage & hardlink management

**Status:** Accepted · **Audience:** Operator · **Area:** C — Trust & correctness

---

## Purpose

Make the filesystem contract real, and make its violation visible.

[P1](../../../00-overview/vision.md#p1--the-filesystem-contract-is-inviolable) says
downloads and media live under one mount so imports hardlink rather than copy.
When that breaks, nothing announces it. Imports still succeed. The library still
fills. The only symptoms are a disk consuming twice what it should and torrents
that can't seed from the library copy — both discovered late, usually when the
disk is full.

This feature turns an invisible property into a checked, reported one.

## Behaviour

### Hardlink capability is tested, never inferred

Create a file in the data root, hardlink it, stat both, compare inode and link
count, clean up. Filesystem *type* is a hint; a successful link is a fact.

The distinction matters because the exceptions are common: exFAT can't hardlink
at all, SMB mounts on macOS won't expose them usably, and Windows' WSL2 boundary
breaks them for anything on the Windows side.

### Storage mode follows from the result

| Mode | Condition | Consequence |
|------|-----------|-------------|
| `local` | Hardlinks work | Imports link. Instant, free, seeding preserved. |
| `external` | Hardlinks work on a removable or secondary volume | Same, plus availability monitoring |
| `nas` | Hardlinks unavailable across a network mount | Imports copy. \*arrs configured accordingly. |
| `degraded` | Expected to link but no longer can | Alert — something changed |

Mode is **derived from evidence**, not chosen from a menu. The operator picks a
location; lemonfiber determines what that location can do.

The location is one setting, `DATA_ROOT`: a path on this machine, or an NFS export
written `nfs://<server>/<export>`. Every service that takes data is mounted from it alike, by the
generator rather than by an overlay
([plugin-manifest](../../../20-architecture/contracts/plugin-manifest.md#the-data-root--one-setting-every-data-mount),
`ARCH-R240`).

### Degradation is stated in consequences, not properties

"Hardlinks unsupported" means nothing to most operators. What it means is:

> Imports will copy instead of link. Each import takes minutes rather than
> being instant, uses twice the disk while it runs, and torrents can't seed from
> the library copy — you'd need to keep both.

Then the options: choose a different location, or continue in copy mode with the
\*arrs configured to match.

### The single-mount rule is enforced structurally

Every container receives one data mount with subdirectories beneath it. Splitting
`/downloads` and `/media` into separate mounts is the anti-pattern
([ADR-0006](../../../00-overview/decisions/0006-single-data-mount.md)) and is
rejected at manifest validation — not left to be discovered in production.

### Space is projected, not just reported

Free space alone is insufficient. What matters is free space against the size of
what's queued. Projected exhaustion is computed and alerted before it happens,
because a disk that fills mid-import leaves partial files and a stalled queue.

### Availability is monitored, not assumed

External drives get unplugged; network mounts drop. A data root that vanishes
while services run is dangerous — the \*arrs may write into the now-empty mount
point, creating a phantom library on the system disk. Detect it and stop.

The settings may sit on the same drive. A stop that needs them is a stop that
fails at the one moment it matters, so the guard keeps what it last read and can
stop each container on its own.

A drive that does not answer is another matter: what writes to it waits as well,
and nothing reaches the disk underneath. Stopping the stack for it would take a
household's evening away over a slow network share.

### Ownership and permissions are checked

Files the operator can't read, or that services can't write, produce failures far
from their cause. Checked directly, with the platform's actual semantics — real
on native Linux, largely mapped away on Docker Desktop.

### On the companion

*Degradation is stated in consequences, not properties* is the argument the
companion applies everywhere, and this is where it is first made. `N12-R3`
requires what removing a candidate would cost shown with the candidate
([N12](../n-companion/n12-making-room.md)), and the storage mode is what
determines that cost: where imports link, a seeding copy and a library copy are
one set of bytes and removing one frees nothing; where they copy, the same act
frees the whole file. *Hardlinks unsupported* is a property nobody can act on
from a phone. **Removing this frees 14 GB** and **removing this frees nothing**
are the same fact stated as a consequence, and only the second form survives the
trip.

*Availability is monitored, not assumed* is `N12-R10`: space that could not be
read is told apart from space that is comfortable. A data root that vanished and
a data root with room to spare both arrive as an absence of warning, and the app
is the surface least able to tell which one it is looking at — the drive is in
another room, and the phone is not.

## States

| State | Meaning |
|-------|---------|
| `healthy` | Present, writable, hardlinks working, adequate space |
| `copy-mode` | Present and writable; hardlinks unavailable and configured for |
| `degraded` | Previously linking, now not |
| `space-critical` | Full or projected to fill imminently |
| `unavailable` | Data root not present |
| `permission-denied` | Present but not usable by the operator or services |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| exFAT volume chosen | Detect; explain hardlinks are impossible on exFAT and that this cannot be worked around. |
| SMB mount on macOS | Detect; explain the degradation and recommend NFS where available. |
| Data root is an NFS export | Report `nas` mode from the setting itself; say that the checks reading a host path (hardlinks, space, presence) are not run on this machine rather than report them as passed (`ARCH-R240`). |
| Windows path outside WSL2 | Detect the boundary crossing; explain that the data root should live inside the WSL2 filesystem. |
| Hardlinks worked, now don't | `degraded` and alert. Usually a remount with different options. |
| Data root disappears while running | Stop services rather than let them write into an empty mount point. |
| Data root is missing after a restart, and the engine started the containers first | Look for as long as a start does, then stop what has it mounted and say so; do not start it again. |
| Settings disappear with the data root | Stop what was guarded by the settings last read; write nothing where the drive was. |
| Data root does not answer | Not lost: go on looking, complete no wake. |
| Data root reappears | Report; do not auto-start. The operator decides whether state is trustworthy. |
| Free space adequate, projection exhausts it | Alert on the projection, not just the current figure. |
| Space reclaimed by another process | Re-evaluate rather than staying alerted on stale data. |
| Permissions correct for operator, wrong for containers | Distinguish the two. Different causes, different remedies. |
| Case-insensitive filesystem | Detect; some libraries have names differing only by case. |
| Path contains characters a service can't handle | Detect at selection, not at first import. |
| Data root inside a Docker volume | Detect; explain reduced host visibility and backup implications. |
| Symlinked data root | Resolve it; hardlink tests must run against the real filesystem. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **C5-R1** | Hardlink capability MUST be determined by creating and inspecting a hardlink, never inferred from filesystem type. |
| **C5-R2** | Storage mode MUST be derived from the observed result, not selected by the operator. |
| **C5-R3** | Loss of hardlink capability MUST be expressed as consequences — import time, disk usage, seeding — not as a filesystem property. |
| **C5-R4** | Where hardlinks are unavailable, the \*arrs MUST be configured to copy, and this MUST be stated. |
| **C5-R5** | A manifest declaring more than one mount beneath the data root MUST fail validation. |
| **C5-R6** | Projected space exhaustion MUST be computed from queued content and alerted before it occurs. |
| **C5-R7** | Data root availability MUST be monitored while services run. |
| **C5-R8** | Loss of the data root MUST stop dependent services rather than allow writes into an empty mount point. |
| **C5-R9** | A reappearing data root MUST NOT trigger automatic restart. |
| **C5-R10** | Operator-facing and service-facing permission problems MUST be reported distinctly. |
| **C5-R11** | Loss of previously working hardlink capability MUST be detected and alerted. |
| **C5-R12** | The data root path MUST be validated for service compatibility at selection time. |
| **C5-R13** | A symlinked data root MUST be resolved before capability testing. |
| **C5-R14** | Platform-specific hardlink limitations — exFAT, SMB on macOS, the WSL2 boundary — MUST be detected and named specifically. |
| **C5-R15** | A guard that saw the data root go MUST name each service it stopped, each it could not stop with why, and each other running service of the project that still has the lost location mounted, with the command that stops it. It MUST stop only the services its forms come to, and MUST NOT touch a container of another project. One container that does not stop MUST NOT hold up the others. |
| **C5-R16** | A guard MUST stop what it guards also where lemonfiber's own settings went with the data root or do not answer. It goes by the last settings it could read, stops each container by itself without writing a file, and MUST NOT take settings it has read before and no longer finds for those of a machine nobody has set up. Where what its forms come to could never be read, it MUST stop every running service of the project. What it stopped MUST be written to the journal where that can be written, and a record that cannot be written MUST NOT end the stop. |
| **C5-R17** | A data root that does not answer MUST NOT count as lost. While it is silent the guard MUST NOT count a wake as completed (`B10-R17`). |
| **C5-R18** | A guard whose data root is moved while it runs MUST guard the new location once it is there, and MUST go on guarding the one before for as long as a running container has it mounted. |
| **C5-R19** | After a restart the engine brings the containers back before anything of lemonfiber's runs. A guard as it begins, and the start at boot before anything else it does and whatever it then starts, MUST look whether the data root is there and still on the mount it was kept on (`B8-R17`). Where it is not, they MUST look again for as long as a start does. Where it is still not there then, they MUST stop each running service their forms come to that has the location mounted, by its own stop, stopping and naming as `C5-R15` and `C5-R16` have it, and MUST say that the data drive is missing, what was stopped, and the command that starts it once the drive is back. Right before they stop anything they MUST look once more, and where the location is there again they MUST restart those services instead. Where it turned up meanwhile, they MUST restart each of those services that ran before it did, by the service's own stop, and MUST say which and why, since a running container keeps what lay at that path when it started. A data root that does not answer MUST stop and restart nothing (`C5-R17`). Nothing MUST start what was stopped again when the drive returns by itself, and what was written where the drive was missing MUST be left as it is. Where the container engine does not answer, the guard MUST go on waiting for it, and the start at boot MUST wait for it once more, each stopping what then runs over the missing location. The start at boot MUST NOT start anything after the guard stopped services at the same restart, until somebody starts the stack. |

## Related

- [ADR-0006 Single data mount](../../../00-overview/decisions/0006-single-data-mount.md)
- [A2 Setup wizard](../a-getting-started/a2-setup-wizard.md) — where the test first runs
- [A4 Reconfiguration](../a-getting-started/a4-reconfiguration.md) — moving the data root
- [C1 Diagnostics](c1-diagnostics.md) · [D5 Disk space](../d-content/d5-disk-space.md)
