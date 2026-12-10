#!/usr/bin/env python3
# BC5 exp 0451 (tag dd451, u67): a copy of exp 0452's src/apply_wl452.py (branch exp/0452, commit fdc54a98) with one change:
# the tree of exp 0451 (bake 0453 + u66's scripts) has a fifth pending-count site, fr451's Bc5WaitRoom (mkvo451b.py),
# which also counts the committed flips (m_wl_inflight); and wc452's WaitCopied anchor ends at exp 0451's wc451 block
# (mkwc451v.py) instead of the `while`. Everything else is exp 0452's, word for word.
# BC5 exp 0452 (tag wl452): applies ADR 0017 way 1 to a KytyPlus tree carrying BC5's patches.
#   python3 apply_wl452.py TREE
# Copies src/bc5/wl_present.hpp, inserts bc5_wl452_dmabuf into src/libs/bc5LleAgc.cpp, wires
# src/graphics/presentation/videoOut.cpp behind KYTY_BC5_WL_PRESENT (default off) and adds the link
# option KYTY_BC5_WL_LIBS to src/CMakeLists.txt. Every edit must match exactly once, or nothing is
# written (the tree is left as it was). A CRLF file (a Windows checkout) is edited as LF and written back as CRLF.
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = sys.argv[1]
TAG = "exp 0452 (tag wl452)"
TAGL = "exp 0452 (tag wl452l)"  # the latch rule, KYTY_BC5_WL_LATCH (wl_present.hpp)


CRLF = {}
CR, LF = chr(13), chr(10)


def rd(p):
    with open(os.path.join(TREE, p), "rb") as f:
        t = f.read().decode("utf-8")
    CRLF[p] = CR + LF in t
    return t.replace(CR + LF, LF)


out = {}


def once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        sys.exit(f"REFUSED: {what}: {n} matches")
    return text.replace(old, new)


# ---- videoOut.cpp ----
v = rd("src/graphics/presentation/videoOut.cpp")
if "wl452" in v:
    sys.exit("REFUSED: videoOut.cpp already carries wl452")
_m = re.search(r'#include "bc5/env_rule\.hpp"[^\n]*\n', v)
if not _m or v.count('#include "bc5/env_rule.hpp"') != 1:
    sys.exit("REFUSED: include anchor")
v = v[:_m.end()] + '#include "bc5/wl_present.hpp" // ' + TAG + ': ADR 0017 way 1\n' + v[_m.end():]
v = once(v,
         "\t\tGraphics::Presenter::Frame* frame;\n\t};",
         "\t\tGraphics::Presenter::Frame* frame;\n\t\tint                         wl_buf = -1; // " + TAG + ": the wl_buffer of a direct-display flip\n\t};",
         "Request.wl_buf")
v = once(v,
         "\tvoid WaitCopied(VideoOutConfig& cfg, int index);\n",
         "\tvoid WaitCopied(VideoOutConfig& cfg, int index);\n"
         "\t// " + TAG + ": a direct-display flip is done when the compositor reports it (`presented`)\n"
         "\tvoid Wl452Done(uint64_t request_id, int64_t presented_ns);\n",
         "FlipQueue::Wl452Done decl")
# the sentinel frame of a direct-display flip: never prepared, never presented or discarded by Vulkan
v = once(v, "class FlipQueue {\n",
         "// " + TAG + ": the frame pointer of a flip that the compositor shows from the guest's own buffer.\n"
         "static Graphics::Presenter::Frame* const kWl452Frame = reinterpret_cast<Graphics::Presenter::Frame*>(alignof(std::max_align_t));\n"
         "static void Bc5Wl452DoneThunk(uint64_t flip_id, int64_t presented_ns, bool shown);\n\n"
         "class FlipQueue {\n", "sentinel")
n_disc = 0
def disc(m):
    global n_disc
    n_disc += 1
    x = m.group(1)
    return f"if ({x} != kWl452Frame) m_presenter.Discard(*{x})"
v = re.sub(r"m_presenter\.Discard\(\*([A-Za-z_][A-Za-z_0-9.]*)\)", disc, v)
if n_disc < 3:
    sys.exit(f"REFUSED: Discard sites: {n_disc}")
