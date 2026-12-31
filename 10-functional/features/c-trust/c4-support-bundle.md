---
id: C4
title: Support bundle
kind: feature
area: C
audience: operator
status: accepted
maturity: building
labels: [verification, security]
relates: [A7, B4, C1, G8]
---

# C4 — Support bundle

**Status:** Accepted · **Audience:** Operator · **Area:** C — Trust & correctness

---

## Purpose

Let an operator ask for help without leaking their credentials.

When something is wrong beyond their ability to diagnose, they post on a forum or
open an issue. What they need to share is genuinely sensitive: configuration
containing API keys, logs containing indexer URLs with keys embedded, VPN
settings. What they actually do is screenshot a terminal, or paste a config file
having removed the parts they *recognised* as secret.

That last part is the problem. Nobody reliably spots every secret in a
40-line config, and the ones people miss — an API key inside a query string in a
log line — are the ones that matter.

## Behaviour

### One command produces one shareable file

Diagnostics results, service versions, platform details, sanitised configuration
and recent logs — collected, redacted, and written to a single archive.

### Settings go through an allow-list, free text through a search

A deny-list redacts patterns known to be secret and leaks anything unanticipated. An
**allow-list** emits only what is known to be safe and redacts everything else by
default. Settings have names, so they go through one: a setting that did not exist when
the list was written is redacted the day it appears, and the cost of being wrong is a
missing diagnostic field rather than a published credential.

A log line or a finding is a sentence and has no names for a list to work from. There,
what reads as a credential is found and replaced: a value named as one, the query of an
address, anything shaped like a key. The scan before writing ("Redaction is verified")
reads all of it once more.

What neither catches is a credential that nothing marks as one, and everything that is
not a credential. A log can say who watched what, on which device and from which
address, and those can stay. So the bundle says it, before it is made and on its first page,
and the operator reads it before anybody else does.

### The names lemonfiber knows are replaced

A log can say who watched what, on which device. Lemonfiber knows many of those names:
it keeps what was asked for, who asked and which devices it let in, and the stack's
media server knows the members. Each becomes a stand-in such as `<member-1>` or
`<title-4>`, the same one wherever the value stands, so somebody helping can still
follow one title through three services' logs.

A name can also be an ordinary word. A member called Will, or a film called Lost, must
not turn "the connection will be lost" into nonsense, so such a value is replaced only
where the line shows that it is a name.

What can stay is a title only a service holds, somebody who is not a member, and a name
used as an ordinary word. The bundle says so, and the operator reads it before anybody
else does.

### Redaction is consistent, not destructive

A redacted value is replaced by a stable placeholder derived from it, so the same
key reads identically everywhere in the bundle. Someone helping can see that two
services reference the same key without ever seeing the key.

```
indexer_api_key: <redacted:a3f1>
...
GET /api?apikey=<redacted:a3f1>&t=search
```

That preserves the diagnostic signal — *are these the same key?* — which naive
redaction destroys.

### The operator can inspect before sharing

The bundle is written locally and never transmitted anywhere. Its contents are
listable and readable. Nothing leaves the machine unless the operator sends it.

### Redaction is verified

Before writing, the bundle is scanned for anything resembling a known credential.
Any hit is a hard failure, not a warning: the bundle isn't written.

This is a belt-and-braces check on both — the one place where a bug
costs the operator a published secret.

### A finding is named by its code

The diagnosis in a bundle gives each finding its code beside its title, wherever the
finding carries one ([G4](../g-ux/g4-error-model.md)). A person helping works from the
code: it is the stable handle an answer is searched for by, and the one thing two
people reading two different screens can be sure they are both looking at.

### Bounded and predictable

Logs are truncated to a useful recent window rather than shipping gigabytes. The
size is stated before writing.

## States

