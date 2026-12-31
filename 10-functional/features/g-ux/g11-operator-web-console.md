---
id: G11
title: The operator's web console
kind: feature
area: G
audience: operator
status: accepted
maturity: building
priority: P2
labels: [web, ux, extensibility, security]
requires: [G1, F14]
relates: [G10, F6, A7, N25, N9, E3, N6, N4, N2, A2, A4, A6, B8, B9, D2, D9, F1, H5, K1, K2, F5, F7, F8, C10, E1, N26]
---

# G11 — The operator's web console

**Status:** Accepted · **Audience:** Operator · **Area:** G — Cross-cutting UX

---

## Purpose

The operator's side of the web surface, in a browser, held to what it shows and
asks for where the core's requirements leave that to the surface.

[G1](g1-interface-tiers.md) says every action is available from every surface and
that no surface implements behaviour of its own. The core's rows say what an act
takes and what a read carries; they do not say how a console draws a consent or
what it tells the operator afterwards. [G10](g10-household-web.md) says that for
the household's side of the same surface, and the companion says it for itself in
N. This page says it for the operator at a browser.

It holds a third-party plugin's grants: a credential of another service that
crosses to a plugin for a capability it fills
([F14](../f-extensibility/f14-every-part-is-a-plugin.md)). It holds how a running
backup or restore is drawn ([E3](../e-maintenance/e3-backup-restore.md)), and what
the alerts panel says when the alerts sent again after a break in the stream may not
be all of them.

It holds what the console names before an act that stops downloads, how it shows
the way it is served itself, how the stack runs without lemonfiber, what setup
settled and the choices setup made, the readings of the machine's health, and
choosing a quality.

## Behaviour

### Approving a grant

An install or update of a third-party plugin is read before it is agreed to, and
the reading names each credential of another service that would cross to it: the
setting it is held under, the service whose credential it is, and the capability
of the plugin's own it is for. No value is shown, because the reading carries
none.

Each grant has a switch of its own beside it, off until the operator turns it on.
Agreeing to the reading agrees to the plugin and to nothing that would cross to
it, as with a value a recipe would carry elsewhere and a privileged shape a
service would take. The yes carries each grant switched on, written exactly as
the reading names it. An update asks for every grant again, so one the plugin
already holds is switched off like any other until the operator turns it on.

### The grants a plugin holds

Each installed plugin lists the grants it holds, each by its setting, its
service, the capability it fills and when it was approved. The credentials panel
lists every grant again beside the credential it crosses, with the plugin it is
granted to, so either place answers *who holds this*.

### Ending a grant

A grant can be revoked. The revoke is read first, labelled as nothing ended yet:
the grant it would end and the plugin's services that would restart once the
credential is withdrawn. The yes carries the name that reading gave itself, and
the core refuses it where the grant has moved since.

Afterwards the console says whether the grant ended, which services restarted,
and the core's reason where they did not. It says that the plugin stays installed
with the capability the credential was for left unfilled, and that a value
already handed to the plugin is taken back only by rotating the credential.

### A backup or restore that is running

The disk screen, where the backups are kept, shows a backup or restore while it
runs: whether it is a backup or a restore, how much it has written of how much it
will, as a bar and in words, and the part it is writing now, named as the stack
names it. It says in plain words whether the copy is working, slowed on purpose to
the limit the operator set, or stalled, with when it last wrote (`E3-R17`).

What it shows is what the stack says, read from `GET /api/copying` on the way into
the screen and from each `copying` event the stream carries after that, every
5 seconds while a copy runs. The screen works out no progress, stall or end of its
own: a page that heard nothing for a while has learned something about its
connection, not about the copy, and the panel's stamp says how old what it shows
is. Where no copy runs, the screen says nothing of one.

The figures change every 5 seconds and are not read out each time. A screen reader
is told when the copy's state or its part changes, and reads the figures when it
reaches the bar.

### Alerts that may be missing

When the stream breaks and opens again, the stack sends again the alerts raised
meanwhile and says first whether that is every one of them (`ARCH-R281`). Where it
says `partial`, the overview's alerts panel shows a quiet note: *Some alerts raised
while this page was away may be missing.* The note sits above the alerts and adds,
removes or reorders none of them. It is shown where the overview is open when the
stream says it, or the next time the operator opens the overview, and it is gone
once the operator leaves the overview, as the companion's line is gone once its
health screen has been opened (`N4-R28`). A replay that says `whole` adds nothing.

### A word this console has no word for

A newer lemonfiber can answer, under the version this console speaks, with a word
its build has no entry for: a state, an outcome, a kind of thing a service waits
for. The console says that word is one this page has no word for, where the word
would stand, and draws everything else the answer carries as it would; it refuses
nothing and leaves no blank. Where that word decides what an act does — what an
install's yes approves, a credential's scope, whether a grant crosses, what an undo
does, when a recipe runs — the console offers no such act and says in its place that
this console has to be updated to do it (`ARCH-R985`).

### Before a stop

A stop, an update, an uninstall, a configuration change, a restart and a switch
each stop services, and a download still coming down inside one is interrupted.
Before the operator agrees to one, the console reads `GET /api/in-flight` for what
that act would stop: the forms or services it names, or the whole stack where it
names none. It names each download the stack lists, with how far along it is and
the kind of client holding it, above the yes.

A stop, an update, an uninstall and a configuration change take `wait`, so the console
offers letting the downloads finish first beside going ahead now, and going ahead says
they will be interrupted. Going ahead with an update is sent as `interrupt`, since the
stack refuses an update that is told neither (`E1-R12`). A restart, a switch,
a plugin's install, update or removal, and a start that installs parts take no `wait`: the
console names what they would interrupt and offers no choice to let it finish.

Where the stack names nothing, the console adds nothing. Where it cannot be asked,
the console says it could not find out and still offers the act. The companion does
the same before the acts it offers (`N2-R42`).

### How this machine stands

The settings show four readings, each read on the way in and none changing
anything.

- **This console**, from `GET /api/served`: the port, whether it is encrypted and
  offered to the network, the name a request has to carry, and the certificate it
  presents, with its fingerprint in full for the operator to compare with what the
  browser shows. A console served without encryption to the network says so in the
  panel, and an alarm banner says it on every visit to the settings until it is
  served encrypted.
- **Running without lemonfiber**, from `GET /api/stack`: which stack runs and where,
  the project directory and its `.env`, the exact `docker compose` words, how an
  action runs without questions, and each part those words alone do not bring up.
- **What setup settled**, from `GET /api/settled`: where the library is kept, which
  ways of downloading are set up, the user and group the services run as, and
  whether the stack is set up.
- **The choices setup made**, from the `config` read the configuration panel
  already takes: every decision with what changing it affects and costs, and never
  its value; and every area the operator declared unmanaged, with what it covers
  now. A decision is changed through the configuration change the console already
  reviews.

### The machine's health

The checks screen shows starting with the machine (`GET /api/boot`), what watches
the stack from outside (`GET /api/watcher`) and the self-healing of stuck downloads
(`GET /api/queue`), each item of which opens its trace. The settings show where
alerts go (`GET /api/notify`): each back-end, how far it is proven and what it last
delivered, and never a credential. Each is shown as the stack says it: a watcher
that does not answer is not an all-clear, and a check after an earlier start is not
the check after the latest.

### The metrics pipeline and its dashboards

The checks screen's metrics panel says whether the pipeline's last proof found it
working, and why not where it did not, beside each dashboard generated from the
stack with each of its panels that draws nothing and whether its file was changed
by hand. Where a renderer is settled, the panel names it and each dashboard it holds
that has drifted from the generated ones. An unproven pipeline, an empty panel and a
drifted dashboard are each drawn apart from one that holds.

Each dashboard opens on a screen of its own, at `/metrics/<name>`, drawn from the
stack's answer over a range the operator chooses: a day unless another is chosen,
from five minutes to the days the store keeps. Every panel is drawn with a text
equivalent that says, for each series, what it is and its latest, lowest and highest
values, so a panel can be read without seeing the chart. A panel whose query was
refused says why, and one that draws nothing says so instead of drawing an empty
chart.

