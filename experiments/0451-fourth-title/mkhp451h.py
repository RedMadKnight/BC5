# BC5 exp 0451 (tags mo451, hp451, rl451): u26's host catchers, bc5LleAgc.cpp after mkgp451h.py. Normal only.
# usage: python3 -I mkhp451h.py <src/libs/bc5LleAgc.cpp after mkgp451h.py> <out>
#   mo451, BC5_0451_MUTEX_OWNER=1: each chain slot records the thread that holds its flush_mu (and since when, for
#     which close reason, how deep) and its last waiter. At sw451's stall it prints, for every slot, the owners of mu
#     and flush_mu (glibc's pthread_mutex_t __owner, read without the lock, and the record), the f16 phase, the open
#     chain, then has the spawner (qk439) write every thread's user stack (eu-stack, 5 s at most), name and wchan, and
#     the kernel stacks, to ~/bc5-data/captures/faults/mo451-<time>-<pid>-<n>.txt.
#   hp451, BC5_0451_HELD_SCAN=1: the labels the jobs stand on (sw451's, and the backend's per live job) are looked for
#     in every open chain's unsent buffer (IBs followed) and in the queued APR buffers (bc5_apr_writers0451).
#   rl451 (backend word BC5_0451_RC_LOG): bc5_rc451_stall lists rc451's records with the same labels.
# The stall hook runs before ct451/pi451/gp451, so a later catcher that stops cannot hide it.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('extern "C" void bc5_gp451_stall(); // exp 0451 (tag gp451): the backend (mkgp451b.py)\n',
    'extern "C" void bc5_gp451_stall(); // exp 0451 (tag gp451): the backend (mkgp451b.py)\n'
    'extern "C" size_t bc5_hp451_labels(uint64_t* out, size_t max); // exp 0451 (tag hp451): the backend (mkhp451b.py)\n'
    'extern "C" size_t bc5_hp451_scan(const uint32_t* p, size_t n, const uint64_t* labels, size_t nl, char* out, size_t outn, size_t* ibs);\n'
    'extern "C" void   bc5_rc451_stall(const uint64_t* labels, size_t nl); // exp 0451 (tag rl451)\n')
sub("static void sw451_start() {\n",
    "static void u26_stall(uint64_t label); // exp 0451 (tags mo451, hp451, rl451): defined after the chain slots\n"
    "static void sw451_start() {\n")
sub("				bc5_ct451_stall(); // exp 0451 (tag ct451)\n",
    "				u26_stall(r == 1 ? w.label : 0); // exp 0451 (tags mo451, hp451, rl451): first\n"
    "				bc5_ct451_stall(); // exp 0451 (tag ct451)\n")
# mo451: the slot's record
sub("	pid_t                        xw_tid    = 0;     // exp 0439 (tag xw439): the owner thread (at chain_register)\n",
    "	pid_t                        xw_tid    = 0;     // exp 0439 (tag xw439): the owner thread (at chain_register)\n"
    "	std::atomic<pid_t>           mo451_owner {0}, mo451_waiter {0}; // exp 0451 (tag mo451): flush_mu's holder, its last waiter\n"
    "	std::atomic<uint64_t>        mo451_t {0}, mo451_wt {0};\n"
    "	std::atomic<int>             mo451_why {-1}, mo451_wwhy {-1};\n"
    "	int                          mo451_depth = 0; // the holder's nesting (flush_mu is recursive), under flush_mu\n")
