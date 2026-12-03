#!/usr/bin/env bash
# BC5 exp 0447 (box side, read only, no emulator, no lock: about 300 MB read): the third title's package on the NAS
# against its installed folder, file by file, for what decides how a start is read: eboot.bin, fakelib, sce_module
# and their "orig" copies, and sce_sys/param.json. The package is mounted by the private bc5-mount at a mountpoint of
# its own with NO disk cache (so the run's cache stays as it is), hashed, unmounted.
# Printed: per tree, per file: md5 prefix, size, path; then which files differ between the two trees, and inside each
# tree whether the current files equal their "orig" copies. File names of the title appear in the output: it stays
# on the box and in the session; only counts and the system-module names go into the record.
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447; B=$E/bin/bc5-mount; M=$E/mntc; D=$HOME/bc5-data/games/TITLE3
PKG=$(ls /var/mnt/nas-bc5/*TITLE3*.pkg 2> /dev/null | head -1)
[ -r "$PKG" ] && [ -d "$D" ] || { echo "cmp3: the package or the installed folder is missing"; exit 1; }
mountpoint -q "$M" 2> /dev/null && { echo "cmp3: $M is mounted"; exit 1; }
mkdir -p "$M"
"$B" mount "$PKG" "$M" > "$E/raw/cmp3-mount.log" 2>&1 &
MP=$!
trap 'fusermount3 -u "$M" 2> /dev/null || fusermount3 -u -z "$M" 2> /dev/null; for _ in $(seq 40); do kill -0 "$MP" 2> /dev/null || break; sleep 0.25; done' EXIT
for _ in $(seq 300); do [ -s "$M/sce_sys/param.json" ] && break; sleep 0.2; done
[ -s "$M/sce_sys/param.json" ] || { echo "cmp3: the mount did not come up"; exit 1; }
hashes() { ( cd "$1" && for p in eboot.bin "eboot.bin orig" fakelib "fakelib orig" sce_module "sce_module orig" sce_sys/param.json; do [ -e "$p" ] && find "$p" -type f -print0 | sort -z | xargs -0 md5sum 2> /dev/null; done | awk '{h = substr($1, 1, 8); $1 = ""; print h $0}' ); }
hashes "$M" > "$E/raw/cmp3-package.txt"
hashes "$D" > "$E/raw/cmp3-installed.txt"
echo "package: $(wc -l < "$E/raw/cmp3-package.txt") files hashed; installed: $(wc -l < "$E/raw/cmp3-installed.txt")"
echo "== package against installed (lines only in one, or with another hash):"
diff "$E/raw/cmp3-package.txt" "$E/raw/cmp3-installed.txt" | grep '^[<>]' | sed 's/^</  package only or differs:/; s/^>/  installed only or differs:/' | head -40
[ -z "$(diff "$E/raw/cmp3-package.txt" "$E/raw/cmp3-installed.txt")" ] && echo "  none: the two trees hold the same files with the same hashes"
for t in package installed; do
  f=$E/raw/cmp3-$t.txt
  echo "== $t: current against its orig copies"
  echo "  eboot.bin: $(awk '$2 == "eboot.bin" {print $1}' "$f") ; orig: $(grep -a ' eboot.bin orig' "$f" | cut -c1-8)"
  for d in fakelib sce_module; do
    echo "  $d: $(grep -ac "^[0-9a-f]* $d/" "$f") files, orig $(grep -ac "^[0-9a-f]* $d orig/" "$f")"
    grep -a "^[0-9a-f]* $d/" "$f" | while read -r h p; do
      o=$(grep -a "^[0-9a-f]* $d orig/${p#"$d"/}\$" "$f" | cut -c1-8)
      echo "    ${p#"$d"/}: $h, orig ${o:-none}$( [ -n "$o" ] && [ "$o" != "$h" ] && echo "  DIFFERS" )"
    done
    grep -a "^[0-9a-f]* $d orig/" "$f" | while read -r h p; do
      n=${p#"$d orig"/}; grep -aq "^[0-9a-f]* $d/$n\$" "$f" || echo "    $n: only in orig ($h)"
    done
  done
done
ls -la --time-style=long-iso "$D" | awk '{print "  " $6, $7, $8, $9, $10}' | head -20
