import sys
p, q = sys.argv[1], sys.argv[2]
s = open(p, 'rb').read().decode('utf-8')
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("""FINAL = 'mca1_sv' not in src  # the after-acceptance form (mkmca_final_backend.py) has no switch variables
assert not FINAL or 'struct Survey {' in src, 'direct.cpp is neither the test form nor the final form'
""", """# Which form is this? The test form has the switch variables; the after-acceptance form (mkmca_final_backend.py, any
# choice of cuts) has none; the original file is taken too, so that its hash is made by the same program.
TEST = 'mca1_sv' in src
F4 = not TEST and 'struct Survey {' in src        # proposal 4 baked
F3 = not TEST and 'const bool main_direct = ' in src  # proposal 3 baked
""")
rep("ANON = cut('// One walk over a buffer `src` and its filtered copy `out`' if FINAL else '// Which type-3 packets of `src` survived the filter into `dst`', '''    int depth = 0;",
    "ANON = cut('// One walk over a buffer `src` and its filtered copy `out`' if F4 else '// Which type-3 packets of `src` survived the filter into `dst`', '''    int depth = 0;")
rep("""ANY = ('(!impl_->gc_nocopy || (sv.plain ? sv.any_checked : indirect_check::any_checked(main_out, comp)))' if FINAL
       else '(!impl_->gc_nocopy || mca1_any_checked(mca1_sv, main_out, comp))')
""", """ANY = ('(!impl_->gc_nocopy || mca1_any_checked(mca1_sv, main_out, comp))' if TEST
       else '(!impl_->gc_nocopy || (sv.plain ? sv.any_checked : indirect_check::any_checked(main_out, comp)))' if F4
       else '(!impl_->gc_nocopy || indirect_check::any_checked(main_out, comp))')
""")
rep("""C = cut('    // The main buffer goes from its vector straight to the scratch (below)' if FINAL
        else '    // kit mca1 (BC5_MCA_ONE_COPY): the main buffer stays in its vector', '    if (ib_cut != 0) {')
Dblk = cut('    // Sequential copies into the uncached scratch (MTYPE_UC, F25), front to back; nothing reads it back.\n' if FINAL
           else '    if (mca1_direct) { // kit mca1 (BC5_MCA_ONE_COPY)\n', '    r.prep_copy_ms += now_ms() - t_phase;\n', True)
""", """C = cut('    // kit mca1 (BC5_MCA_ONE_COPY): the main buffer stays in its vector' if TEST
        else '    // The main buffer goes from its vector straight to the scratch (below)' if F3
        else '    for (std::size_t i = 0; i < pro; ++i) dst[i] = pro_v[i];\n', '    if (ib_cut != 0) {')
Dblk = cut('    if (mca1_direct) { // kit mca1 (BC5_MCA_ONE_COPY)\n' if TEST
           else '    // Sequential copies into the uncached scratch (MTYPE_UC, F25), front to back; nothing reads it back.\n' if F3
           else '    // One sequential copy into the uncached scratch (MTYPE_UC, F25); nothing reads it back.\n', '    r.prep_copy_ms += now_ms() - t_phase;\n', True)
""")
open(p, 'wb').write(s.encode('utf-8'))
t = open(q, 'rb').read().decode('utf-8')
a = "    assert 'checked_packet' not in s and 'struct Survey' not in s and 'exp 0367\'s C1' not in s, rel + ': already applied'\n"
assert t.count(a) == 1
t = t.replace(a, "    assert 'checked_packet' not in s and 'struct Survey' not in s and 'exp 0367\'s C1' not in s and 'const bool main_direct = ' not in s, rel + ': already applied'\n")
open(q, 'wb').write(t.encode('utf-8'))
