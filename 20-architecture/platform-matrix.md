# Platform matrix

**Status:** Accepted

Where the three platforms genuinely differ, and what lemonfiber must do about it.

Most cross-platform work is trivial — paths and line endings. The differences
below are not: each one changes behaviour, and getting any of them wrong produces
a silent failure rather than an error.

---

## The four environments

Three operating systems, but **four** environments, because Linux has two Docker
deployments that behave differently:

| Environment | Docker | Detection |
|-------------|--------|-----------|
| **macOS** | Docker Desktop (VM + VirtioFS) | `cfg!(target_os = "macos")` |
| **Linux native** | Docker Engine directly | Linux, no Desktop context |
| **Linux Desktop** | Docker Desktop (VM) | Linux, Desktop context reported by daemon |
| **Windows** | Docker Desktop (WSL2) | `cfg!(target_os = "windows")` |

Linux-native versus Linux-Desktop matters because file ownership is real in one
and mapped in the other — so `PUID`/`PGID` is load-bearing in one and cosmetic in
the other.

Rootless Docker is not supported. Inside its containers the operator is user 0, and any
other user is somebody else on the machine, so a service that runs as the operator's own
number cannot write its own files (`ARCH-R1027`).

The core has the four environments and does not detect the fourth: it never asks
the daemon for a Desktop context, so every Linux machine is read as Linux native
(`ARCH-R27`).

## The matrix

| Concern | macOS | Linux native | Linux Desktop | Windows (WSL2) |
|---------|-------|--------------|---------------|----------------|
| **Hardlinks** | ✅ APFS/HFS+ | ✅ ext4/btrfs/xfs | ✅ | ⚠️ **only inside WSL2** |
| **Jellyfin HW transcode in Docker** | ❌ | ✅ `/dev/dri` or NVIDIA | ✅ | ❌ |
| **`host.docker.internal`** | ✅ built in | ❌ **needs `host-gateway`** | ✅ | ✅ |
| **PUID/PGID** | cosmetic | **real** | cosmetic | cosmetic |
| **Docker autostart at login** | ❌ **manual** | ✅ systemd | ❌ manual | ❌ **manual** |
| **Docker API transport** | Unix socket | Unix socket | Unix socket | **named pipe** |
| **Bind-mount performance** | VirtioFS, good | native | VirtioFS | poor across the boundary |
| **`/dev/net/tun` for VPN** | ✅ | ✅ | ✅ | ✅ |

## The five that actually bite

### 1. The Windows data-root boundary

Docker Desktop on Windows runs via WSL2. A bind mount from a Windows path
(`C:\Media`) crosses the drvfs/9p translation layer, where **hardlinks do not work
correctly** and I/O is slow.

So on Windows the data root must live **inside** the WSL2 filesystem. This is not
a preference — the entire import model
([ADR-0006](../00-overview/decisions/0006-single-data-mount.md)) depends on it.

lemonfiber detects the boundary crossing during setup and explains it in
consequences rather than in filesystem terminology (`C5-R14`).

### 2. Hardware transcoding is a Linux-only Docker capability

The common claim "Docker means no hardware transcoding" is **false on Linux**,
where `/dev/dri` passthrough or the NVIDIA runtime works fully.

It's true on macOS and Windows, where the VM cannot reach the encoder.

