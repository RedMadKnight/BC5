#!/usr/bin/env python3
# BC5 exp 0448 (tag tf448), part C: the two test runners around the ONE launcher script.
#   python3 mkrun448.py <k439/za114.sh> <k439/zs114.sh> <out dir>
# The runners of exp 0439 derive a launcher for each run from a per-title script (a copy of the image launcher; the
# live package launcher with seven lines changed). The new menu launcher no longer calls those, so an acceptance
# through them would not test what the shortcuts start. This writes za114t.sh and zs114t.sh: the same runners, arms,
# routes, save copies, locks and result lines, with the run's launcher derived from play-title.sh by ONE changed line
# (its working directory) and everything else given as words of the start:
#   the binary                      BC5_EMU
#   the run's save-memory copy      KYTY_BC5_SAVEDATA_DIR (play-title.sh never replaces a root given in the environment)
#   the package's block cache       BC5_MOUNT_DISK_CACHE
#   the run's logs                  BC5_PLAY_LOG, BC5_MOUNT_LOG
#   an image (first runner, when no ZA_GAME_DIR is given)   ZA_IMAGE=<file> [ZA_IMAGE_MOUNT=<dir>]: started through a
#                                   link in the run's directory, so that a file name with spaces is one word
#   extra emulator arguments        BC5_PLAY_ARGS through ZA_EXTRA / ZS_EXTRA (for example --fullscreen)
# The script to derive from: ZA_TITLE_SCRIPT / ZS_TITLE_SCRIPT (default ~/bc5-work/play-title.sh; before part B is
# installed, name the kit's copy). Each change below is found exactly once in the runner it is made in, or this stops.
# Reads the two runners (never writes them); they are the box's files and are not in this kit.
import os
import sys

za, zs, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)


def load(p):
    s = open(p, 'rb').read().decode('utf-8')
    assert '\r' not in s
    return s


def rep(s, a, b, what):
    assert s.count(a) == 1, '%s: %r found %d times, not once' % (what, a[:60], s.count(a))
    return s.replace(a, b)


# ---- the first runner ----
s = load(za)
assert 'play-title.sh' not in s
s = rep(s, 'LA=$D/play439-za.sh; sed -e "s#^cd ~/bc5-work\\$#cd $WD  \\# exp 0439 za114: the run\'s own working directory#" "$K/play439.sh" > "$LA"',
        'TB=${ZA_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}; LA=$D/play-title-za.sh; sed -e "s#^cd ~/bc5-work\\$#cd $WD  \\# exp 0439 za114: the run\'s own working directory#" "$TB" > "$LA" # exp 0448 (tf448): derived from the ONE launcher script',
        'za: the derived launcher')
s = rep(s, '[ "$(diff "$K/play439.sh" "$LA" | grep -c \'^>\')" = 1 ]', '[ "$(diff "$TB" "$LA" | grep -c \'^>\')" = 1 ]', 'za: the one-line test')
s = rep(s, 'X="BC5_LEAN=$LEAN BC5_LOGS=1 P439_BIN=$B KYTY_BC5_SAVEDATA_DIR=$D/save WAYLAND_DISPLAY=$wl $W"',
        'X="BC5_LEAN=$LEAN BC5_LOGS=1 BC5_EMU=$B KYTY_BC5_SAVEDATA_DIR=$D/save WAYLAND_DISPLAY=$wl $W" # exp 0448 (tf448): the binary as BC5_EMU',
        'za: the word list')
a = '    X="$X ${ZA_EXTRA:-}"'
assert s.count(a) == 1, 'za: the ZA_EXTRA line'
s = s.replace(a, '''    if [ -z "${ZA_GAME_DIR:-}" ]; then # exp 0448 (tf448): no folder given: an image, through a link without spaces
        [ -r "${ZA_IMAGE:-}" ] || { echo "za: no ZA_GAME_DIR and no readable ZA_IMAGE (the image file)"; : > "$L"; break; }
        ln -s "$ZA_IMAGE" "$D/image.ffpfsc" && X="$X BC5_FFPFSC=$D/image.ffpfsc BC5_FFPFSC_MOUNT=${ZA_IMAGE_MOUNT:-$HOME/bc5-data/mnt/$T1}" || { echo "za: the image link"; : > "$L"; break; }
    fi
''' + a)
s = rep(s, '($(grep -c \'exp 0439 za114\' "$LA") line changed)', '($(grep -c \'exp 0439 za114\' "$LA") line changed from $TB)', 'za: the printed line')
open(os.path.join(out, 'za114t.sh'), 'wb').write(s.encode('utf-8'))

# ---- the second runner ----
s = load(zs)
assert 'play-title.sh' not in s
a = s.index('    LA=$D/play-pkg-439.sh\n')
b = s.index('    nch=$(diff "$W/play-pkg.sh" "$LA" | grep -c \'^>\')\n')
blk = s[a:b]
assert blk.count('\n') == 8 and blk.count(' -e "s#') == 7 and '"$W/play-pkg.sh" > "$LA"' in blk, 'zs: the seven-line sed is not the one expected'
s = s[:a] + '''    TB=${ZS_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}; LA=$D/play-title-zs.sh # exp 0448 (tf448): derived from the ONE launcher script
    sed -e "s#^cd ~/bc5-work\\$#cd $WD  \\# exp 0439 zs114#" "$TB" > "$LA"
    LG=$D/play-pkg-lean.log; [ "$LEAN" = 0 ] && LG=$D/play-pkg.log
    X="$X BC5_EMU=$B KYTY_BC5_SAVEDATA_DIR=$WD/_SaveData-pkg-play BC5_MOUNT_DISK_CACHE=$Z/cache BC5_PLAY_LOG=$LG BC5_MOUNT_LOG=$D/play-pkg-mount.log" # what the seven changed lines carried, as words
''' + s[b:]
s = rep(s, '    nch=$(diff "$W/play-pkg.sh" "$LA" | grep -c \'^>\')\n', '    nch=$(diff "$TB" "$LA" | grep -c \'^>\')\n', 'zs: the count')
s = rep(s, '[ "$nch" = 7 ] && bash -n "$LA" && chmod +x "$LA" || { echo "zs: the derived launcher has $nch changed lines (not 7) or does not parse"',
        '[ "$nch" = 1 ] && bash -n "$LA" && chmod +x "$LA" || { echo "zs: the derived launcher has $nch changed lines (not 1) or does not parse"', 'zs: the test')
s = rep(s, 'play-pkg.sh $(md5sum < "$W/play-pkg.sh" | cut -c1-8)', 'the launcher script $(md5sum < "${ZS_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}" | cut -c1-8)', 'zs: the start line')
open(os.path.join(out, 'zs114t.sh'), 'wb').write(s.encode('utf-8'))
print('mkrun448: za114t.sh, zs114t.sh written to %s' % out)