| State | Meaning |
|-------|---------|
| `collecting` | Gathering |
| `redacting` | Applying the allow-list, and the search of the free text |
| `verifying` | Scanning for residual secrets |
| `ready` | Written locally; contents listable |
| `blocked` | Verification found a residual secret; nothing written |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| Verification finds a residual secret | **Do not write the bundle.** Report which source produced it. Failing closed is the only acceptable behaviour. |
| A service log embeds a key in a URL | Redact query parameters wholesale unless allow-listed. |
| Config file in an unrecognised format | Include it only if entirely allow-listed; otherwise note its presence and exclude its contents. |
| Operator wants a field that's redacted | Permitted with explicit per-field consent, and the bundle marks that it contains a revealed secret. |
| Bundle would be very large | State the size and offer to reduce the log window. |
| Diagnostics cannot run | Collect what's available; note what's missing. A bundle from a broken system is exactly when it's needed. |
| Docker unreachable | Collect filesystem and configuration only; state the limitation. |
| Media filenames are sensitive | Offer to redact filenames. Some operators consider their library contents private. |
| Bundle contains the household's hostname, domain or LAN address | Replaced where lemonfiber knows it (`C4-R17`). |
| The media server does not answer, or cannot be asked who its members are | The bundle is made without its members' names replaced. Its first page says so and why, and names the update that helps where one is on offer (`C4-R18`). |
| Operator shares an old bundle | Bundles are timestamped and carry the lemonfiber and stack versions. |
| Insufficient disk to write | Report before collecting rather than failing partway. |
| A plugin is installed | The bundle records which plugins, from where, at what version, and whether each was reviewed. That is the most useful thing it can say about a stack that no longer matches the bundled one. |
| A plugin holds configuration that would help | Withheld, and said to be withheld, naming the plugin. Settings go through an allow-list (`C4-R2`), the allow-list is first-party, and an allow-list extended on the strength of an untrusted manifest is a deny-list wearing a hat. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **C4-R1** | A support bundle MUST be produced by a single command into a single local file. |
| **C4-R2** | Every setting a bundle holds MUST be redacted through an allow-list: one not explicitly allowed MUST be replaced. In all other text it holds, log lines and findings among them, a value named as a credential, the query of an address and whatever has the shape of a key MUST be replaced. The bundle MUST say, before it is written and on its first page, that what stays can hold a password nothing marks as one, titles, names of people and devices, and addresses, and MUST NOT claim to replace more than it does. |
| **C4-R3** | Redacted values MUST be replaced by a stable placeholder derived from the value, so identical secrets are identifiable as identical. |
| **C4-R4** | The bundle MUST be scanned for residual credentials before writing. |
| **C4-R5** | If verification finds a residual credential, the bundle MUST NOT be written, and the source MUST be named. |
| **C4-R6** | The bundle MUST NOT be transmitted anywhere automatically. |
| **C4-R7** | Bundle contents MUST be listable and readable by the operator before sharing. |
| **C4-R8** | Revealing a redacted field MUST require explicit per-field consent and MUST be marked in the bundle. |
| **C4-R9** | Log inclusion MUST be bounded to a stated recent window. |
| **C4-R10** | Bundle size MUST be reported before writing. |
| **C4-R11** | The bundle MUST be producible when diagnostics cannot fully run, noting what is missing. |
| **C4-R12** | The bundle MUST record lemonfiber version, stack version and creation time. |
| **C4-R13** | Media filename redaction MUST be offered. |
| **C4-R14** | Insufficient disk space MUST be detected before collection begins. |
| **C4-R15** | A bundle MUST record which plugins are installed, with origin, version and whether each was reviewed. It MUST NOT collect a plugin's own configuration, and MUST say that it was withheld and why, naming the plugin. |
| **C4-R16** | The diagnosis a bundle holds MUST give each finding's code beside the finding, wherever the finding carries one. |
| **C4-R17** | In every free text a bundle holds, log lines and findings among them, the bundle MUST replace each value that a record of lemonfiber's own, or the media server of its stack for its members, holds as the name of a member or of somebody invited, the name of a device or an alert endpoint, the title or the maker of something asked for, cleaned up or played, or an address or the domain the household reaches this machine at. A stand-in MUST name the kind and a number and nothing else, MUST be the same for the same value throughout one bundle, and MUST be numbered in the order the values are met. Credentials MUST be replaced first. A value MUST be found by whole words, whatever their case, their accents and the punctuation that joins them, the longest first; an address MUST be found only as it is written. In a script written without spaces between its words, or with endings joined to them, as Chinese, Japanese, Korean and Thai are, a value MUST be found wherever its characters stand in a row. A value of common words or digits only, or of fewer than four letters, where a character of such a script counts as two, MUST be replaced only where the text shows it is a name: between quotes or brackets, after a label, in a name of several words written with its capitals or joined without spaces, for a title before a year or an episode, or for an address in a link or before a port. Where the operator asks to have media filenames shown (`C4-R13`), titles MUST stay as they are, and the bundle MUST say, before it is written and on its first page, that filenames and titles are shown. |
| **C4-R18** | Finding what to replace under `C4-R17` MUST NOT ask anything outside this machine, MUST wait no longer than 5 seconds for the media server, and MUST NOT keep a bundle from being made: where a record cannot be read, the bundle's first page MUST name the kind that may not all have been replaced, and where the media server named no member, it MUST say so, why, and what the operator can do about it where there is something. Nothing in a bundle may tell which record a value came from. A bundle MUST NOT hold a list of what it replaced, and MUST say, before it is written and on its first page, what is replaced and what can still be in it. |
| **C4-R19** | By default a support bundle MUST leave out whole the log of every service that fills a capability dealing with the people of the household: the media server, the service that holds the accounts, the one behind the invitation page, the request service, whatever records or shows what is played, whatever sends notifications, and the proxy, the stream guard and the household's door, each with its adapter. It MUST leave out in the same way the log of a service that is not first-party and fills no capability lemonfiber knows, since nobody can tell what it holds. Which capabilities those are MUST stand in one list, judged by the capability a service fills and never by its name, and a capability added to the vocabulary MUST be put on that list or named as left off it. From every other log it holds, a bundle MUST leave out each line about what is played. What lemonfiber itself puts in, its journal and its own log among it, MUST hold no name, title or address of a person's (`C4-R17`). The operator MUST be able to add a log that was left out, one at a time and by naming it, and MUST be told before that what it may hold. The first page MUST name each log that was left out and each that was added. |

## Related

- [A7 Credential management](../a-getting-started/a7-credential-management.md) — what must never appear
- [C1 Diagnostics](c1-diagnostics.md) — the primary content
- [B4 Log viewing](../b-running/b4-logs.md) — shares the redaction rules
- [G8 Privacy stance](../g-ux/g8-privacy.md)
