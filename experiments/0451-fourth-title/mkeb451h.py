# BC5 exp 0451 (tag eb451): u29o's bc5LleAgc part, after mkgr451h.py (normal and lean).
# usage: python3 -I mkeb451h.py <src/libs/bc5LleAgc.cpp after mkgr451h.py> <out>
# BC5_0451_EXIT_BOUND=1 (default off): a SIGTERM or SIGINT ends the process at most 15 s after the signal. In u29m the
# emulator ignored TERM: pl439's exit thread ran the exit drain, which waits for every GPU job, and the hung job never
# ended. With the bound a watchdog thread, started before the drain, prints a line and calls _Exit(75) if the drain has
# not returned by then. The drain is unchanged otherwise.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""				while (read(g_pl_efd, &v, sizeof v) != static_cast<ssize_t>(sizeof v)) {}
				pl439_exit_drain();
""", """				while (read(g_pl_efd, &v, sizeof v) != static_cast<ssize_t>(sizeof v)) {}
				{ // exp 0451 (tag eb451): BC5_0451_EXIT_BOUND, see mkeb451h.py (off unless "1")
					const char* e = std::getenv("BC5_0451_EXIT_BOUND");
					if (e != nullptr && e[0] == '1' && e[1] == 0) {
						std::fprintf(stderr, "[bc5] exp 0451 (tag eb451): signal %d: the exit drain has 15 s\\n", static_cast<int>(v));
						std::thread([] {
							std::this_thread::sleep_for(std::chrono::seconds(15));
							std::fprintf(stderr, "[bc5] exp 0451 (tag eb451): the exit drain did not end within 15 s of the signal (a GPU job that never ends): exit 75\\n");
							std::fflush(nullptr);
							std::_Exit(75);
						}).detach();
					}
				}
				pl439_exit_drain();
""")
open(out, "wb").write(t.encode("utf-8"))
print("eb451h: SIGTERM/SIGINT end the process within 15 s (BC5_0451_EXIT_BOUND=1)")
