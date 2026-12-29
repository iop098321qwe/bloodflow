# Get Started

**BloodFlow shows the Git status of your local projects in one terminal
view.** Scan the folder where you keep your code to see which repositories
have unfinished changes, which branches are ahead or behind, and where you
last committed. Select a project to open a shell or review changes in Lazygit.

## Who is BloodFlow for?

If you develop an API and maintain its website, you might start the day
with a question: *Where did I leave unfinished work?* One scan shows you
which projects have edits to finish and which branches have local commits
to review. You can skip running `git status` in each directory.

You can use BloodFlow with Git alone. The interactive dashboard is useful
for browsing projects, and JSON output lets you include the same status
information in scripts. If you already use tmux, BloodFlow can take you
back to an existing project session.

## Install BloodFlow

On x86_64 Arch Linux or Omarchy, follow the [installation guide](packaging.md)
to verify the signing key, enable the package repository and install
`bloodflow-bin` or `bloodflow`. Both provide the same command.

Check your installation:

```sh
bloodflow --version
bloodflow --doctor
```

Git is required for scanning. Warnings about optional tools tell you which
shortcuts need additional software. You can still run your first scan.

## Run your first scan

Replace `~/projects` with the directory containing your Git repositories:

```sh
bloodflow ~/projects
```

BloodFlow searches that directory and its subdirectories. Each row
represents a checkout. Here are two projects under `/work`:

```text
REPOSITORY  BRANCH  CHANGED  UNTRACKED  AHEAD  BEHIND  AGE  PATH
api         login   1        1          1      0       now  /work/api
website     main    0        0          -      -       now  /work/website
```

The `api` checkout has one changed tracked file and one untracked file.
Its `login` branch has one commit that its upstream lacks.
The `website` checkout is clean. The dashes mean Git has no tracking
counts available for that branch. `AGE` is the time since the last commit,
so it won't tell you when a file was last edited.

To find unfinished work across two folders, show only checkouts with
changed or untracked files and put the most recent commits first:

```sh
bloodflow --cli --dirty --sort activity ~/work ~/personal
```

If you see no repositories, check that you started in a checkout or a
folder above it. With no directory argument, BloodFlow uses `BLOODFLOW_ROOT`
if set, then falls back to the current directory.

## Open a project from the dashboard

```sh
bloodflow --tui ~/projects
```

1. Press `d` to show only dirty checkouts. Press it again to see them all.
2. Press `/`, type part of a repository or branch name and press Enter
   to apply the filter. Use the arrow keys or `j` and `k` to select a row.
3. Press `t` to open or return to a shell in that checkout. Press Enter
   on a selected row to review changes in Lazygit. Both actions use tmux;
   Enter also requires Lazygit.
4. If you started outside tmux, detach with `Ctrl+B` then `d` to return
   to BloodFlow. Inside tmux, use `Ctrl+B` then `s` to select the dashboard
   session. These are the default tmux bindings.

Press `r` to refresh, `?` for shortcuts or `q` to quit. While typing a
filter, press Escape first to leave the search field.

## Choose an output mode

- `bloodflow --cli` prints a table once and exits.
- `bloodflow --tui` opens the interactive dashboard in a terminal.
- `bloodflow --json` writes a JSON array for scripts.

In **0.0.3**, running `bloodflow` still prints a table. The **0.1.0 beta**
is planned to open the dashboard by default in interactive terminals.
Use `--cli` in scripts that depend on the table.

## What stays local

BloodFlow needs no online account. Scans read local Git information and
never fetch, stage, commit or push. Ahead and behind counts reflect your
local view of the upstream branch. Fetch separately to update remote refs.

Scan trusted checkouts: Git can run filters configured by a repository.
When you open Lazygit, its own settings apply, including automatic fetches.

## Next steps

- [Installation and troubleshooting](packaging.md)
- [Full command and keyboard reference][reference]
- [Roadmap and beta plans](roadmap.md)
- [Testing and benchmarks](testing.md)
- [Contributor guidance](AGENTS.md)

[reference]: https://github.com/iop098321qwe/bloodflow#dashboard
