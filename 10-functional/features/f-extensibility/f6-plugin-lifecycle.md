---
id: F6
title: Plugin lifecycle
kind: feature
area: F
audience: operator
status: accepted
maturity: building
priority: P1
labels: [extensibility, verification, updates]
requires: [F3, F4, E4]
relates: [F5, F7, E3, C9]
---

# F6 — Plugin lifecycle

**Status:** Accepted · **Audience:** Operator · **Area:** F — Extensibility

---

## Purpose

Say what actually happens when a plugin is added, and what happens when it is taken away —
including when either goes wrong halfway.

Installing a plugin is the most consequential thing an operator can ask lemonfiber to do
to a working stack. It can add a service, take over a capability another service was
filling, rewrite wiring and change settings the household depends on. A design that got
everything else right and left this as "we write the changes and hope" would be worse than
having no plugins at all, because the failure lands on a stack that was working.

So the lifecycle is built on the machinery that already exists for exactly this problem.
Every change a plugin makes is journalled. Verification runs over what it changed, not
just over what it claimed. A failure anywhere reverses what was done. And removal is not a
second, parallel implementation of undoing — it is a rollback with a name on it.

## Behaviour

### Rehearse first: shown, not guessed

Before anything is written, an install can be **rehearsed**. The rehearsal states exactly
what would change: which services would start, which capability would change hands, which
settings would be rewritten and from what to what, which secrets would be captured, which
hosts would be reached, and which of the plugin's proofs would run.

A rehearsal touches nothing. It is the answer to "what is this about to do to my stack",
given before the stack finds out, and it is the same account the install will follow.

### Then its proofs, then the stack's own verification

An install is not done when the writes succeed. Two things must hold, in order:

1. **The plugin's declared proofs pass** — it works.
2. **The stack's own verification passes over what the plugin changed** — everything else
   still works.

A warning about a service the plugin itself brings, such as the caveat that a firewall
rule may not apply to a port it publishes, is the service's own and not something the
install broke: it is reported, naming the check and the service, and the install stands.
So is a warning about no service at all, about the machine rather than a part of the
stack, such as the disk having become small for the chosen quality once the plugin's
images are pulled: it is reported, naming the check, and the install stands.
A warning about any other service, and any failure, fails the verification.

The second is what a plugin cannot check for itself. A plugin can substitute a media
server, pass every one of its own proofs, and leave the request service unable to sign
anybody in. Its proofs were never going to catch that; the stack's own checks are.

### Either failure reverses the install

If the proofs fail, or the stack's verification fails, the install is **put back** through
the journal — the same rollback machinery that reverses an apply, with the same honesty
about what it cannot reverse. An operator is not left with a half-installed plugin and a
broken sign-in.

A directory the install made for its own services goes back with whatever its
containers wrote into it, so a part whose install did not hold is offered that install
again rather than read as having run here (`F6-R18`). A directory that was there before,
or that anything else uses, is left as it was.

Where the reversal itself cannot complete — a service unreachable, a value changed by hand
in the meantime — the exact resulting state is reported. Never "something went wrong":
which changes went back, which did not, and what each of those leaves.

### Removal is a rollback with a name on it

Removing a plugin replays its journalled changes in reverse. It inherits every refusal the
rollback layer already makes: a setting edited by hand since is drift and is not silently
overwritten; a change a later change depends on is refused until that one goes back; a
move that re-points a location says plainly that data does not follow it.

There is no separate "disable". A plugin is installed or it is not, because a third state
in which a plugin is present but inert is a state nothing else in this product has and one
an operator would have to keep in their head.

What a service wrote into its own directory is the operator's, so a removal leaves it,
says where it is and to delete the directory if it need not be kept. Installing the
plugin again finds it there. It works again as it did, because the passwords and keys
lemonfiber made for that data are kept as long as the data is. One the operator gave is
forgotten: they know it, and the next install asks for it. A directory another plugin has
files in stays as well, and the removal says whose they are. Both are removals that worked. One that left something
of lemonfiber's own, or a container still there, or a directory whose contents it cannot
account for, ends as a failure and names it (`F6-R13`).

### Updating is removal and installation, judged as one

A plugin update is the old one going back and the new one going in, rehearsed as a single
account and reversed as a single unit if either half fails. An update that left a stack
between two versions of a plugin would be the worst of both.