The panel gives each dashboard's address as the stack forms it, so it can be opened
from another device, and says why where there is none: the stack forms one only
where the console has been served encrypted on the household network.

### Choosing a quality

The quality panel offers a preset for everything or for one kind of media, or a
format for music, from what the `quality` reading offers and nothing else. A choice
is rehearsed first and shows what it means, its size and what playback costs, with
the stack's sentence that it shapes future downloads only. Where this machine would
have to transcode it in software, the rehearsal holds it, the warning is shown, and
the yes says it is chosen anyway.

Putting the recorded preset back over a hand-edited configuration is rehearsed
first too: the console shows each file it would replace, with the lines that go and
the lines that land, before the yes.

### Plugins, complete

Under each installed plugin the console offers proving it again and running one of
its recipes. Each is rehearsed first and done on a yes carrying the offer the
rehearsal made; a recipe's approvals are asked as an install's are. Every input a
recipe asks the operator for is asked inside the install, update or run reading
before the yes, and a secret input is typed hidden and never shown back. The
Plugins panel also lists what the verified catalogue offers, with what is installed
of each; installing one goes through the install reading the console already has.

### Keys and phones

Minting a key can hand it to a program as a claim: the console shows the claim link
once, as text and as a scannable code, with when it lapses, and never the key's
secret, which the program collects itself. The console lists each phone's hardware
key and each phone that can be woken, and revokes or removes one on a yes naming
it. Revoking a key, a phone's key or a wake address can be rehearsed first, which
shows what it would come to and removes nothing; the yes does not wait for one. A
wake address is shown by its host and a short fingerprint, the only two
things the stack answers about it, because the whole address lets anyone holding
it wake the phone.

### One service at a time

An update can move one service alone, reading first what stopping it would
interrupt; a backup can take one service alone; and a service that runs and exits
can be run now, rehearsed first. Work that ended before it finished says whether
its name was released or the work was let go, told apart from work that finished
or failed, and putting away the record of work still running forgets its name
without ending it: the console stops following it, and the work runs on.

### What this credential can do

The console reads what the stack and the credential it holds can do once per
session. A panel the credential cannot use is drawn silenced, with one sentence
saying why; a single control it cannot use is not drawn. No version number decides
it.

### The operator alone

Grants, and revoking them, a running copy, the note, what a stop would interrupt,
how this machine stands, its health and its quality, the metrics pipeline and its dashboards, plugins, keys and phones, one
service's controls and what the credential can do are drawn for the operator. A
member signed in to the same surface is shown none of it
([G10](g10-household-web.md)).

## Requirements

