---
id: B6
title: Controlling a stack on another machine
kind: feature
area: B
audience: operator
status: accepted
maturity: building
labels: [cli, network]
relates: [B2, C6, G1]
---

# B6 — Controlling a stack on another machine

**Status:** Accepted · **Audience:** Operator · **Area:** B — Running it

---

## Purpose

Many operators don't run this on the machine they sit at. The stack lives on a
NAS, a mini-PC or a home server; the operator works from a laptop.

The requirement is modest — reach the stack from elsewhere on the home network —
and the temptation is to over-build it into a client/server protocol with its own
authentication and transport. That would be a large new attack surface for
something a browser already solves.

**Scope is LAN only.** Access from outside the home network is deferred past 1.0
(see [B7 note](../README.md#b--running-it)).

## Behaviour

### Primary path: the web UI, reachable on the LAN

lemonfiber runs **on the machine hosting the stack**. Its web UI is normally
bound to loopback; binding it to the LAN is an explicit opt-in.

```
on the server:
  $ lemonfiber ui --bind lan
  ✗ refusing: LAN binding requires authentication

  $ lemonfiber auth set
  $ lemonfiber ui --bind lan
  ✓ http://nas.local:7171

from the laptop: open a browser.
```

**LAN binding cannot be enabled without authentication configured.** This is a
hard refusal, not a warning — the failure mode is an unauthenticated control
surface for the whole media stack, reachable by every device on the network
including ones the operator doesn't administer.

### Secondary path: a remote Docker context

For operators who prefer the CLI, lemonfiber honours Docker's own remote-host
mechanisms — `DOCKER_HOST`, or a named Docker context, typically over SSH. No new
credentials: it reuses SSH keys the operator already has.

An engine at an `ssh://` endpoint is reached the way the Docker command line
reaches one, on every platform: lemonfiber runs the system `ssh` client (the
OpenSSH client that ships with Windows, found on `PATH`), which runs
`docker system dial-stdio` on the remote host, and speaks the Engine API over that
program's standard input and output. The program and each argument are passed
apart, never through a shell. The destination is the endpoint's user, host and
port, given as `-l` and `-p` and after `--`, and the remote command is that fixed
one: nothing else from the endpoint reaches the command line. `ssh` runs in batch
mode, so it never prompts, and with the operator's own configuration, agent and
known hosts: lemonfiber handles no key or password, and host-key checking stays
whatever the operator's configuration makes it. An endpoint carrying a password, a
path, a query or a fragment, or a user or host that an ssh destination cannot be,
is refused naming the endpoint before anything runs, as is a machine with no `ssh`
program; a connection that fails carries what `ssh` wrote on its standard error.

### The remote-path trap, handled explicitly

With a remote Docker host, **compose files and bind-mount paths resolve on the
remote machine, not the local one**. `lemonfiber up tv` from a laptop looks for
stack files on the server.

Unhandled, this produces a baffling error naming a path that exists perfectly
well on the machine the operator is sitting at. lemonfiber therefore detects a
remote context and:

1. Verifies the stack files exist on the remote host.
2. Refuses with an explicit explanation if they don't.
3. States, in status output, which host is being operated on.

That last point matters generally: when a remote context is active, **every
command must say which machine it affects**. Stopping the wrong stack because the
shell had a context set is an easy and unpleasant mistake.

### Whichever path, the stack runs in one place

lemonfiber does not orchestrate services across multiple machines. A stack lives
on one host; this feature is about *reaching* it.

## States

| State | Meaning |
|-------|---------|
| `local` | Operating on the local Docker daemon; UI on loopback |
| `lan-served` | Web UI bound to the LAN with authentication configured |
| `remote-context` | Operating a remote Docker daemon via context or `DOCKER_HOST` |
| `remote-unverified` | Remote context active but stack files not confirmed present |
| `refused` | LAN binding requested without authentication |

## Edge cases

| Situation | Behaviour |
|-----------|-----------|
| `--bind lan` without auth configured | Refuse, and explain how to configure authentication. Never bind with a warning. |
| Remote context set, stack files absent remotely | Refuse before running anything, naming the host and the expected path. |
| Remote context set unnoticed | Every command's output names the target host. |
| Server hostname unresolvable from the laptop | Report a name-resolution failure distinctly from a connection refusal. |
| SSH key not accepted | Report it as an SSH authentication failure with the host named — not as "Docker unavailable". |
| Remote host key unknown or changed | `ssh` refuses in batch mode and its own words are reported; lemonfiber never accepts a host key on the operator's behalf. |
| `ssh://` endpoint with a path, query, fragment or password, or a host beginning with `-` | Refuse before running anything, naming the endpoint (credentials withheld). |
| No `ssh` program on this machine | Refuse, naming `ssh`. |
| Docker API version mismatch between hosts | Detect at connect and report both versions. |
| Two operators using the web UI at once | Serialise lifecycle operations; show that another operation is in progress. |
| Session over an unencrypted LAN connection | State plainly that traffic is unencrypted HTTP on the local network, and that credentials traverse it. Do not imply TLS where there is none. |
| Laptop sleeps mid-operation | The operation continues server-side; on reconnect the UI shows the outcome. |
| A media server lemonfiber does not run | Shown as the operator's own; lemonfiber does not start or stop it (`B2-R15`). |
| Auth configured then removed while LAN-bound | Immediately revert to loopback and state why. |

## Acceptance criteria

| ID | Requirement |
|----|-------------|
| **B6-R1** | The web UI MUST bind to loopback by default. |
| **B6-R2** | LAN binding MUST be an explicit opt-in and MUST be refused unless authentication is configured. |
| **B6-R3** | Removing authentication while LAN-bound MUST immediately revert to loopback binding. |
| **B6-R4** | lemonfiber MUST honour `DOCKER_HOST` and named Docker contexts. |
| **B6-R5** | With a remote context active, lemonfiber MUST verify stack files exist on the remote host before executing any lifecycle operation. |
| **B6-R6** | With a remote context active, every command's output MUST name the host being operated on. |
| **B6-R7** | Name-resolution failure, connection refusal and SSH authentication failure MUST be reported distinctly. |
| **B6-R8** | Concurrent lifecycle operations from multiple clients MUST be serialised. |
| **B6-R9** | When serving over unencrypted HTTP, lemonfiber MUST state that the connection is not encrypted. |
| **B6-R10** | lemonfiber MUST NOT orchestrate services across more than one host. |
| **B6-R11** | Docker API version mismatch MUST be detected at connection and MUST report both versions. |
| **B6-R12** | Client disconnection MUST NOT abort a server-side operation already in progress. |
| **B6-R13** | An engine at an `ssh://` endpoint MUST be reached on every platform by running the system `ssh` client, in batch mode and with the operator's own configuration, with `docker system dial-stdio` as the remote command and the Engine API spoken over its standard input and output; the program and each argument MUST be passed apart and never through a shell, the destination's user, host and port MUST be passed as `-l`, `-p` and after `--`, and lemonfiber MUST NOT handle an SSH key or password or weaken host-key checking. |
| **B6-R14** | An `ssh://` endpoint carrying a password, a path, a query or a fragment, a host or user that begins with `-` or holds whitespace, a control character or anything else an ssh destination does not allow, or a port that is not a number, MUST be refused naming the endpoint before anything runs; a machine with no `ssh` program MUST be refused naming it; a connection that fails MUST carry what `ssh` wrote on its standard error, withheld like any other output, and the `ssh` process MUST be ended and reaped on every path. |
| **B6-R15** | A run that wires the services to each other MUST hold the stack while it changes anything, as a lifecycle operation does (`B6-R8`), and MUST read again what it is about to change whenever it held the stack anew. An operation waiting for the stack MUST say what it waits for, and MUST NOT be refused while the one that holds it still makes progress. |
| **B6-R16** | Where lemonfiber stops a program it started before that program ended by itself, for a job that was ended, a time limit or a cancelled command, it MUST stop everything that program started too before it gives the stack back (`B6-R8`). Where it cannot prove that all of it ended, it MUST NOT give the stack back, and the claim on the stack MUST name each process that may still run, by its id and start time. The next operation MUST look at those first and MUST take the stack by itself once none of them runs; an id that now belongs to a process with another start time counts as ended. Where the run that held the stack has gone without giving it back, the next operation MUST look for what that run had started and still runs, and MUST treat what it finds as named by the claim, but for a connection kept open; where it could not look at every process, it MUST say that something may still run, unless the machine has restarted since. While one still runs, the refusal of an operation, the doctor and `status`, as `left_running` with each one's id, start time and name, MUST name it, and the refusal MUST name `--force` on the command line. lemonfiber MUST NOT stop what a program that ended by itself left running, nor a browser it opened for the operator; on Windows, what such a program left running ends when lemonfiber itself ends. It MUST NOT stop a process of another user unless the program it stops started that process, directly or further down. Where the platform does not tell which program a process came from, the claim MUST say no more than was proved. On a Mac whose system protection is on, one of Apple's own programs that runs on after the program that started it ended cannot be told apart from one macOS started itself: it is not named, and MUST NOT keep the stack held. On a Mac, what the program it stops started as another user, as through `sudo`, cannot be told apart from anything else that user runs: it is neither stopped nor named, and MUST NOT keep the stack held. |
| **B6-R17** | A plugin install, update and removal, and a change of a setting, MUST each hold the stack while they change anything, as a lifecycle operation does (`B6-R8`). What `B6-R15` asks of reading again, and of an operation that waits, MUST hold for each of them. A reading and a rehearsal MUST hold nothing. |

## Related

- [C6 Web UI security & binding policy](../c-trust/c6-web-security.md) — the authentication model
- [B2 Lifecycle control](b2-lifecycle.md) — the operations being issued remotely
- [G1 Interface tiers](../g-ux/g1-interface-tiers.md) — the web UI itself
- [ADR-0008 Hybrid Docker access](../../../00-overview/decisions/0008-hybrid-docker-access.md)