# the present thread: every Vulkan present takes the subsurface off first
v, n_pres = re.subn(r"(\n\t+)(m_presenter\.Present\((?:\*frame, true|blank)\);)", r"\1wl452::hide();\1\2", v)
if n_pres != 4:
    sys.exit(f"REFUSED: present-thread Present sites: {n_pres}")
# the present thread's sleep: to the display's grid while the compositor shows our buffers
v = once(v,
         "\t\tif (total_wait > 0) {\n",
         "\t\tif (const int64_t wl_wake = wl452::next_wake_ns(Bc5Wl452NowNs()); wl_wake != 0) { // " + TAG + "\n"
         "\t\t\tconst int64_t d = wl_wake - Bc5Wl452NowNs();\n"
         "\t\t\tif (d > 0) Common::Thread::SleepMicro(static_cast<uint32_t>(std::max<int64_t>(d / 1000, 1)));\n"
         "\t\t\ttotal_wait = 0;\n"
         "\t\t} else if (total_wait > 0) {\n",
         "present thread sleep")
v = once(v, "void VideoOutDriver::Impl::PresentThread(std::stop_token token) {\n",
         "static int64_t Bc5Wl452NowNs() { // " + TAG + ": CLOCK_MONOTONIC, the presenter's and `presented`'s clock\n"
         "\tstruct timespec ts {};\n\tclock_gettime(CLOCK_MONOTONIC, &ts);\n"
         "\treturn static_cast<int64_t>(ts.tv_sec) * 1000000000 + ts.tv_nsec;\n}\n\n"
         "void VideoOutDriver::Impl::PresentThread(std::stop_token token) {\n", "now helper")
# Prepare: capture the group's raw pixel format
v = once(v,
         "\tGraphics::ImageInfo source_info;\n\tuint32_t            width   = 0;\n",
         "\tGraphics::ImageInfo source_info;\n\tuint64_t            wl452_format = 0; // " + TAG + "\n\tuint32_t            width   = 0;\n",
         "Prepare decl")
v = once(v,
         "\t\t\t\tsource_info = cfg->groups[surface.group_index].ImageInfo(surface);\n",
         "\t\t\t\tsource_info = cfg->groups[surface.group_index].ImageInfo(surface);\n"
         "\t\t\t\twl452_format = cfg->groups[surface.group_index].attribute.pixel_format; // " + TAG + "\n",
         "Prepare format")
v = once(v,
         "\t\tframe = &m_presenter.PrepareFrame(buffer, source_info);\n",
         "\t\t// " + TAG + ": a plain surface whose wl_buffer the compositor took is shown as it is, with no copy\n"
         "\t\tif (wl452::usable() && source_info.data.Valid() &&\n"
         "\t\t    source_info.metadata.compression == Graphics::VideoOutCompression::Uncompressed) {\n"
         "\t\t\twl452_buf = wl452::buffer({source_info.data.address, source_info.data.size, source_info.extent.width, source_info.extent.height,\n"
         "\t\t\t                           static_cast<uint32_t>(source_info.pitch * source_info.bytes_per_block), wl452_format});\n"
         "\t\t}\n"
         "\t\tif (wl452_buf >= 0) {\n"
         "\t\t\tframe = kWl452Frame;\n"
         "\t\t} else {\n"
         "\t\t\tif (wl452::usable()) wl452::count_fallback();\n"
         "\t\t\tframe = &m_presenter.PrepareFrame(buffer, source_info);\n"
         "\t\t}\n",
         "Prepare frame")
v = once(v,
         "\tGraphics::Presenter::Frame* frame = nullptr;\n\tif (special) {\n",
         "\tGraphics::Presenter::Frame* frame = nullptr;\n\tint                         wl452_buf = -1; // " + TAG + "\n\tif (special) {\n",
         "Prepare buf var")
v = once(v, "\tprepared->frame = frame;\n",
         "\tprepared->frame = frame;\n\tprepared->wl_buf = wl452_buf; // " + TAG + "\n", "Prepare store")
