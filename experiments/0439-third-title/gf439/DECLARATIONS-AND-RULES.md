# What a title's declarations could give the import rules, and what they cannot (11-29; for the next plan)

Written after exp 0448's `DECLARED-MEMORY.md` (exp/0448-relevance-audit 964e29bd). Its findings are taken as read:
- the map call's protection (GPU read `0x10`, GPU write `0x20`) is stored and decoded, and nobody reads the decoded mode;
- the GPU-write bit's only reader is `mw439_eager` (`BC5_DIRECT_EAGER_GPU_WRITE`, off unless "1", no table row);
- the import switch today is the mapping name (launcher lists, and "FileSystem" in the code);
- AGC's resource registration answers "not available" and records nothing.

No plan (c) code until exp 0448's start-declarations census and the call-trace runs are in.

## What each rule needs that a declaration could give directly

| The rule | What it has to find out | What a declaration would give |
|---|---|---|
| First-write detection (gf439) | Which direct views the GPU writes. It learns it after the fact: a 2-MiB chunk holding data with no soft-dirty page. It needs a soft-dirty clear, a detector thread and a promotion. | **The GPU-write bit, at the map call:** which views the GPU may write, before any job runs. |
| Plan (c), import by the shaders' declared use | Which resources a job's programs store to, from decoding each program and resolving its descriptors through the user data, one or two tables deep, at each submit. | **Resource registration, if a title calls it:** the type, address, size and name of each GPU resource, with no decoding. |

- **Plan (c) can't name** bindless or computed resources (on 11-29's static counts, 109 of the second title's 767 store
  instructions, 20 of the third title's 5,918) or stores through computed addresses.
- **The GPU-write bit would bound plan (c)'s search:** only resources inside views mapped GPU-writable need resolving.
- **Granularity:**
  - the bit is per mapping, so a whole view;
  - registration is per resource;
  - plan (c) is per written range, per job;
  - detection works on 2-MiB chunks.
- **The third title's start fault would be covered by the bit, as far as the records show:** with
  `BC5_DIRECT_EAGER_GPU_WRITE=1` (honouring the bit whole) it starts; without it, it faults at 3 s (F920; 11-29 01:22
  again under the arming form). So the memory it writes first lies in views mapped with the bit.
- **The second lesson of tonight follows from this:** detection alone cannot protect the start, and the bit at the map
  call could.

## What a declaration cannot give

- **Which pages are actually touched.**
  - Honouring the GPU-write bit by importing every such view whole costs what was measured (0439n, 11-28):
    - the first title: GTT from 8.6-9.0 GiB to about 12.99 GiB (the 13-GiB limit), +4.3 GiB, free memory at its floor
      (135-153 MiB, under 500 MiB for 132-148 s);
    - the second title: -1.9 flips/s.
  - The cost is not a lack of knowledge: a view's never-touched pages become real and pinned when it is imported.
  - The console commits direct memory at once (records only, TODO(verify)); this box shares its 16 GB with the host and
    the GPU cannot take a retryable fault on an unimported page here (TODO(verify): gfx1013 retry faults).
  - So the bit says **where** the GPU may write; it does not make "where" cheap.
- **When, and by which job, the GPU first writes:** it gives no order. A rule that imports less than the whole
  declared view still has to know a job's targets before it runs (plan (c), or the named targets of dt412/dt439).
- **Whether the declarations discriminate.** If a title maps nearly all of its direct memory GPU-writable (the asset
  library does: both bits on every map), the bit is "import everything" and the cost above applies. exp 0448's census
  (MiB by GPU-read / GPU-write / CPU bits and by memory type, per title) answers it.
- **Registration only if a title calls it.** BC5 answers the query with "not available", so a title may skip
  registering. Under BC5 a title not calling it is no evidence; it needs the registration answered (recorded) before
  a census can count it.

## How the pieces could fit, to be decided on the census

1. **The GPU-write bit chooses the candidate views** (every title, at the map call, no list, no detector). A view without
   the bit is never imported for GPU writes, which takes the wide spans and the first title's nine promoted views out
   of the question.
2. **Inside a candidate view, import what a job will write before it runs:** plan (c)'s written resources and the named
   targets, or the registered resources if titles register.
   - Whole-view import only for a view too small to matter, or where neither (c) nor registration names its writes.
   - The rest of the view stays under K1r's zero cover. That cover is read-only, so the job-time naming must be
     complete for what a job writes.
   - Then the cost is the written ranges, not the declared views.
3. **Detection stays a tripwire:** a GPU-first chunk inside a candidate view that nothing named is a bug record, not a
   promotion (the gf439 detector, its clear in the process removed if the stack run shows it costs). Outside candidate
   views it should never fire.
4. **Measured before choosing:**
   - the census's MiB with the GPU-write bit per title, against the +4.3 GiB;
   - whether the third title's first 3 s writes fall in views with the bit;
   - the registration calls once they are answered.
