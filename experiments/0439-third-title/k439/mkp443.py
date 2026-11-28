#!/usr/bin/env python3
# BC5 exp 0439 (tag p443k, 11-26 night, the top session's order): exp 0443's pinned compute rings in exp 0439's private
# build, rebased from exp0443/kit/p443-bc5-side.diff (written against f31de7f1) onto the current kit.
#   - backend: bc5/direct.hpp copied into the kit (it was taken from the shared tree) with kComputeRings 8 and
#     kStockComputeRings 4; direct.cpp's submission slots 32 + 8 x 24 (24 for each of 8 compute rings) and the 8-entry
#     next_comp. Only direct.cpp includes direct.hpp among the backend units, and kComputeRings sizes nothing outside its
#     private Impl, so the kit's direct.cpp and the host are the only users (checked 11-26).
#   - host: p443_pinned() (BC5_0443_PIN=1 AND /sys/module/amdgpu/parameters/compute_pin reads 1; lean reads it too); the
#     acb ring count is 7 pinned rings with it, else at most the stock 4 (a fifth index is EINVAL on the stock module).
#   - every GPU-side cross-queue wait (xq439's XQ_GFX, XQ_ACB) is gated on p443_pinned(): on the stock driver the binary
#     behaves as today whatever the XQ words say. The watchdog v2 (xq439: release the unmet waits, end the holds, drain,
#     then stop) comes with xq439 and stays as it is.
#   - the host's other kComputeRings uses are array bounds or clamps by w428_rings(); no literal 4 counts rings (checked).
# Usage: python3 mkp443.py <d2/new> <d2/be> <shared backend tree>   (after the other mk scripts)
import os
import sys

NEW, BE, BT = sys.argv[1], sys.argv[2], sys.argv[3]


def load(p):
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


# backend header, into the kit
hs, hc = load(os.path.join(BT, 'include/bc5/direct.hpp'))
assert '(tag p443k)' not in hs
hs = rep(hs, "inline constexpr int kComputeRings = 4;\n",
         "inline constexpr int kComputeRings = 8;      // exp 0439 (tag p443k, from exp 0443): 8 indices with the pinned module\n"
         "inline constexpr int kStockComputeRings = 4; // the stock module's four (experiment 0127); a caller uses at most these unless p443_pinned()\n")
os.makedirs(os.path.join(BE, 'include/bc5'), exist_ok=True)
save(os.path.join(BE, 'include/bc5/direct.hpp'), hs, hc)

# backend direct.cpp
p = os.path.join(BE, 'src/direct.cpp')
ds, dc = load(p)
assert '(tag p443k)' not in ds
ds = rep(ds, "    static constexpr int kSlots = 128;\n",
         "    static constexpr int kSlots = 32 + 8 * 24; // exp 0439 (tag p443k, from exp 0443): 24 slots for each of 8 compute rings, as 4 x 24 before\n")
ds = rep(ds, "    int next_comp[kComputeRings] = {pool_first(0), pool_first(1), pool_first(2), pool_first(3)};\n",
         "    int next_comp[kComputeRings] = {pool_first(0), pool_first(1), pool_first(2), pool_first(3),\n"
         "                                    pool_first(4), pool_first(5), pool_first(6), pool_first(7)}; // exp 0439 (tag p443k)\n")
save(p, ds, dc)

