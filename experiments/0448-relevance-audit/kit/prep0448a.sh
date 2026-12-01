#!/usr/bin/env bash
# BC5 exp 0448, the "no behaviour change" bake, cut 1: the build's inputs, from the LIVE shared tree (KytyPlus f266548 +
# main's series 0001-0003; the unit bc5LleAgc.cpp must be b479b513) and the backend export, with mk0448a.py applied.
# Everything is written under ~/bc5-work/exp0448/dc; nothing shared is written. The build script is exp 0439's
# (2026-11-29, after the combined build stopped on 'bc5/post_rule.hpp' file not found: a SECOND line of the copy
# changes too. The script copies a fixed list of headers into its private tree, so a header a cut adds never got
# there. The extra units' loop now also makes each unit's directory and copies the headers named in EXTRA_HDR from
# be/include/bc5 to both include places, the emulator unit's and the backend's. EXTRA_HDR is the chain's.)
# box439b3.sh, taken as a copy with ONE line changed: where that script stops on any switch word lost, this bake loses
# words on purpose (the ignored words and the label-reset names), so the copy stops only on a lost word that is not in
# EXPECT_LOST. The copy is refused unless exactly one line differs and it parses.
#   G448=abc bash prep0448a.sh      G448: the groups mk0448a.py applies (abc, ab, a, ac: for a bisect)
#   C448=es  adds the dead-code cut 2, block 1, on top of cut 1 (mk0448c.py --tags: e the backend device's seven
#            exp-0380 arms, s BC5_DIRECT_SKIP_PGM); needs G448=abc; empty: not applied. A tag f adds block 2
#            (mk0448d.py: the CP check pass without the six arms only the device called; needs e): the export's
#            indirect_check.cpp and its header go into be/, its test file into betest/ for the chain's test step
#   L448=jg  adds the lean bake's cut 1 on top (mk0448l.py --tags: j the journal, g the crumbs gate); empty: not applied
#   T448=t   adds cut T (mk0448t.py: no title-keyed code: the title table and its detection out of
#            switch_defaults.hpp, the menu's title-id comparison out of settingsOverlay.cpp, which joins the build)
#   W448=eqg adds cut W (mk0448w.py: the bounds that waited a fixed time and then went on end the run with the
#            fault record instead: e the EFAULT resync, q the 10-s proceed of a deferred queue, g the given-up wait)
#   P448=p   adds cut P (mk0448p.py: the post race's fix; post/post_rule.hpp goes into be/include/bc5 as a backend
#            header, post/post_rule_test.cpp into betest/ for the chain's test step); gains BC5_0448_POST_AFTER_FLIGHT
#   S448=sq  adds the lean bake's cut 2 on top (mk0448s.py --tags: s the CPU tests' seams out of lean, q the reader
#            and the defaults row of BC5_DIRECT_JOURNAL_QUIET out of lean; q needs L448 with j); empty: not applied
# It prints NEW_PINS, BE_PINS, EXPECT_LOST and the build line; chain0448a.sh reads them from this output.
# Two bases, told apart by the tree's unit: b479b513 = the live tree before bake 0448a (mk0448a.py is applied first);
# 6c191c41 = the shared tree after the swap of bake 0448a (cut 1 is already in it: mk0448a.py is NOT applied, the
# export's direct.cpp must be c666fb63 and switch_defaults.hpp 20a9663f, and C448 or L448 must name something to add).
# A third base since the swap of 2026-11-29 06:28, the one the box has now: 49237a33 = the shared tree after bake 0448a
# as it was swapped, parts a t p (cut 1, cut T and cut P are in it). mk0448a.py is not applied; T448 and P448 are
# refused (nothing to add); the export's direct.cpp must be c666fb63, switch_defaults.hpp 716a58d0 and the export must
# hold include/bc5/post_rule.hpp, which is taken into be/ so that the build script's copy puts it in both include
# places (the unit includes it since the bake); C448, L448, S448 or W448 must name something to add. 6c191c41 (part a
# alone) never became a shared tree; its branch stays for a stand-in.
# On that base settingsOverlay.cpp (cut T changed it) is taken into new/ unpatched, so the chain compiles it: the
# shared build directories were not rebuilt at the swap, and a unit the private build does not compile is linked
# from their objects, which for the units the bake changed are older than the tree (the census build of 06:43 got
# three of cut 1's words back that way). audio.cpp and libNpCppWebApi.cpp were in the list already.
set -u
export LC_ALL=C LANGUAGE=C
TREE=$HOME/src/KytyPlus; BTREE=$HOME/bc5-work/d19/export/backend; X=$HOME/bc5-work/exp0448; D=$X/dc; X39=$HOME/bc5-work/exp0439
G=${G448:-abc}
m8() { md5sum < "$1" | cut -c1-8; }
stop() { echo "prep0448a STOP: $*"; exit 1; }
[ -f "$X/mk0448a.py" ] || stop "mk0448a.py is not in $X"
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the live tree"
case $(m8 "$TREE/src/libs/bc5LleAgc.cpp") in
    b479b513) BASE448=live ;;
    6c191c41) BASE448=cut1
        [ "$(m8 "$BTREE/src/direct.cpp")" = c666fb63 ] && [ "$(m8 "$TREE/src/bc5/switch_defaults.hpp")" = 20a9663f ] || stop "the unit is cut 1 but direct.cpp or switch_defaults.hpp is not (c666fb63, 20a9663f)"
        [ "$G" = abc ] || stop "on the swapped tree cut 1 is whole: G448 must be abc or unset"
        [ -n "${C448:-}${L448:-}${S448:-}${T448:-}${W448:-}${P448:-}" ] || stop "on the swapped tree there is nothing to build without C448, L448, S448, T448, W448 or P448" ;;
    49237a33) BASE448=bake
        [ "$(m8 "$BTREE/src/direct.cpp")" = c666fb63 ] && [ "$(m8 "$TREE/src/bc5/switch_defaults.hpp")" = 716a58d0 ] || stop "the unit is bake 0448a's but direct.cpp or switch_defaults.hpp is not (c666fb63, 716a58d0)"
        [ "$(m8 "$BTREE/include/bc5/post_rule.hpp")" = 49d9ca66 ] || stop "the export's include/bc5/post_rule.hpp is not 49d9ca66 (bake 0448a's)"
        [ "$G" = abc ] || stop "on the swapped tree cut 1 is whole: G448 must be abc or unset"
        [ -z "${T448:-}${P448:-}" ] || stop "on the tree after bake 0448a cut T and cut P are in already: T448 and P448 must be empty"
        [ -n "${C448:-}${L448:-}${S448:-}${W448:-}" ] || stop "on the tree after bake 0448a there is nothing to build without C448, L448, S448 or W448" ;;
    *) stop "the tree unit is $(m8 "$TREE/src/libs/bc5LleAgc.cpp"): not 49237a33 (the shared tree after bake 0448a), b479b513 (before it) or 6c191c41 (part a alone)" ;;
