# 2026-12-21: Off Windows The App Reuses Its Address, So A Restart Is Not Refused

Status: Accepted

On a Mac, the app can now be started again the moment it stops. Before, a
restart was refused for half a minute to a minute whenever a browser had been
connected, with a message blaming another program for holding the port. The
cost is that a Mac no longer notices one uncommon conflict, where one program
serves a single address and another serves every address on the same port.
Nothing changes on Windows.

Decision: `_bind_face` in `source/app.py` sets `SO_REUSEADDR` before `bind()`
on a platform without `SO_EXCLUSIVEADDRUSE`. A platform that has the exclusive
option gets that one alone, never both: on Windows `SO_REUSEADDR` lets two
live servers share a port, which is what the
[2026-07-19 exclusive-bind entry](2026-07-19-the-app-binds-its-port-exclusively-and-exits-if-it-is-taken.md)
exists to prevent.

Why now: that entry accepted the refused restart because nothing served on
POSIX, and named this fix for the day that changed. The app is now also run
from source on a Mac.

Measured on macOS (Darwin 25.6, Python 3.15, 2026-12-21):

- Before the change, stopping the app with a client connected and starting it
  again was refused at every attempt up to about 30 seconds, and succeeded at
  about 34. The old connection's `TIME_WAIT` held the port. waitress sets
  `SO_REUSEADDR` before a bind only on sockets it creates, and the app hands
  it sockets that are already bound.
- With a browser attached (2026-12-22), the same stop was refused for 31, 61
  and 66 seconds in three tries. A connection the browser has not closed yet
  waits in `FIN_WAIT_2` first. In the 61-second try, the only long one traced,
  one waited there about 30 seconds before its 30 in `TIME_WAIT` began.
- With the option set, that rebind succeeds at once, on `127.0.0.1` and on
  `::1`. It also succeeds over connections still in `FIN_WAIT_2`
  (2026-12-22).
- A second bind of the same address is still refused, whichever of the two
  sockets sets the option. A second copy on the default host therefore still
  exits 1.
- **The trade-off.** A loopback address and a wildcard one (`0.0.0.0` or `::`)
  can now be held on one port by two processes, in either order, where a plain
  bind refuses the second. Of the two sockets' options, only the second
  binder's matters, so a program that bound the wildcard without it is not
  detected either.

How far that trade-off reaches was first read in Apple's published kernel
source (`in_pcbbind`), then measured in part on the same machine on
2026-12-22:

- A LAN address beside a wildcard one behaves the same, in either order. The
  check for wildcard holders goes by the binder's options and not by which
  address it asks for.
- A program of another user is still refused. A wildcard bind over a loopback
  address that root holds failed with the option set. The opposite order, and
  the exception for a second binder that runs as root, were read and not
  measured.
- So a clash with a system service is reported only when the service runs
  under another account. AirPlay Receiver does not. It holds ports 5000 and
  7000 on both wildcard addresses under the user's own account, and the app on
  the default host now binds either port without an error. Run on port 5000,
  the app answered `localhost` on both loopback addresses, and the LAN address
  still reached AirPlay.

Why the trade-off is acceptable: it takes a non-default `host`, or another
program on the wildcard address. The result is also not the nondeterministic
split the 2026-07-19 entry describes. The more specific bind wins, so the
holder of the specific address gets every client of that address and the
wildcard holder gets the rest. An app on the default host therefore still
answers `localhost`. The confusing case is an app on `0.0.0.0` beside another
program on `127.0.0.1`: it starts without an error, and `localhost` reaches
the other program. If that program holds the LAN address instead, other
devices reach it and not the app.

Not measured: Linux. Its socket(7) manual page says `SO_REUSEADDR` does not
allow a bind over an active listening socket, wildcard included, so the
trade-off above should not arise there. It allows one over a socket that is
bound and not yet listening, so two copies that start at the same moment could
both pass the bind there. Only one should then serve: the kernel source checks
the port again in `listen()`, which waitress calls, so the other copy would
exit with a traceback and not with the port message.

Alternatives rejected: retrying the bind until the old connections clear (a
start that hangs for half a minute or longer, and a real conflict reported
that much later), and connecting to the port first to look for a listener
(racy, for the reason the 2026-07-19 entry gives against probing `/health`).

CI runs on `windows-latest` only, where the rebind succeeds with or without
this change. The regression test in `tests/test_app_server_socket.py`
therefore guards it only when the suite runs on a POSIX machine.