| ID | Requirement |
|----|-------------|
| **G11-R1** | Where an install or update of a third-party plugin names a credential of another service that would cross to it, the console's reading MUST show each one with the setting it is held under, the service whose credential it is and the capability of the plugin's own it is for, and never its value. The operator MUST approve each one apart from the offer, on a switch of its own that is off until turned on; agreeing to the offer MUST approve none of them, and the yes MUST carry each approved one exactly as the reading names it (`ARCH-R323`, `F14-R20`). Every update MUST ask again, and a grant the plugin already holds MUST NOT be taken as approved. Where the stack refuses the act for a grant left off, the refusal MUST be drawn in the stack's words. |
| **G11-R2** | The console MUST list, for each installed plugin, the grants it holds, each with the setting the credential is held under, the service whose credential it is, the capability it fills and when it was approved, and never a value (`ARCH-R323`). |
| **G11-R3** | The console MUST offer revoking each grant a plugin holds. The revoke MUST be read first, labelled as nothing ended yet, showing the grant it ends and the plugin's services it would restart; the yes MUST carry back the offer the stack named (`ARCH-R324`). Afterwards the console MUST show whether the grant was ended, the services that restarted and, where they did not, the stack's reason, and MUST say that the plugin stays installed and that rotating the credential is what takes back a value already handed (`ARCH-R324`). |
| **G11-R4** | A plugin's grants, and revoking them, MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown (`G10-R9`). |
| **G11-R5** | The console's credentials panel MUST list every grant beside the credential it crosses, with the plugin it is granted to, the capability it is for and when it was approved, and never a value (`ARCH-R325`, `F14-R20`). |
| **G11-R6** | While a backup or restore runs, the console's disk screen MUST show it in a panel of its own: whether it is a backup or a restore, the bytes written of the bytes it will write as a progress bar whose text equivalent says both figures, the same figures in words, and the part being written now as the stack names it (`E3-R17`). It MUST be drawn from the `copying` read on the way into the screen and from each `copying` event the stream carries after that, without the screen being opened again (`ARCH-R456`, `ARCH-R457`), and MUST NOT show a progress, a stall or an end the stack has not said. Where no copy runs, the screen MUST show no such panel. |
| **G11-R7** | The panel MUST say in plain words whether the copy is working, slowed on purpose to the operator's limit, given per second, or stalled, with when it last wrote, telling the slowed and the stalled apart as the stack says them (`E3-R18`, `E3-R19`). Its live region MUST be polite and MUST be changed only by a change of state or of part, never by an update of the figures alone. |
| **G11-R8** | After the stream resumes with a `replay` event saying `partial` (`ARCH-R281`), the overview's alerts panel MUST show a note that some alerts raised while the page was away may be missing, drawn calm, and MUST NOT add, remove or reorder an alert for it. The note MUST be shown on the overview open when the event arrives, or else the next time the operator opens it, and MUST be gone once the operator leaves the overview (`N4-R28`). A `replay` saying `whole` MUST add nothing. |
| **G11-R9** | The running copy and the note MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown (`G10-R9`). |
| **G11-R10** | Before the operator agrees to a stop, an update, an uninstall or a configuration change, the console MUST read `GET /api/in-flight` for what that act would stop, the forms or services it names or the whole stack where it names none, and MUST name each download the stack lists, with how far along it is and the kind of client holding it (`ARCH-R447`). It MUST offer letting the downloads finish first, sent as `wait`, beside going ahead now, and going ahead MUST say that they will be interrupted (`A6-R11`). Going ahead with an update MUST be sent as `interrupt`, without which the stack refuses it (`E1-R12`). Where the stack names no download and no such client, the console MUST add nothing. Each client the stack names in `unread` MUST be named beside them, saying that it cannot be told whether anything is downloading there, with both choices offered as for a download. Where the read is refused or the stack cannot be asked, the console MUST say it could not find out and MUST still offer the act with both choices. Each session the stack names in `watching` MUST be named beside the downloads, saying that it will be cut off, and where the stack gives `watching_unread` the console MUST say that it cannot be told whether anybody is watching. |
| **G11-R11** | Before the operator agrees to a restart or a switch, the console MUST read `GET /api/in-flight` for the forms or services it would stop and MUST name each download the stack lists as `G11-R10` does, saying that they will be interrupted, and MUST NOT offer letting them finish first, which neither act takes. Where the stack names no download and no such client, the console MUST add nothing. Each client the stack names in `unread` MUST be named beside them, saying that it cannot be told whether anything is downloading there. Where the stack cannot be asked, the console MUST say it could not find out and MUST still offer the act. Each session the stack names in `watching` MUST be named beside the downloads, saying that it will be cut off, and where the stack gives `watching_unread` the console MUST say that it cannot be told whether anybody is watching. |
| **G11-R53** | Before the operator agrees to an install, an update or a removal of a plugin, to a start that installs parts, or to a switch of forms, the console MUST name each service its rehearsal says stops or is started again (`interrupts`, `restarts` and, for a switch, `switched.stopped`), MUST read `GET /api/in-flight` for those services, and MUST name each download the stack lists as `G11-R10` does, saying that they will be interrupted. It MUST NOT offer letting them finish first, which none of these takes. Where the rehearsal names no service, the console MUST NOT ask. Where the stack names no download and no such client, the console MUST add nothing. Each client the stack names in `unread` MUST be named beside them, saying that it cannot be told whether anything is downloading there. Where the stack cannot be asked, the console MUST say it could not find out and MUST still offer the act. |
| **G11-R54** | What a backup, an adoption or an uninstall came to MUST name each part the stack says its backup holds nothing of, and MUST say so where the stack says no backup was made (`E3-R21`). The console MUST NOT show either outcome as fully done. |
| **G11-R56** | Before an uninstall is agreed to and in what it came to, the console MUST name the directory the backups stay in, how many archives it holds, their size and that they hold credentials, how one is restored on a new install and how they are removed for good (`G8-R8`). Before removing everything lemonfiber keeps is agreed to, the console MUST name each service with its own files that go and the backups that go with them, MUST say in the stack's words that no backup is made and how to keep one, and MUST say which services still run, or that the stack cannot tell (`G8-R19`). It MUST NOT offer that yes while the stack names a running service. Where the stack refuses a removal of the configuration because no backup can be made while Docker does not answer, the console MUST show what is lost for good and both ways on in the stack's words, MUST ask for going on without a backup as a question of its own, apart from every other yes, and MUST send with it the listing it was given for. Once such a removal is done, the console MUST say that no backup was made and that services may still be there, with the command the stack gives, and MUST NOT show it as fully done (`A6-R15`). Where the stack refuses to remove everything it keeps because Docker does not answer (`KEPT-4`), the console MUST show in the stack's words that it cannot tell whether a service still runs, what is lost for good and both ways on, MUST ask for going on all the same as a question of its own, apart from every other yes, and MUST send as `unseen` the name of the listing it showed; once that is done, it MUST say that services may still be there, with the command the stack gives (`G8-R19`). Where a media server the operator runs is connected, the console MUST name, before the yes to removing everything lemonfiber keeps and in what it came to, each thing lemonfiber made at that server and leaves there, with why it stays, how it is removed by hand and whether it was found (`elsewhere`, `ARCH-R1104`). |
| **G11-R57** | Before a restore is agreed to, the console MUST show the date of the backup and each kind the stack says differs since it was made (`would.returns`, `E3-R24`), with whether it stays out or comes back, each name the stack gives with whether it was taken away or changed, or that the stack can't tell which, and the number where the stack keeps no names. Where the stack says it can't tell for a kind, the console MUST show that with the stack's reason, and MUST NOT show it as nothing changed. A kind the console has no word for MUST be shown with its names, and MUST NOT be left out. Where the backup holds the household's accounts, it MUST say how the stack will tell who left the household, whom lemonfiber removed since, what the stack can't tell with its reason, and that whoever joined since the backup was made has to be invited again (`would.household`, `E3-R25`). The yes MUST carry the agreement of exactly the listing that was shown; where the stack refuses it because that listing moved, the console MUST show the new one and ask again. The console MUST NOT offer the yes while it can't show the listing. Once the restore is done, the console MUST name each person kept out and whether they were removed or switched off (`kept_out`), and MUST offer, for each who was switched off, the step the stack names that switches the account on again, agreed to for one person at a time. Where that step also takes their password away, the console MUST say so before the yes, and that they get a new invitation. It MUST show the stack's command only where the console has no action of its own for it, and the stack's words alone where it names no command. Where it could not be told who left, the console MUST say so with the stack's reason (`household_untold`), and MUST NOT say that everybody who left was kept out. It MUST name each person who needs a new invitation (`invite_again`). Where the backup holds the household's accounts, the console MUST say before the yes that every member signs in with the password they had when the backup was made; once the restore is done, it MUST name each member the stack gives whose password of today no longer works (`older_password`, `E3-R28`), and MUST say that the media server may not remember every change. All of this MUST stay findable after that screen is closed, from the stack's own reading of the household (`E3-R25`), until the stack no longer names it. After a restore of the whole stack the console MUST show each command the stack names as going on as it was (`done.outdated`, `E3-R27`) with its command, and MUST say of itself (`ui`) that it has to be stopped and started again; it MUST NOT work that out itself. Where the restore set aside what a cut-off update of a plugin had kept (`set_aside`, `ARCH-R1010`), the console MUST name the plugin and the directory, and MUST say that nothing of that update is put back, that the directory can hold passwords, and that it may be deleted once it is not needed. What was set aside MUST be findable after the screen is closed, among what the stack's checks find, for as long as the stack reports it there. Where a media server the operator runs is connected, the console MUST name, before the yes to a restore of the whole stack and once it is done, each thing lemonfiber made at that server and leaves there, with why it stays, how it is removed by hand and whether it was found (`elsewhere`, `ARCH-R1104`). A member MUST NOT be shown any of this. |
| **G11-R58** | Where a stop, a switch of forms or an uninstall succeeded and the stack names scheduled runs that go on after it (`still_going`, `ARCH-R431`), the console MUST name each one beside what the act came to, and MUST show what ends it. It MUST show this as a remark: it MUST NOT show the act as failed or unfinished because of it, and MUST NOT leave it out because the act succeeded. After an uninstall it MUST be on the screen that says what the uninstall came to, since the stack may no longer answer after it. |
| **G11-R59** | Where an act succeeded and the stack names a step after it that did not come through (`unsettled`, `F6-R20`), on what an act came to or on what a start at boot came to, the console MUST show each step beside the outcome, with the stack's reason and its way out as the stack gives them. It MUST say that the act itself succeeded, MUST NOT show it as fully done or as failed, and MUST NOT add a way out of its own. Where the act failed and the stack names such steps, the failure MUST be shown first and as a failure, and each step apart from it, as left by what was done before it failed; it MUST NOT say that the act succeeded. Where the stack names no such step, the console MUST add nothing. |
| **G11-R60** | What a start or a switch of forms came to MUST show, in the console, each service started without the host's render devices, each service held back for want of an egress, each service that waits for its guard, naming that guard where the stack lists it among its services, each guard whose services are held back by the waiting program alone (`ARCH-R1050`), naming it and them, what asking the egress guard to hold its credential came to, and why the pass service was left out, with the reason the stack gives and in the same place as the rest of what the act came to. Where the stack gives nothing of these, the console MUST add nothing. A service that waits MUST be shown as not started yet, not as restarting or failed; a guard held by the waiting program alone MUST be shown as a remark and not as a fault, since nothing has to be done. |
| **G11-R61** | Once a restore is done, the console MUST show what is left for the operator to do, beside what the restore came to, in the stack's words. It MUST name each service whose files came back as another user's (`stranded`, `A4-R15`), with the commands the stack gives, in the order it gives them, and MUST say that they come before the stack is started; what could not be read MUST be shown as not known, and MUST NOT be shown as fine. It MUST show each key that works again (`keys_again`) with the command that revokes it. It MUST name each key and each uncollected code that no longer opens anything, or of which the stack can't tell, with what gives a new one (`core_keys`, `core_keys_unread`, `claims_revoked`), and each file that no longer runs with the rights it had (`raised`). Each command MUST be exactly as the stack gives it, and one the operator can copy, one by one. While anything of `stranded` or `keys_again` is there, the console MUST NOT show the restore as fully done, and MUST NOT show it as failed. Where the stack names nothing of these, the console MUST add nothing. It MUST say where the services' files and the keys that work again can be found once that screen is closed: the files among what the stack's checks find (`storage.service-files`), and the keys in the list of keys, which does not say which of them came back. A member MUST NOT be shown any of this. |
| **G11-R62** | The console MUST show an invitation and a reset with its personal link as text and as a QR code, until when it is good, whether its page is reached encrypted, the join link with its own QR code or the stack's reason why there is none, and the address to sign in at afterwards, each exactly as the stack gave it (`D6-R29`, `G1-R15`). It MUST offer asking for a one-time code as a choice that is off, saying that whoever reads the code can use it, and MUST show a code given once, as letters to type and never as a QR code, saying that it is not shown again (`D6-R31`). |
| **G11-R63** | The console's household list MUST show how each person gets in, in the stack's words (`way_in`, `D6-R35`): that somebody is on a one-time code without a password of their own, since when, and until when their link is good or that it has run out, with reissuing beside it; that an invitation is open and until when; when and by which way a password was chosen; and, as something to put right, that an account has no password and lets in anybody who knows its name (`D6-R36`). It MUST show that an account is locked after wrong passwords and until when, and one that stays off because the stack could not tell why (`D6-R39`). What the stack does not know MUST be shown as not known. |
| **G11-R64** | Before a reset the console MUST offer to say that a device is lost, saying that everybody then signs in again at the request service. After it, the console MUST show where the person was signed out, where they are still signed in and where that is not known, each in the stack's words (`signed_out`, `D6-R37`), and MUST NOT show the reset as having signed them out everywhere where one of them says otherwise. Where the stack answers that no new way in can be made (`device-shut-out`), the console MUST show why, what happens instead and what that means for the person, in the stack's words, before its yes, and MUST NOT call it a reset. |
| **G11-R65** | The console MUST show what `F4-R34` and `F4-R35` name in the reading of an install or an update, before the yes, and MUST lead from each to the choice of what fills that capability, there and in the answer once it is installed. |
| **G11-R66** | Before an update of the stack or of a plugin is agreed to, the console MUST say, for each part whose data the update changes, until when it can be undone and what is then set aside, or why it can't be and whether restoring the backup leads back, in the stack's words (`E1-R3`). Where the stack says nothing of this, the console MUST add nothing. |
| **G11-R67** | Where a restore waits for the yes to who comes back (`E3-R32`), the console MUST show every name in the same view as that yes, those that administer the media server first, and beside them each that comes back switched off, with why and the command that gives a new way in, and MUST send the offer of exactly the names it showed (`ARCH-R1071`). It MUST offer keeping somebody out beside each name that says `may_keep_out`, with a yes of its own, and MUST read the list and its offer again after it. It MUST say that nobody can sign in before the yes, and that the yes starts nothing, so the stack is started afterwards. It MUST NOT take this yes together with the one to the restore, and MUST show it until it is given, not only in the restore's own answer. A refusal MUST be shown with the stack's reason, and nothing of this MUST be shown to a member. |
| **G11-R68** | The console MUST let the operator, and nobody else, connect a media server they run themselves, let lemonfiber in to it, change its address and disconnect it, and MUST show how it stands as `GET /api/media-server` answers. It MUST NOT suggest, complete or build an address, and MUST show the SHA-256 of a certificate no public authority vouches for whole, with a switch of its own, off, before it is sent as agreed to (`ARCH-R1065`). Before the yes to connecting, to another address and to disconnecting it MUST show everything the stack's offer names (`ARCH-R1054`, `ARCH-R1061`, `ARCH-R1063`), each service that stops or starts again with what is still downloading there, and, before connecting, that nobody can watch through the stack until the server lets lemonfiber in; the yes MUST name the server and carry the offer it was read under. Where connecting or disconnecting makes the request service start over, the console MUST say that its requests, the people it knows and the settings made in it by hand are forgotten, that everybody is invited again, and that a backup is made first; that MUST have a switch of its own, off, and neither MUST be offered until it is on. The console MUST show the code to approve with when it ends, and MUST offer signing in with a name and a password only where the server offers no code; the password MUST NOT be kept, logged or shown again. Before disconnecting it MUST name each person lemonfiber made an account for, each staying unless the operator says otherwise, and where the server does not answer it MUST offer to try later or to forget the connection, naming what is then left there. Where a command has to run on another computer, the console MUST first name the kinds of computer it does not run on, and MUST show the command only while its secret works, with how long that is (`ARCH-R1067`, `ARCH-R1069`). The address the household opens, the code and the command MUST each also be a QR code, the command's drawn only while the command is shown. While the stack is still connecting, changing the address or disconnecting, a page that is loaded again MUST follow that act and MUST NOT offer it a second time. The console MUST show each media folder of the stack with the path asked about at that server, the libraries there that read it, and whether that server sees it, as `folders` answers (`ARCH-R1098`): an empty folder as one that cannot be told yet, and one that was not asked about as that, neither as not seen. It MUST let the operator give the path that server knows the stack's media folder under. Where the stack answers `half-left` or `returning`, the console MUST show which it is and what is left there, MUST offer finishing the disconnection, and MUST offer forgetting the connection only in `half-left`; in `returning` it MUST also say that nobody can watch through the stack until it is done (`ARCH-R1108`). A refusal MUST be shown in the stack's words with what to do next. A household member MUST NOT be shown any of this. |
| **G11-R12** | The console's settings MUST show how the console itself is served, read from `GET /api/served` (`ARCH-R448`): its port, whether it is encrypted, whether it is offered to the network, the name a request has to carry where one is given, and the reason the stack gives where it could not record where the console is served. Where it is encrypted, they MUST show the certificate's fingerprint in full beside a sentence asking the operator to compare it with what the browser shows (`N1-R18`), who it is made out to and who signed it, whether it is self-signed, the names it covers with how many are left out, and when it is valid from and until. A subject, an issuer and a name MUST be drawn as plain text, and one cut MUST be marked as shortened. |
| **G11-R13** | Where the console is served without encryption to the network, the panel MUST say so, and an alarm banner saying so MUST be shown on every visit to the console's settings until it is served encrypted. A console served without encryption to this machine alone MUST NOT raise the banner. |
| **G11-R14** | The console's settings MUST show how the stack runs without lemonfiber, read from `GET /api/stack` (`F1-R15`): whether it runs the stack lemonfiber ships or the operator's own and where that is, the project directory and the `.env` beside it, the exact `docker compose` words as one command the operator can copy, how any action is run without questions, and each part those words alone do not bring up with why. A refusal MUST be drawn in the stack's words and MUST NOT be drawn as the stack lemonfiber ships. |
| **G11-R15** | The console's settings MUST show what setup settled, read from `GET /api/settled` (`A2-R16`): where the library is kept or that no place is set, whether downloading over Usenet and over torrents is each set up, the user and group the services run as and where each came from, and whether the stack is set up, part-way through setup or not set up. |
| **G11-R16** | The console's configuration panel MUST list every decision the `config` read carries (`ARCH-R449`), each by its setting, what changing it affects, whether a change takes a restart or is said and confirmed first, whether it is held and whether its value is withheld as a credential, and MUST NOT show a value; changing one MUST go through the configuration change the console already reviews. The panel MUST list every area declared unmanaged (`ARCH-R453`) with its reason, each drawn as plain text and marked where cut, and each thing it covers now by its kind and name, with how many areas and covered things are left out; where none is declared it MUST show no such list. |
| **G11-R17** | The console's checks screen MUST show starting with the machine, read from `GET /api/boot` (`B8-R16`): when the machine last started or that it does not say, the check kept against that start with what it came to, each service that did not come back, whether the tunnel came back and the forwarded port, why a run after the start started nothing where one did, and since when and for how many starts the stack has not come back. Where no check ran after the latest start, the newest check MUST be shown as against the start it names and MUST NOT be shown as against the latest. |
| **G11-R18** | The console's checks screen MUST show what watches the stack from outside, read from `GET /api/watcher` (`K2-R16`): the plugin that watches or that none does, every monitor with how it checks, what it sees and since when, its last reading, its heartbeat and whether it is active, what it watches instead where it does not watch what it should, and every critical service and entry point no active monitor covers. A watcher that does not answer MUST be shown with why and as nothing seen, and MUST NOT be shown as all clear. |
| **G11-R19** | The console's checks screen MUST show the self-healing of stuck downloads, read from `GET /api/queue` (`H5-R16`): whether healing acts, the strikes and grace in force, every unhealthy item with the service holding it, its title or release, why, its strikes, until when it is left alone and what the next run would do to it, each curator or download client that could not be reached, the mismatch where there is one, whether the list may be short, and the newest runs with whether each was rehearsed and what it did. Each item MUST open its trace (`D9-R11`). |
| **G11-R20** | The console's settings MUST show where alerts go, read from `GET /api/notify` (`ARCH-R400`): where delivery as a whole stands, each back-end with what it speaks, where it reaches, who chose it, how far it is proven, its newest delivery, every failure since its last confirmed one and a delivery still to be tried again, and each back-end whose record could not be read with why. It MUST NOT show a credential. |
| **G11-R21** | The console's quality panel MUST offer choosing a preset for everything or for one kind of media, or a format for music, from what the `quality` reading offers and from nothing else (`D2-R13`). The choice MUST be reviewed first (`ARCH-R1115`), showing what it means, roughly how much disk an hour of it takes and what playback costs, and the stack's sentence that it shapes future downloads only (`D2-R2`, `D2-R14`). Where the review says that this machine would have to transcode it in software, the console MUST show the warning and its yes MUST say that it is chosen anyway (`D2-R4`). |
| **G11-R22** | Putting the recorded preset back over a hand-edited configuration MUST be rehearsed first, showing each file it would replace with the lines that go and the lines that land in their place, or that nothing edited would be replaced, and MUST be done only on a yes given after that reading (`D2-R8`). |
| **G11-R23** | What `G11-R10` to `G11-R22` show MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown (`G10-R9`). |
| **G11-R24** | Under each installed plugin the console MUST offer proving it again (`plugin-prove`, `ARCH-R286`), rehearsed first and run only on a yes carrying the offer the rehearsal made (`ARCH-R146`), and MUST show what each proof came to in the stack's words, a pass saying the recorded failure is cleared; where the offer has moved, it MUST show the stack's refusal and MUST NOT run it. |
| **G11-R25** | Under each installed plugin the console MUST offer running one of its recipes by name (`plugin-run`), rehearsed first, showing what it would do and each approval it asks, approved one by one as an install's are (`G11-R1`), and run only on a yes carrying the offer and those approvals (`ARCH-R146`). |
| **G11-R26** | The install, update and run readings MUST ask each input the plugin reading lists for the recipe (`F8-R19`) by its question before the yes, and MUST send them as `inputs`; an input marked secret MUST be typed hidden and MUST NOT be shown back, put in an address or kept by the page once sent. |
| **G11-R27** | The Plugins panel MUST list what `GET /api/plugins/catalogue` returns (`ARCH-R153`), each entry by name, description, version, what is installed of it and what the stack does without it, and installing one MUST go through the install reading of `G11-R1` and `G11-R26`. Where reaching the catalogue is switched off it MUST say so with the setting that switches it on; where the read is `failed` it MUST show the stack's sentence and no entry (`ARCH-R452`). |
| **G11-R28** | Minting a key MUST offer handing it to a program as a claim (`C10-R20`): the console MUST show the claim link once, as text and as a scannable code, with when it lapses, and MUST NOT show the key's secret. |
| **G11-R29** | The console MUST list each phone's hardware key from `GET /api/device-keys` (`ARCH-R259`) by name, app, fingerprint, backing, when it was registered and when it was last used, and MUST revoke one with `DELETE /api/device-keys/{name}` only on a yes naming the phone. |
| **G11-R30** | The console MUST list each phone that can be woken from `GET /api/push-endpoints` (`ARCH-R282`) by name, the `host` and `fingerprint` the listing carries for its address and when it was registered, and MUST remove one with `DELETE /api/push-endpoints/{name}` only on a yes naming it. It MUST NOT show the whole address. |
| **G11-R31** | The update reading MUST offer moving one service alone (`update` with `service`, `E1-R13`), read before the yes as the whole update is, with what it would interrupt read as `G11-R10` reads it for the whole stack, since its backup stops the whole stack, and MUST say so. |
| **G11-R55** | Before an update of the stack is agreed to, the console MUST name each service the stack says it stops (`interrupts`), and MUST say that they stop while the backup is made where the stack says it makes one (`backs_up`). It MUST name, for each update of a plugin, the services that stop once more for it (`moves[].interrupts`), and MUST say that nothing answers at the household's names meanwhile where the stack names the service that answers at them (`proxy`). Where the stack names nothing, the console MUST add nothing. |
| **G11-R32** | The backups panel MUST offer backing up one service alone (`backup` with `service`, `G1-R1`). |
| **G11-R33** | Beside each service that runs and exits, the console MUST offer running it now (`run`, `ARCH-R438`), rehearsed first, showing whether a run was due and what held it back, and run only on a yes. |
| **G11-R34** | A record whose work ended before it finished MUST say whether its name was released or the work was let go, told apart from work that finished, failed or is still running (`ARCH-R132`). Putting away the record of work still running MUST forget its name with `POST /api/jobs/{job}/forget` (`ARCH-R464`), never release it, and the record MUST say that the work runs on. |
| **G11-R35** | The console MUST read `GET /api/capabilities` once per session (`ARCH-R78`). A panel whose read the credential cannot use MUST be drawn silenced with one sentence saying why, and a single control it cannot use MUST NOT be drawn. The console MUST NOT decide either from a version number. |
| **G11-R36** | What `G11-R24` to `G11-R35` and `G11-R37` show MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown (`G10-R9`). |
| **G11-R37** | Beside revoking an integration key, a phone's hardware key (`G11-R29`) or a phone's wake address (`G11-R30`), the console MUST offer rehearsing it (`ARCH-R469`), showing what the revocation would come to and removing nothing. The console MUST NOT require a rehearsal: the yes MUST revoke whether or not one was asked, and a rehearsal refused or failed MUST say so and MUST NOT hold back the yes. What a rehearsal shows MUST NOT include a key's secret or a whole wake address. |
| **G11-R38** | Where `C10-R38` allows it, the console MUST offer registering this browser's security key or platform authenticator as a device key (`ARCH-R501`), asking the operator password with it, MUST offer importing the authenticator metadata file (`ARCH-R519`) where none is kept or a refusal names it, saying where the operator downloads it, MUST list it with the phones' keys by its backing (`G11-R29`), and MUST offer it in place of the password where a mint asks for the operator (`ARCH-R502`); a refusal MUST be shown in lemonfiber's words, a synced passkey's among them. |
| **G11-R39** | The console MUST offer the operator the browser-waking switch (`ARCH-R504`), showing before the yes that wakes sent to a browser leave the self-hosted posture through the browser's vendor, and while it is on MUST offer this browser to be woken: it subscribes with the stack's public key (`ARCH-R503`), registers the subscription under a name the operator gives, and lists it with the phones (`G11-R30`). |
| **G11-R40** | The console's and the household surface's service worker MUST be served from the surface's own origin and MUST, on a push, confirm the wake with `push-woken` (`ARCH-R505`), read what the wake was sent to say from the core over that origin with the wake secret the browser holds as its cookie (`ARCH-R506`, `ARCH-R901`) and show exactly that, showing one fixed household sentence where no session reads it; on a click it MUST open the surface. It MUST cache nothing, MUST intercept no request, and MUST decide nothing of when to wake or what to say (`G1-R2`). |
| **G11-R41** | Beside the pairing material, the console MUST offer replacing the certificate phones pin (`ARCH-R507`), read first as `C6-R35` says, asking the operator password with the yes, and MUST show the new pairing material and its QR code as soon as it is answered. What `G11-R38`, `G11-R39` and this row show MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown (`G10-R9`). |
| **G11-R42** | Where an install or update of a third-party plugin names a credential an ask of its would carry, the console's reading MUST show each one, once for each service whose credential it is, with the setting it is held under, that service, the plugin's service that asks and the capability it asks for, and never its value; the operator MUST approve or decline each one on a switch of its own, MUST NOT be offered one switch for more than one, and the yes MUST carry each approved one under `approved` and each declined one under `declined`, exactly as the reading names it (`ARCH-R922`). An update MUST show only what no grant the plugin holds covers (`ARCH-R923`). A declined one MUST be shown under the plugin as not granted, with the grant that cures it. |
| **G11-R43** | The console MUST list, under the plugin and on the credentials panel, each credential waiting for a grant: one of a service an ask of the plugin came to reach after its install, or of a filler that replaced the one its grant was given for, with the plugin, its service that asks, the capability and the service whose credential it is, and MUST offer granting it (`credentials-grant`), read first and labelled as nothing given yet, the yes carrying back the offer the stack named (`ARCH-R923`). Wherever a grant is shown ended, by a revoke, a removal, a replaced filler or an undo, the console MUST say that the plugin may still hold the credential and that rotating it at the terminal takes the copy back (`ARCH-R924`). |
| **G11-R44** | The checks screen's metrics panel MUST show the pipeline's proof as the stack says it, `working`, `unproven` with why, or `unknown`, with what it ran against and when it last ran; each dashboard generated from the stack by its title, with each of its panels that draws nothing by its title and whether its file was changed by hand or is gone; and, where a renderer is settled, the plugin filling it and each dashboard it holds that has drifted from the generated ones (`ARCH-R550`, `K1-R7`). An unproven or unknown proof, a panel that draws nothing and a drifted dashboard MUST each be drawn apart from one that holds, and MUST NOT be drawn as healthy (`K1-R14`). |
| **G11-R45** | The console MUST draw each dashboard the metrics reading lists on a screen of its own, at an address naming the dashboard, from `GET /api/metrics/dashboards/{name}` over a range the operator chooses, a day where none is chosen and from five minutes to the days kept, each panel by its title with each of its series over the range (`ARCH-R550`, `K1-R1`). Each panel MUST carry a text equivalent naming, for each series, its labels and its latest, lowest and highest values over the range. A panel whose query was refused MUST say why, and one that draws nothing MUST say so rather than draw an empty chart. A name no dashboard has (`METRICS.NO_SUCH_DASHBOARD`) and a range outside what is kept MUST be shown refused in lemonfiber's words. |
| **G11-R46** | The console MUST draw each dashboard at `/metrics/<name>`, the path lemonfiber forms its address with (`ARCH-R930`), so an address it hands out opens that dashboard's screen, and the metrics panel MUST give each dashboard's address as the reading carries it, beside the link that opens it, or say why there is none as `unaddressed` says it. |
| **G11-R47** | The console MUST show each setting's description beside the setting and each choice's beside that choice, wherever it lists a setting or offers changing one, as the settings read carries them (`ARCH-R941`), as text alone: no markup read in it and no link made of an address in it. |
| **G11-R48** | Wherever the console shows a service held back waiting for a secret, it MUST offer entering that secret there, in a field that never shows what is typed, sent as `settings-secret` (`ARCH-R942`), and MUST never show the value again, in what it answers, a refusal or anywhere else. |
| **G11-R49** | Wherever the console shows a grant, asked in an install or update, given, declined, waiting or ended, it MUST show whose credential it carries as the stack's `owner` says: a service's by that service, as now, and the operator's own as theirs, by the name the credentials read gives its setting, never as a service's. The operator MUST approve or decline an operator's credential on a switch of its own in the reading, as every grant (`G11-R42`), and one waiting MUST be offered for granting with why its plugin's service is not handed it (`G11-R43`, `ARCH-R945`, `ARCH-R946`). |
| **G11-R50** | The console's setup MUST put every step the wizard offers (`WizardStep`), each question with a sentence saying what it is for, and MUST ask which protocol the operator's indexer serves where the wizard offers that step (`ARCH-R938`), offering `usenet` and `torrent` and answering with the one chosen. |
| **G11-R51** | The console's hosted-commands screen MUST show, for each command that carries `wakes`, when it last completed a wake or that it never did, and where its state is `late` MUST say so with why its last wake came to nothing where that is kept. `unknown`, and a state the console has no word for, MUST be shown as not known and MUST NOT be shown as on time. The console MUST take the state from the stack and MUST NOT work it out from a clock (`B10-R17`). |
| **G11-R52** | Where the stack refuses what the operator asked of it, the work stops on a problem, or a live alert says one, the console MUST show the stack's own summary, what it means, what it names, and every remedy it gives, in the stack's order, each with its command as one the operator can copy. It MUST NOT show one remedy as the only one where the stack gives more. What the stack sent MUST be drawn as text and never read as markup. |
| **G11-R69** | The console MUST show announce-driven grabbing as `GET /api/announce` answers it (`ARCH-R516`), and MUST offer the operator making, changing, switching and removing a filter on one form (`H2-R15`, `ARCH-R1089`), choosing from the trackers, destinations and values the stack names. The limit MUST be on the form itself and never folded away, `day` chosen and the number left empty, and the form MUST NOT be sent without it. Beside the limit of a filter lemonfiber did not make the console MUST say that a burst of matches can pass it, and beside a filter lemonfiber made that a change in the watcher's own screen is overwritten. Before the first save of a filter lemonfiber did not make it MUST say that a copy is made that is lemonfiber's own, that the original is switched off and stays in the watcher's own screen, and how many of its settings do not come along (`ARCH-R1088`). A filter without a limit MUST be marked as having none, one lemonfiber did not make MUST be shown as such, filters held because what counts for them is not running MUST be shown as grabbing nothing, with why, and removing one MUST ask a yes. |
| **G11-R70** | Where a start, an update, a setting changed or a secret entered answers with them, the console MUST show, with what the act came to: each claim it asked of the part in front of a service (`claimed`), as a seed's connection is shown; each part it could not claim (`unclaimed`), with the adapter asked where the stack names one and the stack's reason, as stopped again unless the stack names it among those it could not stop again; each part whose holder could not be checked (`unchecked`), as left running, with the adapter asked and the stack's reason; each part it opened to the household or closed to it (`opened`), as a seed's connection is shown and apart from the claims, and one that did not come through as failed and never as opened or closed; and each part lemonfiber does not hold for certain (`unowned`), with the stack's reason and its way out as the stack gives them, saying of one that is `closed` that the household cannot reach it yet, and of any other that lemonfiber does not hold it for certain. The console MUST show each part `status` names in `unowned` the same way where it shows how the services stand. A part that is `closed` MUST NOT be shown as failed or as running for the household (`D1-R35`). A `standing` the console does not know MUST be shown with the stack's reason, and MUST NOT be read as held. Where the stack names none of these, the console MUST add nothing. A household member MUST NOT be shown any of it. |
| **G11-R71** | What a start, a restart or a switch of forms came to MUST name, in the console, each service that did not stay up, in one of three ways: that it keeps restarting, that it failed and is not running, or that it had not yet stayed up when the wait for it ended, which MUST NOT be said as restarting or as failed. A way the console does not know MUST be shown as one it does not know. Beside each it MUST show what the stack says of the disk and the last lines the service wrote, where the stack gives them, as plain text and never as markup. Such an act MUST NOT be shown as succeeded (`B2-R26`). Wherever the console shows how the stack stands, it MUST name each disk the stack says is low, in the stack's order, with what the disk holds, where it is and how much is free, said as not read where the stack gives no figure (`D5-R8`). It MUST name each process `status` says may still run from an act that was stopped (`B6-R16`). Where the stack gives none of these, the console MUST add nothing. |
| **G11-R72** | The console MUST say, before a `read` or `act` key is minted and beside the choice of its scope, that the key reads every line the services write to their logs, that the secrets lemonfiber keeps are withheld there, and that a log can still hold names, titles and addresses (`C10-R42`). It MUST NOT say so of a key scoped to a member. |
| **G11-R73** | Where the stack says of a privileged shape a plugin takes that the network of its guard cannot be kept closed (`ARCH-R1050`), the console MUST show that beside the approval of that shape, before the yes, for an install, an update, a move and each install a start or a switch offers. It MUST show the same where the stack says it of a choice of what fills a capability, in the reading before the yes and in what the choice came to, and wherever the console shows how the stack stands, for as long as the stack says it. It MUST show each as text, in the stack's own words, as a remark and not as a fault, and to the operator alone. Where the stack says nothing of it, the console MUST add nothing. |
| **G11-R74** | Where the console offers an undo that deletes files, it MUST show, before the yes, how many files go, for which title, and that everything held for that title goes and not only what the ask brought, or that the number could not be read (`E4-R15`). The yes MUST be asked for that undo alone and MUST carry the offer it was read under; where the stack answers that the offer moved, the console MUST show the new reading and ask again. A change whose undo deletes files MUST be shown as one in the history. After the act the console MUST show what became of the files as the stack answers it: gone, still there with how many and how large, or not read with why, and MUST NOT say that they are gone where the stack does not. |
| **G11-R76** | Where the reading of an install lists values that can be given (`ARCH-R1106`), the console MUST offer giving the account of the administrator that is already there, in fields of which the password never shows what is typed, sent with the install, and MUST say that an install without it is put back where such an administrator is found. Before it is sent, it MUST name the plugin, its source and the service that get the password, MUST say that everybody else with an account there keeps it, and, where the page was loaded neither over HTTPS nor on the machine lemonfiber runs on, MUST warn that the password can be read on the way and name the command that gives it at the terminal. It MUST offer the same, as `settings-secret`, for a part whose administrator's password was changed at the service. It MUST offer giving the account for a plugin that is installed and whose administrator's account is not lemonfiber's as well, saying which version it brings, if any, and that nothing changes where the account is not taken; it MUST offer it wherever such a part is shown as closed or as somebody else's, and not only among the plugins. It MUST never show a value again and MUST keep none once it is sent. Where the service did not take it the console MUST say so and that nothing was changed, and where it could not be tried it MUST say that and never that it is wrong. Before a removal is agreed to, it MUST name each password or key that is kept and where its data is, and each of the operator's that is forgotten. A household member MUST NOT be shown any of this. |
| **G11-R77** | Where the stack says it, the console MUST show what an act costs beyond the act itself, in the reading before the yes where the stack answers one and in what the act came to. Of a choice of what fills a capability it MUST name each part that stops and each that starts, by what people call them. Of such a choice, a start, a restart and a switch of forms it MUST name each stopped service whose container is created again before it starts, and MUST say that what it stored stays; of one that still runs it MUST say that it has had no network since the service it runs inside stopped and that what it was doing is interrupted, and MUST NOT say that it did not answer. Of a start that names fewer forms it MUST show what lemonfiber then stops looking after, with the start that keeps it (`B1-R23`). Of every act that says it, it MUST show what became of the outside watcher's monitors, each one lost with its history or kept back among them (`K2-R15`). It MUST show the stack's sentences in the stack's own words, and all of this to the operator alone. Where the stack says nothing of it, the console MUST add nothing. |

