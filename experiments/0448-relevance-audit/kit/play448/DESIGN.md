# A play without the Plasma desktop (exp 0448, tag play448, 2026-12-02)

The maintainer's yes of 2026-12-02 (yes, change it) to give the box's memory to the game during a play.

## Why

At the first title's memory wall (hostshare-t1m12800*.txt) the Plasma session holds about 0.5-0.7 GiB of process memory:
- plasmashell 115-183 MiB, even though lean stops it for the play;
- kwin 47-93, kded6 28-54, the xdg portals 25-44, kdeconnectd about 40;
- polkit-kde, ksecretd, kaccess, kactivitymanagerd, powerdevil and Xwayland.

It also holds GPU buffers (the compositor's and the presenter's) in GTT.

A gamescope session in its place costs about 0.15-0.2 GiB: gamescope and its Xwayland. That is a net 0.4-0.6 GiB, plus the desktop's GTT buffers.

## How a play runs

1. The desktop shortcut runs `~/bc5-work/play-switch.sh lean|normal`:
   - it writes the mode to `~/.config/bc5/play-mode`;
   - it makes the autologin session `bc5play` (`sudo -n /usr/local/bin/bc5-session-select bc5play`, one sudoers line for exactly that);
   - it logs out of Plasma (`org.kde.Shutdown.logout` through whichever of qdbus6, qdbus, gdbus or dbus-send is installed; the box has no qdbus6).
2. plasma-login-manager logs the user in again: `Relogin=true`, so no greeter. The session is `bc5play` (`/usr/local/share/wayland-sessions/bc5play.desktop`).
3. The session program `/usr/local/bin/bc5-play-session`:
   - FIRST sets the autologin back to `plasma`, so any end of the play (exit, crash, a failed gamescope) returns to the desktop;
   - then runs `gamescope -f -- env BC5_LEAN=<mode> SDL_VIDEODRIVER=x11 ~/bc5-work/play-any.sh`.
   - gamescope takes the display (DRM), and the emulator is its only client, through gamescope's Xwayland.
4. When the emulator exits, gamescope exits and the session ends. plasma-login-manager logs the user back into Plasma.

Fallbacks:
- If the switch is refused (no sudo rule, a missing file), play-switch.sh starts the game in the desktop as today.
- If the logout fails, it sets `plasma` back and does the same.

## What stays as it is

- **Pad.** logind gives the active session's user the input devices (uaccess); input-remapper is a system service.
- **Audio.** PipeWire and WirePlumber are user services started by their sockets in any session; the emulator's SDL audio goes through pipewire-pulse.
- **The frame.** SDL opens an X11 window on gamescope's Xwayland, and the Vulkan presenter makes its surface there.
- **The launchers.** play-any.sh and play-title.sh are unchanged. play-title.sh keeps `DISPLAY` (gamescope's) and only defaults `WAYLAND_DISPLAY`; SDL_VIDEODRIVER=x11 makes SDL ignore it. lean-session.sh's stop finds no plasmashell and changes nothing.
- **Exactly two BC5 shortcuts** stay. Their Exec lines change; the old files go to `~/bc5-work/trash-<date>/pulpit/`, and undo puts them back.

## Unverified, checked by preflight.sh before install

TODO(verify), read-only:
- plasma-login-manager honours `[Autologin] Relogin=true` (its strings carry the key).
- It finds the session file. Read on the box on 2026-12-02 (preflight of 378377c2):
  - no binary of the login manager carries the string `wayland-sessions`;
  - `/etc/plasmalogin.conf` has no `SessionDir` key, and no conf.d other than ours sets one.
  - So it very likely looks through Qt's GenericDataLocation + `wayland-sessions`, that is the `XDG_DATA_DIRS` of the `plasmalogin.service` process (unset or empty: Qt's default `/usr/local/share:/usr/share`).
  - preflight (sudo run) and install read that variable from `/proc/<MainPID>/environ` and require `/usr/local/share` in it. install then checks that `bc5play.desktop` sits in one of its directories.
  - Neither ever runs the binary, whose `--example-config` hangs.
- `org.kde.Shutdown /Shutdown` has `logout` (introspected with the D-Bus client that is installed; gdbus on the box, OK on 2026-12-02).
- gamescope is installed and starts on DRM from a session with no display.

## The Plasma fallback

Three layers keep a failed play from leaving the box at the greeter or in a broken session:
1. `bc5-play-session` sets the autologin back to `plasma` before anything else, so any end of a play that started returns to the desktop.
2. `bc5-session-select bc5play` refuses when `/usr/local/share/wayland-sessions/bc5play.desktop` is missing, so the autologin never names a session that cannot be found (play-switch.sh then starts the game in the desktop).
3. install.sh enables `bc5-play-fallback.service`, a oneshot ordered before `plasmalogin.service`, that runs `bc5-session-select plasma` at every boot. A reboot (also a power cycle through the plug) always lands in Plasma.

If the login manager still does not find the bc5play session after a logout, it shows the greeter. The box stays reachable over ssh. Recover with:

```
sudo /usr/local/bin/bc5-session-select plasma
sudo systemctl restart plasmalogin
```

That logs the user back into Plasma at once. `sudo bash undo.sh` then removes the play session if it is to go. The same two commands recover a logout that did not log in again because `Relogin=true` was not honoured.

## Files (all installed by install.sh with sudo; undo.sh removes them and restores the shortcuts)

| Kit file | Installed as |
|---|---|
| `bc5-session-select` | `/usr/local/bin/bc5-session-select` (root, 755) |
| `bc5-play-session` | `/usr/local/bin/bc5-play-session` (755) |
| `bc5play.desktop` | `/usr/local/share/wayland-sessions/bc5play.desktop` |
| `play-switch.sh` | `~/bc5-work/play-switch.sh` |
| (generated) | `/etc/sudoers.d/bc5-session-select` (the user's two exact commands) |
| (generated) | `/etc/plasmalogin.conf.d/91-bc5-play.conf` (`Relogin=true`) |
| (generated) | `/etc/systemd/system/bc5-play-fallback.service` (enabled; autologin back to `plasma` at boot) |
| (edited, backed up) | the two shortcuts' `Exec=` lines |

## The first test (the top, the box idle)

1. `bash preflight.sh`, then `sudo bash preflight.sh`: every line must read OK.
2. `sudo -E bash install.sh` (as the maintainer's user through sudo).
3. From a shell in the Plasma session (ssh with `systemd-run --user`, or the shortcut): `bash ~/bc5-work/play-switch.sh lean`. Expected:
   - Plasma logs out and gamescope comes up with the emulator;
   - `~/.local/state/bc5/play-session.log` gets one line;
   - after the emulator exits, Plasma is back.
4. Then the first title's memory run inside the play session, with the host sampler. The sampler must not run inside the session: start it from ssh.
