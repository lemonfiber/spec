---
id: E1
title: Stack updates
kind: feature
area: E
audience: operator
status: accepted
maturity: shipped
shipped: 0.17.0
labels: [updates]
relates: [A5, C9, E2, E3, E4]
---

# E1 — Stack updates

**Status:** Accepted · **Audience:** Operator · **Area:** E — Maintenance

---

## Purpose

Move the stack forward without breaking it, and make the one genuinely
irreversible step visible before it's taken.

The \*arrs migrate their SQLite schema on first start of a new version, and there
is **no downgrade path**. An operator who pulls a newer image and finds it
unusable cannot simply revert — the database has already been rewritten in a
format the previous binary refuses to open.

This is the single most consequential maintenance operation in the stack, and by
default it is a one-word command with no warning.

## Behaviour

### Versions are pinned, so updating is deliberate

Images carry explicit version tags
([roadmap M1](../../../00-overview/roadmap.md)). Nothing changes because time
passed. An update happens when the operator decides it should.

The alternative — `:latest` everywhere — means an unrelated `pull` can jump six
months across a dozen services at once, with no way back.

### What's available is shown before anything is applied

Current version, available version, and the size of the jump. Where release notes
are reachable, they're linked. Where a version crosses a major boundary, that's
called out rather than left to be inferred from numbers.

### Irreversibility is stated in advance

Any update that will migrate a database says so, plainly, before proceeding:

> Sonarr 4.0.15 → 4.1.0 migrates its database on first start.
> Returning to 4.0.15 afterwards is not possible.
> A backup will be taken first.

That is a service the stack runs itself. An update of a plugin keeps the earlier version
with its data, so it can be undone ([F6-R19](../f-extensibility/f6-plugin-lifecycle.md)):
there the update says until when, and what is set aside. It always says which of the two
holds (`E1-R3`).

### Backup is automatic and unconditional

Before any update that touches service state, a backup is taken
([E3](e3-backup-restore.md)). Not offered — taken. The operator can decline the
update, not the safety net.

If the backup fails, the update does not proceed.

### Nothing stops before every image is here

The images an update moves onto are fetched while everything still runs. Where one cannot
be fetched, the update is refused and nothing was stopped, backed up or moved (`E1-R7`).
An image that is already on the machine is not asked for, so an update whose images are all
there needs no registry.

An update does not move a service the stack holds back
([ARCH-R351](../../../20-architecture/contracts/plugin-manifest.md)). It names the
service as held, and the change stays on offer to the next update. The update
records nothing about that service, so no rollback reverses it. The service's
first start runs the release this build pins, and that start is outside the
update's backup.

### Updates are staged, not simultaneous

Services update one at a time with health verified between each. A failed update
stops the run rather than continuing into a half-migrated stack.

This costs time and is worth it: a single failure is diagnosable, whereas twelve
simultaneous ones are not.

### Rollback is offered where it's actually possible

For services that haven't migrated state, reverting is straightforward and
offered directly ([E4](e4-rollback.md)). Where migration has occurred, rollback
requires restoring the backup, and lemonfiber says which situation applies rather
than offering an action that cannot work.

### The stack definition updates too

