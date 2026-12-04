#!/usr/bin/env python3
# bake 0448f kitS3 (tag fk450; exp 0450, the early kernel-hold class L09): sceKernelReleaseFlexibleMemory as on the
# console. The console keeps a released range mapped and gives back only its budget; BC5 unmapped it (KernelMunmap:
# a CPU unmap and a GPU unmap, a page-table update with the title's jobs in flight, the shape of L09). Here:
# - FlexibleMemory keeps a list of released ranges (still mapped, CPU and GPU) and their total. The budget
#   (Available(), the Map checks) counts allocated minus released; the backing is unchanged.
# - Bc5FlexRelease0450(vaddr, len): a range wholly inside flexible blocks goes on the list; anything else is unmapped
#   as before (KernelMunmap). No header declares it (no header may change): the unit declares it (mkr450b.py).
# - Every FlexibleMemory::Unmap (the guest's munmap, a MAP_FIXED over it, the replace path) takes its overlap off the
#   list first, so a released range the guest unmaps or maps over is no longer counted twice.
# - KernelMapNamedFlexibleMemory: when the budget allows a map but the free backing does not (the backing is the
#   budget's size, and released ranges still hold theirs), the oldest released ranges are unmapped for real
#   (KernelMunmap, the full path) until the backing is there. The budget check before guarantees it is enough.
# With nothing released (BC5_0450_FLEX_KEEP=0 in the unit) every path is as before.
#   mkmem450.py <memory.cpp f1f0a72e> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'f1f0a72e', 'not the shared tree memory.cpp f1f0a72e'
s = raw.decode('utf-8', 'surrogateescape')
assert 'fk450' not in s


def T(x):  # four leading spaces -> one tab, line by line (the file is tab-indented)
    out = []
    for line in x.split('\n'):
        m = re.match(r'^((?:    )*)', line)
        out.append('\t' * (len(m.group(1)) // 4) + line[len(m.group(1)):])
    return '\n'.join(out)


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:90], s.count(a))
    s = s.replace(a, b)


# ---- the class: public entries, private list
rep(T(r'''    [[nodiscard]] const std::vector<AllocatedBlock>& GetBlocks() const { return m_a1p ? Bc5A1pList() : m_allocated; }
'''), T(r'''    [[nodiscard]] const std::vector<AllocatedBlock>& GetBlocks() const { return m_a1p ? Bc5A1pList() : m_allocated; }

    // exp 0450 (tag fk450): released ranges stay mapped; only their budget comes back (see Bc5FlexRelease0450)
    bool     Bc5FlexRelease(uint64_t vaddr, uint64_t size);
    bool     Bc5FlexOldestReleased(uint64_t* vaddr, uint64_t* size);
    void     Bc5FlexForget(uint64_t vaddr, uint64_t size);
    uint64_t Bc5FlexBackingFree();
'''))
rep(T(r'''    uint64_t                     m_allocated_total = 0;
    Common::Mutex                m_mutex;
'''), T(r'''    uint64_t                     m_allocated_total = 0;
    Common::Mutex                m_mutex;

    // exp 0450 (tag fk450): the released ranges in release order (vaddr, size), and their total; under m_mutex
    std::vector<std::pair<uint64_t, uint64_t>> m_fk_released;
    uint64_t                                   m_fk_released_total = 0;
    [[nodiscard]] uint64_t                     Bc5FkAvailable() const;
    void                                       Bc5FkTrim(uint64_t vaddr, uint64_t size);
'''))

# ---- the budget: allocated minus released (Map, Bc5A1pMap, Available)
rep('(Size() >= m_allocated_total ? Size() - m_allocated_total : 0)', 'Bc5FkAvailable() /* exp 0450 (tag fk450) */', 3)

# ---- every Unmap takes its overlap off the list
U = '                           uint64_t* host_vaddr_to_release) {\n'  # continuation spaces kept
rep(U + T(r'''    EXIT_IF(gpu_mode == nullptr);

    Common::LockGuard lock(m_mutex);
'''), U + T(r'''    EXIT_IF(gpu_mode == nullptr);

    Common::LockGuard lock(m_mutex);
    Bc5FkTrim(vaddr, size); // exp 0450 (tag fk450)
'''))

