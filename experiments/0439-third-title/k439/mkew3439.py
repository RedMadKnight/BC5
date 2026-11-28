#!/usr/bin/env python3
# BC5 exp 0439 (tag ew3439, 11-26 night, after priv63's E): the marker counts as "in the stream" once the submit that
# carries it has finished, not when ef_scan reads its buffer. priv63 (ew2439) marked the flip in ef_scan, which reads the
# whole dcb before its submit; the title's wait for buffer B sits in that same dcb before B's marker, and the served wait
# runs during that dcb's submit, so it saw B marked and waited for its own frame's flip (E: 1,571 waits held, all to the
# 100-ms bound; "found only a request" 0).
# Now: +1 at ef_run_due, when the request's completion starts (the end of the marker's submit, after its ChainInSubmit);
# a marker submitted before the call still counts from the request (ef_request, unchanged); -1 at flipdone's clear.
# Usage: python3 mkew3439.py <d2/new>   (after mkew2439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ew3439)' not in s and '(tag ew2439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


rep("\t\tr->matched = true;\n\t\tg_ef_marked[f.idx]++; // exp 0439 (tag ew2439): its marker is in the stream\n",
    "\t\tr->matched = true; // exp 0439 (tag ew3439): counted as in the stream at its completion's start, not here\n")
rep("\t\tconst EfReq r = t_ef_due.front();\n\t\tt_ef_due.erase(t_ef_due.begin());\n",
    "\t\tconst EfReq r = t_ef_due.front();\n\t\tt_ef_due.erase(t_ef_due.begin());\n"
    "\t\tif (!r.before && r.i >= 0 && r.i < 64) g_ef_marked[r.i]++; // exp 0439 (tag ew3439): the marker's submit has finished\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkew3439: patched', U)
