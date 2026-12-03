#!/usr/bin/env python3
# f4chain448.sh (bake 0448f (a), md5 checked) -> f4chainF.sh: the same chain over build F (bake 0448f (b)), in directories
# of its own (the (a) reference build d/priv448f stays), with F4448_BUILD_ONLY=1 for box step B1 (build and backend tests,
# no module needed, no run).
import hashlib, sys

src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == sys.argv[3], hashlib.md5(raw).hexdigest()[:8]
s = raw.decode('utf-8')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:90], s.count(a))
    s = s.replace(a, b)


rep('# BC5 exp 0448 (tag f4448), 2026-12-01: the CANDIDATE CHAIN of bake 0448f (kit/BAKE-0448F.md):',
    '# BC5 exp 0448 (tag f4448), 2026-12-02: BUILD F of bake 0448f (b) (kit/bake0448f-b/README.md, kit/PLAN-0448F-FAITHFUL.md),\n'
    '# patch 0007-bc5-bake0448f-b.patch, into d/priv448fb (the (a) reference d/priv448f is left as it is). The chain below is (a)\'s:\n'
    '# F4448_BUILD_ONLY=1 (box step B1): the build and the backend\'s unit tests only; no module check, no run.\n'
    '# What follows is (a)\'s header. The CANDIDATE CHAIN of bake 0448f (kit/BAKE-0448F.md):')
rep('# ~/bc5-work/exp0448/bake0448f-kit: 0007-bc5-bake0448f.patch, be-changed/, be-new/).',
    '# ~/bc5-work/exp0448/bake0448fb-kit: 0007-bc5-bake0448f-b.patch, be-changed/, be-new/).')
rep('ROW=f4; UX=2d2e28cb;', 'ROW=f4b; UX=0af37a7e;')
rep('X=$HOME/bc5-work/exp0448; D=$X/f4; E=$X/d/priv448f; R=$X/raw-f4; K4=${F4448_KIT:-$X/bake0448f-kit};',
    'X=$HOME/bc5-work/exp0448; D=$X/f4b; E=$X/d/priv448fb; R=$X/raw-f4b; K4=${F4448_KIT:-$X/bake0448fb-kit}; BONLY=${F4448_BUILD_ONLY:-0};')
rep('exec 9> "$X/unit-f4.lock" || exit 1\nflock -n 9 || stop "another copy holds $X/unit-f4.lock"',
    'exec 9> "$X/unit-f4b.lock" || exit 1\nflock -n 9 || stop "another copy holds $X/unit-f4b.lock"')
rep('[ "$(m8 "$K4/0007-bc5-bake0448f.patch" 2> /dev/null)" = 7b5cf4df ] || stop "no kit in $K4 (0007-bc5-bake0448f.patch 7b5cf4df; F4448_KIT)"',
    '[ "$(m8 "$K4/0007-bc5-bake0448f-b.patch" 2> /dev/null)" = 34312330 ] || stop "no kit in $K4 (0007-bc5-bake0448f-b.patch 34312330; F4448_KIT)"')
rep('if [ "$STOCK" = 1 ]; then', 'if [ "$BONLY" = 1 ]; then F4448_STEPS=" "; elif [ "$STOCK" = 1 ]; then')
rep('grep -v "^x448f4\\." |', 'grep -v "^x448f4b\\." |')
rep('git -c core.autocrlf=false apply --whitespace=nowarn "$K4/0007-bc5-bake0448f.patch" ) > "$R/f4-prep.out" 2>&1 || { cat "$R/f4-prep.out"; stop "patch 0007 does not apply',
    'git -c core.autocrlf=false apply --whitespace=nowarn "$K4/0007-bc5-bake0448f-b.patch" ) > "$R/f4-prep.out" 2>&1 || { cat "$R/f4-prep.out"; stop "patch 0007 does not apply')
rep('TP="src/libs/bc5LleAgc.cpp=9102ff4e=2d2e28cb ', 'TP="src/libs/bc5LleAgc.cpp=9102ff4e=0af37a7e ')
rep('src/graphics/presentation/videoOut.cpp=91519858=ba131858 ', 'src/graphics/presentation/videoOut.cpp=91519858=64dbbe93 ')  # fm448b
rep('TN="src/bc5/f4p0439.hpp=a3c8251d src/bc5/pw0439.hpp=3b482094 ', 'TN="src/bc5/f4p0439.hpp=a3c8251d ')
rep('BC="src/direct.cpp=c666fb63=fee7e3b7 ', 'BC="src/direct.cpp=c666fb63=debfefce ')
rep('include/bc5/direct.hpp=77523d93=5dcd5164"', 'include/bc5/direct.hpp=77523d93=296772c3"')  # xq448
rep('include/bc5/dk0439.hpp=565f3d80 include/bc5/pw0439.hpp=3b482094 include/bc5/sr0439c.hpp=bae0ebee"\nrm -rf "$D/mk"',
    'include/bc5/dk0439.hpp=565f3d80 include/bc5/sr0439c.hpp=bae0ebee"\nrm -rf "$D/mk"')
