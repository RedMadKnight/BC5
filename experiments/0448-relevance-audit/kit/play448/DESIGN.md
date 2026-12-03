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

## A test run over ssh, with no click at the box (`play448-ssh.sh`, 2026-12-03)

For the first title's memory test inside the play session, started by the top session from ssh.

**What changed in the session program.** `bc5-play-session` runs a one-shot command when
`~/.config/bc5/play-cmd.sh` exists:
- it moves the file to `~/.local/state/bc5/play-cmd-running.sh` before it runs, so one session runs it once;
- gamescope runs that file instead of `play-any.sh`;
- gamescope is no longer `exec`ed: the session writes an end line with gamescope's exit code (`bc5-play-session: end,
  gamescope exit N`), which the ssh script waits for.

**Update on the box.** install.sh copied the old file. Copy the new one, then check it:
```
sudo install -m 755 -o root -g root bc5-play-session /usr/local/bin/bc5-play-session
grep -c play-cmd.sh /usr/local/bin/bc5-play-session
```
The second command must print a count of 1 or more.

**The run** (as the maintainer's user, from ssh, the box idle, BOX-LOCK taken by the top as for any run):
```
bash play448-ssh.sh normal --max 600 -- <the za runner's command line, each argument as it would be typed>
```
For example: `-- env ZA_SL_SRC=... ZA_ON_WORDS="BC5_RUN_ENV=..." bash ~/bc5-work/exp0439/k439/za114.sh f4448 "SW NW"`.

The script:
- refuses when an emulator runs, when the session or the new session program is missing, or when a one-shot file is
  left from an earlier try;
- writes the command (each argument quoted with `printf %q`) and the mode;
- starts the host sampler as a user unit, which outlives the logout because the ssh session keeps the user manager. It
  writes one line per second: MemAvailable, SwapFree, Shmem, gtt_used, vram_used, the PSI "full" total, pgscan_direct,
  pswpin and pswpout;
- selects `bc5play` and logs Plasma out through the session's bus (gdbus);
- waits for the session's start line (120 s), its end line (`--max`) and Plasma's return (120 s);
- stops the sampler and writes `~/bc5-work/exp0448/play448-runs/<date-time>/summary.txt`, with the lowest MemAvailable,
  the highest gtt_used and the session's lines.

**If something goes wrong:**
- **Before the logout:** the autologin goes back to plasma and the one-shot files are removed.
- **If no session starts:** the one-shot files are removed and the recovery is printed: `sudo
  /usr/local/bin/bc5-session-select plasma; sudo systemctl restart plasmalogin`.
- **If the run hangs the GPU:** the box's own watchdogs act as in any run. The next boot logs into Plasma, because the
  session program sets that first and install.sh's `bc5-play-fallback.service` sets it at every boot.

**Checked on the laptop:**
- `bash -n` on both scripts.
- A stand-in run with stub commands (pgrep, systemd-run, systemctl, sudo, and gdbus faking the session's two lines)
  went from the refusals through the logout and both waits to the summary.
- The session program with stub sudo and gamescope:
  - with a one-shot file, it ran the command with BC5_LEAN and SDL_VIDEODRIVER set, removed the file, and logged the
    end line with the command's exit code;
  - without one, it ran `play-any.sh`.
- The quoting kept arguments with spaces and `=` intact.
- Not run on the box: the real logout, gamescope on DRM, and the sampler's `/proc/vmstat` line (the laptop has no
  vmstat).
