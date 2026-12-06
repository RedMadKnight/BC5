# BC5 exp 0451 (tag wi451): u29h's videoOut part, videoOut.cpp after mkwh451v.py. Normal only.
# usage: python3 -I mkwi451v.py <src/graphics/presentation/videoOut.cpp after mkwh451v.py> <out>
# At the record (mkwi451h.py calls bc5_wi451_vo): the flip queue's requests (id, buffer, source, state, recorded or
# not, age), its counters, each event kind's last delivery (time and count), the last reservation, refusal, GPU-flip
# completion and present, and the open output's flip and vblank status.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("\tvoid Bc5WaitRoom(); // exp 0451 (tag fr451): one wait of at most 2 ms while the queue is full\n",
    "\tvoid Bc5WaitRoom(); // exp 0451 (tag fr451): one wait of at most 2 ms while the queue is full\n"
    "\tvoid Bc5Dump451(FILE* f); // exp 0451 (tag wi451): the queue at the record\n")

TS = r"""#ifndef BC5_LEAN
namespace wi451 { // exp 0451 (tag wi451): see mkwi451v.py
static int64_t                     now_ns() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static std::atomic<int64_t>        ev_ns[8], reserve_ns {0}, refuse_ns {0}, complete_ns {0}, present_ns {0};
static std::atomic<uint64_t>       ev_n[8], complete_id {0}, refuse_n {0};
static std::atomic<VideoOutConfig*> cfg {nullptr};
} // namespace wi451
#endif
static void TriggerVideoOutEvents(VideoOutConfig& video_out, VideoOutEventKind kind,
                                  void* trigger_data) {
#ifndef BC5_LEAN
	wi451::ev_ns[static_cast<int>(kind) & 7].store(wi451::now_ns()), wi451::ev_n[static_cast<int>(kind) & 7]++; // exp 0451 (tag wi451)
#endif
"""
sub("static void TriggerVideoOutEvents(VideoOutConfig& video_out, VideoOutEventKind kind,\n                                  void* trigger_data) {\n", TS)

sub("\tif (m_requests.size() + m_cpu_requests.size() >= VIDEO_OUT_FLIP_QUEUE_CAPACITY) {\n\t\treturn false;\n\t}\n\tauto& pending",
    "\tif (m_requests.size() + m_cpu_requests.size() >= VIDEO_OUT_FLIP_QUEUE_CAPACITY) {\n"
    "#ifndef BC5_LEAN\n\t\twi451::refuse_ns.store(wi451::now_ns()), wi451::refuse_n++; // exp 0451 (tag wi451)\n#endif\n"
    "\t\treturn false;\n\t}\n\tauto& pending")
sub("\tpending.push_back(r);\n\trequest_id = r.id;\n",
    "\tpending.push_back(r);\n\trequest_id = r.id;\n"
    "#ifndef BC5_LEAN\n\twi451::reserve_ns.store(wi451::now_ns()), wi451::cfg.store(&cfg); // exp 0451 (tag wi451)\n#endif\n")
sub("\tvo439::completed++; // exp 0439 (tag vo439)\n#endif\n",
    "\tvo439::completed++; // exp 0439 (tag vo439)\n"
    "\twi451::complete_ns.store(wi451::now_ns()), wi451::complete_id.store(request_id); // exp 0451 (tag wi451)\n#endif\n")
sub("\tvo439::presented++, vo439::last_count = r.cfg->flip_status.count, vo439::last_arg = r.flip_arg; // exp 0439 (tag vo439)\n",
    "\tvo439::presented++, vo439::last_count = r.cfg->flip_status.count, vo439::last_arg = r.flip_arg; // exp 0439 (tag vo439)\n"
    "\twi451::present_ns.store(wi451::now_ns()); // exp 0451 (tag wi451)\n")

