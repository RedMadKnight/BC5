# Bake 0448f kitRq: kitRp plus every write address the stream gives the GPU (tag pw448)

The unit becomes `4fd1acac` by `../mkr448q.py` (`d7a587b6`) on kitRp's `e9817e4f`. The backend is kitRp's (kitRo's).
The new word is `BC5_0448_WRITE_SEEN`: on unless "0", and the value `images` also counts image descriptors. It is a test
build. The swap has the shared (k) as its base, with kitRo's three backend files.

## Why

kitRp's rule 2 (`BC5_0448_WRITE_PROMOTE`) took the first title's lowest MemAvailable from 0.19 GB to 5.5-5.9 GB. But its
write evidence was only labels, memory writes and colour or depth targets. Two runs ended in a GPU write fault in a
GPU-writable map that none of them had named:
- record 20261203-174124, the second title at 8.9 s: 0x8081d86000, a map named "AMM";
- record 20261203-174255, the third title at 2.6 s: 0x504c919000, its 3.4-GB unnamed map at 0x5000000000.

Neither address came from a V# that SET_SH_REG put into a stage's user data. That path is already imported (ud434), and
the pr448 census, which watches compute user data, named neither map.

## What changes

Before each submit, in the buffer and in every piece it chains to or calls (in order), the stream is read for every
address the GPU can write through. Each one inside a GPU-writable direct map that is not yet promoted promotes that map
whole, as a label does in kitRp. The addresses:
- **User data from every source and stage**: SET_SH_REG, SET_SH_REG_INDEX, LOAD_SH_REG, and the pair form of
  LOAD_SH_REG_INDEX (how the third title sets every program, exp 0441). Each aligned quad is checked for a V# (and a T#
  with `images`), and each aligned pair for a 64-bit pointer.
- **One level of tables**: a pointer in user data names a table (up to 4 KiB that the GPU has mapped). Its V#s (and T#s)
  and pointers count too, since a shader loads its descriptors from there or writes through the pointer.
- **Packets that write memory themselves**: DMA_DATA's destination, COPY_DATA to memory, ATOMIC_MEM, EVENT_WRITE with an
  address, COND_WRITE, MEM_SEMAPHORE, DUMP_CONST_RAM, STRMOUT_BUFFER_UPDATE (layouts from Mesa `sid.h`; three marked
  TODO(verify) in the converter).

The rule cannot tell a read from a write. A buffer the GPU can name is a buffer it may write, which is what mw439 assumed
for every map; a map is now promoted only once the stream names it. Image descriptors are left out by default, because
they are what keeps the texture heaps by data. No list, no size, no title id.

`BC5_0448_WRITE_SEEN=0` gives kitRp's pr448 back. `BC5_0448_WRITE_PROMOTE=0` gives mw439 back, whatever this word says.

## What it prints (stderr)

- Normal: kitRp's promotion line. Its "by ..." now names the path: `V# in user data (LOAD_SH_REG_INDEX)`, `pointer in
  user data (SET_SH_REG)`, `V# in a table a user-data pointer names`, `DMA_DATA destination`, and so on. This is the
  answer to which path the two faults came through.
- Normal: one census line per GPU-writable map named only by an image descriptor and not promoted, with the MiB of all of
  them. If a fault lands in one of those maps, run with `images`.
- Both: the word's value once at the start.

## What to look at

- The second and third titles: no early write fault, and the promotion lines that name the AMM map and the map at
  0x5000000000, with their path.
- The first title: MemAvailable. kitRp's 5.5-5.9 GB is the bound; the promotion lines say what the wider evidence took
  back. Its hangs are a separate question: memory is not their cause (kitRp, 3 of 3 with 5.5+ GB free).

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frq-kit`)

As kitRp's, then:

```
python3 -I ../mkr448p.py /tmp/unit-ro.cpp /tmp/unit-rp.cpp                          # e9817e4f
python3 -I ../mkr448q.py /tmp/unit-rp.cpp new/bc5LleAgc.cpp                         # 4fd1acac
```

Then B1 with `--unit=x448frq` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrq.py`, `a0f07681`, from kitRp's files)

| File | md5 |
|---|---|
| `frqchain.sh` | `6e67ebbd` (UX `4fd1acac`; BC as kitRo's; EXTRA_GAINED adds the word) |
| `pins0448frq.inc` | `41dd8683` (PARTS + pw448) |
| `swap0448frq.sh` / `undo0448frq.sh` | `41b97e5d` / `971a032a` |
| `be-changed/` | kitRo's: direct.cpp `73fa94dc`, direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` |

## Laptop check

The new `pr448_scan` (from `namespace ud434` to its end) was compiled with VS clang++ `-std=c++20 -Wall -Wextra
-Wshadow -Werror`, normal and `BC5_LEAN`, against stubs of the unit's views, mappings and promotion. It was run on a
synthetic stream: a LOAD_SH_REG_INDEX pair table that puts a V# into the 3.4-GB map and a pointer to a table into
COMPUTE_USER_DATA, a table that holds a V# at 0x8081d86000 and a T#, and a DMA_DATA.
- Default: anon, AMM and the DMA destination are promoted; the T#'s map gets a census line.
- `images`: the T#'s map is promoted too.
- `0`: nothing is promoted.

The whole unit was not compiled here: B1 builds it.
