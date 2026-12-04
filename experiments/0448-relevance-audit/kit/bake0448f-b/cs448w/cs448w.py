#!/usr/bin/env python3
# BC5 exp 0448 (tag cs448w): kernel stacks of the emulator's threads while one of them is stuck in a DRM ioctl.
# Run as root beside the emulator; it needs no emulator change and sends it nothing.
#
# Every --period seconds it reads /proc/<pid>/task/<tid>/syscall of every thread of each process whose exe name starts
# with --name. A thread counts as stuck when the line names the same ioctl (syscall 16, the same fd, request and stack
# pointer) on consecutive reads for --after seconds, and the request is a DRM ioctl ('d' type) other than the fence
# waits (WAIT_CS, WAIT_FENCES: BC5 waits in them on purpose). Then, once per episode (an episode ends when no thread is
# stuck any more):
#   1. for every thread of the process: its name, state (/proc/.../stat), wchan, syscall line and kernel stack
#      (/proc/.../stack, root only);
#   2. the same again every --every seconds while the episode lasts, at most --max dumps per episode;
#   3. with --sysrq-w, one "echo w > /proc/sysrq-trigger" at the first dump: the kernel writes every blocked task of the
#      whole box (kworkers, the GPU scheduler threads) into its log.
# Output: one text file per episode in --out, and a line per episode on stdout. Read-only otherwise.
#   cs448w.py [--name kyty_emulator] [--after 2] [--period 0.2] [--every 2] [--max 5] [--sysrq-w] [--out DIR]
import argparse, os, sys, time

DRM_NAMES = {0x40: 'GEM_CREATE', 0x41: 'GEM_MMAP', 0x42: 'CTX', 0x43: 'BO_LIST', 0x44: 'CS', 0x45: 'INFO',
             0x46: 'GEM_METADATA', 0x47: 'GEM_WAIT_IDLE', 0x48: 'GEM_VA', 0x49: 'WAIT_CS', 0x50: 'GEM_OP',
             0x51: 'GEM_USERPTR', 0x52: 'WAIT_FENCES', 0x53: 'VM', 0x54: 'FENCE_TO_HANDLE', 0x55: 'SCHED'}
SKIP = {0x49, 0x52}  # the fence waits BC5 makes on purpose


def rd(path, limit=1 << 16):
    try:
        with open(path, 'rb') as f:
            return f.read(limit).decode('utf-8', 'replace')
    except OSError as e:
        return '<%s>' % e.__class__.__name__


def pids(proc, name):
    out = []
    for d in os.listdir(proc):
        if not d.isdigit():
            continue
        try:
            exe = os.path.basename(os.readlink('%s/%s/exe' % (proc, d)))
        except OSError:
            continue
        if exe.startswith(name):
            out.append(int(d))
    return out


def drm_ioctl(line):
    """(key, label) if the syscall line is a DRM ioctl we watch, else None."""
    f = line.split()
    if len(f) < 9 or f[0] != '16':
        return None
    try:
        req = int(f[2], 16)
    except ValueError:
        return None
    if (req >> 8) & 0xff != 0x64:
        return None
    nr = req & 0xff
    if nr in SKIP:
        return None
    return (f[1], f[2], f[7]), 'DRM_IOCTL_AMDGPU_%s' % DRM_NAMES.get(nr, 'nr_0x%x' % nr) if nr >= 0x40 else 'DRM nr 0x%x' % nr


def dump(proc, pid, fh, why):
    fh.write('=== %s  pid %d  %s\n' % (time.strftime('%F %T'), pid, why))
    for t in sorted(os.listdir('%s/%d/task' % (proc, pid)), key=lambda x: int(x) if x.isdigit() else 0):
        b = '%s/%d/task/%s' % (proc, pid, t)
        st = rd(b + '/stat')
        state = st[st.rfind(')') + 2:].split(' ', 1)[0] if ')' in st else '?'
        fh.write('--- tid %s  %s  state %s  wchan %s\n' % (t, rd(b + '/comm').strip(), state, rd(b + '/wchan').strip()))
        fh.write('syscall: %s\n' % rd(b + '/syscall').strip())
        fh.write(rd(b + '/stack'))
    fh.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', default='kyty_emulator')
    ap.add_argument('--after', type=float, default=2.0)
    ap.add_argument('--period', type=float, default=0.2)
    ap.add_argument('--every', type=float, default=2.0)
    ap.add_argument('--max', type=int, default=5)
    ap.add_argument('--sysrq-w', action='store_true')
    ap.add_argument('--out', default='.')
    ap.add_argument('--proc', default='/proc')  # a stand-in tree for the laptop test
    ap.add_argument('--once', action='store_true')  # the laptop test: two passes, no sleep
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    seen = {}  # (pid, tid) -> (key, first time)
    ep = {}    # pid -> [file, dumps, last dump time]
    print('cs448w: watching "%s*" every %.2f s; a DRM ioctl (not WAIT_CS/WAIT_FENCES) over %.1f s dumps every thread\'s kernel stack' % (a.name, a.period, a.after), flush=True)
    passes = 0
    while True:
        now = time.monotonic()
        passes += 1
        for pid in pids(a.proc, a.name):
            stuck = []
            try:
                tids = os.listdir('%s/%d/task' % (a.proc, pid))
            except OSError:
                continue
            for t in tids:
                k = drm_ioctl(rd('%s/%d/task/%s/syscall' % (a.proc, pid, t)))
                if k is None:
                    seen.pop((pid, t), None)
                    continue
                old = seen.get((pid, t))
                if old is None or old[0] != k[0]:
                    seen[(pid, t)] = (k[0], now)
                    continue
                if now - old[1] >= a.after or a.once:
                    stuck.append('tid %s (%s) in %s for %.1f s' % (t, rd('%s/%d/task/%s/comm' % (a.proc, pid, t)).strip(), k[1], now - old[1]))
            e = ep.get(pid)
            if not stuck:
                if e is not None:
                    e[0].close()
                    print('cs448w: pid %d episode over after %d dump(s): %s' % (pid, e[1], e[0].name), flush=True)
                    del ep[pid]
                continue
            if e is None:
                fn = os.path.join(a.out, 'cs448w-%d-%s.txt' % (pid, time.strftime('%Y%m%d-%H%M%S')))
                e = ep[pid] = [open(fn, 'w'), 0, -1e9]
                print('cs448w: pid %d: %s -> %s' % (pid, '; '.join(stuck), fn), flush=True)
                if a.sysrq_w:
                    try:
                        with open('/proc/sysrq-trigger', 'w') as f:
                            f.write('w')
                        e[0].write('sysrq-w written at %s: the blocked tasks are in the kernel log\n' % time.strftime('%F %T'))
                    except OSError as x:
                        e[0].write('sysrq-w failed: %s\n' % x)
            if e[1] < a.max and now - e[2] >= a.every:
                dump(a.proc, pid, e[0], '; '.join(stuck))
                e[1] += 1
                e[2] = now
        if a.once and passes == 2:
            for e in ep.values():
                e[0].close()
            return 0
        if not a.once:
            time.sleep(a.period)


if __name__ == '__main__':
    sys.exit(main())
