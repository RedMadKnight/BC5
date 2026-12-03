// Kit mca1: laptop-only stand-in for <sys/mman.h> (the Windows compiler has none), so that bc5/cs0439.hpp compiles in
// the stand-in programs. Never used on the box: dryrun.sh adds this directory only on MINGW/MSYS/CYGWIN.
#pragma once
#include <cstddef>
#define PROT_READ 1
#define MAP_SHARED 1
#define MAP_FAILED ((void *)-1)
inline void *mmap(void *, std::size_t, int, int, int, long) { return MAP_FAILED; }
inline int munmap(void *, std::size_t) { return 0; }
inline int mlock(const void *, std::size_t) { return -1; }
inline int munlock(const void *, std::size_t) { return 0; }
