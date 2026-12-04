#!/usr/bin/env python3
# bake 0448f kitS3 (tag ef448), on the tree's src/kernel/eventFlag.cpp 422b0857 (KytyPlus f266548, no BC5 patch): an
# event flag's Set decides each queued waiter at set time, in queue order. The released waiter's result is the pattern at
# its release, and its clear mode is applied before the next waiter is tested.
# KytyPlus' Set ORs the bits in and wakes every waiter, and each waiter re-tests the bits when its thread runs. So a Set
# followed by a Clear (by the setter, or by another waiter's clear mode) before the thread runs loses the wake, and two
# waiters with clear modes can both pass on one set. The model is KytyPS5's (727ccd1c, 2026-11-21, GPL-2.0 like BC5's
# host: src/kernel/eventFlag.cpp:81-215, "release event flag waiters at set time"); shadPS4 (event_flag.cpp:107-225),
# AnyPS5 (libkernel/EventFlag/src/EventFlag.cpp:275-411) and RPCSX (kernel/orbis/src/evf.cpp:121-156) do the same.
# Adapted to this file's class (its statuses, single-waiter slot, cancel and delete), not copied whole: the queue, the
# waiter record and the release loop are KytyPS5's; the timeout keeps this file's form (KytyPS5's tick rounding is a
# separate change, not taken). Not taken either: AnyPS5's 64fede0a1d (a released single waiter stops counting before its
# thread returns).
# Word BC5_0448_EVF_SETTIME (std::getenv: lean too; on unless "0": "0" is KytyPlus' re-test).
#   mkef448.py <eventFlag.cpp 422b0857> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '422b0857', 'not the tree eventFlag.cpp 422b0857'
s = raw.decode('utf-8', 'surrogateescape')
assert 'ef448' not in s


def rep(a, b, count=1):
    global s
    lf, crlf = chr(10), chr(13) + chr(10)
    if s.count(a) == 0 and s.count(a.replace(lf, crlf)) == count:
        a, b = a.replace(lf, crlf), b.replace(lf, crlf)
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('#include "common/timer.h"\n#include "libs/errno.h"\n#include "libs/libs.h"\n',
    '#include "common/timer.h"\n#include "kernel/pthread.h" // exp 0448 (tag ef448): PthreadGetCurrentPriorityForKernel\n'
    '#include "libs/errno.h"\n#include "libs/libs.h"\n\n#include <algorithm> // exp 0448 (tag ef448)\n#include <cstdio>\n#include <cstdlib>\n#include <vector>\n')

rep('''namespace Libs::LibKernel::EventFlag {

LIB_NAME("libkernel", "libkernel");
''', r'''namespace Libs::LibKernel::EventFlag {

LIB_NAME("libkernel", "libkernel");

// exp 0448 (tag ef448): BC5_0448_EVF_SETTIME (on unless "0"): Set releases queued waiters at set time, in queue order
// (KytyPS5 727ccd1c); "0": every waiter re-tests the bits when its thread runs (KytyPlus f266548)
static bool Bc5EvfSetTime0448() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_EVF_SETTIME");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag ef448): BC5_0448_EVF_SETTIME=%d (1: an event flag's Set decides each waiter at set time, in queue order)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
''')

rep('''	KernelEventFlagPrivate(const std::string& name, bool single, bool /*fifo*/, uint64_t bits)
	    : m_name(name), m_single_thread(single), m_bits(bits) {}
''', '''	KernelEventFlagPrivate(const std::string& name, bool single, bool fifo, uint64_t bits)
	    : m_name(name), m_single_thread(single), m_bits(bits), m_fifo(fifo) {} // exp 0448 (tag ef448): fifo kept
''')

