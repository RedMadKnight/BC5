#!/usr/bin/env python3
# BC5 exp 0448 (tag tf448): the menu launcher without a title id (kit/TITLE-FREE-INVENTORY.md, rows A16 and A17).
#   python3 mklaunch448.py <the live play-any.sh> <out file>
# Reads the live file (never writes it) and writes the new one beside the kit. Named changes, each found exactly once,
# or this stops:
#   - the two per-title scripts become one, play-title.sh, which takes a folder, a package or an image
#     (BC5_PKG_SCRIPT / BC5_IMAGE_SCRIPT still name another script for a test, and default to the one)
#   - the constant with a title id is gone; a folder is started the same way whatever title it holds
#   - an image is started the same way whatever its file name: no library-pack word for any (the build takes a game's
#     own library folder by itself)
# Everything else (the menu, install, uninstall, the lean session, the exit codes) is the live file's, byte for byte.
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, 'rb').read().decode('utf-8')
assert '\r' not in s and 'play-title.sh' not in s, 'not the launcher before this change'


def rep(a, b):
    global s
    assert s.count(a) == 1, '%r found %d times, not once' % (a[:70], s.count(a))
    s = s.replace(a, b)


rep('''#   play-any.sh <game.pkg>      a package: through play-pkg.sh (the second title's settings) or, when
#                               the title is installed, from its folder
''', '''#   play-any.sh <game.pkg>      a package: mounted and started by play-title.sh or, when the title is
#                               installed, from its folder
''')
a = s.index('#   play-any.sh <dump.ffpfsc>   a game image, through ')
b = s.index('#   play-any.sh <directory>')
s = s[:a] + '''#   play-any.sh <dump.ffpfsc>   a game image: mounted by play-title.sh under
#                               ~/bc5-data/mnt/<first word of the file name>, or from its folder
#                               when the title is installed
''' + s[b:]
a = s.index('#   play-any.sh <directory>')
b = s.index('#\n# Experiment 0420: one launcher')
s = s[:a] + '''#   play-any.sh <directory>     an installed game or an unpacked app0 folder: started by play-title.sh
#                               from the folder
# One script starts every title (exp 0448, 2026-12-01): what it does is decided by what the argument is (a folder, a
# package, an image), never by a title id; no title has a word of its own.
''' + s[b:]
a = s.index('PKG_SCRIPT=${BC5_PKG_SCRIPT:-')
b = s.index('GAMES_DIR=${BC5_GAMES_DIR:-')
assert s[a:b].count('\n') == 2 and 'IMAGE_SCRIPT=${BC5_IMAGE_SCRIPT:-' in s[a:b]
s = s[:a] + '''TITLE_SCRIPT=${BC5_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}
PKG_SCRIPT=${BC5_PKG_SCRIPT:-$TITLE_SCRIPT}; IMAGE_SCRIPT=${BC5_IMAGE_SCRIPT:-$TITLE_SCRIPT}  # a test may name another
''' + s[b:]
a = s.index('SECOND_TITLE=')
b = s.index('\n', a) + 1
assert s[a:b].count('=') == 1 and len(s[a:b]) < 40
s = s[:a] + s[b:]
a = s.index('# A game folder through its title')
b = s.index('# A game: an installed title runs from its folder')
assert 'run_dir() {' in s[a:b] and s[a:b].count('\n') <= 16
s = s[:a] + '''# A game folder: the one script with BC5_GAME_DIR; it runs the restart loop itself.
run_dir() {
  local dir=$1
  [ "${BC5_DRY:-0}" = 1 ] && { echo "[dry-run] $TITLE_SCRIPT BC5_GAME_DIR=$dir (title $(dir_title_id "$dir"))"; return 0; }
  BC5_GAME_DIR=$dir "$TITLE_SCRIPT"
}

''' + s[b:]
rep('# A game: an installed title runs from its folder; else the title script mounts the image.', '# A game: an installed title runs from its folder; else the one script mounts the package or the image.')
a = s.index('      if [ "$name" = ')
b = s.index('    fi\n  else\n    say "Not a game:')
blk = s[a:b]
assert blk.count('\n') == 5 and blk.count('"$IMAGE_SCRIPT"') == 2 and 'BC5_SYSMODULES_PACK_DIR=' in blk, 'the image branch is not the one expected'
s = s[:a] + '      BC5_FFPFSC=$path BC5_FFPFSC_MOUNT=$mnt "$IMAGE_SCRIPT"\n' + s[b:]
for w in ('SECOND_TITLE', 'BC5_SYSMODULES_PACK_DIR', 'play-pkg.sh', 'settings)'):
    assert w not in s, w + ' is still in the launcher'
import re
assert not re.search(r'[A-Z]{4}[0-9]{5}', '\n'.join(l for l in s.split('\n') if not l.lstrip().startswith('#'))), 'a title id is still in a code line'
open(dst, 'wb').write(s.encode('utf-8'))
print('mklaunch448: %s written' % dst)
