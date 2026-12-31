# Contract: a media server the operator runs, on the web API

**Status:** Accepted

Part of the [web API contract](web-api.md): how the console and the app learn how such a
server stands, and the five actions that connect it, let lemonfiber in, change its address, say where
it finds the stack's media folder and disconnect it.

## The read and the five actions

```
POST /api/actions/media-server-connect   POST /api/actions/media-server-let-in
POST /api/actions/media-server-address   POST /api/actions/media-server-disconnect
POST /api/actions/media-server-folder
```

`GET /api/media-server` answers how a media server the operator runs stands
([somebody's own media server](../somebodys-own-media-server.md)): none, waiting to be let
in, connected, `half-left`, where some of what lemonfiber made there is still there, or
`returning`, where that server is left and the one lemonfiber runs does not stand in its place
yet (`ARCH-R1108`), with its name, version and addresses and what lemonfiber makes there. While
it waits to be let in, the answer carries the code its owner approves there and when that code
ends. `meanwhile` says in words what nobody can do until then and what that waits for: in the
offer to connect and the one to leave, while it waits to be let in, and in `returning`.

| Action | Arguments | Answers |
|--------|-----------|---------|
| `media-server-connect` | `address`, `household_address`, `certificate`, `agree_start_over`, `dry_run`, `offer` | a job, then `connection` |
| `media-server-let-in` | `name`, `server_password`, `dry_run` | a job, then `connection` |
| `media-server-address` | `address`, `household_address`, `certificate`, `dry_run`, `offer` | a job, then `connection` |
| `media-server-folder` | `folder_there` | `connection` |
| `media-server-disconnect` | `names`, `forget`, `agree_start_over`, `dry_run`, `offer` | a job, then `connection` |

`starts_over` in the offer names the request service that starts over, or is null. Where it
names one, `media-server-connect` and `media-server-disconnect` need `agree_start_over` as true
beside the `offer`. An argument the action does not know, `starts_over` sent in its place among
them, is refused and never ignored.

`media-server-let-in` without a name asks whether the code was approved. `names` are the
people whose accounts go with the connection; everybody else keeps theirs. `forget`
ends the connection though the server does not answer, or though something lemonfiber made
is there still; what is there still is named in the answer.

`folders` holds one entry for each media folder of the stack: `path`, the folder here; `there`,
the path that was asked about at that server; `seen`; and `libraries`, the names of the libraries
there that read it. `seen` is `seen`, `not-seen`, `empty` where the folder holds no file to ask
about, or `not-asked` where the question was not put or not answered. `folder_there` is the path
that server knows the stack's media folder under. `compared_exactly` is true where that
server does not say which system it runs on, so its libraries were told by their paths exactly as
written, capital letters and slashes included. `reads` stands in the offer alone.

Removing everything lemonfiber keeps and a restore of the whole stack answer `elsewhere`: what
lemonfiber made at that server, which the act leaves there. Each entry says `what` it is,
`why` it stays, how it is removed `by_hand`, and whether it was `found` there.

## Requirements

| ID | Requirement |
|----|-------------|
| **ARCH-R1076** | The web API MUST answer `GET /api/media-server` as `lemonfiber media-server --json` answers, and a record of the connection that cannot be read MUST be refused with a problem code the artefact lists, and MUST NOT be answered as none connected. |
| **ARCH-R1077** | The five actions MUST be taken from an operator session alone, and MUST NOT be callable by a key (`C10-R9`). `media-server-connect`, `media-server-address` and `media-server-disconnect` MUST take `dry_run` and `offer`, MUST change nothing without the offer they named, and MUST end with a listed problem code where it has moved. `media-server-let-in` MUST take a password of the server's own only as `server_password`, which MUST be marked as a secret in the artefact and MUST NOT be stored, logged or repeated back. |
| **ARCH-R1098** | `GET /api/media-server` MUST answer `folders`, each media folder of the stack with exactly one of `seen`, `not-seen`, `empty` and `not-asked`, and MUST NOT answer `not-seen` where the folder is empty, or the question was not put or not answered. Each MUST carry `compared_exactly`, true where that server does not say which system it runs on and its libraries were therefore told by their paths exactly as written, and false where it was not asked. `media-server-folder` MUST take `folder_there` as an absolute path of at most 1024 characters without control or hidden characters, and MUST refuse any other as `CONNECT-25`. It MUST write only lemonfiber's own record, never anything at that server or in a media folder, and MUST be journalled and undone as any other change. The offer MUST carry `reads`, sentences saying what lemonfiber asks at that server about the media folders: that it reads the names and folders of every library there and keeps only those that read the stack's media folder. `status` MUST carry the same folders under the service's `own`, and the doctor MUST warn as `CONNECT-26` of a folder that server does not see. |
| **ARCH-R1104** | While a media server lemonfiber does not run is connected, removing everything lemonfiber keeps (`G8-R19`) and a restore of the whole stack MUST name what lemonfiber made at that server and leaves there, before the yes and again in what the act came to, since the only list of it goes or is written over. Both answers MUST carry it as `elsewhere`, each entry with `what`, `why`, `by_hand` and `found`, and MUST NOT carry `elsewhere` where no such server is connected. |

## Related

- [somebody's own media server](../somebodys-own-media-server.md) — what lemonfiber does there, and what it leaves alone
- [web-api-getting-in](web-api-getting-in.md) — who is answered and who is refused