rep('''	std::string     m_name;
	bool            m_single_thread = false;
	uint64_t        m_bits          = 0;
};
''', '''	std::string     m_name;
	bool            m_single_thread = false;
	uint64_t        m_bits          = 0;

	// exp 0448 (tag ef448): a queued waiter, on its thread's stack; Set decides it (KytyPS5 727ccd1c)
	struct Ef448Waiter {
		uint64_t  bits     = 0;
		WaitMode  wait     = WaitMode::And;
		ClearMode clear    = ClearMode::None;
		int       priority = 0;
		uint64_t  result   = 0;
		bool      released = false;
	};
	bool                      m_fifo = true;
	std::vector<Ef448Waiter*> m_ef448_queue;
};
''')

# Wait: the queued path, after the single-waiter slot is claimed and before the re-test loop.
rep('''	SlotGuard slot_guard {m_single_thread ? &m_waiting_threads : nullptr};

''', '''	SlotGuard slot_guard {m_single_thread ? &m_waiting_threads : nullptr};

	// exp 0448 (tag ef448): queue the waiter; only Set releases it (as Ok), or cancel, delete or the timeout end it
	if (Bc5EvfSetTime0448() && !((wait_mode == WaitMode::And && (m_bits & bits) == bits) || (wait_mode == WaitMode::Or && (m_bits & bits) != 0))) {
		if (!infinitely && micros == 0) {
			if (result != nullptr) {
				*result = m_bits;
			}
			update_timeout();
			return Result::TimedOut;
		}
		Ef448Waiter w;
		w.bits     = bits;
		w.wait     = wait_mode;
		w.clear    = clear_mode;
		w.priority = m_fifo ? 0 : LibKernel::PthreadGetCurrentPriorityForKernel();
		// behind every waiter of the same or a higher priority (a lower number); FIFO waiters all have 0
		m_ef448_queue.insert(std::find_if(m_ef448_queue.begin(), m_ef448_queue.end(), [&w](const Ef448Waiter* q) { return q->priority > w.priority; }), &w);
		if (!m_single_thread) {
			m_waiting_threads++;
		}
		while (!w.released && m_status == Status::Set && (infinitely || elapsed < micros)) {
			if (infinitely) {
				m_cond_var.Wait(&m_mutex);
			} else {
				m_cond_var.WaitFor(&m_mutex, micros - elapsed);
			}
			elapsed = static_cast<uint32_t>(t.GetTimeS() * 1000000.0);
		}
		if (!m_single_thread) {
			m_waiting_threads--;
		}
		if (!w.released) {
			m_ef448_queue.erase(std::remove(m_ef448_queue.begin(), m_ef448_queue.end(), &w), m_ef448_queue.end());
		}
		update_timeout();
		if (w.released) {
			if (result != nullptr) {
				*result = w.result;
			}
			return Result::Ok;
		}
		if (result != nullptr) {
			*result = m_bits;
		}
		switch (m_status) {
			case Status::Canceled: return Result::Canceled;
			case Status::Deleted: return Result::Deleted;
			case Status::Set: break;
		}
		return Result::TimedOut;
	}

''')

# Set: release in queue order, each waiter's clear applied before the next is tested.
rep('''	m_bits |= bits;

	m_cond_var.SignalAll();
}
''', '''	m_bits |= bits;

	if (Bc5EvfSetTime0448()) { // exp 0448 (tag ef448): in queue order, a released waiter's clear before the next test
		for (auto it = m_ef448_queue.begin(); it != m_ef448_queue.end();) {
			Ef448Waiter* w = *it;
			if (!((w->wait == WaitMode::And && (m_bits & w->bits) == w->bits) || (w->wait == WaitMode::Or && (m_bits & w->bits) != 0))) {
				++it;
				continue;
			}
			w->result = m_bits;
			switch (w->clear) {
				case ClearMode::All: m_bits = 0; break;
				case ClearMode::Bits: m_bits &= ~w->bits; break;
				case ClearMode::None: break;
			}
			w->released = true;
			it          = m_ef448_queue.erase(it);
		}
	}

	m_cond_var.SignalAll();
}
''')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkef448: eventFlag.cpp', hashlib.md5(out).hexdigest()[:8])
