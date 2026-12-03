#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# BC5 exp 0443 section 33.58 (tag dpy443): the direct-display test build's edits, made on copies of the LIVE shared tree's
# files (KytyPlus f266548 + series 0001-0003; bc5LleAgc.cpp b479b513, videoOut.cpp 11f5e977) and the backend export
# (direct.cpp d2c84495, direct.hpp 77523d93). One switch, BC5_DIRECT_DISPLAY (read by the presenter's own objects,
# dpy0443_sink.cpp), default off; with it off every edited path does what it did: each new branch is behind
# bc5_dpy443_on() or behind a frame tag that only an on build ever makes.
# Anchored, minimal hunks (other sessions edit the same units in their own private builds; the top session orders the
# rebases): every anchor must be found exactly once, or the script stops and writes nothing.
#   python3 mk0443d.py <dir>      <dir> holds bc5LleAgc.cpp videoOut.cpp direct.cpp direct.hpp by their base names
import os
import sys

assert len(sys.argv) == 2, 'usage: mk0443d.py <dir>'
D = sys.argv[1]
TAG = '(tag dpy443)'
FILES, CRLF, EDITS = {}, {}, []


def load(name):
    if name not in FILES:
        raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
        CRLF[name] = '\r\n' in raw
        s = raw.replace('\r\n', '\n')
        assert TAG not in s, name + ': already patched'
        FILES[name] = s
    return FILES[name]


def edit(name, old, new, what):
    s = load(name)
    n = s.count(old)
    assert n == 1, '%s: %s: anchor found %d times: %r' % (name, what, n, old[:90])
    FILES[name] = s.replace(old, new)
    EDITS.append((name, what, old.count('\n'), new.count('\n')))


def after(name, anchor, text, what):
    edit(name, anchor, anchor + text, what)


def before(name, anchor, text, what):
    edit(name, anchor, text + anchor, what)


# ---------------------------------------------------------------- direct.hpp: the display buffers and two read-only calls
after('direct.hpp', '    void *code_area();\n', '''    // exp 0443 (tag dpy443): the direct-display test build's own VRAM buffers (bc5/display/dpy0443.hpp): n buffers of
    // `bytes` at kDisplayVa + k * kDisplayStride, each exported once as a dma-buf (fds[k], kept open by the device) and on
    // every submission's BO list. Once per device; false when not possible (nothing is left allocated then).
    static constexpr std::uint64_t kDisplayVa = 0x1100'0000'0000ull; // above the scratch slots (kScratchVa + slot << 32)
    static constexpr std::uint64_t kDisplayStride = 128ull << 20;
    static constexpr std::uint32_t kDisplayMax = 4;
    bool display_buffers(std::uint64_t bytes, std::uint32_t n, std::vector<int> &fds);
    // exp 0443 (tag dpy443): the job queued last on `ring` (0: none), and whether job seq on ring finished within
    // timeout_ns, without finishing it (its slot and result stay the completion queue's).
    std::uint64_t last_seq(int ring) const;
    bool fence_done(int ring, std::uint64_t seq, std::uint64_t timeout_ns) const;
''', 'hpp: display buffers, last_seq, fence_done')

# ---------------------------------------------------------------- direct.cpp
after('direct.cpp', '    ScratchBo code; // experiment 0137 (Device::code_area)\n',
      '    std::vector<ScratchBo> display; // exp 0443 (tag dpy443): Device::display_buffers\n'
      '    std::vector<int> display_fds;   // exp 0443 (tag dpy443): their dma-buf fds\n', 'cpp: Impl members')
after('direct.cpp', '    if (impl_->code.bo != nullptr) bos.push_back(impl_->code.bo);           // experiment 0137\n',
      '    for (const ScratchBo &c : impl_->display) bos.push_back(c.bo);             // exp 0443 (tag dpy443)\n',
      'cpp: the display buffers on every BO list')