sub("static thread_local ChainSlot g_chain_tl;\n", r"""static thread_local ChainSlot g_chain_tl;
#ifndef BC5_LEAN // exp 0451 (tag mo451): a diagnostic, not in lean
static bool mo451_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_MUTEX_OWNER");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag mo451): BC5_0451_MUTEX_OWNER=1 (each chain slot records its flush lock's holder; at a stall every slot's owners and every thread's stack)\n");
		return v;
	}();
	return b;
}
static pid_t mo451_tid() {
	static thread_local const pid_t t = static_cast<pid_t>(syscall(SYS_gettid));
	return t;
}
struct Mo451Hold { // made right after flush_mu is taken, gone before it is let go
	ChainSlot* s = nullptr;
	Mo451Hold(ChainSlot& c, int why) {
		if (!mo451_on()) return;
		s = &c;
		if (s->mo451_depth++ == 0) {
			s->mo451_t     = SoftCp::now_ns();
			s->mo451_why   = why;
			s->mo451_owner = mo451_tid();
		}
		pid_t me = mo451_tid();
		s->mo451_waiter.compare_exchange_strong(me, 0);
	}
	~Mo451Hold() {
		if (s != nullptr && --s->mo451_depth == 0) {
			s->mo451_owner = 0;
			s->mo451_why   = -1;
		}
	}
	Mo451Hold(const Mo451Hold&)            = delete;
	Mo451Hold& operator=(const Mo451Hold&) = delete;
};
#endif
""")
sub("	std::lock_guard order(s.flush_mu);\n", r"""#ifndef BC5_LEAN
	if (mo451_on()) s.mo451_wt = SoftCp::now_ns(), s.mo451_wwhy = why, s.mo451_waiter = mo451_tid(); // exp 0451 (tag mo451)
#endif
	std::lock_guard order(s.flush_mu);
#ifndef BC5_LEAN
	const Mo451Hold mo451_hold_(s, why); // exp 0451 (tag mo451)
#endif
""")

