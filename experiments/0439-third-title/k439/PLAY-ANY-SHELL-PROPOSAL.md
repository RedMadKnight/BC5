# Proposal (not applied): messages shown during a lean play of play-any.sh

Written 11-27 night (tag sb439) next to the test launcher's fix. This is a proposal only. Nothing in `play-any.sh`, `play-pkg.sh`, the first title's launcher or `lean-session.sh` was edited. Those are the maintainer's launchers and need his word.

## What the shared route does today (read on the box, read-only)

- **The game's own end:** `play-any.sh` (230 lines) never shows a blocking dialog. When the game ends with any code other than 76, 77 or 78, it exits. Its lean watcher then starts `plasma-plasmashell.service` again. This is where the test launcher went wrong (a `kdialog` was shown before it exited), and the shared route does not have that problem.
- **The menu:** codes 76, 77 and 78 go back to the menu. The shell stays stopped for the menu, by design, because the menu is part of the play.

## The milder problem it does have

Some messages are sent with `notify-send` while the shell is stopped:

- `say` in the menu loop, at lines 152 ("Not a game") and 212 ("No such file");
- the `say` calls in `play-pkg.sh` and the first title's launcher, which run inside the lean play.

The notifications service, `org.freedesktop.Notifications`, belongs to the Plasma shell. Its D-Bus activation file, `/usr/share/dbus-1/services/org.kde.plasma.Notifications.service`, runs `plasma_waitforname org.freedesktop.Notifications`. While the shell is stopped, that name never appears, so:

- the message is never shown;
- `notify-send` waits until the activation times out before the launcher goes on. TODO(verify): how long it waits on this box (D-Bus's default activation timeout is 25 s); not measured.

## Proposed change, for his decision

In `play-any.sh`, `play-pkg.sh` and the first title's launcher, `say()` would do two things while a lean session is active:

- write the message to the launcher's log and to `~/bc5-work/last-message.txt`;
- send `notify-send` only when `org.freedesktop.Notifications` already has an owner (`busctl --user status org.freedesktop.Notifications` succeeds), so it never waits on the activation.

The messages that end the play would then reach him in one of two ways:

- **Option A:** `say` first calls `lean-session.sh restore $$`, the same call as the test launcher's fix, then waits up to 15 s for the notifications name, then sends `notify-send`.
- **Option B:** the watcher's restore shows the saved `last-message.txt` once the shell is back.

Option A keeps `lean-session.sh` unchanged. Option B edits it.

The stand-in test would be `sbtest439.sh`'s pattern, which uses stubs for `lean-session.sh` and `notify-send`.
