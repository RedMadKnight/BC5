"""BC5 exp 0442 bake 2 (tag ft442, bake list C1-C3): the frame rate out of the window title.
    ft442.py <tree root>
window.cpp: UpdateTitle sets the title once, when the title is known (name, id, version, device); later calls return
at a flag test. KYTY_BC5_0442_TITLE_FPS=1 (normal build only, BC5_DIAG_ENV; the lean build has no reader and no rate
code) brings back the once-a-second rate. swapchain.cpp's per-present call stays (a bool test after the first).
Bytes in, bytes out; every edit exactly once."""
import hashlib, os, sys

root = sys.argv[1]
p = os.path.join(root, "src", "graphics", "presentation", "window", "window.cpp")
b = open(p, "rb").read()
assert hashlib.md5(b).hexdigest()[:8] == "ea5c54e1", hashlib.md5(b).hexdigest()[:8]
s = b.decode("utf-8")
assert s.count("\r\n") == s.count("\n"), "window.cpp: not all CRLF"
s = s.replace("\r\n", "\n")  # the file is CRLF throughout; edited as LF, written back as CRLF


def rep(a, c):
    global s
    n = s.count(a)
    assert n == 1, (a[:70], n)
    s = s.replace(a, c)


rep("void WindowContext::UpdateTitle() {\n\tstatic char title[128];\n",
    "void WindowContext::UpdateTitle() {\n"
    "\t// BC5 exp 0442 bake 2 (tag ft442, bake list C1-C3): the window title is set once, when the title is known (name,\n"
    "\t// id, version, device), not every second; the frame rate is on the OSD (KYTY_BC5_OSD_FPS) and in MangoHud.\n"
    "\t// KYTY_BC5_0442_TITLE_FPS=1 (normal build only) brings back the once-a-second rate in the title.\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic const bool title_fps = [] {\n"
    "\t\tconst char* e = BC5_DIAG_ENV(\"KYTY_BC5_0442_TITLE_FPS\");\n"
    "\t\treturn e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t}();\n"
    "#else\n"
    "\tstatic constexpr bool title_fps = false;\n"
    "#endif\n"
    "\tstatic bool title_set = false;\n"
    "\tif (title_set && !title_fps) {\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tstatic char title[128];\n")
rep("""	static constexpr auto build_type = "Unknown";
#endif

	const auto now       = Common::Timer::QueryPerformanceCounter();""", """	static constexpr auto build_type = "Unknown";
#endif

	if (!title_fps) {
		auto text = fmt::format(
		    "[{} | {}] {}{}{}{}{}{}[{}] [{}]", KYTY_BUILD_LABEL, build_type, (has_title ? title : ""),
		    (has_title ? ", " : ""), (has_title_id ? title_id : ""), (has_title_id ? ", " : ""),
		    (has_app_ver ? app_ver : ""), (has_app_ver ? " " : ""), device_name, processor_name);
		title_set = true;
#if defined(__APPLE__)
		RunOnMainThread([this, text = std::move(text)] { SDL_SetWindowTitle(window, text.c_str()); }, false);
#else
		SDL_SetWindowTitle(window, text.c_str());
#endif
		return;
	}
#ifndef BC5_LEAN
	const auto now       = Common::Timer::QueryPerformanceCounter();""")
rep("""	SDL_SetWindowTitle(window, fps.c_str());
#endif
}
""", """	SDL_SetWindowTitle(window, fps.c_str());
#endif
#endif // BC5_LEAN
}
""")
# the rate statics are used only in the normal build's fps path
rep("""	static uint64_t fps_start   = Common::Timer::QueryPerformanceCounter();
	static uint64_t frame_num   = 0;
	static uint64_t fps_frames  = 0;
	static double   current_fps = 0.0;
""", """#ifndef BC5_LEAN
	static uint64_t fps_start   = Common::Timer::QueryPerformanceCounter();
	static uint64_t frame_num   = 0;
	static uint64_t fps_frames  = 0;
	static double   current_fps = 0.0;
#endif
""")
out = s.replace("\n", "\r\n").encode("utf-8")
open(p, "wb").write(out)
print("ft442: window.cpp", hashlib.md5(out).hexdigest()[:8])
