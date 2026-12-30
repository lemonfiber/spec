---
id: A6
title: Clean uninstall
kind: feature
area: A
audience: operator
status: accepted
maturity: building
labels: [ux]
relates: [A4, A7, E3, G4]
---

# A6 — Clean uninstall

**Status:** Accepted · **Audience:** Operator · **Area:** A — Getting started

---

## Purpose

An operator must be able to remove this completely, understand exactly what was
removed, and keep their media.

Uninstall is a trust feature. Software that is hard to remove is software people
hesitate to install, and non-technical operators in particular need to know
there's a way out before they'll commit. "How do I undo this?" deserves a real
answer, not a wiki page listing eleven manual steps.

It's also the feature most projects omit, which means the operator's fallback is
guessing which containers, volumes, images, and directories belonged to us.

## Behaviour

### Removal is tiered, and the tiers are separate decisions

Conflating "stop using lemonfiber" with "delete my media" is the failure mode to avoid.
Four independent tiers, each explicitly chosen:

| Tier | Removes | Keeps |
|------|---------|-------|
| **1. Stop** | Nothing. Services stopped. | Everything |
| **2. Remove services** | Containers, networks, and pulled images | All config, all media |
| **3. Remove configuration** | Service config, lemonfiber's own state and jobs, credentials | All media |
| **4. Remove media** | The library and downloads | Nothing |

Tier 4 is never bundled with anything else and always requires a separate,
explicit confirmation naming the amount of data at stake.

### The manifest is shown before anything is removed

The operator sees precisely what will be deleted — paths, container names, image
names, and total reclaimable size — before confirming. No summary counts standing
in for the actual list.

### Media is opt-in to delete, never opt-out

The default for every tier below 4 is that media survives. Deleting a library the
operator spent years building because they wanted to try a different tool would
be unforgivable, and defaults are what people accept.

### Credentials are actively destroyed, not merely orphaned

Tier 3 removes stored credentials — VPN keys, indexer API keys, provider
passwords — and says so. Leaving secrets on disk after an uninstall is a security
failure, and the operator has no way to know they're still there.

### What lemonfiber cannot remove is stated

Docker Desktop itself, a natively-installed Jellyfin, a Tailscale client, or
anything the operator installed by hand is **out of scope** — but must be listed
with removal instructions, so the operator isn't left believing the machine is
clean when it isn't.

### Uninstall works even when things are broken

A wedged stack is a common reason to uninstall. Uninstall must not depend on the
stack being healthy, on lemonfiber's configuration being valid, or on the Docker daemon
being fully responsive. Where it can't complete a step, it reports what remains
and how to remove it by hand.

### On the companion

The four tiers are four decisions, and `N13-R7` requires each to carry its own
agreement naming its own scope, with none carried forward from another screen or
another operation ([N13](../n-companion/n13-taking-away.md)). On a phone,
consent collected once and reused is exactly how tier 4 gets taken along with
tier 3.

*The manifest is shown before anything is removed* needs a second requirement to
survive a bad day. Uninstall must work when things are broken, which means the
manifest is sometimes incomplete — so `N13-R4` requires the account to state
whether it is complete and to name what could not be read, and `N13-R5` forbids
presenting an incomplete account as a complete one. A total reclaimable size
computed over the half of the disk that answered is a number that will be
believed.

Managed locations can hold things lemonfiber did not put there. `N13-R6` requires
those shown separately, with their extent, because *delete this directory* and
*delete this directory, which also contains something of yours* are different
requests. What lemonfiber cannot remove is already listed here with instructions;
away from the machine that list is the whole answer, because the operator cannot
go and look.

Tier 3 destroys credentials, and `N6-R7` is what makes an inventory of them
showable beforehand at all: the app says a secret exists and what it is for, and
does not render its value ([N6](../n-companion/n6-taking-a-copy.md)).

A refusal carries the stack's reason rather than a retry prompt (`N13-R9`), a
rehearsed removal is labelled as a rehearsal (`N13-R10`), and an operation that
could not be read is told apart from one that has not run (`N13-R11`).

The rest of this feature has a row there too. Tier 4 is offered alone,
with the data volume in its agreement (`N13-R12`), and a data location on a
network share or a removable drive is said and acknowledged apart (`N13-R13`).
Downloads in flight are named, with waiting offered (`N13-R14`). The backup taken
before configuration goes is shown before the agreement (`N13-R15`), the
credentials destroyed are listed by name (`N13-R16`), and shared images are shown
kept with their reason (`N13-R17`). What lemonfiber cannot remove, and what a
partial removal left, each come with how to finish by hand (`N13-R18`). Removing
configuration from the app also removes what admits the app, and `N13-R20` says
what that does to its session and its pairing.

## States