# Flip: commit instead of the Vulkan present; the flip completes at `presented`
v = once(v,
         "\n\tm_presenter.Present(*r.frame);\n",
         "\n\tif (r.frame == kWl452Frame) { // " + TAG + "\n"
         "\t\tr.cfg->mutex.Unlock(); // the commit waits for its window: the guest's status calls must not wait with it\n"
         "\t\tconst bool committed = wl452::commit(r.wl_buf, r.id);\n"
         "\t\tif (committed) {\n"
         "\t\t\tCommon::LockGuard queue_lock(m_mutex);\n"
         "\t\t\t// " + TAGL + ": with the latch rule the committed flip leaves the front (still pending), so the\n"
         "\t\t\t// next one is committed at the next window; without it the front stays Presenting until Wl452Done\n"
         "\t\t\tif (wl452::latch() && !m_requests.empty() && m_requests.front().id == r.id) {\n"
         "\t\t\t\tm_wl_inflight.splice(m_wl_inflight.end(), m_requests, m_requests.begin());\n"
         "\t\t\t}\n"
         "\t\t\tm_processing = false;\n"
         "\t\t\tm_done_cond_var.SignalAll();\n"
         "\t\t\treturn true;\n"
         "\t\t}\n"
         "\t\t// the presenter is gone (it said why): this flip completes now, unshown\n"
         "\t\tr.cfg->mutex.Lock();\n"
         "\t} else {\n"
         "\t\twl452::hide();\n"
         "\t\tm_presenter.Present(*r.frame);\n"
         "\t}\n",
         "Flip present")
# Cancel waits for a direct-display flip still on screen-bound
v = once(v,
         "\twhile (m_processing && !m_requests.empty() && m_requests.front().cfg == &cfg) {\n",
         "\twhile (((m_processing || (!m_requests.empty() && m_requests.front().state == RequestState::Presenting)) && // " + TAG + "\n"
         "\t        !m_requests.empty() && m_requests.front().cfg == &cfg) ||\n"
         "\t       std::any_of(m_wl_inflight.begin(), m_wl_inflight.end(), [&cfg](const auto& q) { return q.cfg == &cfg; })) { // " + TAGL + "\n",
         "Cancel wait")
# wl452l: the committed flips that wait for their latch, still pending for the guest
v = once(v, "\tstd::list<Request>   m_cancelled_requests;\n",
         "\tstd::list<Request>   m_cancelled_requests;\n"
         "\tstd::list<Request>   m_wl_inflight; // " + TAGL + ": committed direct-display flips waiting for their latch, in order\n",
         "m_wl_inflight decl")
v = once(v,
         "\t\tif (m_requests.empty()) {\n\t\t\tEXIT(\"video-out queue is saturated by CPU flips queued behind the current EOP\\n\");\n",
         "\t\tif (m_requests.empty() && m_wl_inflight.empty()) { // " + TAGL + ": committed flips free their slots at their latch\n"
         "\t\t\tEXIT(\"video-out queue is saturated by CPU flips queued behind the current EOP\\n\");\n",
         "WaitForSubmitSlot saturation")
_sum = "m_requests.size() + m_cpu_requests.size()"
if v.count(_sum) != 5:  # Reserve, its flipPendingNum, WaitForSubmitSlot, exp 0451's Bc5WaitRoom (fr451), Flip's flipPendingNum (Wl452Done's below)
    sys.exit(f"REFUSED: pending-count sites: {v.count(_sum)}")
v = v.replace(_sum, _sum + " + m_wl_inflight.size()")
v = once(v,
         "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches);\n\t};\n\twhile (has_request()) {\n",
         "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_wl_inflight.begin(), m_wl_inflight.end(), matches); // " + TAGL + "\n\t};\n\twhile (has_request()) {\n",
         "Wait inflight")
