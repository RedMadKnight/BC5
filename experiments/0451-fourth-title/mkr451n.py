# BC5 exp 0451 (tag ea451): NpEntitlementAccess answers add-on queries from the add-ons present at run time, not from
# KytyPlus's three fixed labels.
# usage: python3 -I mkr451n.py <src/libs/libNet.cpp of kit u1, fb749799> <out>
# KytyPlus's LibNpEntitlementAccess lists three fixed add-on labels (one other game's) as installed for every title, in
# GetAddcontEntitlementInfoList and GetAddcontEntitlementInfo, while sceAppContentAddcontMount answers DRM_NO_ENTITLEMENT
# for every label. A title that believes the list and mounts one fails.
# BC5_0451_NPEA_REAL (std::getenv: lean too; on unless "0"): the add-ons are the subdirectories of "addcont" beside the
# title's /app0 directory (its host path's parent), one per entitlement label (a name of 1 to 16 characters), sorted by
# label, package type 3 and download status 4 (installed), as the table had. They are read once, at the first query. No
# such directory, the case of every package run: no add-on (hit_num 0, NO_ENTITLEMENT for any label), as AddcontMount
# says. "0": the old table. The table and the word leave after acceptance.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""#include "kernel/eventQueue.h" // experiment 0401 series e5: Http2's user event (KS01)
""", """#include "kernel/eventQueue.h" // experiment 0401 series e5: Http2's user event (KS01)
#include "kernel/fileSystem.h" // exp 0451 (tag ea451): the title's /app0 on the host
""")
sub("""#include <cstring>
#include <map>
""", """#include <cstring>
#include <filesystem> // exp 0451 (tag ea451)
#include <algorithm>  // exp 0451 (tag ea451)
#include <map>
""")
sub("""static int KYTY_SYSV_ABI NpEntitlementAccessInitialize(
""", """// exp 0451 (tag ea451): see mkr451n.py. BC5_0451_NPEA_REAL, on unless "0".
static bool Ea451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_NPEA_REAL");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ea451): BC5_0451_NPEA_REAL=%d (%s)\\n", b ? 1 : 0,
		             b ? "add-on entitlements from the addcont directory beside /app0" : "off: KytyPlus's fixed add-on list");
		return b;
	}();
	return v;
}
static const std::vector<NpEntitlementAccessAddcontEntitlementInfo>& Ea451List() {
	static const std::vector<NpEntitlementAccessAddcontEntitlementInfo> v = [] {
		std::vector<NpEntitlementAccessAddcontEntitlementInfo> r;
		const std::filesystem::path app0 = LibKernel::FileSystem::GetRealFilename("/app0/.").parent_path();
		const std::filesystem::path dir  = app0.parent_path() / "addcont";
		std::error_code             ec;
		for (std::filesystem::directory_iterator it(dir, ec), end; !ec && it != end; it.increment(ec)) {
			std::error_code ec2;
			if (!it->is_directory(ec2)) continue;
			const std::string name = it->path().filename().string();
			if (name.empty() || name.size() > 16) continue;
			NpEntitlementAccessAddcontEntitlementInfo info {};
			std::memcpy(info.entitlement_label.data, name.data(), name.size());
			info.package_type    = 3;
			info.download_status = 4;
			r.push_back(info);
		}
		std::sort(r.begin(), r.end(), [](const auto& a, const auto& b) { return std::strncmp(a.entitlement_label.data, b.entitlement_label.data, sizeof(a.entitlement_label.data)) < 0; });
		std::fprintf(stderr, "[bc5] exp 0451 (tag ea451): %zu add-on entitlements in %s\\n", r.size(), dir.string().c_str());
		return r;
	}();
	return v;
}

static int KYTY_SYSV_ABI NpEntitlementAccessInitialize(
""")
sub("""	*hit_num = static_cast<uint32_t>(sizeof(NP_ENTITLEMENT_ACCESS_ADDON_LIST) /
	                                 sizeof(NP_ENTITLEMENT_ACCESS_ADDON_LIST[0]));

	if (list != nullptr && list_num != 0) {
		memset(list, 0, sizeof(*list) * list_num);

		const auto copy_num = (list_num < *hit_num ? list_num : *hit_num);
		for (uint32_t i = 0; i < copy_num; i++) {
			list[i] = NP_ENTITLEMENT_ACCESS_ADDON_LIST[i];
		}
	}
""", """	if (Ea451On()) { // exp 0451 (tag ea451)
		const auto& real = Ea451List();
		*hit_num         = static_cast<uint32_t>(real.size());
		if (list != nullptr && list_num != 0) {
			memset(list, 0, sizeof(*list) * list_num);
			const auto copy_num = (list_num < *hit_num ? list_num : *hit_num);
			for (uint32_t i = 0; i < copy_num; i++) {
				list[i] = real[i];
			}
		}
		LOGF("\\t hit_num       = %" PRIu32 " (ea451)\\n", *hit_num);
		return 0;
	}

	*hit_num = static_cast<uint32_t>(sizeof(NP_ENTITLEMENT_ACCESS_ADDON_LIST) /
	                                 sizeof(NP_ENTITLEMENT_ACCESS_ADDON_LIST[0]));

	if (list != nullptr && list_num != 0) {
		memset(list, 0, sizeof(*list) * list_num);

		const auto copy_num = (list_num < *hit_num ? list_num : *hit_num);
		for (uint32_t i = 0; i < copy_num; i++) {
			list[i] = NP_ENTITLEMENT_ACCESS_ADDON_LIST[i];
		}
	}
""")
sub("""	memset(info, 0, sizeof(*info));

	for (const auto& entitlement: NP_ENTITLEMENT_ACCESS_ADDON_LIST) {
""", """	memset(info, 0, sizeof(*info));

	if (Ea451On()) { // exp 0451 (tag ea451)
		for (const auto& entitlement: Ea451List()) {
			if (strncmp(entitlement_label->data, entitlement.entitlement_label.data, sizeof(entitlement_label->data)) == 0) {
				*info = entitlement;
				return 0;
			}
		}
		return NP_ENTITLEMENT_ACCESS_ERROR_NO_ENTITLEMENT;
	}

	for (const auto& entitlement: NP_ENTITLEMENT_ACCESS_ADDON_LIST) {
""")
open(out, "wb").write(t.encode("utf-8"))
print("ea451: add-on entitlements from the addcont directory beside /app0")