Somebody whose media server encodes in hardware outside Docker connects it as their own
([somebody's own media server](somebodys-own-media-server.md)).

### 3. `host.docker.internal` doesn't exist on native Linux

It's a Docker Desktop convenience. On native Linux Docker it must be added
explicitly:

```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

Without it a container cannot resolve the name, and nothing in any log explains why.
lemonfiber builds no address on it: it proves the one the operator gives (`ARCH-R1061`).

### 4. Autostart differs three ways

The [reboot hole](../10-functional/features/b-running/b8-autostart.md):

| Platform | What must happen |
|----------|------------------|
| **macOS** | Docker Desktop set to open at login — **off by default** |
| **Linux native** | `docker.service` enabled — usually already true |
| **Linux Desktop** | Docker Desktop at login — off by default |
| **Windows** | Docker Desktop at login, WSL2 up first — off by default |

On three of four environments, the default is that **nothing comes back after a
reboot**, with no error anywhere. Container restart policies don't help, because
the daemon itself isn't running.

lemonfiber verifies the setting rather than assuming it, and reports
`enabled-unverified` where it cannot confirm (`B8-R3`, `B8-R4`) — the state where
an operator *believes* they have autostart and doesn't.

### 5. PUID/PGID flips from cosmetic to load-bearing

On Docker Desktop, file ownership is mapped by the VM's sharing layer and these
values change nothing observable. On native Linux Docker, they determine who owns
every file the stack writes — and getting them wrong produces permission failures
far from their cause.

So the wizard asks **only on native Linux** (`A2-R6`). Asking elsewhere would be
a question the operator cannot meaningfully answer, violating the rule that every
question must earn its place.

lemonfiber never chooses root as the user it gives a service (`ARCH-R233`), and refuses it as
one (`A2-R22`). A service whose
image chooses its own user (`user_mode = "image"`) runs as that one. Of those lemonfiber
ships, Audiobookshelf, Gluetun and Uptime Kuma start as root that way, since their images
name no user. For a plugin from elsewhere it depends on its image.
What lemonfiber makes for a service while it runs as root is handed to the user that service
runs as before it starts (`ARCH-R1019`). The directories
above it stay lemonfiber's own, as `ARCH-R981` asks.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R27** | lemonfiber MUST distinguish four environments, including Linux-native from Linux-Desktop. |
| **ARCH-R28** | On Windows, a data root outside the WSL2 filesystem MUST be detected and its consequence explained. |
| **ARCH-R29** | *Withdrawn: a media server the operator runs may be connected on every platform ([ADR-0073](../00-overview/decisions/0073-somebodys-own-media-server-is-connected-never-run.md)). The number is not reused.* |
| **ARCH-R30** | On Linux, `/dev/dri` presence MUST be detected and passthrough enabled where available. |
| **ARCH-R31** | *Withdrawn: a media server the operator runs may be connected on every platform ([ADR-0073](../00-overview/decisions/0073-somebodys-own-media-server-is-connected-never-run.md)). The number is not reused.* |
| **ARCH-R32** | Autostart MUST be configured per environment, and the prerequisite verified rather than assumed. |
| **ARCH-R33** | PUID/PGID MUST be requested only on native Linux Docker. |
| **ARCH-R34** | The Docker API transport MUST adapt to named pipes on Windows and Unix sockets elsewhere. |
| **ARCH-R35** | Platform detection MUST be a single component; per-platform behaviour MUST NOT be scattered through call sites. |
| **ARCH-R1019** | Where lemonfiber runs as root, each directory it makes beneath `config/` and `mounts/` to mount into a service, and what it writes in one, MUST belong to the user and group that service runs as (`ARCH-R233`; the operator's, where that writes it none), handed over before the service starts, and a start MUST hand over such a directory that is still root's with what lemonfiber made in it. It MUST hand over nothing a service wrote, MUST follow no link, and MUST refuse the start naming the path where a link stands at one. The data location MUST be handed over only where lemonfiber made it; the doctor MUST report one the services cannot write, with the command that cures it, whether or not `PUID` is set. A file only its owner may read MUST stay so. |
| **ARCH-R1026** | Where lemonfiber runs as root and writes in a directory another user owns, each file and directory it makes there MUST belong to that directory's user and group: lemonfiber's settings, records and secrets, its backups and the stack directory alike, save what `ARCH-R1019` gives to a service. The owner MUST be read from the directory as it was opened, and set through the handle of what was made, which MUST be made new and through no link, before it takes the name of the file it replaces. A file only its owner may read MUST stay so. lemonfiber MUST NOT change the owner of a file it does not write; the doctor MUST name each file of root's left in its own directories that belong to another user, with the command that gives it back, save that a file another name leads to as well MUST be named apart, with why and with no command, since giving it away gives away the file at that name. Root MUST NOT read, open to write or give away a file of root's that this run did not make in a directory of another user's, save to pack, into a backup, a file with one name in a service's own directory, and the backup's answer MUST say how many it packed. Such a file MUST be opened from the directory it was found in and through no link, so that a link in its place leads nowhere. lemonfiber's own configuration directory is no such directory, and a file with more than one name MUST stay out of the backup and MUST be named. Every other one root MUST refuse by name, saying whose directory it is in, to whom to give the file where lemonfiber left it there and to take it away where it did not, with no command that does either, since lemonfiber cannot tell which of the two it is. Where root fetches a plugin's source, it MUST do so in a directory only root can enter, and MUST install it from there, never copying it first to a place another user can write. Where lemonfiber does not run as root, or the directory is root's, nothing changes. Whoever runs it, git MUST read no configuration but what lemonfiber passes it when it fetches a plugin's source. |
| **ARCH-R1110** | Where an update of a plugin, or an install over data that is there, would have a service run as the operator's user, lemonfiber MUST first look inside every directory that service has for itself, and MUST refuse at the first thing in it that user does not own, naming it, before anything stops, also where lemonfiber runs as root. It MUST give the commands to type, in order: stop the service, hand over what is in those directories, and do the same again. Those commands MUST stay on one filesystem, MUST follow no link, MUST NOT hand over the media folder, and MUST leave a file with more than one name alone, which lemonfiber MUST name instead. The version that runs MUST go on running, and the doctor MUST say that the update waits for it. lemonfiber MUST hand nothing over itself (`ARCH-R1019`, `ARCH-R1026`). |
| **ARCH-R1027** | lemonfiber MUST NOT run a stack on a rootless Docker engine. Where the engine says it is rootless, a start MUST be refused before it writes, installs or starts anything, setup MUST say so before it asks its first question, and the doctor MUST report it; each MUST name rootless Docker as the cause and an ordinary Docker engine as the way out. Where the engine does not say whether it is rootless, a start MUST go on. |

**ARCH-R35** is the maintainability one: `cfg!` checks sprinkled across modules
are how a codebase becomes untestable on any single machine. One component
decides, everything else asks it — and it can be faked in tests, so all four
environments are exercisable from one laptop.

## Related

- [ADR-0006](../00-overview/decisions/0006-single-data-mount.md) · [ADR-0073](../00-overview/decisions/0073-somebodys-own-media-server-is-connected-never-run.md)
- [C5 Storage](../10-functional/features/c-trust/c5-storage.md) · [B8 Autostart](../10-functional/features/b-running/b8-autostart.md)
- [component-model.md](component-model.md) — where `platform` lives