before('direct.cpp', 'bool Device::wait_idle(std::uint64_t timeout_ns) {\n', '''// exp 0443 (tag dpy443): see direct.hpp.
bool Device::display_buffers(std::uint64_t bytes, std::uint32_t n, std::vector<int> &fds) {
    std::lock_guard lock(impl_->mutex);
    if (!impl_->display.empty() || n == 0 || n > kDisplayMax || bytes == 0 || bytes > kDisplayStride) return false;
    const std::uint64_t size = (bytes + 65535u) & ~std::uint64_t{65535u};
    std::vector<ScratchBo> made;
    std::vector<int> made_fds;
    bool ok = true;
    for (std::uint32_t k = 0; k < n && ok; ++k) {
        ScratchBo c;
        amdgpu_bo_alloc_request req{};
        req.alloc_size = size;
        req.phys_alignment = 65536;
        req.preferred_heap = AMDGPU_GEM_DOMAIN_VRAM;
        if (amdgpu_bo_alloc(impl_->dev, &req, &c.bo) != 0) {
            ok = false;
            break;
        }
        const std::uint64_t va = kDisplayVa + k * kDisplayStride;
        if (amdgpu_bo_va_op_raw(impl_->dev, c.bo, 0, size, va, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE,
                                AMDGPU_VA_OP_MAP) != 0) {
            amdgpu_bo_free(c.bo);
            ok = false;
            break;
        }
        c.va = va;
        c.size = size;
        made.push_back(c);
        std::uint32_t fd = 0;
        if (amdgpu_bo_export(c.bo, amdgpu_bo_handle_type_dma_buf_fd, &fd) != 0) {
            ok = false;
            break;
        }
        made_fds.push_back(static_cast<int>(fd));
    }
    if (!ok) {
        for (int fd : made_fds) ::close(fd);
        for (ScratchBo &c : made) {
            amdgpu_bo_va_op_raw(impl_->dev, c.bo, 0, c.size, c.va, 0, AMDGPU_VA_OP_UNMAP);
            amdgpu_bo_free(c.bo);
        }
        std::fprintf(stderr, "bc5-direct: exp 0443 (tag dpy443): %u display buffers of %llu bytes in VRAM: FAILED\\n", n,
                     static_cast<unsigned long long>(size));
        return false;
    }
    impl_->display = std::move(made);
    impl_->display_fds = made_fds;
    impl_->list_gen++; // the BO lists must name them
    fds = std::move(made_fds);
    return true;
}

std::uint64_t Device::last_seq(int ring) const {
    if (ring == kGfxRing) return impl_->last_seq.load();
    return ring >= 0 && ring < kComputeRings ? impl_->last_seq_comp[ring].load() : 0;
}

bool Device::fence_done(int ring, std::uint64_t seq, std::uint64_t timeout_ns) const {
    if (seq == 0) return true;
    amdgpu_cs_fence fence = impl_->fence_of(ring, seq);
    std::uint32_t expired = 0;
    return amdgpu_cs_query_fence_status(&fence, timeout_ns, 0, &expired) == 0 && expired != 0;
}

''', 'cpp: display_buffers, last_seq, fence_done')

# ---------------------------------------------------------------- bc5LleAgc.cpp
A = 'bc5LleAgc.cpp'
# the filter's operand check passes BC5's own display buffers (the copy's target); off: the first test is false
before(A, 'static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n', '''// exp 0443 (tag dpy443): the direct-display test build (BC5_DIRECT_DISPLAY; bc5/display/dpy0443.hpp, the presenter's own
// objects). [kDisplayVa, + kDisplayMax * kDisplayStride) is BC5's own display buffers: an operand there is mapped.
extern "C" int bc5_dpy443_on(void);
static bool dpy443_va(uint64_t a, uint64_t bytes) {
	static const bool on = bc5_dpy443_on() != 0;
	constexpr uint64_t lo = bc5::direct::Device::kDisplayVa, hi = lo + bc5::direct::Device::kDisplayMax * bc5::direct::Device::kDisplayStride;
	return on && a >= lo && a + bytes <= hi;
}

''', 'agc: dpy443_va')
before(A, '\t\treturn covered_sorted(*maps_p, a, bytes);\n\t};\n',
       '\t\tif (dpy443_va(a, bytes)) return true; // exp 0443 (tag dpy443): the per-flip copy\'s target\n',
       'agc: the operand check')