DUMP = r"""void FlipQueue::Bc5WaitRoom() { // exp 0451 (tag fr451)
	Common::LockGuard lock(m_mutex);
	if (m_requests.size() + m_cpu_requests.size() >= VIDEO_OUT_FLIP_QUEUE_CAPACITY) {
		m_submit_slot_cond_var.WaitFor(&m_mutex, 2000);
	}
}
#ifndef BC5_LEAN
void FlipQueue::Bc5Dump451(FILE* f) { // exp 0451 (tag wi451)
	const int64_t now = wi451::now_ns();
	auto          age = [now](int64_t t) { return t == 0 ? -1.0 : static_cast<double>(now - t) / 1e6; };
	static const char* const kSt[] = {"reserved (not recorded)", "recording (waits for its GPU marker)", "ready", "presenting"};
	bool locked = false;
	for (int i = 0; i < 1000 && !locked; i++) {
		locked = m_mutex.TryLock();
		if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
	}
	const uint64_t ptc = LibKernel::KernelGetProcessTimeCounter(), fq = LibKernel::KernelGetProcessTimeCounterFrequency();
	if (!locked) std::fprintf(f, "the flip queue's lock not free in 1 s: its lists are read unlocked\n");
	std::fprintf(f, "flip queue: %zu GPU-EOP requests, %zu CPU requests, %zu cancelled, processing %d, capacity %d\n", m_requests.size(), m_cpu_requests.size(), m_cancelled_requests.size(),
	             m_processing ? 1 : 0, VIDEO_OUT_FLIP_QUEUE_CAPACITY);
	if (locked) {
		for (const auto* q: {&m_requests, &m_cpu_requests, &m_cancelled_requests})
			for (const auto& r: *q) {
				const unsigned s = static_cast<unsigned>(r.state);
				std::fprintf(f, "  %s request %llu: buffer %d, source %s, %s, recording %s, flip arg 0x%llx, reserved %.1f ms ago\n", q == &m_requests ? "GPU" : q == &m_cpu_requests ? "CPU" : "cancelled",
				             static_cast<unsigned long long>(r.id), r.index, r.source == FlipRequestSource::GpuEop ? "GPU EOP" : "CPU", s < 4 ? kSt[s] : "?", r.frame != nullptr ? "made" : "none",
				             static_cast<unsigned long long>(r.flip_arg), fq == 0 ? -1.0 : static_cast<double>(ptc - r.submit_ptc) * 1e3 / static_cast<double>(fq));
			}
		m_mutex.Unlock();
	}
	std::fprintf(f, "vo439: flip calls %llu (refused %llu, queue full %llu), prepared %llu, completed %llu, presented %llu, not due %llu, GetFlipStatus calls %llu\n",
	             static_cast<unsigned long long>(vo439::submit.load()), static_cast<unsigned long long>(vo439::refused.load()), static_cast<unsigned long long>(vo439::refused_full.load()),
	             static_cast<unsigned long long>(vo439::prepared.load()), static_cast<unsigned long long>(vo439::completed.load()), static_cast<unsigned long long>(vo439::presented.load()),
	             static_cast<unsigned long long>(vo439::not_due.load()), static_cast<unsigned long long>(vo439::status_calls.load()));
	std::fprintf(f, "last reservation %.1f ms ago; last refusal (queue full) %.1f ms ago (%llu in all); last GPU-flip completion %.1f ms ago (request %llu); last present %.1f ms ago\n", age(wi451::reserve_ns.load()),
	             age(wi451::refuse_ns.load()), static_cast<unsigned long long>(wi451::refuse_n.load()), age(wi451::complete_ns.load()), static_cast<unsigned long long>(wi451::complete_id.load()),
	             age(wi451::present_ns.load()));
	for (int k = 0; k < 8; k++)
		if (wi451::ev_n[k].load() != 0)
			std::fprintf(f, "event kind %d (%s) delivered %llu times, the last %.1f ms ago\n", k, k == VIDEO_OUT_EVENT_FLIP ? "flip" : k == VIDEO_OUT_EVENT_VBLANK ? "vblank" : "other",
			             static_cast<unsigned long long>(wi451::ev_n[k].load()), age(wi451::ev_ns[k].load()));
	if (const VideoOutConfig* c = wi451::cfg.load()) // read unlocked: plain counters
		std::fprintf(f, "the output (last reserved): opened %d, flip rate %d; flip status count %llu, flipPendingNum %d, gcQueueNum %d, currentBuffer %d, flipArg 0x%llx; vblank count %llu\n", c->opened ? 1 : 0,
		             c->flip_rate, static_cast<unsigned long long>(c->flip_status.count), c->flip_status.flipPendingNum, c->flip_status.gcQueueNum, c->flip_status.currentBuffer,
		             static_cast<unsigned long long>(c->flip_status.flipArg), static_cast<unsigned long long>(c->vblank_status.count));
}
extern "C" void bc5_wi451_vo(FILE* f) { // exp 0451 (tag wi451)
	if (f == nullptr || g_video_out_driver == nullptr) return;
	DriverState().GetFlipQueue().Bc5Dump451(f);
}
#endif
"""
sub("""void FlipQueue::Bc5WaitRoom() { // exp 0451 (tag fr451)
	Common::LockGuard lock(m_mutex);
	if (m_requests.size() + m_cpu_requests.size() >= VIDEO_OUT_FLIP_QUEUE_CAPACITY) {
		m_submit_slot_cond_var.WaitFor(&m_mutex, 2000);
	}
}
""", DUMP)
open(out, "wb").write(t.encode("utf-8"))
print("wi451v: the flip queue, its counters and the last event deliveries at the record")
