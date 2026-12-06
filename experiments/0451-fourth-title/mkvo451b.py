# BC5 exp 0451 (tag fr451, VideoOut side): Bc5VideoOutWaitFlipRoom(), one wait of at most 2 ms for a free slot of the
# flip queue (16, m_requests + m_cpu_requests), woken at each presentation. For mkr451q.py's deferred post.
# usage: python3 -I mkvo451b.py <src/graphics/presentation/videoOut.cpp> <out>   (after mkvo451.py, or on kit u1's)
# No header change: bc5LleAgc.cpp declares the function itself. FlipQueue::WaitForSubmitSlot is not used: it ends the
# process when the queue is full of requests not yet prepared.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""	void WaitForSubmitSlot();
	bool Flip(uint32_t micros);
""", """	void WaitForSubmitSlot();
	void Bc5WaitRoom(); // exp 0451 (tag fr451): one wait of at most 2 ms while the queue is full
	bool Flip(uint32_t micros);
""")
sub("""void FlipQueue::Wait(VideoOutConfig& cfg, int index) {
""", """void FlipQueue::Bc5WaitRoom() { // exp 0451 (tag fr451)
	Common::LockGuard lock(m_mutex);
	if (m_requests.size() + m_cpu_requests.size() >= VIDEO_OUT_FLIP_QUEUE_CAPACITY) {
		m_submit_slot_cond_var.WaitFor(&m_mutex, 2000);
	}
}

void FlipQueue::Wait(VideoOutConfig& cfg, int index) {
""")
sub("""void Bc5VideoOutWaitFlipCopied(int handle, int index) {
""", """// exp 0451 (tag fr451): see mkvo451b.py
void Bc5VideoOutWaitFlipRoom() {
	if (g_video_out_driver != nullptr) {
		DriverState().GetFlipQueue().Bc5WaitRoom();
	}
}

void Bc5VideoOutWaitFlipCopied(int handle, int index) {
""")
open(out, "wb").write(t.encode("utf-8"))
print("fr451 (VideoOut): Bc5VideoOutWaitFlipRoom")
