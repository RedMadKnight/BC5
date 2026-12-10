# BC5 exp 0451 (tags ms451, wu451): u48's backend part, direct.cpp after mkpb451b.py (applied last). No host part.
# usage: python3 -I mkms451b.py <direct.cpp after mkpb451b.py> <out>
#
# Why (u47, RUNS.md): a cycle in BC5. Device::submit_impl holds the device mutex (impl_->mutex) through its rc451 block,
# where bw451's submit wait sleeps for a pool buffer (only rc451's g_mu let go). Buffers are freed at job fences, the
# GPU waits at rc451 hooks for builds, and the poller's build calls the host's fx451 hook, whose
# g_dev->sorted_mappings() takes the device mutex. F957's class: a lock held across a wait on the GPU.
#
# ms451, BC5_0451_MAPS_SNAPSHOT=1 (fix, normal and lean; off unless "1"): every sorted_mappings() result is published
# as a snapshot (a shared_ptr under a small lock of its own, held only to copy it). On rc451's poller thread
# sorted_mappings() only tries the device mutex; when it is held, the poller gets the last published snapshot and never
# waits on the device mutex. Counts: fresh (lock taken) and snapshot (lock busy).
#
# wu451, BC5_0451_WAIT_UNLOCKED=1 (fix, normal and lean; off unless "1"): bw451's submit wait for a pool buffer lets go
# of the device mutex too, while it sleeps (rc451's g_mu first, then the device mutex; retaken in the other order, as
# everywhere: the device mutex, then g_mu). What another submit may move meanwhile is kept for this one: impl_->cur
# (this job's slot) and impl_->snap_job (this job's DMA snapshot spans). Exp 0436 lets the same lock go around the
# kernel call. Counts: waits with the lock let go.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


def env_on(name):
    return ('[] { const char *e = std::getenv("%s"); const bool v = e != nullptr && e[0] == \'1\' && e[1] == 0; '
            'std::fprintf(stderr, "[bc5] exp 0451: %s=%%d\\n", v ? 1 : 0); return v; }()' % (name, name))


# ---- ms451 ----
sub("std::shared_ptr<const MappingIndex> Device::sorted_mappings() const {\n    std::lock_guard lock(impl_->mutex);\n",
    """namespace ms451 { // exp 0451 (tag ms451): see mkms451b.py
inline bool on() { static const bool b = %s; return b; }
inline thread_local bool t_nb = false; // rc451's poller: never wait on the device mutex here
inline std::mutex g_m;                 // held only to copy the pointer
inline std::shared_ptr<const MappingIndex> g_s;
inline std::atomic<std::uint64_t> g_fresh{0}, g_snap{0}, g_none{0};
inline void put(const std::shared_ptr<const MappingIndex> &s) { std::lock_guard<std::mutex> lk(g_m); g_s = s; }
inline std::shared_ptr<const MappingIndex> get() { std::lock_guard<std::mutex> lk(g_m); return g_s; }
inline void say(const char *what) {
    const std::uint64_t f = g_fresh.load(), s = g_snap.load(), z = g_none.load(), k = f + s + z;
    if (k <= 4 || (k & (k - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag ms451): rc451's poller read the mappings %%s: %%llu with the device mutex, %%llu from the snapshot (mutex held), %%llu with no snapshot yet\\n", what,
                     static_cast<unsigned long long>(f), static_cast<unsigned long long>(s), static_cast<unsigned long long>(z));
}
struct Pub { // publishes what this call returns, before its lock goes
    const std::shared_ptr<const MappingIndex> &s;
    ~Pub() { if (on()) put(s); }
};
} // namespace ms451
std::shared_ptr<const MappingIndex> Device::sorted_mappings() const {
    std::unique_lock lock(impl_->mutex, std::defer_lock); // exp 0451 (tag ms451): was a lock_guard
    if (ms451::t_nb && ms451::on()) {
        if (!lock.try_lock()) {
            auto s = ms451::get();
            if (s != nullptr) ms451::g_snap++; else ms451::g_none++;
            ms451::say(s != nullptr ? "from the snapshot" : "with no snapshot (none yet)");
            if (s != nullptr) return s;
            lock.lock(); // no snapshot yet: the old way, once
        } else {
            ms451::g_fresh++;
        }
    } else {
        lock.lock();
    }
    ms451::Pub ms451_pub{impl_->sorted};
""" % env_on("BC5_0451_MAPS_SNAPSHOT"))
sub('    pthread_setname_np(pthread_self(), "bc5-rc451");\n',
    '    pthread_setname_np(pthread_self(), "bc5-rc451");\n    ms451::t_nb = true; // exp 0451 (tag ms451)\n')

# ---- wu451 ----
sub("""                while (b < 0) {
                    lk.unlock();
                    std::this_thread::sleep_for(std::chrono::microseconds(50));
                    lk.lock();
""", """                while (b < 0) {
                    lk.unlock();
                    static const bool wu = %s; // exp 0451 (tag wu451)
                    const bool wu_now = wu && lock.owns_lock();
                    const int wu_cur = impl_->cur;
                    decltype(impl_->snap_job) wu_snap;
                    if (wu_now) {
                        static std::atomic<std::uint64_t> wu_n{0};
                        const std::uint64_t c = ++wu_n;
                        if (c <= 4 || (c & (c - 1)) == 0)
                            std::fprintf(stderr, "[bc5] exp 0451 (tag wu451): a submit's wait for a pool buffer lets the device mutex go (#%%llu)\\n", static_cast<unsigned long long>(c));
                        wu_snap.swap(impl_->snap_job);
                        lock.unlock();
                    }
                    std::this_thread::sleep_for(std::chrono::microseconds(50));
                    if (wu_now) {
                        lock.lock();
                        impl_->cur = wu_cur; // this job's slot, whatever another submit set meanwhile
                        wu_snap.insert(wu_snap.end(), impl_->snap_job.begin(), impl_->snap_job.end());
                        impl_->snap_job.swap(wu_snap);
                    }
                    lk.lock();
""" % env_on("BC5_0451_WAIT_UNLOCKED"))
open(out, "wb").write(t.encode("utf-8"))
print("ms451b/wu451b: the poller reads a mappings snapshot (BC5_0451_MAPS_SNAPSHOT=1); the submit's pool wait lets the device mutex go (BC5_0451_WAIT_UNLOCKED=1)")
