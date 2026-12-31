---
id: N25
title: A plugin after it lands
kind: feature
area: N
audience: operator
status: accepted
maturity: building
priority: P3
labels: [mobile, extensibility, ux]
requires: [N1, N5, F5, F6]
relates: [N6, N11, N20, F3, F14]
---

# N25 — A plugin after it lands

**Status:** Accepted · **Audience:** Operator · **Area:** N — Companion

---

## Purpose

[N5](n5-connecting-the-stack.md) makes installing a plugin a companion act: the
catalogue, what vouches for a plugin, an install in progress, a refused one.
[N20](n20-what-a-plugin-may-send.md) keeps what a plugin would send off the
machine apart from the install that wants it. Neither says what happens next.

[F6](../f-extensibility/f6-plugin-lifecycle.md) does: an install is rehearsed
before it is written, verified after, and reversed if either fails; an update is
one account and one reversal; a removal is a rollback with a name on it.
[F5](../f-extensibility/f5-plugin-catalogue.md) adds that where a plugin came
from, and whether anybody read it, stays with it for as long as it is installed.
This page is those acts, and that record, from here.

## Behaviour

### A rehearsal says everything the install would do, and asks nothing

Before anything is written, the stack says every change the install makes, in
order and in full paths; every proof it would ask; every bundled setting it
declares it will change; and every capability it would leave contested. The app
shows all four. A rehearsal that showed less than the real run would be a preview
of a different install.

A rehearsal asked no proof, and a proof nobody asked is not a proof that passed.
The app never shows the first as the second.

### A privileged shape is approved on its own

A plugin that fronts an egress guard takes a privileged shape: a service of it is
granted network administration and given the tunnel device, which no other
plugin's service may have (`F14-R12`). A media server takes another, the host's
render device for hardware transcoding (`ARCH-R237`). Where an install or update
would give a service either, the rehearsal names each service that takes a shape,
with the capabilities it is granted, the devices it is given and, where it is added
to the group owning those devices on the engine's host, that it is. The operator
approves each one apart from the offer, and agreeing to the offer approves none of
them (`F14-R21`). A service
left unapproved leaves the install refused, and the app says which service it
was and why it needs the shape.

An adapter whose upstream is configured only through its own files is handed that
service's whole configuration directory, and writes those files (`ARCH-R339`). It
asks no approval of its own, but it is a write into another service's
configuration, so the rehearsal of an install or update names each adapter that
does, the service whose files it writes, and where that service's directory lands
inside it.

### Reaching lemonfiber itself is approved on its own

A service behind a fence cannot reach this machine. One that needs the core, to read
the stack's numbers or tell it events, reaches it only where the operator lets its
plugin through (`ARCH-R990`). The app asks that on a switch of its own, which starts
off every time (`N25-R50`).

It says exactly what the switch opens: one port of this machine, the one the core's
listener answers on. The approval opens neither the internet, nor the household's
network, nor any other port. It does not say that only the core can be reached there:
while the listener is stopped, something else on this machine could answer on that port.

The stack refuses the install without it. The app says so beforehand, with what would
not work, so the operator decides on what the plugin is for and not on how to get past
a refusal.

### A starting file says which secrets it names

A plugin can ship a starting file that names a secret by a placeholder, which
lemonfiber fills with the secret's value as it writes the file
(`ARCH-R316`). The rehearsal of an install or update shows, for each such file,
every placeholder in it: the secret it names and the form its value is written
in, never the value. An update whose new version changes a starting file's
placeholders names each such file with the placeholders as the installed version
shipped them and as the new one ships them, and says the file on the machine is
left as it is, so the operator sees what the file was seeded from set against
what the new version would seed it from.

Where one of the plugin's recipes captures a secret's value, the plugin's secrets
say so beside that secret.

### A plugin's settings are the operator's to change

A plugin's services can read values the operator sets: the countries an egress
guard may exit from, the domain the proxy answers on. The app lists them on the
plugin, each with the services that read it, its default, and the operator's
value where there is one, read from the stack's settings (`ARCH-R254`). Changing
one is rehearsed first and says which services restart for it; agreeing sends the
offer that rehearsal answered (`ARCH-R255`). Putting a setting back to its
default is the same act.

Secrets are listed beside the settings and never shown: each says whether a value
is held and where it came from, and nothing more. The app offers no way to change
one, and says that a secret is changed at the stack's terminal (`ARCH-R256`).
These screens are the operator's alone; a member never sees them.

A setting or a secret that no installed plugin's services read is the stack's
own: the core's, or a namespace's that no plugin brought. The app lists those on
a screen of the stack's, beside what the stack is set to, grouped as the core's
or by the namespace that owns each, and offers changing them and putting them
back exactly as it does on a plugin. Without it, a value the stack itself reads
could be changed from the command line and the web API but not from the
app (`ARCH-R248`).

A setting whose services accept only some values lists them as its choices, and
a value can be a choice only while other settings hold what it needs: a region
a VPN provider serves, a type a provider offers (`ARCH-R348`). Such a setting is
changed by choosing. Every value is shown, a value that is not a choice now with
what it needs, and nothing outside the choices is sent; the stack would refuse
it (`ARCH-R350`). Which values go together is the stack's to say, and the app
holds no rule of its own about it.

Settings that depend on each other are changed together. One change can move
several settings, and its rehearsal shows each one with what it holds, what it
will hold and what moving it costs, and the services the change restarts, starts
and leaves waiting. A change the stack refuses because it would leave another
setting outside its choices offers that setting in the same change, so the
operator is never left with two changes each refused for want of the other.

