# The xmem memory path against BC5's direct path (exp 0448, 2026-12-01)

The maintainer pointed at two projects (an Xbox-Series runtime for Linux on AMD) whose memory path is one RADV
patch; the top session read the patch and wrote `notes/xmem-ref/NOTES.md` (outside git, with the patch itself;
third-party, GPL-3.0; nothing of it is copied here). This note compares it with BC5's direct path. Offline: no
box access while the maintainer tests. Every item is marked **checked** (read by this session, with the place)
or **unverified**. The kernel's source is not on the laptop: everything about what the kernel does with an
object's pages is unverified here and is what the test of section f measures.

## What they do (checked in the patch text, the driver's buffer file)

- All grains of a pool are created when the pool is created: `GEM_CREATE` per grain, domain GTT, flags CPU
  access, explicit sync, always valid in the VM (patch lines 1105-1109). The grain is a power of two of at
  least 64 KiB (1072).
- The CPU view is the driver's own mmap of each grain at the title's address, `MAP_SHARED | MAP_FIXED` on the
  DRM file (1119-1120, 1245-1251); the same grain may be mapped at several addresses.
- The GPU view is one address range for the whole title space; grains are put in with the REPLACE operation
  (593); holes are covered with one 32 MiB read-only zero buffer mapped repeatedly (559-567).
- Their submission's buffer list takes the pool objects of OTHER owners only (464-477: an object whose owner is
  this winsys is skipped): their own always-valid grains are in no list. Page-table changes are queued as
  address ranges and applied once, in the submission path (930-1000, 1818).
- No write detection and no copy: both sides see the same pages. No udmabuf, no memfd, no userptr.

## a. Side by side

| Step | BC5 today (the title-free tree) | xmem | 
|---|---|---|
| The title allocates direct memory | book-keeping only: a range of offsets in one memfd of the pool's size (`memory.cpp`, `PhysicalMemory::Alloc`, 3028); no page is committed | GEM objects are created: the kernel driver owns the pages |
| The title maps a view | `MAP_SHARED | MAP_FIXED` of the memfd at the title's address (`memory.cpp` 6352 records it; ADR 0006) | the driver's mmap of the object(s) at the title's address |
| The GPU gets the memory | ranges of the memfd are exported as dma-bufs and imported (`direct.cpp` 997-1034, `import_memfd`: `UDMABUF_CREATE`, import, close), in 2 MiB chunks merged to at most 32 MiB; which chunks, and when, is the unit's import machinery (`direct_sync_one` 3774, `direct_force` 4238, the hints 5607, the map rule 2322; about 2,300 lines) | nothing to do: the object is the memory |
| The GPU address | equals the title's address; one VA operation per imported piece and view (`direct.cpp` 1036, `map_shared`), remade by `sync_mappings` (unit 4367) | title address plus a constant base; REPLACE per grain and map, applied once before a submission |
| A submission | carries a buffer list: every imported object, or a short list of those near the addresses the job touches (`direct.cpp` 1680-1767) | carries no entry for the title's memory |
| A CPU write the GPU must see | already there (same pages) once the chunk is imported; BEFORE the import the chunk is found by data (`SEEK_DATA`) or by a hint | already there, always |

**Is it step (c) of `UNIFIED-MEMORY.md`?** The same goal (the allocation is the GPU's object, no import step),
reached from the other end. Step (c) as written keeps the memfd and exports each allocation whole; xmem makes
the driver's object the backing and gives the CPU a view of it. The differences that matter:

1. **Who owns the pages.** Step (c): shmem pages of the memfd, pinned by the export for the object's life (F921:
   they can never be reclaimed). xmem: the driver's pages, mapped to the CPU as a PFN map; what the kernel may do
   with them when idle is section e.
2. **The buffer list.** An imported dma-buf cannot be created "always valid" (the flag belongs to `GEM_CREATE`):
   step (c)'s objects stay in every submission's list; xmem's are in none. Section c.
3. **What the CPU mapping can do.** Section d: a PFN map is not a file mapping.
4. **Granularity.** xmem's grain exists for moving pieces between RAM and a discrete card. BC5 has no such move:
   the natural object is ONE per allocation (8 for the first title, 9 for the third, 282 for the second), with
   views mapped by offset into it, as the VA operation and the mmap both take an offset and a size.

## b. What would leave, and the calls

Lines: the same about 2,300 lines of the unit that step (c) removes (section 7 of `UNIFIED-MEMORY.md`), and in
the backend also `import_memfd` with its udmabuf file (40 lines) and the building of the buffer list for the
title's memory (the short and the full list, `direct.cpp` 1640-1767, about 130 lines); the list keeps only the
host's own objects and the userptr objects of the anonymous rest (stacks, module data, flexible memory: 0.65 GB,
which is not direct memory and stays as it is).

