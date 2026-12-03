// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0439 (tag decov439, 11-28; plan (c)'s first measured step, PLAN-C-shader-use.md): decoder coverage of the titles'
// shader programs, off the emulator (CPU only). Each input file is one program as BC5_DIRECT_SHADER_DUMP wrote it (64 KiB
// from the program's start); the code is taken up to its first s_endpgm (SOPP 0xbf810000).
// Per program: decoded by KytyPlus's Decoder::DecodeProgram (graphics/shader/recompiler/decompiler), the instructions it
// marks Unknown or Unsupported, and every store or atomic with the provenance of its resource by plan (c)'s rule as written:
//   user    the resource's SGPRs are user data (read before any write in the program)
//   table1  loaded by s_load / s_buffer_load from a user-data pointer at a constant offset
//   table2  loaded from a pointer that was itself loaded so (two levels, constant offsets)
//   other   anything else: computed (an SGPR written by ALU work, v_readfirstlane, a non-constant offset): bindless or computed
//   flat    a global / flat / scratch store or atomic: the address is in VGPRs; (c) cannot name it
// The pass is linear (program order, no control flow): the rule on paper, not a compiler.
//   decov439 <title label> <file.bin> [...]       one line per program, then the title's totals
// DECOV439_DETAIL=1 (11-29, the top session's questions): each program's stage guessed from its exports (EXP to MRT 0-9:
// "ps"; to a position or parameter only: "vs/gs"; no export: "noexp", which is compute, hull or the ES/LS stages), then
// per stage the programs, those with a write and the writes by class; every write opcode by name and class; every
// unknown or unsupported instruction by family and opcode number with one raw word (a MUBUF/MTBUF/MIMG/FLAT one could
// be a store the rule misses). EXP and DS (LDS) instructions are never counted as writes.
#include "graphics/shader/recompiler/decompiler/ShaderDecoder.h"

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <vector>

namespace D = Libs::Graphics::ShaderRecompiler::Decoder;

namespace {
enum class Src : int { unknown, user, table1, table2, other };
struct Sg {
	Src      src   = Src::unknown; // unknown = never written yet (so user data, if read)
	uint32_t base  = 0;            // user: its SGPR; tableN: the user SGPR of the first pointer
	uint32_t off   = 0;            // tableN: the constant byte offset of the last load
	bool     wrote = false;
};
struct Totals {
	uint64_t programs = 0, decoded = 0, with_unknown = 0, unknown_insts = 0, with_writes = 0;
	uint64_t writes[6] = {};      // by Src (0 unused) and [5] flat
	uint64_t progs_all_named = 0; // programs whose every store/atomic is user/table1/table2
};
const char* kName[] = {"?", "user", "table1", "table2", "other", "flat"};

bool is_write(const D::Instruction& in) {
	const std::string n = D::OpcodeToString(in.opcode);
	return n.find("store") != std::string::npos || n.find("atomic") != std::string::npos; // the decoder's names are snake case, "buffer_store_dword"
}
uint32_t smem_dwords(const D::Instruction& in) {
	const std::string n = D::OpcodeToString(in.opcode);
	for (const uint32_t k: {16u, 8u, 4u, 2u})
		if (n.find("x" + std::to_string(k)) != std::string::npos) return k;
	return 1;
}
} // namespace