# the copy itself, beside dc439's decompress (the same kind of host job on the GFX ring)
before(A, '#else\nstatic void dc439_flip(int) {}\n', '''// exp 0443 section 33.58 (tag dpy443): the per-flip copy of a video-out surface into BC5's own VRAM buffer, which the
// presenter shows (videoOut.cpp, Prepare, on the kyty-gpu thread). The surface's layout comes from the host's own helpers
// (BufferAttributeGroup::ImageInfo); the copy is a byte copy, so the presenter's buffer has the guest's tile mode.
// Ring order: the GFX ring, after the calling thread's chain; each compute ring's last job is a CS dependency (no CPU
// wait). The copy is not a title buffer and has no replay: the thread's replay marks are put back as they were (F938).
// Then the caller's thread waits for the copy's fence (outside every lock of the video-out port). Returns the buffer
// index, or a negative value: today's path for this flip.
extern "C" int         bc5_dpy443_setup(const int* fds, int n, uint32_t width, uint32_t height, uint32_t stride, uint32_t fourcc, uint64_t modifier);
extern "C" int         bc5_dpy443_acquire(int wait_us);
extern "C" void        bc5_dpy443_unuse(int buffer);
extern "C" std::size_t bc5_dpy443_copy_ib(uint64_t src, uint64_t dst, uint64_t bytes, uint32_t* out, std::size_t cap);
// GFX10 64K_R_X, pipe-XOR 4, no DCC: the render-target tile mode as KWin lists it (exp 0443 section 33.50). That this is the
// guest's render-target mode on this chip is TODO(verify): the smoke's two shots check it (a wrong one shows scrambled).
static constexpr uint64_t kDpy443Mod = 0x0200000000801b02ull;
static int dpy443_copy(uint64_t src, uint64_t bytes, uint32_t w, uint32_t h, uint32_t stride, uint32_t fourcc) {
	if (bc5_dpy443_on() == 0 || !g_dev || g_dev->wedged() || fourcc == 0 || bytes == 0) return -1;
	if (t_cq != 0) return -1; // a deferred flip on a completion thread: its own back-pressure would wait on itself
	if (!covered_sorted(*g_dev->sorted_mappings(), src, bytes)) return -2;
	static std::mutex mu;
	std::lock_guard   lk(mu);
	static int        state = 0; // 1 set up, -1 not possible (today's path for the run)
	static uint64_t   s_bytes = 0;
	static uint32_t   s_w = 0, s_h = 0, s_stride = 0, s_fourcc = 0;
	if (state == 0) {
		std::vector<int> fds;
		state = g_dev->display_buffers(bytes, 3, fds) && bc5_dpy443_setup(fds.data(), static_cast<int>(fds.size()), w, h, stride, fourcc, kDpy443Mod) == 0 ? 1 : -1;
		s_bytes = bytes, s_w = w, s_h = h, s_stride = stride, s_fourcc = fourcc;
		std::fprintf(stderr, "[bc5] exp 0443 (tag dpy443): direct display %s: %ux%u stride %u fourcc 0x%08x, %" PRIu64 " bytes a flip\\n", state == 1 ? "set up" : "NOT set up (today's path)", w, h,
		             stride, fourcc, bytes);
	}
	if (state != 1) return -3;
	if (bytes != s_bytes || w != s_w || h != s_h || stride != s_stride || fourcc != s_fourcc) { // one layout per run in this build
		static std::atomic<int> said {0};
		if (said++ < 4) std::fprintf(stderr, "[bc5] exp 0443 (tag dpy443): a flip of another layout (%ux%u stride %u fourcc 0x%08x): today's path for it\\n", w, h, stride, fourcc);
		return -4;
	}
	const int k = bc5_dpy443_acquire(20000);
	if (k < 0) return -5;
	static std::vector<uint32_t> ibs[bc5::direct::Device::kDisplayMax]; // kept until the buffer is used again
	const uint64_t               dst = bc5::direct::Device::kDisplayVa + static_cast<uint64_t>(k) * bc5::direct::Device::kDisplayStride;
	ibs[k].assign(static_cast<std::size_t>((bytes + (2ull << 20) - 1) / (2ull << 20)) * 7u, 0u);
	const std::size_t nd = bc5_dpy443_copy_ib(src, dst, bytes, ibs[k].data(), ibs[k].size());
	if (nd == 0) {
		bc5_dpy443_unuse(k);
		return -6;
	}
	chain_flush(5); // ADR 0010: what this thread's chain holds goes first (ring order)
	for (int r = 0; r < bc5::direct::kComputeRings; r++)
		if (const uint64_t q = g_dev->last_seq(r); q != 0) bc5::direct::Device::add_next_submit_dependency(r, q);
	auto marks = SoftCp::t_gpu_done; // F938: a host job outside a chain would leave an entry here
	submit_now(ibs[k].data(), static_cast<uint32_t>(nd), "dpy443", bc5::direct::kGfxRing, nullptr);
	SoftCp::t_gpu_done = std::move(marks);
	const uint64_t q = g_dev->last_seq(bc5::direct::kGfxRing); // this job, or a later GFX job: the ring runs in order
	if (!g_dev->fence_done(bc5::direct::kGfxRing, q, 1'000'000'000ull)) {
		bc5_dpy443_unuse(k);
		return -7;
	}
	return k;
}
''', 'agc: dpy443_copy')
after(A, 'extern "C" int  bc5_dc439_plain(uint64_t) { return 0; }\n#endif\n', '''
// exp 0443 (tag dpy443): the per-flip copy for the direct-display test build (videoOut.cpp, bc5/display/dpy0443.hpp).
#if defined(KYTY_BC5_DIRECT)
extern "C" int bc5_dpy443_copy(uint64_t data, uint64_t bytes, uint32_t w, uint32_t h, uint32_t stride, uint32_t fourcc) {
	return Libs::Bc5Gc::Direct::dpy443_copy(data, bytes, w, h, stride, fourcc);
}
#else
extern "C" int bc5_dpy443_copy(uint64_t, uint64_t, uint32_t, uint32_t, uint32_t, uint32_t) { return -1; }
#endif
''', 'agc: the C entry')

