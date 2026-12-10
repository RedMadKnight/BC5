# BC5 exp 0451 (tag pd451): u30's thread part, src/kernel/pthread.cpp after mkwi451p.py (the last of its chain). Normal.
# usage: python3 -I mkpd451p.py <src/kernel/pthread.cpp> <out>
# ls451 (mkls451.py) keeps each guest thread's sync call in flight. pd451 adds what the call it last returned from was:
# its kind and object, when it began and ended, and the last guest thread that signalled that object before the end
# (unlock, post, set, trigger; none seen means the wake came from outside the title's own calls: BC5, the kernel, a
# timeout). bc5_pd451_who(now, window, out, cap) writes every guest thread that woke from a call, or entered one, in
# the last `window` ns: the backend's bc5-ring asks it at each doorbell move of a guest queue (mkpd451h.py), so the
# writer of the doorbell is among them. Only with BC5_0451_LOAD_STALL=1 (ls451's own word), as ls451.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("\tstd::atomic<uint64_t> calls {0};\n",
    "\tstd::atomic<uint64_t> calls {0};\n"
    "\tstd::atomic<uint64_t> e_t {0}, e_addr {0}, e_t0 {0}, e_sig_t {0}; // exp 0451 (tag pd451): the call last returned from\n"
    "\tstd::atomic<uint32_t> e_kind {0xffffu}, e_sig_kind {0};\n"
    "\tstd::atomic<int>      e_sig_thr {-1};\n"
    "\tstd::atomic<uint64_t> b_t {0}, b_addr {0}, b_t0 {0}, b_sig_t {0}; // exp 0451 (tag pd451): the last call that blocked >= 50 us\n"
    "\tstd::atomic<uint32_t> b_kind {0xffffu}, b_sig_kind {0};\n"
    "\tstd::atomic<int>      b_sig_thr {-1};\n")
