# BloodFlow

BloodFlow is a Git dashboard and tmux project launcher written in Blood.
Scan local working trees in the dashboard, a table or JSON.
Scanning uses local refs and working tree status. It never fetches, stages
or commits changes. Launching Lazygit hands control to your normal Lazygit
configuration, including any automatic fetch settings.

## Arch Linux

Starting with `v0.0.1`, use the [Arch installation guide](https://github.com/iop098321qwe/bloodflow/blob/main/docs/packaging.md)
to verify the signing key and install either package from GitHub Releases
or the BloodFlow pacman repository. AUR publication is disabled.

## Try it

From the repository root, build with [Blood](https://blood-lang.org)
0.0.25, Clang 16+ and Git on Linux. The first build needs access to GitHub
for the locked Blood packages.

```sh
blood pkg fetch
blood build bloodflow.main -o ./bloodflow
./bloodflow --tui ~/Documents/github_repositories
```

The executable needs Git on `PATH`. Run it from any directory. Pass one or
more roots, set `BLOODFLOW_ROOT` for a single default, or omit both to scan
the current directory.

## Dashboard

- Move with the arrows or `j` and `k`. Jump to the ends with `g` and `G`.
- Press `/` to filter by repository or branch. Enter applies the filter;
  Escape clears it. `d` toggles dirty repositories and `s` changes sort.
- Press `r` to scan now. The next scan starts 10 seconds after the previous
  scan completes. Change this with `--refresh 5` for five seconds.
- Press Enter on a selected repository to focus Lazygit in tmux.
- Press `q` to quit. Use a terminal at least 44 columns by 9 rows.

### Opening a project

Put `tmux` and `lazygit` on `PATH`. BloodFlow finds a session by its working
directory. If one exists, Enter focuses a running Lazygit pane for that root
or adds a Lazygit window. Other windows and processes stay intact.

For a new project, BloodFlow creates a session with `terminal` and `lazygit`
windows rooted at the checkout, with Lazygit focused. The session name comes
from the folder name, with a numeric suffix if the name is taken.

From inside tmux, switch back to the dashboard session with the tmux
session picker (default: prefix then `s`). From outside tmux, detach
(default: prefix then `d`) to return to the dashboard.

## CLI

```sh
./bloodflow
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
Diagnostics go to stderr. Exit codes: `0` success, `1` incomplete scan or I/O
failure, `2` invalid arguments or no interactive terminal for `--tui`.

## Scope and safety

Use trusted local roots: Git can invoke filters configured for a repository.
BloodFlow disables optional Git locks, hooks, filesystem monitors and lazy
fetching. It counts submodule commit changes and scans nested checkouts
separately. It recognizes `.git` files and directories, skips bare repos and
does not follow directory symlinks during traversal.

Default exclusions are `.git`, `.cache`, `.venv`, `node_modules`, `target`,
`vendor` and `__pycache__`. Repeat `--exclude NAME` to skip more directory
names. Use `--jobs 1` through `--jobs 32` to control concurrency (default 4).
Git calls time out after 10 seconds each. The dashboard waits for a scan
to finish before handling more keys.

## Verify

With Python 3.11+, npm, tmux and Lazygit, run `npm ci` to install the Git hook
and `npm test` to run Blood checks, build, and exercise the CLI and
dashboard in temporary repositories. Run `npm run benchmark` to compare
one and four workers on 100 repositories.

The application is written in Blood. Python drives the external tests and
benchmark; Node handles contributor tooling.
