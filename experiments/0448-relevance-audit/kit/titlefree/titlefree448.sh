#!/usr/bin/env bash
# BC5 exp 0448 (tag tf448), 2026-12-01: the launchers and the settings file without anything title-specific.
# The maintainer's order is the word to change his files; this script is run by the top session, on that word only.
#   titlefree448.sh check      makes the new files in a temporary directory and checks them; writes nothing of his
#   titlefree448.sh install    check, then: keeps play-any.sh and bc5-run.env beside themselves as *.before-titlefree,
#                              puts the new play-any.sh, the new bc5-run.env and play-title.sh in their place
#   titlefree448.sh undo       puts the two kept files back, removes play-title.sh (--dry: says what it would do)
#   titlefree448.sh saves      lists the save folders that the old per-title launcher kept in a root of its own and
#                              that the one save root does not have; with --do it makes a relative symbolic link for
#                              each in the one root (no save is moved, copied or changed). HIS DATA: only on his word.
# What changes (kit/TITLE-FREE-INVENTORY.md, rows A1 to A18):
#   bc5-run.env    loses its non-comment lines of the two heap-name lists, the library pack and the flip deferral;
#                  every other line stays as it is (made from HIS live file, so nothing of it is in this kit)
#   play-any.sh    made from HIS live file by mklaunch448.py: no title id, one script for a folder, a package, an image
#   play-title.sh  new: that one script. The two per-title scripts are NOT touched and are no longer called.
# The kit directory (this script's) holds: mklaunch448.py, play-title.sh, tfgrep448.py.
# DRY_PATHS (one path per line): each is given to the new play-any.sh with BC5_DRY=1 in check and after install.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}
ANY=$W/play-any.sh; ENVF=$W/bc5-run.env; TITLE=$W/play-title.sh; STATE=$W/titlefree448.state
OLD_ANY=29c616f9  # the launcher this kit was made against; another one is refused
say() { echo "$(date '+%T') titlefree448: $*"; }
die() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }
T=""
trap '[ -n "$T" ] && rm -rf "$T"' EXIT

make_new() { # the three new files in $T, checked
    T=$(mktemp -d) || die "mktemp"
    for f in mklaunch448.py play-title.sh tfgrep448.py; do [ -f "$HERE/$f" ] || die "$f is not beside this script"; done
    [ -f "$ANY" ] && [ -f "$ENVF" ] || die "no $ANY or $ENVF"
    [ "$(m8 "$ANY")" = $OLD_ANY ] || die "play-any.sh is $(m8 "$ANY"), not $OLD_ANY (changed since the kit was made, or already installed)"
    python3 -I "$HERE/mklaunch448.py" "$ANY" "$T/play-any.sh" > "$T/mk.out" 2>&1 || { cat "$T/mk.out"; die "mklaunch448.py"; }
    grep -vE '^[[:space:]]*(BC5_DIRECT_LAZY_NAMES|BC5_DIRECT_EAGER_NAMES|SHADPS4_SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER)=' "$ENVF" > "$T/bc5-run.env"
    local gone; gone=$(( $(wc -l < "$ENVF") - $(wc -l < "$T/bc5-run.env") ))
    [ "$gone" -ge 1 ] && [ "$gone" -le 4 ] || die "the settings file would lose $gone lines, not 1 to 4"
    cp "$HERE/play-title.sh" "$T/play-title.sh" || die "copy play-title.sh"
    bash -n "$T/play-any.sh" && bash -n "$T/play-title.sh" || die "a new script does not parse"
    # nothing title-specific left; the heap names are read from his own files
    local from=("$ENVF"); [ -f "$W/play-pkg.sh" ] && from+=("$W/play-pkg.sh")
    python3 -I "$HERE/tfgrep448.py" --names-from "${from[@]}" --plain "$T/play-any.sh" "$T/play-title.sh" "$T/bc5-run.env" --allow AMM,anon > "$T/grep.out" 2>&1 \
        || { grep "HIT" "$T/grep.out" | head -12; die "something title-specific is left in a new file"; }
    say "new files: play-any.sh $(m8 "$T/play-any.sh"), play-title.sh $(m8 "$T/play-title.sh"), bc5-run.env $(m8 "$T/bc5-run.env") ($gone line(s) fewer); $(tail -1 "$T/grep.out")"
}
dry() { # <play-any.sh> <play-title.sh>: every DRY_PATHS path through the launcher's dry mode
    local n=0 p out
    [ -n "${DRY_PATHS:-}" ] || { say "no shortcut check (DRY_PATHS not given)"; return 0; }
    while IFS= read -r p; do
        [ -n "$p" ] || continue
        out=$(BC5_DRY=1 BC5_TITLE_SCRIPT="$2" BC5_RUN_ENV="${3:-$ENVF}" bash "$1" "$p" 2>&1) || die "the dry start of $p failed: $out"
        case "$out" in *"[dry-run] $2 "*) n=$((n + 1)) ;; *) die "the dry start of $p does not go to the one script: $out" ;; esac
    done <<< "$DRY_PATHS"
    say "the shortcut check passed for $n path(s): each goes to the one script"
}