# ---- the members' definitions, after Available()
rep(T(r'''
void PooledMemory::AddFreeUnlocked(uint64_t start, uint64_t size) {'''), T(r'''
// exp 0450 (tag fk450): see mkmem450.py.
uint64_t FlexibleMemory::Bc5FkAvailable() const {
    const uint64_t used = m_allocated_total - std::min(m_fk_released_total, m_allocated_total);
    return Size() >= used ? Size() - used : 0;
}

void FlexibleMemory::Bc5FkTrim(uint64_t vaddr, uint64_t size) {
    if (m_fk_released.empty()) {
        return;
    }
    const uint64_t                             end = vaddr + size;
    std::vector<std::pair<uint64_t, uint64_t>> kept;
    kept.reserve(m_fk_released.size() + 1);
    for (const auto& [rv, rs]: m_fk_released) {
        const uint64_t re = rv + rs;
        if (re <= vaddr || end <= rv) {
            kept.emplace_back(rv, rs);
            continue;
        }
        const uint64_t os = std::max(vaddr, rv);
        const uint64_t oe = std::min(end, re);
        m_fk_released_total -= std::min(m_fk_released_total, oe - os);
        if (rv < os) {
            kept.emplace_back(rv, os - rv);
        }
        if (oe < re) {
            kept.emplace_back(oe, re - oe);
        }
    }
    m_fk_released = std::move(kept);
}

bool FlexibleMemory::Bc5FlexRelease(uint64_t vaddr, uint64_t size) {
    Common::LockGuard lock(m_mutex);
    const uint64_t    end     = vaddr + size;
    uint64_t          covered = 0;
    auto              count   = [&](const AllocatedBlock& b) {
        const uint64_t be = b.map_vaddr + b.map_size;
        if (be > vaddr && b.map_vaddr < end) {
            covered += std::min(end, be) - std::max(vaddr, b.map_vaddr);
        }
    };
    if (m_a1p) {
        for (auto it = Bc5A1pFirstEndingAfter(vaddr); it != m_a1p_allocated.end() && it->second.map_vaddr < end; ++it) {
            count(it->second);
        }
    } else { // sorted by map_vaddr, no two overlapping
        auto it = std::lower_bound(m_allocated.begin(), m_allocated.end(), vaddr,
                                   [](const AllocatedBlock& b, uint64_t v) { return b.map_vaddr + b.map_size <= v; });
        for (; it != m_allocated.end() && it->map_vaddr < end; ++it) {
            count(*it);
        }
    }
    if (covered != size) {
        return false;
    }
    Bc5FkTrim(vaddr, size); // released twice: counted once
    m_fk_released.emplace_back(vaddr, size);
    m_fk_released_total += size;
    return true;
}

bool FlexibleMemory::Bc5FlexOldestReleased(uint64_t* vaddr, uint64_t* size) {
    Common::LockGuard lock(m_mutex);
    if (m_fk_released.empty()) {
        return false;
    }
    *vaddr = m_fk_released.front().first;
    *size  = m_fk_released.front().second;
    return true;
}

void FlexibleMemory::Bc5FlexForget(uint64_t vaddr, uint64_t size) {
    Common::LockGuard lock(m_mutex);
    Bc5FkTrim(vaddr, size);
}

uint64_t FlexibleMemory::Bc5FlexBackingFree() {
    Common::LockGuard lock(m_mutex);
    return Size() >= m_allocated_total ? Size() - m_allocated_total : 0;
}

void PooledMemory::AddFreeUnlocked(uint64_t start, uint64_t size) {'''))

# ---- the map: backing short while the budget is not
rep(T(r'''    if (!g_flexible_memory->Map(out_addr, len, prot, mode, gpu_mode, name)) {
'''), T(r'''    // exp 0450 (tag fk450): the budget allows len but the free backing does not: the oldest released ranges (still
    // mapped, their budget already given back) are unmapped for real until it does; the list loses each one either way
    for (uint64_t rv = 0, rs = 0;
         g_flexible_memory->Bc5FlexBackingFree() < len && g_flexible_memory->Bc5FlexOldestReleased(&rv, &rs);) {
        (void)KernelMunmap(rv, rs);
        g_flexible_memory->Bc5FlexForget(rv, rs);
    }
    if (!g_flexible_memory->Map(out_addr, len, prot, mode, gpu_mode, name)) {
'''))

# ---- the entry the unit calls
rep(T(r'''    return bc5_ff_result;
}
static int Bc5Ff_KernelMunmap(uint64_t vaddr, size_t len) {
'''), T(r'''    return bc5_ff_result;
}
// exp 0450 (tag fk450): sceKernelReleaseFlexibleMemory as on the console. The range stays mapped for the CPU and the GPU;
// only its budget comes back. Called by the unit's ReleaseFlexibleMemory under BC5_0450_FLEX_KEEP; no header declares
// it. A range that is not wholly flexible-mapped is unmapped as before.
int Bc5FlexRelease0450(uint64_t vaddr, size_t len) {
    constexpr uint64_t PAGE_SIZE = 0x4000; // the guest page, as the file's other entries define it locally
    {
        std::lock_guard<std::recursive_mutex> lock(g_memory_operation_mutex);
        if (g_flexible_memory != nullptr && len != 0 && (vaddr & (PAGE_SIZE - 1)) == 0 && (len & (PAGE_SIZE - 1)) == 0 &&
            UINT64_MAX - vaddr >= len && g_flexible_memory->Bc5FlexRelease(vaddr, len)) {
            return OK;
        }
    }
    return KernelMunmap(vaddr, len);
}
static int Bc5Ff_KernelMunmap(uint64_t vaddr, size_t len) {
'''))

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkmem450:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