# Wl452Done, after Flip
WL_DONE = r'''
// exp 0452 (tag wl452): ADR 0017 decision 5. The compositor showed (or discarded) a direct-display
// flip: it is done for the guest now, and its flip event carries the `presented` time in the guest's
// time base (the process time and its counter, moved back by the event's age).
void FlipQueue::Wl452Done(uint64_t request_id, int64_t presented_ns) {
	// the flip: the queue's front, Presenting; or, with the latch rule (tag wl452l), the oldest committed one
	auto owner = [this, request_id]() -> std::list<Request>* {
		if (!m_requests.empty() && m_requests.front().id == request_id && m_requests.front().state == RequestState::Presenting) return &m_requests;
		if (!m_wl_inflight.empty() && m_wl_inflight.front().id == request_id) return &m_wl_inflight;
		return nullptr;
	};
	VideoOutConfig* cfg = nullptr;
	{
		Common::LockGuard lock(m_mutex);
		const auto* q = owner();
		if (q == nullptr) {
			return;
		}
		cfg = q->front().cfg;
	}
	cfg->mutex.Lock();
	m_mutex.Lock();
	auto* q = owner();
	if (q == nullptr) {
		m_mutex.Unlock();
		cfg->mutex.Unlock();
		return;
	}
	const auto r = q->front();
	q->pop_front();
	const int64_t  age_ns = std::max<int64_t>(0, Bc5Wl452NowNs() - presented_ns);
	const uint64_t freq   = LibKernel::KernelGetProcessTimeCounterFrequency();
	const uint64_t pt     = LibKernel::KernelGetProcessTime();
	const uint64_t ptc    = LibKernel::KernelGetProcessTimeCounter();
	const uint64_t back_c = static_cast<uint64_t>(static_cast<long double>(age_ns) * static_cast<long double>(freq) / 1e9L);
	r.cfg->flip_status.count++;
	g_bc5_osd_flips.fetch_add(1, std::memory_order_relaxed); // BC5: the on-screen counter
	r.cfg->flip_status.processTime              = pt - std::min<uint64_t>(pt, static_cast<uint64_t>(age_ns / 1000));
	r.cfg->flip_status.processTimeCounter       = ptc - std::min(ptc, back_c);
	r.cfg->flip_status.submitProcessTimeCounter = r.submit_ptc;
	r.cfg->flip_status.flipArg                  = r.flip_arg;
	r.cfg->flip_status.currentBuffer            = r.index;
	r.cfg->flip_status.flipPendingNum = static_cast<int>(m_requests.size() + m_cpu_requests.size() + m_wl_inflight.size());
	if (r.source == FlipRequestSource::GpuEop && r.cfg->flip_status.gcQueueNum > 0) {
		r.cfg->flip_status.gcQueueNum--;
	}
	TriggerVideoOutEvents(*r.cfg, VideoOutEventKind::Flip, reinterpret_cast<void*>(r.flip_arg));
	m_done_cond_var.SignalAll();
	m_submit_slot_cond_var.Signal();
	m_mutex.Unlock();
	cfg->mutex.Unlock();
}

static void Bc5Wl452DoneThunk(uint64_t flip_id, int64_t presented_ns, bool /*shown*/) {
	if (g_video_out_driver == nullptr) return;
	DriverState().GetFlipQueue().Wl452Done(flip_id, presented_ns);
}

void FlipQueue::GetFlipStatus('''
v = once(v, "\nvoid FlipQueue::GetFlipStatus(", WL_DONE, "Wl452Done def")
v = once(v,
         "\tg_video_out_driver = std::make_unique<VideoOutDriver>(width, height, presenter);\n",
         "\tg_video_out_driver = std::make_unique<VideoOutDriver>(width, height, presenter);\n"
         "\twl452::set_done(&Bc5Wl452DoneThunk); // " + TAG + "\n",
         "set_done")
v = once(v, "void VideoOutShutdown() {\n",
         "void VideoOutShutdown() {\n\twl452::set_done(nullptr); // " + TAG + "\n", "unset_done")

# ---- wc452: the copied rule (KYTY_BC5_WL_WAITCOPY, wl_present.hpp): a direct-display flip's buffer is held from its
# Prepare until the hardware can no longer read it; WaitCopied (bc5-flipdone's label clear) waits for that ----
TAGC = "exp 0452 (tag wc452)"
v = once(v,
         "static void Bc5Wl452DoneThunk(uint64_t flip_id, int64_t presented_ns, bool shown);\n",
         "static void Bc5Wl452DoneThunk(uint64_t flip_id, int64_t presented_ns, bool shown);\n"
         "static void Bc5Wc452CopiedThunk(uint64_t flip_id); // " + TAGC + "\n",
         "wc452 thunk decl")
v = once(v,
         "\tvoid Wl452Done(uint64_t request_id, int64_t presented_ns);\n",
         "\tvoid Wl452Done(uint64_t request_id, int64_t presented_ns);\n"
         "\t// " + TAGC + ": the hardware can no longer read that direct-display flip's guest buffer\n"
         "\tvoid Wc452Copied(uint64_t request_id);\n",
         "wc452 decl")
