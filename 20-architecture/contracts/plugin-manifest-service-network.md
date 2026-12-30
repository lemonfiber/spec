# Contract: `plugin.toml` — whose network a service runs in

**Status:** Accepted

Part of the [`[[service]]` table](plugin-manifest-service.md): the four forms `network` takes,
and what lemonfiber writes for each. The requirements this page describes are listed with
the rest of the contract's, under [Requirements](plugin-manifest.md#requirements).

## Inside another service's network — `network.via`

```toml
network = { via = "network.egress-guard" }
```

Some services must have no network of their own. A torrent client inside the egress
guard's network namespace loses connectivity when the tunnel drops, rather than falling
back to the home address (`C2-R12`). `network.via` asks for that, by capability
(`ARCH-R236`):

- the service is written into the network namespace of the service that holds the
  tunnel: the filler, or where an adapter fills the capability, the upstream that adapter
  fronts, which takes the `egress-guard` shape. It has no network of its own;
- it starts only once that service reports healthy, one of the two start-order edges the
  format writes, the other a fenced service's on its fence. After a restart of its own
  the engine starts the two at once, so lemonfiber also holds the program back inside
  its container until the network refuses everything but the tunnel (`ARCH-R236`);
- the ports it declares are published on that service's entry, on its own tier, since a
  container with no network of its own publishes nothing;
- it is an ask of the capability, settled, shown and counted as every ask is, so choosing
  another egress guard moves the service inside the one chosen.

The capabilities a service may take `via` are a closed set, and it holds
`network.egress-guard` alone. A service may not take `via` a capability it provides.
Starting the service starts the capability's filler first and waits until it is healthy,
whatever profile the filler sits in. That is the one start-order edge allowed to cross a
profile (`B1-R14`), because the client and the guard are two plugins and so two profiles.

