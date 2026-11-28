// stand-in for select_test.cpp's fakelib and pair cases (no Catch2 on the laptop)
#include "bc5/reimpl/select.hpp"
#include <cstdio>
#include <filesystem>
#include <fstream>
namespace fs = std::filesystem;
using namespace bc5::reimpl;
static int fails = 0;
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line %d: %s\n", __LINE__, #x); fails++; } } while (0)
static void touch(const fs::path &p) { fs::create_directories(p.parent_path()); std::ofstream(p) << "x"; }
int main() {
    fs::path t = fs::temp_directory_path() / "bc5-sel-mini";
    fs::remove_all(t);
    touch(t / "fakelib" / "libSceBar.sprx");
    CHECK(find_game_copy(t, "libSceBar").parent_path().filename() == "fakelib");
    CHECK(choose(nullptr, !find_game_copy(t, "libSceBar").empty()) == Choice::GameOwn);
    CHECK(!keeps_off_load(nullptr, !find_game_copy(t, "libSceBar").empty()));
    CHECK(choose("force", true) == Choice::Bc5Forced);
    touch(t / "sce_module" / "libSceBar.sprx");
    CHECK(find_game_copy(t, "libSceBar").parent_path().filename() == "sce_module");
    CHECK(choose_agc_pair(nullptr, false, nullptr, false) == Choice::Bc5Own);
    CHECK(choose_agc_pair(nullptr, true, nullptr, true) == Choice::GameOwn);
    CHECK(choose_agc_pair(nullptr, true, nullptr, false) == Choice::Bc5Own);
    CHECK(choose_agc_pair(nullptr, false, nullptr, true) == Choice::Bc5Own);
    CHECK(choose_agc_pair("0", true, nullptr, true) == Choice::OptedOut);
    CHECK(choose_agc_pair(nullptr, false, "0", false) == Choice::OptedOut);
    CHECK(choose_agc_pair("force", true, nullptr, true) == Choice::Bc5Forced);
    CHECK(choose_agc_pair(nullptr, true, "force", true) == Choice::Bc5Forced);
    CHECK(choose_agc_pair("0", true, "force", true) == Choice::OptedOut);
    fs::remove_all(t);
    std::printf("%s (%d failures)\n", fails ? "FAIL" : "PASS", fails);
    return fails != 0;
}
