# Testing Blood with BloodFlow

## Reproduce the checks

From the project root on Linux with Blood 0.0.25, Git, Clang 16+, npm,
tmux, Lazygit and Python 3.11 or newer:

```sh
npm ci
blood pkg fetch
npm test
python3 tests/benchmark.py 100
python3 tests/benchmark.py 250
```

`npm test` runs Blood tests, checks all code, lints, builds the executable
and runs the external integration tests. Run `blood test` on its own while
editing. It can skip code that the tests do not reach.

Commit `3558196` contains the CLI and concurrent scanner. Commit `44089b3`
adds the dashboard and tmux launcher.

## What to check

1. Discovery: nested checkouts, overlapping roots, `.git` files, exclusions
   and a symlink cycle.
2. Git: staged renames, untracked files, detached and unborn branches,
   local divergence and an unchanged index after a scan.
3. CLI: table and JSON, stale and dirty filters, sorting, invalid options
   and partial results when a path fails.
4. Performance: compare one and four workers on identical temporary
   repositories. The benchmark fails if results differ.
5. Dashboard: a pseudo-terminal drives navigation, search, refresh and quit.
   A private tmux server and an isolated Lazygit configuration exercise
   attaching, switching clients, preserving shells and reusing panes. Tests
   cover same-named projects, missing tmux and restoring terminal settings.

For a hands-on trial, run `./bloodflow --tui --refresh 2 ~/work` on a trusted
directory. In a second terminal, create an untracked file in a disposable
checkout. Check that its `NEW` count rises, press `d` to see dirty projects,
then use `/` to find it by name. Press Enter to apply the filter, then
Enter again to open Lazygit. Return to BloodFlow and repeat to verify that
the same Lazygit pane gets focus.

## Local results

The first Phase 5 build passed 12 Blood tests and five integration tests.
On Linux x86-64, three runs per setting on small one-commit repositories
gave these median times and maximum sampled scanner memory:

- 100 repositories: 0.583 s and 2,976 KiB with one worker;
  0.175 s and 3,284 KiB with four.
- 250 repositories: 1.577 s and 3,068 KiB with one worker;
  0.521 s and 3,348 KiB with four.

The timer covers the program and JSON output, excluding fixture creation.
Linux `/proc` supplies the scanner's resident high-water mark. Git child
processes are excluded from memory measurements. Large working trees,
slow disks and many untracked files can change these results.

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