int main(int argc, char** argv) {
	if (argc < 3) {
		std::fprintf(stderr, "usage: decov439 <title label> <file.bin> [...]\n");
		return 2;
	}
	Totals t;
	const bool detail = std::getenv("DECOV439_DETAIL") != nullptr;
	struct StageT {
		uint64_t programs = 0, with_writes = 0, writes[6] = {};
	};
	std::map<std::string, StageT>                           stages;
	std::map<std::pair<std::string, std::string>, uint64_t> wops; // (stage, "opcode / class") -> count
	std::map<std::string, std::pair<uint64_t, uint32_t>>     unkh; // "family opcode_id" -> count, a raw word
	for (int a = 2; a < argc; a++) {
		FILE* f = std::fopen(argv[a], "rb");
		if (f == nullptr) continue;
		std::vector<uint32_t> w(16384);
		const size_t          n = std::fread(w.data(), 4, w.size(), f);
		std::fclose(f);
		w.resize(n);
		size_t end = 0;
		while (end < w.size() && w[end] != 0xbf810000u) end++;
		if (end == w.size()) {
			std::printf("%s: no s_endpgm in %zu dwords\n", argv[a], w.size());
			t.programs++;
			continue;
		}
		t.programs++;
		D::Program   p;
		std::string  err;
		const bool   ok = D::DecodeProgram(std::span<const uint32_t>(w.data(), end + 1), p, &err);
		if (!ok) {
			std::printf("%s: %zu dwords: NOT decoded: %s\n", argv[a], end + 1, err.c_str());
			continue;
		}
		t.decoded++;
		Sg       s[128];
		uint64_t unk = 0, cls[6] = {};
		bool     exp_mrt = false, exp_other = false;
		for (const auto& in: p.instructions)
			if (in.family == D::Family::EXP) (in.exp.target <= 9 ? exp_mrt : exp_other) = true;
		const std::string stage = exp_mrt ? "ps" : (exp_other ? "vs/gs" : "noexp");
		for (const auto& in: p.instructions) {
			if (in.opcode == D::Opcode::Unknown || in.opcode == D::Opcode::Unsupported) {
				unk++;
				auto& u = unkh[D::FamilyToString(in.family) + " " + std::to_string(in.opcode_id) + (in.opcode == D::Opcode::Unsupported ? " (unsupported)" : "")];
				if (u.first++ == 0) u.second = in.word;
			}
			const auto sg_of = [&](const D::Operand& o, Src& src, uint32_t& base, uint32_t& off) {
				if (o.kind != D::OperandKind::Sgpr || o.reg >= 128) { src = Src::other; return; }
				const Sg& g = s[o.reg];
				if (!g.wrote) { src = Src::user; base = o.reg; off = 0; return; }
				src = g.src; base = g.base; off = g.off;
			};
			if (in.family == D::Family::SMEM && in.dst.kind == D::OperandKind::Sgpr) { // a scalar load: what it loads from
				Src      ps = Src::other;
				uint32_t pb = 0, po = 0;
				sg_of(in.src0, ps, pb, po);
				const bool const_off = in.src1.kind == D::OperandKind::Null || in.src1.kind == D::OperandKind::Unknown ||
				                       in.src1.kind == D::OperandKind::LiteralConstant || in.src1.kind == D::OperandKind::IntegerInlineConstant;
				Src ns = Src::other;
				if (const_off && ps == Src::user) ns = Src::table1;
				else if (const_off && ps == Src::table1) ns = Src::table2;
				for (uint32_t k = 0; k < smem_dwords(in) && in.dst.reg + k < 128; k++) s[in.dst.reg + k] = {ns, pb, in.offset + 4 * k, true};
				continue;
			}
			if ((in.family == D::Family::MUBUF || in.family == D::Family::MTBUF || in.family == D::Family::MIMG) && is_write(in)) {
				Src      rs = Src::other;
				uint32_t rb = 0, ro = 0;
				sg_of(in.src1, rs, rb, ro);
				cls[static_cast<int>(rs)]++;
				wops[{stage, D::OpcodeToString(in.opcode) + " / " + kName[static_cast<int>(rs)]}]++;
				continue;
			}
			if (in.family == D::Family::FLAT && is_write(in)) {
				cls[5]++;
				wops[{stage, D::OpcodeToString(in.opcode) + " / flat"}]++;
				continue;
			}
			// any other instruction that writes an SGPR: copies keep the source, the rest are computed
			if (in.dst.kind == D::OperandKind::Sgpr && in.dst.reg < 128) {
				const std::string nm = D::OpcodeToString(in.opcode);
				if ((nm == "s_mov_b32" || nm == "s_mov_b64") && in.src0.kind == D::OperandKind::Sgpr && in.src0.reg < 128) {
					const uint32_t cnt = nm == "s_mov_b64" ? 2 : 1;
					for (uint32_t k = 0; k < cnt && in.dst.reg + k < 128; k++) {
						const Sg& g = s[in.src0.reg + k];
						s[in.dst.reg + k] = g.wrote ? g : Sg {Src::user, in.src0.reg + k, 0, true};
					}
				} else {
					const uint32_t cnt = (nm.find("b64") != std::string::npos || nm.find("u64") != std::string::npos) ? 2 : 1;
					for (uint32_t k = 0; k < cnt && in.dst.reg + k < 128; k++) s[in.dst.reg + k] = {Src::other, 0, 0, true};
				}
			}
		}
		const uint64_t writes = cls[1] + cls[2] + cls[3] + cls[4] + cls[5];
		if (unk != 0) { t.with_unknown++; t.unknown_insts += unk; }
		if (writes != 0) {
			t.with_writes++;
			if (cls[4] == 0 && cls[5] == 0) t.progs_all_named++;
		}
		for (int k = 1; k < 6; k++) t.writes[k] += cls[k];
		{
			auto& st = stages[stage];
			st.programs++;
			if (writes != 0) st.with_writes++;
			for (int k = 1; k < 6; k++) st.writes[k] += cls[k];
		}
		std::printf("%s: %zu dwords, %zu instructions, %llu unknown; writes: user %llu table1 %llu table2 %llu other %llu flat %llu; stage %s\n", argv[a], end + 1,
		            p.instructions.size(), static_cast<unsigned long long>(unk), static_cast<unsigned long long>(cls[1]), static_cast<unsigned long long>(cls[2]),
		            static_cast<unsigned long long>(cls[3]), static_cast<unsigned long long>(cls[4]), static_cast<unsigned long long>(cls[5]), stage.c_str());
	}
	std::printf("decov439 %s: %llu programs; decoded %llu; with an unknown/unsupported instruction %llu (%llu instructions); with a store or atomic %llu, of which "
	            "every write named by the rule %llu; writes: user %llu, table1 %llu, table2 %llu, other (bindless/computed) %llu, flat (address in VGPRs) %llu\n",
	            argv[1], static_cast<unsigned long long>(t.programs), static_cast<unsigned long long>(t.decoded), static_cast<unsigned long long>(t.with_unknown),
	            static_cast<unsigned long long>(t.unknown_insts), static_cast<unsigned long long>(t.with_writes), static_cast<unsigned long long>(t.progs_all_named),
	            static_cast<unsigned long long>(t.writes[1]), static_cast<unsigned long long>(t.writes[2]), static_cast<unsigned long long>(t.writes[3]),
	            static_cast<unsigned long long>(t.writes[4]), static_cast<unsigned long long>(t.writes[5]));
	if (detail) {
		for (const auto& [st, v]: stages)
			std::printf("decov439 %s stage %s: %llu programs, %llu with a write; writes: user %llu, table1 %llu, table2 %llu, other %llu, flat %llu\n", argv[1], st.c_str(),
			            static_cast<unsigned long long>(v.programs), static_cast<unsigned long long>(v.with_writes), static_cast<unsigned long long>(v.writes[1]),
			            static_cast<unsigned long long>(v.writes[2]), static_cast<unsigned long long>(v.writes[3]), static_cast<unsigned long long>(v.writes[4]),
			            static_cast<unsigned long long>(v.writes[5]));
		for (const auto& [k, n]: wops)
			std::printf("decov439 %s write opcode: stage %s: %s: %llu\n", argv[1], k.first.c_str(), k.second.c_str(), static_cast<unsigned long long>(n));
		for (const auto& [k, v]: unkh)
			std::printf("decov439 %s unknown: %s: %llu (e.g. 0x%08x)\n", argv[1], k.c_str(), static_cast<unsigned long long>(v.first), v.second);
	}
	return 0;
}