A service the stack holds back until the operator gives it something is waiting,
not broken (`ARCH-R351`). Services shows it apart from those that run, stopped or
failed, with everything it waits for: a setting with its choices, a secret by
name, the service it runs through. A setting it waits for is changed from there,
and the rehearsal says which services the change would start; a secret it waits
for is entered from there too, in a field that never shows what is typed, and a
secret already held is still changed at the stack's terminal. The rehearsal of an
install or an update names each service it would leave waiting before the yes.
None of this names a value, and none of it is shown to a member.

Where a plugin brings the egress guard, the core asks the guard to take up the
control credential its adapter was handed once the plugin is installed or
updated (`ARCH-R357`). What that came to, where it was more than held at once,
is part of the account after the yes: the guard restarted to take it up, or why
it did not.

| Where | English | Dutch |
|-------|---------|-------|
| The section on a plugin | Settings | Instellingen |
| A setting left as it came | Default | Standaard |
| A setting the operator changed | Set by you | Door jou ingesteld |
| Putting it back | Back to default | Terug naar standaard |
| Before a change is agreed | Changing this restarts {services}. | Dit wijzigen herstart {services}. |
| A secret that is held | Saved, never shown | Opgeslagen, nooit getoond |
| A secret with no value | Not set yet | Nog niet ingesteld |
| Why a secret cannot be changed here | Secrets are changed at the stack's terminal. | Geheimen wijzig je in de terminal van de stack. |
| The group of services held back | Waiting for you | Wacht op jou |
| A value that is not a choice now | Needs {setting}: {values} | Vraagt {setting}: {values} |

### A value that starts a service says what its proofs came to

An install or an update starts only the services it does not hold back, and the
proofs of each one it holds back are owed: neither asked nor passed. The act that
gives such a service the last of what it waits for, a secret entered or a setting
changed, starts it and asks them (`ARCH-R958`). What that act came to says so.

A service a proof did not hold for is stopped again, and the value given is kept.
A service that could not be stopped again is still running with a proof that did
not hold, and the app says that first, naming every one under the stack's reason
it could not be stopped. Proofs that held are listed too, after everything that
did not, so one service stopped among three started reads as exactly that. The
account stays on screen once the act is done, and the stack keeps a mark on each
such service in its status, a service left running becoming one stopped again once
it is stopped, until the proofs hold or it is removed (`ARCH-R976`), so wherever the
app shows services it shows the mark too, a service left running first.

Where the stack could not ask the proofs, or could not keep what they came to, it
says why. The app shows that sentence and puts nothing of its own in its place;
the proofs it covers are still owed.

An installed plugin names each proof it still owes, as owed and never as passed,
and the rehearsal of an install or update names each one it would leave owed apart
from those it would ask.

| Where | English | Dutch |
|-------|---------|-------|
| A service stopped again | Stopped again: its proof did not hold | Weer gestopt: het bewijs hield geen stand |
| A service that could not be stopped | Still running: its proof did not hold, and it could not be stopped | Draait nog: het bewijs hield geen stand en hij kon niet worden gestopt |
| The value, where a service was stopped again | What you gave is kept | Wat je gaf blijft bewaard |
| A proof owed | Not asked yet | Nog niet gevraagd |

### A first start says what it claimed, and what it could not

The first start of a service asks a claim of the part in front of it, through the
service speaking `owner.claim` that fronts it, and asks the proofs it is owed
(`ARCH-R982`, `ARCH-R958`). That first start can be a start, an update, a setting
changed or a secret entered, and what each came to says what the claims came to: each
claim asked, as a seed says a connection, a refused one naming why. A part it could not
claim is named with the adapter asked and the stack's reason, and it is stopped again
with each service started with it. A part lemonfiber's record says it holds whose holder
could not be checked is named as left running, with the adapter asked and why
(`ARCH-R329`).

A start and an update say their proofs as a setting changed or a secret entered does:
each proof asked, every service stopped again because one did not hold, why they could
not be asked, and first, every service that could not be stopped again. A part that
could not be stopped again is still running, and is never said to have been stopped.

A seed and a reset that could not claim a part back stop it again, and say each service
that stop left running, with the stack's reason. A reset names each connection it could
not put back, as a seed names a connection, and a connection restarted to take a wiring
up names the service it left as it was. A word the app has no word for is said as one
(`ARCH-R985`).

| Where | English | Dutch |
|-------|---------|-------|
| The claims a first start asked | What claiming the part in front of each service it starts came to | Wat het claimen van het onderdeel voor elke dienst die hij start opleverde |
| A part that could not be claimed | Could not be claimed, and stopped again | Kon niet worden geclaimd, en is weer gestopt |
| A part whose holder could not be checked | Left running: who holds it could not be checked | Blijft draaien: wie hem beheert kon niet worden nagegaan |
| A service that could not be stopped again | Still running: it could not be stopped again | Draait nog: hij kon niet weer worden gestopt |
| A connection a reset could not put back | Not put back | Niet teruggezet |

### Installed means proven and verified, and a failure says what went back

An install is finished when its proofs held and the stack's own checks found
nothing it made worse. Where either failed, the stack puts it back and says what
went back and what did not, with the reason each is still standing. The app
shows that account as it came. *Could not tell* is not *broke*, and a check the
stack could conclude nothing about is shown as that rather than as a failure.

### An update is one thing, with one answer

Moving a plugin from one version to another is rehearsed as one account and put
back as one unit. The app shows both versions, every service that stops for it —
named before any of them does — and, where the new version did not hold, what
putting the old one back came to. The stack is never shown between the two.

