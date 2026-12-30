# Somebody's own media server

**Status:** Accepted

A media server the operator runs is connected and never run by lemonfiber
([ADR-0073](../00-overview/decisions/0073-somebodys-own-media-server-is-connected-never-run.md)).

## What it may do there

Every act there is refused unless it is on a list. What lemonfiber made there carries a mark
of its own, and no key is known by its name.

| ID | Requirement |
|----|-------------|
| **ARCH-R1057** | Whether lemonfiber runs the media server MUST be decided in one place. Every act on a media server lemonfiber does not run MUST be refused there unless it is on a list of acts allowed on such a server, so that an act nobody put on the list does nothing there. The list MUST hold reading; what a signed-in person does on their own account, being signing a device in and out and watching; making, limiting, resetting and removing an account lemonfiber made; what the operator asks for by naming an account or a library; making and revoking a key lemonfiber made; and asking it to look for new files in the stack's folder, without ending a scan of its owner's. lemonfiber MUST NOT start, stop, restart, update or convert such a server, nor write its settings. A refused act MUST be said as left to the operator, and MUST NOT be reported as failed or as done. |
| **ARCH-R1058** | On a media server lemonfiber does not run, lemonfiber MUST revoke only a key whose SHA-256 it recorded when it made it, and MUST NOT revoke, name as its own or count a key by the name it is filed under, whatever that name, the name `minted_as` answers (`ARCH-R340`, `ARCH-R1042`) and lemonfiber's own among them. |
| **ARCH-R1059** | Each key and the account lemonfiber makes on a media server it does not run MUST carry in its name a mark of this stack, so that two stacks connected to one server neither share nor end what the other made. An account that already holds the name MUST be left as it is and another name taken. |
| **ARCH-R1060** | On a media server lemonfiber does not run, the core MUST NOT ask its filler for `allow_only`, `allow_origins`, `trust_only`, `serve_tls`, `restart` or `furnish`, and MUST ask for `events` only so that the filler finds out by looking and writes nothing there. |

## Connecting and disconnecting

The operator is told what will be made there before anything is, and can take it back out.

| ID | Requirement |
|----|-------------|
| **ARCH-R1061** | lemonfiber MUST write nothing to a media server it does not run before the operator was told, item by item, what it will make there and agreed, and before that server answered with one and the same id at the address given from this machine, at that address from inside the stack, and at the address the household opens. It MUST NOT build, complete or guess an address. The operator MUST be able to let it in by a code they approve at that server, where the server offers one, and otherwise by signing in once; lemonfiber MUST use that session only to make its own account, MUST end it, and MUST NOT store, log or show the code's secret, the session or a password of theirs. A session that is no administrator's MUST be ended and refused. It MUST put no file of its own in the stack's folders it names for a library there. |
| **ARCH-R1062** | Before each sign-in to a media server it does not run, lemonfiber MUST find that the server answers with the id it was connected with, and MUST send no credential where it answers with another or none. An address MUST be changed only to one where that id answers. |
| **ARCH-R1054** | Before the operator agrees to connect a media server lemonfiber does not run, the filler that connects it MUST answer what the version that answers now is known to do with wrong passwords: that it locks an account a number is set for, that it locks none, or that it is not known; and lemonfiber MUST say, before that yes, that nothing there may stop somebody who keeps guessing passwords and that a long password protects, save where every account is known to be locked by a rule of the server's own. Once it is connected, what is said of it MUST be read from `locks` of each account (`ARCH-R1030`), the doctor MUST name accounts as `D6-R41` says, and `lock_after` MUST be asked only for accounts the operator names (`D6-R42`). The core MUST name no product and no version in it. |
| **ARCH-R1070** | A service's manifest MAY declare that its upstream may be one the operator runs, with the oldest version and the majors its recordings prove. Connecting one older, or of another major, MUST be refused before anything is made there, naming the version found and the oldest taken. A connected server found at such a version later MUST be named by the doctor, and the request gate MUST ask its version again after each time it did not answer. |
| **ARCH-R1063** | Disconnecting MUST first list what lemonfiber made there and what it changed, MUST name each person it made an account for and ask whether they stay, and MUST leave them there unless the operator says otherwise. It MUST then revoke its keys, put back each field it wrote on an account that was there before where that field still holds what lemonfiber wrote, and remove its own account last. It MUST name what it did not put back and why, and that the server's own log keeps its lines. Where the server does not answer, lemonfiber MUST change nothing by itself, and MUST offer to try later or to forget the connection, naming the account and each key left there. Where it is cut off, the next run MUST finish or take back what it began. |

## The road to it

The rest of the stack asks the line, under the media server's own service name.

