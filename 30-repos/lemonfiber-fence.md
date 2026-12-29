# Repo: `lemonfiber-fence`

**Status:** Accepted

The image of the fence: a small container that holds a fenced service's network namespace
and refuses every connection that service opens to a private address. One Dockerfile and
the program that installs the rules.

**Implements:** `ARCH-R236`, `ARCH-R363`, `ARCH-R435`, `ARCH-R949`, `ARCH-R1050`, and the reading of the render group `ARCH-R237` asks for. Its place in the organisation is
[an image lemonfiber builds](README.md#an-image-lemonfiber-builds-has-a-repository-of-its-own).

---

## What this repo is

The source of `ghcr.io/lemonfiber/fence`, which lemonfiber runs beside each service that
declares [`network.fenced`](../20-architecture/contracts/plugin-manifest-service-network.md#fenced-from-every-private-address--networkfenced).
At start it installs nftables rules in the namespace it holds and reports healthy once
every rule is in place. The rules refuse new connections to each range the core's
`lemonfiber-outward` classes as internal, read from that crate, to every IPv6 range whose
addresses carry an IPv4 one, and to each address of the engine's host lemonfiber hands it. They pass the
engine's resolver on port 53 and the answers to connections other services opened. It
then holds the namespace and does nothing else. It exits, and so reports unhealthy, where
it is handed no host address or any rule cannot be installed, so the service behind it
never starts unfenced.

Run as `fence stack`, beside a service held inside the stack or a container
`lemonfiber plugin record` serves, it holds the opposite rules: only what is inside the
namespace's own networks passes, and it answers the namespace's DNS questions itself. The
recorder hands it `LEMONFIBER_FENCE_REPORTED=refusals`, under which it writes
`fence: refused question <name>` and `fence: refused connection <address> <port>` on
standard error for each question and connection it refuses and exits where it cannot read
the kernel's log of them, and `LEMONFIBER_FENCE_PASSES`, each stand-in the run answers as
`<name>:<port>` or `<name>:<port>:<answered>`, read once from its own `/etc/hosts` at
start, which it lets a new TCP connection through to on that port alone, carried to
`<answered>` where one is named. A name may be `*.<suffix>`: the fence answers a question
for the address of any name one label beneath that suffix itself, with what its hosts file
gives `*.<suffix>`, so a stand-in answers for a name the service makes from its own
address. Handed `LEMONFIBER_FENCE_DISCOVERY`, entries `udp:<address>:<port>` and
`igmp:<address>` within `224.0.0.0/24`, `239.255.255.250` and `255.255.255.255`, it drops
exactly those packets, the link-local discovery the service's manifest declares, without
reporting them (`ARCH-R959`). `fence nftables reported` asks whether the engine's
containers hold those rules (`ARCH-R947`, `ARCH-R949`).

Run as `fence addresses`, it prints each address of the host whose network it is on, one
to a line, and installs nothing. lemonfiber runs it that way on the host's network, with
every capability dropped, to learn the addresses it then hands each fence.

Run as `fence render-group`, it prints the id of the group that owns the host's render
device under `/dev/dri`, or nothing where there is none, and installs nothing. lemonfiber
runs it that way with the host's `/dev/dri` mounted read-only and every capability
dropped, to learn the group it adds to a service taking `render`.

Run as `fence ask <method> <port> <path>`, it asks `127.0.0.1` at that port on that path,
follows no redirect, reads at most 64 KiB of the answer and prints its status, its
`content-type` and its body, and installs nothing. lemonfiber runs it that way in a
throwaway container joined to the network namespace of a service that publishes no port,
with every capability dropped and a read-only root, to ask that service's request proofs
(`ARCH-R430`).

Run as `fence wait <port> <resolver> <program> <argument>...`, it holds no rules: it
stands ahead of the program of a service that runs inside another's network. It waits
until the guard answers on that port, `-` naming none, and until the kernel refuses one
byte sent out of each Ethernet interface of the network, over IPv4 and IPv6, to a
documentation address; only rules in that network make the kernel refuse it, and only
the guard may set any. Over IPv6, an interface with no route out counts as refused; one
whose address the kernel is still trying out has to be refused as any other. Told to
stop while it waits, it ends at once. Then it becomes the program, with the same process
id, user, environment and capabilities. Where that does not come within 60 seconds it
starts nothing, says why on standard error and exits with 1. The image also holds the
program alone at `/lemonfiber/fence`, which fills the volume lemonfiber mounts in those
services (`ARCH-R236`, `ARCH-R363`).

`fence wait` takes a second word after the port: `no-resolver` where the guard ends by
refusing the engine's own resolver, which is then waited for too, and `-` where it does
not. Run as `fence resolver`, it sends one byte to the engine's resolver at `127.0.0.11`
and prints `refused` where the kernel refuses it and `open` and why where it does not,
and installs nothing. lemonfiber runs it that way in a throwaway container joined to a
VPN guard's network, with every capability dropped, to learn whether the guard ran the
last rules it was handed (`ARCH-R1050`).

## What it holds, and what it does not

| Holds | Does not hold |
|---|---|
| One Dockerfile, from a base image pinned by digest | Any plugin's manifest, recordings or adapter |
| The program that installs the rules and holds the namespace | Any credential |
| Tests that start it and prove each range refused and the resolver passed | The ranges themselves, which are `lemonfiber-outward`'s, at the core commit the train releases it with |

## Releasing

It is on the release train, as every image lemonfiber builds for the stack is
([the train's two steps](../70-operations/releasing.md#the-trains-two-steps), `OPS-R94`).
Its `release` workflow calls spec's `rust-service-release` with `pins: bundle`, because no
plugin's manifest declares the fence. Every commit on `main` publishes a commit image under
`main-<commit>`, and `bundle-image-pin` moves the bundle's `[fence]` table to it, writing
the table where the bundle holds none, on one rolling pull request in
`lemonfiber-plugins`. A tag the train cuts publishes the tag, and the same pull request
moves the table to the image it published, which the core's release requires
(`OPS-R94`). Each image is built for `linux/amd64` and `linux/arm64` under one
index, with a software bill of materials and a provenance attestation. Its entry in
`repos.toml` carries `service = "fence"`, which is how the train knows it.