Kernel calls, counted from the code paths (**checked** as paths; the counts are arithmetic, not measurements):

| Event | Today (value 1: a GPU-writable view imported whole at its map) | One object per allocation |
|---|---|---|
| An allocation of 2 GiB | none | 3: create, the mmap offset, nothing else until a map |
| A map of that view | per 32 MiB piece: create the dma-buf, import it, close it, one VA operation: 64 x 4 = 256 calls; plus the CPU mmap | the CPU mmap and 1 VA operation |
| A view imported by data | one `lseek(SEEK_DATA)` walk per sync over the view, then the same four calls per newly written piece, at every sync until the view is full | nothing: no sync, no walk |
| A submission | the buffer list ioctl when the set changed (create and destroy), or a short list made for this submission; the kernel then takes every listed object's lock | no list entry for title memory |

In the maintainer's terms: every map of a GPU-writable view does about a hundred times fewer kernel calls; every
submission stops reading the chunk map of the memfd and stops rebuilding mappings; the by-data scan, which runs
at each sync for as long as a view is not full, disappears. Whether any of it shows in frames is not claimed.

## c. Buffer-list entries per submission today

- **Checked in the code:** a submission lists either the "full list" (every imported object; the list handle is
  cached and made again only when the set of objects changed: `direct.cpp` 1718-1730, `kept`) or a "short list"
  of the objects near the addresses the job touches (1690-1715), created for that submission.
- **From existing records:** the second title's imported memory is 90 to 121 objects (experiment 0379's table:
  "11,324 MiB in 90 BOs", "9,306 MiB in 121 BOs"; experiment 0288: "94 BOs, 12030.0 MiB pinned"). So a full
  list carries about a hundred entries for title memory, plus the userptr objects and the host's own few.
  The count per submission is journalled as `bo_count`; no record of its distribution was read for this note.
- **Would always-valid objects remove them?** By the flag's meaning, yes: such an object shares the VM's own
  lock and is kept valid with the VM, so it is not listed (the patch relies on it: its own grains are in no
  list). What the kernel spends per listed object in a submission (a lock, a validation, a fence) is
  **unverified**; the test of section f times a submission with 1,024 listed objects against 1,024 always-valid
  ones.

## d. What breaks or needs an answer