esac
echo "BASE448=\"$BASE448\""
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "exp 0439's box439b3.sh or build0438.py is not in $X39/d2"
rm -rf "$D"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" "$D/mk" || stop mkdir
# the files box439b3.sh builds from, as exp 0439's prep takes them, plus the two units this bake adds (EXTRA_KY)
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/libs/audio.cpp src/libs/libNpCppWebApi.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp include/bc5/post_rule.hpp; do
    [ -f "$BTREE/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BTREE/$f" "$D/be/$f" || stop "copy $f"; }
done
# mk0448a.py takes its seven files from one directory, by base name
if [ "$BASE448" = bake ]; then # a unit the bake changed and no cut here patches: compiled from the tree all the same
    cp "$TREE/src/graphics/presentation/settingsOverlay.cpp" "$D/new/" && [ "$(m8 "$D/new/settingsOverlay.cpp")" = 403f2915 ] || stop "the tree settingsOverlay.cpp is not 403f2915 (bake 0448a)"
fi
MK="bc5LleAgc.cpp libAmpr.cpp audio.cpp atrac9_decoder.h libNpCppWebApi.cpp switch_defaults.hpp"
for f in $MK; do cp "$D/new/$f" "$D/mk/" || stop "mk copy $f"; done
cp "$D/be/src/direct.cpp" "$D/mk/" || stop "mk copy direct.cpp"
if [ "$BASE448" = live ]; then python3 -I "$X/mk0448a.py" --groups "$G" "$D/mk" || stop "mk0448a.py (groups $G)"
else echo "base: the swapped tree ($BASE448); cut 1 is in it, mk0448a.py is not applied"; fi
if [ -n "${C448:-}" ]; then # cut 2 goes on top of the whole of cut 1
    [ "$G" = abc ] || stop "C448 needs G448=abc"
    [ -f "$X/mk0448c.py" ] || stop "C448 is set and mk0448c.py is not in $X"
    C1=$(printf '%s' "$C448" | tr -d f)
    [ -z "$C1" ] || python3 -I "$X/mk0448c.py" --tags "$C1" "$D/mk" || stop "mk0448c.py (tags $C1)"
    case $C448 in *f*)
        case $C448 in *e*) ;; *) stop "C448 tag f needs tag e" ;; esac
        [ -f "$X/mk0448d.py" ] || stop "C448 has f and mk0448d.py is not in $X"
        mkdir -p "$D/mkd" "$D/betest" || stop mkdir
        cp "$BTREE/src/indirect_check.cpp" "$BTREE/include/bc5/indirect_check.hpp" "$BTREE/tests/indirect_check_test.cpp" "$D/mkd/" || stop "copy the check pass from the export"
        [ "$(m8 "$D/mkd/indirect_check.cpp")" = f07ba4bf ] && [ "$(m8 "$D/mkd/indirect_check.hpp")" = 389f6add ] && [ "$(m8 "$D/mkd/indirect_check_test.cpp")" = 0ef8a4fe ] \
            || stop "the export's check pass is not f07ba4bf / 389f6add / 0ef8a4fe (main's)"
        python3 -I "$X/mk0448d.py" "$D/mkd" || stop "mk0448d.py"
        [ "$(m8 "$D/mkd/indirect_check.cpp")" = a06f9660 ] && [ "$(m8 "$D/mkd/indirect_check.hpp")" = d8d5b6d0 ] && [ "$(m8 "$D/mkd/indirect_check_test.cpp")" = f7d10fdd ] \
            || stop "mk0448d.py did not make a06f9660 / d8d5b6d0 / f7d10fdd"
        cp "$D/mkd/indirect_check.cpp" "$D/be/src/" && cp "$D/mkd/indirect_check.hpp" "$D/be/include/bc5/" && cp "$D/mkd/indirect_check_test.cpp" "$D/betest/" || stop "copy the cut check pass"
        echo "indirect_check.cpp f07ba4bf -> a06f9660; indirect_check.hpp 389f6add -> d8d5b6d0; indirect_check_test.cpp 0ef8a4fe -> f7d10fdd" ;;
    esac
