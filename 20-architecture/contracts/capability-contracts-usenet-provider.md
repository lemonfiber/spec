# Contract: the Usenet provider account

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): how the core sets the Usenet
login the operator gave on the filler of `download.usenet`, and what it reports when it
cannot. Its requirements are listed under [Requirements](#requirements) below.

## Setting it

The operator gives lemonfiber one Usenet login, the five settings `USENET_HOST`,
`USENET_PORT`, `USENET_TLS`, `USENET_USER` and `USENET_PASS`, proven against the provider
before any of them is kept ([A3](../../10-functional/features/a-getting-started/a3-credential-validation.md)).
The Usenet client is the consumer that downloads through it, so the core sets it there.
`set_provider`, of `download.usenet@1` from minor `1`, hands the client that login and
the connection count an account it adds starts with, and nothing beyond them: no priority,
no retention.

**The account at the provider's host is lemonfiber's.** The client finds it by its host, as
the seed finds every connection by its details rather than its label (`D1-R8`). One held
there has its host, port, TLS, username and password replaced in place and keeps
everything else the operator set on it, its connections, allowance and expiry among them;
where none is held, one is added, enabled, with the connection count it is handed and the
client's own defaults for the rest. An account at any other host is left as it is, so a
second account the operator keeps beside it is never touched, and a login set twice is
held once rather than drawing twice the connections the provider allows.

**The read shows the account, never the password.** From minor `1`, `accounts` answers each
account with the host, port, TLS and username it is reached with, which is what the seed
reads back after setting the login and finds the account by. The username is not a secret,
and is still left out of every log, as the settings' display leaves it out. The password
reaches the client's own API on the stack's network and nothing else: no answer, log,
report or problem detail carries it.

**A login changes the client once.** The seed keeps, with its baseline, the host, port, TLS
and username it last set on each client and a keyed tag of the whole login, an HMAC-SHA256 under the
key only the secret store holds (`ARCH-R276`), so a baseline read without the store says nothing about the
password. A pass whose login matches the tag and whose account the client still holds as it
was set writes nothing (`D1-R2`). An account the operator changed in the client since is
kept and reported drifted (`D1-R3`). A replacement the operator makes with `lemonfiber
config set` is set at once on every Usenet client, drifted or not, and reported client by
client ([A7](../../10-functional/features/a-getting-started/a7-credential-management.md)).
A third-party plugin's Usenet client is handed the login only once the operator approved
`USENET_PASS@<plugin>` for it; until then the seed, `config set`, the credentials read and
the doctor say so and name `lemonfiber credentials grant <plugin> USENET_PASS`
([`ARCH-R945`, `ARCH-R946`](plugin-manifest-secret.md)).

**A new account's connections are a setting.** How many connections a provider allows at
once is part of the operator's plan, and a client opening more than that is refused by the
provider. The core hands `set_provider` the count `LEMONFIBER_USENET_CONNECTIONS` holds, a
core setting from 1 to 500, the most SABnzbd takes, and 8 where nothing is recorded, which
is what NZBGet's own template starts a server with. A client uses it only for an account it
adds: one it already holds keeps the count it has, whoever set it, so changing the setting
changes no account and sets nothing on any client. The setting is described to the
operator, as every core setting is (`ARCH-R941`), as: "How many connections lemonfiber gives
the Usenet account it adds to a download client, from 1 to 500. Your provider's plan names
the most it allows at once. An account a client already holds keeps its own count."

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R927** | `download.usenet@1` MUST declare `set_provider` at minor `1`, taking a host, a port, whether TLS is used, a username and a password; the filler MUST take the account it holds at that host, compared without case, as the one lemonfiber sets, replacing its host, port, TLS, username and password and keeping every other field it holds for it, MUST add one, enabled, with the connections it is handed (`ARCH-R944`) and its own defaults for the rest where it holds none, MUST leave every account at another host as it is, and MUST answer `204` once it holds the login; a second call with the same login MUST leave the client as the first left it. From minor `1`, `accounts` MUST answer each account with the host, port, TLS and username it is reached with, and MUST NOT answer a password. The password MUST reach only the client's own API, and MUST NOT appear in an answer, a log, a report or a problem detail; the username MUST NOT appear in a log. Its conformance case MUST hand a fixed test login no provider holds. |
| **ARCH-R928** | Where the stack downloads over Usenet and the five settings `USENET_HOST`, `USENET_PORT`, `USENET_TLS`, `USENET_USER` and `USENET_PASS` make a login, the seed MUST set it on every Usenet client the wiring uses with `set_provider` and read it back with `accounts`, finding the account by its host (`D1-R4`, `D1-R8`); it MUST keep with its baseline the host, port, TLS and username it set on each client and an HMAC-SHA256 of the whole login under the key only the secret store holds (`ARCH-R276`), never the password or a digest anybody without that key can compute; it MUST write nothing where the client holds the account as it was set and the login matches that MAC (`D1-R2`), MUST keep and report drifted an account the client holds at that host with a port, TLS or username other than both the login and what it last set (`D1-R3`), MUST name an account it set at a host the settings no longer name as still held by the client, MUST report a client answering `unsupported` as `skipped` with a warning that its plugin's update sets the login, and MUST report a rehearsal's write as `would-wire` without the password. |
| **ARCH-R929** | A `lemonfiber config set` of `USENET_HOST`, `USENET_PORT`, `USENET_TLS`, `USENET_USER` or `USENET_PASS` that is proven and written MUST set the login on every Usenet client the wiring uses with `set_provider`, whatever the seed would keep as drifted, and its report MUST name each client as updated once `accounts` reads the account back as set, or as not updated with why, `unsupported` naming the plugin's update and `lemonfiber seed`, beside lemonfiber's own provider check; it MUST NOT name a client updated that it did not update. `lemonfiber credential rotate` of the Usenet provider password MUST name `lemonfiber config set USENET_PASS` as what records a replacement and sets it on the client. |
| **ARCH-R944** | From minor `1`, `set_provider` MUST also take `connections`, a whole number from 1 to 500; the filler MUST give an account it adds that many connections and MUST leave the connections of an account it already holds as they are, and MUST refuse a count outside that range, naming `connections`, and set nothing. The core MUST send the count `LEMONFIBER_USENET_CONNECTIONS` holds, a core setting taking a whole number from 1 to 500 and holding 8 where nothing is recorded, and a change to that setting alone MUST set nothing on any client. The conformance case MUST hand 8. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [A7 Credential management](../../10-functional/features/a-getting-started/a7-credential-management.md) — the inventory and the rotation report
- [D1 Seed](../../10-functional/features/d-content/d1-seed.md) — idempotence, drift and read-back
