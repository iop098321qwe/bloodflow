# BloodFlow roadmap to 1.0.0

BloodFlow should help someone find a checkout that needs attention, see why,
and open the right project. Scripts should get predictable results from the
same local scan. Keep scanning offline and read-only throughout.

## Released milestones

- **0.0.1 — Local repository dashboard.** Table and JSON output, an opt-in
  dashboard, tmux and Lazygit integration, and signed Arch packages.
- **0.0.2 — Reliability & Usability.** Partial results, Git timeouts,
  terminal recovery, diagnostics, shortcut help, path copying, project
  shells and package upgrade tests. Bare `bloodflow` still prints a table.

## Proposed milestones

The earlier roadmap identified 0.0.3, 0.1.0 and 1.0.0. The intervening
milestones below are new proposals. Combine or skip them as evidence warrants.
Only the transition to the new default depends on shipping `--cli` first.

### 0.0.3 — Explicit table output

Add `--cli` for the existing one-shot table. Keep bare `bloodflow` unchanged.
Reject conflicting modes as usage errors. Show script authors how to switch
to `bloodflow --cli` before the interactive default changes.

**Ready when:** with and without `--cli`, stdout, stderr and exit status
match for clean, dirty, empty and partially failed scans in a terminal and
through a pipe. Existing `--json` and `--tui` tests still pass.

### 0.1.0 — Dashboard by default

After `--cli` ships, publish migration examples and announce the change.
With no explicit mode, open the dashboard only when standard input and
output are both terminals. Preserve table output if either is redirected.
Keep help, version and diagnostics independent of dashboard startup.

**Ready when:** tests cover all four input/output combinations, explicit
modes, roots, filters, `--refresh`, small terminals and Ctrl+C. Document
what happens when a terminal cannot display the dashboard. Users can
restore the old behavior with `bloodflow --cli`.

### 0.2.0 — Find the right checkout

Let users save named groups of scan roots and exclude directories they
never want to scan. Define precedence for explicit roots, saved groups,
`BLOODFLOW_ROOT` and the current directory before choosing file syntax.

**Ready when:** overlapping roots produce one row per checkout, linked
worktrees remain distinct, and missing roots produce actionable diagnostics.
With no configuration, discovery matches the previous release.

### 0.3.0 — Explain repository status

Add a details view for the selected checkout. Show the full path, branch,
upstream, local changes and any scan error. Explain when divergence is
unknown or based on local tracking refs. Never fetch to populate the view.

**Ready when:** fixtures cover detached HEAD, missing upstream, conflicts,
untracked files and timeouts. Closing details preserves selection and
filters. A refresh cannot display another checkout's details by mistake.

### 0.4.0 — Make automation dependable

Publish a JSON field reference with types, optional values and examples.
Define ordering, stderr, exit codes and partial failures. Decide whether
scripts need structured errors before freezing the schema.

**Ready when:** a sample consumer parses clean, empty and partial results
from the packaged binary. Compatibility tests detect removed fields, type
changes and unexpected terminal output. Document any required migration.

### 0.5.0 — Keep large workspaces responsive

Measure scan duration, peak memory and time to regain control during a
slow refresh. Use the 0.0.2 scale tests as a starting point. Agree on
regression limits from repeated runs on the same machine before optimizing.

**Ready when:** publish comparable results for 100, 250, 500 and 1,000
repositories and 1,000 refreshes. Meet the agreed limits, bound Git worker
counts and verify that cancelling a slow scan leaves no child processes.

### 1.0.0-rc.1 — Rehearse the stable release

Freeze the proposed public interface. Run a fresh install and an upgrade
from the previous stable package for both Arch variants in isolation.
Exercise the migration guide with an existing script and an interactive
tmux session. Keep candidates out of the stable pacman repository.

**Ready when:** record results, resolve release blockers and repeat affected
checks after fixes. Use a private rehearsal if prerelease distribution
is unavailable. Repeat candidates only as needed.

### 1.0.0 — Stable interface

Ship when the maintainer can support these commitments:

- Document supported Linux environments, command modes, configuration,
  JSON fields, exit codes and optional dependency behavior.
- Publish the deprecation policy and a migration guide from 0.0.2.
- Pass compatibility, terminal recovery, offline scanning and scale tests.
- Verify signed packages, upgrade paths and recovery instructions. Assign
  responsibility for checking published assets and the live pacman indexes.

Additional integrations and distribution channels can ship independently.
There is no requirement to fill every minor version before 1.0.0.

## Choosing and cutting versions

1. Bring the last release from `main` into `develop` before starting the
   next cycle. Confirm the automatic version updates are present.
2. Choose a user outcome and acceptance tests. Before 1.0, reserve patches
   for small compatible changes and minors for larger milestones or changes
   to defaults. If a fix takes 0.0.3, move `--cli` to the next suitable patch.
3. Branch each item from `develop`, test, review CI, merge and clean up.
   Use Conventional Commits. Explain breaking changes and migration steps.
4. Check `node .versionrc.cjs` and `npx commit-and-tag-version --dry-run`.
   Resolve any difference between the preview and agreed scope before
   naming the release branch. Rehearse the intended version in isolation.
   For the next upgrade test, cover signed `0.0.2-1` packages.
5. After review and merge to `main`, the maintainer runs `verg`. Leave
   version files, changelog and tag to release tooling. Verify publication
   using `docs/packaging.md` before marking the milestone released.

From 1.0 onward, use patches for compatible fixes, minors for compatible
features and majors for incompatible changes.

## Template for another milestone

- **Target and status:** previous tag, proposed version and bump rationale.
- **Outcome:** what can someone do after upgrading?
- **Scope:** included work, dependencies and explicit deferrals.
- **Compatibility:** affected users, commands, output and migration.
- **Ready when:** observable tests, upgrade checks and release blockers.
