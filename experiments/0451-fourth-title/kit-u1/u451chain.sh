#!/usr/bin/env bash
# BC5 exp 0451, kit u1 (tags ai451, tr451, ap451, ec451, ce451; mkr451p.py's seven ports, mkr451s.py's six): B1 of the
# shared swap from kitS9 to t4t's sources. The frs-style chain of exp 0448 for this kit, build only: the acceptance ran
# on t4t (the fourth title in exp 0451's RUNS.md, the other three in "top acceptance u1"), so this chain has no run
# steps. Twelve tree files from the kit's new/, each checked old=new against TREE_PINS; the backend is the export's own
# (BE_CHANGED empty), the archive the shared one. Built as build451.sh builds: priv448frs9's sources (the shared binaries'
# own) as the base, the shared build directories' compile commands (exp 0448's build0438.py emu), into d/priv451u1.
# Then the switch words against the shared binaries (nothing lost, gained exactly EXTRA_GAINED), the tree diff the swap
# will produce (NEW_T, from a scratch clone sharing the tree's objects; the tree is not written), and the pins filled in.
# Run: systemd-run --user --unit=x451u1 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \
#        --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u1-kit/u451chain.sh
# Nothing shared is written; no emulator is started.
set -u
export LC_ALL=C
W=$HOME/bc5-work; X=$W/exp0451; K4=${U451_KIT:-$X/bake0451u1-kit}; R=$X/raw-u451u1
TREE=$HOME/src/KytyPlus; BT=$W/d19/export/backend; SA=$W/backend-ubuntu/libbc5_backend.a; L=$W/BOX-LOCK
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator
F9=$W/exp0448/d/priv448frs9; B38=$W/exp0448/frs9/build0438.py; TFG=$W/exp0448/tfgrep448.py
OENV=$W/bc5-run.env; OPKG=$W/play-pkg.sh; CE=$W/exp0448/run-clean.env
BONLY=${U451_BUILD_ONLY:-0}; BASE=f266548
say() { echo "u451chain: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
words() { strings -a "$1" | grep -xE '(BC5|KYTY)_[A-Z0-9_]+' | sort -u; }
[ "$BONLY" = 1 ] || stop "U451_BUILD_ONLY=1 is required: this chain is B1 only (the build), no run"
[ -r "$K4/pins0451u1.inc" ] || stop "no $K4/pins0451u1.inc"
. "$K4/pins0451u1.inc"
E=$X/d/$CAND_DIR; S=$E/src/kyty
mkdir -p "$R" || exit 1
exec 9> "$X/unit-u451u1.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-u451u1.lock"
# ---- refusals ----
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80"
for f in "$B38" "$TFG" "$OENV" "$OPKG" "$CE" "$HOME/bc5-toolchain/env.sh"; do [ -f "$f" ] || stop "no $f"; done
TH=$(git -c core.autocrlf=false -c core.safecrlf=false -C "$TREE" diff --no-color "$BASE" | md5sum | cut -c1-8)
[ "$TH" = "$OLD_T" ] || stop "the tree diff is $TH, not $OLD_T (the kitS9 swap)"
[ "$(m8 "$BT/src/direct.cpp")" = "$OLD_D" ] || stop "the export's direct.cpp is not $OLD_D"
[ -z "${BE_CHANGED// /}" ] || stop "BE_CHANGED is not empty: this kit changes no backend file"
[ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$SA")" = "$OLD_A" ] || stop "the shared set is not $OLD_N / $OLD_L / $OLD_A (the kitS9 swap)"
[ "$(m8 "$F9/normal/kyty_emulator")" = "$OLD_N" ] && [ "$(m8 "$F9/lean/kyty_emulator")" = "$OLD_L" ] || stop "$F9 is not the shared build"
[ "$(ls -1 "$K4/new" | wc -l)" = "$(echo $TREE_PINS | wc -w)" ] || stop "new/ does not hold exactly the files of TREE_PINS"
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), $FREE GB free, build only; base kitS9 (tree $TH, normal $OLD_N, lean $OLD_L, archive $OLD_A)"
# ---- 1. the inputs ----
rm -rf "$E"; mkdir -p "$E/raw" "$(dirname "$S")" && cp -a "$F9/src/kyty" "$S" || stop "copy the base"
UNITS=$(cd "$S" && find src -name '*.cpp' | sort | tr '\n' ' ')
for p in $TREE_PINS; do f=${p%%=*}; o=${p#*=}; o=${o%%=*}; n=${p##*=}
    [ "$(m8 "$TREE/$f")" = "$o" ] || stop "the tree's $f is $(m8 "$TREE/$f"), not $o"
    [ ! -f "$S/$f" ] || [ "$(m8 "$S/$f")" = "$o" ] || stop "the base's $f is $(m8 "$S/$f"), not $o"
    [ "$(m8 "$K4/new/$(basename "$f")")" = "$n" ] || stop "new/$(basename "$f") is not $n"
    mkdir -p "$(dirname "$S/$f")" && cp "$K4/new/$(basename "$f")" "$S/$f" || stop "copy $f"
    case " $UNITS " in *" $f "*) ;; *) UNITS="$UNITS$f " ;; esac # a file the base does not carry is a unit of its own
    echo "$f $o -> $n"