Each update keeps the version it replaces: its record, everything it shipped, and a copy of
the data of each service the update moves to another image
([ARCH-R1008](../../../20-architecture/contracts/plugin-earlier-version.md)). The data matters
as much as the version. A service converts its database for a new release the first time it
starts, and the older release can no longer read it. So an update that does not hold puts
that data back along with the version, and so does an undo.

### An update can be undone

Undoing an update is an update in the other direction, whose source is the kept version. It
takes the same steps, asks the same proofs, and keeps the version it takes off, so it can be
undone in turn (`F6-R19`). Three things follow, and each is said before anything stops
(`ARCH-R1009`):

- **The data goes back to the moment of the update**, for each service that ran another
  image before it. What the service stored since is set aside, and undoing the undo brings it
  back. A service on the same image keeps its data as it is.
- **Passwords do not go back.** Each secret keeps the value it has today, and is written into
  the older files. Where a password lives only inside the data that goes back, and was
  replaced since, the undo is refused, because nothing could tell the older data the new one.
- **Nobody comes back uninvited.** A household member removed since the update is removed
  again before the household can reach the service. Anybody else who was not in the household
  just before the undo is switched off, not removed, and the report says how to switch them on.

One version is kept for each plugin, so an undo goes one update back. How long it is
kept is the operator's setting, `LEMONFIBER_PLUGIN_UNDO_DAYS`: as long as the history
holds the update, or a number of days, which the history then holds the update for. The
copy holds what the service's own files hold, passwords among them, so only its owner
can read it, and removing the plugin takes it away.

`lemonfiber update stack` updates each plugin on its own, so each of those updates is undone
on its own. A service of a stack of the operator's own goes back only by a restore
([E4](../e-maintenance/e4-rollback.md)).

### Capability negotiation, not version pinning

A plugin says what it needs of lemonfiber. If something is missing, the refusal names the
missing capability — not a version number. A plugin keeps working across upgrades for
exactly as long as what it actually uses still exists, and when it stops working the
message says which thing went.

### Every surface can do it

What is installed, and installing, updating and removing, are as much the web
API's as the command line's (`G1-R1`). The read answers with the envelope
`lemonfiber plugin installed` answers with, and each of the three is an action
taking the argument the command takes and answering as the command does
(`ARCH-R47`, `ARCH-R48`). Each can be rehearsed over the API, and a rehearsal there
writes nothing, exactly as one at the command line does. Why these are writes of the
web API while a credential's replacement stays at the terminal is
[ADR-0031](../../../00-overview/decisions/0031-a-plugin-and-a-choice-are-web-writes-a-credential-is-not.md).

A record that cannot be read is refused over the API as it is at the command line.
An empty list is the answer for a machine with nothing installed, and a surface that
received one for a record it could not read would report a stranger's service as
absent.

### On the companion

Installing, and what is installed, is what the companion's plugin surface is for
([N5](../n-companion/n5-connecting-the-stack.md)), and the web API is what it
reaches them over (`F6-R14` to `F6-R16`). Two rules are specific to
being away from the machine: `N5-R11` forbids rendering an install as finished
before the core reports it, and `N5-R10` requires a refused install to be shown
with its refusal rather than omitted from the catalogue — an operator who cannot
see why something is absent will try again.

## States

