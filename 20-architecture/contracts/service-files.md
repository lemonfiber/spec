# Contract: copying a service's files

**Status:** Accepted

How lemonfiber takes a service's files out and puts them back, for a backup, a restore, and
the version an update keeps. [E3](../../10-functional/features/e-maintenance/e3-backup-restore.md)
says what the operator is promised; this page says what makes it hold. Its requirements are
listed under [Requirements](#requirements) below.

## Why the engine does it

A service may write its files as a user of its own. The operator then cannot always read
them, cannot give them back to that user, and cannot delete them. The container engine can do
all three, and it does so without running anything: it hands out an archive of a container
that was created and never started, and unpacks one into it.

**One way, for every service.** Files the operator owns take the same road, so a restore does
not depend on who happened to write a file.

**An adoption is not a service's copy.** The backup before an adoption copies the directories
of somebody else's setup, which are no service of the stack's. It reads them as the operator,
and what the operator cannot read is refused as `BACKUP-9` (`E3-R21`).

**Nothing is fetched.** The container is made from an image with nothing in it, which the
engine makes from an empty archive. A restore therefore works where the service's own image
is gone and no registry answers.

## How a copy goes back

| Step | What stands on disk | Cut off here, the next act |
|------|---------------------|----------------------------|
| Stage | The new copy in `<directory>.restoring`, beside the old | takes the staged copy away; the old one was never touched |
| Compare | The same | the same |
| Switch | The old one renamed to `<directory>.replaced`, the new one in its place | puts the old one back where its place is empty; otherwise keeps it as `<directory>.kept-<time>` |
| Settle | The old one renamed to `<directory>.discarded-<time>`, then deleted | deletes it |

lemonfiber's own files go back in the same act, by one record of every place it switches:

| Cut off | The next command finds | It does |
|---------|------------------------|---------|
| while the copy is made | copies beside, no record | nothing; the next restore takes them away |
| from the record to the last rename | the record, unfinished | puts everything back as it was |
| after the last rename | the record, finished | does what is left, the people kept out first |
| after the last step | no record | nothing |

The names tell a restore that finished from one that was cut off: `.discarded-` is only ever
written after every directory was switched.

**The comparison is what makes an unfamiliar engine safe.** An engine that maps users
differently may hand back another owner than it was given. That is seen while the old files
are still in place.

**Deleting needs no other user.** The operator can empty a directory they own, whoever owns
the files in it. So the engine unpacks the directories alone, as the operator's, over the
copy that is about to go, and lemonfiber deletes it.

**What does not come along.** Extended attributes and access lists are lost on this road. A
file may have more than one name; the engine writes its content once and names it again, and
lemonfiber stores the content under each name, since an archive it restores holds no links. A
file's set-user and set-group bits are left behind: with its owner put back, a file from an
archive could otherwise run as root for anybody on the machine. A restore names each file that had one.

An access list has a bound of its own on what the group may do, and without the list that
bound becomes the group's right. The archive does not say that a file had one, so lemonfiber
looks at the files themselves, and says so where another user's directory keeps it from
looking.

**A directory that is a mount point cannot be renamed.** Its contents are switched one by one
instead, from a list written before the first is moved.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1011** | lemonfiber MUST read and write the files of a service through the container engine's archive of a container it creates and never starts, one for each service, whoever owns the files, and MUST NOT read or write them another way for a backup, a restore or the version an update keeps (`ARCH-R1008`). That container MUST mount the directories of that service being copied and nothing else, read-only where they are read, and only copies not yet in use where they are written; MUST have no network, no published port and no capability; and MUST be made from an image that holds nothing, made on this machine from an empty archive, so no registry is asked. It MUST carry a name and a label of its own, MUST be removed when the copy ends however it ends, and one an interrupted act left MUST be removed before the next backup, restore, update or start of the stack. An archive's entries MUST pass every check a restore makes (`E3-R20`) before any is handed to the engine. |
| **ARCH-R1117** | Before a container of the stack is taken away, by a start, a stop that removes it, an update of the stack or of a plugin, a removal, a restore, a switch or an uninstall, lemonfiber MUST ask the engine which volumes without a name that container has, and MUST record each with its service, its path inside the container, the volume and the time. Where a container is created again and the version that is to run declares no mount at the path of such a volume, the new container MUST be handed the same volume. Where the image it is created from declares no volume at that path, so that the engine would not hand it on, lemonfiber MUST carry the files to `mounts/<service>/<path inside the container>` first, as for a removal, and MUST say that they are there and that this version does not read them. The record MUST keep a volume a service had before beside the one it has now. Where a mount is to be filled, the volume the container has MUST be carried if it holds a file, and otherwise the last one on record that does; every other one on record that holds files MUST be named with how to get them out, and MUST NOT be copied. Where the version that is to run declares a mount at that path (`ARCH-R227`) and nothing lies in the mount, lemonfiber MUST carry the volume's files into it before that version first starts, whatever their size, from the container that is there or else from the record. An empty volume is nothing to carry and nothing to name. It MUST first compare what they take with the free space of the filesystem the mount is on, and MUST refuse with both numbers, before anything is stopped, where that is short. The service MUST be stopped before its files are read. The copy MUST stand complete beside the mount, by the way `ARCH-R1011` describes, MUST be read back and hold the same number of files, each of the same size, MUST be on the disk, its files and its directories, and MUST only then take the mount's place by a rename. One that was cut off MUST NOT count as done, MUST NOT be mounted into a service, and MUST be made again from the start. Files MUST keep their owner and mode where the platform keeps them. A link MUST NOT be followed or carried over; the links left out MUST be named with their count and MUST NOT count as files. A mount that holds something lemonfiber did not carry there MUST be left as it is, and MUST be named with the volume whose files were not carried into it. lemonfiber MUST NOT write or remove the volume, and MUST say what was carried, how large it is, that the old copy stays and how to remove that one volume. A volume that holds at its top something under a name lemonfiber gives its own copies MUST be refused by that name. |
| **ARCH-R1118** | Where a volume `ARCH-R1117` speaks of cannot be carried over, that service alone MUST be refused, with why and what to do: its container and volume MUST stay as they were, and the other services MUST go on. A removal and an uninstall MUST say where the files stay. Files still in a volume without a name MUST be carried over first, to `mounts/<service>/<path inside the container>` where the installed version declares no mount there, or the removal or the uninstall MUST be refused before it takes anything. The operator MUST be able to say, by an option of its own and told what it means, that the files stay in the volume: the act MUST then go ahead, leave the volume as it is, and name it with how to get the files out. lemonfiber MUST NOT choose that by itself nor offer it as what a question assumes. An uninstall that only stops the containers MUST carry nothing over, since each container keeps its volume. A service that a new version of a plugin no longer has MUST be treated as one that is removed. Where the engine answers and does not say which volumes a container has, the removal or the uninstall MUST be refused. Where the engine cannot be reached, an uninstall goes on (`A6-R7`): it MUST take no container and no volume away, and MUST say that files may lie in volumes it could not ask about, with how to find them. After a removal, a later install MUST name such a directory and MUST use it only where its manifest declares that mount. The version put back after an update that did not hold MUST be given the mount that was filled. A record MUST go once its files are carried over, and one whose volume is gone MUST be said and is no failure. A volume without a name that no container and no record points to MUST NOT be copied. At a start, for as long as a mount marked `spared` is empty, lemonfiber MUST name each such volume that holds files, with how to get its files out and that it cannot tell whose it is. The doctor MUST say, in one note that counts as no fault, how many such volumes there are, that they may hold files, that it did not look inside them, that it cannot tell whose they are, and how to find them, for as long as a plugin with such a mount is installed. |
| **ARCH-R1119** | A mount (`ARCH-R227`) MAY say `spared = true`, where what the people of the house put into it lies there and is not the service's own state. An undo of an update, an update that does not hold, one that was cut off, a removal, and every uninstall but the one that removes the media (`A6-R1`) MUST leave such a mount as it is: they MUST NOT copy it into the version they keep, replace it, empty it or remove it. It MUST count where either version of the plugin says it, and MUST hold in the same way for a mount files were carried into (`ARCH-R1117`), whatever its manifest says. The rehearsal of an undo, of a removal and of an uninstall MUST name each directory it leaves, and the answer of each of these acts MUST name it with why. Where files were carried into such a mount and the newer version may have changed what a service keeps there, the answer of an undo MUST say where the state from before the update is: the volume it came from while the engine still has it, and otherwise the backup made before the update. A restore MUST NOT spare it: before its yes it MUST name each such directory, how many files there are newer than the backup or not in it, and that the backup it makes first (`E3-R30`) holds them, with how to get them back. A mount that holds a service's own database MUST NOT be marked, save where what people put there lies in the same directory and cannot be parted from it, since an undo puts a database back with the version it belongs to; the review of a plugin MUST look at that, which lemonfiber cannot tell. Only the uninstall that removes the media and `lemonfiber forget` (`G8-R19`) MAY remove a spared mount, each after its own yes, before which it MUST name the directory, how large it is and how many files it holds. An uninstall that leaves one MUST say so and how to remove it by hand. |
| **ARCH-R1126** | A download somebody adds without a category MUST land beneath the data location, an unfinished one as well, in every first-party download client. On an install already set up, the folder it lands in MUST be changed only where it is still exactly the one lemonfiber or the image set, and nothing already downloaded MUST be moved for it. A folder somebody chose MUST be left as it is. Where a client has one folder for everything, a chosen folder beneath the data location MUST stay, with each category filed beneath it; one outside it MUST be refused, naming the folder and what to do, before anything is changed. Such a folder MUST NOT be reported as filed wrongly, and nothing lemonfiber does for that client MUST be held back for it. |
| **ARCH-R1129** | From minor `3`, each entry `filed` of `download.torrent@1` and `download.usenet@1` answers MAY carry `one_folder`, the one folder the client keeps every download beneath, by its path inside its container. A client that has one MUST answer it on every entry, and MUST refuse `file_under`, before anything is written, where that folder is not beneath the data location (`ARCH-R1126`). The core MUST judge that by the path as it is written: below `/data` and not `/data` itself, with no `..` in it, and each category's own folder beneath it by the same rule; it follows no link. The core MUST read a client that answers none as one that has a folder for each category. |
| **ARCH-R1012** | A copy put back MUST stand complete beside what it replaces before anything of the service is moved. It MUST be read back and compared with the archive by name, size, owner, group and mode, where a file's set-user and set-group bits are expected to be gone and nothing else is, and where any differs nothing MUST be replaced and the refusal MUST name the first that differs with both values. A file lemonfiber then writes into it, such as a starting file with the value a secret holds today, MUST keep its owner, group and mode and MUST NOT be reached through a link. Every directory the act covers MUST then be switched, by renames within its own parent directory, or none: where one cannot be, those already switched MUST be put back, and where that fails too the refusal MUST name what lies where. Where a directory is a mount point its contents MUST be switched one by one, from a record of them written before the first is moved. What was replaced MUST be renamed to `<directory>.discarded-<time>` once every directory is switched, and then deleted, no process running as another user; where it cannot be deleted the act MUST still count as done, MUST name it, and MUST try again at the next. An act that finds one before it was cut off MUST take away what was only staged; MUST put back what was replaced where its place is empty; MUST finish or put back a switch a record describes; and otherwise MUST keep what was replaced as `<directory>.kept-<time>`, name it with its size, and go on. lemonfiber MUST NOT delete a copy so kept, and MUST count it in what the stack takes on disk. A restore covers lemonfiber's own files in the same act: all of what the backup holds MUST be put in place, or none of it. What it takes away or keeps out in those files, such as keys, claims, permissions and invitations, MUST be done in the copy, before the first rename. Each file of lemonfiber's own MUST at every moment be either the one that stood before the restore or the copy as corrected, so that no key, permission or password taken away since can stand in one, also where putting back fails. Before that rename it MUST write one record of every place it switches and whether anything was there, outside every directory a restore replaces and out of every backup, and MUST write in it when the last rename is made. A command that starts or changes something and finds that record MUST settle it first: without the last rename it MUST put everything back as it was, the record of who holds each part included; with it, it MUST do what the restore still owed, and the restore stands. A command that only reads MUST say that a restore was cut off. A record that cannot be read or settled MUST refuse every command that starts or changes something, and MUST NOT refuse one that stops. |

## Related

- [E3 Backup and restore](../../10-functional/features/e-maintenance/e3-backup-restore.md): what a backup holds and what a restore puts back
- [The earlier version of a plugin](plugin-earlier-version.md): the copy an update keeps
- [Plugin manifest](plugin-manifest.md): where a service's state lives (`ARCH-R228`)
