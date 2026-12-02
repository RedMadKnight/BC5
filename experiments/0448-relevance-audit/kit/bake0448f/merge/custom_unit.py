def c1(S, B, P):  # the includes: shared's paf448 include, then priv's block (which repeats shared's other includes)
    return [S[0]] + P


def c7(S, B, P):  # a field each
    return S + P


def c10(S, B, P):  # the fault path: shared's rule (a record, no reopen; bake 0448a) under priv's exit-drain guard
    rec = S[0].strip()
    return ['\t\tif (g_pl_exit.load()) { // exp 0439 (tag pl439e): the exit drain owns the end; a timeout during it is not a fault record',
            '\t\t\tstatic std::atomic<uint64_t> n_pe {0};',
            '\t\t\tif (n_pe++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pl439e): a fence timeout during the exit drain: no fault record (the drain ends the run)\\n");',
            '\t\t} else {',
            '\t\t\t' + rec,
            '\t\t}']


def c11(S, B, P):  # shared's queue types (bake 0448a removed g_recovering), then priv's job-record helpers; g_recovering stays declared for priv's readers and is never set
    return S + P


def c13(S, B, P):  # priv's marks with shared's condition (no recovery flag is ever set)
    return ['\t\tif (g_cq_fences.load() >= max_in_flight) xw_mark("the 24-fence cap"); // exp 0439 (tag xw439)', S[0], '\t\txw_mark(nullptr);']


def c16(S, B, P):  # priv's dc439 entry points (dp113's present wait) plus shared's fm448 ones (index_plain, describe)
    out = []
    i_plain = next(i for i, l in enumerate(P) if l.startswith('extern "C" int bc5_dc439_plain(uint64_t data)'))
    a = next(i for i, l in enumerate(S) if l.startswith('// exp 0448 (tag fm448): the mark as judged'))
    b = next(i for i, l in enumerate(S) if l.startswith('extern "C" int bc5_dc439_plain(uint64_t data)'))
    out = P[:i_plain] + S[a:b] + P[i_plain:]
    j_else = max(i for i, l in enumerate(out) if l == '#else')
    stubs = [l for l in S[S.index('#else') + 1:] if 'fm448' in l or 'bc5_dc439_describe' in l or l.startswith('\tif (out != nullptr') or l == '}']
    stubs = [S[k] for k in range(S.index('#else') + 1, len(S)) if S[k] != '#endif' and ('index_plain' in S[k] or 'describe' in S[k] or S[k].startswith('\tif (out') or (S[k] == '}' and 'describe' in S[k - 2]))]
    out = out[:j_else + 1] + stubs + out[j_else + 1:]
    return out


CUSTOM = {1: c1, 7: c7, 10: c10, 11: c11, 13: c13, 16: c16}
