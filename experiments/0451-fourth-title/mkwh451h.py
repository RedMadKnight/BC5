# BC5 exp 0451 (tag wh451): u29g's host part, bc5LleAgc.cpp after mkwg451h.py. Normal only. BC5_0451_ME_WATCH=1.
# usage: python3 -I mkwh451h.py <src/libs/bc5LleAgc.cpp after mkwg451h.py> <out>
#   - bc5_wg451_fire(why), called by the backend's watcher thread or at a job timeout (mkwh451b.py), once: the
#     helper's quick dump through the qk439 spawner into ~/bc5-data/captures/faults/quick-wh451-<pid>.txt, then
#     wg451's record (its CP bits, the IB1/IB2 walk, every rc451 hook with the title's call timeline, every guest
#     thread's wait), then wf451's halted wave dump (last: halting may wedge the GPU further).
#   - wg451's record runs once per process: fr412's later call is then skipped.
#   - The title's calls are noted: submit_one (D dcb, A acb; the host's -state buffers skipped) and SubmitEopFlip (F).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n",
    "extern \"C\" __attribute__((weak)) void bc5_wg451_hooks(FILE* f);\n"
    "extern \"C\" __attribute__((weak)) void bc5_wg451_note(char k, uint64_t a, uint32_t n); // exp 0451 (tag wh451)\n")
sub("\tconst char* home = std::getenv(\"HOME\");\n\tif (!on || home == nullptr) return;\n\tstd::string q;\n",
    "\tconst char* home = std::getenv(\"HOME\");\n\tif (!on || home == nullptr) return;\n"
    "\tstatic std::atomic<bool> once {false}; // exp 0451 (tag wh451): one record, the watcher's or fr412's\n"
    "\tif (once.exchange(true)) return;\n\tstd::string q;\n")
FIRE = r"""	bc5_ls451_dump_now("BC5's record at its submission timeout (wg451)");
}
extern "C" void bc5_wg451_fire(const char* why) { // exp 0451 (tag wh451): the backend's watcher or a job timeout
	const char* home = std::getenv("HOME");
	if (home == nullptr) return;
	const std::string q   = std::string(home) + "/bc5-data/captures/faults/quick-wh451-" + std::to_string(getpid()) + ".txt";
	const std::string cmd = "sudo -n /usr/local/bin/bc5-gpu-hang-quick > " + q + " 2>&1";
	const double      t0  = timing_now();
	const int         rc  = qk439_run(cmd.c_str(), 4.0);
	std::fprintf(stderr, "[bc5] exp 0451 (tag wh451): %s: the quick dump to %s (spawner rc %d, %.1f s); wg451's record next\n", why, q.c_str(), rc, timing_now() - t0);
	std::fflush(stderr);
	wg451_at_record(rc < 0 ? std::string() : q);
	wf451_waves("the wh451 watcher, after wg451's record");
}
"""
sub("\tbc5_ls451_dump_now(\"BC5's record at its submission timeout (wg451)\");\n}\n", FIRE)
sub("\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {\n\t\treturn;\n\t}\n\tif (chain_on()) { // ADR 0010: appended; submitted with the call's other buffers\n",
    "\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {\n\t\treturn;\n\t}\n"
    "#ifndef BC5_LEAN\n"
    "\tif (bc5_wg451_note != nullptr && std::strstr(kind, \"-state\") == nullptr) bc5_wg451_note(kind[0] == 'a' ? 'A' : 'D', reinterpret_cast<uint64_t>(ib), num_dwords); // exp 0451 (tag wh451)\n"
    "#endif\n"
    "\tif (chain_on()) { // ADR 0010: appended; submitted with the call's other buffers\n")
sub("\tbc5_tl439(10, static_cast<unsigned long long>(index)); // exp 0439 (tag tl108): the title's flip call (each entry)\n",
    "\tbc5_tl439(10, static_cast<unsigned long long>(index)); // exp 0439 (tag tl108): the title's flip call (each entry)\n"
    "\tif (bc5_wg451_note != nullptr) bc5_wg451_note('F', static_cast<uint64_t>(index), static_cast<uint32_t>(flip_mode)); // exp 0451 (tag wh451)\n")
EOP = "static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,\n                                       void* unk) {\n#ifndef BC5_LEAN\n"
sub(EOP, "#ifndef BC5_LEAN\n"
    "extern \"C\" __attribute__((weak)) void bc5_wg451_note(char k, uint64_t a, uint32_t n); // exp 0451 (tag wh451): the backend's\n"
    "#endif\n" + EOP)
open(out, "wb").write(t.encode("utf-8"))
print("wh451h: the watcher's fire (quick dump, wg451's record, waves); the title's submit_one and EOP flip calls noted")