STALL = r"""#ifndef BC5_LEAN // exp 0451 (tags mo451, hp451, rl451): u26's stall hook, see mkhp451h.py
static bool hp451_on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_HELD_SCAN");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return b;
}
template <class M>
static int mo451_owner_of(M& m) { // glibc's record of the holder (0: free); read without the lock
	return static_cast<int>(m.native_handle()->__data.__owner);
}
static void u26_stall(uint64_t label) {
	static std::atomic<int> n_st {0};
	const int k = ++n_st;
	if (k > 4) return;
	const uint64_t now = SoftCp::now_ns();
	auto ms = [&](uint64_t t) { return t == 0 || t > now ? -1.0 : static_cast<double>(now - t) / 1e6; };
	// the slots, copied without waiting: the watchdog holds g_chains_mu through its whole submit
	std::vector<ChainSlot*> sl;
	bool                    sl_locked = false;
	{
		std::unique_lock lk(g_chains_mu, std::try_to_lock);
		sl_locked = lk.owns_lock();
		sl        = g_chains;
	}
	if (mo451_on()) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag mo451): stall #%d: holders now (glibc): g_chains_mu tid %d%s, g_dev_mutex tid %d, g_pl_mu tid %d, g_qk_mu tid %d; %zu chain slots\n", k,
		             mo451_owner_of(g_chains_mu), sl_locked ? "" : " (the slot list read without it)", mo451_owner_of(g_dev_mutex), mo451_owner_of(g_pl_mu), mo451_owner_of(g_qk_mu), sl.size());
		for (ChainSlot* s: sl) {
			std::fprintf(stderr,
			             "[bc5] exp 0451 (tag mo451):  slot of tid %d: mu held by %d; flush_mu held by %d (count %u; recorded holder %d for %.1f ms, why %d, depth %d); last waiter %d for %.1f ms (why %d); "
			             "f16 phase %d; in_submit %d cross %d; holds %zu; open chain %zu segments %zu dwords, open %.1f ms; sg448 ticket %" PRIu64 "; paf448 flight %u\n",
			             static_cast<int>(s->xw_tid), mo451_owner_of(s->mu), mo451_owner_of(s->flush_mu), s->flush_mu.native_handle()->__data.__count, static_cast<int>(s->mo451_owner.load()),
			             ms(s->mo451_t.load()), s->mo451_why.load(), s->mo451_depth, static_cast<int>(s->mo451_waiter.load()), ms(s->mo451_wt.load()), s->mo451_wwhy.load(), s->f16_phase.load(),
			             s->in_submit ? 1 : 0, s->cross ? 1 : 0, s->hold.size(), s->c.segs.size(), s->c.buf.size(), ms(s->open_ns), s->sg448_t.load(), s->paf448_flight);
		}
		std::fflush(stderr);
		const char* home = std::getenv("HOME");
		if (home != nullptr) {
			char              path[256];
			const std::time_t tt = std::time(nullptr);
			std::tm           tmv {};
			localtime_r(&tt, &tmv);
			std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/mo451-%04d%02d%02d-%02d%02d%02d-%d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
			              tmv.tm_sec, static_cast<int>(getpid()), k);
			const std::string f   = path, pid = std::to_string(getpid());
			const std::string cmd = "echo '=== user stacks (exp 0451, tag mo451)' > " + f + "; /usr/bin/timeout 5 /usr/bin/eu-stack -p " + pid + " >> " + f +
			                        " 2>&1; echo '=== threads' >> " + f + "; for t in /proc/" + pid + "/task/*; do echo \"== tid ${t##*/} $(cat $t/comm) wchan $(cat $t/wchan)\"; done >> " + f +
			                        " 2>&1; echo '=== kernel stacks' >> " + f + "; sudo -n /usr/bin/sh -c 'for t in /proc/" + pid + "/task/*; do echo \"== tid ${t##*/}\"; cat $t/stack; done' >> " + f + " 2>&1";
			const double t0 = timing_now();
			const int    rc = qk439_run(cmd.c_str(), 12.0);
			std::fprintf(stderr, "[bc5] exp 0451 (tag mo451): stall #%d: every thread's stack to %s (spawner rc %d, %.1f s)\n", k, path, rc, timing_now() - t0);
		}
	}
	uint64_t labels[24];
	size_t   nl = 0;
	if (label != 0) labels[nl++] = label;
	{
		uint64_t more[16];
		const size_t m = bc5_hp451_labels(more, 16);
		for (size_t i = 0; i < m && nl < 24; i++) {
			bool dup = false;
			for (size_t j = 0; j < nl; j++) dup = dup || labels[j] == more[i];
			if (!dup) labels[nl++] = more[i];
		}
	}
	if (hp451_on()) {
		std::string ls;
		for (size_t i = 0; i < nl; i++) {
			char b[24];
			std::snprintf(b, sizeof b, " 0x%" PRIx64, labels[i]);
			ls += b;
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag hp451): stall #%d: %zu standing labels:%s\n", k, nl, ls.c_str());
		for (ChainSlot* s: sl) {
			std::vector<uint32_t> buf;
			size_t                segs = 0;
			bool                  got  = false;
			for (int i = 0; i < 100 && !got; i++) {
				std::unique_lock lk(s->mu, std::try_to_lock);
				if (lk.owns_lock()) buf = s->c.buf, segs = s->c.segs.size(), got = true;
				else std::this_thread::sleep_for(std::chrono::milliseconds(1));
			}
			if (!got) { // its holder stands: read the words through the kernel (an unmapped page fails the read, not the process)
				const uint32_t* p = s->c.buf.data();
				const size_t    n = s->c.buf.size();
				segs              = s->c.segs.size();
				if (p != nullptr && n != 0 && n < (1u << 24)) {
					buf.resize(n);
					iovec lv {buf.data(), n * 4}, rv {const_cast<uint32_t*>(p), n * 4};
					if (process_vm_readv(getpid(), &lv, 1, &rv, 1, 0) != static_cast<ssize_t>(n * 4)) buf.clear();
				}
			}
			if (buf.empty()) {
				std::fprintf(stderr, "[bc5] exp 0451 (tag hp451):  slot of tid %d: no unsent chain%s\n", static_cast<int>(s->xw_tid), got ? "" : " (read without its lock)");
				continue;
			}
			char   out[4096];
			size_t ibs = 0;
			const size_t h = nl == 0 ? 0 : bc5_hp451_scan(buf.data(), buf.size(), labels, nl, out, sizeof out, &ibs);
			std::fprintf(stderr, "[bc5] exp 0451 (tag hp451):  slot of tid %d: unsent chain of %zu segments %zu dwords%s: %zu writes of the labels (%zu IBs followed)%s\n", static_cast<int>(s->xw_tid),
			             segs, buf.size(), got ? "" : " (read without its lock)", h, ibs, h != 0 ? out : "");
		}
		for (size_t i = 0; i < nl; i++) {
			char         apr[2048] = "";
			const size_t na        = bc5_apr_writers0451(labels[i], apr, sizeof apr);
			std::fprintf(stderr, "[bc5] exp 0451 (tag hp451):  label 0x%" PRIx64 ": queued APR/AMM buffers that write it: %zu%s\n", labels[i], na, apr);
		}
		std::fflush(stderr);
	}
	bc5_rc451_stall(labels, nl); // rl451/hp451 in the backend; its own words decide
}
#endif
ChainSlot::~ChainSlot() {
"""
sub("ChainSlot::~ChainSlot() {\n", STALL)
open(out, "wb").write(t.encode("utf-8"))
print("hp451h: mo451 flush lock holder and stacks, hp451 held-part scan, rl451 call")
