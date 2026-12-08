#!/usr/bin/env python3
# exp 0453: cut A6 of the 2026-12-07 audit on the backend export (direct.cpp 8b628407, after kit mca1's patcher).
# BC5_0453_BOS=1: the submit's BO list is built in a thread-local vector kept between submits (clear(), no free and
# malloc per submit) instead of a fresh local vector. The same handles are pushed in the same order by the same code,
# so the list the kernel gets is the same; thread-local because submits run on several threads (exp 0436).
# --final: the after-acceptance form (2026-12-08): the kept vector always, no word.
# Usage: python3 -I mk453.py <backend dir with src/direct.cpp> [--final]
import sys, pathlib

final = "--final" in sys.argv[2:]
p = pathlib.Path(sys.argv[1]) / "src" / "direct.cpp"
s = p.read_bytes().decode("utf-8")
if "BC5_0453_BOS" in s or "exp 0453 (cut A6)" in s:
    sys.exit("mk453: already applied")
old = ("    std::vector<amdgpu_bo_handle> bos;\n"
       "    bos.reserve(impl_->userptrs.size() + 1);\n")
new = ("    static const bool bos453 = [] { // exp 0453 (cut A6): the BO list in a kept thread-local vector\n"
       "        const char *e = std::getenv(\"BC5_0453_BOS\");\n"
       "        return e != nullptr && e[0] == '1' && e[1] == 0;\n"
       "    }();\n"
       "    std::vector<amdgpu_bo_handle> bos_local;\n"
       "    thread_local std::vector<amdgpu_bo_handle> bos_kept;\n"
       "    if (bos453) bos_kept.clear();\n"
       "    std::vector<amdgpu_bo_handle> &bos = bos453 ? bos_kept : bos_local;\n"
       "    bos.reserve(impl_->userptrs.size() + 1);\n")
if final:
    new = ("    thread_local std::vector<amdgpu_bo_handle> bos; // exp 0453 (cut A6): kept between submits, one per thread\n"
           "    bos.clear();\n"
           "    bos.reserve(impl_->userptrs.size() + 1);\n")
n = s.count(old)
if n != 1:
    sys.exit(f"mk453: anchor found {n} times, not once")
s = s.replace(old, new)
p.write_bytes(s.encode("utf-8"))
print("mk453: cut A6 applied (%s)" % ("final form, no word" if final else "BC5_0453_BOS"))