The client never learns the forwarded port from the guard itself: the core asks the
guard's filler for it over `network.egress-guard` every minute while the stack runs (from
the hosted `watch` loop, and from the dashboard's gather while a surface is open), when the
stack starts and after every diagnosis whose VPN check ran, and sets it on the client over
`download.torrent` when it changes ([capability-contracts](capability-contracts.md#the-forwarded-port),
`ARCH-R251`). No script is mounted into the guard, and no endpoint is opened for it.

## Inside the guard it fronts — `network.fronted`

```toml
[[service]]
id      = "wireguard-adapter"
speaks  = ["network.egress-guard@1"]
fronts  = "wireguard"
network = { fronted = true }
```

An egress guard that runs a control server, as Gluetun does, says over it whether its tunnel
is up, and its adapter asks it there. One that runs none, such as WireGuard's own tools, has
nobody to ask: what says the tunnel is up is the tunnel's interface, and only a process in
the guard's network namespace sees it. `network.fronted` puts the adapter there
(`ARCH-R919`):

- the adapter is written into the network namespace of the service it `fronts`, which takes
  the `egress-guard` shape, and has no network of its own;
- it takes no shape, no device and no kernel capability of its own: it reads the interface
  and sets nothing on it;
- it starts only once that service reports healthy, and its contract port is published on
  that service's entry, on the loopback interface alone, as every contract port is;
- it is not an ask: no capability is settled for it, since the service it sits in is its own
  plugin's.

`fronted` is allowed only on a service that speaks `network.egress-guard` and `fronts`
another, and only where the service it fronts takes the `egress-guard` shape. A service
cannot take `via` the capability it provides, which is why this is a placement of its own
rather than `via`. What the adapter answers from there is in
[capability-contracts](capability-contracts.md#whether-the-tunnel-is-up).

## Fenced from every private address — `network.fenced`

```toml
network = { fenced = true }
```

Some services fetch whatever address they are handed. A challenge solver drives a
browser to the page an indexer sits behind, and that browser follows redirects and loads
each resource the page names. An adapter can judge the address it is asked for, but not
where the browser goes next, so a page can lead it to the router, a NAS, another service
of the stack or a cloud's metadata address. `network.fenced` declares that, and
lemonfiber answers it with a fence rather than a check (`ARCH-R363`):

- **The fence is a container lemonfiber writes beside the service**, `<service>-fence`,
  from the `fence` image it pins. It holds the service's networks and published ports, and
  the service is written into its network namespace with none of its own, as a service
  taking `via` is.
- **At start the fence installs nftables rules in that namespace** and holds them. They
  refuse every new connection the service opens to each range lemonfiber's check on a
  name somebody else wrote refuses (loopback, the private and carrier-grade NAT ranges,
  link-local and metadata, the IETF, documentation and benchmarking ranges, multicast
  and reserved, IPv6 unique-local, link-local and site-local), read from the same list,
  to every IPv6 range whose addresses carry an IPv4 one (mapped, compatible, NAT64, 6to4
  and Teredo), and to each address of the engine's host lemonfiber hands it. Three things
  pass: every connection out of the namespace's own loopback interface to any address but
  `127.0.0.11`, which reaches nothing outside the namespace, so a service whose parts talk
  to each other over it runs; the engine's own resolver at `127.0.0.11` on port 53 alone,
  so names still resolve; and the answers to connections other services opened to it.
- **lemonfiber asks the engine for its host's addresses.** The host that matters is the
  one the engine's containers run on, which is not always the machine lemonfiber runs on:
  an engine can be reached over SSH, or run its containers in a virtual machine. So on
  every apply and every start lemonfiber runs the fence image's `fence addresses` once, in
  a throwaway container on the host's network with every capability dropped, a read-only
  root filesystem and no mount, and hands the fence what it answers. It may leave out an
  address the rules refuse without being handed it: one inside a range they refuse, or, for
  a fence holding its service inside the stack, one outside that fence's networks. Those
  change with every container that starts, and each change would have the fence created
  again. An address the host took since the last start is picked up by the next. Where the answer is empty, cannot be
  read or holds anything that is not an address, the fenced service does not start, and
  the start names why.
- **The fence refuses to start without the host's addresses.** A fence handed none could
  not refuse the host at an address no range covers.
- **The fence alone holds `NET_ADMIN`.** The service gains no privilege. Kernel
  capabilities belong to a process, so the service shares the namespace and cannot change
  its rules.
- **The service's program starts only once every rule is in place**, whoever starts the
  containers. lemonfiber waits until the fence reports healthy; the engine, after a
  restart of its own, does not, so the program is also held back inside its own
  container until the kernel refuses what the fence refuses (`ARCH-R363`). A fence that
  restarts alone leaves the service in a network that went away, where nothing passes in
  or out.
- **Where no fence can be written, the service does not start.** A service lemonfiber
  does not write a Compose entry for, or an engine whose containers cannot hold nftables
  rules, is refused at start. The refusal names the service and says why. Starting it
  unfenced is never the fallback.
- **The engine is asked before anything changes.** An `up`, a `switch` or a start at boot
  that would run a fenced service asks first whether the engine's containers hold the
  rules. Where they do not, a start that would install a part, or that would leave out a
  service already on this machine, is refused with nothing changed and what runs left
  running (`ARCH-R989`). The doctor asks the same as `services.fence`.
- **A service still running outside its fence is said to be.** A stack from a release that
  had no fences runs its services on networks of their own until a start creates them again,
  and a start of one service leaves the others as they are. Each such start names them, and
  the doctor fails for each until a start puts it behind its fence (`ARCH-R1005`).
- **A service that runs inside another's network loses it where the engine starts that other
  again by itself**, after a crash for one. Nothing gets out by that, and nothing gets in
  either: a torrent client then stands still behind a guard that is up. The next start puts it
  back, and the doctor names it until then (`ARCH-R1013`).

A guard that keeps a firewall reads the networks it is on when it starts. Gluetun is
one: it lets nothing new in from a network it joins later, so the torrent client behind
it would run and never answer the services that ask it on that network. Such a guard is
started again to join a network, with what runs inside it, and never only connected
(`ARCH-R1015`).

A service may not be both `fenced` and `via`, since each is a namespace of its own. Its
asks are settled and its networks joined as any service's are; the fence holds those
networks in its place.

## Held inside the stack — `network.internal`

```toml
network = { internal = true }
```

Some services have no business outside the stack at all. A dashboard asks the stack's
services whether they are up and draws a page; a page it is configured with, or a
widget it fetches, should never lead it to the router, the host or the internet.
`network.internal` declares that, and lemonfiber answers it with the same fence a fenced
service runs in, holding the opposite rules (`ARCH-R435`):

- **The fence is the one `network.fenced` writes**: `<service>-fence`, from the pinned
  `fence` image, holding the service's networks and published ports, alone holding
  `NET_ADMIN`, handed the engine's host's addresses on every apply and every start,
  healthy only once every rule is in place, its service's program held back until then,
  and refusing to start without the host's addresses.
- **Its rules pass only what is inside the stack.** A new connection the service opens
  passes to an address inside one of the namespace's own networks, save that network's
  gateway and every address of the engine's host, out of the namespace's own loopback
  interface to any address but `127.0.0.11`, and to the fence's own answer on port 53,
  and every other is refused, so the service reaches the services its asks join it to
  and resolves their names, and reaches neither the host, the network the host is on nor
  anywhere beyond it. The answers to connections others
  opened to it pass, so its published port and its proxy route answer.
- **lemonfiber asks the engine for the stack's networks.** It creates each network the
  namespace holds before the fence, asks the engine for each one's subnet and gateway,
  and hands them to the fence, so the rules name the subnets the engine actually gave
  rather than a guess. A network created again may be given another subnet, so the fence
  is created again with it. Where the engine names no subnet and gateway for one of them,
  or the answer cannot be read, the service does not start and the start names why; the
  fence refuses to start without them.
- **Only the stack's own names resolve.** The engine's resolver forwards a name it does
  not hold to the resolvers beyond the host, so a question it is asked is a way out of the
  stack. The fence answers the namespace's questions itself: it passes to the engine's
  resolver a question for the name of a service on one of the namespace's networks, which
  lemonfiber hands it, and answers every other refused without passing it on. Nothing in
  the namespace but the fence reaches the engine's resolver: the fence's own questions
  leave from sockets carrying a mark, which only a holder of `NET_ADMIN` or `NET_RAW` can
  set, so no container sharing the namespace but the fence holds either: the service
  never takes a shape granting one, and never provides a capability another service runs
  inside the network of.
- **Names resolve as written.** The fence's only DNS search domain is `.`, so a name the
  service asks for is never tried under the host's search domains, where a single label
  could resolve to something on the network the host is on.
- **Where no fence can be written, the service does not start**, as for a fenced
  service; starting it unheld is never the fallback.

A fence rather than a network the engine marks internal: the fence refuses the host by
the addresses lemonfiber hands it, where an internal network leaves what reaches the host
to the engine; the service keeps its published port and the networks its asks derive, so
nothing else in the stack changes for it; and the rules are the ones `network.fenced`
already proves. A service may be only one of `via`, `fenced` and `internal`.

**A setting may decide it.** Some services reach outside the stack for something part of
the households running them want and the rest would rather do without. In place of `true`,
`internal` names a setting, and the operator holds the service inside the stack or lets
it go (`ARCH-R995`):

```toml
[service.network.internal]
setting     = "homepage:stay-inside"
description = "Whether Homepage is kept from reaching anything outside the stack."
on          = "Homepage reaches only the stack's own services and does not ask GitHub, whose answer it does not verify. Widgets and checks you added for an address outside the stack, and a Docker host elsewhere, stop working. Links still open."
off         = "Homepage may ask GitHub whether a newer Homepage is out, and reach any address you add to its page."
```

- **It is off until the operator turns it on**, and off it changes nothing: the service is
  written as one declaring no `network`, and its `reaches` stands.
- **On, it is `internal = true`**, with the same fence, rules and refusals. The account of
  what leaves the machine then says the service reaches nothing outside the stack and
  names the setting (`ARCH-R270`).
- **The manifest says what each value costs.** `on` and `off` are what the operator reads
  before choosing, so what stops working is said there.
- **The engine is asked before the setting is kept.** Where its containers cannot hold a
  fence's rules, or that could not be asked, turning it on is refused with nothing changed
  and the service running as it was (`ARCH-R996`).
- **An engine that stops holding a fence later** is met as for any fenced service: the
  start is refused with nothing changed where the service has a container on this machine
  (`ARCH-R989`), naming the setting. Turning it off asks nothing of the engine about
  fences, so that way out is always open.

A service that must never reach outside declares `true`, and a rehearsal sibling may
declare nothing else (`ARCH-R554`).

## Reaching the core from behind a fence

**A service behind a fence does not reach the core by itself.** One that speaks a capability
with an `events` operation, or fills `metrics.render`, is refused at install unless the
operator allows its plugin to reach the core (`ARCH-R990`), and no manifest can ask for that.
This holds for `fenced`, for `internal` and for a confined service that publishes a port.

## Requirements

The contract's other rows are in [the manifest contract](plugin-manifest.md#requirements).

| ID | Requirement |
|----|-------------|
| **ARCH-R1015** | A service that other services run inside the network of, and that is granted a capability to keep a firewall there, MUST NOT be connected to a network while it runs, since a firewall may let in only the networks it was on when it started. Where the project puts it on one, lemonfiber MUST take away what runs inside it, then the service itself, and MUST start it on every network the project gives it, and what runs inside it only once it reports healthy; nothing that runs inside it MAY have a network of its own meanwhile. One act MUST do this at most once: a start that installs several parts does it after the last of them and before anything is seeded. An install and an update MUST name, before either is agreed to, each service they start again for this ([`ARCH-R1016`](web-api.md)), and a start MUST say it as it does it. |
| **ARCH-R1050** | A service taking the `egress-guard` shape MAY declare `last_rules`, the one absolute path inside its container of the file whose `iptables` and `ip6tables` commands it runs, one to a line, after its own rules and before it dials. lemonfiber MUST refuse it, naming `service <id>.last_rules`, on a service without that shape, and where the path is not absolute and plain, holds `..`, or lies in or above any path lemonfiber mounts in that service: its configuration directory, another mount, scratch in memory, `/data` or `/lemonfiber`. lemonfiber alone MUST write that file and MUST mount it read-only; no manifest, setting or plugin's file MAY add a line to it. It MUST hold, in this order: the line that lets IPv4 packets live beyond this machine where the engine was shown to take it (`ARCH-R236`), the same for IPv6 where it was shown to take that, and last, always, the line refusing `127.0.0.11`. The network MUST be written closed from its first moment over IPv4 only where the line for IPv4 is written, and over IPv6 only where the line for IPv6 is; where the network has an IPv6 address and the line for IPv6 is not written, the services inside are held over IPv6 by `fence wait` alone, which asks for both, and the start's answer and the doctor MUST say so. `fence wait` MUST be told in its command that the guard has last rules, and MUST then start nothing until `127.0.0.11` is refused as well, whoever started the containers: the guard refuses its interfaces before it reads the file, and that resolver asks from the machine itself, past every rule on an interface. So the entry of a guard that declares `last_rules` MUST name `127.0.0.1` as the one resolver the engine passes a name on to that it does not hold itself: such a name is then asked inside the guard's own network alone, where nothing answers before the guard runs a resolver of its own. The machine's own addresses stay within one hop of that network. The doctor MUST ask whether anything answers name lookups at them, and where something does MUST say at which address, and that a container somebody puts in that network themselves can have names asked through it, outside the VPN, for as long as the guard is starting. Where it could not ask, it MUST say so and MUST NOT pass. Refusing `127.0.0.11` also ends every lookup of the stack's own service names in that network: a container somebody puts there themselves cannot reach a service of the stack by its name, and the README of a guard whose network would answer those names without that refusal MUST say so. After each start of the guard lemonfiber makes, it MUST ask from inside that network, by running the `fence` image once in a throwaway container joined to it with every capability dropped, whether `127.0.0.11` is refused. Where it is not, the start MUST fail on the guard, naming it and the file, and no service MAY be started inside it. An image whose guard declares `last_rules` MUST leave that refusal to the file and MUST stop at the first line of it that fails, so that the refusal shows that the guard ran the file to its end. lemonfiber cannot see whether an image keeps to that: from an image that does not, the refusal shows only that no name is asked outside the tunnel, and its network stays closed until the lines that open it have run. A guard declaring no `last_rules` MUST be written without a closed network, the services inside it held by `fence wait` alone. That MUST be said, naming the guard and that a container somebody puts in that network themselves can reach the internet past the VPN each time the guard starts, until it has closed the network itself: before the yes, beside the approval of its shape wherever that approval is asked for, and in the reading of a choice of it; and as long as it is so, in the start's answer, in `status` while the guard runs, and by the doctor. |

## Related

- [The `[[service]]` table](plugin-manifest-service.md) — the service whose network this is
- [The `plugin.toml` contract](plugin-manifest.md) — the manifest the table is part of
- [lemonfiber-fence](../../30-repos/lemonfiber-fence.md) — the program a fence runs