### A removal says what it stops and what it leaves unfilled, before it happens

Taking a plugin out stops its services and can leave something asking for a
capability nothing then fills. Both are said before the removal is agreed to.
Afterwards, what was put back and what was not are shown, because a removal that
got as far as the files and no further is a different machine from one that
finished.

### A recipe the plugin offers on demand is run from the plugin

A plugin can declare recipes that run only when asked for by name. Each installed
plugin lists its demand recipes with the title and the reason the manifest gives, and
offers running each one. Running is rehearsed first and labelled a rehearsal: every step
in the order the recipe gives, each step's API where its service declares one, and each
pair it would carry, with the value's name, where it comes from and the destination by
the name the manifest gave ([N20](n20-what-a-plugin-may-send.md)). A pair that leaves the machine, or
releases a value a service answered with, is agreed to as itself, apart from the run and
with none agreed for the operator; an approval given at install covers no run, and each
run asks again.

Agreed, the app sends the run with the offer its rehearsal named and the pairs approved,
follows the job, and shows what ran step by step, a step the stack held with its reason.
An offer that moved since the rehearsal is rehearsed and shown again, and nothing runs
until the operator agrees to the new one.

A recipe that asks the operator for a value is not run from the app. It is listed with
what it asks for, and the app says it is run at the web console or the terminal: a value
a recipe asks for may be a secret, and the app takes no such value for an install, an
update or a run.

### Who signed its images is the operator's to name, for a source they name

An install checks each image a plugin pins against the keys named for it, and for a
plugin from a source the operator names, those are the keys the operator names
([F3](../f-extensibility/f3-stack-manifests.md)). Where the operator types the source
of an install, the app offers naming them: a P-256 public key pasted whole, or a
keyless identity as F3 states one. An update offers the same, unless the plugin's
record says the catalogue signed it. The rehearsal and the yes carry exactly the keys
named. A plugin chosen from the catalogue, or a part of the default bundle chosen to
install, is vouched for by the catalogue that reviewed it, and the app offers no key
for it. Which source a typed one is, a name, a directory or a repository, is the
stack's to tell: the rehearsal shows what each image would be vouched for, so a typed
name or an update the catalogue or the bundle vouches for shows their key rather than
the operator's. An image whose signature verifies against none of the keys, or a key
the stack cannot read, refuses the install, and the app says so in the stack's words.

Every installed plugin says what each image it pins was vouched for when it was
installed: signed, by the key it verified against, or unproven, with what stopped it
being established. Unproven is never shown as verified.

### Where it came from, and whether anybody read it, stays on it

Every installed plugin carries the source the operator named, its version, and
whether anybody reviewed it. *Unreviewed* is not a banner at install time; it is
part of the plugin for as long as the plugin is here, and the app shows it on
every appearance.

## States

| State | Meaning |
|-------|---------|
| Rehearsed | What an install, update, removal or recipe run would do. Nothing written, no proof asked. |
| Installed | Proofs held and the stack's checks found nothing made worse. |
| Put back | Something failed; what went back and what did not are shown. |
| Updating | Between asking and the answer. Never shown as either version. |
| Removed | The record no longer holds it, and its changes went back. |
| Partly removed | Files put back and the record not written. |
| Unknown | The plugin record could not be read. Never shown as none installed. |

## Edge cases

- **A plugin installed from a source that has since gone.** It keeps working
  (`F5-R11`), and is shown with the source it was installed from.
- **An install that would contest a capability the bundled stack fills.** The
  contest is shown in the rehearsal, and answering it is `N5`'s.
- **A plugin whose shape the operator does not approve.** The install is refused,
  not run without the shape, and the service is named.
- **A setting changed on another surface while the app shows it.** The `settings`
  event brings the new value, and a change agreed to against the old one is
  refused as an offer that moved.
- **A change that would strand another setting.** Refused by the stack naming that
  setting; the app offers it in the same change rather than a second one.
- **A service waiting on a service that waits.** Both are shown waiting, the first
  naming the second, and giving the second what it needs starts both.
- **A demand recipe that asks for a value.** Listed with what it asks for and where it
  is run; not offered here.
- **A run whose offer moved.** Rehearsed and shown again; nothing runs on the old one.
- **A reversal that could not finish.** What is still standing is named with its
  reason; the install is not shown as undone.
- **A plugin whose configuration directory still holds what its service wrote
  after an update went back.** Named as still standing.
- **A secret entered or a setting changed that starts a service whose proof does
  not hold.** The service is shown stopped again, beside the proof and what it
  found, and the value as kept.
- **A service that could not be stopped again.** Shown first, as still running
  with a proof that did not hold, with the stack's reason; never as stopped.
- **Proofs the stack could not ask, or whose answer it could not keep.** Shown in
  the stack's words, and still owed.
- **A first start that could not claim the part in front of a service.** The part is
  named with the adapter asked and the stack's reason, and shown stopped again with each
  service started with it; one the stack could not stop again is shown first, as still
  running, never as stopped.
- **A part lemonfiber's record says it holds whose holder could not be checked.** Shown
  as left running, with the adapter asked and why; not as claimed and not as stopped.
- **A seed or a reset that could not stop a part it could not claim back.** Each service
  still running is named with the stack's reason; a reset names each connection it could
  not put back.

## Requirements