# host
p = os.path.join(NEW, 'bc5LleAgc.cpp')
s, c = load(p)
assert '(tag p443k)' not in s
P443 = r'''// exp 0439 (tag p443k, from exp 0443's p443): BC5_0443_PIN=1 (std::getenv: lean too; default off) uses the patched
// amdgpu's pinned compute rings, only if /sys/module/amdgpu/parameters/compute_pin reads 1 (the box booted exp 0443's
// module). Then a libdrm compute index is one fixed hardware queue, 7 at normal priority (0443 README 8.9). On a stock module
// the switch changes nothing (the host form stays). Code that would keep a cross-queue wait on the GPU asks this first.
static bool p443_pinned() {
	static const bool v = [] {
		const char* e  = std::getenv("BC5_0443_PIN");
		const bool  on = e != nullptr && e[0] != 0 && std::strcmp(e, "0") != 0;
		if (!on) return false;
		char  b[8] = {};
		FILE* f    = std::fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
		if (f != nullptr) {
			if (std::fgets(b, sizeof b, f) == nullptr) b[0] = 0;
			std::fclose(f);
		}
		const bool pinned = b[0] == '1';
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0443 (tag p443): BC5_0443_PIN=1, amdgpu compute_pin %s: %s\n", f != nullptr ? "read" : "absent",
		             pinned ? "7 pinned compute rings" : "stock module, pinning OFF (the host form stays)");
#endif
		return pinned;
	}();
	return v;
}
// 11-26 (after priv66's stock title start: a compute ring timeout with BC5_0439_XQ_GFX/XQ_ACB set): four XQ paths ran
// without asking p443_pinned(): the backend's piece rule (direct.cpp reads the two words itself and keeps a piece's memory
// waits on the GPU), the host's d-path switch-off, xq_gate(), and the arm-c hold. On a stock module both words are taken
// out of the environment at start-up, before the backend or the host reads them, so every XQ path is inert there.
[[maybe_unused]] static const bool g_p443_xq_scrub = [] {
	if (p443_pinned()) return true;
	const bool g = std::getenv("BC5_0439_XQ_GFX") != nullptr, a = std::getenv("BC5_0439_XQ_ACB") != nullptr;
	if (g || a) {
		unsetenv("BC5_0439_XQ_GFX");
		unsetenv("BC5_0439_XQ_ACB");
		std::fprintf(stderr, "[bc5] exp 0439 (tag p443k): not pinned: BC5_0439_XQ_GFX/XQ_ACB taken out (GPU-side waits only on pinned rings)\n");
	}
	return true;
}();
'''
s = rep(s, "static bool xq_keeps(const char* kind, uint64_t label, int ring) {\n", P443 + "static bool xq_keeps(const char* kind, uint64_t label, int ring) {\n")
s = rep(s, "\tif (!((dcb && xq_gfx_on()) || (acb && xq_acb_on()))) return false;\n",
        "\tif (!p443_pinned()) return false; // exp 0439 (tag p443k): a cross-queue wait stays on the GPU only on pinned rings\n"
        "\tif (!((dcb && xq_gfx_on()) || (acb && xq_acb_on()))) return false;\n")
s = rep(s, "\t\tif (n > bc5::direct::kComputeRings) n = bc5::direct::kComputeRings;\n",
        "\t\tif (n > 0 && p443_pinned()) n = 7; // exp 0439 (tag p443k): the 7 pinned rings\n"
        "\t\tif (n > bc5::direct::kStockComputeRings && !p443_pinned()) n = bc5::direct::kStockComputeRings; // the stock four (a fifth index is EINVAL)\n")
# the watchdog v2 guards GPU-side waits: it starts only when they can exist (pinned rings) or for xq439's own proof arm;
# on the stock driver it stays off whatever the XQ words say (11-26: a stock title start with XQ_GFX/XQ_ACB set was
# stopped by it, exit 89, 63 waits "released" that the host form had never left on the GPU)
s = rep(s, "static void xq_watchdog_start() {\n\tstatic std::once_flag once;\n",
        "static void xq_watchdog_start() {\n\tif (!p443_pinned() && !xq_proof_on()) return; // exp 0439 (tag p443k): no GPU-side waits on the stock driver\n\tstatic std::once_flag once;\n")
save(p, s, c)
print('mkp443: patched', os.path.join(BE, 'include/bc5/direct.hpp'), os.path.join(BE, 'src/direct.cpp'), p)
