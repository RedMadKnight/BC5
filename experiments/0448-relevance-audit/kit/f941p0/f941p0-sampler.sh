#!/usr/bin/env bash
# BC5 exp 0448, F941 P0: who swaps in during the first title's memory-wall stalls. Read-only: it reads /proc and sysfs
# and writes only under its output directory. Start it before the run; it waits for kyty_emulator, samples once a second
# until the emulator is gone, then exits. No root, no write to /proc or /sys, nothing sent to the emulator.
#   f941p0-sampler.sh <run tag> [output dir, default ~/bc5-work/exp0448/f941p0]
# Files (t = seconds since the emulator process started, from its /proc stat start time):
#   <tag>-sys.tsv   system: vmstat counters, PSI memory totals, meminfo, GTT used
#   <tag>-proc.tsv  per process (emulator, kwin_wayland, pipewire, wireplumber, pipewire-pulse, plasmashell, Xwayland):
#                   RSS split, VmSwap, major faults
#   <tag>-thr.tsv   per emulator thread with major faults that second: tid, comm, majflt delta
#   <tag>-rollup.tsv every 5 s: the emulator's smaps_rollup Swap, SwapPss, Shared/Private dirty (it walks every VMA of
#                   a 13-GiB process under its mmap lock, so it is not taken every second)
# F941_PROC (default /proc) and F941_SYS (default /sys) exist only for the laptop stand-in run.
set -u
TAG=${1:?run tag}
OUT=${2:-$HOME/bc5-work/exp0448/f941p0}
P=${F941_PROC:-/proc}
S=${F941_SYS:-/sys}
WAIT_S=${F941_WAIT_S:-600}
mkdir -p "$OUT" || exit 1
SYS="$OUT/$TAG-sys.tsv" PRC="$OUT/$TAG-proc.tsv" THR="$OUT/$TAG-thr.tsv" ROL="$OUT/$TAG-rollup.tsv"
for f in "$SYS" "$PRC" "$THR" "$ROL"; do [ -e "$f" ] && { echo "f941p0: $f exists, pick another tag" >&2; exit 1; }; done