| ID | Requirement |
|----|-------------|
| **N25-R1** | The app MUST offer rehearsing a plugin install, and the rehearsal MUST show every change in order with its full path, every proof, every bundled setting the plugin declares it will change, every capability it would leave contested, and every capability the plugin provides that another service goes on filling (`F4-R34`, `F4-R35`), each leading to the choice on the app's own screen for it (`F6-R1`). |
| **N25-R2** | A proof that was not asked MUST NOT be shown as passed, and a check the stack could conclude nothing about MUST NOT be shown as failed. |
| **N25-R3** | An install MUST NOT be shown as installed until its proofs held and the stack's own checks found nothing it made worse (`F6-R3`, `F6-R4`, `N5-R11`). |
| **N25-R4** | Where an install was put back, the app MUST show what went back and what did not, with the reason each is still standing, and MUST NOT present a partial reversal as complete (`F6-R5`, `F6-R6`, `N6-R6`). |
| **N25-R5** | The app MUST offer updating a plugin, and MUST show the version it moves from and to and every service that stops for it before it is agreed to; where the update did not hold, it MUST show what putting the previous version back came to (`F6-R8`, `F6-R9`). |
| **N25-R6** | The app MUST offer removing a plugin, and MUST show every service it stops and every capability it would leave unfilled, and what of its passwords and keys is kept or forgotten (`N25-R52`), before the removal is agreed to (`F6-R8`, `F6-R11`). |
| **N25-R7** | A removal that put the files back without writing the record MUST be shown as partial, and MUST NOT be shown as removed (`F6-R7`). |
| **N25-R8** | Every installed plugin MUST be shown with the source it was installed from, its version and whether it was reviewed, and an unreviewed plugin MUST be shown as unreviewed wherever it appears (`F5-R5`, `F5-R7`). |
| **N25-R9** | A rehearsed install, update or removal MUST be labelled as a rehearsal (`N6-R1`). |
| **N25-R10** | A plugin record that could not be read MUST be told apart from there being no plugins installed. |
| **N25-R11** | Where an install or update states `taking[]`, the rehearsal MUST show each service that takes a privileged shape, the egress guard's or `render`, with the capabilities it is granted, the devices it is given and, where it is added to the group owning those devices on the engine's host, that it is; the operator MUST approve each one apart from the offer, agreeing to the offer MUST approve none of them, and the agreement MUST send `<shape>@<service>` in `approved` for exactly the services approved. A service not approved MUST leave the install refused, and the app MUST say which service was not approved and why it needs the shape (`F14-R12`, `F14-R21`, `ARCH-R238`). |
| **N25-R12** | The app MUST list, on each installed plugin, every setting its services read, with the services that read it, its default and the operator's value where one is recorded, and MUST offer changing it and putting it back to its default, each rehearsed with the services it restarts and agreed to by the offer that rehearsal answered (`ARCH-R254`, `ARCH-R255`). |
| **N25-R13** | The app MUST list each secret a plugin's services read with whether a value is held and where it came from, MUST NOT show or offer to change a secret's value, and MUST say a secret is changed at the stack's terminal (`ARCH-R256`). |
| **N25-R14** | A plugin's settings and secrets MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown. |
| **N25-R15** | Where the stack holds answers a plugin gave outside its contract, the app MUST offer proving the plugin again, and before asking MUST show what the proof would ask and which capability a pass would clear. The yes MUST carry back the offer the stack named (`N2-R27`). A proof that fails MUST leave that capability shown as unfilled with the stack's reason, and MUST NOT be presented as passed (`N25-R2`). |
| **N25-R16** | Each installed plugin MUST list its demand recipes with the title and reason the manifest gives, and MUST offer running each one that asks the operator for no value (`N1-R2`). |
| **N25-R17** | Running a demand recipe MUST be rehearsed first and the rehearsal labelled a rehearsal (`N6-R1`), showing every step in the order the recipe gives, each step's API where its service declares one, and each pair it would carry with the value's name, where it comes from and the destination by the manifest's name (`N20-R3`, `N20-R5`, `N20-R6`). |
| **N25-R18** | A pair a run would carry out of the machine, or that releases a value a service answered with, MUST be agreed to as itself, apart from the run and with none agreed for the operator, and an approval given at install MUST NOT be taken as an approval of a run (`N20-R1`, `N20-R2`); the run MUST send the offer its rehearsal named and exactly the pairs approved, and an offer that moved MUST be rehearsed and shown again with nothing run. |
| **N25-R19** | A run MUST be followed to its end and MUST show what ran, step by step, with each step the stack held and the stack's reason, and MUST NOT be shown as having run where a step was held. |
| **N25-R20** | A demand recipe that asks the operator for a value MUST NOT be run from the app; it MUST be listed with what it asks for, and the app MUST say it is run at the web console or the terminal. This is the exception to `N1-R2` for runs: the value may be a secret, and the app takes no value a recipe asks for. |
| **N25-R21** | Where an install or update of a third-party plugin names a credential of another service that would cross to it, the rehearsal MUST show each one with the setting it is held under, the service whose credential it is and the capability of the plugin's own it is for, and never its value. The operator MUST approve each one apart from the offer, on a switch of its own that is off until turned on; agreeing to the offer MUST approve none of them, and the yes MUST carry each approved one exactly as the reading names it (`ARCH-R323`, `F14-R20`). Every update MUST ask again, and a grant the plugin already holds MUST NOT be taken as approved. Where the stack refuses the act for a grant left off, the refusal MUST be drawn in the stack's words. |
| **N25-R22** | Each installed plugin MUST list the grants it holds, each with the setting the credential is held under, the service whose credential it is, the capability it fills and when it was approved, and never a value (`ARCH-R323`). |
| **N25-R23** | The app MUST offer revoking each grant a plugin holds. The revoke MUST be read first, labelled as nothing ended yet (`N6-R1`), showing the grant it ends and the plugin's services it would restart; the yes MUST carry back the offer the stack named (`N2-R27`). Afterwards the app MUST show whether the grant was ended, the services that restarted and, where they did not, the stack's reason, and MUST say that the plugin stays installed and that rotating the credential is what takes back a value already handed (`ARCH-R324`). |
| **N25-R24** | A plugin's grants, and revoking them, MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown. |
| **N25-R25** | The app MUST list, on a screen of the stack's own, every setting and secret in the stack's stores that no installed plugin's services read, grouped as the core's or by the namespace that owns it. It MUST show and offer changing each setting as `N25-R12` says, list each secret as `N25-R13` says, and show all of it to the operator alone as `N25-R14` says (`ARCH-R248`). |
| **N25-R26** | Where an install or update states `sharing`, the rehearsal MUST name each adapter that writes the files of the service it fronts, that service, and where that service's configuration directory lands inside the adapter (`ARCH-R339`). |
| **N25-R27** | A setting the stack lists with choices MUST be changed by choosing one of them. The app MUST show every value, each value that is not a choice now with the settings and values it needs, and MUST NOT send a value outside the choices (`ARCH-R348`, `ARCH-R350`, `ARCH-R352`). |
| **N25-R28** | A change MUST be able to move several settings in one act. Its rehearsal MUST show each setting moved with what it holds, what it will hold and what moving it costs, and the services it restarts, starts and leaves waiting. A refusal naming another setting MUST offer that setting in the same change (`ARCH-R350`). |
| **N25-R29** | Each service the stack holds back MUST be shown with every setting and secret it waits for, and the service it runs through, never by value. A setting MUST be shown with its choices where it has them. Such a service MUST NOT be shown as stopped, failed or missing (`ARCH-R351`, `ARCH-R352`). |
| **N25-R30** | A setting a held-back service waits for MUST be offered as a change from where the service is shown. A secret it waits for MUST be offered for entering where the service is shown (`N25-R41`). |
| **N25-R31** | The rehearsal of an install or an update MUST name each service it would leave held back, with what it waits for (`ARCH-R351`). |
| **N25-R32** | The account of an install or an update after the yes MUST say what asking its egress guard to take up its control credential came to, in the stack's words, wherever the stack says (`ARCH-R357`). |
| **N25-R33** | Where an install or update writes a starting file naming a secret by a placeholder, the rehearsal MUST show each placeholder in that file, the secret it names by its id and the form its value is written in, and MUST NOT show a value (`ARCH-R316`). |
| **N25-R34** | The rehearsal of an update MUST name each starting file whose placeholders the new version changes, with the placeholders the installed version shipped and those the new one ships, and MUST say the file on the machine is left as it is (`ARCH-R316`). |
| **N25-R35** | Where one of a plugin's recipes captures a secret's value, the app MUST say so beside that secret wherever the plugin's secrets are listed (`N25-R13`). |
| **N25-R36** | Where the operator types the source of an install, the app MUST offer naming the keys the plugin's images are signed with, each a P-256 public key in SPKI PEM pasted whole or a keyless identity as `F3-R36` states one, and the rehearsal and the yes MUST carry exactly the keys named. On an update, the app MUST offer the same unless the plugin's record says the catalogue signed it. The app MUST NOT offer a key for a plugin chosen from the catalogue, for a part of the default bundle chosen to install, or on the update of a plugin the catalogue signed. The rehearsal of an install or update MUST show what each image the plugin pins would be vouched for, signed by which key, or unproven or refused with the stack's reason, so a typed name or an update the catalogue or the bundle vouches for shows their key rather than the operator's (`F3-R36`, `F3-R38`). A refusal for an image no named key signed, or for a key the stack cannot read, MUST be drawn in the stack's words. |
| **N25-R37** | Each installed plugin MUST show, for each image it pins, the service and the image and what vouched for it when it was installed: signed, with the key it verified against, or unproven or refused, with the stack's reason; an unproven image MUST NOT be shown as verified (`F3-R37`). This MUST be shown to the operator alone and MUST NOT appear anywhere a member is shown. |
| **N25-R38** | Where an install or update of a third-party plugin names a credential an ask of its would carry, the app's reading MUST show each one, once for each service whose credential it is, with the setting it is held under, that service, the plugin's service that asks and the capability it asks for, and never its value; the operator MUST approve or decline each one on a switch of its own, MUST NOT be offered one switch for more than one, and the yes MUST carry each approved one under `approved` and each declined one under `declined`, exactly as the reading names it (`ARCH-R922`). An update MUST show only what no grant the plugin holds covers (`ARCH-R923`). A declined one MUST be shown under the plugin as not granted, with the grant that cures it. |
| **N25-R39** | The app MUST list, under the plugin and on the credentials panel, each credential waiting for a grant: one of a service an ask of the plugin came to reach after its install, or of a filler that replaced the one its grant was given for, with the plugin, its service that asks, the capability and the service whose credential it is, and MUST offer granting it (`credentials-grant`), read first and labelled as nothing given yet, the yes carrying back the offer the stack named (`ARCH-R923`). Wherever a grant is shown ended, by a revoke, a removal, a replaced filler or an undo, the app MUST say that the plugin may still hold the credential and that rotating it at the terminal takes the copy back (`ARCH-R924`). |
| **N25-R40** | The app MUST show each setting's description beside the setting and each choice's beside that choice, wherever it shows a setting or offers changing one (`N25-R25`, `N25-R27`, `N25-R29`), as the stack carries them (`ARCH-R941`), as text alone: no markup read in it and no link made of an address in it. It MUST show them to the operator alone. |
| **N25-R41** | Wherever the app shows a service held back waiting for a secret, it MUST offer the operator entering that secret there, in a field that never shows what is typed, sent as `settings-secret` (`ARCH-R942`), and MUST never show the value again, in what it answers, a refusal or anywhere else. |
| **N25-R42** | Wherever the app shows a grant, asked in an install or update, given, declined, waiting or ended, it MUST show whose credential it carries as the stack's `owner` says: a service's by that service, as now, and the operator's own as theirs, by the name the credentials read gives its setting, never as a service's. The operator MUST approve or decline an operator's credential on a switch of its own in the reading, as every grant (`N25-R38`), and one waiting MUST be offered for granting with why its plugin's service is not handed it (`N25-R39`, `ARCH-R945`, `ARCH-R946`). It MUST be shown to the operator alone. |
| **N25-R43** | Where the operator changes a setting the Usenet login is made of, the app MUST show, with what the change came to, each client the stack reports the login handed on to, as given it, still to be given it, or not given it with the stack's reason, as `consumers` carries them (`A7-R16`, `ARCH-R928`, `ARCH-R929`), and MUST NOT say a client has it where the stack does not. It MUST show them to the operator alone. |
| **N25-R44** | Where entering a secret (`N25-R41`) or changing a setting (`N25-R12`, `N25-R25`, `N25-R30`) starts a service held back, the app MUST show, with what the act came to, each proof asked of a service it started and what asking it came to, as `proved` carries them: one that failed with every fault the stack found, and one that could not be run as that, with the stack's reason, and not as failed (`N25-R2`, `ARCH-R958`). A proof that held MUST be shown, after every service stopped again or left running and every proof that did not hold. It MUST be shown to the operator alone. |
| **N25-R45** | Each service the stack reports stopped again because a proof owed it did not hold (`stopped`) MUST be shown as that in what the act came to, beside the proofs `N25-R44` shows did not hold, and the app MUST say that the value given was kept; that account MUST stay on screen once the act is done. Wherever the app shows a service, one the status read marks as stopped again, by the act or once a service left running was stopped, MUST be shown as that, with the proofs the mark names and what each came to (`ARCH-R976`). Such a service MUST NOT be shown as running, or as waiting for the value the act gave (`ARCH-R958`). The proofs and the value MUST be shown to the operator alone. |
| **N25-R46** | Every service the stack reports a proof did not hold for and that it could not stop again (`unstopped`) MUST be named first in what the act came to, before anything else the app shows of it, grouped under the stack's reason it could not be stopped, in the stack's words, as still running though a proof owed it did not hold; that account MUST stay on screen once the act is done. Wherever the app shows services, one the status read marks as left running MUST be shown first among them, as that, with the proofs the mark names and the stack's reason, and once it is stopped as stopped again (`N25-R45`, `ARCH-R976`). It MUST NOT be shown as stopped, and MUST NOT be left out or folded into a count (`ARCH-R958`). The proofs and the reason MUST be shown to the operator alone. |
| **N25-R47** | Where the stack says why the proofs owed the services an act started could not be asked, or why what they came to could not be kept (`unasked`), the app MUST show it in the stack's words with what the act came to, MUST NOT put a reason of its own in its place, and MUST NOT show any of those proofs as owed no longer. Where the stack says no such thing, the app MUST NOT say that a proof went unasked (`N25-R2`, `ARCH-R958`). It MUST be shown to the operator alone. |
| **N25-R48** | Each installed plugin, and the account of an install or an update, MUST show each proof the plugin owes (`owed`) as owed, never as passed or failed, by the title and service the plugin's declared proofs give it and by its id where they give none, and a plugin that owes a proof MUST NOT be shown as having had every proof hold. The rehearsal of an install or an update MUST show each proof it would leave owed apart from the proofs it would ask (`N25-R1`, `N25-R2`, `ARCH-R958`). It MUST be shown to the operator alone. |
| **N25-R49** | Where a start, an update, a setting changed (`N25-R12`, `N25-R25`, `N25-R30`) or a secret entered (`N25-R41`) starts a service for the first time (`ARCH-R982`), the app MUST show, with what the act came to, each claim it asked of the part in front of a service as `claimed` carries it, as a seed's connection is shown; each part it could not claim (`unclaimed`), with the adapter asked where the stack names one and the stack's reason, as stopped again with each service started with it unless the stack names it among those it could not stop again; and each part lemonfiber's record says it holds whose holder could not be checked (`unchecked`), as left running, with the adapter asked and the stack's reason (`ARCH-R329`). Where any of these acts, a first start or not, names a part it opened to the household or closed to it (`opened`), the app MUST show it as a seed's connection is shown and apart from the claims, and an opening or closing that failed as failed, never as opened or closed. It MUST show each part lemonfiber does not hold for certain (`unowned`), with the stack's reason and what to do (`ARCH-R1044`): one that stands `closed` as not open to the household yet and never as failed (`D1-R35`), and every other as one lemonfiber does not hold for certain. A standing the app does not know MUST be shown as one it does not know, and never as held or closed. Wherever the app shows services to the operator, one the status read names in `unowned` MUST be shown as that in the same way, and those that do not stand `closed` MUST come first among them. A start and an update MUST show their proofs, every service stopped again, why the proofs could not be asked and every service they could not stop again as `N25-R44` to `N25-R47` ask of a setting changed or a secret entered. A seed and a reset MUST show every service a stop of a part they could not claim back left running (`unstopped`), with the stack's reason, as `N25-R46` asks; a reset MUST show each connection it could not put back (`not_put_back`) as a seed's connection is shown; and a connection restarted to take a wiring up MUST show the service it left as it was (`left`), in the stack's words. A part the stack could not stop again MUST NOT be shown as stopped, and a word the app has no word for MUST be shown as one (`ARCH-R985`). It MUST be shown to the operator alone. |
| **N25-R50** | Where an install, an update or a move in place needs the operator to let a plugin reach the core (`ARCH-R990`), the app's reading MUST show each such plugin, with each of its services that would reach the core and the capability that needs it. It MUST say what the approval opens, one port of this machine, the one the core's listener answers on, and that it opens neither the internet, nor the household's network, nor any other port, and MUST NOT say that nothing but the core can answer there. It MUST say, before the yes, that the stack refuses the act for that plugin without the approval, and what would not work. The operator MUST approve each plugin on a switch of its own, apart from the offer and from every other approval; the switch MUST start off on every reading, MUST NOT be set by any control that approves more than one thing, and MUST NOT be carried over from an earlier reading or another plugin; and the yes MUST carry `core@<plugin>` for exactly the plugins switched on. Where a start would install such a part, the app MUST say that a start cannot take the approval, and why, with no switch. Under an installed plugin the app MUST show whether it reaches the core or is held off, for which services, and MUST offer giving and ending the approval, saying before the yes what each would do. It MUST be shown to the operator alone. |
| **N25-R51** | Before the operator agrees to an install, an update or a removal of a plugin, to a start that installs parts, or to a switch of forms, the app MUST name each service the rehearsal says stops or is started again (`interrupts`, `restarts` and, for a switch, `switched.stopped`) and each download the stack lists as still coming down in them (`ARCH-R447`), with how far along it is and the kind of client holding it, saying that they will be interrupted. It MUST NOT offer letting them finish first, which none of these takes. Where the rehearsal names no service, the app MUST NOT ask. Where the stack names no download and no such client, the app MUST add nothing. Each client the stack names in `unread` MUST be named beside them, saying that it cannot be told whether anything is downloading there. Where the stack cannot be asked, the app MUST say it could not find out and MUST still offer the act. |
| **N25-R52** | Where the reading of an install lists values that can be given (`ARCH-R1106`), the app MUST offer giving the account of the administrator that is already there, in fields of which the password never shows what is typed, sent with the install, and MUST say that an install without it is put back where such an administrator is found. Before it is sent, it MUST name the plugin, its source and the service that get the password, and MUST say that everybody else with an account there keeps it. It MUST offer the same, as `settings-secret`, for a part whose administrator's password was changed at the service. It MUST offer giving the account for a plugin that is installed and whose administrator's account is not lemonfiber's as well, saying which version it brings, if any, and that nothing changes where the account is not taken; it MUST offer it wherever such a part is shown as closed or as somebody else's, and not only among the plugins. It MUST never show a value again and MUST keep none once it is sent. Where the service did not take it the app MUST say so and that nothing was changed, and where it could not be tried it MUST say that and never that it is wrong. Before a removal is agreed to, it MUST name each password or key that is kept and where its data is, and each of the operator's that is forgotten. A household member MUST NOT be shown any of this. |

