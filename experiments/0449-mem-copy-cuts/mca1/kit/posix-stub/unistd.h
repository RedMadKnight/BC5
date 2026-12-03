// Kit mca1: laptop-only stand-in for <unistd.h> (see sys/mman.h beside it).
#pragma once
#include <process.h>
#define getpid _getpid
inline int mkdir(const char *, int) { return -1; } // POSIX two-argument form; the stand-ins never reach it
