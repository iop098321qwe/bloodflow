# Testing Blood with BloodFlow

## Reproduce the checks

From the project root on Linux with Blood 0.0.25, Git, Clang 16+, npm,
tmux, Lazygit and Python 3.11 or newer:

```sh
npm ci
blood pkg fetch
npm test
npm run benchmark:scale
npm run benchmark:refresh
```

`npm test` runs Blood tests, checks all code, lints, builds the executable
and runs the external integration tests. Run `blood test` on its own while
editing. It can skip code that the tests do not reach.

After building, run `python3 tests/compatibility.py /path/to/previous` with
a verified previous BloodFlow executable. Optionally pass the candidate
executable as a second argument. The harness runs both binaries on the
same disposable checkouts and compares stdout, stderr and exit codes.
It compares the older default table to both the default and `--cli`, and
checks `--json` separately. Help, diagnostics from `--doctor` and version
strings intentionally vary across releases.

The Arch build extracts the portable archive and runs the integration
suite against that executable. Repeat it using the corresponding source
tree (including the matching Blood manifest) and a trusted executable:

```sh
python3 tests/integration.py --binary /path/to/extracted/bloodflow
```

For a pre-release rehearsal, the archived source and executable share the
candidate version. The development checkout still reports the last release.
Use the extracted source for this check to avoid a version mismatch.

`npm run benchmark` uses 100 repositories. `npm run benchmark:scale` builds
once and runs the four sizes below. To measure other sizes with an existing
binary, use `python3 tests/benchmark.py --runs 5 100 500`. The script checks
every path in order and compares each JSON result with the first scan.

Commit `3558196` contains the CLI and concurrent scanner. Commit `44089b3`
adds the dashboard and tmux launcher.

## What to check

1. Discovery: nested checkouts, submodules, linked worktrees, overlapping
   roots, exclusions, inaccessible paths and a symlink cycle.
2. Git: staged renames, untracked files, detached and unborn branches,
   local divergence, a deleted upstream and an unchanged index after a
   scan. A stalled Git child must exit after the ten-second deadline.
3. CLI: check the default table with and without a terminal, JSON fields,
   `--version`, `--doctor`, filters, sorting and partial results. Invalid
   arguments return 2; failed output writes return 1.
4. Performance: compare one and four workers on identical temporary
   repositories. The benchmark fails if results differ.
5. Dashboard: a pseudo-terminal drives navigation, search, refresh, help,
   resizing and interrupts. Check the selected checkout and statistics
   after failures. Stand-ins for `wl-copy` and `xclip` capture the literal
   path without changing the desktop clipboard.
6. Project actions: a private tmux server and isolated Lazygit configuration
   exercise attaching, switching clients, indicators, preserving busy panes
   and cleaning up failed launches. Test `t` without Lazygit installed.

For a hands-on trial, run `./bloodflow --tui --refresh 2 ~/work` on a trusted
directory. In a second terminal, create an untracked file in a disposable
checkout. Check that its `NEW` count rises, press `d` to see dirty projects,
then use `/` to find it by name. Press Enter to apply the filter, then
Enter again to open Lazygit. Return to BloodFlow and repeat to verify that
the same Lazygit pane gets focus.

## Local scan measurements

The 0.0.2 development build used Git 2.98.0 on Linux x86-64, an Intel
Core i5-1135G7 and temporary storage in memory (`tmpfs`). For each size,
three runs per worker count alternated which ran first on the same clean,
one-commit checkouts. Median elapsed times and maximum sampled resident
memory were:

- 100 repositories: 0.240 s and 3,056 KiB with one worker;
  0.067 s and 3,404 KiB with four.
- 250 repositories: 0.604 s and 3,104 KiB with one worker;
  0.164 s and 3,596 KiB with four.
- 500 repositories: 1.201 s and 3,196 KiB with one worker;
  0.327 s and 3,652 KiB with four.
- 1,000 repositories: 2.391 s and 3,404 KiB with one worker;
  0.645 s and 3,980 KiB with four.

The timer covers the program and JSON output, excluding fixture creation.
Linux `/proc` supplies the scanner's resident high-water mark. Git child
processes are excluded from memory measurements. Large working trees,
slow disks and many untracked files can change these results.

## Repeated dashboard refreshes

`npm run benchmark:refresh` keeps one dashboard process open while it scans
100 repositories. It adds and removes an untracked file before pressing
`r`, then waits for the updated dirty count. After four warm-up refreshes,
it samples `/proc` after each of 100 more refreshes. The integration suite
also runs a shorter check with five repositories and 12 measured refreshes.

On the same machine, resident memory went from 3,564 to 3,668 KiB, peaking
at 3,984 KiB. All measured frames had seven file descriptors, six threads
and no remaining child processes. The test fails on a changed descriptor
or thread count, a lingering child, or more than 8 MiB of resident growth
between the first and last samples. Small changes in memory use are normal.

For a longer run with an existing binary:

```sh
BLOODFLOW_TEST_REPOS=10 BLOODFLOW_TEST_REFRESHES=1000 \
  python3 tests/integration.py Scanner.test_refresh_resources
```

## AI-assisted development notes

About 12 minutes elapsed from starting setup to the first passing full
suite. Token counts were unavailable. There was no comparison project in
another language, so this run cannot establish token savings.

Blood caught a borrowed view escaping the status parser and another in
the concurrent results. The fixes were to own a copy of the parsed text
and take the result out of its vector. The compiler also required validation
of terminal key codes before conversion to text. These checks helped catch
mistakes before exercising the dashboard.

Blood refused the documentation symlinks in a package at the repository
root. A workspace containing just `src/` keeps those links and generated
docs outside the compiler's input. The pinned pre-alpha toolchain makes
this experiment repeatable; re-run the suite before upgrading.