fi
if [ -n "${L448:-}" ]; then # the lean bake follows the dead-code bake: its edits go on top
    [ -f "$X/mk0448l.py" ] || stop "L448 is set and mk0448l.py is not in $X"
    python3 -I "$X/mk0448l.py" --tags "$L448" "$D/mk" || stop "mk0448l.py (tags $L448)"
fi
if [ -n "${T448:-}" ]; then # cut T: the defaults header (after cut 1) and the settings overlay, which this cut adds to the build
    [ -f "$X/mk0448t.py" ] || stop "T448 is set and mk0448t.py is not in $X"
    cp "$TREE/src/graphics/presentation/settingsOverlay.cpp" "$D/mk/" || stop "copy settingsOverlay.cpp"
    python3 -I "$X/mk0448t.py" "$D/mk" || stop "mk0448t.py"
    cp "$D/mk/settingsOverlay.cpp" "$D/new/settingsOverlay.cpp" || stop "copy back settingsOverlay.cpp"
    echo "settingsOverlay.cpp $(m8 "$TREE/src/graphics/presentation/settingsOverlay.cpp") -> $(m8 "$D/mk/settingsOverlay.cpp")"
fi
if [ -n "${W448:-}" ]; then # cut W: the unit only
    [ -f "$X/mk0448w.py" ] || stop "W448 is set and mk0448w.py is not in $X"
    python3 -I "$X/mk0448w.py" --tags "$W448" "$D/mk" || stop "mk0448w.py (tags $W448)"