v = once(v,
         "\tstd::list<Request>   m_wl_inflight;",
         "\tstruct WlHeld {\n\t\tVideoOutConfig* cfg;\n\t\tint             index;\n\t\tuint64_t        id;\n\t};\n"
         "\tstd::list<WlHeld>    m_wl_held; // " + TAGC + ": direct-display flips whose guest buffer may still be read\n"
         "\tstd::list<Request>   m_wl_inflight;",
         "wc452 member")
v = once(v,
         "\tprepared->wl_buf = wl452_buf; // " + TAG + "\n",
         "\tprepared->wl_buf = wl452_buf; // " + TAG + "\n"
         "\tif (frame == kWl452Frame && wl452::waitcopy() && // " + TAGC + ": a flip that will be committed (not a cancelled one)\n"
         "\t    std::any_of(m_requests.begin(), m_requests.end(), [request_id](const auto& q) { return q.id == request_id; })) {\n"
         "\t\tm_wl_held.push_back({prepared->cfg, prepared->index, request_id});\n"
         "\t}\n",
         "wc452 hold at Prepare")
v = once(v,
         "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches);\n\t};\n#ifndef BC5_LEAN // exp 0451 (tag wc451)\n",
         "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches) ||\n"
         "\t\t       std::any_of(m_wl_held.begin(), m_wl_held.end(), [&cfg, index](const auto& h) { return h.cfg == &cfg && h.index == index; }); // " + TAGC + "\n"
         "\t};\n#ifndef BC5_LEAN // exp 0451 (tag wc451)\n",
         "wc452 WaitCopied")
v = once(v,
         "\t\t\t\tauto cancelled = it++;\n",
         "\t\t\t\tm_wl_held.remove_if([id = it->id](const auto& h) { return h.id == id; }); // " + TAGC + ": never committed\n"
         "\t\t\t\tauto cancelled = it++;\n",
         "wc452 Cancel splice")
v = once(v,
         "\t\t\tif (it->frame != nullptr) {\n\t\t\t\tframes.push_back(it->frame);\n\t\t\t}\n\t\t\tit = queue->erase(it);\n",
         "\t\t\tif (it->frame != nullptr) {\n\t\t\t\tframes.push_back(it->frame);\n\t\t\t}\n"
         "\t\t\tm_wl_held.remove_if([id = it->id](const auto& h) { return h.id == id; }); // " + TAGC + ": never committed\n"
         "\t\t\tit = queue->erase(it);\n",
         "wc452 Cancel erase")
v = once(v,
         "\t\t// the presenter is gone (it said why): this flip completes now, unshown\n",
         "\t\t// the presenter is gone (it said why): this flip completes now, unshown\n"
         "\t\tWc452Copied(r.id); // " + TAGC + ": nothing reads its buffer\n",
         "wc452 failed commit")
v = once(v, "\nvoid FlipQueue::GetFlipStatus(", r'''
// exp 0452 (tag wc452): the hardware can no longer read the guest buffer of this direct-display flip (the
// compositor released it, or option C's SDMA copy ended): WaitCopied may let the guest render into it again.
void FlipQueue::Wc452Copied(uint64_t request_id) {
	Common::LockGuard lock(m_mutex);
	m_wl_held.remove_if([request_id](const auto& h) { return h.id == request_id; });
	m_done_cond_var.SignalAll();
}

static void Bc5Wc452CopiedThunk(uint64_t flip_id) {
	if (g_video_out_driver == nullptr) return;
	DriverState().GetFlipQueue().Wc452Copied(flip_id);
}

void FlipQueue::GetFlipStatus(''', "wc452 def")
v = once(v, "\twl452::set_done(&Bc5Wl452DoneThunk); // " + TAG + "\n",
         "\twl452::set_done(&Bc5Wl452DoneThunk); // " + TAG + "\n\twl452::set_copied(&Bc5Wc452CopiedThunk); // " + TAGC + "\n",
         "wc452 set")
v = once(v, "\twl452::set_done(nullptr); // " + TAG + "\n",
         "\twl452::set_done(nullptr); // " + TAG + "\n\twl452::set_copied(nullptr); // " + TAGC + "\n",
         "wc452 unset")
