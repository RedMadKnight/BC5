#!/usr/bin/env python3
# bake 0448f kitS4 (tag mx450; exp 0450): the guest mutex hands ownership to its waiters in FIFO order, as on the
# console. Port of KytyPS5 e87fb8c8 ("kernel: hand guest mutex ownership directly to FIFO waiters", GPL-2.0 like
# KytyPlus; src/kernel/pthread.cpp's PthreadMutexPrivate::Waiter, NativeMutexRemoveWaiter, the wait loop of
# NativeMutexLock and the hand-off in NativeMutexUnlock), into BC5's pthread.cpp (kitRz's 0dd0a5c2).
# - Before: an unlock cleared the owner and woke one waiter; the unlocking thread (or any thread) could take the mutex
#   again before the woken waiter ran (barging), and the 200-us poll let a waiter lose its turn repeatedly.
# - Now (BC5_0450_MUTEX_FIFO, std::getenv: lean too; on unless "0"): a contended lock queues the thread as a waiter
#   with its own condition variable; an unlock with waiters makes the oldest waiter the owner (count 1) and wakes it.
#   A timed wait that runs out leaves the queue; a waiter handed the mutex meanwhile keeps it. Trylock and the
#   uncontended lock see an owner while waiters exist, so nobody barges. The wait is not a cancellation point (as in
#   e87fb8c8: the host's cancel state is disabled around it, `::pthread_setcancelstate`, not the guest's export).
# - Off ("0"): the old wait (the mutex's own condition variable and the poll); no waiter is ever queued, so the unlock's
#   hand-off branch never runs.
# BC5's own parts stay: the ls415 counts, the kk06 notify under the lock, the guest's signal dispatch in the poll.
#   mkpt450.py <pthread.cpp 0dd0a5c2> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '0dd0a5c2', 'not kitRz pthread.cpp 0dd0a5c2'
s = raw.decode('utf-8', 'surrogateescape')
assert 'mx450' not in s


