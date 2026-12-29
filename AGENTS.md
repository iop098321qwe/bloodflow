# AGENTS.md

## Purpose

This file guides AI coding agents working on BloodFlow.
All work must follow best practices and industry standards where
applicable.

## Scope

These rules cover the scanner, dashboard, tests and contributor tooling.
Check manifests and scripts before changing a workflow.

## Formatting Rules

- Keep lines at 80 characters or fewer when practical.
- Document exceptions inline for URLs, code blocks, tables, hashes or
  unbreakable commands.

## Quick Start

- Read `README.md` first for project context and setup notes.
- Run `git status --short --branch` before editing to confirm repo
  state.
- Run `git diff --stat` before committing to review the change scope.
- Run `npm ci` to prepare Husky and `blood pkg fetch` for Blood packages.
- Run `npm test` and then `./bloodflow --tui .` in a terminal.

## Environment

- Target Linux with Git on PATH, Blood 0.0.25 and Clang 16+.
- Use Python 3.11+ for pseudo-terminal tests. Node and npm manage
  Commitlint and Husky. No credentials are needed to scan local projects.
- `BLOODFLOW_ROOT` optionally supplies a default scan directory.
- Use tmux for project terminals. Enter and the integration suite also
  require Lazygit. Inside tmux, switch clients instead of nesting sessions.
- Path copying uses wl-copy or xclip. Test with isolated stand-ins so
  dashboard tests leave the user's clipboard intact.

## Repository Overview

- `src/` is the sole Blood workspace member. Keep docs symlinks outside it.
- `tests/` runs the binary against temporary repositories.
- `docs/index.md` is the Get Started page. Keep its first-use examples
  aligned with the command reference in the root `README.md`.
- `docs/` also contains Zensical guides and links to the root roadmap
  and contributor instructions.

## Tracked Files Overview

- `.github/workflows/aur.yml`: gated AUR publication.
- `.github/workflows/ci.yml`: Arch package and application checks.
- `.github/workflows/pages.yml`: documentation and pacman hosting.
- `.github/workflows/release.yml`: stable release signing and uploads.
- `.github/workflows/verify.yml`: read-only release and pacman checks.
- `.gitignore`: dependency directories, caches and local executable.
- `.husky/commit-msg`: invoke Commitlint on the proposed message.
- `.versionrc.cjs`: npm and Blood version updates and changelog sections.
- `AGENTS.md`: repository instructions.
- `CHANGELOG.md`: generated release notes, owned by release tooling.
- `LICENSE`: GNU GPL version 3 text.
- `PLAN.md`: released milestones, next steps and criteria through 1.0.0.
- `README.md`: setup, keyboard controls and CLI reference.
- `commitlint.config.cjs`: Conventional Commits preset.
- `docs/AGENTS.md`: link to this file.
- `docs/index.md`: introduction, first scan and dashboard walkthrough.
- `docs/packaging.md`: Arch and Omarchy installation, release operations.
- `docs/roadmap.md`: Zensical symlink to `../PLAN.md`.
- `docs/testing.md`: trial method, observations and benchmark results.
- `package-lock.json`: npm dependency lock.
- `package.json`: contributor scripts and dependencies.
- `package.lock`: locked Blood packages.
- `packaging/arch/Dockerfile`: Arch test and build environment.
- `packaging/arch/build.sh`: archives, recipes, packages and databases.
- `packaging/arch/sign.sh`: sign packages, databases and checksums.
- `packaging/arch/test.sh`: offline pacman install, upgrade and removal.
- `packaging/arch/validate.sh`: build and test with a temporary key.
- `packaging/aur/bloodflow-bin/PKGBUILD.in`: binary recipe template.
- `packaging/aur/bloodflow/PKGBUILD.in`: source recipe template.
- `packaging/bloodflow.asc`: public release verification key.
- `packaging/release.sh`: select and download signed stable releases.
- `packaging/verify.sh`: verify signatures, metadata and hosted packages.
- `site/`: generated Zensical output, summarized here as one directory.
- `src/cli.blood`: options, filtering, sorting and tabular output.
- `src/cli_tests.blood`: CLI behavior and display checks.
- `src/dashboard.blood`: dashboard state, keys and frame rendering.
- `src/dashboard_tests.blood`: navigation, filters and layout checks.
- `src/main.blood`: process entry, mode selection and exit status.
- `src/package.blood`: application entry and terminal dependency.
- `src/scan.blood`: traversal, Git inspection and parallel scanning.
- `src/scan_tests.blood`: discovery and status parser checks.
- `src/terminal.blood`: terminal lifecycle, refresh and tmux project launch.
- `tests/benchmark.py`: Linux speed and memory measurements.
- `tests/compatibility.py`: compare one-shot output with a trusted release.
- `tests/integration.py`: temporary Git fixtures and pseudo-terminal tests.
- `tests/versioning.cjs`: verify patch rehearsals and reject version drift.
- `todo.txt`: user-managed tasks, off limits to agents.
- `workspace.blood`: compiler pin and package location.
- `zensical.toml`: documentation site settings and navigation.

## Architecture

- Parse options once. Discover working trees and run bounded read-only
  Git commands. Collect errors separately from successful results.
- Preserve raw path bytes until UTF-8 validation. Never use replacement
  characters to select a checkout.
- Both interfaces use the same filtering and sorting. Restore terminal
  settings before handing control to tmux or returning to the shell.

## Commands

- `git status --short --branch`: show the current branch and worktree
  state.