fi
if [ -n "${P448:-}" ]; then # cut P: the unit, a backend header and its test
    [ -f "$X/mk0448p.py" ] && [ -f "$X/post/post_rule.hpp" ] && [ -f "$X/post/post_rule_test.cpp" ] || stop "P448 is set and mk0448p.py or post/post_rule.hpp or post/post_rule_test.cpp is not in $X"
    python3 -I "$X/mk0448p.py" "$D/mk" || stop "mk0448p.py"
    mkdir -p "$D/betest" && cp "$X/post/post_rule.hpp" "$D/be/include/bc5/post_rule.hpp" && cp "$X/post/post_rule_test.cpp" "$D/betest/" || stop "copy the post rule's header and test"
fi
if [ -n "${S448:-}" ]; then # the seams cut: the unit and, for q, switch_defaults.hpp; callers are searched in the tree
    [ -f "$X/mk0448s.py" ] || stop "S448 is set and mk0448s.py is not in $X"
    python3 -I "$X/mk0448s.py" --tags "$S448" --tree "$TREE/src" "$D/mk" || stop "mk0448s.py (tags $S448)"
fi
for f in $MK; do
    s=$(find "$TREE/src" -name "$f" | head -1)
    echo "$f $(m8 "$s") -> $(m8 "$D/mk/$f"); +$(diff "$s" "$D/mk/$f" | grep -c '^>') -$(diff "$s" "$D/mk/$f" | grep -c '^<')"
    cp "$D/mk/$f" "$D/new/$f" || stop "copy back $f"