## Notes

**What `plugins` carries for each row.** `GET /api/plugins` answers what is
installed, and `plugin-install`, `plugin-update`, `plugin-remove`, `plugin-run` and
`plugin-prove` answer what each came to, each rehearsed with `dry_run` and agreed by
its `offer` (`ARCH-R145`, `ARCH-R146`). A record that cannot be read is refused as
`PLUGIN-4` rather than answered with an empty list (`ARCH-R145`).

| Row | What `plugins` carries | Not carried |
|---|---|---|
| `N25-R1` | `install.changes` (`path`, `puts`), `install.proofs`, `install.overrides`, `install.contests` | — |
| `N25-R2` | `proofs[].came_to`, absent where nothing was asked; `verified.broke` and `verified.unsettled` apart | — |
| `N25-R3` | `install.recorded`, `install.proofs[].came_to`, `install.verified` | — |
| `N25-R4` | `install.reversed`: `reversed`, `left` with `because`, `noted` | — |
| `N25-R5` | `update`: `from`, `to`, `interrupts`, `install`, `stopped`, `restored`, `went_back` | — |
| `N25-R6` | `removal`: `interrupts`, `leaves` | — |
| `N25-R7` | `removal.removed` and `removal.went_back`, apart | — |
| `N25-R8` | `installed[]`: `from`, `version`, `revision`, `signed`, `declared.reviewed`, `declared.upstream`; `sources`, whether each source can still be fetched (`F5-R11`) | — |
| `N25-R9` | `install.recorded`, `removal.removed`, and `proofs[].came_to` absent on a rehearsal | A single flag saying a run was a rehearsal |
| `N25-R10` | `PLUGIN-4` where the record of what is installed cannot be read, never an empty `installed` (`ARCH-R145`) | — |
| `N25-R11` | `install.taking[]`: `service`, `shape`, `grants`, `devices`, `grouped`, `approval`; the same under `update.install`; `PLUGIN-26` where an approval is missing | — |
| `N25-R21` | `install.would.granted[]`: `credential`, `of`, `for`; the same under `update.install`; `PLUGIN-46` where a crossing secret names no capability | The line the yes approves for each grant: a pair and a privileged shape carry their `approval`, and a grant carries none |
| `N25-R22` | `installed[].granted[]`: `credential`, `of`, `for`, `at` | — |
| `N25-R23` | `credentials-revoke` with `plugin` and `credential`; `revoked`: `agreement`, `ended`, `grant`, `restarts`, `unrestarted`; `PLUGIN-47` where no such grant is held | — |
| `N25-R31` | `install.waiting[]`: `service`, `wants` (a `setting` with its `choices`, a `secret`, a `service`); the same under `update.install` | — |
| `N25-R32` | `install.secured`, absent where the guard held the credential at once, where no service is a guard and on every rehearsal; the same under `update.install` | — |
| `N25-R33` | `install.changes[].placeholders`: `secret`, `form`; the same under `update.install` | — |
| `N25-R34` | `update.reshipped[]`: `path`, `was`, `becomes` | — |
| `N25-R35` | `installed[].declared.secrets[].captured` | — |
| `N25-R36` | `plugin-install` and `plugin-update` take `signers`, each a PEM key or a keyless identity; `installed[].signed`, filled where the catalogue signed the plugin; `install.would.images[]`: `service`, `image`, `digest`, `provenance` (`signed` with `by`, `unproven` or `refused` with `why`), the same under `update.install`; `PLUGIN-54` where an image's signature verifies against none of them, `PLUGIN-55` where a key is neither | — |
| `N25-R37` | `installed[].images[]`: `service`, `image`, `digest`, `provenance` (`signed` with `by`, `unproven` or `refused` with `why`) | — |
| `N25-R38` | `install.would.granted[]` and the same under `update.install` gain `asks`, the plugin's service that asks, absent on a grant a secret asks; `plugin-install` and `plugin-update` take `declined`, each `<setting>@<plugin>`; `installed[].declined[]`: `credential`, `of`, `for`, `asks` | — |
| `N25-R39` | `grants[]` gain `state` (`granted` or `waiting`) and `asks`; `credentials-grant` with `plugin` and `credential`; `granted`: `agreement`, `grant`, `restarts`, `unrestarted`; `PLUGIN-47` where no such grant is held or waiting; `revoked` and every ended grant gain `held`, true, and `rotate`, the command that takes the copy back | — |
| `N25-R40` | `settings[]` and `settings[].choices[]` gain `description` | — |
| `N25-R42` | every grant gains `owner`, `service` or `operator`: `install.would.granted[]` and the same under `update.install`, `installed[].granted[]` and `installed[].declined[]`, `grants[]`, the `grant` of `granted` and of `revoked`, and every ended grant; `of` is carried where `owner` is `service` and absent where it is `operator` | — |
| `N25-R43` | `config` gains `consumers` on a landed change that replaced a credential handed on: each `consumer` and its `reach`, `updated`, `pending` with the `detail` that still has to happen, or `failed` with the `detail` why | — |
| `N25-R44` | `settings`: `entered` and `change` carry `starts` and `proved`, each `proof`, `of`, `establishes` and `came_to` (`passed`, `failed` with `faults`, `unproven` with `why`) | — |
| `N25-R45` | `settings`: `entered.stopped` and `change.stopped`, each a service | Which proof stopped which service: a proof that does not hold stops every service of its plugin the act started, so a stopped service is set beside the proofs of its plugin that did not hold. The mark `ARCH-R976` puts on a service in `status` |
| `N25-R46` | `settings`: `entered.unstopped` and `change.unstopped`, each `service` and `because` | The mark `ARCH-R976` puts on a service in `status` |
| `N25-R47` | `settings`: `entered.unasked` and `change.unasked`, absent where every owed proof was asked and what it came to kept | — |
| `N25-R48` | `installed[].owed`, each a proof's id; `install.would.owed`, the same under `update.install`; the title and service of a declared proof from `installed[].request_proofs` and `installed[].run_proofs` | A title for the proof that asks a service to speak its contract, which no declared proof carries |
| `N25-R49` | `lifecycle` and `update`: `claimed` (each a `Wiring`), `opened` (each a `Wiring`), `unowned` (`service`, `name`, `standing`, `why`, `remedy`), `unclaimed` (`service`, `adapter`, `why`), `unchecked` (`service`, `adapter`, `why`), `proved`, `stopped`, `unasked`, `unstopped`; `settings`: `entered.claimed`, `change.claimed`, `entered.opened`, `change.opened`, `entered.unowned`, `change.unowned`, `entered.unchecked`, `change.unchecked`; `status.unowned`; `seed.unstopped`, `reset.unstopped`, `reset.not_put_back` (each a `Wiring`), and `left` on a connection `restarted`; `LIFE-18` where a first start could not claim a part and stopped it, `LIFE-19` where it could not stop it | Which service an unclaimed part was started with: the stack names the services it stopped, not what started them |
| `N25-R50` | | How the readings name a plugin that needs the approval, apart from `approvals`, with its services and the capability each needs; and whether an installed plugin has it |

## Related

- [N1](n1-companion-app.md) — parity, and what the app may claim
- [N5](n5-connecting-the-stack.md) — the catalogue, and installing
- [N20](n20-what-a-plugin-may-send.md) — what a plugin may send, and may never run
- [N6](n6-taking-a-copy.md) — what a reversal owes, and a rehearsal's label
- [N11](n11-the-record.md) — the record every change is journalled in
- [F3](../f-extensibility/f3-stack-manifests.md) — who is named as signing a plugin's images
- [F5](../f-extensibility/f5-plugin-catalogue.md) — the catalogue and what vouches for a plugin
- [F6](../f-extensibility/f6-plugin-lifecycle.md) — the plugin lifecycle
- [F14](../f-extensibility/f14-every-part-is-a-plugin.md) — the one privileged shape, and approving it
