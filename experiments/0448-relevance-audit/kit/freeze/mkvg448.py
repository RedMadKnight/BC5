#!/usr/bin/env python3
# BC5 exp 0448 (tag vg448), 2026-12-01: the freeze test build's second part (fz448b, FR448-RESULT-AND-NEXT.md section 12):
# the Vulkan side's memory OUT of the 512 MiB carve-out, behind one word, off by default.
#   BC5_0448_VULKAN_GTT=1 (off unless "1"; lean and normal): every allocation the KytyPlus Vulkan side makes through VMA
#     (GraphicContext::CreateBuffer and CreateImage, the stream buffers, the tiler's scratch buffers) is limited to the
#     memory types whose heap is NOT device-local (GTT), and the FSR upscaler's two images pick such a type in place of a
#     device-local one. On this board VRAM and GTT are the same GDDR6. The swapchain's images are RADV's and stay.
#     If the device has no such type, nothing changes (a line says so).
#   Normal build only, no word: one line per Vulkan allocation of 4 MiB or more (the first 64, then every 64th) naming
#     what it is, its size and its heap, and VMA's per-heap statistics 10 s and 60 s after the allocator's creation
#     (blocks, allocations, the process's usage and budget per heap; the count and bytes moved to GTT by the word).
# Usage: python3 mkvg448.py <dir with vma.cpp, streamBuffer.cpp, tiler.cpp, fsrUpscaler.cpp> (the kit's flat new/)
import os
import sys

assert len(sys.argv) == 2, 'usage: mkvg448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'vg448' not in raw, name + ': already applied'
    return raw, '\r\n' in raw, raw.replace('\r\n', '\n')


def save(name, s, crlf):
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, what, n=1):
    assert s.count(a) == n, '%s: found %d times, not %d' % (what, s.count(a), n)
    return s.replace(a, b)


