# 0448: what a title declares about its memory, and what BC5 does with it (2026-11-29)

**The question** (the maintainer's, through the top session): a game must tell the system at its start whether and how
its memory will be used by the GPU, and BC5 ignores it. Is that so?

**The answer in short: largely yes.** A title declares in four ways; BC5 stores most of what it is told and then
decides imports from something else. The one declaration it can act on (the GPU-write bit of a mapping) is off by
default, and the one family it could learn the most from (AGC's resource registration) is answered with "not
available". What BC5 uses instead are six run-time guesses, listed in section 5. Whether the declarations are enough
to replace the guesses is not known from reading: section 7 is the census that measures it.

Reading only. Lines are of the live tree (KytyPlus `f266548` + main's series): `M` = `src/kernel/memory.cpp`,
`L` = `src/libs/bc5LleAgc.cpp`, `A` = `src/libs/libAmpr.cpp`, `B` = `backend/`. The kit (priv113) differs only where
section 2 says so.

## 1. Direct memory allocation

| What the title passes | What BC5 keeps | What BC5 does |
|---|---|---|
| Size, alignment, search range, **memory type** (`M:5927`; the main variant forwards, `M:5980`) | A block with the memory type (`M:3054-3066`) | The type is copied to the mapping's range (`M:6350-6352`) and read back only by the two query calls and as a merge key (`M:5896`, `M:6844`, `M:634`). Nothing that decides an import reads it, and the accessors the direct path uses do not carry it (`M:2414-2423`) |

- **Backing:** one memfd for all direct and flexible memory, sized once at start to the whole pool and never grown
  (`memoryAddressSpace.inc:86-110`, `M:2950`; 13,668 MiB by the records). Its pages are **not** real at the
  allocation, nor at the map call: a direct mapping is a shared mapping of the file, and a page becomes real when the
  CPU first touches it. (Flexible memory is the opposite: zeroed, so real, at the map call, `M:3749`.)
- **On the console**, by the project's own records, direct memory is physical and committed from the allocation on
  (exp 0439's README, two places). The records give no public source for that sentence: TODO(verify).
- **A public source for "committed at allocation" was looked for on 2026-11-29 and not found.** Two web searches
  (the allocate and map calls' names with the console wiki; an open emulator's memory manager with "direct memory"
  and "flexible memory") returned nothing that describes the call's commit behaviour: only SDK pages of older
  handhelds, generic kernel documents and one unsourced study page. So the sentence stands as **TODO(verify), with
  no source known**, and no design may lean on it yet. Where a source could still be read: the memory managers of
  the open emulators the project already cites for other facts (how they back the allocate call, and what their
  comments cite), and FreeBSD's behaviour for a device-backed physical pool mapped with a fixed offset. What can be
  said without a source: a pool that a title allocates by physical offset and may map several times at different
  addresses must exist as a fixed range from the allocation on; whether its pages are populated then or at first
  touch is not visible to the title either way, except in what the GPU sees of memory the CPU never wrote, which is
  exactly the case the third title's start fault is about.
- Freed pages are never given back to the host (no hole punching anywhere in the two files).
- There is no getter for a block's memory type registered at all.

## 2. The map calls

| What the title passes | What BC5 keeps | Who reads it |
|---|---|---|
| **Protection**, with GPU read `0x10` and GPU write `0x20` (`M:73-74`) | The raw value per range and per block, and a decoded GPU access mode (`M:304`, `M:3273-3275`, `M:3735-3737`) | The decoded GPU mode: **nobody** (every caller of the two functions that return it drops it). The raw value: the query calls, and one rule of the direct path, below |
| **Flags** | FIXED and NO_OVERWRITE; for flexible memory also NO_COALESCE and the alignment (`M:5309-5317`, `M:6203-6221`) | Other flag bits are dropped unchecked |
| **The name** (the named map variants, and the set-name call) | Up to 31 characters per range (`M:5573-5575`, `M:6430-6431`). A plain direct map has the name "" (`M:6353`); a batch map names its entries "anon" (`M:7569-7571`) | The query call, one check of the kernel for "AMM", and the direct path's name lists, below |
| The **type** argument of the typed map, the typed protect and the batch entries | Stored by the typed map (`M:6394-6395`); dropped by the typed protect and the batch map (`M:7514`, `M:7587-7591`) | As the memory type above |

- **The host mapping ignores the protection:** every guest mapping is read-write on the host (`inc:756-758`).
- **The one rule that reads the GPU-write bit:** `mw439_eager` (`L:2399-2401`): a direct view whose protection has
  `0x20` is imported whole, as an eager name is. It is on only when `BC5_DIRECT_EAGER_GPU_WRITE` is exactly "1"
  (`L:2390-2391`). The comment above it calls it a row of the defaults table; **no table has the row**, so it is off
  unless a launcher sets it. The GPU-read bit is tested nowhere. The comment itself marks the bit's meaning as not
  verified against a public source (`L:2385`).
- It applies only on one of the two paths that build the view list: the incremental path drops the protection
  (`L:2513`, `L:2575-2578`).
- **The name lists** (how they are used, exactly): two environment words, `BC5_DIRECT_EAGER_NAMES` and
  `BC5_DIRECT_LAZY_NAMES`, each a comma-separated list matched against a mapping's whole name (`L:2263-2372`).
  - A view whose name is in the eager list: every 2 MiB chunk of it is imported at the next sync (`L:3874-3878`).
  - In the lazy list: only chunks something has forced (`L:3880`, `L:3892`).
  - In neither: "by data": a chunk is imported once the file holds data there, which means once the **CPU** has
    written it (`L:3881-3890`). This is the default for every mapping.
  - Neither word has a default; the defaults header says they "stay in the launcher". So **the lists are per-title
    tables kept in launchers**: the titles' own heap names, chosen by hand.
  - One name is in the code: "FileSystem" is always eager and is taken out of the lazy list (`L:2283-2292`,
    `L:2363-2365`). That is a name of one engine's heap, hard-wired.
  - The asset library's own maps are named "AMM" by BC5 so that the eager list can name them (`A:2158-2160`); they
    are passed with both GPU bits, and BC5 adds CPU read-write to them (`A:2146-2154`, `A:3304`).
- **The kit** has the same rule, the same lists and the same default (no row), plus its promotion rule
  (`BC5_0439_PROMOTE`, off by default): a detector thread that looks every 500 ms for a chunk the GPU wrote first and
  then imports every named view whole, and wide-span rules that only count.

## 3. AGC's resource registration

- **The whole family is answered with an error.** In BC5's re-created driver each of the twenty-odd functions
  (query the user memory requirement, init, register owner, register resource, register a GDS resource, unregister,
  the default owner, find, the user data and the getters) takes no argument and returns the "resource registration
  not available" code; the query writes 0 (`B src/reimpl/agc_driver_misc.cpp:229-255`, header
  `B include/bc5/reimpl/agc_driver.hpp:479-497`, test `B tests/reimpl/agc_driver_test.cpp:1907-1921`). KytyPlus's
  own bodies do the same (`src/libs/agc.cpp:1630-1675`). So nothing is recorded: no type, address, size or name of
  any resource reaches BC5.
- **Do the titles use it?** The second title's main executable imports three of them (the query, register owner,
  register resource), and its performance-marker library imports thirteen (exp 0336's import list, a compressed raw
  log). Whether any is **called** is not recorded anywhere. No import list exists in the records for the first and
  the third title.
- Because the query returns "not available", a title that asks first is told the feature is absent and may then not
  register anything. That makes "the title does not call them" under BC5 no evidence about what it would declare on
  the console.
- **How to read it on the box today, with no new build:**
  - calls: a normal run with `BC5_REIMPL_CALLTRACE=1` prints the first three calls of every export of BC5's modules
    and the last 64 at exit (`src/libs/bc5Reimpl.cpp:160-185, 213-230`): it shows whether the registration functions
    are called and in what order;
  - imports: the loader prints every bound import ("Relocate: ...") only for modules loaded by the load-module call,
    not for the main executable (`src/loader/runtimeLinker.cpp:1471-1479`, `src/libs/libKernel.cpp:1332`); unresolved
    ones are always printed ("Stubbed: ..."). A full list for the main executable needs the census build of section 7.

## 4. Other things declared up front

| Declaration | What BC5 does |
|---|---|
| The process parameter block of the executable | Only its address is kept (`src/loader/runtimeLinker.cpp:3027-3031`); the one field read is the SDK version. No memory field of it is parsed. The flexible memory size comes from the title's `param.json` instead (`systemContent.cpp:178-181`); the page-table sizes there are read and only logged |
| Video-out buffer registration (addresses, and the attribute: format, tiling, width, height, DCC control) | Kept per buffer (`videoOut.cpp:1323-1353`, `1413-1513`). **Nothing is imported at registration**; the buffer's memory is read at each flip (`videoOut.cpp:1061`, `1080-1094`) |
| The asset library's "give direct memory" and its map commands | The give call allocates direct memory for the library's pool (`A:4181-4209`); the map commands become typed direct maps named "AMM" with both GPU bits (`A:2102-2170`) |
| Shader binaries | BC5's create-shader relocates the header's pointers and patches the program address; it reads no table of resources (`B src/reimpl/agc_shader.cpp:224-330`). Nothing of a shader feeds an import |
| The process property call | Logged, returns 0 |

## 5. The gap

| Declaration | The console (by the records; sources as noted) | BC5 |
|---|---|---|
| Direct memory allocated | Committed physical memory at once (TODO(verify): no public source in the records) | A hole in a file until the CPU touches it |
| Mapped with GPU read / write | The GPU can use the range from the map call on | **Ignored** by default. With the off-by-default word the GPU-write bit imports the view whole |
| The mapping's name | A label for tools | **Used as the import switch**, through hand-made per-title lists in launchers, and one name wired into the code |
| Memory type | Selects the cache attributes of the mapping | Stored, never used |
| Resource registration (type, address, size, name of each GPU resource) | Recorded by the system | **Refused**: the title is told the feature is not available |
| Video-out buffers | Scan-out memory known from registration | Kept; read by a copy at each flip |

**The run-time guesses that exist only because a declaration is not used:**

| Guess | Where | What it stands in for |
|---|---|---|
| "By data": import a chunk once the CPU has written it | `L:3881-3890` | The map call's protection. It cannot see memory the GPU writes first, which is the third title's start fault |
| The colour and depth hint: every render target's and depth buffer's base, with 32 MiB above and below | `L:5733-5899`, called at `L:14978` | The same, for GPU-written memory: BC5 reads the register writes to learn where the GPU will write |
| Packet operands not mapped are imported (`BC5_GUARD_K1_FILTER`, on) and the user-data targets (up to 256 MiB) | `L:6051-6060`, `L:6126-6210` | The same, for GPU-read memory |
| Descriptor targets (off by default; the kit's promotion rule and wide-span rules build on it) | `L:6218-6225`, `L:6342` | The same |
| The heap-name lists and the wired "FileSystem" | `L:2263-2372` | A table of which mappings the GPU uses: exactly what the protection bits and the registration would say |
| The K1r zero cover: never-written parts of views are mapped read-only onto one shared zero buffer | `L:3492-3522`, `L:3631-3688` | Committed memory: the GPU may read anything the title mapped, so BC5 shows it zeros without pinning |
| The first-write detection of exp 0439 (its private build) | exp 0439's records | The GPU-write bit |

Two of these are title-keyed in substance although no title id appears: the launcher lists and the wired name.

**What is not known, and decides everything:** whether the declarations discriminate. If a title maps most of its
direct memory with both GPU bits, then "honour the bit" means "import nearly everything", which is the console's
behaviour (all of it committed and GPU-visible) and costs what section 6 says. If it maps only its GPU memory that
way, the bit alone replaces every guess above at little cost. The asset library's maps (both bits on everything)
suggest the first for that library; for the titles' own maps nothing in the records says.

## 6. What honouring the declarations costs on this box, and why

**Measured** (exp 0439's bake record, the first title, 2026-11-28, runs with the GPU-write word on against off):

| | Word off | Word on |
|---|---|---|
| GTT in use, maximum | 8,629-9,032 MiB | about 12,990 MiB |
| The emulator's resident memory, maximum | 6,116-6,710 MiB | 908-985 MiB |
| Free memory, minimum | 2,522-2,778 MiB | 135-153 MiB, under 500 MiB for 132-148 s of the run |

**The arithmetic, from the code and the records** (a reading: no run measured the components one by one):

- **+4.3 GiB of GTT is memory that did not exist before.** By data, only chunks the CPU wrote are imported; the rest
  of each view is a hole in the file and costs nothing. Importing a view whole makes the kernel allocate every page
  of it and pin it: the zero pages become real. Free memory falls by the same 4.3 GiB: 2.5-2.8 GiB minus 4.3 is
  below zero, so the kernel takes the difference from the page cache and from everything else it can reclaim, and
  free memory sits at its floor (about 150 MiB).
- **12,990 MiB is the GTT limit itself** (13 GiB, the box's `ttm.pages_limit`): with the bit honoured the first
  title does not approach the wall, it stands at it.
- **The resident figure falling from 6.1 to 0.9 GiB is not memory moved or saved.** The resident count is of pages
  mapped in the emulator's page tables. Under that pressure the kernel unmaps them from the process to try to
  reclaim them, cannot free the pinned ones, and they stay in memory uncounted in that figure (HANDOFF F927: a pin
  does not make a page unevictable, so it is scanned again and again; one freeze showed the same fall, 5.9 to 0.2 GB).
  The fall is a symptom of the wall. The memory is where it was, plus 4.3 GiB.
- **Pinned memory cannot go to swap, and the box's swap is zram, which is RAM** (HANDOFF F921): nothing relieves it.
- **What the zero cover saves is exactly what the bit spends:** K1r shows the GPU zeros for never-written parts
  without pinning them; importing whole views makes those parts real.

**The budget** (exp 0439's lowest point of a third-title run, 2026-11-25): the pinned pool 11,460 MiB, page cache
1,318 (mostly reclaimable), kernel slab 545, the emulator's anonymous memory 384, GPU pages 381, zram 130, free 257.

**Where room could come from** (each with what the records measured; none is tried here):

| Host cost | Size | Note |
|---|---|---|
| The package mount's process | 695-784 MiB resident | Only for a title run from its package; its block cache is 32 MiB plus the on-disk cache |
| Page cache | about 1.3 GiB at the low point | Reclaimable; it is what the kernel already takes first |
| The desktop shell | about 0.29 GB (147 MiB resident + 139 MiB of GTT) | The lean shortcut already stops it |
| The pool BC5 offers the title | 13,668 MiB | More than the box can pin (GTT limit 13 GiB; the records cite 13,824 MiB and 16 GiB as other projects' choices, and no Sony figure). A title sizes its pools from what it is offered (HANDOFF F353): offering less is a decision about console behaviour, not a saving |
| The GTT limit and the 512 MiB carve-out | 13 GiB of 15.2 | Set by the box's boot arguments (D8, D12) |
| BC5's own copies | not measured | The flip's CPU copy of the whole surface, the emulator's 384 MiB of anonymous memory, the tables of 29,000 GPU mappings |

**The plain limit:** the console has 16 GB; this box has 15.2 GB of which about 13 can be pinned and about 1 GB is
needed by the host. Titles that pin 11.3-12 GiB by data already leave about 1 GB. A title whose declared GPU memory
is much larger than what it touches does not fit committed, whatever is removed from the host; then the honest
form of "console behaviour first" is to honour the declaration for memory the GPU may **write** (where a wrong guess
is a fault or corruption) and keep the zero cover for memory it may only **read** (where zeros are what the console
would show for untouched memory too). Whether that split fits is section 7's count.

## 7. The measured half: a start-declarations census (specified; built next, as inputs)

A normal build of the live tree that only writes, in the census chain's form. No behaviour changes.

**7.1 One journal line per call, for the first 120 s, with the arguments as the title passed them and the result;
a count per call after that:**

| Calls | Fields |
|---|---|
| Direct memory: allocate, allocate main, release, checked release, the size and query calls | size, alignment, search range, memory type; the range returned or the error |
| Map, typed map, named map, flexible and named flexible map, reserve, batch map, unmap, protect, typed protect, set name; pool reserve, commit, decommit | address asked and returned, length, protection as a number and spelled (CPU r/w/x, GPU r/w), flags as a number, the name, the direct offset, the type |
| AGC init; every resource-registration call | the function; for register calls the arguments by position as raw words (BC5's bodies take none today: the census gives them their arguments to print, and still returns what it returns now) |
| Video-out open, set buffer attribute, register buffers, unregister | the attribute's fields, each buffer's addresses |
| The process parameter block at load | its size and its words, with the fields that are known named |

**7.2 A summary at 120 s:** GiB allocated; GiB mapped by protection class (CPU only, GPU read, GPU read and write)
and by name; for each class how much holds data at that moment (pages present in the file) and how much is imported.

**7.3 Statically, with no run of a title's code beyond its load:** the names of the system functions each module
imports from the kernel, AGC, the AGC driver, the asset library and video-out, bound or stubbed, the main executable
included. Names of system functions only; nothing of a title's own code.

**7.4 The join that answers the question:** per title, the views a later normal run shows the GPU writing first
(exp 0439's census of 2026-11-26 and its first-write journals) against the classes of 7.2: is "written by the GPU
first" predictable from protection, name, memory type or registration: completely, partly, or not.

**What it must count to confirm section 5's last paragraph:** the share of mapped direct memory that carries the
GPU-write bit, per title; and of the memory with the bit, the share never touched by the CPU at 120 s. If the first
is near all, the bit does not discriminate; if the second is large, honouring it costs that much.

## Limits of this reading

- Read from the source and the project's records; nothing was run. Four readers went through the files in parallel;
  the claims this document leans on (the rule and its default, the three import classes, the registration stubs,
  the unused GPU mode, the unnamed direct map) were checked again in the source by hand.
- "What the console does" is the project's records, not a public source, wherever this document says so.
- The second title's import list is one raw log of exp 0336 from an earlier build; it was not re-read line by line.

**Measured since (2026-11-29):** the census ran on all three titles; its results, a rule that fits all three and the
plan for the registration family are in `DECL-RESULTS.md`.
