# 0448: what the titles declare about their memory (the census's results, 2026-11-29)

The measured half of `DECLARED-MEMORY.md`. One normal run per title on the boot of 01:23, private normal
`21815166` (the shared tree with `census/mkde448.py` and `census/mkwt448.py`), stock kernel, no GPU line, every run
ended by the runner with exit 0. Sums without their import lists: `census/raw/de-<title>.txt`, the waits:
`census/raw/wt-<title>.txt`. The call trace rode in the same runs (the top session's word); its files stay outside
git (they carry paths).

## 1. Direct memory by the map call's protection

MiB mapped, live at the end of the run, from the map calls joined to the allocations.

| Title | GPU read and write | GPU read only | No GPU bit | Maps |
|---|---|---|---|---|
| First | 12,406 (all of it) | 0 | 0 | 8 |
| Second | 8,019 (7,704 in 8,292 maps + 315 in 1,015) | 2,593 in 16,901 maps | 1,535 in 187 maps | 26,395 |
| Third, both modes | 4,110 (4,032 in 3 maps + 78 in 1) | 5,567 in about 29,875 maps | 630 in 2 maps | about 29,880 |

- **The third title's declarations discriminate.** Its GPU-writable memory is three large maps and one small one;
  everything else the GPU may only read, in tens of thousands of small maps.
- **The first title's do not.** Every byte of direct memory is mapped GPU read and write, in eight maps, the
  2 GiB general heap included.
- **The second title is in between.** Two thirds are GPU read and write, among them heaps whose names say they are
  not render memory at all (an audio middleware heap of 220 MiB, two asset heaps of 1,166 MiB together).

Corrections to the first reading of these numbers:

- **The second title's "3,034 MiB of type 0" is not further memory.** It is allocated with memory type 0 and then
  mapped by the typed map call, which gives type 12 itself; it is inside the 12.1 GiB of the table. So the type
  written at allocation is not the type the mapping has.
- **The memory type does not discriminate either.** The first title uses two types (11: 5,468 MiB, 12: 6,938 MiB),
  but GPU-written pages are found in both; the second and third use 12 for every mapping.
- **The first title's maps carry two more protection bits** (the value is 0xf2 or 0xf3 where the others have 0x32
  or 0x33 at most): bits 0x40 and 0x80. Nothing in the records says what they mean. TODO(verify).

## 2. Where the GPU is known to write

64-KiB pages the direct path knows the GPU writes: label writes of submitted buffers, and the base page of each
colour or depth target. Compute outputs are not in it (the direct path does not know them), so this is a floor.

| Title | Label pages | Target pages | The maps that hold them | In GPU-writable maps? |
|---|---|---|---|---|
| First | 122 | 223 | Two heaps: one of 2,172 MiB (104 label pages, all 223 targets) and one of 184 MiB (16); 1 page in the general heap, 1 in the driver's | all |
| Second | 177 | 91 | Four render heaps (414, 2,758, 36 and 110 MiB), one unnamed GPU-writable map (17 target pages), the driver's; **13 target pages in no direct map** | all that are in a direct map |
| Third, Performance | 522 | 4 | The GPU-writable "anon" maps (520 and all 4), the driver's (1); 1 label page in no direct map | all that are in a direct map |
| Third, Ray Tracing | 928 | 4 | The same (926, 4, 1, 1) | the same |

- **No known GPU write lands outside a map declared GPU-writable**, on any title. The bit is a true necessary
  condition, as far as the direct path can see.
- **On the first title the GPU's writes sit in 2,356 MiB of the 12,406 declared writable.** The 4,608-MiB texture
  heap, the 3,232-MiB resource heap, the two video heaps and all but one page of the general heap have no known GPU
  write. So where the declaration says nothing, what the direct path learns at run time does separate.
- **The pages "in no direct map"** (13 target pages on the second title, 1 label page on the third): targets or
  labels in memory the census's map table does not hold. Not explained: flexible or pooled memory (the census keeps
  no map of it), or a map released before the end. To look at before anything is built on this table.

## 3. What is imported today, against what is declared (the first title only)