- `git diff --stat`: review the size and spread of pending changes.
- `git log --oneline --decorate -5`: inspect recent commit history.
- `blood build bloodflow.main -o ./bloodflow`: build from the workspace root.
- `./bloodflow --json .`: inspect the current checkout.
- `./bloodflow --version`: check the version embedded in the executable.
- `npm run benchmark`: compare sequential and four-worker scans.
- `npm run benchmark:scale`: check 100, 250, 500 and 1,000 repositories.
- `npm run benchmark:refresh`: monitor 100 refreshes of 100 repositories.

## Testing

- Run `blood test` during edits and `npm test` for the full local suite.
- `python3 tests/integration.py` requires a current binary. Keep mutations
  in disposable fixtures. Isolate tmux sockets, HOME and Lazygit settings
  from the user's environment and disable network activity during tests.

## Linting and Formatting

- Run `blood check` and `blood lint`. Match the surrounding Blood style.
- Keep changes minimal and consistent with the existing code style.

## CI and Release

- Run `bash packaging/arch/validate.sh "$(mktemp -d)/out"` with Docker,
  curl, GnuPG, Node.js 22.12+ and npm. At the 0.0.2 baseline it tests a
  patch bump in a temporary copy and compares both installed candidates
  against the previous signed packages in an offline container.
  Keep signing secrets out of builds and pull requests.
- Never manually change release versions in `package.json`, either root
  version in `package-lock.json`, `src/package.blood` or `src/cli.blood`.
  Keep the last published version on development and release branches.
  Only `commit-and-tag-version` updates these values at the maintainer's
  release cut. Rehearse bumps only with that tool in disposable copies.
  Preview with `npx commit-and-tag-version --dry-run` and check all five
  values with `node .versionrc.cjs`.
- Publish stable tags from main with signing approval. Pages combines
  docs and signed packages when `PUBLISH_PAGES=true`. See
  `docs/packaging.md` for AUR activation and release recovery.
- Verify published packages runs after Pages and before optional AUR
  publication. Rerun it independently for a read-only check.
- Use Conventional Commits for every authored commit, including
  documentation: `type(scope): subject`. Omit the scope when it
  would merely repeat the subject.
- Choose the type by impact: `feat` for a new capability, `fix` for
  corrected behavior, `docs` for documentation, and `build` or `ci`
  for tooling or pipeline changes. Do not relabel a change to make
  it appear in the changelog.
- Write the subject as a standalone release-note entry. Use an
  imperative verb and name the concrete outcome and affected area.
  Avoid vague entries like "update docs" or "fix bug".
- For documentation, describe what readers can now do or understand.
  For example: "docs: explain how to verify printer cleanup".
- For code, describe the behavior people gain or the problem resolved.
  For example: "feat(install): support per-user installs" and
  "fix(install): retry downloads after a network timeout".
- Explain motivation or migration details in the body. Before committing,
  read the subject on its own: changelogs and release notes may omit the
  body and pull request description.
- Mark breaking changes with `!`; add a `BREAKING CHANGE:` footer
  when readers need migration instructions.
- Check the repository's release configuration before predicting what
  will appear. `.versionrc.cjs` shows Features, Bug Fixes, Performance
  Improvements and Documentation. Docs have changelog-only effect.
- Never create, edit, or update `CHANGELOG.md` manually.
- `CHANGELOG.md` is generated and maintained by release tooling only.
- For Zensical, edit the Markdown sources and
  `zensical.toml`. Do not build the site manually or edit generated
  files in `site/`. Release automation regenerates the site.
- If release automation adds or changes generated files, let the
  tooling own those updates.

## Conventions

- Use small, correct changes that fit the existing project structure.
- Amend small related corrections into the relevant commit when it is
  safe to rewrite the current branch.
- Agents must never read, create, edit, delete, move, stage, commit, or
  otherwise touch `todo.txt`. Only the user may modify it manually.
- Verify behavior from the actual codebase before documenting or
  changing it.
- Keep `AGENTS.md` as instructions, not as a changelog, diary, or work
  log.
- Do not add update notes, status logs, or change summaries to
  `AGENTS.md`.

## Security and Compliance

- Never commit secrets, credentials, tokens, or private keys.
- Verify new dependencies, automation, and scripts before trusting
  them.

## Dependencies and Services

- Use the pinned Blood terminal package and local Git commands.
- Keep scanning offline. Only the dashboard queries tmux for live panes,
  once per refresh. Open windows and write the clipboard only on demand.

## Troubleshooting

- If a workspace build needs an entry, specify `bloodflow.main`.
- For partial results, check stderr and retry with `--jobs 1`.
- If a generated or managed file changes unexpectedly, verify which
  tool owns it before editing.

## Refining Existing AGENTS.md

- Re-check every statement against the repository before keeping it.
- Remove stale, duplicated, or vague guidance.
- Replace placeholders with exact commands, paths, and verified
  workflows.
- Keep bullets short and easy for AI agents to scan.
- Preserve this section order when improving the file.

## Maintenance

- After any code, config, or doc change, verify that `AGENTS.md` still
  matches the repository.
- Update `PLAN.md` when a milestone meets its acceptance criteria, its
  scope changes or a release is published. Mark completed development
  as awaiting release until the Git tag and published GitHub release
  both confirm the version. Label prereleases explicitly.
- On publication, move the milestone into release history. Update the
  current release, next milestone and later proposals together. Carry
  deferred work forward with its dependencies and acceptance criteria.
  Keep version changes and the changelog under release tooling.
- Edit the roadmap only in `PLAN.md`. Verify `docs/roadmap.md` links to
  `../PLAN.md`, `zensical.toml` lists Roadmap and the Pages workflow
  watches the root file.
- Always commit `AGENTS.md` changes in a separate `chore` Conventional
  Commit containing only `AGENTS.md` changes. Never use `docs` for them.
- Remove stale instructions instead of appending historical notes.