# ---------------------------------------------------------------- vma.cpp: the word, the mask, the notes, the statistics
raw, crlf, s = load('vma.cpp')
s = rep(s, '#include <cstdlib>\n', '''#include <cstdlib>
#include <chrono>
#include <thread>

// exp 0448 (tag vg448): the Vulkan side's memory out of the carve-out (kit/freeze/mkvg448.py). Off unless the word is "1".
bool Bc5Vg448On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_VULKAN_GTT");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}

// the memory types whose heap is not device-local; 0 when there is none (then nothing is limited)
uint32_t Bc5Vg448Mask(VmaAllocator a) {
	if (a == nullptr || !Bc5Vg448On()) return 0;
	const VkPhysicalDeviceMemoryProperties* p = nullptr;
	vmaGetMemoryProperties(a, &p);
	uint32_t m = 0;
	for (uint32_t i = 0; p != nullptr && i < p->memoryTypeCount; i++)
		if ((p->memoryHeaps[p->memoryTypes[i].heapIndex].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) == 0) m |= 1u << i;
	return m;
}

static std::atomic<VmaAllocator> g_vg448_alloc {nullptr};
static std::atomic<uint64_t>     g_vg448_gtt_n {0}, g_vg448_gtt_bytes {0}, g_vg448_vram_n {0}, g_vg448_vram_bytes {0};

// every Vulkan allocation of the patched sites: counted; in the normal build the large ones are named
void Bc5Vg448Note(VmaAllocator a, const char* what, uint64_t bytes, uint32_t type, uint32_t w, uint32_t h, int fmt) {
	const VkPhysicalDeviceMemoryProperties* p = nullptr;
	if (a != nullptr) vmaGetMemoryProperties(a, &p);
	const bool vram = p != nullptr && type < p->memoryTypeCount &&
	                  (p->memoryHeaps[p->memoryTypes[type].heapIndex].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) != 0;
	(vram ? g_vg448_vram_n : g_vg448_gtt_n)++;
	(vram ? g_vg448_vram_bytes : g_vg448_gtt_bytes) += bytes;
#ifndef BC5_LEAN
	static std::atomic<uint64_t> big {0};
	if (bytes >= (4ull << 20)) {
		const uint64_t c = big++;
		if (c < 64 || (c & 63u) == 0)
			std::fprintf(stderr, "[bc5] exp 0448 (tag vg448): %s %ux%u fmt %d: %.1f MiB in memory type %u (%s); large allocation %llu\\n",
			             what, w, h, fmt, static_cast<double>(bytes) / 1048576.0, type, vram ? "VRAM" : "GTT",
			             static_cast<unsigned long long>(c + 1));
	}
#else
	(void)what; (void)w; (void)h; (void)fmt;
#endif
}

#ifndef BC5_LEAN
static void Bc5Vg448Stats(const char* when) {
	VmaAllocator a = g_vg448_alloc.load();
	if (a == nullptr) return;
	const VkPhysicalDeviceMemoryProperties* p = nullptr;
	vmaGetMemoryProperties(a, &p);
	VmaBudget b[VK_MAX_MEMORY_HEAPS] {};
	vmaGetHeapBudgets(a, b);
	std::fprintf(stderr, "[bc5] exp 0448 (tag vg448): VMA at %s: BC5_0448_VULKAN_GTT %s; allocations of the patched sites: VRAM %llu (%.1f MiB), GTT %llu (%.1f MiB)\\n",
	             when, Bc5Vg448On() ? "1" : "off", static_cast<unsigned long long>(g_vg448_vram_n.load()),
	             static_cast<double>(g_vg448_vram_bytes.load()) / 1048576.0, static_cast<unsigned long long>(g_vg448_gtt_n.load()),
	             static_cast<double>(g_vg448_gtt_bytes.load()) / 1048576.0);
	for (uint32_t h = 0; p != nullptr && h < p->memoryHeapCount; h++)
		std::fprintf(stderr, "[bc5] exp 0448 (tag vg448):   heap %u (%s, %.0f MiB): VMA blocks %u = %.1f MiB, allocations %u = %.1f MiB; process usage %.1f MiB of budget %.1f MiB\\n",
		             h, (p->memoryHeaps[h].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) != 0 ? "device-local" : "host",
		             static_cast<double>(p->memoryHeaps[h].size) / 1048576.0, b[h].statistics.blockCount,
		             static_cast<double>(b[h].statistics.blockBytes) / 1048576.0, b[h].statistics.allocationCount,
		             static_cast<double>(b[h].statistics.allocationBytes) / 1048576.0, static_cast<double>(b[h].usage) / 1048576.0,
		             static_cast<double>(b[h].budget) / 1048576.0);
}
#endif
''', 'the includes of vma.cpp')
s = rep(s, '''	const auto result = static_cast<vk::Result>(vmaCreateAllocator(&info, &allocator));
	if (result != vk::Result::eSuccess) {
		LOGF("vmaCreateAllocator failed: %s\\n", VulkanToString(result).c_str());
		return false;
	}
''', '''	const auto result = static_cast<vk::Result>(vmaCreateAllocator(&info, &allocator));
	if (result != vk::Result::eSuccess) {
		LOGF("vmaCreateAllocator failed: %s\\n", VulkanToString(result).c_str());
		return false;
	}
	g_vg448_alloc = allocator; // exp 0448 (tag vg448)
	if (Bc5Vg448On() && Bc5Vg448Mask(allocator) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag vg448): BC5_0448_VULKAN_GTT=1 but no memory type outside a device-local heap: nothing is moved\\n");
#ifndef BC5_LEAN
	std::thread([] {
		std::this_thread::sleep_for(std::chrono::seconds(10));
		Bc5Vg448Stats("10 s");
		std::this_thread::sleep_for(std::chrono::seconds(50));
		Bc5Vg448Stats("60 s");
	}).detach();
#endif
''', 'the allocator creation')
s = rep(s, '''	if (allocator == nullptr) {
		return;
	}
	vmaDestroyAllocator(allocator);''', '''	if (allocator == nullptr) {
		return;
	}
	g_vg448_alloc = nullptr; // exp 0448 (tag vg448): the statistics thread reads nothing after this
	vmaDestroyAllocator(allocator);''', 'the allocator destruction')
# CreateBuffer
s = rep(s, '''	alloc_info.preferredFlags =
	    static_cast<vk::MemoryPropertyFlags::MaskType>(buffer.memory.preferred_property);

	vk::Buffer::CType native_buffer = VK_NULL_HANDLE;''', '''	alloc_info.preferredFlags =
	    static_cast<vk::MemoryPropertyFlags::MaskType>(buffer.memory.preferred_property);
	if (const uint32_t m = Bc5Vg448Mask(allocator); m != 0) { // exp 0448 (tag vg448)
		alloc_info.memoryTypeBits = m;
		alloc_info.requiredFlags &= ~static_cast<VkMemoryPropertyFlags>(VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
		alloc_info.preferredFlags &= ~static_cast<VkMemoryPropertyFlags>(VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
	}

	vk::Buffer::CType native_buffer = VK_NULL_HANDLE;''', 'CreateBuffer')
s = rep(s, '''	buffer.buffer_size      = size;
	VulkanTrackAllocation(buffer.memory);''', '''	buffer.buffer_size      = size;
	VulkanTrackAllocation(buffer.memory);
	Bc5Vg448Note(allocator, "buffer", buffer.memory.allocation_info.size, buffer.memory.allocation_info.memoryType, 0, 0, 0); // exp 0448 (tag vg448)''', 'CreateBuffer note')
