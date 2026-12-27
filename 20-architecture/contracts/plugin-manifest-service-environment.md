# Contract: `plugin.toml` — a service's environment

**Status:** Accepted

Part of the [`[[service]]` table](plugin-manifest-service.md): the environment a service is
started with, and the four kinds of value a variable may hold. The requirements this page
describes are listed with the rest of the contract's, under
[Requirements](plugin-manifest.md#requirements).

## Environment — four kinds of value

```toml
[service.env]
UMASK                 = "002"
SERVER_COUNTRIES      = { setting = "gluetun:countries", default = "Netherlands" }
DOMAIN                = { setting = "domain", default = "home.local" }
INDEXER_URL           = { url_of = "indexer.search" }
UN_SONARR_0_URL       = { url_of = "library.curate", files = "tv", native = "servarr" }
WIREGUARD_PRIVATE_KEY = { secret = "wireguard-key" }
DATABASE_URL          = { secret = "db-password", within = "postgres://trackarr:{secret}@trackarr-postgres:5432/trackarr" }
```

| Value | Written as |
|-------|------------|
| A string, an integer or a boolean | A constant: the value exactly as declared |
| `{ setting = "<name>", default = <constant> }`, with `reached_at` where it holds the addresses the service answers at, `recorded_with` where only the operator holds it, `was` where an earlier release kept it in the stack's environment file, `one_of` where the service accepts only some values and `needs` where it is read only beside other settings' values | The operator's value for that setting, or the default where none is recorded; nothing where its `needs` are not met |
| `{ url_of = "<capability>" }`, with `files` and `native` where needed | `http://<service>:<port>`: the service the ask reaches, at the port it `listens` on |
| `{ secret = "<name>" }`, with `within` where the service reads it inside a URL | The value of the `[[secret]]` the manifest declares by that name, or the URL `within` names with that value in place of `{secret}`, in a file of the service's own and never in the project |

A variable's name is upper-case letters, digits and `_`, and does not start with a
digit. `TZ`, `PUID` and `PGID` are lemonfiber's: it writes the operator's time zone into
every entry and the pair where `user_mode` asks for it, and a manifest naming one is
refused (`ARCH-R229`). So are the two variables a `user_mode` table names, in that
service's `env` (`ARCH-R372`).

**Nothing a manifest writes is interpolated.** Compose substitutes `${…}` from the
stack's environment file in any value, quoted or not. Every constant, every setting's
value and every secret is written with `$` doubled, so it reaches the container as exactly
itself, and no
value a manifest declares is written as a reference to that file (`ARCH-R230`). A value
that could name a variable there would be a field for reading whatever the file holds.

**A secret a service reads only inside a URL is written into it.** Some upstreams take a
password only as part of a connection URL, as Trackarr's application and tracker take the
database's in `DATABASE_URL`. `within` names that URL, with `{secret}` once in its user or
its password, and lemonfiber writes the URL with the secret in that place, every byte but
the letters, the digits and `-`, `.`, `_` and `~` percent-encoded, so a value holding `:`,
`@` or `/` still reads as itself; a minted value holds none of those and lands unchanged.
The whole URL is then held as the secret is: written only to the service's own file,
never into the project, and shown in every reading as the variable, the secret's name and
`within` with `{secret}` unwritten. It names exactly one secret, any the variable could read
whole, so it reaches nothing a whole secret does not, and passes the same holding and the
same grants. A `within` holding no `{secret}`, holding it more than once, or holding it
anywhere but a URL's user or password, its host, port, path, query or fragment among them,
is refused naming the variable, since only there is how it is written defined. A
recording writes it from the stand-in, and replacing the secret writes every URL carrying
it again and restarts each service that reads one (`ARCH-R931`).

**A setting is the plugin's own, or one the core publishes.** A plugin's own is
namespaced with its id, as its own capabilities are (`gluetun:countries`), and a stack
service's with the service's id. The core publishes four, the same for every service:
`domain`, the operator's domain; `lan-host`, the address the household reaches the
machine at; `timezone`, the zone the stack runs in, which it also writes as `TZ`; and
`locale`, the house's language and region as a `language-REGION` tag, which setup asks for
(`A2-R19`). A setting in any other namespace is refused, naming it (`ARCH-R231`).

**A value only the operator holds is stood in for when recorded.** A setting or secret a
service needs to start or pass its health check, which lemonfiber cannot mint and only
the operator can supply, declares `recorded_with`: the stand-in `lemonfiber plugin
record` gives it in the operator's place. It is a constant that reaches no third party,
such as an address from a documentation range or the provider a service names `custom`,
or `minted`, 32 random bytes made for that run alone and written in base64. The recorder
runs the service with those stand-ins and never with an operator's value, and grants it
what its `shape` grants as lemonfiber runs it, so CI holds it to starting under its
posture, passing its health check and answering its probes, and skips nothing
(`REPO-R93`). Every other setting holds its default in a recording, save `timezone`
and `locale`, which hold what the core publishes where nothing is recorded, as they do in
an install nobody changed. A setting or a secret whose `needs` the stand-ins and the defaults leave unmet is not written there, as an
install does not write it (`ARCH-R349`). The same goes for each sibling the service
`joins`, the adapter that `fronts` it and that adapter's rehearsal, and not for a
[run](plugin-manifest-proof.md), which is given no setting and no secret (`ARCH-R284`). A
recording taken with stand-ins says so in its note, naming each variable that held one and
none that held a default or was not written (`ARCH-R336`). The egress
guard dials a tunnel at a documentation address with keys made for the run; the tunnel
never comes up, and the guard still starts and answers what it is asked:

```toml
[service.env]
VPN_SERVICE_PROVIDER    = { setting = "gluetun:provider", default = "", recorded_with = "custom" }
WIREGUARD_ENDPOINT_IP   = { setting = "gluetun:endpoint-ip", default = "", recorded_with = "192.0.2.1" }
WIREGUARD_ENDPOINT_PORT = { setting = "gluetun:endpoint-port", default = "", recorded_with = "51820" }
WIREGUARD_PUBLIC_KEY    = { setting = "gluetun:endpoint-key", default = "", recorded_with = "minted" }
WIREGUARD_ADDRESSES     = { setting = "gluetun:addresses", default = "", recorded_with = "10.64.0.2/32" }
WIREGUARD_PRIVATE_KEY   = { secret = "wireguard-key" }

[[secret]]
id            = "wireguard-key"
of            = "gluetun"
why           = "Dial the tunnel to your VPN provider, which knows this machine by the key"
recorded_with = "minted"
```

**A setting names the values its service accepts.** `one_of` lists them: each entry is a
constant, or `{ values = [...], needs = {...} }`, values that are choices only where the
other settings `needs` names hold one of the values it lists. A setting's choices are
declared once in a manifest, on one reference, and hold wherever the manifest reads it.
`needs` on a reference, or on a [`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held),
names the settings under whose values the variable is written and the secret asked for
and written; where they are not met, neither is, and a secret already held is kept. A
setting `needs` names is one the same service reads, and its value is the operator's, or
the default where none is recorded (`ARCH-R348`, `ARCH-R349`). The egress guard runs
Gluetun over WireGuard or OpenVPN, and offers each provider only over what Gluetun runs it
over with what the guard can hand it, its lists of providers shortened here:

```toml
[service.env]
VPN_TYPE                = { setting = "gluetun:vpn-type", default = "wireguard", one_of = ["wireguard", "openvpn"] }
VPN_PORT_FORWARDING     = { setting = "gluetun:port-forwarding", default = "off", one_of = ["off", { values = ["on"], needs = { "gluetun:provider" = ["perfect privacy", "private internet access", "privatevpn", "protonvpn"] } }] }
PORT_FORWARD_ONLY       = { setting = "gluetun:port-forwarding", default = "off", needs = { "gluetun:provider" = ["private internet access", "protonvpn"] } }
WIREGUARD_ADDRESSES     = { setting = "gluetun:addresses", default = "", recorded_with = "10.64.0.2/32", needs = { "gluetun:vpn-type" = ["wireguard"] } }
WIREGUARD_ENDPOINT_IP   = { setting = "gluetun:endpoint-ip", default = "", recorded_with = "192.0.2.1", needs = { "gluetun:provider" = ["custom"] } }
WIREGUARD_PRIVATE_KEY   = { secret = "wireguard-key" }
OPENVPN_USER            = { secret = "openvpn-user" }

[service.env.VPN_SERVICE_PROVIDER]
setting       = "gluetun:provider"
default       = ""
recorded_with = "custom"
description   = "The VPN provider the tunnel goes through. Pick custom to give the endpoint yourself."
one_of        = [
    "fastestvpn", "ivpn", "mullvad", "nordvpn", "protonvpn", "surfshark", "windscribe",
    { value = "airvpn", description = "AirVPN, over WireGuard only.", needs = { "gluetun:vpn-type" = ["wireguard"] } },
    { values = ["custom"], needs = { "gluetun:vpn-type" = ["wireguard"] } },
    { values = ["expressvpn", "private internet access", "privatevpn"], needs = { "gluetun:vpn-type" = ["openvpn"] } },
]

[[secret]]
id            = "wireguard-key"
of            = "gluetun"
why           = "Dial the tunnel to your VPN provider, which knows this machine by the key"
recorded_with = "minted"
needs         = { "gluetun:vpn-type" = ["wireguard"] }

[[secret]]
id            = "openvpn-user"
of            = "gluetun"
why           = "Sign in to your VPN provider, which knows your account by this name"
recorded_with = "minted"
needs         = { "gluetun:vpn-type" = ["openvpn"] }
```

A table under `[service.env]` is the same reference written over several lines, for one
whose choices would not fit on one.

**A setting says what it is for.** `description` on a reference says what the setting is
for, in the words the operator reads beside it wherever it is listed or asked for, and an
entry of `one_of` written `{ value = ..., description = ..., needs = ... }`, `needs` where
the value is a choice only under it, says the same of that one value. A plain constant and
a `{ values, needs }` group still read as they always have, undescribed. A description is
third-party text, so it is held to what every surface can show as it is: plain text of one
paragraph, at most 280 characters, with no line break, no tab, no control character and
nothing Unicode draws as nothing, and no surface reads markup in it, makes a link of an
address in it or fetches anything it names. A setting is described once in a manifest, on
one reference, as its choices are declared once; a reference to a setting the core
publishes describes nothing, because the core describes its own (`ARCH-R940`, `ARCH-R941`).

The manifest is held to them when it is validated: `one_of` is not empty and lists no
value twice, at most one reference to a setting declares it, a reference's `default` is
one of its setting's values unless it declares `recorded_with`, and every setting a
`needs` names is one the same service reads, other than the one the reference itself
reads, listing only values that setting's choices hold where it declares them. A
manifest failing any is refused naming the variable or the secret and the setting
(`ARCH-R348`).

**A setting may hold the addresses its service answers at.** Some services refuse a
request that names an address they were not told, which keeps a page on the internet from
reading them through a browser in the house. `reached_at = true` on such a setting's
reference has lemonfiber fill in where the household reaches the service, so nobody has to
work that out; what the operator records is added to it:

```toml
[service.env.HOMEPAGE_ALLOWED_HOSTS]
setting     = "homepage:allowed-hosts"
default     = ""
reached_at  = true
description = "Other addresses you open this page at, with a comma between them, such as home.example.org or 192.0.2.7:3000. The ones lemonfiber gives your household already work."
```

With `lan-host` at `192.0.2.7` and the domain `home.arpa`, Homepage is written
`localhost:3000,192.0.2.7:3000,home.home.arpa`. On a machine lemonfiber hands the household
by its own name, `<machine>.local:3000` stands there too, read from what composes that
address. The operator may still record `*`, on its own, and is told that the service then
answers at any address (`ARCH-R1007`).

**A value outside the choices is refused by name.** A setting's choices are the values
its `one_of` lists whose `needs` the other settings' values meet. Setting a value that is
not one of them, or a change that leaves another setting's recorded value outside its
own, is refused, naming the setting, the value and the choices it has. `settings set`
takes several settings in one act and checks them together, so the VPN type and the
provider move at once; `settings clear` takes several the same way (`ARCH-R350`).

**A service waits for what it needs, and says so.** A reference that declares
`recorded_with` names a value only the operator holds and the service needs to start
(`ARCH-R336`). Where its `needs` are met and no operator value is recorded, or where a
setting the service reads holds a value outside its choices, such as one filed from an
earlier release's environment file, lemonfiber writes the rest of the project and does
not start that service, any service that runs through it, or any declared `with` it
(`ARCH-R979`). Status, the doctor and each
rehearsal of an install, an update or a settings change name the service and each
setting or secret it waits for, never by value, with the choices where it has them; the
act that gives the last of them starts it where a form holding it is running, and the next
start of such a form starts it otherwise (`ARCH-R351`, `ARCH-R980`). A settings change never
starts a part the bundle installs that this machine has not installed: the install an `up`
offers is its only way in (`ARCH-R298`). So a guard with no provider
waits, named, rather than restarting in a loop. While it waits it fills nothing: no
service asking for a capability it provides is offered it, nothing asks it over a
contract, and no connection names it as unfilled or unreached; the act that starts it
offers it as any other filler (`ARCH-R926`). So Trackarr waits for its announce URL, named,
and its adapter, declared `with` it, waits beside it: Trackarr is a source for nobody until the
URL is given.
An install or an update starts only what is not held back and asks only its proofs; the
plugin is recorded with the held-back service's proofs owed, and whatever first starts it, the
act that gives what it waits for or the next start of a form that holds it, asks them. One
that does not hold is reported by that start, and the service is stopped again
(`ARCH-R958`, `ARCH-R982`). So a guard installed before its provider is chosen is installed, waiting,
rather than put back for a proof it could not answer.
What that act came to outlasts its answer: status marks a service it stopped again with
the proofs that did not hold, and one it could not stop with why; one left running that is
then stopped is marked as stopped again, and a mark stays until those proofs hold, an
update starts the service and every proof its new version states holds, or the service is
removed (`ARCH-R976`). The proofs and the reason are the operator's alone: any other
credential is told the service is marked and how it stands. A household member is told which of their own acts, such
as playing or asking for something, is not working right now, and never which service
(`ARCH-R977`).

Settings live in the core's settings store, and the operator reads and changes them from
the command line, the web surface and the companion's operator screens alike, through
`lemonfiber settings` and [`GET /api/settings`](web-api.md#settings). Each change
is journalled and regenerates the entries that read it. A secret lives in the secret
store, never in the settings store (`ARCH-R248`). Neither is the stack's environment
file: the first run of the release that stops reading the stack's static Compose files
reads that file once, files every value the assembled parts and the published settings
read from it under their setting or secret, journals each, and lemonfiber does not read
the file for them again. A part's later move in place keeps those names (`ARCH-R273`),
so it migrates nothing. The file stays the one `lemonfiber config` reads and writes, for
lemonfiber's own keys such as `DATA_ROOT` and `PUID` (`ARCH-R249`).

**A setting names the key it was.** That filing reads each value from the key the
manifest names in its `was`, never from a list the core keeps: `{ setting =
"gluetun:countries", default = "Netherlands", was = "VPN_COUNTRIES" }` is filed from
`VPN_COUNTRIES`, and a [`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held)
declares its `was` the same way. `was` is a variable's name, held to the rules a
variable's name is, and two settings or secrets naming one key, across the stack and
every installed plugin, are refused naming both (`ARCH-R337`).

**A URL is an ask.** `url_of` names a core capability, as an `[[ask]]` does, and is
settled, shown and counted as one (`F14-R22` to `F14-R25`): the reading says what it
would reach, and a substitution rewrites it. It asks for one filler and never for
`each`, because a variable holds one address, so a variable naming a capability its
service asks `each` of is refused. `files` narrows the ask to the filler that files that
medium, which is how a service told about each curator in its own variable names each
one: one `url_of` for each, by the medium it files, never by its id. Two variables naming
one capability and medium, or a variable and an `[[ask]]` naming them, are one ask. While
nothing fills it, the variable is left out and the ask is reported unfilled (`F4-R9`). It
never names a service: that would be a link by name, which a plugin may not introduce
(`F4-R12`, `ARCH-R232`).

**An ask reaches the adapter, unless it says otherwise.** The core speaks contracts, so
what fills a capability is, by default, the service that speaks its contract. A service
that talks to the upstream in the upstream's own API says so with `native`, naming the API
the upstream declares (`native = "servarr"`), and its ask then reaches the service the
adapter `fronts`. An ask may name a list of APIs it talks in any of
(`native = ["jellyfin", "emby", "plex"]`), as the request gate does, and is then filled by an
upstream declaring any one of them, reached in the API that upstream declares. A filler
whose upstream declares none of them leaves the ask unfilled, naming every API it names. Where the filler speaks no contract, as the stack's own services do, the
ask reaches the filler itself (`ARCH-R253`).

**A secret is declared, held, and written apart.** `{ secret = "<name>" }` names a
[`[[secret]]`](plugin-manifest-secret.md#secret-and-override--declared-before-they-are-held) the manifest
declares: a value lemonfiber mints, one the operator enters, one its recipe captures,
or a credential `F14-R18` or `F14-R20` lets cross to it. lemonfiber writes it to an environment file of
the service's own, readable by the owner alone (`0600`), names that file in the entry,
and never writes the value into the project. Every rehearsal, reading and diagnostic
shows the variable and the secret's name, never its value (`ARCH-R247`). A crossing
credential is read from where it is held whenever the entry is written, never copied
(`ARCH-R277`), and the journal keeps a secret's fingerprint, never its value
(`ARCH-R276`).

## Related

- [The `[[service]]` table](plugin-manifest-service.md) — the service this environment is part of
- [The `plugin.toml` contract](plugin-manifest.md) — the manifest the table is part of