rep('[ "$(ls -1 "$D/new" | wc -l)" = 28 ] || stop "the kit\'s tree files are not 28', '[ "$(ls -1 "$D/new" | wc -l)" = 27 ] || stop "the kit\'s tree files are not 27')
rep('EXTRA_GAINED="BC5_0439_ACB_KEEP_Q ', 'EXTRA_GAINED="BC5_0448_CQ_ONE BC5_0448_EXIT_LADDER BC5_0448_FLIP_LABEL_BOUND BC5_0448_PRESENT_POLL BC5_0448_XQ_WRITER BC5_0448_PL_NOSHARE BC5_0448_PL_QUEUE BC5_0448_CYCLE_RELEASE BC5_0448_PRT_SWEEP BC5_0439_ACB_KEEP_Q ')
rep('say "backend tests: $TESTS"\n', 'say "backend tests: $TESTS"\n'
    '[ "$BONLY" = 1 ] && { say "B1 done (F4448_BUILD_ONLY=1): normal $(m8 "$PN"), lean $(m8 "$PL"), archive $(grep -a "^private normal" "$R/f4-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //"); no run"; exit 0; }\n')
# 12-02 after the 15:24 swap of build F at a741afe3 (unit b2d352b5, export direct.cpp 2fb13fe4): the chain builds from the
# swapped tree with the incremental patch 0008 (a741afe3 -> this kit: the unit and videoOut.cpp; the five headers, the other
# six tree files and be-changed's policy.cpp and state_stack.cpp are in the shared places already).
rep('ROW=f4b; UX=0af37a7e; U0X=9102ff4e; VX=91519858;', 'ROW=f4b; UX=0af37a7e; U0X=b2d352b5; VX=8397ec88;')
s = s.replace('(the shared tree after bake 0448d)', '(the shared tree after the 0448f swap, a741afe3)')
s = s.replace('(bake 0448d)"', '(the 0448f swap, a741afe3)"')
rep('"$(m8 "$K4/0007-bc5-bake0448f-b.patch" 2> /dev/null)" = 34312330 ] || stop "no kit in $K4 (0007-bc5-bake0448f-b.patch 34312330; F4448_KIT)"',
    '"$(m8 "$K4/0008-bc5-bake0448f-c.patch" 2> /dev/null)" = 368f4f44 ] || stop "no kit in $K4 (0008-bc5-bake0448f-c.patch 368f4f44; F4448_KIT)"')
rep('git -c core.autocrlf=false apply --whitespace=nowarn "$K4/0007-bc5-bake0448f-b.patch" ) > "$R/f4-prep.out" 2>&1 || { cat "$R/f4-prep.out"; stop "patch 0007 does not apply',
    'git -c core.autocrlf=false apply --whitespace=nowarn "$K4/0008-bc5-bake0448f-c.patch" ) > "$R/f4-prep.out" 2>&1 || { cat "$R/f4-prep.out"; stop "patch 0008 does not apply')
_a = s.index('TP="src/libs/bc5LleAgc.cpp=9102ff4e=0af37a7e ')
_b = s.index('"\n', _a)
s = s[:_a] + 'TP="src/libs/bc5LleAgc.cpp=b2d352b5=0af37a7e src/graphics/presentation/videoOut.cpp=8397ec88=64dbbe93' + s[_b:]
rep('for p in $TN; do f=${p%%=*}; [ "$(m8 "$D/mk/$f")" = "${p##*=}" ] || stop "the new $f is not ${p##*=}"; cp "$D/mk/$f" "$D/new/" || stop "copy $f"; done',
    'for p in $TN; do f=${p%%=*}; [ "$(m8 "$TREE/$f")" = "${p##*=}" ] || stop "the tree\'s $f is not ${p##*=}"; cp "$TREE/$f" "$D/new/" || stop "copy $f"; done # in the tree since the 0448f swap')
_a = s.index('BC="src/direct.cpp=')
_b = s.index('"\n', _a)
s = s[:_a] + 'BC="src/direct.cpp=2fb13fe4=9feb714c src/policy.cpp=85aa4072=85aa4072 src/state_stack.cpp=9a6010af=9a6010af include/bc5/direct.hpp=5dcd5164=296772c3' + s[_b:]
rep('say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk \'{print $2}\' | cut -c1-8), stock, ',
    'say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk \'{print $2}\' | cut -c1-8), $([ "$BONLY" = 1 ] && echo "build only" || { [ "$STOCK" = 1 ] && echo "the stock module" || echo "the ten-ring module"; }), ')
# the four words are in the shared builds since the 0448f swap, so a build over them gains none (B1 of 12-02 stopped here);
# the binaries' check below (strings) still asks that each holds them
rep('''        for w in BC5_0443_PIN BC5_0439_XQ_GFX BC5_0439_REPLAY_HOST_ONLY KYTY_BC5_VD2_SIZES; do case " ${GOT%%|*} " in *" $w "*) ;; *) stop "the $v build did not gain $w: [${GOT%%|*}]" ;; esac; done
''', '')
code = '\n'.join(l for l in s.split('\n') if not l.lstrip().startswith('#'))
assert 'bake0448f.patch' not in code and 'priv448f;' not in code and 'pw0439' not in code and '9102ff4e' not in code and 'c666fb63' not in code and '0007-bc5' not in code
open(out, 'wb').write(s.encode('utf-8'))
print('mkchainF:', hashlib.md5(s.encode('utf-8')).hexdigest()[:8])