def T(x):  # four leading spaces -> one tab, line by line (the file is tab-indented)
    out = []
    for line in x.split('\n'):
        m = re.match(r'^((?:    )*)', line)
        out.append('\t' * (len(m.group(1)) // 4) + line[len(m.group(1)):])
    return '\n'.join(out)


def rep(a, b, count=1):  # the file mixes LF and CRLF: an anchor keeps the line ends it has
    global s
    if s.count(a) == count:
        s = s.replace(a, b)
        return
    a2, b2 = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
    assert s.count(a2) == count, (a[:90], s.count(a), s.count(a2))
    s = s.replace(a2, b2)


rep(T('''struct PthreadMutexPrivate {
    uint8_t                 reserved[256];
    std::string             name;
    std::mutex              m;
    std::condition_variable cv;
    Pthread                 owner     = nullptr;
    uint32_t                count     = 0;
    int                     type      = 1;
    int                     pprotocol = PTHREAD_PRIO_NONE;
};
'''), T('''struct PthreadMutexPrivate {
    struct Waiter { // exp 0450 (tag mx450): a thread queued on the mutex (KytyPS5 e87fb8c8)
        Pthread                 thread = nullptr;
        std::condition_variable cv;
        Waiter*                 previous = nullptr;
        Waiter*                 next     = nullptr;
    };
    uint8_t                 reserved[256];
    std::string             name;
    std::mutex              m;
    std::condition_variable cv;
    Pthread                 owner     = nullptr;
    uint32_t                count     = 0;
    int                     type      = 1;
    int                     pprotocol = PTHREAD_PRIO_NONE;
    Waiter*                 first_waiter = nullptr; // exp 0450 (tag mx450): the FIFO queue, under m
    Waiter*                 last_waiter  = nullptr;
};
'''))

rep(T('''static int NativeMutexLock(PthreadMutexPrivate* mutex, KernelUseconds* timeout_us) {
'''), T('''// exp 0450 (tag mx450): see mkpt450.py. BC5_0450_MUTEX_FIFO (on unless "0", lean too).
static bool Bc5MutexFifo0450() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0450_MUTEX_FIFO");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag mx450): BC5_0450_MUTEX_FIFO=%d (%s)\\n", b ? 1 : 0,
                     b ? "an unlock hands the mutex to its oldest waiter, as on the console" : "off: an unlock frees the mutex and wakes one waiter");
        return b;
    }();
    return v;
}
static void NativeMutexRemoveWaiter(PthreadMutexPrivate* mutex, PthreadMutexPrivate::Waiter* waiter) {
    if (waiter->previous != nullptr) {
        waiter->previous->next = waiter->next;
    } else {
        mutex->first_waiter = waiter->next;
    }
    if (waiter->next != nullptr) {
        waiter->next->previous = waiter->previous;
    } else {
        mutex->last_waiter = waiter->previous;
    }
}

static int NativeMutexLock(PthreadMutexPrivate* mutex, KernelUseconds* timeout_us) {
'''))

rep(T('''    const uint64_t ls_t0        = ls_contended ? bc5::load_stat::begin() : 0;

    if (timeout_us == nullptr) {
'''), T('''    const uint64_t ls_t0        = ls_contended ? bc5::load_stat::begin() : 0;

    if (mutex->owner != nullptr && !(timeout_us != nullptr && *timeout_us == 0) && Bc5MutexFifo0450()) { // exp 0450 (tag mx450)
        int previous_cancel_state = 0;
        ::pthread_setcancelstate(PTHREAD_CANCEL_DISABLE, &previous_cancel_state); // a guest mutex wait is no cancellation point
        PthreadMutexPrivate::Waiter waiter;
        waiter.thread   = self;
        waiter.previous = mutex->last_waiter;
        if (mutex->last_waiter != nullptr) {
            mutex->last_waiter->next = &waiter;
        } else {
            mutex->first_waiter = &waiter;
        }
        mutex->last_waiter  = &waiter;
        const auto deadline = timeout_us != nullptr ? std::chrono::steady_clock::now() + std::chrono::microseconds(*timeout_us)
                                                    : std::chrono::steady_clock::time_point::max();
        int        result   = OK;
        while (mutex->owner != self) {
            const auto now = std::chrono::steady_clock::now();
            if (now >= deadline) {
                NativeMutexRemoveWaiter(mutex, &waiter);
                result = ETIMEDOUT;
                break;
            }
            waiter.cv.wait_until(lock, std::min(deadline, now + std::chrono::microseconds(SIGNAL_APC_POLL_MICROS)));
            if (mutex->owner != self) {
                lock.unlock();
                KernelDispatchPendingSignalForCurrentThread();
                lock.lock();
            }
        }
        lock.unlock();
        ::pthread_setcancelstate(previous_cancel_state, nullptr);
        if (result == OK && ls_contended) { // experiment 0415 (ls415)
            bc5::load_stat::end(bc5::load_stat::kMutexContended, ls_t0);
            bc5::load_stat::delay(bc5::load_stat::kMutexContended);
        }
        return result; // owner and count were set by the unlock that handed it over
    }

    if (timeout_us == nullptr) {
'''))

rep(T('''    mutex->owner = nullptr;
    mutex->count = 0;
    if (Bc5ThreadSyncFix(BC5_THR_FIX_KK06)) {'''), T('''    if (auto* waiter = mutex->first_waiter) { // exp 0450 (tag mx450): the oldest waiter becomes the owner before it wakes
        NativeMutexRemoveWaiter(mutex, waiter);
        mutex->owner = waiter->thread;
        mutex->count = 1;
        waiter->cv.notify_one();
        return OK; // `lock` releases mutex->m after the notify; the waiter's stack frame outlives it
    }
    mutex->owner = nullptr;
    mutex->count = 0;
    if (Bc5ThreadSyncFix(BC5_THR_FIX_KK06)) {'''))

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkpt450:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