| State | Meaning |
|-------|---------|
| `surveyed` | Removable items enumerated with sizes; nothing removed |
| `confirmed` | Operator selected a tier and confirmed the manifest |
| `removing` | In progress |
| `complete` | Selected tier fully removed |
| `partial` | Some items could not be removed; each named with manual instructions |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Services still running | Stop them first as part of removal; report anything that won't stop. |
| Downloads in flight | Report them and offer to wait, or to abandon and lose progress. Never silently discard. |
| Media directory contains files lemonfiber didn't create | Detect it. Refuse blanket deletion and require per-directory confirmation — the operator may have put things there. |
| Docker daemon unreachable | Remove the configuration only on a yes of its own, since no backup can be made first (`A6-R15`). Otherwise remove what's removable on the filesystem; list container/image removal as manual steps. |
| Configuration is corrupt or unreadable | Fall back to well-known default paths and report reduced confidence in the manifest. |
| Media on a NAS or external volume | Report that removal affects a network or removable volume, and require an additional confirmation. |
| A natively-installed Jellyfin is present | List it as out of scope, with platform-specific removal instructions. |
| Images shared with the operator's other projects | Report which images are shared and exclude them from removal by default. |
| Household accounts exist | State that removing configuration destroys household accounts and their watch state. |
| Operator wants to reinstall later | Point at [E3 backup](../e-maintenance/e3-backup-restore.md) before removing, so the setup can be restored rather than rebuilt. |
| Insufficient permissions to delete a path | Report the specific path and the permission needed. Do not attempt privilege escalation. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **A6-R1** | Uninstall MUST offer independent tiers, and MUST NOT bundle media deletion with any other tier. |
| **A6-R2** | A complete manifest of items to be removed — paths, containers, images, and total size — MUST be shown before confirmation. |
| **A6-R3** | Media MUST be retained by default at every tier below 4. |
| **A6-R4** | Deleting media MUST require a separate confirmation stating the data volume involved. |
| **A6-R5** | Removing configuration MUST destroy stored credentials and MUST state that it has done so. |
| **A6-R6** | Items lemonfiber cannot remove MUST be listed with manual removal instructions. |
| **A6-R7** | Uninstall MUST function when the stack is unhealthy, when configuration is invalid, and when the Docker daemon is unreachable. |
| **A6-R8** | Items that could not be removed MUST be enumerated with instructions, not silently skipped. |
| **A6-R9** | Files in the media tree not created by the stack MUST be detected, and MUST prevent blanket deletion. |
| **A6-R10** | Container images shared with other projects MUST be identified and excluded by default. |
| **A6-R11** | In-flight downloads MUST be reported, with an option to wait. A download client that would be stopped and does not say what it is downloading MUST be named, saying that it cannot be told whether anything there is interrupted, before the act goes on. An act told to wait MUST say which client it waits for, and MUST wait until that client says that nothing is coming down or no longer runs. Where it has said nothing for five minutes in a row, the act MUST be refused, name that client and the options to wait again and to go ahead, and change nothing. |
| **A6-R12** | Before configuration removal, lemonfiber MUST offer to produce a backup. |
| **A6-R13** | Uninstall MUST NOT require or attempt privilege escalation. |
| **A6-R14** | Removing configuration, and `lemonfiber forget`, MUST take every job this installation of lemonfiber put on this machine off it, the job of each run-and-exit service included, after the backup where one is made and before the first file goes, and MUST leave a job of another installation or of anybody else. One of another installation MUST be named, before and after, with the directory it belongs to and the command that takes it off, and is no reason to refuse. What is shown before it is confirmed MUST name each job that goes and say what it does. The jobs MUST be read from the machine's own service manager and not from the settings, so that one is found where those are gone. Where one cannot be taken off, the removal of configuration MUST go on and MUST name it, why, and a command that takes it off, which MUST work on a machine without settings; `lemonfiber forget` MUST be refused before any file goes, naming it, why, and each it did take off. Stopping, removing services and removing media MUST leave the jobs. After any of those three, a job MUST NOT start the stack or a service of it until the operator starts it, and what is shown before and after MUST say so. |
| **A6-R15** | Where a removal of the configuration cannot be preceded by its backup because the Docker daemon does not answer, it MUST be refused as `GONE-3` (`NOT_BACKED_UP`) with nothing removed, unless it is given a yes of its own to going on without a backup. The refusal MUST say that no backup can be made and why, MUST name what is then lost for good, each service with its own files, and MUST give both ways on: starting Docker, after which the backup is made, or that yes. The yes MUST be a separate answer that names exactly the listing it was given for: neither the ordinary yes, nor an answer to everything, nor an agreement given for a removal with a backup MAY count as it, and it MUST be refused as `GONE-2` (`ANOTHER_READING`) where the listing has changed since. Where the daemon answers again by the time the removal acts, the backup MUST be made and MUST come first as always. Every other reason a backup could not be made MUST refuse the removal, whatever yes was given. In the place of each directory that was mounted into a service, the removal MUST leave a regular file of its own that says what it is and which command ends it, so that Docker cannot give the service an empty directory in its place. Those files MUST go with the first act that finds Docker answering and no container of the stack left, and a setup or a restore in the same place MUST take them away; each MUST take away only a file that is lemonfiber's own by what it holds, and MUST leave and name anything else. Before that yes and in the answer it MUST be said that lemonfiber can neither see nor stop services that may still run, that a service that starts again is without its files and must not be relied on to ask for a password, and which command removes the stack's containers, to be run as soon as Docker answers. The answer MUST say that no backup was made (`E3-R21`), MUST name each file left in the place of a directory, and MUST NOT present the removal as complete while containers may be left. No removal touches a Docker volume, and that command MUST NOT either. |

## Related

- [A4 Reconfiguration](a4-reconfiguration.md) — for reducing scope rather than removing
- [A7 Credential management](a7-credential-management.md) — what credential destruction covers
- [E3 Backup & restore](../e-maintenance/e3-backup-restore.md) — the pre-uninstall safety net
- [G4 Error model](../g-ux/g4-error-model.md) — partial-removal reporting
