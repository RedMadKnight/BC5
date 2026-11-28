#!/usr/bin/env bash
# BC5 exp 0443, on the box: the top session's build slots for the compute-pin module.
# NO ROOT, no sudo, nothing touches the GPU, nothing is installed or loaded. Started ONLY as a named user unit:
#   systemd-run --user --unit=bc5-0443-pin -p RuntimeMaxSec=<s> bash ~/bc5-work/exp0443/kit/box0443.sh
# It runs facts-pin.sh, picks the first environment (host, ubuntu, fedora) whose GCC major equals the kernel's
# and that sees the kernel-devel tree, and runs build-pin.sh there once per entry of BUILDS.
# Result: ~/bc5-work/exp0443/status, facts-*.txt, <out>/build-pin.log, <out>/PIN.
#
# LOCK=claim (default, the slot of 2026-11-22): takes ~/bc5-work/BOX-LOCK atomically (hard link, as box0430.sh /
#   coordination/d19/d19box.sh) and releases its own line on every exit (also on systemctl --user stop).
# LOCK=none (build-only, on the top's GO while the top holds the lock itself, 2026-11-23): never reads or writes
#   BOX-LOCK; one line in BOX-QUEUE says so. CPU and disk only, at nice 5.
# LOCK=ifempty: claims the lock only if it is empty; with a foreign line it carries on as LOCK=none and says so.
#
# BUILDS: space-separated OUT:PATCHES entries, PATCHES joined by '+', relative to the kit directory, e.g.
#   BUILDS="pin-ogc10:0001-amdgpu-compute-pin.patch pinap-ogc10:0001-amdgpu-compute-pin.patch+0002-amdgpu-console-apertures.patch"
# (that is the default). Every OUT is a fresh directory under ~/bc5-work/exp0443; an existing one is refused,
# so the ogc8.1 build in pin/ stays untouched for the second deployment. A later build runs even if an earlier
# one failed; the exit code is the first non-zero one.
set -u
export LC_ALL=C LANGUAGE=C
W=$HOME/bc5-work; E=$W/exp0443; K=$E/kit; BOXLOCK=$W/BOX-LOCK; ID=$E/lock.line; ST=$E/status
UNTIL=${UNTIL:-02:00}
LOCKMODE=${LOCK:-claim}
BUILDS=${BUILDS:-pin-ogc10:0001-amdgpu-compute-pin.patch pinap-ogc10:0001-amdgpu-compute-pin.patch+0002-amdgpu-console-apertures.patch}
NEED_GB=${NEED_GB:-8} # free space per build (the 2026-11-22 build left about 5.5 GB)
stop() { echo "0443 STOP: $*"; echo "stopped: $*" >> "$ST"; exit 1; }
own() { [ -s "$ID" ] && [ "$(cat "$BOXLOCK" 2> /dev/null)" = "$(cat "$ID")" ]; }
claim() {
    local c=$BOXLOCK.d19-claim t=$BOXLOCK.0443-$$.new a=$BOXLOCK.0443-$$.aside line
    line="exp 0443 | token $(date +%s)$$ | amdgpu build, no root, CPU only, until $UNTIL | $(date '+%F %T')"
    mkdir "$c" 2> /dev/null || stop "another claim runs, or $c was left behind"
    fail() { rm -f "$t"; rmdir "$c"; stop "$1"; }
    printf '%s\n' "$line" > "$t" || fail "cannot write $t"
    if [ -e "$BOXLOCK" ] || [ -L "$BOXLOCK" ]; then
        { [ -L "$BOXLOCK" ] || [ ! -f "$BOXLOCK" ]; } && fail "$BOXLOCK is not a plain file"
        [ -s "$BOXLOCK" ] && fail "foreign lock: $(cat "$BOXLOCK")"
        mv -T "$BOXLOCK" "$a" || fail "the lock moved under us"
    fi
    if ! ln "$t" "$BOXLOCK" 2> /dev/null; then
        [ -s "$a" ] || rm -f "$a"
        fail "lost the claim to: $(cat "$BOXLOCK" 2> /dev/null)"
    fi
    if [ -s "$a" ]; then mv -fT "$a" "$BOXLOCK"; fail "a foreign lock arrived during the claim"; fi
    rm -f "$a" "$t"; rmdir "$c"
    [ "$(cat "$BOXLOCK")" = "$line" ] || stop "the lock does not read back as ours"
    printf '%s\n' "$line" > "$ID"
    printf '%s\n' "exp 0443 | claimed: build | $(date '+%F %T')" >> "$W/BOX-QUEUE"
    echo "claimed: $line" | tee -a "$ST"
}
release() {
    if own; then
        : > "$BOXLOCK"; rm -f "$ID"
        printf '%s\n' "exp 0443 | released | $(date '+%F %T')" >> "$W/BOX-QUEUE"
        echo "released" | tee -a "$ST"
    fi
}
echo "running $(date '+%T') boot $(cat /proc/sys/kernel/random/boot_id) lock=$LOCKMODE builds: $BUILDS" > "$ST"
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
case "$LOCKMODE" in
claim) claim; trap 'release' EXIT ;;
ifempty)
    if [ -s "$BOXLOCK" ]; then
        echo "BOX-LOCK is held ($(cat "$BOXLOCK")); build-only, so going on WITHOUT the lock" | tee -a "$ST"
        printf '%s\n' "exp 0443 | build-only without the lock (held by: $(head -c 120 "$BOXLOCK")) | $(date '+%F %T')" >> "$W/BOX-QUEUE"
    else claim; trap 'release' EXIT; fi ;;
