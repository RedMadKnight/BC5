#!/bin/bash
# exp 0454 (tag fz454): the freeze catcher, no build. Modelled on exp 0451's stallsnap451.sh, with three changes:
# the log is the run's own (BC5_PLAY_LOG read from the emulator's environment, not play-last.log); it fires after
# 5 s without a new "fps counter" line once the first one was seen (t2-c1 froze at 37 s, before stallsnap's 40-s
# start); it keeps watching after a snapshot (up to 3), so a load gap that resumes is told from a freeze.
# Per snapshot: every thread's tid, comm, state, wchan and /proc stat (first: eu-stack and gdb stop the threads),
# the kernel stacks are root-only and not taken; then eu-stack (user stacks, 20 s at most); gdb batch only if eu-stack
# gave nothing. Both attach from outside the emulator's process tree: exp 0451's snap451 did that with gdb (RUNS.md
# rows m2-q2); a GPU line during an attach (0451 d4) was before the attach.
# usage: freeze454.sh <out prefix> <stamp file> [quiet s, 5]
set -u
OUT=${1:?out prefix}; STAMP=${2:?stamp}; Q=${3:-5}
p=""
for _ in $(seq 1 900); do
    p=$(pgrep -o '^kyty_emulator') && break; sleep 1 # run454d refuses to start while an emulator runs: this one is ours