The emulator's own summary at 120 s. **It was written only in the first title's run; the second and third have
none, which is a defect of the census, not a result** (the summary is called at one place of the direct sync and
was not reached there; cause not found yet). So the columns below exist for one title.

| First title, MiB | Mapped | Holding data | Imported | Named to the direct path | Named by the colour/depth hint |
|---|---|---|---|---|---|
| Texture heap | 4,608 | 4,254 | 4,254 | 0 | 0 |
| Resource heap | 3,232 | 1,478 | 1,478 | 0 | 0 |
| The GPU heap of 2,172 MiB | 2,172 | 2,172 | 2,172 | 1,630 | 1,436 |
| General heap | 2,015 | 878 | 55 | 2 | 0 |
| The GPU heap of 184 MiB | 184 | 184 | 184 | 182 | 0 |
| Video heaps | 192 | 4 | 4 | 0 | 0 |
| **All GPU-writable** | **12,424** | **8,972** | **8,149** | **1,814** | **1,436** |

- Honouring the write bit as it stands means importing 12,424 MiB where 8,149 are imported today: +4,275 MiB, the
  +4.3 GiB that `DECLARED-MEMORY.md` section 6 derived from the GTT figures. The census confirms that arithmetic.
- The two heaps the GPU writes are already imported whole by data (2,172 of 2,172 and 184 of 184). On this title
  the eager import of written memory would cost nothing; everything the bit would add is memory nobody wrote.

## 4. The resource registration calls

- The first and third titles ship their own AGC libraries; BC5's re-created driver is not loaded for them and the
  trace is empty there. Whether they register resources is not visible from BC5's side at all.
- The second title uses BC5's driver. It calls the memory-requirement query once and the owner registration three
  times (at calls 3,863, 5,375 and 296,075 of the trace); 68 distinct exports called in all. It never calls the
  resource registration itself in this run.
- **What that shows:** the title asks for the feature, is told "not available" with a size of 0, and still tries to
  register owners. **What it does not show:** what it would register if the query succeeded. A refusal upstream of
  the calls that matter makes their absence no evidence (said before the run in `DECLARED-MEMORY.md` section 3).

## 5. The waits census (`census/mkwt448.py`), and what it says about cut W's two clocks

| Title | Lines | What |
|---|---|---|
| First | 6 | Three deferred queues held 100 ms or more; no writer of the label during the hold; the writer came from another thread 255 to 260 ms after the hold began, each time |
| Second (480 s) | 1 | One game-thread wait of 1.0 ms, satisfied |
| Third, both modes | 0 | Nothing |

- **On these routes the two clocks decide nothing.** No give-up, no cycle, no hold that came near 10 s, in about
  17 minutes of play over three titles. The three holds of the first title end by their writer arriving, as a
  parked lane would resume in the design of `kit/DEADLOCK-TEST.md`; the same three delays (255-260 ms) point at one
  repeated situation, not at load.
- **All three holds are the "another thread, late" class**; none is "the waiter's own later submit", the class the
  design was written around. So this census does not show the host-made deadlock. It shows that the limit of
  10 s is far from anything that happens, and the 8-ms give-up was not approached once at the hooked place.
- **What it does not cover:** the waits the two-ring path keeps for the GPU or sees satisfied within its first 8 ms
  (they leave before the hook); the soft-CP replay's own waits, which do run to their 8 ms on the third title
  (310 and 237 per 180 s in `kit/CUT-W.md`) and are another place in the code; and the second title's fight scene,
  where the one recorded give-up happened 4 s before a hang. The route run here does not reach that state.
- **Reading for the cut:** ending the run at these two bounds (cut W as built) costs nothing on the routes; the
  evidence for or against the lane design has to come from the fight scene, with this census on.

## 6. A rule that fits all three, with no table per title (proposal; no code)

What the numbers allow, in the order of certainty:

1. **The write bit as a fence (certain on this data).** A map without the GPU-write bit is never imported for
   writing and never needs to be whole: by-data import and the zero cover stay as they are for it. That is the
   third title's 5.6 GiB in 29,875 maps and the second title's 4.1 GiB. No guess is lost: no known GPU write lands
   there on any title.