| ID | Requirement |
|----|-------------|
| **ARCH-R1064** | Where lemonfiber does not run the media server, the project MUST hold, under that server's service id, a program of lemonfiber's own that carries requests to the one address the operator gave and lemonfiber proved, and to no other whatever it is asked. It MUST pass on method, path, query, headers and bodies unchanged but for the headers named here, streamed and without buffering a whole one, ranges and upgraded connections among them, save that it MUST put that server's base URL in front of every path, and MUST name that server's host where the address is a name. It MUST take `X-Forwarded-For`, `X-Forwarded-Proto` and `X-Forwarded-Host` from the `stream.guard` filler alone, known by the address lemonfiber fixes for it there (`ARCH-R244`), and pass those on as they came. From anybody else it MUST take all three off and MUST name the address that connected as the whole of `X-Forwarded-For`. It MUST take `Forwarded` and `X-Real-IP` off every request. It MUST NOT follow a redirect, MUST refuse one to another host, and MUST pass on one within that server as a path without its host and without its base URL in front. It MUST publish no port to the household, hold no credential and write none to a log. Where it cannot connect to the server within 5 seconds it MUST close the connection unanswered; once it has passed a request on, it MUST wait for an answer to begin for as long as whoever asked does, and MUST close the connection where the server sends nothing more of an answer it began for 5 minutes while there is room to pass more on. An answer that waits for whoever asked to read on MUST NOT count towards those 5 minutes. It MUST carry at most 128 requests at once, at most 64 of one client, which is the address the guard names and otherwise the address that connected. As many more MUST wait up to 10 seconds for their turn, one client having at most half of the waiting places, and whoever gets no turn MUST be answered `503` with `Retry-After`. It MUST answer a request whose head is larger than 16 KiB with `431`. It MUST close an upgraded connection on which nobody says anything for 5 minutes, and an answer of which whoever asked reads nothing for 4 hours. |
| **ARCH-R1065** | lemonfiber MUST NOT send a media server's credential, a session on it or a code's secret unencrypted to another machine. An address on this machine MUST be known as such by the road to it, never by its name alone. An encrypted address MUST be accepted only where its certificate is valid for its name under a public authority, or is one whose SHA-256 the operator was shown and agreed to; another certificate later MUST be refused, with nothing sent, until the operator agrees again. |

## A server on another machine that answers unencrypted

A small program beside that server calls the stack and carries the requests encrypted.

| ID | Requirement |
|----|-------------|
| **ARCH-R1066** | Where a media server lemonfiber does not run stands on another machine and answers unencrypted, lemonfiber MUST offer a program of its own that runs on that machine, calls the stack and holds that connection open, encrypted, and carries over it requests to the one address given when it was joined. It MUST listen on no port, MUST NOT be able to be given another address, a command or an update by the stack, and MUST take no file and no right of that machine beyond the place it keeps its key. |
| **ARCH-R1067** | The command that starts it MUST be made by lemonfiber for that joining alone, MUST name one released version by the digest of its image or the SHA-256 of what it fetches, MUST run nothing where that does not match, and MUST NOT fetch a latest version. It MUST carry the SHA-256 of the certificate the stack presents to it, and a secret of at least 128 random bits that works once and for ten minutes, and MUST carry no key. The program MUST make its own key, MUST check the stack's certificate before it sends the secret, and MUST throw its key away once the stack tells it that it is no longer wanted, and call no more. |
| **ARCH-R1068** | The stack MUST accept only the key that was introduced with that secret, and MUST keep the secret and the key only as hashes. A second use of the secret MUST be refused and named to the operator with when and from which address; where connecting is not finished yet, the first key MUST be withdrawn as well and a new command asked for. The stack MUST go on speaking with the version of the program before its own, and MUST refuse an older one, or one with a known fault, by naming its version and showing the command that replaces it. |
| **ARCH-R1069** | The doctor and the console MUST tell apart that the media server does not answer the program beside it, that the program does not call the stack, and that it calls and is refused, each from what was seen and since when, and MUST say for each what puts it right. Where the program only runs once somebody signed in on that machine, they MUST say that, before the command is shown and whenever it does not call. Before it shows a command lemonfiber MUST name the kinds of machine the program does not run on. |
| **ARCH-R1078** | A media server lemonfiber does not run MUST be connectable on a stack whose request service already knows the people of another media server. Before the operator agrees, the offer MUST say, as an item of its own, that the request service starts over, that its requests, its people and the settings made in it are forgotten, and that everybody is invited again. lemonfiber MUST make a backup before it changes anything, and MUST change nothing where that backup fails. The backup MUST be found readable before anything is emptied. A start over that was cut off MUST be finished or put back by the next run. The operator MUST agree to the request service starting over apart from the offer: connecting MUST be refused, with nothing changed and no backup started, where the request service starts over and `agree_start_over` was not sent as true, and where it was sent as true and nothing starts over. |

## Where the rest is

- [D6](../10-functional/features/d-content/d6-household-identity.md): people who had an account there before lemonfiber (`D6-R42`)
- [E3](../10-functional/features/e-maintenance/e3-backup-restore.md): a restore of a connection (`E3-R31`)
- [D11](../10-functional/features/d-content/d11-watching-what-the-house-holds.md): watching (`D11-R26`)
- [B2](../10-functional/features/b-running/b2-lifecycle.md): how it is shown (`B2-R15`)
- [capability-contracts.md](contracts/capability-contracts.md): whose locks may be lifted there (`ARCH-R1037`), and how each account is locked (`ARCH-R1030`)

## Related

- [ADR-0054](../00-overview/decisions/0054-a-media-server-credential-crosses-the-stack-only-over-tls-the-core-pins.md): a media server credential crosses the stack only over TLS
- [platform-matrix.md](platform-matrix.md): where the platforms differ