done
[ -n "$p" ] || { echo "fz454: no emulator started" > "$OUT.none"; exit 0; }
L=$(tr '\0' '\n' < /proc/"$p"/environ 2> /dev/null | sed -n 's/^BC5_PLAY_LOG=//p' | head -1)
for _ in $(seq 1 60); do # fallback: the newest run log of the zs runner made after the stamp
    [ -n "$L" ] && [ -f "$L" ] && break
    L=$(ls -t "$HOME"/bc5-work/exp0439/zs114/runs/*/play-pkg.log 2> /dev/null | head -1)
    [ -n "$L" ] && [ "$L" -nt "$STAMP" ] || L=""; sleep 1
done
echo "fz454: pid $p log ${L:-none} quiet $Q s" > "$OUT.when"
t0=$(date +%s); last=""; tc=$t0; n=0; fired=0
while kill -0 "$p" 2> /dev/null; do
    sleep 1; now=$(date +%s)
    c=$(grep -a "fps counter: t " "$L" 2> /dev/null | tail -1 | cut -c1-28)
    if [ "$c" != "$last" ]; then
        [ "$fired" = 1 ] && echo "resumed at $((now - t0)) s: [$c] (snapshot $n was a pause, not a freeze)" >> "$OUT.when"
        last=$c; tc=$now; fired=0; continue
    fi
    [ -n "$last" ] && [ "$fired" = 0 ] && [ $((now - tc)) -ge "$Q" ] && [ "$n" -lt 3 ] || continue
    n=$((n + 1)); fired=1; S=$OUT.$n
    echo "snapshot $n at $((now - t0)) s after the start: last line [$last] $((now - tc)) s ago" >> "$OUT.when"
    { date '+%F %T.%N'
      for t in /proc/"$p"/task/*; do
          echo "$(basename "$t") $(cat "$t"/comm 2> /dev/null) wchan=$(cat "$t"/wchan 2> /dev/null) stat=$(cut -d' ' -f3- "$t"/stat 2> /dev/null | cut -d' ' -f1-20)"
      done; } > "$S.threads" 2>&1
    # sp454 (2026-12-08): the Render Thread's spin target BEFORE eu-stack (ms454 below; spin454.py is the fallback)
    # 2026-12-08 (D2): a fault record being written already takes the stacks (th448b) and our attach collides with it;
    # wait 3 s for a record to start, and skip gdb and eu-stack when one did (the /proc part above stays)
    sleep 3
    if [ -n "$(find "$HOME/bc5-data/captures/faults" -maxdepth 1 -newer "$STAMP" 2> /dev/null | tail -n +2)" ]; then
        echo "snapshot $n: a fault record started after the stamp: gdb and eu-stack skipped (the record has the stacks)" >> "$OUT.when"
        continue
    fi
    rt=$(for t in /proc/"$p"/task/*; do [ "$(cat "$t"/comm 2> /dev/null)" = "Render Thread" ] && basename "$t"; done | head -1)
    # ms454 (2026-12-08): the spin target read through /proc/<pid>/mem with no ptrace stop: the object (E1's r15 by
    # default), its vtable's slot +0x38, the method disassembled once, its rdi-relative words sampled 10 times over 1 s.
    # One short gdb attach (spin454.py) only when the object is not readable; its r15 then feeds a second /proc pass.
    python3 -I "$(dirname "$0")/memsnap454.py" "$p" "${FZ_OBJ:-0x12000054d0}" 10 > "$S.mem" 2>&1
    if grep -q '^ms454: need-registers' "$S.mem" && [ -n "$rt" ]; then
        timeout 30 gdb -p "$p" -batch -nx -ex "python TID=$rt" -x "$(dirname "$0")/spin454.py" > "$S.spin1" 2>&1
        r15=$(awk '$1 == "r15" {print $2; exit}' "$S.spin1")
        [ -n "$r15" ] && python3 -I "$(dirname "$0")/memsnap454.py" "$p" "$r15" 10 >> "$S.mem" 2>&1
        echo "spin: one gdb attach on Render Thread $rt, r15 ${r15:-none}" >> "$OUT.when"
    fi
    echo "spin: $(grep -h '^ms454: object 0x' "$S.mem" | tail -1); $(grep -h '^ms454: load' "$S.mem" | head -3 | tr '\n' ';')" >> "$OUT.when"
    timeout 20 eu-stack -p "$p" > "$S.eustack" 2>&1; rc=$?
    echo "eu-stack rc $rc, $(grep -c '^TID' "$S.eustack") threads" >> "$OUT.when"
    # 2026-12-08 (F1): the Render Thread's frame 0 from eu-stack; outside E1's loop (0x903f76880-0x903f76910, which
    # ms454 above already read) take ONE gdb attach (spin454.py: registers, the loop, its operands, its callees, bt),
    # then sample the loop's operand words through /proc/<pid>/mem with no stop
    pc0=""; [ -n "$rt" ] && pc0=$(awk -v t="TID $rt:" '$0 == t {f=1; next} f && /^#0/ {print $2; exit}' "$S.eustack")
    if [ -n "$pc0" ] && ! [ $((pc0)) -ge $((0x903f76880)) -a $((pc0)) -lt $((0x903f76910)) ] 2> /dev/null; then
        timeout 30 gdb -p "$p" -batch -nx -ex "python TID=$rt" -x "$(dirname "$0")/spin454.py" > "$S.spin" 2>&1
        ws=$(grep -o '^sp454: operand .* -> 0x[0-9a-f]* =' "$S.spin" | grep -o '0x[0-9a-f]* =$' | tr -d ' =' | sort -u | head -12 | tr '\n' ',')
        [ -n "$ws" ] && python3 -I "$(dirname "$0")/memsnap454.py" "$p" words "$ws" 10 > "$S.words" 2>&1
        # G1: the loop calls a virtual method of an object of the E1 class (first word a vtable in the title's image,
        # 0x900000000-0x910000000): follow each such operand with ms454's object mode (its method's loads, sampled)
        for o in $(grep -o '^sp454: operand .* -> 0x[0-9a-f]* = 0x0000000909[0-9a-f]*' "$S.spin" | awk '{print $(NF-2)}' | sort -u | head -3); do
            python3 -I "$(dirname "$0")/memsnap454.py" "$p" "$o" 10 >> "$S.obj" 2>&1
        done
        echo "spin2: frame 0 $pc0 outside E1's loop: one gdb attach ($(grep -c '^sp454:' "$S.spin") lines), words [${ws%,}] sampled" >> "$OUT.when"
    else echo "spin2: frame 0 ${pc0:-unknown}" >> "$OUT.when"; fi
    if [ "$(grep -c '^TID' "$S.eustack")" = 0 ]; then
        timeout 90 gdb -p "$p" -batch -nx -ex "set pagination off" -ex "handle all nostop noprint pass" \
            -ex "info threads" -ex "thread apply all bt 20" > "$S.gdb" 2>&1
        echo "gdb rc $?, $(grep -c '^Thread ' "$S.gdb") threads" >> "$OUT.when"
    fi
done
echo "fz454: emulator gone at $(( $(date +%s) - t0 )) s, $n snapshot(s)" >> "$OUT.when"
