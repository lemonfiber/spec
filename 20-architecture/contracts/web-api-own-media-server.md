# Contract: a media server the operator runs, on the web API

**Status:** Accepted

Part of the [web API contract](web-api.md): how the console and the app learn how such a
server stands, and the four actions that connect it, let lemonfiber in, change its address and
disconnect it.

## The read and the four actions

```
POST /api/actions/media-server-connect   POST /api/actions/media-server-let-in
POST /api/actions/media-server-address   POST /api/actions/media-server-disconnect
```

`GET /api/media-server` answers how a media server the operator runs stands
([somebody's own media server](../somebodys-own-media-server.md)): none, waiting to be let
in, or connected, with its name, version and addresses and what lemonfiber makes there. While it
waits to be let in, the answer carries the code its owner approves there and when that code ends.

| Action | Arguments | Answers |
|--------|-----------|---------|
| `media-server-connect` | `address`, `household_address`, `certificate`, `agree_start_over`, `dry_run`, `offer` | a job, then `connection` |
| `media-server-let-in` | `name`, `server_password`, `dry_run` | a job, then `connection` |
| `media-server-address` | `address`, `household_address`, `certificate`, `dry_run`, `offer` | a job, then `connection` |
| `media-server-disconnect` | `names`, `forget`, `dry_run`, `offer` | a job, then `connection` |

`starts_over` in the offer names the request service that starts over, or is null. Where it
names one, `media-server-connect` needs `agree_start_over` as true beside the `offer`. An
argument the action does not know, `starts_over` sent in its place among them, is refused and
never ignored.

`media-server-let-in` without a name asks whether the code was approved. `names` are the
people whose accounts go with the connection; everybody else keeps theirs. `forget`
ends the connection though the server does not answer, or though something lemonfiber made
is there still; what is there still is named in the answer.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1076** | The web API MUST answer `GET /api/media-server` as `lemonfiber media-server --json` answers, and a record of the connection that cannot be read MUST be refused with a problem code the artefact lists, and MUST NOT be answered as none connected. |
| **ARCH-R1077** | `media-server-connect`, `media-server-address` and `media-server-disconnect` MUST take `dry_run` and `offer`, MUST change nothing without the offer they named, and MUST end with a listed problem code where it has moved. `media-server-let-in` MUST take a password of the server's own only as `server_password`, which MUST be marked as a secret in the artefact and MUST NOT be stored, logged or repeated back. |

## Related

- [somebody's own media server](../somebodys-own-media-server.md) — what lemonfiber does there, and what it leaves alone
- [web-api-getting-in](web-api-getting-in.md) — who is answered and who is refused
