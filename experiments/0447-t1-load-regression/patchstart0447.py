#!/usr/bin/env python3
# BC5 exp 0447 (box side, once): kit/start447.sh learns P_BM=<bc5-mount binary>: the derived first-title launcher then gets a
# fourth changed line, its mount binary (for the control run of the private bc5-mount on the first title's local image).
# Without P_BM it derives the launcher exactly as before (three lines).
import os
import sys

p = os.path.expanduser('~/bc5-work/exp0447/kit/start447.sh')
s = open(p).read()
if 'P_BM' in s:
    print('already patched')
    sys.exit(0)
a = '''-e "s#^cd ~/bc5-work\\$#cd $WD  \\# exp 0413: the private working directory#" "$W/play-t1.sh" > "$LAUNCH" || exit 1
    [ "$(diff "$W/play-t1.sh" "$LAUNCH" | grep -c '^>')" = 3 ] || { echo "the derived first-title launcher is not 3 lines changed: not started"; rm -f "$LAUNCH"; exit 1; }
'''
b = '''-e "s#^cd ~/bc5-work\\$#cd $WD  \\# exp 0413: the private working directory#" "$W/play-t1.sh" > "$LAUNCH" || exit 1
    NCH=3
    if [ -n "${P_BM:-}" ]; then  # exp 0447: another bc5-mount binary
      sed -i "s#^BM=~/bc5-work/bc5-tools-ubuntu/release/bc5-mount\\$#BM=$P_BM  \\# exp 0447: the private mount#" "$LAUNCH" || exit 1
      NCH=4
    fi
    [ "$(diff "$W/play-t1.sh" "$LAUNCH" | grep -c '^>')" = "$NCH" ] || { echo "the derived first-title launcher is not $NCH lines changed: not started"; rm -f "$LAUNCH"; exit 1; }
'''
if s.count(a) != 1:
    print('the text to patch was not found once: %d' % s.count(a))
    sys.exit(1)
open(p, 'w').write(s.replace(a, b))
print('patched')