## Notes

**The same promises as the companion's.** G11-R1 to G11-R4 say for the web
console what `N25-R21` to `N25-R24` say for the app, and G11-R5 what `N9-R12`
says for its credentials screen, so an operator meets one consent wherever they
are. G11-R6 and G11-R7 say for the web console what `N6-R4` says for the app's
running copy, and G11-R8 what `N4-R28` says for its health screen. G11-R54 says for
the web console what `N2-R46` says for the app, and G11-R55 what `N2-R47` says. G11-R10 says for the web console what `N2-R42`
says for the app, and G11-R11 extends it to the restart and the switch, which the console offers and which take no
`wait`.

| Row | What the web API carries | Not carried |
|---|---|---|
| `G11-R1` | `install.would.granted[]`: `credential`, `of`, `for`; the same under `update.install`; `PLUGIN-46` where a crossing secret names no capability | The line the yes approves for each grant: a pair and a privileged shape carry their `approval`, and a grant carries none |
| `G11-R2` | `installed[].granted[]`: `credential`, `of`, `for`, `at` | — |
| `G11-R3` | `credentials-revoke` with `plugin` and `credential`; `revoked`: `agreement`, `ended`, `grant`, `restarts`, `unrestarted`; `PLUGIN-47` where no such grant is held | — |
| `G11-R5` | `grants[]`: `plugin`, `credential`, `of`, `for`, `at` | — |
| `G11-R6` | `copying.running`: `what`, `written`, `whole`, `part`; the `copying` event | — |
| `G11-R7` | `copying.running.state`: `working`, `paced` with `limit`, `stalled` with `wrote` | — |
| `G11-R8` | the `replay` event: `alerts`, `whole` or `partial` | — |
| `G11-R10` | `in-flight.downloads[]`: `name`, `progress`, `protocol`; `in-flight.unread[]`: `service`, `protocol`; `wait` on `down`, `update`, `uninstall` and `config-set`; `interrupt` on `update` | — |
| `G11-R11` | `in-flight` as for `G11-R10` | `wait` on `restart` and `switch` |
| `G11-R12` | `served`: `port`, `encrypted`, `network`, `named`, `unrecorded`; `certificate`: `fingerprint`, `subject`, `subject_cut`, `issuer`, `issuer_cut`, `self_signed`, `names`, `names_more`, `valid_from`, `valid_until` | — |
| `G11-R13` | `served.encrypted`, `served.network` | — |
| `G11-R14` | `stack`: `source`, `project`, `env`, `plain_up`, `non_interactive`, `exceptions[]` | — |
| `G11-R15` | `settled`: `data_root`, `protocols`, `service_user` with `from`, `setup` | — |
| `G11-R16` | `config.decisions[]`: `key`, `cost`, `affects`, `held`, `credential`, `setting`; `config.unmanaged[]`: `area`, `area_cut`, `why`, `why_cut`, `covers[]`, `covers_more`; `unmanaged_more` | — |
| `G11-R17` | `boot`: `booted_at`, `verified`, `last_verified`, `declined`, `failing_since`, `failed_boots` | — |
| `G11-R18` | `watcher`: `watcher`, `reachable`, `unreachable_because`, `read_at`, `monitors[]`, `uncovered[]` | — |
| `G11-R19` | `queue`: `healing`, `strikes_needed`, `grace_s`, `items[]`, `unreachable[]`, `mismatch`, `incomplete`, `classified_at`, `runs[]` | — |
| `G11-R20` | `notify`: `state`, `backends[]`, `unread[]` | — |
| `G11-R21` | `quality.offered`: `presets`, `formats`, `media_types`; `quality-set` with `preset`, `media_type`, `offer` and `dry_run`; `disposition` `pending` | — |
| `G11-R22` | `quality-reapply` with `dry_run`; `quality.overwritten`: `path`, `diff` | — |
| `G11-R24` | `plugin-prove` with `plugin`, `dry_run` and `offer` | — |
| `G11-R25` | `plugin-run` with `plugin`, `recipe`, `inputs`, `dry_run`, `offer` and `approved` | — |
| `G11-R26` | `inputs` on `plugin-install`, `plugin-update` and `plugin-run` | — |
| `G11-R27` | `plugin-catalogue`: `state` (`listed`, `off`, `failed`), `entries[]`: `id`, `name`, `description`, `version`, `installed`, `without_it`; `setting`, `failure` | — |
| `G11-R50` | `WizardStep` `indexer-protocol`; the setup answer `indexer-protocol`: `usenet` or `torrent` | — |
| `G11-R28` | `POST /api/keys` with `claim`; `key-claim`: `name`, `scope`, `purpose`, `link`, `lapses` | — |
| `G11-R29` | `device-keys.keys[]`: `name`, `app`, `fingerprint`, `backing`, `registered`, `used`, `revoked` | — |
| `G11-R30` | `push-endpoints.endpoints[]`: `name`, `host`, `fingerprint`, `registered` | the whole address |
| `G11-R31` | `update` with `service` | — |
| `G11-R54` | `missing[]` of a backup; `backed_up` and `not_backed_up[]` of an adoption; `not_backed_up` of an uninstall | the parts an uninstall's backup holds nothing of: it says only whether one was made |
| `G11-R55` | the update's rehearsal: `interrupts[]`, `backs_up`, `proxy`, `moves[].interrupts[]` | — |
| `G11-R32` | `backup` with `service` | — |
| `G11-R33` | `run` with `service` and `dry_run`; `ran`: `service`, `due`, `held`, `ran`, `skipped` | — |
| `G11-R34` | `ended`: `job`, `action`, `ended` (`released`, `let-go`, `quiet`); `POST /api/jobs/{job}/forget` | — |
| `G11-R35` | `capabilities`: each path with `available`, `unconfigured` or `unpermitted`, the revocations `/api/keys/{name}`, `/api/device-keys/{name}` and `/api/push-endpoints/{name}` among them; `scope` | — |
| `G11-R37` | `DELETE /api/keys/{name}`, `DELETE /api/device-keys/{name}` and `DELETE /api/push-endpoints/{name}` with `{ "dry_run": true }`; `keys.revoked`, `device-keys.revoked`, `push-endpoints.removed`, `rehearsed`; `ASK-14` where the body is not `dry_run` alone | a key's secret, the whole address |
| `G11-R42` | `install.would.granted[]` and the same under `update.install` gain `asks`, the plugin's service that asks, absent on a grant a secret asks; `plugin-install` and `plugin-update` take `declined`, each `<setting>@<plugin>`; `installed[].declined[]`: `credential`, `of`, `for`, `asks` | — |
| `G11-R43` | `grants[]` gain `state` (`granted` or `waiting`) and `asks`; `credentials-grant` with `plugin` and `credential`; `granted`: `agreement`, `grant`, `restarts`, `unrestarted`; `PLUGIN-47` where no such grant is held or waiting; `revoked` and every ended grant gain `held`, true, and `rotate`, the command that takes the copy back | — |
| `G11-R44` | `metrics`: `proof` with `state`, `against`, `checked` and `why`; `dashboards[]`: `name`, `title`, `empty[]`, `drifted`; `renderer`: `service`, `drifted[]` | — |
| `G11-R45` | `GET /api/metrics/dashboards/{name}` with `range`; `metrics-dashboard`: `name`, `title`, `range`, `step`, `panels[]` with `title`, `query`, `why` and `series[]` of `labels` and `points[]` of `at` and `value`; `METRICS.NO_SUCH_DASHBOARD` | — |
| `G11-R46` | `metrics.dashboards[]` gain `address`; `metrics` gains `unaddressed` | — |
| `G11-R47` | `settings[]` and `settings[].choices[]` gain `description` | — |
| `G11-R49` | every grant gains `owner`, `service` or `operator`: `install.would.granted[]` and the same under `update.install`, `installed[].granted[]` and `installed[].declined[]`, `grants[]`, the `grant` of `granted` and of `revoked`, and every ended grant; `of` is carried where `owner` is `service` and absent where it is `operator` | — |
| `G11-R51` | `hosting.commands[]` gain `wakes`: `every_s`, `grace_s`, `state` (`on-time`, `late`, `unknown`), `started`, `last_completed`, `missed` with `at` and `why`; `forms`; and `takes_forms`; `changed` gains `forms` and `forms_before` | — |
| `G11-R56` | `uninstall`'s `backups`: `at`, `archives`, `bytes`, `newest`, `newest_made`, `by_hand`; `stored`: `services`, `backup`, `only_backups`, `running`, absent where the engine did not say, and `agreement`, the name of the listing, there where it did not; `elsewhere[]`; `forget` with `unseen`; `KEPT-4` | the command that restores one: the surface says it |
| `G11-R57` | `restore`: `would.returns[]`, `would.household`, `kept_out[]`, `household_untold`, `invite_again[]`, `older_password[]`, `outdated[]`, `elsewhere[]`, `set_aside[]` with `plugin` and `at` | — |
| `G11-R67` | `restore` and `lifecycle`: `household_back[]` with `name`, `administers` and `may_keep_out`, `kept_out[]` with `name`, `how`, `again` and `why`, `household_shut`; `household`: `after_restore.back[]` and `after_restore.kept_out[]`; the actions `household-agree` and `household-keep-out`, each answering `household-choice` | — |
| `G11-R68` | `GET /api/media-server`; `media-server-connect`, `media-server-let-in`, `media-server-address`, `media-server-disconnect`: `standing`, `meanwhile`, `server`, `makes[]`, `guessing`, `replaces`, `code`, `code_ends`, `agreement`, `leaving` | that the request service starts over, what a step stops, what did not come through, an act still running, the folders, and the command for another computer |
| `G11-R58` | `still_going[]` with `service` and `stop`, on a stop, a switch and an uninstall | — |
| `G11-R59` | `unsettled[]` on what an act came to and on what a start at boot came to | — |
| `G11-R60` | `unrendered[]` with `rendering`, `unegressed[]`, `services[]` in state `awaiting-guard` with `depends_on[]`, `guarded_alone[]`, `secured` and `passing`, on a start and a switch | — |
| `G11-R61` | `restore`: `stranded[]`, `give_back[]`, `keys_again[]` with `name` and `revoke`, `core_keys[]`, `core_keys_unread`, `claims_revoked[]`, `raised[]` | — |
| `G11-R62` | `invitation`: `link`, `link_until`, `encrypted`, `join`, `unjoinable`, `address`, `code` | — |
| `G11-R63` | `household`: `members[].way_in`, `chosen`, `code_used`, `invited_at`, `link_until`, `locked`, `own_account`, `accepted`, `taken_out` | — |
| `G11-R64` | `reissue` with `lost`; `invitation.signed_out` | — |
| `G11-R69` | `announce`: `filters[]` with `unlimited`, whether its cap holds exactly, `held`, whether lemonfiber made it, what it asks of a release, the settings it holds that lemonfiber has no field for, by number, and when it was last put back; `choices`; `announce-filter-save`, `announce-filter-switch`, `announce-filter-remove` | — |
| `G11-R70` | `lifecycle` and `update`: `claimed` and `opened` (each a `Wiring`), `unclaimed` and `unchecked` (`service`, `adapter`, `why`), `unowned` (`service`, `name`, `standing`, `why`, `remedy`); `settings`: `change` and `entered`, each with `claimed`, `unchecked`, `opened` and `unowned`; `status.unowned` | — |
| `G11-R71` | `down[]` with `service`, `name`, `how` (`keeps-restarting`, `stopped`, `undecided`), `said[]` and `because`, on a start, a restart and a switch; `status`: `low[]` with `role` (`data`, `services`, `images`), `at` and `free`, and `left_running[]` | — |
| `G11-R73` | `taking[]` with `unclosed`; `guarded_alone[]` on a choice of what fills a capability, on `status`, and on a start and a switch | — |
| `G11-R74` | `undo` with `dry_run` and `offer`; its `deletes[]` with `became`, and `offer`; `history[]` with `deletes_files` and `deleted`; `UNDO-6`, `UNDO-7` | — |
| `G11-R77` | `stops_called[]` and `starts_called[]` on a choice of what fills a capability; `created_again[]` with `service` and `running` on that choice, a start, a restart and a switch; `narrowed` on a start; `watched` on a choice, a plugin's install, update and removal, a setting changed, a reset, an update of the stack, a start, a restart and a switch | — |