# the emulator's pid: the newest process whose comm is kyty_emulator
emu_pid() {
	local d c best= bt=0 st
	for d in "$P"/[0-9]*; do
		[ -r "$d/comm" ] || continue
		read -r c < "$d/comm" 2> /dev/null || continue
		[ "$c" = kyty_emulator ] || continue
		st=$(starttime "${d##*/}") || continue
		[ "$st" -ge "$bt" ] && { bt=$st; best=${d##*/}; }
	done
	[ -n "$best" ] && echo "$best"
}
# field 22 of /proc/PID/stat (start time in clock ticks); comm may hold spaces, so cut after the last ')'
starttime() { local l; l=$(cat "$P/$1/stat" 2> /dev/null) || return 1; l=${l##*) }; set -- $l; echo "${20}"; }
majflt() { local l; l=$(cat "$1" 2> /dev/null) || return 1; l=${l##*) }; set -- $l; echo "${10}"; }

n=0
until PID=$(emu_pid); do
	n=$((n + 1)); [ "$n" -gt "$WAIT_S" ] && { echo "f941p0: no kyty_emulator within ${WAIT_S} s" >&2; exit 1; }
	sleep 1
done
HZ=$(getconf CLK_TCK 2> /dev/null || echo 100)
ST=$(starttime "$PID")
echo "f941p0: emulator pid $PID, start tick $ST, HZ $HZ; writing $OUT/$TAG-*.tsv" >&2

now_t() { local up; read -r up _ < "$P/uptime"; awk -v u="$up" -v s="$ST" -v h="$HZ" 'BEGIN{printf "%.2f", u - s / h}'; }
gtt() { cat "$S"/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1; }

printf 't\tpswpin\tpswpout\tpgmajfault\tpgscan_direct\tpgsteal_direct\tpgscan_kswapd\tworkingset_refault_anon\tworkingset_refault_file\tpsi_some_us\tpsi_full_us\tMemAvailable_kB\tShmem_kB\tShmemHugePages_kB\tSwapCached_kB\tSwapFree_kB\tAnonPages_kB\tCached_kB\tgtt_used_B\n' > "$SYS"
printf 't\tname\tpid\tVmRSS_kB\tRssAnon_kB\tRssFile_kB\tRssShmem_kB\tVmSwap_kB\tmajflt\n' > "$PRC"
printf 't\ttid\tcomm\tmajflt_delta\n' > "$THR"
printf 't\tSwap_kB\tSwapPss_kB\tShared_Dirty_kB\tPrivate_Dirty_kB\tRss_kB\n' > "$ROL"

declare -A last
k=0
while [ -d "$P/$PID" ]; do
	t=$(now_t)
	v=$(awk '{a[$1]=$2} END{print a["pswpin"]+0"\t"a["pswpout"]+0"\t"a["pgmajfault"]+0"\t"a["pgscan_direct"]+0"\t"a["pgsteal_direct"]+0"\t"a["pgscan_kswapd"]+0"\t"a["workingset_refault_anon"]+0"\t"a["workingset_refault_file"]+0}' "$P/vmstat")
	psi=$(awk '{for(i=2;i<=NF;i++) if($i ~ /^total=/){sub("total=","",$i); x[$1]=$i}} END{print x["some"]+0"\t"x["full"]+0}' "$P/pressure/memory" 2> /dev/null || printf '\t')
	mi=$(awk '{a[$1]=$2} END{print a["MemAvailable:"]+0"\t"a["Shmem:"]+0"\t"a["ShmemHugePages:"]+0"\t"a["SwapCached:"]+0"\t"a["SwapFree:"]+0"\t"a["AnonPages:"]+0"\t"a["Cached:"]+0}' "$P/meminfo")
	printf '%s\t%s\t%s\t%s\t%s\n' "$t" "$v" "$psi" "$mi" "$(gtt)" >> "$SYS"
	for d in "$P"/[0-9]*; do
		[ -r "$d/comm" ] || continue
		read -r c < "$d/comm" 2> /dev/null || continue
		case "$c" in kyty_emulator | kwin_wayland | pipewire | wireplumber | pipewire-pulse | plasmashell | Xwayland) ;; *) continue ;; esac
		st=$(awk '/^VmRSS:/{r=$2} /^RssAnon:/{a=$2} /^RssFile:/{f=$2} /^RssShmem:/{s=$2} /^VmSwap:/{w=$2} END{print r+0"\t"a+0"\t"f+0"\t"s+0"\t"w+0}' "$d/status" 2> /dev/null) || continue
		printf '%s\t%s\t%s\t%s\t%s\n' "$t" "$c" "${d##*/}" "$st" "$(majflt "$d/stat")" >> "$PRC"
	done
	for d in "$P/$PID"/task/[0-9]*; do
		m=$(majflt "$d/stat") || continue
		id=${d##*/}
		p=${last[$id]:-$m}
		last[$id]=$m
		[ "$m" -gt "$p" ] || continue
		read -r c < "$d/comm" 2> /dev/null || c='?'
		printf '%s\t%s\t%s\t%s\n' "$t" "$id" "$c" "$((m - p))" >> "$THR"
	done
	if [ $((k % 5)) -eq 0 ]; then
		r=$(awk '/^Swap:/{w=$2} /^SwapPss:/{p=$2} /^Shared_Dirty:/{sd=$2} /^Private_Dirty:/{pd=$2} /^Rss:/{r=$2} END{print w+0"\t"p+0"\t"sd+0"\t"pd+0"\t"r+0}' "$P/$PID/smaps_rollup" 2> /dev/null) && printf '%s\t%s\n' "$t" "$r" >> "$ROL"
	fi
	k=$((k + 1))
	sleep 1
done
echo "f941p0: emulator $PID gone after $k samples" >&2