case "${1:-}" in
    check)
        emu_runs && die "an emulator or a runner's unit runs"
        make_new; dry "$T/play-any.sh" "$T/play-title.sh" "$T/bc5-run.env"
        say "check: ok; nothing written" ;;
    install)
        emu_runs && die "an emulator or a runner's unit runs"
        [ -e "$STATE" ] || [ -e "$ANY.before-titlefree" ] || [ -e "$ENVF.before-titlefree" ] && die "already installed, or kept files are in the way (undo first)"
        [ -e "$TITLE" ] && die "$TITLE exists already"
        make_new; dry "$T/play-any.sh" "$T/play-title.sh" "$T/bc5-run.env"
        cp -p "$ANY" "$ANY.before-titlefree" && cp -p "$ENVF" "$ENVF.before-titlefree" || die "keeping the two files"
        printf 'any=%s env=%s\n' "$(m8 "$ANY")" "$(m8 "$ENVF")" > "$STATE" || die "the state file"
        cp "$T/play-title.sh" "$TITLE.new" && chmod +x "$TITLE.new" && mv "$TITLE.new" "$TITLE" \
            && cp "$T/bc5-run.env" "$ENVF.new" && mv "$ENVF.new" "$ENVF" \
            && cp "$T/play-any.sh" "$ANY.new" && chmod +x "$ANY.new" && mv "$ANY.new" "$ANY" || die "writing a new file: run undo"
        [ "$(m8 "$ANY")" = "$(m8 "$T/play-any.sh")" ] && [ "$(m8 "$ENVF")" = "$(m8 "$T/bc5-run.env")" ] && [ "$(m8 "$TITLE")" = "$(m8 "$T/play-title.sh")" ] || die "a file does not read back: run undo"
        dry "$ANY" "$TITLE"
        say "installed: play-any.sh $(m8 "$ANY"), play-title.sh $(m8 "$TITLE"), bc5-run.env $(m8 "$ENVF"); kept: play-any.sh.before-titlefree, bc5-run.env.before-titlefree"
        say "undo: bash $HERE/titlefree448.sh undo" ;;
    undo)
        emu_runs && die "an emulator or a runner's unit runs"
        [ -f "$STATE" ] && [ -f "$ANY.before-titlefree" ] && [ -f "$ENVF.before-titlefree" ] || die "nothing to undo (no state file or no kept files)"
        a=$(sed -n 's/^any=\([0-9a-f]*\) .*/\1/p' "$STATE"); e=$(sed -n 's/.* env=\([0-9a-f]*\)$/\1/p' "$STATE")
        [ "$(m8 "$ANY.before-titlefree")" = "$a" ] && [ "$(m8 "$ENVF.before-titlefree")" = "$e" ] || die "a kept file is not the one that was kept"
        [ "${2:-}" = --dry ] && { say "dry: would put back play-any.sh $a and bc5-run.env $e and remove play-title.sh; nothing written"; exit 0; }
        cp -p "$ANY.before-titlefree" "$ANY" && cp -p "$ENVF.before-titlefree" "$ENVF" || die "putting a file back"
        [ "$(m8 "$ANY")" = "$a" ] && [ "$(m8 "$ENVF")" = "$e" ] || die "a file does not read back"
        rm -f "$TITLE" "$ANY.before-titlefree" "$ENVF.before-titlefree" "$STATE"
        say "undone: play-any.sh $a, bc5-run.env $e; play-title.sh removed" ;;
    saves)
        OLD=$W/_SaveData-pkg-play; NEW=$W/_SaveData; n=0
        [ -d "$OLD" ] || { say "no $OLD: nothing to link"; exit 0; }
        for d in "$OLD"/*/; do
            [ -d "$d" ] || continue
            b=$(basename "$d")
            if [ -e "$NEW/$b" ] || [ -L "$NEW/$b" ]; then say "saves: $NEW/$b exists already: left alone"; continue; fi
            n=$((n + 1))
            if [ "${2:-}" = --do ]; then mkdir -p "$NEW" && ln -s "../_SaveData-pkg-play/$b" "$NEW/$b" && say "saves: linked $NEW/$b -> ../_SaveData-pkg-play/$b" || die "the link for $b"
            else say "saves: would link $NEW/$b -> ../_SaveData-pkg-play/$b"; fi
        done
        say "saves: $n folder(s)$([ "${2:-}" = --do ] || echo "; nothing written (give --do, on the maintainer's word)")" ;;
    *) echo "usage: titlefree448.sh check | install | undo [--dry] | saves [--do]"; exit 2 ;;
esac