| Question | Reading | Mark |
|---|---|---|
| The memfd is what the guest's views sit on | Direct memory only. Guest file mappings, stacks, module data and flexible memory are not in the pool memfd and stay as they are. The JIT's own memfd (`memory.cpp` 7190) is separate | checked |
| `read()` of a file into guest memory (the loads) | A buffered read copies through the page tables and works on a PFN map. What needs the page itself does not: O_DIRECT reads, registered buffers of an asynchronous ring, `process_vm_readv`, a SHARED futex on that memory | unverified: the test tries each |
| Does BC5 use any of those on direct memory | The unit includes the header of `process_vm_readv` (line 41: where it is used was not traced); the loads are plain reads (`O_DIRECT` is ignored by the host's file layer, `fileSystem.cpp` 731); guest locks are host objects, not futexes on guest memory (not traced) | partly checked |
| Catchers that work by protection (`mprotect`) | Protection changes work on any mapping | unverified, in the test |
| The soft-dirty bit (experiment 0412's writers census) | Not kept for PFN maps as far as remembered; the census that used it exists only to find who writes a chunk first, which this form makes moot | unverified, in the test |
| Core dumps, gdb, fault records reading guest memory | A driver mapping is left out of core dumps; a debugger's read goes through the mapping's own access method | unverified |
| `madvise`, huge pages | No transparent huge pages on a driver mapping; `MADV_DONTNEED` cannot drop the object's pages | unverified, in the test |
| A partial unmap and a remap of part of an object | The CPU side is ordinary `munmap` and `mmap` with an offset; the GPU side is a VA operation with offset and size. Nothing in the form needs whole-object maps | unverified, in the test |
| 2 MiB or 64 KiB grains | Neither: one object per allocation. A grain only matters if the kernel treats an object as the unit of something we want finer (reclaim: section e) | reasoning |
| The 13 GiB limit | The driver's own objects count against the same limit on GTT memory as imported ones do | unverified |
| An allocation the box cannot back | `GEM_CREATE` fails at the allocation call, and the title can be given the console's error there: this is step (e), and it is cleaner here than with an export that fails at the first map | reasoning |
| ADR 0006 rejected "driver objects mapped into the guest" | Its reason was the variant with objects created on first touch behind `PROT_NONE` (a kernel read into untouched memory fails) and that it "replaces KytyPlus's memory backing instead of using it". With every object created at the allocation the first reason is gone; the second stands: the pool's allocator, the memfd views and every reader of the memfd's layout in the host are replaced | checked (the ADR's text) |

## e. RAM

The top session's reading: it saves none. This session agrees, **unverified**, on these grounds:

- An always-valid object is kept valid with its VM: whatever the kernel moved out is brought back at the next
  submission. For a running title that is every few milliseconds. Everything allocated stays resident, as in
  the console's form. (When exactly a GTT object's pages are first committed, at creation, at the CPU's first
  touch or at the first submission, is what the test prints at each stage.)
- A variant that could let the kernel take untouched memory back: objects NOT always valid, listed only in the
  submissions that use them. An object outside every recent list may be moved out, and its GPU page-table
  entries go with it; a GPU access to it then faults. So the variant is safe only if the host knows which
  objects a submission touches, which is the question no rule of ours answers without a name (Q45, the
  inventory's sections E to G). It is not title-free knowledge; with one object per allocation it would also be
  all-or-nothing per heap. Not faithful (a console title's memory does not vanish), and not offered.
- So against step (c) the difference is not how much is resident but what holds it: pinned shmem (never
  reclaimable, invisible to the kernel's accounting of unevictable memory) against driver pages the kernel
  knows how to move. That may matter for how the box behaves AT the wall (F921's silent freeze against an
  orderly failure): **unverified**, and not measured by the test below.

## f. The stand-alone box test (written, not run, not compiled)

`kit/xmem/xmemtest448.c` and `kit/xmem/xmemtest448.sh`. Raw ioctls on the render node, no emulator. 1,024 objects
of 2 MiB (2 GiB), in two forms: always valid and unlisted, or listed in every submission. It prints
MemAvailable, Shmem, gtt_used and vram_used after: the creation, the CPU maps, the CPU writing a quarter, the GPU
maps, the first submission, all submissions, 5 s idle, the free. It times 200 empty submissions per form (the
first apart). On the last object it tries the calls of section d (a file read, an O_DIRECT read,
`process_vm_readv`, a shared and a private futex, `mprotect`, `MADV_DONTNEED`, the soft-dirty bit, a partial
unmap and another object mapped into the hole).

The script's words: `dry` (compile, and the program's `--plan` for both forms: nothing is opened), `nosubmit`
(everything but submissions), `submit` (repository rule 5: a submission only behind that word). It refuses with
an emulator or one of our units running, on a GPU kernel line of this boot, and with the box lock held.

**Unverified, all of it:** it was written without the kernel's header at hand (no libdrm on the laptop), so
the first `dry` is its compile check; field names follow the uapi header as remembered. Three TODO(verify) marks
stand in the source: the NOP word (Mesa `sid.h`, `PKT3_NOP_PAD`), the unit of the wait's timeout, and that a
submission of sixteen such words is accepted on the GFX ring without the padding Mesa adds.

## g. The zero buffer under holes

Agreed: not to take. A GPU access to memory the title did not map must stay a fault that is recorded (the rule
of 2026-11-13); a zero buffer turns it into a silent read of zeros and a write that lands in memory shared by
every hole. It is experiment 0412's sparse span in another form, and that stays closed. Their own audit switch
clears the holes instead, which is the faithful form. One consequence the other way: with every allocation
backed from its allocation, the read-only cover for unwritten chunks (planned after the title-free build for
the F96 class) is not needed either, since no mapped view has an unbacked chunk.

## h. Recommendation

1. **Do not adopt it now, and do not build on it before the test of section f has run.** It needs the kernel's
   answers (commit points, the cost of a listed object, what a PFN map refuses), which are 3 minutes of box
   time, stand-alone, and can go any time the box is free: before `an448` is as good as after, since it touches
   nothing of the tree.
2. **If the test's answers are as read, it is the better form of step (c)**, not a different step: one object
   per allocation created at the allocation call (so step (e), the failing allocation, comes with it), no
   buffer-list entries, no udmabuf. The price is the replacement of the pool's backing in the host (ADR 0006's
   standing reason), which is larger than step (c)'s "export whole".
3. **Parts that can be taken without changing the backing**, each small and each its own change: page-table
   changes applied once before a submission instead of at each map (the unit already batches in
   `sync_mappings`; what is new is REPLACE instead of unmap and map); the host's OWN objects (scratch, the code
   area, the read-only cover) created always valid so that they leave the list.
4. **It does not move the first title's wall**: what is allocated is resident in both forms.

Order: `fm448`, the copy cuts, `an448` as agreed; the stand-alone test whenever the box has three free minutes;
the decision between "export whole" and "object first" for step (c) after `an448` and the test are both in.
