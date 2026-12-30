---
id: E3
title: Backup & restore
kind: feature
area: E
audience: operator
status: accepted
maturity: building
labels: [storage, updates]
relates: [A5, A6, A7, E1, E4]
---

# E3 — Backup & restore

**Status:** Accepted · **Audience:** Operator · **Area:** E — Maintenance

---

## Purpose

Make configuration recoverable, so it stops being precious.

This underwrites [P6](../../../00-overview/vision.md#p6--reproducible-over-precious).
An operator who cannot recover from a mistake will not experiment, will not
update, and will not touch a working system. Fear of breaking things is what
leaves stacks running years-old versions.

Backup here means **configuration**, not media. The library may be terabytes and
is often irreplaceable, but it is not what breaks — what breaks is the small,
intricate, hard-to-recreate state in the service databases.

## Behaviour

### Databases are quiesced before capture

Every \*arr uses SQLite. Copying an SQLite database while it's being written
produces a file that may restore into a subtly corrupt state — which is worse
than no backup, because the failure appears at restore time when it's most needed.

Services are stopped, or their own backup mechanism used where one exists, before
their state is captured. Correctness outranks convenience here.

### What is captured

| Included | Excluded |
|----------|----------|
| Service configuration and databases | Media library |
| lemonfiber configuration and expected-state baseline | Downloads in progress |
| Materialised stack files and local modifications | Container images |
| Credentials **(marked sensitive)** | Logs beyond a recent window |
| An existing setup's own configuration, before adopting it | A tree lemonfiber does not manage, on the way back — see `E3-R16` |

### Backups containing credentials are labelled as such

A configuration backup holds the VPN key, provider passwords and every API key.
It is exactly as sensitive as the credentials inside it, and operators routinely
forget this — copying a backup to cloud storage without a thought.

The label is stated at creation and recorded in the archive.

### Automatic before risky operations

Taken automatically before updates ([E1](e1-stack-updates.md)), before
configuration removal ([A6](../a-getting-started/a6-uninstall.md)), and before
adopting an existing setup ([A5](../a-getting-started/a5-migration.md)). Not
offered — taken.

**Adoption's capture reads the operator's own paths, not lemonfiber's, and that
is what makes it possible to take it before.** This requirement briefly said
*after* instead, and the reasoning was sound at the time: a capture was described
only in terms of lemonfiber's own layout — its configuration directory, the
service configuration under its data root, the materialised stack — and at adopt
time none of that is the thing worth protecting. A whole-stack capture run then
would archive lemonfiber's own empty layout and call it a backup, which is worse
than no backup, because it is a backup somebody would rely on.

What was wrong with moving it was that *after* does not fix it either. Adoption
writes one line — the Compose project lemonfiber manages — and moves nothing. The
operator's configuration stays where it was, so a whole-stack capture a moment
later describes the same empty layout. The premise that needed changing was never
the timing; it was that lemonfiber could only ever capture its own tree.

So the scope is what changed. A capture taken before an adoption covers the
existing setup's own directories, at the host paths the survey already reports
for exactly this purpose, and the trigger goes back where the requirement first
had it. That is the protection worth having: an operator's configuration as it
stood **before** a tool they had just met touched anything.

### Restore is selective

Whole-stack restore is the common case, but restoring a single service is often
what's actually wanted — one \*arr's configuration mangled while the rest is fine.

### Restore verifies before replacing

The archive is validated, its version compatibility checked, and its contents
listed before anything is overwritten. A restore that fails partway is far worse
than one that refuses to start.

### Retention is bounded and predictable

A stated number of backups is kept, oldest pruned. Backups are useless if they
silently fill the disk they were protecting.

### A running copy says how far it has got

A backup or a restore that is running says how far it has got in one reading the
core keeps, whichever started it: a terminal, a browser, a phone, or the capture
taken before a risky operation. It says how much has been written of how much will
be, and which part is being written now. A backup's whole is what the room check
measured before it started; a restore's is what the archive's verification listed.

It also says how it is going, and the stack says it rather than leaving a reader to
guess from a quiet screen. It is `working`; `paced`, slowed on purpose, with the
limit it is held to; or `stalled`, nothing written for the minutes the operator set,
with when something last was. Stalled outranks paced: a limit slows a copy and
never stops it, so a copy that has stopped is stuck whatever it was held to.

Slowing backups down is the operator's setting, and it is off until they set a
limit. A machine that serves the household while it backs up can keep a capture
from taking the whole disk, and a backup held to a limit is not held to the time a
backup is meant to take. A restore is never slowed: it runs when something is
already wrong, and nobody is served by it taking longer.

The reading is served twice from that one source: as an event on the stream, and as
a read for whoever arrives while the copy runs ([live state](../../../20-architecture/contracts/web-api-live-state.md#a-running-copy)).

### On the companion

Backups are what an operator thinks about at the worst possible moment, and the
companion is where they are when it arrives
([N6](../n-companion/n6-taking-a-copy.md)).

The three scopes captured here are the three an operator agrees to, and `N6-R2`
requires which one — the whole stack, one service, or an existing project —
stated before the work starts and again on the result. The third is the adoption
capture described above, and it is the one most worth naming: a copy of somebody
else's directories is not the same undertaking as a copy of ours.

Retention prunes. `N6-R3` requires what a new copy removed to be reported with
that copy, because it is housekeeping the operator did not ask for individually
and would otherwise meet as an archive that is simply absent. Capture can also be
paced deliberately (`E3-R18`), and `N6-R4` requires a paced copy told apart from a
stalled one, each as the stack says it — on a progress view watched from somewhere
else, that difference is the entire reason to look. And a restore may land data somewhere other than where it
came from, which `N6-R5` requires the app to say: a restore that silently
relocated a library is a restore its operator will believe failed.

A rehearsed run is labelled as a rehearsal wherever its result appears, and is
never phrased in the past tense (`N6-R1`). Unlabelled, it is the report of a
backup that does not exist. The capture taken before an adoption is one the
operator meets mid-decision rather than having asked for, so `N7-R4` requires it
stated before that decision is agreed to rather than mentioned after it.

`none` is an answer. A listing that could not be read is a different one, and
`N6-R9` forbids showing the second as the first.

## States

| State | Meaning |
|-------|---------|
| `none` | No backups exist |
| `current` | A recent backup exists |
| `stale` | Newest backup predates significant changes |
| `creating` | Capture in progress |
| `verifying` | Validating an archive before restore |
| `restoring` | In progress |
| `restore-failed` | Failed; prior state described |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Services cannot be stopped | Use each service's own backup mechanism where available; otherwise report reduced confidence rather than capturing a live database silently. |
| Insufficient disk for a backup | Detect before starting. |
| Restore from a newer lemonfiber version | Refuse; state the version gap. |
| Restore from a much older version | Attempt with a compatibility warning; a schema-incompatible archive must be refused rather than half-applied. |
| Archive corrupt | Detect during verification, before overwriting anything. |
| Restore while the stack is running | Stop affected services first; state what will stop. |
| Restore with a different data root | Detect the path difference and offer to re-point rather than restoring paths that don't exist. |
| Restore onto a machine with no data root | Keep the archive's; say which it is and whether it is there, with what to do where it is not. |
| A restore puts back state a part lemonfiber claimed keeps | Once every check has passed and the archive is read and found safe, and before anything is overwritten, forget lemonfiber's record that it claimed each part whose state the restore puts back: for one service, that service and each service whose own `joins` or `with` reach it, directly or through another; for the whole stack, every part, since its archive need not carry that record. A service the restored one runs beside keeps its record. Where that record cannot be read or written, refuse as `RESTORE-13` and touch nothing. A restore refused for any other reason keeps the record, and one stopped after the forgetting and before it moved anything writes it back as it was, refusing as `RESTORE-13` where it cannot. The next start asks who holds each part again (`E3-R20`, `ARCH-R982`). |
| An archive of one service holds entries outside that service, or names its service other than exactly by its id | Refuse it as `RESTORE-4` before anything is written, keeping lemonfiber's record of who holds each part and every device key; a name not shaped as a service id (`ARCH-R986`), such as `Sonarr`, or not exactly the id of a service the stack or an installed plugin runs, is refused once the archive's own manifest is read and before any entry is staged. A name neither runs is `RESTORE-4` only where both were read; where the stack could not be read, whether or not the record of what is installed could be, refuse with the stack's own refusal of its manifest, and where the stack was read and that record could not be, as `PLUGIN-4`, naming the record. A single-service restore writes that service's configuration directory and mount tree alone, whatever else the archive carries (`E3-R20`). |
| Backup includes credentials no longer valid | Restore them; report which fail validation afterwards. |
| Nothing a backup covers holds a file | Refuse as `BACKUP-8` and write nothing (`E3-R21`). An adoption or a removal goes on without an archive and says so. A directory that is there and cannot be read, or whose place cannot be determined, is a failure, `BACKUP-9`, and never nothing. |
| A directory a service keeps its files in is not where a backup looks for it | Nothing to back up only where that service never ran. Where a container of it exists, or lemonfiber's record of the stack's last start holds it, refuse as `BACKUP-9`, naming the directory: its files may lie somewhere else (`E3-R21`). |
| One part of the whole stack, or one directory of a setup being adopted, holds no file | Take the backup and name each such part in the answer (`E3-R21`). |
| The container engine does not answer | Refuse the backup or the restore and change nothing; say to start the engine first (`E3-R23`). |
| An earlier restore was cut off | Put its old copy back where nothing took its place; otherwise keep that copy under a name of its own, say so with its size, and go on with this restore (`E3-R20`, `ARCH-R1012`). |
| An update of a plugin was cut off before a restore | A restore of the whole stack goes ahead: it replaces what the update left half-way, moves what was kept for it out of the way and says where it is. A restore of one service waits until the update is put back (`ARCH-R1010`). |
| A service's files belong to another user than the operator | They are copied and put back with their owners, and nothing runs as that user (`E3-R22`, `ARCH-R1011`). |
| A service keeps state in its mount tree | A backup of that service holds it beside the configuration directory, and a restore puts both back (`E3-R22`). |
| Operator wants media backed up | Out of scope. State it and point at general-purpose backup tools — pretending to solve it badly is worse. |
| Operator wants their configuration captured as it was **before** lemonfiber touched it | This is what the capture before an adoption is for, and it reads the existing setup's own host paths rather than lemonfiber's layout. |
| The setup being adopted is still running | Adoption is refused until it is stopped. The capture that must precede it copies that setup's own service databases, and copying a live one is the corruption a backup exists to prevent; the project proved still is the **existing** setup's, never lemonfiber's, which does not exist yet and would answer "nothing running" to any question asked of it. |
| The setup being adopted mounts no host paths | There is nothing to capture, and adoption proceeds without an archive. A capture of nothing recorded as a backup would be worse than none: it reads as protection that was never there. |
| Restoring an archive of a setup lemonfiber does not manage | Refused. The archive records the host path each tree came from and lists them, and putting them back is an extraction the operator performs. lemonfiber writing into a tree it does not manage is the one step of a restore nobody can sanction on their behalf, and an automatic one would land on a setup that has since moved on. |
| Backup taken mid-update | Only meaningful pre- or post-update; take it before, never during. |
| Partial restore leaves inconsistency | Re-run [seed](../d-content/d1-seed.md) after restore to reconcile inter-service wiring. |
| Retention would delete the only backup | Never prune to zero. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **E3-R1** | Service databases MUST be quiesced or captured via the service's own backup mechanism; a live SQLite file MUST NOT be copied silently. Nothing MAY start those services while their files are copied or put back: a backup and a restore MUST hold the stack from before they ask whether it stands still until they end. |
| **E3-R2** | Backups MUST include service configuration, lemonfiber configuration, the expected-state baseline, and materialised stack files. |
| **E3-R3** | Backups MUST NOT include the media library. |
| **E3-R4** | Backups containing credentials MUST be labelled sensitive at creation and within the archive. |
| **E3-R5** | A backup MUST be taken automatically before updates, before adoption, before configuration removal, and before a restore (`E3-R30`). The capture taken before an adoption MUST cover the **existing setup's own configuration**, at the host paths the survey reports, rather than lemonfiber's layout — which holds nothing worth protecting until the takeover has happened. |
| **E3-R6** | Restore MUST support whole-stack and single-service scope. |
| **E3-R7** | An archive MUST be verified and its contents listed before anything is overwritten. |
| **E3-R8** | A corrupt or incompatible archive MUST be refused before modification begins. |
| **E3-R9** | Restore from a newer lemonfiber version MUST be refused with the version gap stated. |
| **E3-R10** | Restore to a different data root MUST detect the path difference and offer to re-point. A machine with no data root configured has no different one: the archive's MUST be kept, also where a re-point was accepted. The answer to a whole-stack restore MUST say which data root the restored settings name and whether it is there, before anything is overwritten and after. |
| **E3-R11** | Retention MUST be bounded and MUST NOT prune the last remaining backup. The newest backup there is when lemonfiber is uninstalled MUST stay beyond that bound until the operator removes it or everything has been restored from a backup. |
| **E3-R12** | Insufficient disk space MUST be detected before capture begins. |
| **E3-R13** | Restore MUST report which restored credentials subsequently fail validation. It MUST validate them at the first start after the restore, whichever surface starts the stack, once the services that start are healthy and `E3-R14` has run over them, and MUST report each as valid, refused or not known: one whose service does not run or does not answer, or that cannot be asked while the container engine is silent, is not known and MUST stay named as still to be checked until it has been. |
| **E3-R14** | After restore, inter-service wiring MUST be reconciled by re-running seed. That MUST happen at the first start after the restore, whichever surface starts the stack, once everybody `E3-R25` and `E3-R28` keep out is out and before the credentials are validated (`E3-R13`), for the services that run then: what it could not reconcile, since a service was not started or the run failed, MUST stay owed, MUST be named by that start, by `status` and by the doctor with the command that does it, MUST be done at the next start that can, and MUST NOT make the restore or the start count as failed. |
| **E3-R15** | A full backup of a typical configuration SHOULD complete within 60 seconds, where the operator has set no limit on its speed (`E3-R18`). |
| **E3-R16** | lemonfiber MUST NOT restore a captured tree it does not manage. An archive of an existing setup MUST record the host path each tree was taken from, so putting it back is an ordinary extraction the operator performs deliberately. Writing into a tree lemonfiber does not manage is the one step in a restore nobody can sanction on the operator's behalf. |
| **E3-R17** | A running backup or restore MUST be read from one reading the core keeps, whichever started it, carrying the bytes written, the bytes it will write — for a backup what the room check measured, for a restore what the archive's verification listed — the part being written now, named, and whether it is `working`, `paced` or `stalled`. The stream and the read MUST serve that one reading (`ARCH-R456`, `ARCH-R457`). |
| **E3-R18** | Slowing backups down MUST be an operator setting, off where none is recorded. With a limit set, a backup MUST write no faster than it, and its reading MUST say `paced` with that limit. A restore MUST NOT be slowed. |
| **E3-R19** | A running backup or restore that has written nothing for the minutes the operator's setting holds MUST read `stalled`, with when it last wrote, whether or not it is paced, and MUST NOT read `working` or `paced`. |
| **E3-R20** | A restore MUST forget lemonfiber's record that it claimed each part whose state it puts back, after every check that can refuse it has passed and the archive has been read and found safe, and before it overwrites anything. In the same write it MUST keep, for each of those parts that record said anything of, that who holds it is to be asked again (`ARCH-R982`). For a single-service restore those parts are the restored service and every service whose own `joins` or `with` reach it, directly or through another; a service whose `joins` or `with` name a service its plugin does not bring; or every part where what is installed cannot be read. A service the restored one itself runs beside or joins keeps its record, since a single-service archive holds only the restored service's own configuration directory and mount tree. For a whole-stack restore they are every part, since an archive of the whole stack need not carry the record of who holds its parts; one that does puts its own back. Where that record is there but cannot be read, the restore MUST refuse as `RESTORE-13` (`CLAIM_UNFORGOTTEN`, HTTP 500, exiting as a failure) before it unpacks anything, and where it cannot be written, as `RESTORE-13` with nothing overwritten. Where the settings directory itself cannot be written, the restore MUST be refused as `LIFE-21` (`UNCLAIMABLE`, HTTP 500) with nothing touched, since the stack is claimed first (`E3-R1`) and the claim is written there; `RESTORE-13` is for the record alone. The forgetting MUST be the last thing before the first overwrite: a restore refused for any other reason, a rehearsed restore, and one that only lists what it would do MUST leave the record as it is; a restore stopped after the forgetting and before it moved anything MUST write the record back as it was, and MUST refuse as `RESTORE-13` where it cannot, since the next start then asks each part's adapter who holds it; and a restore refused before it overwrote anything MUST revoke no device key (`C10-R32`). A whole-stack restore MUST put the configuration back last, after every other area. A single-service restore MUST write nothing outside that service's own configuration directory and mount tree. Once the archive's own manifest is read and before any entry is staged, including when it only lists what it would do, it MUST refuse as `RESTORE-4` (`UNSAFE`) a name that is not shaped as a service id ([ARCH-R986](../../../20-architecture/contracts/plugin-manifest.md#requirements)), such as `Sonarr`, `sonarr/` or `sonarr/.`, and a name so shaped that is not, letter for letter, the id of a service of the stack or of an installed plugin, since a filesystem that ignores case would unpack `Sonarr` into the real directory while the record of `sonarr` survived. A name neither runs MUST be refused as `RESTORE-4` only where both the stack and the record of what is installed were read; where the stack could not be read, whether or not the record of what is installed could be, it MUST be refused with the stack's own refusal of its manifest, such as `STACK-1` where its file cannot be read; and where the stack was read and the record of what is installed could not be, as `PLUGIN-4` (`UNRECORDED`), naming the record. It MUST refuse as `RESTORE-4`, with nothing overwritten, an archive holding any entry outside the areas it restores, or any entry that is not a plain file or directory. Before anything was moved over what the restore puts back, an archive that cannot be read MUST be refused as `RESTORE-1` (`CORRUPT`), and a fault writing on this machine, such as a full disk or a target that cannot be written, as `CONFIG-2` (`CONFIG_NOT_WRITTEN`), each with nothing overwritten, the record of who holds each part as it was, byte for byte, and no device key revoked. What an interrupted restore left MUST NOT stop this one: it MUST be put back, finished or kept as `ARCH-R1012` says, and the answer MUST name what was kept. A fault while the copy is put in place MUST put everything back as it was (`ARCH-R1012`), with no key dropped and no device key revoked, and MUST be refused as `CONFIG-2` (`CONFIG_NOT_WRITTEN`), saying that everything is as it was. Only where not everything could be put back MUST it be refused as `RESTORE-6` (`NOT_RESTORED`), and the refusal MUST name each service whose files are from the backup, what lies where it does not belong, and that the next command that changes something puts everything back. |
| **E3-R21** | A backup MUST be refused as `BACKUP-8` (`NOTHING_TO_KEEP`, HTTP 409), with nothing written, where every directory it covers was read and none holds a file. A directory that is not there counts as holding nothing only for a service that never ran. It MUST instead be refused as `BACKUP-9` (`NOT_READ`, HTTP 500), naming the directory and the reason and with nothing written, where a container of that service exists, where lemonfiber's record of the stack's last start holds that service, or where it is a directory a container of a setup being adopted mounts. A directory that cannot be read and one whose place cannot be determined MUST be refused as `BACKUP-9` too. A backup of the whole stack or of an existing setup MUST name each part it holds nothing of. An adoption or a removal MUST go on without an archive only where the backup before it is refused as `BACKUP-8`, or, for a removal, on the separate yes of [A6-R15](../a-getting-started/a6-uninstall.md#requirements), and its answer MUST say that no archive was made. |
| **E3-R22** | A backup of one service MUST hold its configuration directory and its mount tree ([ARCH-R228](../../../20-architecture/contracts/plugin-manifest.md#requirements)), and a restore of one MUST put both back. Both trees MUST be at rest while they are copied (`E3-R1`). What a backup will copy MUST be said, in bytes, before it copies, a directory the operator cannot read included and a file with more than one name counted under each; the room a backup and a restore ask for MUST count the same. A restore MUST put back the owner, the group and the mode each file and directory had, by the way [ARCH-R1011 and ARCH-R1012](../../../20-architecture/contracts/service-files.md#requirements) describe. A file's set-user and set-group bits MUST NOT be put back, whoever made the archive, and a restore's answer MUST name each file that had one; a directory keeps its set-group bit. Extended attributes and access lists are not kept: a file that had an access list may come back with wider rights for its group, so a backup's answer MUST name, by service, each file and directory the operator can see has one, and MUST name once each service with a directory it could not look into. Where lemonfiber cannot look on this platform at all, a field of the answer MUST say so and no warning MAY be raised for it. A file with more than one name MUST be in the backup under each of them. A backup's answer MUST name, by service, each symbolic link, socket and other entry that is neither a file nor a directory and so was left out. |
| **E3-R23** | A backup and a restore MUST be refused where the container engine does not answer, a backup as `BACKUP-4` (`STILL_RUNNING`) and a restore as `RESTORE-7` (`STILL_RUNNING`), with nothing written: nothing else can say whether a service is still writing its files. The refusal MUST say so, MUST tell the operator to start the engine first, and for a backup MUST say in one line where the services' directories are, so they can be copied by hand. |
| **E3-R24** | A restore MUST NOT bring back what was taken away since the backup was made. In the copy it makes, before any of it is put in place: the operator's password MUST be today's; a plugin that is installed now MUST keep only the permissions of the backup that it still has, and one that this machine's own record of plugins does not hold MUST come back without the approval to reach the core ([ARCH-R990](../../../20-architecture/contracts/plugin-manifest.md#requirements)); a key for the web API that was revoked since MUST stay revoked; an invitation withdrawn since MUST NOT be claimable; a phone whose push address was removed since MUST NOT have it again; and a member who no longer receives on a notification service that is still there MUST NOT receive on it again. Who left the household MUST be kept out as `E3-R25` says. A setting that exposes something which is not exposed now, a password or key of a service that was replaced, and an earlier pairing certificate were changed and not taken away, so they come back as the backup has them. Before it overwrites anything, and in a rehearsal, a restore MUST name, with the backup's date, each kind of these in which something differs, and for each whether it stays out or comes back: names and counts and never a value, and of each name whether it was taken away or changed since. Of an earlier certificate it MUST say that phones paired since pair again and that, where it was replaced because its key got out, that key counts again. A kind in which nothing differs MUST be left out. Where this machine cannot tell, because it holds no record of its own of that kind or cannot read it, as on a new machine, nothing of that kind MAY be kept out by guessing, and the restore MUST say so and why. The yes MUST be for this naming as it was read: where it has changed since, the restore MUST be refused as for any other listing that moved. |
| **E3-R25** | A restore of data that holds the household's accounts MUST keep out whoever left the household since the backup was made, by the rule of [ARCH-R1022](../../../20-architecture/contracts/plugin-earlier-version.md#requirements): an account lemonfiber removed since is removed again; any other that is not in the household now, or is switched off in it now, is switched off, and the restore's answer names it with the command that gives a new way in, as `E3-R28` has it. People are told apart by the identity the media server gives them and never by name. The account lemonfiber signs in with, and the last account that administers the media server, MUST NOT be kept out, and the restore's answer MUST name the last one and why it stayed. An account is the last where no other that administers the media server and is switched on would be left in the restored data. Where an account that administers the media server is switched off, that role MUST be taken from it first, or in the same write, and the restore's answer MUST say that the account lost it, and that the role is given back in the media server once the account has a new way in, and not before. Who is in the household now is what the media server says on the data it has now: a restore asks it while the stack is stopped, by starting that service alone, where only this machine reaches it. Where no account it holds now is, by its identity, one of the restored data's, it was set up anew since the backup was made: its answer MUST count as none, as MUST one that names no account administering it. Where it holds no accounts here, does not answer or its answer counts as none, only whoever lemonfiber noted as removed MUST be kept out. Where the restored service declares `accounts_at`, the same holds for a restore as for an undo, and its answer MUST say so. lemonfiber MUST note each member it removes, by identity and name with the moment, readable by its owner alone; no restore MAY replace that note, it MUST be in no backup and in no support bundle, and an uninstall that removes the configuration MUST remove it. Where that note began after the backup was made, who was removed before it cannot be told. Before the yes the restore MUST say how it will tell who left, what it cannot tell, and that whoever joined the household since the backup was made has to be invited again; its answer MUST name who was kept out, what could not be told, and each member who is in the household now and not in the restored data, as somebody who needs a new invitation. Nobody kept out MAY sign in meanwhile: once the restored data is in place that service MUST be started first, alone and where only this machine reaches it, and nothing else of the stack MAY start before nobody of them is left in it. Where that cannot be done, that service and what leads the household to it MUST stay stopped and the rest of the stack MAY start; the refusal MUST name why, and the commands that try again and that restore another backup. Where it was cut off, the next command that starts something MUST do it first, by the same rule. lemonfiber MUST keep what the last restore came to for the household, so that it can be found after the answer is gone: who was removed or switched off, who has to be invited again and what could not be told, with the moment of the restore. The operator's reading of the household MUST carry it, and nothing a member can read MAY. Each name MUST go once that person is switched on or invited again, or is in the household again; the rest MUST go with the next restore of data that holds the household's accounts. It MUST be readable by its owner alone, MUST be in no backup and in no support bundle, and an uninstall that removes the configuration MUST remove it. |
| **E3-R26** | A backup in a format this lemonfiber does not read MUST be refused as `RESTORE-3` (`INCOMPATIBLE`), before anything stops and with nothing changed, naming the version of lemonfiber that made it, which can put it back. The list of the backups kept here MUST name each one this lemonfiber cannot put back, with why. |
| **E3-R27** | Once a restore of the whole stack has put lemonfiber's own configuration back, each lemonfiber command the machine's service manager keeps running MUST be started again as it is installed, so it goes by what was put back; one that did not run MUST NOT be started. The restore's answer MUST name each one that was started again, and each that goes on with the settings and the certificate it started with, with the command that starts it again and, where lemonfiber tried and could not, why: the web console, which only whoever started it can start again, is always one of these. Where the restore was cut off and a later command does its last steps, that command MUST name what still runs and MUST NOT start it again, since it can be one of them itself. A key or permission a restore took away MUST be refused by a console or listener that is running already, without its being started again. |
| **E3-R28** | An account that is in the household on both sides comes back switched on only where the restored data and the media server now agree on whether it has a password, and where lemonfiber has not ended its password since the backup was made. An account has none where it opens without one. That MUST be told by signing in to it without one, once, on the data the media server has now and on the restored data, and never by what the media server reports of it. On the restored data this MUST happen where only this machine reaches that service, before anybody else can. A session that opens this way MUST be ended at once. The try MUST NOT lock an account: the count of wrong passwords MUST be read first, MUST be lowered for the try where one more would lock the account, and MUST afterwards be what it was before. Where lemonfiber stops halfway, the count that was there MUST be put back at its next start. A try that opens leaves the account looking used, so whatever judges by that mark ([D6-R21](../d-content/d6-household-identity.md#acceptance-criteria)) MUST read it before the try. An account that is switched off or locked MUST NOT be tried: whether it has a password is then not known, and it MUST NOT come back switched on. One that refuses every password in the restored data because its one-time code was used has a password: it MUST count as one that asks for it, without a try, where lemonfiber's own record says that a code opened it before that data was saved and that nobody chose a password since. The same closed state without that record is a lock, and is not known. An account the restore keeps off, already off in the restored data or not, MUST have its count of wrong passwords put at none, so that nothing that ends a lock lets it in again. Each account that opened without a password MUST be named to the operator as that, whether it was switched off for it or stays on, with what gives it one. A rehearsal MUST NOT try any account, and MUST say that this is told only when it is carried out. One the backup holds without a password and that has one now would open to anybody who knows the name; one the backup holds with a password that was taken off since would open to a password that no longer counts. Each MUST be switched off before anybody can reach that service, and MUST be named as somebody who needs a new way in, with the command that gives it. That MUST be a reset as [D6-R10](../d-content/d6-household-identity.md#acceptance-criteria) has it, but for an account whose sign-in an outside service answers: lemonfiber holds no password of it to end, so it MUST be named with what to check at that service before it is switched on at the media server. The restore MUST say that switching any other account on at the media server itself lets the older password open it again, or anybody who knows the name where the restored data holds none. One that cannot be told on the restored data MUST be switched off and named, as one that opens is, but for one whose sign-in the media server hands to an outside service: where that is the same service now and in the restored data, the account stays as it is and MUST be named as not told, with what to check at that service; where it differs, or cannot be told, the account MUST be switched off and named. Where what the media server has now cannot be told, an account that opens in the restored data MUST be switched off, and one that asks for a password there stays as it is and MUST be named as not told. Where the account cannot be switched off, that service MUST stay stopped as `E3-R25` has it for somebody who cannot be kept out. Whose password lemonfiber ended since is told by this machine's own record of it, `ARCH-R1034`, against the moment the backup was made, and never by the backup's: one ended at that very moment counts as since. Where that record is there and cannot be read, a restore of data that holds the household's accounts MUST be refused before anything stops, which [E3-R24](#acceptance-criteria)'s going on without a record does not change; a rehearsal MUST say so too. The refusal MUST name the file, MUST say that without it whoever had their password ended since is let in again with the older one, and MUST say what to do to go on all the same. lemonfiber MUST NOT take that file away, and MUST NOT go on without it unsaid. A machine that has no such file MUST NOT be refused for it. The account lemonfiber signs in with and the last account that administers the media server are not switched off under this rule either. Where lemonfiber's own came back without a password, lemonfiber MUST give it the one it holds for it before anybody can reach that service. Where lemonfiber holds none for that account, it MUST make one and keep it first. Where it cannot give the account that password, that service MUST stay on where only this machine reaches it, with what leads the household to it stopped, until that account opens with the password lemonfiber holds and no longer without one: the refusal MUST name the account and why, the address on this machine where its password is set, how to read the password lemonfiber holds for it, and the command that goes on, which MUST look again first; the rest of the stack MAY start. Where the other came back without one and has one now, where that cannot be told, or where lemonfiber ended its password since the backup was made, that service MUST stay on where only this machine reaches it, with what leads the household to it stopped, until it has a new one: the refusal MUST name the account, the address on this machine where a password is set, and the command that goes on, which MUST look again first; the rest of the stack MAY start. Where it has no password now either, it stays as it was, and MUST be named. In the copy, the record of invitations MUST keep of the backup's only those that still stand today, so that no window of the backup's can end on somebody who has joined since. Before the yes and in its answer the restore MUST say that every member signs in with the password they had when the backup was made; each whose password the media server records as changed since MUST be named with it in the answer, as somebody whose password of today does not work, and the restore MUST say that the media server may not remember every change. |
| **E3-R29** | A backup MUST note, for each service whose files it holds, which release those files are of and what brought it: the plugin with its version, or lemonfiber with its version for a service of the stack it carries; and the version of the service that last started on that data (`ARCH-R1049`). A restore of one service MUST be refused as `RESTORE-15` (`NEWER_DATA`, HTTP 409), before anything stops and with nothing changed, where the backup's files are of a later release than the one this machine runs; the refusal MUST name the service, both releases and what to update first. Which is the later MUST be told by the version of what brought the service, and never by the name of an image; where both run the same image they are of the same release. Before the yes, a restore of one service MUST name an earlier release and say that the service may convert its files when it starts; where the backup does not note a release, or the two cannot be ordered, it MUST say that this is not known, and MUST NOT be refused for it. A restore of the whole stack brings the releases back with the files, so none of this is asked of it. Where the service declares `data.from`, `ARCH-R1048` and `ARCH-R1049` hold for it as well, and the stricter one decides. |
| **E3-R30** | A restore MUST first make a backup of what it replaces, in the same scope and by the same rules as any other backup: of the one service, or of the whole stack. It MUST be made once every check that can refuse the restore before anything is replaced has passed, and the first thing the restore replaces MUST come after it is written whole. Before the yes, the restore MUST say that it will be made, of what, and the bytes it takes, and MUST count its room beside what the restore itself needs. Where that backup cannot be made, for want of room or for any other reason, the restore MUST be refused as `RESTORE-16` (`NOT_BACKED_UP`, HTTP 409) with nothing changed, and the refusal MUST say why, with how much is missing on which disk where that is it, and name what the restore would replace for good. It MUST go on without that backup only where the operator agrees to exactly that, in an answer of its own beside the yes to the restore, as an uninstall without a backup is agreed to ([A6-R15](../a-getting-started/a6-uninstall.md#requirements)): on the command line, in the console and over the web API alike. That agreement MUST be for the reason and for what would be lost as they were read, so where either has changed since it MUST be asked again. It stands for the missing backup alone: it MUST NOT let a restore go on that is refused for room of its own, by `E3-R29`, or by what `E3-R24`, `E3-R25` and `E3-R28` keep out. A rehearsal MUST say whether that agreement would be asked. The answer of a restore that went on without MUST say that nothing leads back. A service's directory that is not there holds nothing to keep and MUST NOT refuse the restore, whatever ran there before; where nothing at all is there, no backup is made. The restore MUST say either before the yes. Making it MUST NOT remove the archive that is being restored. Its answer MUST name the backup and the command that puts it back. That backup MUST be passed over where older ones are pruned until each service whose files were put back has been healthy after a start; a service that declares no health check counts once it has run for as long as a start waits for one to settle. One that no start brings up, because nothing the operator runs asks for it, is not waited for. Where a restore of something is asked for before that, the backup made first stays the protected one, because it holds the last state anybody saw working; the one the later restore makes is an ordinary one, and the listing MUST say which of the two is protected. Once the services have been healthy, the act that saw it MUST say that the backup counts as an ordinary one again. Until then `lemonfiber status` and the doctor MUST name what was restored and has not been healthy since, with the date, the backup with its size, the command that puts it back and that the backup may be deleted; so MUST a start after which one of those services is not healthy. Nothing else MAY remove it. Putting it back is a restore like any other. |
| **E3-R31** | A backup MUST say that the data of a media server lemonfiber does not run is not in it. Where a backup holds a connection to a media server lemonfiber does not run, the restore MUST find that the server answers with the id in that connection before it signs in or writes there. Where another id or none answers, it MUST bring the connection back as not connected, send no credential, and say how to connect again. It MUST revoke there only keys whose SHA-256 this machine or the backup recorded, MUST keep this machine's record of a connection made or ended since the backup over the backup's, and MUST NOT bring back a connection the operator ended since. |
| **E3-R32** | Where a restore brings back the household's accounts and the media server cannot say who is in the household now, as on another computer, so nothing here can say who left since the backup was made, the media server and what leads the household to it MUST stay stopped until the operator has said yes to who comes back. The same yes MUST be asked, though the media server says who is in the household now, where its plugin offers no way to tell whether an account has a password and anybody is switched off for that (`E3-R28`). Before the yes to the restore itself, the restore MUST say that this will be asked. Once the restored data is in place it MUST be read where only this machine reaches it, after `E3-R25` and `E3-R28` have kept out whom they can, and the restore's answer MUST name each account that comes back switched on, those that administer the media server first and each with whether it can be kept out, MUST name beside them each account that comes back switched off, with why where it could not be told whether it has a password and with the command that gives a new way in, and MUST name what says yes and what keeps somebody out. The yes MUST be for exactly those names, those that come back switched off among them, by the identity the media server gives them: where they have changed since they were read, it MUST be refused and asked again. No other yes counts as it: not the one to the restore, not one a start is given beforehand, on the command line as `--yes` or otherwise, and not a scheduled start or one at a login, each of which MUST leave the media server and what leads to it stopped and MUST name who waits, or that somebody does where nobody reads its answer. A restore nobody attends MUST stop there and wait in the same way. The rest of the stack MAY start meanwhile. `E3-R14` MUST NOT run before the yes. Until the yes the operator MAY keep out any account the list names, each with a yes of its own, but for the account lemonfiber signs in with and the last one that administers the media server, which MUST be refused with why; whoever is kept out is no part of what is said yes to, and MUST be switched off by the rule of `E3-R25` before anybody but this machine reaches the media server. The yes MUST start nothing itself, and MUST say what goes on. It and the keeping out MUST be possible on the command line, in the console and over the web API alike, by the operator alone, and the names MUST be readable there until the yes. They MUST be kept on this machine alone, readable by its owner, in no backup and in no support bundle, and MUST go with the yes, or, where somebody is kept out, once they are out. Where the restore was cut off before it could name them, the next start MUST name them and wait in the same way. Where the restored data holds nobody but the account lemonfiber signs in with, nothing is asked. |

## Related

- [E4 Rollback](e4-rollback.md) — the quick path for recent changes
- [E1 Stack updates](e1-stack-updates.md) — the mandatory pre-update backup
- [A6 Uninstall](../a-getting-started/a6-uninstall.md) · [A5 Migration](../a-getting-started/a5-migration.md)
- [A7 Credential management](../a-getting-started/a7-credential-management.md)
- [J6 Recovery](../../journeys/j6-recovery.md)