done
echo "direct.cpp $(m8 "$BTREE/src/direct.cpp") -> $(m8 "$D/mk/direct.cpp"); +$(diff "$BTREE/src/direct.cpp" "$D/mk/direct.cpp" | grep -c '^>') -$(diff "$BTREE/src/direct.cpp" "$D/mk/direct.cpp" | grep -c '^<')"
cp "$D/mk/direct.cpp" "$D/be/src/direct.cpp" || stop "copy back direct.cpp"
# the words this bake takes out of the binaries: the three label-reset names (group a, normal build only) and the
# ignored words (group c); a lost word outside this list stops the build script
LOST=""
[ "$BASE448" = live ] || G=none # the swapped builds have already lost cut 1 words: none of them is expected to go again
case $G in *a*) LOST="$LOST BC5_DIRECT_RESET_REPLAY_ACB BC5_DIRECT_RESET_LABELS BC5_DIRECT_RESET_LABEL_JOURNAL" ;; esac
case $G in *c*) LOST="$LOST BC5_FAULT_RECORD BC5_DIRECT_COMPUTE_RING BC5_DIRECT_IB_MAX_DW BC5_DIRECT_PREFIX_ALL BC5_DIRECT_SOFT_WAIT_MS KYTY_BC5_AMM_SETBUFFER_GUARD KYTY_BC5_APR_READAHEAD KYTY_BC5_APR_SYNC KYTY_BC5_AT9_VIBRATION KYTY_BC5_NP_SESSION_V2 KYTY_BC5_PAD_PW_PROPS KYTY_BC5_PAD_RUMBLE_FALLBACK KYTY_BC5_SWITCH_DEFAULTS BC5_GUARD_FORGET" ;; esac
case ${C448:-} in *s*) LOST="$LOST BC5_DIRECT_SKIP_PGM" ;; esac
case ${S448:-} in *q*) LOST="$LOST BC5_DIRECT_JOURNAL_QUIET" ;; esac
[ -z "${T448:-}" ] || LOST="$LOST KYTY_BC5_TITLE_DEFAULTS"
# cut T's own check on the inputs: no quoted title id in the code (the part of a line before //) of any file of new/
if [ -n "${T448:-}" ] || [ "$BASE448" = bake ]; then
    IDS=$(grep -nE '"[A-Z]{4}[0-9]{5}"' "$D"/new/* | awk '{ s = $0; sub(/^[^:]*:[0-9]*:/, "", s); i = index(s, "//"); c = i > 0 ? substr(s, 1, i - 1) : s; if (c ~ /"[A-Z][A-Z][A-Z][A-Z][0-9][0-9][0-9][0-9][0-9]"/) print $0 }' | cut -c1-120)
    [ -z "$IDS" ] || { echo "$IDS"; stop "a quoted title id is still in the code of the inputs"; }
    echo "title ids in the code of the inputs: none"
fi # in the lean build only; the normal one keeps it
# the build script: exp 0439's, two lines changed (the words lost on purpose; the extra units' directories and headers)
OLD='    [ -z "$lost" ] || stop "$v lost words: $lost"'
NEW='    for w in $lost; do case " ${EXPECT_LOST:-} " in *" $w "*) ;; *) stop "$v lost $w, which this bake does not remove" ;; esac; done # exp 0448: words lost on purpose'
grep -qxF "$OLD" "$X39/d2/box439b3.sh" || stop "box439b3.sh's lost-words line is not the one this prep changes"
OLD2='    && for u in ${EXTRA_KY:-}; do cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done \'
NEW2='    && for u in ${EXTRA_KY:-}; do mkdir -p "$(dirname "$S/kyty/$u")" && cp "$N/$(basename "$u")" "$S/kyty/$u" || exit 1; done && for h in ${EXTRA_HDR:-}; do cp "$B/include/bc5/$h" "$S/kyty/src/bc5/" && cp "$B/include/bc5/$h" "$S/backend/include/bc5/" || exit 1; done \'
grep -qxF "$OLD2" "$X39/d2/box439b3.sh" || stop "box439b3.sh's extra-units line is not the one this prep changes"
OLD="$OLD" NEW="$NEW" OLD2="$OLD2" NEW2="$NEW2" awk '$0 == ENVIRON["OLD"] { print ENVIRON["NEW"]; next } $0 == ENVIRON["OLD2"] { print ENVIRON["NEW2"]; next } { print }' "$X39/d2/box439b3.sh" > "$D/box0448.sh" || stop "derive box0448.sh"
n=$(diff "$X39/d2/box439b3.sh" "$D/box0448.sh" | grep -c '^>')
[ "$n" = 2 ] && bash -n "$D/box0448.sh" || stop "the derived build script has $n changed lines (not 2) or does not parse"
echo "EXTRA_HDR=\"$(cd "$D/be/include/bc5" 2> /dev/null && for h in post_rule.hpp; do [ -f "$h" ] && printf '%s ' "$h"; done | sed 's/ $//')\""
cp "$X39/d2/build0438.py" "$D/" || stop build0438.py
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
echo "GROUPS=\"$G\" CUT2_TAGS=\"${C448:-}\" TITLE_CUT=\"${T448:-}\" BOUND_TAGS=\"${W448:-}\" POST_RULE=\"${P448:-}\" LEAN_TAGS=\"${L448:-}\" SEAM_TAGS=\"${S448:-}\""; echo "NEW_PINS=\"$NEW_PINS\""; echo "BE_PINS=\"$BE_PINS\""; echo "EXPECT_LOST=\"${LOST# }\""
echo "build: cd $D && BASE_PINS=\"<shared() now>\" NEW_PINS=... BE_PINS=... EXPECT_LOST=... UNITS_BE=\"src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp\" B2_HOST=1 EXTRA_KY=\"src/libs/audio.cpp src/libs/libNpCppWebApi.cpp\" E_DIR=$X/d/priv448a bash $D/box0448.sh"