done
# nothing title-specific: the heap names are read from the files that carry them today, never from this kit
python3 -I "$TFG" --names-from "$OENV" "$OPKG" --code "$K4"/new/*.cpp --plain "$CE" --allow AMM,anon > "$R/grep.out" 2>&1
GR=$?
tail -1 "$R/grep.out" | cut -c1-300
[ "$GR" = 0 ] || { grep -a "HIT" "$R/grep.out" | cut -c1-220 | head -20; stop "something title-specific is left: $R/grep.out"; }
# the tree diff the swap will leave (NEW_T): a scratch clone sharing the tree's objects, the tree's own diff applied
# with --index (the tree's new files are in its index, so its diff shows them; it must read OLD_T), then new/ copied
# in. The shared tree is only read.
SC=$E/treescratch; NT=""
rm -rf "$SC"
if git clone -q --shared --no-checkout "$TREE" "$SC" > "$R/scratch.out" 2>&1 && git -C "$SC" -c advice.detachedHead=false checkout -q "$BASE" >> "$R/scratch.out" 2>&1 \
   && git -c core.autocrlf=false -c core.safecrlf=false -C "$TREE" diff --no-color --binary "$BASE" > "$R/tree.diff" \
   && git -c core.autocrlf=false -C "$SC" apply --index --whitespace=nowarn "$R/tree.diff" >> "$R/scratch.out" 2>&1; then
    T0=$(git -c core.autocrlf=false -c core.safecrlf=false -C "$SC" diff --no-color "$BASE" | md5sum | cut -c1-8)
    if [ "$T0" = "$OLD_T" ]; then
        for p in $TREE_PINS; do f=${p%%=*}; cp "$K4/new/$(basename "$f")" "$SC/$f" || stop "scratch copy $f"; done
        NT=$(git -c core.autocrlf=false -c core.safecrlf=false -C "$SC" diff --no-color "$BASE" | md5sum | cut -c1-8)
        say "tree diff after the swap: $NT (the scratch clone read $T0 before new/)"
    else say "the scratch clone reads $T0, not $OLD_T: NEW_T is left TO-FILL"; fi
else say "the scratch clone failed ($R/scratch.out): NEW_T is left TO-FILL"; fi
rm -rf "$SC" "$R/tree.diff"
# ---- 2. the build ----
( set +u; . "$HOME/bc5-toolchain/env.sh"
  for v in normal lean; do
      b=$W/kytyplus-build$([ $v = lean ] && echo -lean); bin=$E/$v/kyty_emulator
      mkdir -p "$E/$v"
      (cd "$b" && ninja -t compdb -x) > "$E/$v/compdb.json" 2> "$E/raw/compdb-$v.err" || { echo "compdb $v failed"; exit 1; }
      nice -n 19 ionice -c 3 python3 -I "$B38" emu "$E/$v/compdb.json" "$S" "$E/$v" "$b" "$bin" "ARCHIVE=$SA" $UNITS > "$E/raw/build-$v.out" 2>&1
      rc=$?; echo "$v: rc $rc, errors $(grep -c 'error:' "$E/raw/build-$v.out")"
      [ "$rc" = 0 ] && [ -x "$bin" ] || { grep -m10 'error:' "$E/raw/build-$v.out"; exit 1; }
  done ) > "$R/build.out" 2>&1 || { cat "$R/build.out"; stop "build: $R/build.out"; }
cat "$R/build.out"
mkdir -p "$E/backend" && cp -p "$SA" "$E/backend/libbc5_backend.a" || stop "copy the archive" # the swap takes it from the candidate
PN=$E/normal/kyty_emulator; PL=$E/lean/kyty_emulator; N1=$(m8 "$PN"); L1=$(m8 "$PL"); A1=$(m8 "$E/backend/libbc5_backend.a")
[ "$A1" = "$NEW_A" ] || stop "the candidate's archive is $A1, not $NEW_A"
say "build: normal $N1, lean $L1, archive $A1"
# ---- 3. the words: nothing lost, gained exactly EXTRA_GAINED, in both builds ----
for v in normal lean; do
    old=$([ $v = lean ] && echo "$LB" || echo "$NB"); new=$E/$v/kyty_emulator
    words "$old" > "$R/words-old-$v.txt"; words "$new" > "$R/words-new-$v.txt"
    GA=$(comm -13 "$R/words-old-$v.txt" "$R/words-new-$v.txt" | tr '\n' ' '); LO=$(comm -23 "$R/words-old-$v.txt" "$R/words-new-$v.txt" | tr '\n' ' ')
    [ -z "${LO// /}" ] || stop "the $v build lost a word: [$LO]"
    for w in $GA; do case " $EXTRA_GAINED " in *" $w "*) ;; *) stop "the $v build gained $w, not in EXTRA_GAINED" ;; esac; done
    for w in $EXTRA_GAINED; do case " $GA " in *" $w "*) ;; *) stop "the $v build lacks $w of EXTRA_GAINED" ;; esac; done
    say "words: $v gained [${GA% }], lost none"
done
# ---- 4. against the accepted t4t ----
for v in normal lean; do
    t=$X/d/t4t/$v/kyty_emulator; want=$([ $v = lean ] && echo "$T4T_L" || echo "$T4T_N")
    if [ ! -f "$t" ]; then say "t4t's $v binary is gone: not compared"
    elif [ "$(m8 "$E/$v/kyty_emulator")" = "$want" ]; then say "$v: byte-identical to the accepted t4t ($want)"
    else
        # the source path is compiled in (__FILE__ of asserts and logs): compare the text with the two build paths unified
        DS=$(diff <(strings -a "$t" | sed "s#$X/d/t4t/#@D/#g") <(strings -a "$E/$v/kyty_emulator" | sed "s#$E/#@D/#g") | grep -c '^[<>]')
        say "$v: differs from t4t's $want; strings that differ once the build directory is unified: $DS; sizes $(stat -c %s "$t") / $(stat -c %s "$E/$v/kyty_emulator")"
    fi
done
# ---- 5. the pins ----
sed -i -e "s/^NEW_N=TO-FILL\$/NEW_N=$N1/" -e "s/^NEW_L=TO-FILL\$/NEW_L=$L1/" "$K4/pins0451u1.inc" || stop "fill the pins"
[ -n "$NT" ] && { sed -i "s/^NEW_T=TO-FILL\$/NEW_T=$NT/" "$K4/pins0451u1.inc" || stop "fill NEW_T"; }
. "$K4/pins0451u1.inc"
[ "$NEW_N" = "$N1" ] && [ "$NEW_L" = "$L1" ] || stop "pins0451u1.inc reads NEW_N $NEW_N / NEW_L $NEW_L, not $N1 / $L1 (filled by an earlier B1? reset them to TO-FILL)"
say "B1 done (U451_BUILD_ONLY=1): normal $N1, lean $L1, archive $A1, tree after the swap ${NT:-TO-FILL}; pins0451u1.inc $(m8 "$K4/pins0451u1.inc"); no run"
say "next (the top): bash $K4/swap0451u1.sh check; then DRY_PATHS=... bash $K4/swap0451u1.sh swap"
