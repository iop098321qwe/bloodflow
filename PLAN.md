# BloodFlow roadmap

BloodFlow should help someone find a checkout that needs attention, see why,
and open the right project. Scripts should get predictable results from the
same local scan. Keep scanning offline and read-only throughout.

## Where things stand

- **Available now:** [0.0.3][current]
  adds explicit table output. Bare `bloodflow` still prints a table.
- **Next:** 0.1.0 will introduce the dashboard as the interactive default
  for the first group of external beta testers.
- **After the beta:** fix problems reported by testers in 0.1.x. Use their
  feedback to decide which workspace features belong in 0.2.0.
- **Long-term goal:** reach 1.0.0 with predictable commands, documented
  compatibility guarantees and a tested upgrade path.

Future versions describe proposed scope. Dates and intervening releases
depend on testing and feedback.

[current]: https://github.com/iop098321qwe/bloodflow/releases/tag/v0.0.3

### Preparing for the new default

On 0.0.3, choose the interface that matches your workflow:

```sh
bloodflow --cli --dirty .
bloodflow --json .
bloodflow --tui .
```

Use `--cli` in scripts that expect a table, especially inside tmux or
another environment that supplies a terminal. Check `bloodflow --help`
before migrating machines running older versions. Existing JSON consumers
can keep using `--json`.

## Released milestones

### 0.0.3 — Compatibility and foundation

- Added `--cli` and explained conflicting output flags before scanning.
- Improved `--doctor` guidance for Git failures and optional shortcuts.
- Stabilized scan diagnostics and kept healthy results when Git returns
  malformed detached HEAD data.
- Compared the new table and JSON results with 0.0.2 on shared fixtures.
  Tested the portable executable and upgrades from both signed Arch packages.

### Earlier releases

- **0.0.1 — Local repository dashboard.** Table and JSON output, an opt-in
  dashboard, tmux and Lazygit integration, and signed Arch packages.
- **0.0.2 — Reliability & Usability.** Partial results, Git timeouts,
  terminal recovery, diagnostics, shortcut help, path copying, project
  shells and package upgrade tests. Bare `bloodflow` still prints a table.

## Next milestone: 0.1.0 — Dashboard First beta

**Goal:** a first-time tester can install BloodFlow, find a dirty checkout,
open a project, return to the dashboard and report a problem without help
from a maintainer.

### 1. Choose the right interface

- Open the dashboard when both input and output are supported terminals.
  Print the table when either stream is redirected or the terminal is
  known to lack dashboard support.
- Honor explicit `--cli`, `--json` and `--tui` requests. Explain why an
  explicit dashboard request fails when the terminal cannot support it.
- Preserve roots, filters and sorting. Allow `--refresh` only when the
  selected interface is the dashboard. Keep informational commands fast.

**Verify:** exercise all four terminal and redirected stream combinations,
files, pipes, pseudo-terminals and unsupported terminals. Compare one-shot
results with 0.0.3, including partial failures and exit codes.

### 2. Make the first session understandable

Show the scan location, repository counts, active filters and refresh
status. Keep help and quit visible. Distinguish an empty directory from
an empty filter and from a scan failure. Give a recovery step for each.

**Verify:** start with an empty directory, a mixed workspace and an
unreadable root. Resize across the minimum dimensions, open help, clear a
filter and quit. Repeat with only Git available.

### 3. Keep daily work reliable

Preserve selection across refreshes. Protect existing tmux sessions and
busy panes. Keep clipboard and launcher failures local to those actions.
Restore terminal state after normal exits, interrupts and failed launches.

**Verify:** exercise tmux inside and outside a session, missing tools,
timeouts and disappearing checkouts. Compare scans up to 1,000 repositories
with the previous release. Check memory, descriptors and child processes
over 1,000 refreshes. Investigate regressions before inviting testers.

### 4. Prepare distribution and feedback

- Start with Arch Linux and Omarchy on x86_64. Record tested environments
  and known limitations. Verify the portable executable on a clean system.
- Test both Arch packages on fresh installs and upgrades from 0.0.3 and
  0.0.2. Rehearse the intended minor version in isolation; the current
  patch rehearsal alone cannot validate the change to 0.1.0.
- Publish installation, rollback and migration instructions. Provide a
  beta walkthrough, issue templates and a private security reporting route.
  Tell testers to redact private paths and repository names from reports.

**Beta release gate:** a new tester completes the walkthrough using only
the published instructions. All required checks pass. Resolve known data
loss, unintended writes, serious security issues, crashes, broken installs,
terminal corruption and incompatible script output before distribution.
Document lesser issues with workarounds and follow-up priorities.

## After the first beta

### 0.1.x — Stabilize daily use

Prioritize reproducible failures from the beta. Add a regression test for
each fix where practical and verify it in the affected environment. Publish
patches as needed. Review recurring requests before committing to 0.2.0.

## Proposed milestones through 1.0.0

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
   to defaults. Revisit milestone numbers when scope changes.
3. Branch each item from `develop`, test, review CI, merge and clean up.
   Use Conventional Commits. Explain breaking changes and migration steps.
4. Check `node .versionrc.cjs` and `npx commit-and-tag-version --dry-run`.
   Resolve any difference between the preview and agreed scope before
   naming the release branch. Rehearse the intended version in isolation.
   Check both Arch variants against the previous signed release and any
   older upgrade paths promised for the milestone.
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
