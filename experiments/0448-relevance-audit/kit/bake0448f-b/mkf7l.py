#!/usr/bin/env python3
# bake 0448f (i): the exit teardown reaches the big jobs (tag ex448d). zs-NW1-222759: the runner's SIGTERM came in the
# middle of a frame of the second title; the frame's last big dcb (#126170, 30764 dwords) stood at its wait on a slot
# label whose freeing acb the title never submitted, and the exit teardown (ex448c: write the value a standing head waits
# for, the stand-in for the OS ending the queues) released nothing: "no standing wait found (walk 0)". The job record
# kept a job's buffer only up to 16384 dwords, so the walk had no packets for it; the title's big dcbs are 17k-46k
# dwords. Now a job's buffer is kept up to 131072 dwords (512 KiB), and the copy is dropped when the job is done, so only
# the jobs in flight hold one. No switch: it changes only what the exit teardown and the fault record can read.
#   mkf7l.py <unit after mkf7k.py (f9a589fc)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'f9a589fc', 'not the unit after mkf7k.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('	if (n <= 16384) j.ibc.assign(ib, ib + n);\n',
    '	if (n <= 131072) j.ibc.assign(ib, ib + n); // exp 0448 (tag ex448d): the big dcbs too (was 16384)\n')
rep('''	Pl439Job& j = g_pl_jobs[id & 511u];
	if (j.id == id) j.done = true;
}''', '''	Pl439Job& j = g_pl_jobs[id & 511u];
	if (j.id == id) {
		j.done = true;
		std::vector<uint32_t>().swap(j.ibc); // exp 0448 (tag ex448d): only the jobs in flight keep their copy
	}
}''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7l: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