# ---------------------------------------------------------------- videoOut.cpp
V = 'videoOut.cpp'
after(V, 'extern "C" int  bc5_dc439_plain(uint64_t data); // exp 0439 (tag dc439)\n', '''// exp 0443 (tag dpy443): the direct-display test build (BC5_DIRECT_DISPLAY; bc5/display/dpy0443.hpp, bc5LleAgc.cpp). A
// request whose surface BC5's presenter shows carries one of these tags as its frame. They are never dereferenced
// (Graphics::Presenter::Frame is incomplete here); Bc5DpyBuffer() gives the buffer index, -1 for a real frame.
extern "C" int      bc5_dpy443_on(void);
extern "C" int      bc5_dpy443_copy(uint64_t data, uint64_t bytes, uint32_t w, uint32_t h, uint32_t stride, uint32_t fourcc);
extern "C" uint32_t bc5_dpy443_fourcc(uint64_t vo_pixel_format);
extern "C" void     bc5_dpy443_present(int buffer);
extern "C" void     bc5_dpy443_unuse(int buffer);
extern "C" int64_t  bc5_dpy443_tick_wait_ns(void);
static char         g_bc5_dpy_tags[4];
static Graphics::Presenter::Frame* Bc5DpyTag(int k) {
	return reinterpret_cast<Graphics::Presenter::Frame*>(&g_bc5_dpy_tags[k]);
}
static int Bc5DpyBuffer(const Graphics::Presenter::Frame* f) {
	const auto u = reinterpret_cast<uintptr_t>(f), t = reinterpret_cast<uintptr_t>(g_bc5_dpy_tags);
	return u >= t && u < t + sizeof(g_bc5_dpy_tags) ? static_cast<int>(u - t) : -1;
}
''', 'vo: the externs and the tags')
# the present thread: the tick on the display's grid, and no Vulkan presents of its own while the switch is on
edit(V, '''		const auto sleep_begin = Common::Timer::QueryPerformanceCounter();
		if (total_wait > 0) {''', '''		const auto sleep_begin = Common::Timer::QueryPerformanceCounter();
		const int64_t bc5_dpy_wait = bc5_dpy443_tick_wait_ns(); // exp 0443 (tag dpy443): the display's vblanks; -1: the software tick
		if (bc5_dpy_wait >= 0) {
			if (bc5_dpy_wait > 0) Common::Thread::SleepMicro(static_cast<uint32_t>((bc5_dpy_wait + 999) / 1000));
			total_wait = 0;
		} else if (total_wait > 0) {''', 'vo: the tick')
edit(V, '		if (m_presenter.IsGuestPaused()) {\n',
     '		if (bc5_dpy443_on() == 0 && m_presenter.IsGuestPaused()) { // exp 0443 (tag dpy443): no Vulkan present while on\n', 'vo: paused')
edit(V, '		if (!presented && m_presenter.NeedsImeRefresh()) {\n',
     '		if (!presented && bc5_dpy443_on() == 0 && m_presenter.NeedsImeRefresh()) { // exp 0443 (tag dpy443)\n', 'vo: ime')
edit(V, '		if (!presented && total_wait < 0) {\n',
     '		if (!presented && bc5_dpy443_on() == 0 && total_wait < 0) { // exp 0443 (tag dpy443)\n', 'vo: blank')
# a tag is never handed to the Vulkan presenter
edit(V, '''			if (request.frame != nullptr) {
				m_presenter.Discard(*request.frame);''', '''			if (request.frame != nullptr && Bc5DpyBuffer(request.frame) < 0) { // exp 0443 (tag dpy443)
				m_presenter.Discard(*request.frame);''', 'vo: dtor')
