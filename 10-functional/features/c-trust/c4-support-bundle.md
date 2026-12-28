---
id: C4
title: Support bundle
kind: feature
area: C
audience: operator
status: accepted
maturity: shipped
shipped: 0.18.0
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

Diagnostics results, service versions, platform details, sanitised
configuration, recent logs, and remediation history — collected, redacted, and
written to a single archive.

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
address, and those stay. So the bundle says it, before it is made and on its first page,
and the operator reads it before anybody else does.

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
| Bundle contains a hostname or LAN IP | Allow-listed as safe by default; offer to redact for the cautious. |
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

## Related

- [A7 Credential management](../a-getting-started/a7-credential-management.md) — what must never appear
- [C1 Diagnostics](c1-diagnostics.md) — the primary content
- [B4 Log viewing](../b-running/b4-logs.md) — shares the redaction rules
- [G8 Privacy stance](../g-ux/g8-privacy.md)