New lemonfiber versions carry a new pinned bundle, each part's image pinned in its own
plugin manifest ([the submodule](../../../30-repos/lemonfiber.md#the-submodule),
[bundle](../../../20-architecture/contracts/bundle.md)).
Locally modified stack files are never silently overwritten — the operator is
shown a diff ([C9](../c-trust/c9-drift.md)).

### On the companion

The app reads versions; it does not become a second place to apply them.
`N14-R8` holds that boundary ([N14](../n-companion/n14-what-version.md)):
updating the services is `N2`'s offer and carries different consequences, and a
version screen that grew an *Update* button would be making that offer without
the account `N2` requires of it.

Where the offer is made, `N14-R5` requires it to state what version of the stack
it carries and what happens after it is applied, **before** it is agreed to —
which is *irreversibility is stated in advance*, on the surface where an operator
is least able to go and check anything first. And `N14-R3` requires a withdrawn
release neither offered nor counted as an available update: counted, it produces
a badge for something nobody may install.

*Rollback is offered where it's actually possible* carries across intact.
`N6-R10` requires that where the stack offers neither a rollback nor a restore,
the app offers neither, and never presents one as the other
([N6](../n-companion/n6-taking-a-copy.md)).

## States

| State | Meaning |
|-------|---------|
| `current` | Everything at its pinned version |
| `updates-available` | Newer versions exist |
| `checking` | Querying registries |
| `backing-up` | Pre-update backup in progress |
| `updating` | Applying, service by service |
| `partial` | Some updated, one failed; run halted |
| `failed` | Update failed; prior state described |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Update available for one service only | Update just that one. Don't force a wholesale bump. |
| Major version jump | Highlight distinctly; major versions carry breaking changes far more often. |
| Update fails mid-run | Halt. Report exactly which services updated and which didn't. Never continue into unknown territory. |
| Backup fails | **Do not update.** The safety net is a precondition. |
| Registry unreachable | Report that update checking failed; leave the stack untouched. |
| Image pulled but service won't start | Report with logs; offer rollback if no migration occurred. |
| Downloads active during update | Name each and offer to wait or to interrupt them. Told neither, refuse the update. Restarting a download client mid-transfer is usually recoverable but not always. |
| Update changes a default the operator relied on | Where detectable from release notes, call it out. Otherwise surface via [drift](../c-trust/c9-drift.md) afterwards. |
| Two services must move together | Where a dependency exists, update as a unit and say so. |
| Disk too full to pull | Detect before pulling; a failed pull from a full disk is confusing. |
| Update available for a service not in the active form | Show it; updating it is fine even when stopped. |
| Update available for a service held back | Don't move it. Name it as held and keep the change on offer. Its first start runs the pinned release, outside the update's backup. |
| Operator wants to stay on an old version indefinitely | Entirely supported. Pinning is the default posture, and lemonfiber MUST NOT nag. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **E1-R1** | All service images MUST be pinned to an immutable digest, of the multi-architecture index rather than of one platform's image, in the manifest that declares the service, a bundled part's in its own plugin manifest, with the version tag recorded alongside it and shown wherever a version is shown. No service MAY resolve an image by tag when it runs. |
| **E1-R2** | Available updates MUST be shown with current version, target version, and the significance of the jump before anything is applied. |
| **E1-R3** | An update that will migrate service state MUST state before proceeding whether it can be undone, until when, and what is then set aside; where it cannot, it MUST say why, that returning is not possible by itself, and whether restoring the backup taken first leads back. |
| **E1-R4** | A backup MUST be taken automatically before any update touching service state. |
| **E1-R5** | If the pre-update backup fails, the update MUST NOT proceed. |
| **E1-R6** | Services MUST be updated one at a time with health verified between each. |
| **E1-R7** | A failed update MUST halt the run and MUST report which services were and were not updated. An update MUST fetch each image it moves onto that is not on the machine before it stops anything. Where one cannot be fetched, or fetching is switched off and one is not there, the update MUST be refused, name the services whose images are missing, and change nothing; an update whose images are all there MUST NOT need a registry. |
| **E1-R8** | Rollback MUST be offered only where it can actually succeed; where migration has occurred, restore MUST be indicated instead, save for an update of a plugin, which MUST name the undo where it can be undone (`F6-R19`) and otherwise say what `E1-R3` asks. |
| **E1-R9** | Locally modified stack files MUST NOT be overwritten without a diff and confirmation. |
| **E1-R10** | Major version transitions MUST be highlighted distinctly from minor and patch updates. |
| **E1-R11** | Insufficient disk space MUST be detected before pulling. |
| **E1-R12** | Active transfers MUST be reported before an update, each by name, with an option to wait and an option to interrupt them. An update that is told neither while something is still coming down MUST be refused and change nothing, and the refusal MUST name both options. An update told both MUST be refused. Where nobody can answer a question, none MUST be asked and the refusal stands. An update that interrupted transfers MUST name each in its report. A download client that runs, or of which the container engine does not say whether it runs, and that does not say what it is downloading counts as one still downloading: an update told neither MUST be refused and MUST name that client and both options, and one that went ahead by interrupting MUST name it in its report, saying that it cannot be told whether anything there was interrupted. One told to wait MUST say which client it waits for, and MUST wait until that client says that nothing is coming down or no longer runs. Where it has said nothing for five minutes in a row, the update MUST be refused, name that client and both options, and change nothing. Somebody watching whom the update cuts off (`B2-R27`) counts as a transfer the update has to be told to interrupt, unless their session is paused. |
| **E1-R13** | Individual services MUST be updatable without updating others. |
| **E1-R14** | lemonfiber MUST NOT repeatedly prompt an operator who has chosen to remain on current versions. |

## Related

- [E3 Backup & restore](e3-backup-restore.md) — the mandatory safety net
- [E4 Rollback](e4-rollback.md) — undoing when possible
- [E2 Self-update](e2-self-update.md) — updating lemonfiber itself
- [C9 Drift detection](../c-trust/c9-drift.md) · [A5 Migration](../a-getting-started/a5-migration.md)
- [J7 Upgrading](../../journeys/j7-upgrading.md)