edit(V, '''			if (it->frame != nullptr) {
				frames.push_back(it->frame);
			}''', '''			if (it->frame != nullptr && Bc5DpyBuffer(it->frame) >= 0) { // exp 0443 (tag dpy443): back to the ring, unshown
				bc5_dpy443_unuse(Bc5DpyBuffer(it->frame));
			} else if (it->frame != nullptr) {
				frames.push_back(it->frame);
			}''', 'vo: cancel')
edit(V, '''	if (frame != nullptr) {
		m_presenter.Discard(*frame);
	}
}''', '''	if (frame != nullptr && Bc5DpyBuffer(frame) >= 0) { // exp 0443 (tag dpy443)
		bc5_dpy443_unuse(Bc5DpyBuffer(frame));
	} else if (frame != nullptr) {
		m_presenter.Discard(*frame);
	}
}''', 'vo: complete cancelled')
# Prepare: the surface's pixel format, then the copy in place of steps 1-5 (FLIP-HOOK-NOTES.md section 4)
edit(V, '''	bool                current = false;
	{
		Common::LockGuard lock(cfg->mutex);''', '''	bool                current = false;
	uint64_t            bc5_pf  = 0; // exp 0443 (tag dpy443): the surface's video-out pixel format
	{
		Common::LockGuard lock(cfg->mutex);''', 'vo: prepare pf var')
edit(V, '				source_info = cfg->groups[surface.group_index].ImageInfo(surface);\n',
     '				source_info = cfg->groups[surface.group_index].ImageInfo(surface);\n'
     '				bc5_pf      = cfg->groups[surface.group_index].attribute.pixel_format; // exp 0443 (tag dpy443)\n', 'vo: prepare pf')
edit(V, '''		const int64_t bc5_i1 = Bc5FlipNowNs();
		frame = &m_presenter.PrepareFrame(buffer, source_info);''', '''		// exp 0443 (tag dpy443): BC5's presenter shows the surface (section 33.58.3); a negative index: today's path
		int bc5_dpy = -1;
		if (bc5_direct && bc5_dpy443_on() != 0 && source_info.data.Valid() &&
		    source_info.metadata.compression == Graphics::VideoOutCompression::Uncompressed) {
			bc5_dpy = bc5_dpy443_copy(source_info.data.address, source_info.data.size, source_info.extent.width,
			                          source_info.extent.height, source_info.pitch * source_info.bytes_per_block,
			                          bc5_dpy443_fourcc(bc5_pf));
		}
		const int64_t bc5_i1 = Bc5FlipNowNs();
		frame = bc5_dpy >= 0 ? Bc5DpyTag(bc5_dpy) : &m_presenter.PrepareFrame(buffer, source_info);''', 'vo: prepare copy')
# Flip: the hand-off in place of the Vulkan present; the counters and the flip event follow as before
edit(V, '\tm_presenter.Present(*r.frame);\n', '''	if (const int bc5_dpy = Bc5DpyBuffer(r.frame); bc5_dpy >= 0) {
		bc5_dpy443_present(bc5_dpy); // exp 0443 (tag dpy443): queued to the presenter's thread; nothing waits under the port's mutex
	} else {
		m_presenter.Present(*r.frame);
	}
''', 'vo: flip')


# the bracket balance of each file's code must not move (a hunk that took half a block shows here)
def code_only(text):
    out, i, n = [], 0, len(text)
    while i < n:
        c, two = text[i], text[i:i + 2]
        if two == '//':
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif two == '/*':
            j = text.find('*/', i + 2)
            i = n if j < 0 else j + 2
        elif c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == chr(92) else 1
            i += 1
        elif c == "'" and not (i > 0 and (text[i - 1].isalnum() or text[i - 1] == '_')):
            i += 1
            while i < n and text[i] != "'":
                i += 2 if text[i] == chr(92) else 1
            i += 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)


for name, s in FILES.items():
    raw = code_only(open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape').replace('\r\n', '\n'))
    cur = code_only(s)
    for o, c in ('{}', '()', '[]'):
        assert raw.count(o) - raw.count(c) == cur.count(o) - cur.count(c), '%s: the %s%s balance moved' % (name, o, c)
for name, s in FILES.items():
    out = s.replace('\n', '\r\n') if CRLF[name] else s
    open(os.path.join(D, name), 'wb').write(out.encode('utf-8', 'surrogateescape'))
for name in sorted(FILES):
    print('mk0443d: %s: %d hunks, +%d lines' % (name, sum(1 for e in EDITS if e[0] == name),
                                                sum(e[3] - e[2] for e in EDITS if e[0] == name)))
print('mk0443d: %d hunks in %d files' % (len(EDITS), len(FILES)))
