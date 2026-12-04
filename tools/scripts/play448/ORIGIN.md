# The play session without the Plasma desktop: installed files

Copies of `experiments/0448-relevance-audit/kit/play448/` as on main at b0034fb5, unchanged. They are the files that
`tools/scripts/bc5-setup.sh` (component `session`) installs. The design and the first test are in that kit's `DESIGN.md`.

| File | md5 | Installed as |
| --- | --- | --- |
| bc5-session-select | aab57b50f4d003fb762f5673fbbe9ab7 | /usr/local/bin/bc5-session-select (root, 755) |
| bc5-play-session | 496edb8f7d64c4a5ef55a520d4ffa4a6 | /usr/local/bin/bc5-play-session (755) |
| bc5play.desktop | b10e0e16720e9637db5d1b98dc6b9f63 | /usr/local/share/wayland-sessions/bc5play.desktop (644) |
| play-switch.sh | f965fb1884dc83e8620359898054c30c | ~/bc5-work/play-switch.sh (755), what the two desktop shortcuts run |

bc5-setup.sh writes the other files of the kit's `install.sh` itself, with the same contents: the sudoers line, the
Relogin drop-in and bc5-play-fallback.service.