2. **Inside the writable maps, the map is the unit, and write evidence promotes it.** The first time the direct
   path sees a GPU write aimed into a GPU-writable map (a label write of a buffer about to be submitted, a colour
   or depth base), the whole map is imported and kept, before that submit. This replaces the colour/depth hint's
   32 MiB above and below, which is a guess at the same thing: the title's own map is the declared extent.
   - First title: the two GPU heaps (2,356 MiB), which are whole already: +0. The texture, resource, video and
     general heaps are never promoted and stay by data: the wall of section 3 is not reached.
   - Third title: its three writable maps (4,032 MiB) at the first label, which is what its private build's word
     does today by the bit alone; the start fault class (the GPU writes before the CPU) is covered from the first
     submit that names a label in them.
   - Second title: the four render heaps and the unnamed writable map, about 3.3 GiB; what that adds over today is
     not known (no summary for this title: the census's defect).
3. **Read evidence imports the range, not the map** (as today: packet operands, buffers a stage names). A sampled
   texture does not promote the texture heap.
4. **What the rule cannot see: a compute shader's output in a writable map that has had no label or target yet.**
   The direct path does not know which bound buffer a shader writes. Two honest choices, to be decided by a count
   and not by taste: treat every buffer a compute stage names inside a GPU-writable map as write evidence (safe,
   and on the first title it may promote the resource heap: +1,754 MiB), or leave it as read evidence and accept
   that a first compute write into an unpromoted map lands in a hole (the fault record then names the map). The
   count that decides: per title, the MiB of writable maps that have compute-named buffers and no label or target.
5. **Nothing in the rule is a list or a size.** It uses the protection bits of the title's own map calls and what
   the command stream says before each submit. The name lists in the launchers and the wired heap name stop being
   needed by titles the rule covers; they go when a run without them is shown clean, one title at a time.

**What the registration calls would add if answered.** Each registered resource is a type, an address, a size and a
name given by the title: the exact extent of a render target or a buffer, where rule 2 uses the whole map. It would
narrow promotion from the map to the resource, and it would name compute outputs if the title registers them, which
closes item 4 for such a title. But it is a tool-facing feature: only one of three titles even reaches BC5's
driver, and that one registers owners and, so far, no resource. It can refine the rule; the rule cannot wait for it.

## 7. What answering the registration family needs (a plan; no code)

| Step | What | Size | What it settles |
|---|---|---|---|
| 0 | The signatures. BC5's driver has every function of the family with no arguments; only the query's one out-parameter is known. Source to find and cite (hard rule 4): the public open-source re-creations of this library; from memory the older console generation's equivalents take (owner handle out, name) and (resource handle out, owner, address, size, name, type, user data). TODO(verify): nothing in the records | A reading task | Whether steps 1-3 can be written at all without guessing |
| 1 | Record only, behaviour unchanged: the three functions the second title imports log their first six integer arguments and, where one points at printable text, the text (a name). Normal build, a word, default off | About 40 lines in `agc_driver_misc.cpp`, one test | What the title passes today while refused: the owner names, and whether the query's argument is a size out or more |
| 2 | Answer the query and the owner calls: a requirement size, handles from a counter, the names kept. Resource calls still refused. Behind a word, default off, one run of the second title with the trace | About 120 lines and tests: an owner table, the query, init, default owner, max name length | Whether the title goes on to register resources once owners succeed, and how many |
| 3 | Accept resources: a table of (handle, owner, type, address, size, name), register / unregister / find / the getters. Record only: nothing in the direct path reads it yet | About 250 lines and tests; the table bounded by the memory the title was told to give | The count that matters: MiB registered by type, and how much of the known GPU-written pages lies inside registered resources |
| 4 | Only if step 3's count shows it: registered writable resources as write evidence in rule 2 (the resource's extent in place of the map's) | In the unit, small; its own cut with an A/B | The refinement of section 6 |

- Steps 1-3 change what a title is told. Per the rules a title-visible answer is console behaviour, not a
  diagnostic: once step 3 is right it is built in for every title with no word, and it reaches lean. Until then
  each step runs behind a word in a private build.
- The first and third titles are out of its reach as long as they run their own driver library; for them the
  registration would have to be read where their library hands it to the system, which is not looked at here.
- Risk named now: answering the query makes the title allocate and hand over memory for the registry (the
  "user memory" of the query's name). The size BC5 answers decides how much; a wrong large value costs the title's
  memory for nothing. Step 1 shows what it expects.

## What this census did not do

- The summary at 120 s is missing for the second and third titles (section 3). The per-title cost of rule 2 for them
  is therefore not in this file.
- Compute outputs are not marked (section 2, section 6 item 4).
- One run per title; the routes are the usual ones, not the second title's fight scene.
- The import lists (every imported function, bound or not) are in the sums on the laptop and are not copied here.

## 8. Registration, step 0 done: the signatures, and what the public sources say the console does (2026-11-29)

Two web searches for the function names found nothing public. The signatures are in two public re-creations held as
reference clones beside the repository:

| Source | What it has |
|---|---|
| AnyPS5 (GPL-2.0), commit `27c88a8d75`, `core/libs/prx/libSceAgcDriver/Resource/src/Registration.cpp:26-161` and `Resource/src/Lifecycle.cpp:12-16` | The whole family for this console generation with parameter lists: register owner (handle out `uint32_t*`, name); register resource (handle out, owner, memory, size, name, type, user data `uint64_t`); register multiple resources (handle out, owner, descriptors, count); the GDS form (handle out, owner, offset, size, name, type, user data); unregister by owner or resource; the default owner (handle out); the getters (name, type, user data, base address and size, shader GUID); the maximum name length (out `uint32_t*`, writes 0xfc); the query (`uint64_t*` size out); init |
| Kyty (MIT), commit `4733b7e1c9`, `source/emulator/src/Graphics/Graphics.cpp:675, 691` | The older generation's two calls with the same lists: (handle out, name) and (handle out, owner, memory, size, name, type, user data). This one stores what it is given |

- AnyPS5's own note (`docs/dev/debt/libSceAgcDriver.md`, the resource registration entries) says its parameter lists
  "follow the libSceGnmDriver counterparts and are unverified", so the two sources are one line of evidence, not two.
- **What matters more than the lists:** the same source states that the registration is unavailable on the console
  as sold: its functions return the "resource registration unavailable" code (`0x8A6C9018`, the code BC5 returns
  too), with the comment that registration feeds GPU debugging tools, none of which are attached, and that the game
  treats the code as benign; its notes say a title builds its descriptors and explicitly accepts that code with an
  invalid handle. BC5 has no source of its own for this; it is that project's reading, cited as such. TODO(verify).

**What that does to the plan of section 7.** If the console as sold refuses registration, then BC5's refusal is the
console's behaviour, and answering the calls would make BC5 behave like a development kit with tools attached.
By the project's own rule (console behaviour first) steps 2 to 4 are withdrawn as a path to a built-in feature:

| Step of section 7 | Now |
|---|---|
| 0 Signatures | Done (above) |
| 1 Record only, still refusing: the functions take their arguments and log them (names, sizes, types; behind a word, normal build) | **Stays, and is the whole of it.** A title that registers although refused tells BC5 its resources for free; a title that stops after the refusal (the second title stops after the owners) tells nothing, and that is the console's situation too |
| 2 Answer the query and the owners | Withdrawn: not what the console as sold does, by the one public source |
| 3 Accept resources | Withdrawn, the same |
| 4 Registered resources as write evidence | Only from what step 1 records, if a title registers anyway |

- Step 1 as a port: BC5's driver gains the parameter lists (from AnyPS5, GPL-2.0, cited in the file's header as
  ports are) and returns what it returns today. About 60 lines and a test that each function still returns the code
  and writes nothing through its out-pointers.
- So the rule of section 6 stands on the map calls' bits and the command stream alone. That is also what the
  console has to go on at run time, if this reading of the registration is right.
