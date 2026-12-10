# BC5 exp 0451 (tag fx452): u29x's backend, applied to direct.cpp after mkip451b.py.
# usage: python3 -I mkfx452b.py <direct.cpp after mkip451b.py> <out>
# Why (u29w): all 189 hung waves are FATAL_HALT with TRAPSTS 0x40000100 at the BVH stack pushes whose code still holds
# the console's flat-aperture literal 0x70000000 (F249/F908's class). The program is bound by a LOAD_SH_REG_INDEX pair
# table in piece 151 of the hung dcb, which the CP reaches through REWINDs whose VALID was already set at the submit.
# The backend copies such a tail into the job inline, but the host's submit walk (fp439 over ib_chain::collect) does
# not follow REWIND (0x59), and fx451 sees only continuations whose VALID comes after the submit. So no program in a
# job past its first REWIND was ever rewritten: the sixth "path the rewrite does not reach" (F908's class).
#   fx452: just before the kernel submit, the job's copy as the CP will run it (piece 0, then every piece in copy
#   order; a piece run in place as the title's words) goes to the host's weak hook bc5_fx452_job(words, n), which walks
#   it with fp439's decode and rewrites every program not yet rewritten (BC5_0451_FA_JOB=1 in the host, off by default).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("inline bool build(Rec &rec) {\n",
    "extern \"C\" __attribute__((weak)) void bc5_fx452_job(const std::uint32_t *w, std::size_t n); // exp 0451 (tag fx452): the host's\n"
    "inline bool build(Rec &rec) {\n")
sub("    if (comp && lo451::on()) lo451::before(ib.data(), ib.size(), static_cast<int>(ring)); // exp 0451 (tag lo451)\n",
    """    if (rc451::bc5_fx452_job != nullptr) { // exp 0451 (tag fx452): the whole job as the CP will run it, REWIND tails included
        std::vector<std::uint32_t> jw;
        for (std::size_t k = 0; k < pieces.size(); ++k) {
            if (k < inplace.size() && inplace[k] != 0) {
                const std::size_t at = jw.size();
                jw.resize(at + pieces[k].n);
                if (pieces[k].n > 0xfffffu || !pi451::read_safe(pieces[k].src, pieces[k].n, jw.data() + at)) jw.resize(at);
            } else {
                const std::size_t m = k == 0 ? main_n : pieces[k].padded;
                jw.insert(jw.end(), dst + pieces[k].off, dst + pieces[k].off + m);
            }
        }
        rc451::bc5_fx452_job(jw.data(), jw.size());
    }
    if (comp && lo451::on()) lo451::before(ib.data(), ib.size(), static_cast<int>(ring)); // exp 0451 (tag lo451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("fx452b: every job's copy (REWIND tails included) goes to the host's flat-aperture walk before the submit")
