# Contract: a request service's identity

**Status:** Accepted

Part of the [capability contracts](capability-contracts.md): how the core sets up the identity a
request service, the filler of `request.intake`, signs the household in through: the owner it
establishes, the credential it finishes its setup with, how it is linked to Plex, and the key it
mints for itself. Its requirements beside the contract's other rows are in the
[capability contracts' requirements](capability-contracts.md#requirements), and the one this
page adds is listed under [Requirements](#requirements) below.

## A request service's owner

A request service may answer its own key only once it holds an owner, and the owner is
made by the first sign-in through the identity source, which nothing holding only the
key can do. `establish` is that step: it carries an identity source as `configure
identity` does, and the adapter makes its upstream hold an owner through it, so the
upstream answers the key the core minted for it. An upstream that already holds one, or
that answers its key from its first start, is answered `204` and left as it was. The
core asks it each time it sets up the request service's identity, before anything else
it asks the request service, and
`lemonfiber plugin record` asks it as the contract's first case. `configure identity`
still finishes the setting up (`ARCH-R319`).

The two carry different credentials where the media server is spoken to in its own API
and is not Plex. `establish` carries the administrator's name and password lemonfiber
minted, because a request service such as Seerr makes its owner only from a sign-in.
`configure identity` carries a key the request service reaches the media server with
from then on, so it never needs that password to finish. Where the request gate answers
for the server, the key is the gate token for the server's route, so the gate stays the
only holder of the media server's own key. Where it does not, the core mints a key over
`media.serve`, files it under the name `minted_as` answers, and revokes every other key
filed under that name once the request service takes it. The core makes either key only
for a request service it finds not yet initialised (`ARCH-R915`).

The conformance cases name the member they link, find and ask for by 32 lowercase
hexadecimal digits, the shape a media server's account id takes, so an upstream that
holds members only by that id is asked about one it can hold.

## A request service linked to Plex

Where Plex is the media server, the identity source `establish` and `configure identity`
carry is spoken to as `plex`, at the request gate's Plex route, served at a bare host and
port, with the key the request service's owner signs in with as its credential, where one
is carried (`ARCH-R379`). An identity source's credential is optional for this:

| Mode (`C6-R26`) | The credential carried |
|---|---|
| `managed` | The token of the request service's own managed account (`ARCH-R370`) |
| `fronted` | The gate token |
| `owner` | None: the operator signs in through Plex's own sign-in on the request service's page |

The adapter signs its upstream in with the key, which makes the owner on a fresh request
service, then points it at the route. In `owner` mode, `establish` answers `204` once the
operator's sign-in has made the owner, and is refused naming that sign-in until then.

Members are linked by their Plex ids from the accounts plex.tv lists on the owner, and
found by them. `link_members` imports them, then answers `unsupported` where the request
service holds none of them by Plex id, as in `managed` mode, where the owner shares
nothing and plex.tv lists nobody. A member it holds no account for, such as a managed Home
account with no email, is answered none by `member_for`, and lemonfiber asks the request
service as its owner on their behalf (`D1-R28`). An owner's ask never waits, so where that
member's asks wait for approval lemonfiber keeps the ask on the household's approval list
itself and asks the request service only once the operator approves it (`ARCH-R423`).
A second member whose ask for the same title would wait joins that ask: they are told it
waits for approval and never who else asked, approving it files it once for both, and
declining it or its expiry reaches each of them. An ask for a title another member's
request waits on at the request service is kept beside that request the same way, and asked
for as the member's own only if that request is declined.

The media server link over Plex is the route alone: `media_server_link` answers it with an
empty key, and `link_media_server` writes the host, port and whether it is encrypted, and
refuses a key or a path, since the request service reaches Plex with its owner's token.

## The key a request service mints for itself

A request service set up against the media server in the server's native API may mint
itself a key there, on the sign-in that sets it up, filed under a name of its own.
`minted_as` answers that name, or `unsupported` where the upstream mints none. Once the
request service reaches the media server through the gate, the core revokes every key
the media server holds under that name, so a key nothing uses is not left standing
([ADR-0032](../../00-overview/decisions/0032-the-request-service-reaches-the-arrs-through-a-gate.md)).
The core finds the name only this way, and holds no request service's name of its own
(`ARCH-R340`).

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R915** | Where the identity source is a media server spoken to in its own API other than Plex's, `establish` MUST carry the administrator's name and password lemonfiber minted for it (`F14-R26`), and `configure_identity` MUST carry as its credential a key the request service reaches the media server with from then on, never that password: where the request gate answers for the server, the gate token for the server's route, presented to the gate before the call, kept where the request service takes it and withdrawn where it does not; and otherwise a key the core mints over `media.serve` filed under the name `minted_as` answers (`ARCH-R340`), revoked again where the request service does not take it, with every other key filed under that name revoked once it does. The core MUST make the key only once it finds the request service not yet initialised or signing its household in through another media server than the chosen one (`D1-R32`), and a rehearsal MUST make none. Where `minted_as` answers `unsupported`, an empty name or a name of the core's own, the core MUST NOT ask `configure_identity` and MUST say so, naming the request service. A filler MUST finish setting its upstream up with that key without signing in to the media server, and MUST refuse a `configure_identity` carrying any other credential for that protocol. The conformance case for `configure_identity` MUST carry a key as its credential, and the one for `establish` the owner's name and password. |

## Related

- [Capability contracts](capability-contracts.md) — the contracts this page is part of
- [Jellyfin as Seerr's identity source](jellyfin-seerr-identity.md) — the calls the identity setup makes of Seerr and Jellyfin
- [The request gate page](capability-contracts-request-gate.md) — the routes the gate admits, the media server's among them
