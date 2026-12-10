// exp 0452 (tag wl452): ADR 0017 way 1. A dma-buf of its own over the guest memory file that backs
// [va, va + size): a udmabuf over the same memfd pages the GPU already reads and writes (the direct
// memfd for direct memory, the private memfd for private memory), so the compositor gets the title's
// display buffer itself, with no new memory and no copy. Inserted after direct_views(); called from
// videoOut.cpp (src/bc5/wl_present.hpp) once per display buffer, at its first flip.
// Returns the fd (the caller closes it) and the image's offset in the dma-buf, or -1.
extern "C" int bc5_wl452_dmabuf(uint64_t va, uint64_t size, uint32_t* offset_in_buf) {
	if (size == 0 || offset_in_buf == nullptr) return -1;
	for (int k = 0; k < 2; k++) {
		const DState& S  = g_d[k];
		const int     fd = dstate_fd(S);
		if (fd < 0) continue;
		const auto views_p = direct_views(S);
		for (const DView& v: views_p->v) {
			if (va < v.va || va + size > v.va + v.size) continue;
			const uint64_t file_off = v.off + (va - v.va);
			const uint64_t lo       = file_off & ~0xfffull;
			const uint64_t hi       = (file_off + size + 0xfffull) & ~0xfffull;
			if (hi - lo > kDMaxBo) {
				journal("wl452: display range 0x%" PRIx64 "+0x%" PRIx64 " exceeds one udmabuf (%" PRIu64 " MiB)\n", va, size, kDMaxBo >> 20u);
				return -1;
			}
			const int ud = ::open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
			if (ud < 0) return -1;
			udmabuf_create c {};
			c.memfd  = static_cast<uint32_t>(fd);
			c.flags  = UDMABUF_FLAGS_CLOEXEC;
			c.offset = lo;
			c.size   = hi - lo;
			const int buf = ioctl(ud, UDMABUF_CREATE, &c);
			const int err = errno;
			::close(ud);
			if (buf < 0) {
				journal("wl452: UDMABUF_CREATE %s 0x%" PRIx64 "+0x%" PRIx64 " for 0x%" PRIx64 ": %s\n", S.label, lo, hi - lo, va, std::strerror(err));
				return -1;
			}
			*offset_in_buf = static_cast<uint32_t>(file_off - lo);
			journal("wl452: display buffer 0x%" PRIx64 "+0x%" PRIx64 " is %s memfd 0x%" PRIx64 " (view %s): dma-buf over 0x%" PRIx64 "+0x%" PRIx64 ", offset 0x%x\n", va, size,
			        S.label, file_off, v.name.c_str(), lo, hi - lo, *offset_in_buf);
			return buf;
		}
	}
	journal("wl452: display buffer 0x%" PRIx64 "+0x%" PRIx64 " lies in no view of a guest memory file\n", va, size);
	return -1;
}