## Related

- [G1](g1-interface-tiers.md) — every action from every surface
- [G10](g10-household-web.md) — the household's side of the same surface
- [F14](../f-extensibility/f14-every-part-is-a-plugin.md) — a third-party plugin's grant
- [A7](../a-getting-started/a7-credential-management.md) — the credentials the stack holds
- [N25](../n-companion/n25-a-plugin-after-it-lands.md) and [N9](../n-companion/n9-who-gets-in.md) — the same grants on the companion
- [E3](../e-maintenance/e3-backup-restore.md) — a backup or restore and the reading of one running
- [N6](../n-companion/n6-taking-a-copy.md) and [N4](../n-companion/n4-native-integration.md) — a running copy and alerts that may be missing, on the companion
- [N2](../n-companion/n2-operator-companion.md) — what a stop would interrupt, on the companion
- [A6](../a-getting-started/a6-uninstall.md) — downloads in flight, with an option to wait
- [F1](../f-extensibility/f1-customisation.md), [A2](../a-getting-started/a2-setup-wizard.md) and [A4](../a-getting-started/a4-reconfiguration.md) — running without lemonfiber, what setup settled, the choices it made
- [B8](../b-running/b8-autostart.md), [K2](../k-observability/k2-uptime.md), [H5](../h-glue/h5-queue-selfheal.md), [D9](../d-content/d9-pipeline-trace.md) and [B9](../b-running/b9-notification-backends.md) — the machine's health
- [D2](../d-content/d2-quality-presets.md) — quality presets
- [K1](../k-observability/k1-metrics.md) and [N26](../n-companion/n26-what-the-glue-is-doing.md) — the metrics pipeline and its dashboards, which the companion leaves to this surface
- [F5](../f-extensibility/f5-plugin-catalogue.md), [F7](../f-extensibility/f7-plugin-provenance.md) and [F8](../f-extensibility/f8-recipes.md) — the catalogue, proving a plugin and its recipes
- [C10](../c-trust/c10-integration-keys.md) — keys, their claims and phones' hardware keys
- [E1](../e-maintenance/e1-stack-updates.md) — updating one service
