# To remove at the next cleanup (not during a series; listed 11-28)

- `~/bc5-work/d19/export/backend/include/bc5/job_arena_fix.hpp` (11-01), with its test `tests/job_arena_fix_test.cpp` and
  their lines in the export's `CMakeLists.txt`.
  - main removed JobArenaFix on 11-17, and nothing in the live KytyPlus tree includes the header.
  - The file holds a quoted title id, which `cknb439.sh idgrep` reports on the live tree.
  - The export is a copy that the private builds read their backend units from. Remove the three together, or
    regenerate the export from main.