| State | Meaning |
|-------|---------|
| `rehearsed` | What the install would do has been stated; nothing written |
| `installing` | Changes are being written and journalled |
| `proving` | The plugin's own declared proofs are running |
| `verifying` | The stack's verification is running over what the plugin changed |
| `installed` | Both passed; the plugin is in force |
| `reversed` | Something failed and the install was put back in full |
| `partially-reversed` | The reversal could not complete; the exact resulting state is reported |
| `unmet-requirement` | The plugin needs a capability this lemonfiber does not provide, named |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| The plugin's proofs fail | Reverse the install through the journal. Report which proof failed and what it answered. |
| The plugin's proofs pass but the stack's verification fails | Reverse the install. Name what broke — this is the case a plugin cannot check for itself. |
| The reversal itself fails partway | Report the exact resulting state: what went back, what did not, and what each leaves. Never leave it ambiguous. |
| A service is running when a change needs it stopped | Say what will be interrupted before doing it, then stop, change and restart. |
| A setting the plugin wrote was edited by hand since | Treat it as drift on removal: refuse rather than overwrite, and say what the file holds. |
| A later change depends on something the plugin set | Refuse the removal until that change goes back, naming it. |
| An update's new version fails its proofs | Put the whole update back — the old plugin returns. Never leave the stack between two versions. |
| The power is cut during an update or an undo of one | The next act that starts or writes anything of the stack first puts back the version the record names, with its data, and says so (`ARCH-R1010`). Where that fails, a start at boot starts the rest without that plugin and warns. A restore of the whole stack goes ahead over it, and moves what was kept out of the way. |
| No earlier version is kept, or it was kept longer ago than the setting says | Refuse the undo, change nothing, and name installing that version from its source or restoring a backup. |
| An image of the earlier version is no longer on the machine | Fetch it by its digest before anything stops. Where fetching from the registry is switched off, or the registry no longer has it, refuse and change nothing. |
| There is no room for the copy an update makes | Refuse the update and leave the installed version running ([E1-R5](../e-maintenance/e1-stack-updates.md)). |
| A plugin needs a capability this lemonfiber lacks | Refuse, naming the capability rather than a version. |
| Removing a plugin would leave a capability unfilled | Say so in the rehearsal for the removal, before it happens. |
| The operator removes a plugin whose service holds data | Re-point what re-points, and say plainly that data is not moved back. |
| The plugin record cannot be read when a surface asks what is installed | Refuse with the error envelope. An empty list says nothing is installed, which is the one wrong answer that would be believed. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **F6-R1** | An install MUST be rehearsable, stating every change it would make and every proof it would run, without writing anything. |
| **F6-R2** | Every change an install makes MUST be journalled as it is made. |
| **F6-R3** | An install MUST NOT be reported as complete until the plugin's declared proofs have passed. |
| **F6-R4** | An install MUST NOT be reported as complete until the stack's own verification has passed over what the plugin changed. |
| **F6-R5** | A failure of either MUST reverse the install through the journal. |
| **F6-R6** | A reversal that cannot complete MUST report the exact resulting state — what went back, what did not, and what each leaves. |
| **F6-R7** | Removing a plugin MUST reverse its journalled changes, and MUST inherit the rollback layer's refusals for drift and for dependent later changes. |
| **F6-R8** | Where a change requires a running service to stop, what will be interrupted MUST be stated before it is, in the answer the operator agrees to and not only in what is said while it is worked out, or before it is stopped where only the act itself finds it: each service by name (`ARCH-R1016`), and at the command line each download still coming down in one of them. A download client among them that does not say what it is downloading MUST be named, saying that it cannot be told whether anything there is interrupted. This holds for an update of the stack as for a plugin's: its rehearsal MUST name each running service it stops, for its backup, MUST say whether it makes a backup, MUST name for each update of a plugin the services that stop once more for it, and MUST name the service that answers at the household's names where it is among those it stops. A yes that carries the offer it was given to MUST be refused where the services the update stops are others. |
| **F6-R9** | Updating a plugin MUST be rehearsed as one account and reversed as one unit, and MUST NOT leave the stack between two versions. |
| **F6-R10** | A plugin MUST declare the capabilities it requires of lemonfiber, and an unmet requirement MUST be refused by naming the capability rather than a version. |
| **F6-R11** | A removal that would leave a capability unfilled MUST state so before it happens. |
| **F6-R12** | Reversing a change that re-points a data location MUST state that the data itself does not move back. |
| **F6-R13** | Installing, rehearsing, updating and removing MUST each be reachable non-interactively with a meaningful exit status. A removal that put back everything lemonfiber wrote or changed MUST end as a success where it leaves a directory only because of files the plugin's own services wrote, or files of another part of the stack, in it. It MUST name each such directory: the first with the advice to delete it for whoever does not want to keep what is in it, the second with whose files are in it and without that advice. One that could not put back something lemonfiber wrote or changed, that left a container, or that could not tell whose files a directory holds MUST NOT end as a success. |
| **F6-R14** | What is installed MUST be served as a read of the web API answering with the `plugins` envelope the command answers with (`ARCH-R47`), and a plugin record that cannot be read MUST be refused with the error envelope rather than answered as nothing installed. |
| **F6-R15** | Installing, updating and removing a plugin MUST each be an action of the web API, taking the argument the command takes and answering with the `plugins` envelope the command answers with (`F6-R13`, `ARCH-R48`). |
| **F6-R16** | Rehearsing an install, an update or a removal MUST be reachable over the web API, MUST write nothing, and MUST answer with the account the command's rehearsal gives (`F6-R1`, `F6-R9`, `F6-R11`). |
| **F6-R17** | Rehearsing an install, an update or a removal MUST answer with an offer naming what it read; the act MUST take that offer as its yes, alike at the command line and over the web API (`ARCH-R48`), MUST build it again from what is there when it runs, and MUST be refused, naming what moved, where the two differ ([ADR-0031](../../../00-overview/decisions/0031-a-plugin-and-a-choice-are-web-writes-a-credential-is-not.md)). |
| **F6-R18** | Putting an install back MUST also remove, with everything inside it, each configuration directory and mount tree of the install's own services that the journal records as made by that same run, where it still holds something; it MUST NOT remove a directory the run did not record making, one another installed plugin's service is or shares the configuration of, one the stack's own services declare other than the one the install replaces, or one whose service the engine still holds a container for; it MUST NOT follow a link, and where a step from the stack's directory to the directory, or anything inside it, cannot be read or is a link leading out, it MUST leave the directory and everything in it and say which directory and why; the account of the reversal MUST name each directory it removed. |
| **F6-R19** | An update of a plugin MUST be undoable as one unit. Undoing it MUST put the version it replaced back on, running where it would run, with its record, its files and its grants, and MUST hold it to that version's proofs and to the stack's own verification as an update is held (`F6-R3`, `F6-R4`); where either does not hold, the version taken off MUST be put back on with its data, and the report MUST say why. No recipe MUST run again for it. The undo MUST itself be undoable the same way. Before it starts, and in its rehearsal, the undo MUST name each capability the version taken off fills that nothing would fill once the earlier one is on. It MUST be refused before anything stops, naming why, where a later update of that plugin stands, where no earlier version is kept for that update (`ARCH-R1008`), where what is kept is not what was installed or is a copy withdrawn since (`ARCH-R1001`), where the container engine does not answer, where the project was edited by hand, where somebody removed from the household could come back unnoticed or the service holding the accounts cannot first be started out of the household's reach (`ARCH-R1022`, `ARCH-R1023`), where the earlier version could not be installed beside what is installed now, or where one of its images is neither on the machine nor to be fetched by its digest. |
| **F6-R20** | When a plugin is installed, updated or removed, lemonfiber MUST bring the ports the proxy publishes, the proxy's routes, the outside watcher's monitors and the routes the request gate holds (`ARCH-R305`) in step with what is then installed. A gate that was handed no route yet MUST be handed none by it: the seed hands it its first. When the household's domain changes, it MUST bring the proxy's routes and those monitors in step with it; when the household's host changes, those monitors; and when the dashboard's search changes, the dashboard's page. The answer of the act MUST name each of these steps that did not come through, with why and what to do about it, which MUST NOT be only to try again where trying again comes to the same. A part that runs and does not answer MUST count as a step that did not come through; one that is not installed or does not run MUST NOT be named. An act MUST NOT be undone because such a step did not come through. A surface MUST NOT present an act with such a step as fully done, and the command MUST NOT exit as a success. A start at boot MUST keep such steps with what the start came to, where the diagnosis and the web console show them, and MUST exit as a success where the stack came back. A rehearsal MUST NOT name any. |
| **F6-R21** | Removing a plugin MUST keep the passwords and keys lemonfiber made for a service whose data stays, so that installing it again works, and MUST say so. They MUST go with that data (`ARCH-R1105`). |
| **F6-R22** | An operator who already has a service with an administrator of their own MUST be able to give lemonfiber that account when installing its plugin, instead of deleting the data (`ARCH-R1106`). |
| **F6-R23** | A plugin the operator removed MUST stay away until they install it again: no later start of the stack MAY bring it or its service back, or hold up the rest by offering it, and each start that leaves it out MUST say so with the command that installs it again (`ARCH-R1123`). |

## Related

- [E4 Rollback](../e-maintenance/e4-rollback.md) — the journal and the reversal machinery this is built on
- [F3 Plugin manifests and recipes](f3-stack-manifests.md) — what is being installed
- [F4 The capability vocabulary](f4-capabilities.md) — what changes hands during an install
- [F7 Plugin provenance](f7-plugin-provenance.md) — what is readable afterwards
- [E3 Backup & restore](../e-maintenance/e3-backup-restore.md) — the heavier recovery path when a reversal cannot finish