# ---- fm452 (normal only): the flip mode the title asks for (it was validated and dropped), counted per mode with the
# flip rate, every 600 flips; settles whether way 1's 2-refresh pacing is the console's answer (2026-12-07) ----
v = once(v,
         "\tif (!IsValidFlipMode(flip_mode)) {\n\t\treturn VIDEO_OUT_ERROR_INVALID_VALUE;\n\t}\n",
         "\tif (!IsValidFlipMode(flip_mode)) {\n\t\treturn VIDEO_OUT_ERROR_INVALID_VALUE;\n\t}\n"
         "#ifndef BC5_LEAN\n"
         "\t{ // exp 0452 (tag fm452): the requested flip modes (1 vsync .. 4 vsync multi) and the flip rate\n"
         "\t\tstatic std::atomic<uint64_t> n_mode[5] {}, n_all {0};\n"
         "\t\tn_mode[flip_mode]++;\n"
         "\t\tif (const uint64_t n = ++n_all; n == 1 || n % 600 == 0) {\n"
         "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0452 (tag fm452): %llu flips asked: mode 1 (vsync) %llu, 2 %llu, 3 %llu, 4 (vsync multi) %llu; flip rate %d\\n\",\n"
         "\t\t\t             static_cast<unsigned long long>(n), static_cast<unsigned long long>(n_mode[1].load()), static_cast<unsigned long long>(n_mode[2].load()),\n"
         "\t\t\t             static_cast<unsigned long long>(n_mode[3].load()), static_cast<unsigned long long>(n_mode[4].load()), video_out->flip_rate);\n"
         "\t\t}\n"
         "\t}\n"
         "#endif\n",
         "fm452 flip modes")
out["src/graphics/presentation/videoOut.cpp"] = v

# ---- bc5LleAgc.cpp ----
a = rd("src/libs/bc5LleAgc.cpp")
if "bc5_wl452_dmabuf" in a:
    sys.exit("REFUSED: bc5LleAgc.cpp already carries wl452")
with open(os.path.join(HERE, "bc5LleAgc-wl452.inc"), "rb") as f:
    inc = f.read().decode("utf-8")
m = re.search(r"\nstatic std::shared_ptr<const DViews> direct_views\(const DState& S\) \{\n.*?\n\}\n", a, re.S)
if not m:
    sys.exit("REFUSED: direct_views() not found")
a = a[:m.end()] + inc + a[m.end():]
a = a.replace("#include <", "#include <linux/udmabuf.h> // " + TAG + LF + "#include <sys/ioctl.h> // " + TAG + LF + "#include <", 1)
out["src/libs/bc5LleAgc.cpp"] = a

# ---- src/CMakeLists.txt ----
c = rd("src/CMakeLists.txt")
if "KYTY_BC5_WL_LIBS" in c:
    sys.exit("REFUSED: CMakeLists.txt already carries wl452")
c = once(c, "# Build the generated FSR shader headers before any kyty_emulator source compiles\n",
         "# BC5 " + TAG + ": ADR 0017 way 1, the presenter (backend bc5_display_wl) and libwayland-client.\n"
         "# Empty: not built in, and the switch KYTY_BC5_WL_PRESENT does nothing.\n"
         "set(KYTY_BC5_WL_LIBS \"\" CACHE STRING \"BC5 exp 0452: libbc5_display_wl.a;libwayland-client.so.0\")\n"
         "if(KYTY_BC5_WL_LIBS)\n"
         "\ttarget_link_libraries(kyty_emulator ${KYTY_BC5_WL_LIBS})\n"
         "\ttarget_compile_definitions(kyty_emulator PRIVATE BC5_WL_PRESENT_BUILD=1)\n"
         "\tmessage(STATUS \"BC5 direct display (exp 0452): built in (${KYTY_BC5_WL_LIBS})\")\n"
         "endif()\n"
         "# Build the generated FSR shader headers before any kyty_emulator source compiles\n",
         "cmake")
out["src/CMakeLists.txt"] = c

for p, t in out.items():
    if CRLF[p]:
        t = t.replace(LF, CR + LF)
    with open(os.path.join(TREE, p), "wb") as f:
        f.write(t.encode("utf-8"))
shutil.copyfile(os.path.join(HERE, "bc5", "wl_present.hpp"), os.path.join(TREE, "src/bc5/wl_present.hpp"))
print(f"applied: {len(out)} files edited, Discard sites {n_disc}, present-thread sites {n_pres}, wl_present.hpp copied")