none)
    echo "LOCK=none: BOX-LOCK not touched (build-only, CPU and disk)" | tee -a "$ST"
    printf '%s\n' "exp 0443 | build-only without the lock, top's GO | $(date '+%F %T')" >> "$W/BOX-QUEUE" ;;
*) stop "LOCK=$LOCKMODE is not claim, ifempty or none" ;;
esac
trap 'echo "stopped by TERM $(date +%T)" >> "$ST"; exit 143' TERM INT

# refuse before any work: every OUT new, every patch present, enough space
n=0
for b in $BUILDS; do
    o=${b%%:*}; ps=${b#*:}
    [ -n "$o" ] && [ "$o" != "$b" ] || stop "BUILDS entry '$b' is not OUT:PATCHES"
    [ -e "$E/$o" ] && stop "$E/$o exists; give a new OUT"
    for p in $(echo "$ps" | tr '+' ' '); do [ -f "$K/$p" ] || stop "no patch $K/$p"; done
    n=$((n + 1))
done
FREE=$(df -P -k "$E" | awk 'NR==2 {print int($4 / 1048576)}')
[ "$FREE" -ge $((n * NEED_GB)) ] || stop "only $FREE GB free on $E; $n builds need $((n * NEED_GB)) GB"
echo "free $FREE GB for $n builds" >> "$ST"

if [ "${FACTS:-1}" = 1 ]; then # FACTS=0 skips facts-pin.sh (18 min on 2026-11-23) for a short slot
    F=$E/facts-$(date +%Y%m%d-%H%M).txt
    bash "$K/facts-pin.sh" > "$F" 2>&1
    echo "facts $F" >> "$ST"
else echo "facts skipped (FACTS=0)" >> "$ST"; fi
KGCC=$(grep -o 'gcc[^,]*' /proc/version | grep -o '[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*' | head -1 | cut -d. -f1) # "gcc (GCC) 16.2.1" or "gcc version 16.2.1"
KV=$(uname -r)
probe='command -v gcc > /dev/null || exit 1; [ "$(gcc -dumpfullversion | cut -d. -f1)" = "$1" ] || exit 1; for t in make perl git xz modinfo; do command -v $t > /dev/null || exit 1; done; [ -f /usr/src/kernels/$2/Module.symvers ] || [ -f /run/host/usr/src/kernels/$2/Module.symvers ]'
ENV=
for e in host ubuntu fedora; do
    if [ $e = host ]; then bash -c "$probe" x "$KGCC" "$KV" < /dev/null && { ENV=host; break; }
    else distrobox enter "$e" -- bash -c "$probe" x "$KGCC" "$KV" < /dev/null > /dev/null 2>&1 && { ENV=$e; break; }; fi
done
[ -n "$ENV" ] || { echo "no environment with gcc $KGCC, the tools and kernel-devel $KV; nothing built" >> "$ST"; exit 1; }

RC=0
for b in $BUILDS; do
    o=${b%%:*}; PATCHES=
    for p in $(echo "${b#*:}" | tr '+' ' '); do PATCHES="$PATCHES $K/$p"; done
    echo "env $ENV (gcc $KGCC) build $o:$PATCHES start $(date +%T)" >> "$ST"
    cmd="PATCH='$PATCHES' nice -n 5 bash $K/build-pin.sh $E/$o"
    if [ $ENV = host ]; then bash -c "$cmd" < /dev/null; rc=$?
    else distrobox enter "$ENV" -- bash -c "$cmd" < /dev/null; rc=$?; fi
    echo "build $o rc=$rc $(date +%T) PIN $(cat "$E/$o/PIN" 2> /dev/null || echo none) vermagic $(modinfo -F vermagic "$E/$o/amdgpu-pin.ko" 2> /dev/null || echo none)" >> "$ST"
    [ $RC = 0 ] && RC=$rc
done
echo "done rc=$RC $(date +%T)" >> "$ST"
exit $RC