# CreateImage
s = rep(s, '''	alloc_info.requiredFlags = static_cast<vk::MemoryPropertyFlags::MaskType>(memory.property);
	alloc_info.preferredFlags =
	    static_cast<vk::MemoryPropertyFlags::MaskType>(memory.preferred_property);

	vk::Image::CType native_image = VK_NULL_HANDLE;''', '''	alloc_info.requiredFlags = static_cast<vk::MemoryPropertyFlags::MaskType>(memory.property);
	alloc_info.preferredFlags =
	    static_cast<vk::MemoryPropertyFlags::MaskType>(memory.preferred_property);
	if (const uint32_t m = Bc5Vg448Mask(allocator); m != 0) { // exp 0448 (tag vg448)
		alloc_info.memoryTypeBits = m;
		alloc_info.requiredFlags &= ~static_cast<VkMemoryPropertyFlags>(VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
		alloc_info.preferredFlags &= ~static_cast<VkMemoryPropertyFlags>(VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
	}

	vk::Image::CType native_image = VK_NULL_HANDLE;''', 'CreateImage')
s = rep(s, '''	memory.unique_id = VulkanNextMemoryUniqueId();
	VulkanTrackAllocation(memory);
	return true;''', '''	memory.unique_id = VulkanNextMemoryUniqueId();
	VulkanTrackAllocation(memory);
	Bc5Vg448Note(allocator, "image", memory.allocation_info.size, memory.allocation_info.memoryType, image_info.extent.width,
	             image_info.extent.height, static_cast<int>(image_info.format)); // exp 0448 (tag vg448)
	return true;''', 'CreateImage note')
save('vma.cpp', s, crlf)

# ---------------------------------------------------------------- streamBuffer.cpp
raw, crlf, s = load('streamBuffer.cpp')
s = rep(s, '#include <vk_mem_alloc.h>\n', '''#include <vk_mem_alloc.h>

uint32_t Bc5Vg448Mask(VmaAllocator a);                                                                   // exp 0448 (tag vg448), vma.cpp
void     Bc5Vg448Note(VmaAllocator a, const char* what, uint64_t bytes, uint32_t type, uint32_t w, uint32_t h, int fmt); // vma.cpp
''', 'streamBuffer includes')
s = rep(s, '''	                                     : VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;

	VmaAllocationInfo allocation_result {};''', '''	                                     : VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
	if (const uint32_t m = Bc5Vg448Mask(graphics.allocator); m != 0) { // exp 0448 (tag vg448)
		allocation_info.memoryTypeBits = m;
	}

	VmaAllocationInfo allocation_result {};''', 'streamBuffer allocation')
s = rep(s, '''	m_buffer->memory.type            = allocation_result.memoryType;''', '''	m_buffer->memory.type            = allocation_result.memoryType;
	Bc5Vg448Note(graphics.allocator, "stream buffer", allocation_result.size, allocation_result.memoryType, 0, 0, 0); // exp 0448 (tag vg448)''', 'streamBuffer note')
save('streamBuffer.cpp', s, crlf)

# ---------------------------------------------------------------- tiler.cpp
raw, crlf, s = load('tiler.cpp')
s = rep(s, '#include "graphics/host_gpu/vma.h"\n', '''#include "graphics/host_gpu/vma.h"

#include <vk_mem_alloc.h>
uint32_t Bc5Vg448Mask(VmaAllocator a); // exp 0448 (tag vg448), vma.cpp
''', 'tiler includes')
s = rep(s, '''	allocate.usage       = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
''', '''	allocate.usage       = VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
	allocate.memoryTypeBits = Bc5Vg448Mask(m_graphics.allocator); // exp 0448 (tag vg448): 0 (any type) unless the word
''', 'tiler allocation')
save('tiler.cpp', s, crlf)

# ---------------------------------------------------------------- fsrUpscaler.cpp: the two device-local image picks
raw, crlf, s = load('fsrUpscaler.cpp')
pick = '''			if ((mem_req.memoryTypeBits & (1u << i)) &&
			    (props.memoryTypes[i].propertyFlags & vk::MemoryPropertyFlagBits::eDeviceLocal)) {
				mem_alloc.memoryTypeIndex = i;
				break;
			}'''
s = rep(s, pick, '''			if ((mem_req.memoryTypeBits & (1u << i)) &&
			    (Bc5Vg448On() // exp 0448 (tag vg448): a type outside the device-local heaps
			         ? !static_cast<bool>(props.memoryHeaps[props.memoryTypes[i].heapIndex].flags & vk::MemoryHeapFlagBits::eDeviceLocal)
			         : static_cast<bool>(props.memoryTypes[i].propertyFlags & vk::MemoryPropertyFlagBits::eDeviceLocal))) {
				mem_alloc.memoryTypeIndex = i;
				break;
			}''', 'the FSR image picks', 2)
first = s.index('\n#include')
end = s.index('\n', s.rindex('\n#include', 0, s.index('Bc5Vg448On() //')) + 1)
s = s[:end + 1] + 'bool Bc5Vg448On(); // exp 0448 (tag vg448), vma.cpp\n' + s[end + 1:]
save('fsrUpscaler.cpp', s, crlf)
print('mkvg448: vma.cpp, streamBuffer.cpp, tiler.cpp, fsrUpscaler.cpp: BC5_0448_VULKAN_GTT (off unless "1") and the VMA lines')
