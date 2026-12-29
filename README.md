# BloodFlow

BloodFlow is a terminal dashboard for developers who work across multiple
Git repositories. Scan your project folders to find uncommitted changes,
compare branches with their upstreams and see where you last committed.
Open a project shell or Lazygit in tmux from the selected checkout.

[Get Started](https://iop098321qwe.github.io/bloodflow/) with your first
scan, or run `bloodflow --tui` to browse projects interactively. Use
`--cli` for a one-time table or `--json` for scripts.

Scanning uses local refs and working tree status. It never fetches, stages
or commits changes. Launching Lazygit hands control to your normal Lazygit
configuration, including any automatic fetch settings.

## Arch Linux and Omarchy

Follow the [installation guide](https://github.com/iop098321qwe/bloodflow/blob/main/docs/packaging.md)
to verify the signing key and enable the BloodFlow pacman repository.
Choose `bloodflow` or `bloodflow-bin` on x86_64. Both install the same
command. Signed packages are also available on GitHub Releases.

On Omarchy, use `omarchy update` after adding the repository, then
`omarchy pkg add bloodflow-bin`. Optional dashboard tools are available
with `omarchy pkg add tmux lazygit wl-clipboard`. AUR publication is disabled.

## Try it

These examples describe the current source tree. For an installed package, use
`bloodflow` in place of `./bloodflow`. Run `bloodflow --help` to check
which options your build supports.

From the repository root, build with [Blood](https://blood-lang.org)
0.0.25, Clang 16+ and Git on Linux. The first build needs access to GitHub
for the locked Blood packages.

```sh
blood pkg fetch
blood build bloodflow.main -o ./bloodflow
./bloodflow --version
./bloodflow --doctor
./bloodflow --tui ~/Documents/github_repositories
```

The executable needs Git on `PATH`. Run it from any directory. Pass one or
more roots, set `BLOODFLOW_ROOT` for a single default, or omit both to scan
the current directory. Explicit roots take precedence over `BLOODFLOW_ROOT`.
Use `--` before a path beginning with a dash.

Run `--version` or `--doctor` on its own. `--version` works without Git.
`--doctor` checks Git and the default directory without scanning checkouts.
It lists optional tmux, Lazygit and clipboard tools and reports whether
the terminal supports interactive input and output. Missing optional
tools only affect the corresponding shortcuts.

## Dashboard

Use a terminal at least 44 columns wide and 9 rows high.

- Press `?` to show keyboard shortcuts. Press `?` or Escape to close help.
- Move with the arrows or `j` and `k`. Jump to the first or last row with
  `g` and `G` or Home and End.
- Press `/` to filter by repository or branch. Enter applies the filter;
  Escape clears it. `d` toggles dirty repositories and `s` changes sort.
- Press `r` to scan now. The next scan starts 10 seconds after the previous
  scan completes. Set `--tui --refresh 5` for five seconds (range: 1–3600).
- Press `y` to copy the selected checkout's absolute path. This uses
  `wl-copy` on Wayland or `xclip` on X11.
- Press `t` to open a project shell or Enter to open Lazygit in tmux.
- Press `q` or Ctrl+C to quit. While typing a filter, shortcuts like `q`
  are search text. Ctrl+C still quits.

The top line shows matching and total checkouts. The next line counts
**repositories** in the filtered list. A checkout with untracked files is
dirty. A diverged branch counts as both ahead and behind. A missing upstream
counts toward neither. Narrow windows abbreviate ahead and behind as `+`
and `-`. The numbers in each row count files and commits.

`T` marks a live tmux session rooted at that checkout. `TL` means the
session also has a running Lazygit pane at the same path. Markers update
with each scan. The dashboard keeps the selected path through sorting and
refreshes, including when a failed checkout returns on the next scan.

### Opening a project

Put `tmux` on `PATH` for both project actions. BloodFlow finds sessions
by their full working directory. A new session gets a `terminal` window.
The session name comes from the folder name, with a numeric suffix for
collisions.

- `t` focuses a shell at the checkout root. If no suitable shell is
  available, it opens a new terminal window and leaves busy panes running.
- Enter also requires `lazygit` on `PATH`. It focuses the existing Lazygit
  pane at the checkout root or adds a `lazygit` window there.

From inside tmux, switch back to the dashboard session with the tmux
session picker (default: prefix then `s`). From outside tmux, detach
(default: prefix then `d`) to return to the dashboard.

## CLI

### Preparing scripts for the dashboard default

Bare `bloodflow` still prints a table, even in a terminal. The plan for
0.1.0 is to open the dashboard when both input and output are terminals.
Pipes and redirected files would keep the table. A script running under
a pseudo-terminal can look interactive, so select its output explicitly.

Check `bloodflow --help` on every machine first. Published 0.0.2 and
earlier builds do not recognize `--cli`. Once all installations list it,
replace `bloodflow --dirty .` with `bloodflow --cli --dirty .` for the
same output and exit status. Keep existing `--json` and `--tui` commands.

Choose only one of `--cli`, `--json` and `--tui`. Use `--refresh` only
with `--tui`. Run `--doctor` and `--version` separately.

### Examples

```sh
./bloodflow
./bloodflow --cli --dirty .
./bloodflow --dirty --sort activity ~/work ~/projects
./bloodflow --stale 30 --exclude archive ~/work
./bloodflow --jobs 1 --json ~/work
./bloodflow --help
```

`CHANGED` counts tracked paths with staged, unstaged or conflicting changes
once each. `UNTRACKED` counts individual new files. `--dirty` includes both.
`AHEAD` and `BEHIND` compare with the locally known upstream. A dash means
unknown, including branches without an upstream. `AGE` uses the last commit
on HEAD. `--stale N` includes ages of at least N days and skips unborn
branches. `--sort activity` puts the latest commits first.

`--json` emits an array with `name`, `path`, `branch`, `changed`, `untracked`,
`ahead`, `behind` and `last_commit` (Unix seconds). Unknown counts and missing
commit times are `null`. Detached branches display as `@` plus a short hash.
One-shot scan diagnostics go to stderr. If one checkout fails, stdout still
contains the successful rows. `--doctor` writes its report to stdout.

- `0`: success, including an empty result or optional tool warnings.
- `1`: incomplete scan, failed required diagnostic or output error.
- `2`: invalid arguments or a non-interactive terminal for `--tui`.

## Troubleshooting

Start with `bloodflow --doctor` in the same shell you use for the scan.
If the option is unknown, check `command -v bloodflow` and
`bloodflow --help`. A local build and an older installed package can
coexist. Use `./bloodflow` to run the build in the current directory.

- **`FAIL git`**: run `command -v git` and `git --version`. Check `PATH`
  if Git is missing or reports unexpected output. If the version check
  times out, check for a slow wrapper. Scanning requires a working Git.
- **`FAIL default root`**: check `BLOODFLOW_ROOT` and directory
  permissions. Pass an explicit directory or run `unset BLOODFLOW_ROOT`
  to scan the current directory.
- **Missing repositories**: clear search with Escape, check `d` and
  `--stale`, and retry with the checkout itself as the root. Press `r`
  after restoring a moved or temporarily unavailable checkout.
- **Scan errors or timeouts**: run `bloodflow --jobs 1 --json ~/work`
  with your own root to see every diagnostic on stderr. For a trusted
  checkout, run `git --no-optional-locks -C ~/work/project status` to
  investigate a failed `git status`. Check the mount and permissions.
  A timeout applies to each Git command even with one worker.
- **`--tui requires an interactive terminal`**: run the dashboard directly
  in a terminal with input and output attached. Use `--json` in a pipe.
  If the resize notice appears, enlarge the window or press `q`.
- **Project actions fail**: check `tmux -V` for `t` and Enter, and
  `lazygit --version` for Enter. With a running server, `tmux ls` shows
  sessions. Detach from a project to return to a standalone dashboard.
- **`No clipboard`**: check `WAYLAND_DISPLAY` and `wl-copy` on Wayland,
  or `DISPLAY` and `xclip` on X11. Run `--doctor` inside the same tmux
  session if copying fails only there.

## Scope and safety

Use trusted local roots: Git can invoke filters configured for a repository.
BloodFlow disables optional Git locks, hooks, filesystem monitors and lazy
fetching. It counts submodule commit changes and scans nested checkouts
separately. It recognizes `.git` files and directories, skips bare repos and
does not follow directory symlinks during traversal.

Default exclusions are `.git`, `.cache`, `.venv`, `node_modules`, `target`,
`vendor` and `__pycache__`. Repeat `--exclude NAME` to skip more directory
names. Use `--jobs 1` through `--jobs 32` to control concurrency (default 4).

## Known limitations

- **Discovery starts at each root and searches downward.** Pass a checkout
  or a directory containing checkouts. Starting in a subdirectory will
  miss its parent repository. Explicit symlink roots resolve to their
  targets, and overlapping roots produce one row per resolved checkout.
- **Checkout paths must be valid UTF-8.** A non-UTF-8 root or directory
  produces a scan error. Ordinary files with such names still count in
  Git status. Terminal output replaces control characters with `?`. JSON
  and `y` preserve the original path, but tmux actions require a path
  without carriage returns or line feeds.
- **Upstream counts reflect local refs.** Fetch separately when you need
  fresh remote information. A dashboard refresh only reads local state.
- **Scans can delay keyboard input.** The dashboard waits for each scan
  to finish. The ten-second timeout applies separately to `git status`
  and `git log`. The dashboard shows the first scan error and a count.
  A normal quit returns `0` even after scan errors. Use a one-shot scan
  for all diagnostics and an exit code suitable for automation.
- **Session markers cover the current tmux server.** A missing or slow
  server leaves the markers blank. `--doctor` checks for optional tools
  on `PATH`; it does not attach a client or write to the clipboard.

## Verify

With Python 3.11+, npm, tmux and Lazygit, run `npm ci` to install the Git hook
and `npm test` to run Blood checks, build, and exercise the CLI and
dashboard in temporary repositories. `npm run benchmark` compares one
and four workers on 100 repositories. `npm run benchmark:scale` goes up
to 1,000. `npm run benchmark:refresh` measures one dashboard over 100
refreshes.

The application is written in Blood. Python drives the external tests and
benchmark; Node handles contributor tooling.