sub("""extern "C" void bc5_ls451_end() {
	if (t_ls451 != nullptr) {
		t_ls451->kind.store(0xffffu, std::memory_order_release);
	}
}
""", """extern "C" void bc5_ls451_end() {
	if (t_ls451 != nullptr) {
		Ls451Thr*      s = t_ls451; // exp 0451 (tag pd451): what the thread returns from, and who signalled it
		const uint32_t k = s->kind.load(std::memory_order_relaxed);
		const uint64_t a = s->addr.load(std::memory_order_relaxed);
		s->e_kind.store(k, std::memory_order_relaxed);
		s->e_addr.store(a, std::memory_order_relaxed);
		s->e_t0.store(s->t0.load(std::memory_order_relaxed), std::memory_order_relaxed);
		const Ls451Sig* g = (a != 0 && k != 0xffffu && !Ls451Signals(k)) ? Ls451Find(a) : nullptr;
		s->e_sig_thr.store(g != nullptr ? g->thr.load(std::memory_order_relaxed) : -1, std::memory_order_relaxed);
		s->e_sig_kind.store(g != nullptr ? g->kind.load(std::memory_order_relaxed) : 0u, std::memory_order_relaxed);
		s->e_sig_t.store(g != nullptr ? g->t.load(std::memory_order_relaxed) : 0u, std::memory_order_relaxed);
		const uint64_t et = Sy451Ns();
		s->e_t.store(et, std::memory_order_release);
		const uint64_t bt0 = s->t0.load(std::memory_order_relaxed);
		if (et >= bt0 + 50000u) {
			s->b_kind.store(k, std::memory_order_relaxed);
			s->b_addr.store(a, std::memory_order_relaxed);
			s->b_t0.store(bt0, std::memory_order_relaxed);
			s->b_sig_thr.store(s->e_sig_thr.load(std::memory_order_relaxed), std::memory_order_relaxed);
			s->b_sig_kind.store(s->e_sig_kind.load(std::memory_order_relaxed), std::memory_order_relaxed);
			s->b_sig_t.store(s->e_sig_t.load(std::memory_order_relaxed), std::memory_order_relaxed);
			s->b_t.store(et, std::memory_order_release);
		}
		t_ls451->kind.store(0xffffu, std::memory_order_release);
	}
}
// exp 0451 (tag pd451): the guest threads that woke from a call or entered one in [now - win, now]
extern "C" size_t bc5_pd451_who(unsigned long long now, unsigned long long win, char* out, size_t cap) {
	if (out == nullptr || cap == 0) return 0;
	out[0]   = 0;
	size_t o = 0;
	if (!Ls451On()) return 0;
	const int n = std::min(g_ls451_nthr.load(), kLs451MaxThr);
	for (int i = 0; i < n && o + 96 < cap; i++) {
		const Ls451Thr* s = g_ls451_thr[i].load(std::memory_order_acquire);
		if (s == nullptr) continue;
		const uint64_t et = s->e_t.load(std::memory_order_acquire);
		const uint32_t ck = s->kind.load(std::memory_order_acquire);
		const uint64_t c0 = s->t0.load(std::memory_order_relaxed);
		const bool     woke = et != 0 && et <= now && now - et <= win;
		const bool     entered = ck != 0xffffu && c0 <= now && now - c0 <= win;
		if (!woke && !entered) continue;
		int w = 0;
		if (woke) {
			const int      st = s->e_sig_thr.load(std::memory_order_relaxed);
			const uint64_t sg = s->e_sig_t.load(std::memory_order_relaxed);
			const Ls451Thr* sth = (st >= 0 && st < kLs451MaxThr) ? g_ls451_thr[st].load(std::memory_order_acquire) : nullptr;
			const uint64_t b0 = s->e_t0.load(std::memory_order_relaxed);
			char sigs[96];
			if (sth != nullptr && sg != 0 && sg <= et)
				std::snprintf(sigs, sizeof sigs, "by %s %s %.2f ms before", sth->name, Ls451Kind(s->e_sig_kind.load(std::memory_order_relaxed)), static_cast<double>(et - sg) / 1e6);
			else
				std::snprintf(sigs, sizeof sigs, "no guest signal seen");
			w = std::snprintf(out + o, cap - o, " [%s woke -%.2f ms from %s 0x%llx after %.2f ms, %s]", s->name, static_cast<double>(now - et) / 1e6,
			                  Ls451Kind(s->e_kind.load(std::memory_order_relaxed)), static_cast<unsigned long long>(s->e_addr.load(std::memory_order_relaxed)),
			                  et >= b0 ? static_cast<double>(et - b0) / 1e6 : 0.0, sigs);
		} else {
			w = std::snprintf(out + o, cap - o, " [%s in %s 0x%llx since -%.2f ms]", s->name, Ls451Kind(ck), static_cast<unsigned long long>(s->addr.load(std::memory_order_relaxed)),
			                  static_cast<double>(now - c0) / 1e6);
		}
		if (w < 0) break;
		o = std::min(cap - 1, o + static_cast<size_t>(w));
		const uint64_t bt = s->b_t.load(std::memory_order_acquire);
		if (bt != 0 && bt != et && bt <= now && now - bt <= 50000000ull && o + 96 < cap) { // the last blocking call, within 50 ms
			const int       st  = s->b_sig_thr.load(std::memory_order_relaxed);
			const uint64_t  sg  = s->b_sig_t.load(std::memory_order_relaxed);
			const Ls451Thr* sth = (st >= 0 && st < kLs451MaxThr) ? g_ls451_thr[st].load(std::memory_order_acquire) : nullptr;
			const uint64_t  b0  = s->b_t0.load(std::memory_order_relaxed);
			const bool      sgd = sth != nullptr && sg != 0 && sg <= bt;
			const int       w2  = std::snprintf(out + o, cap - o, "{last block: %s 0x%llx for %.2f ms, ended -%.2f ms, %s%s}", Ls451Kind(s->b_kind.load(std::memory_order_relaxed)),
			                                    static_cast<unsigned long long>(s->b_addr.load(std::memory_order_relaxed)), bt >= b0 ? static_cast<double>(bt - b0) / 1e6 : 0.0,
			                                    static_cast<double>(now - bt) / 1e6, sgd ? "signalled by " : "no guest signal seen", sgd ? sth->name : "");
			if (w2 > 0) o = std::min(cap - 1, o + static_cast<size_t>(w2));
		}
	}
	return o;
}
""")
open(out, "wb").write(t.encode("utf-8"))
print("pd451p: each guest thread's last returned call and its signaller; bc5_pd451_who")
