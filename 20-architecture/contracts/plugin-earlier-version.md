# Contract: the earlier version of a plugin

**Status:** Accepted

What lemonfiber keeps of a plugin's installed version when an update replaces it, and what
undoing that update puts back. [F6](../../10-functional/features/f-extensibility/f6-plugin-lifecycle.md)
says what the operator is promised; this page says what makes it hold. Its requirements are
listed under [Requirements](#requirements) below.

## What is kept

An install record is enough to write a plugin's own files again, and not enough to run it
again: the files it shipped are replaced by the newer version's, and its data has been opened
by a newer release. So both are kept beside the record, for one version of each plugin.

**Only the data that moves is copied.** A service that runs the same image before and after
keeps its data where it is, and nothing of it is copied. An adapter's image changes with most
updates, and its directory holds little.

| Kept | Holds a secret |
|------|----------------|
| The install record | no |
| Everything the version shipped, its starting files with their placeholders | no |
| Which parts lemonfiber held as claimed | no |
| The keyed fingerprint of each credential of its services | no, and nobody without the store's key can compute one |
| The configuration directory and mount tree of each service whose image changes | yes: whatever the service wrote there, passwords and keys among it |

The last row is why all of it is readable by its owner alone. The secrets files and
`upstream.json` are left out: lemonfiber writes both again from the secret store, with the
values of today.

## What goes back

The data goes back whole, for the services it was copied for. It is as old as the update,
and two things in it must not be: a password replaced since, and a person no longer in the
household. The first is written over the older value where the service reads it from its
environment or a starting file, and stops the undo where only the older data holds it.
Whoever was not in the household just before the undo is kept out before it can sign in:
removed again where lemonfiber removed them, and otherwise switched off, which the operator
undoes in one step. Where that fails the undo is turned back, so the household keeps the
newer version, in whose data that person is not; only where turning back fails too does the
household stay out, until a later command gets it through.

**What the undo sets aside, it keeps the same way,** so an undo is undone by the same act. A
secret only the newer version has therefore stays in the secret store, read by nothing, until
what was set aside is taken away: forgotten at once, it would lock the newer version out of
its own data.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1008** | Before an update of a plugin, or the undoing of one, writes anything, and once the plugin's containers are off, lemonfiber MUST keep the version it takes off: its install record; everything it shipped, a starting file with its placeholders in place of any value; which of its parts lemonfiber held as claimed; the keyed fingerprint (`ARCH-R276`) of each credential lemonfiber holds for its services; and a copy of the configuration directory and the mount tree of each of its services whose image the act changes or which the act drops, without what the service says it rebuilds. That copy holds whatever the service's own files hold, credentials among them, so everything kept MUST be readable by its owner alone (directories `0700`, files `0600`), MUST be taken and put back as `ARCH-R1011` and `ARCH-R1012` say, MUST be written and read through no link, a link among the service's files left out as a backup leaves it out, and MUST NOT be part of a backup, of the journal or of a support bundle; a secrets file and an `upstream.json` MUST NOT be copied. Where any of it cannot be kept, for want of room among the reasons, the act MUST NOT proceed: the version MUST be started again and the refusal MUST say why (`E1-R4`, `E1-R5`). An update, or the undoing of one, that does not hold MUST put that data back with the version. One version MUST be kept for each plugin: an act that holds replaces the one before it, and removing the plugin or uninstalling lemonfiber MUST take it away. It MUST be kept for as long as the setting `LEMONFIBER_PLUGIN_UNDO_DAYS` says: `history`, which is what holds where none is recorded, keeps it while the change record holds the update; a whole number of days from 1 to 3650 keeps it that long after the update, but no longer than the change record holds that update, without which nothing can undo it; and `0` takes it away as soon as the update holds, so no update can then be undone. One kept past that MUST count as not kept from that moment, and MUST be taken away at the next start of the stack or the next update, whichever comes first. |
| **ARCH-R1009** | Undoing an update of a plugin MUST put back the data of each service `ARCH-R1008` kept a copy of, and of no other, setting aside what each holds now as the version taken off is kept. It MUST write each secret the earlier version declares with the value held today, in a starting file on the line `ARCH-R318` finds. It MUST be refused before anything stops, naming the credential, where one whose fingerprint is no longer the one kept is of a service whose data goes back and that service reads it from neither its environment nor a starting file, so only that data holds it, telling the operator to put that replacement back first. A secret only the version taken off declares MUST leave every file lemonfiber writes, MUST be read by nothing, and MUST be held in the secret store until the version kept is taken away. The undo MUST end each grant the update gave; MUST give back each grant the update ended, but one the operator has ended since or whose service is gone; and MUST keep a grant given since only where the earlier version asks for it. Before anything stops, lemonfiber MUST ask the service that holds the household's accounts who is in the household. Before the household can reach that service on the older data, each member that data holds who was not in the household then MUST be kept out of it: removed again where lemonfiber removed them since the copy was made, and otherwise switched off and named in the report, with the one step that switches them on again; and each whose account was switched off then MUST be switched off again. An answer that names nobody who administers the service MUST count as none. Where no account the service holds now is, by its identity, one of the older data's, it was set up anew since the copy was made: what it says of who is in the household MUST count as no answer. Where there is no answer, each member lemonfiber noted as removed since MUST be removed again, and the report MUST say that nobody else could be told apart. A removal of a member MUST hold the stack, MUST be noted with each version kept that holds the household's accounts, and MUST say so where it could not be noted; where there is no answer and a removal could not be noted, the undo MUST be refused before anything stops. The account lemonfiber signs in with, and the last account that administers the service, MUST NOT be kept out, and the report MUST name the last one and why it stayed. An account is the last where no other that administers the service and is switched on would be left in the data that comes back. Where the version coming back declares `accounts_at` (`ARCH-R1021`), its data holds no account of the household: lemonfiber MUST ask after nobody and MUST keep nobody out, the undo MUST NOT be refused for that, and the report MUST say where the accounts are held, that they are as they were, that the service's own sign-in there is the one from before the update, how to change it, and that an older sign-in that must not count any more has to be revoked there. Where the service does not let an account that administers it be switched off, that role MUST be taken from it first, and the report MUST say that the account lost it and that whoever switches it on again gives it back in the service. Until nobody who is kept out is left in it, that service MUST be reached from this machine alone: published on this machine's own interface, on no network a service of another plugin or of the stack joins, whatever the operator's overlays say. Where an overlay cannot be read without what it opens, the undo MUST be refused before anything stops, naming the overlay and why. Beside that, what leads the household there, the proxy and the guard in front of the media server among it, MUST be stopped before that service starts on the older data, and MUST NOT start again before nobody of them is left in it or the undo is turned back. Where one of them cannot be kept out, the undo MUST be turned back as a whole, the version it took off put on again with its own data, and why MUST be said. Where that cannot be done either, that service and what leads the household there MUST stay stopped; the refusal MUST say first that the household cannot come in, MUST name each with why, and MUST give the command that starts them again, which MUST put the version taken off back with its data first and MUST start nothing while it cannot. The history, the rehearsal, and the act before anything stops MUST each say of every service whether its data goes back and to what moment, that what it stored since is set aside, and, of a service that holds the household's accounts, that accounts, passwords and limits changed in it since go back too. A report of an undo that put data back MUST name `lemonfiber seed`. |
| **ARCH-R1010** | Where an update of a plugin, or the undoing of one, is cut off after it began writing, the next act that starts or writes anything of the stack MUST, before anything else, put back on the version the install record names, with the data kept for it, and MUST say so; where that cannot be done it MUST refuse, naming the plugin and what stands in the way, and MUST NOT start that plugin's services. A restore of the whole stack MUST NOT wait for that and MUST NOT be refused for it. Once it has landed, what the act that was cut off kept MUST NOT be put back by any later act: it MUST be moved out of the way, not deleted, and the report MUST say where it is and that it may be deleted. Where the restore is refused, or fails before it overwrote anything, what was kept MUST stay as it was; where it fails later, it MUST stay where it is and the refusal MUST say where. A restore of anything less MUST wait as any other act does. Where the install record is gone or empty, what was kept MUST stay, and the refusal MUST name the record and where what was kept is. `lemonfiber doctor` MUST name each directory a restore of everything moved out of the way, with the plugin it was kept for, for as long as it is there. A start at boot, which nobody is there to answer, MUST instead start the rest, leaving out that plugin's services, every service that runs inside the network of one of them, and whatever leading the household there an undo had stopped, and MUST raise its warning, naming the plugin. A backup MUST go ahead and MUST name the plugin whose data it holds half-way. An update of a plugin MUST be journalled as one run under a moment no other run of the change record holds, telling an update from an install and naming the version it replaced and the version it brought. |

## Related

- [F6 Plugin lifecycle](../../10-functional/features/f-extensibility/f6-plugin-lifecycle.md) — updating a plugin, and undoing it
- [E1 Stack updates](../../10-functional/features/e-maintenance/e1-stack-updates.md) — the backup every update owes
- [E4 Rollback](../../10-functional/features/e-maintenance/e4-rollback.md) — the change record and what goes back from it
- [Plugin manifest](plugin-manifest.md) — secrets, starting files and grants
