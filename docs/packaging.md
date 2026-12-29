# Arch Linux and Omarchy packages

Both x86_64 packages install `/usr/bin/bloodflow`. Choose one. The `bloodflow`
recipe builds from source with the pinned Blood compiler; `bloodflow-bin`
uses the prebuilt archive. Pacman installs a compiled package in either case.
Git is a dependency. The dashboard can scan without tmux or Lazygit.

## Trust the signing key

Download the public key and compare the primary fingerprint with a copy
confirmed independently with the maintainer. Stop if they differ.

```sh
curl -fLO https://iop098321qwe.github.io/bloodflow/bloodflow.asc
gpg --show-keys --fingerprint bloodflow.asc
```

Expected fingerprint: `70FF8B8678131B53CA91A36031009B52802830BF`.
Once verified, authorize this key to sign packages on your system:

```sh
sudo pacman-key --add bloodflow.asc
sudo pacman-key --lsign-key 70FF8B8678131B53CA91A36031009B52802830BF
```

## Enable the pacman repository

After verifying and signing the key, use `sudoedit /etc/pacman.conf` to
append this section once. Keep `$arch` literal and require both package
and database signatures.

```ini
[bloodflow]
SigLevel = Required DatabaseRequired
Server = https://iop098321qwe.github.io/bloodflow/arch/$arch
```

Continue with the commands for your system.

### Omarchy

Run the full Omarchy update so pacman learns about the new repository.
Save your work and follow any restart instructions before continuing.
Omarchy's pacman hook blocks direct system upgrades. `omarchy update`
also handles snapshots, keyrings and migrations.

```sh
omarchy update
```

Confirm both packages resolve from `bloodflow`, then install one:

```sh
pacman -Si bloodflow/bloodflow bloodflow/bloodflow-bin
omarchy pkg add bloodflow-bin
pacman -Q bloodflow-bin
bloodflow --help
```

For the source-built package, substitute `bloodflow` in the install and
version checks. For project terminals, Lazygit and Wayland path copying:

```sh
omarchy pkg add tmux lazygit wl-clipboard
bloodflow --tui ~/Documents/github_repositories
```

Pass your own project directory if it differs. Use `omarchy update` for
future upgrades. To uninstall, run `omarchy pkg drop bloodflow-bin` or
`omarchy pkg drop bloodflow`, then remove the `[bloodflow]` section if
you no longer use the repository.

### Standard Arch Linux

Run `sudo pacman -Syu bloodflow-bin` or `sudo pacman -Syu bloodflow`.
Normal `sudo pacman -Syu` upgrades include BloodFlow. Optional tools are
`tmux`, `lazygit`, and either `wl-clipboard` on Wayland or `xclip` on X11.
To uninstall, use `sudo pacman -R bloodflow-bin` or `sudo pacman -R bloodflow`,
then remove the `[bloodflow]` section if it is no longer needed.

### Check the installation

Run `bloodflow --help` to see which options the installed release supports.
Starting with 0.0.2, `bloodflow --version` prints the executable version and
`bloodflow --doctor` checks required and optional tools. For 0.0.1, use
`pacman -Q` with the installed package name to see the version.

If help lists `--cli`, run `bloodflow --cli --dirty .` to check one-shot
table output. Older releases use `bloodflow --dirty .`. Check for multiple
copies on `PATH` if the installed command and `./bloodflow` differ.

### Troubleshooting installation

- **Repository or target missing:** run
  `pacman-conf --repo bloodflow SigLevel Server`. Look for required
  package and database signatures and the URL
  ending in `/arch/x86_64`. Check the section name and literal `$arch`, then
  run the full update for your system and retry `pacman -Si bloodflow-bin`.
- **Unknown signing key or invalid signature:** stop the installation.
  Confirm the system clock and compare the primary fingerprint again.
  For a renewed signing key, repeat the trust steps with the verified
  public key. Keep signature checking enabled. If verification still
  fails, report the package version and exact error to the maintainer.
- **Omarchy blocks the transaction:** use `omarchy update` for system
  upgrades. Once it finishes, `omarchy pkg add` can install a missing
  package from the configured repository.
- **Package conflict:** both variants own `/usr/bin/bloodflow`. Check
  `pacman -Qo /usr/bin/bloodflow` and remove the existing variant before
  switching. Use `command -v bloodflow` to check for a local copy earlier
  on `PATH`.

## Install a single release

After trusting the key, download the package and its detached signature
from [GitHub Releases](https://github.com/iop098321qwe/bloodflow/releases).
The example below uses the first signed release. Set `version` to the
published version you want. For automatic updates, use the repository above.

```sh
version=0.0.1
url=https://github.com/iop098321qwe/bloodflow/releases/download/v$version
pkg=bloodflow-bin-$version-1-x86_64.pkg.tar.zst
curl -fLO "$url/$pkg"
curl -fLO "$url/$pkg.sig"
sudo pacman-key --verify "$pkg.sig" "$pkg" && sudo pacman -U "./$pkg"
```

For the standalone Linux archive, download `SHA256SUMS`, `SHA256SUMS.sig`
and the archive. Verify the manifest with
`sudo pacman-key --verify SHA256SUMS.sig SHA256SUMS`, then run
`sha256sum --check --ignore-missing SHA256SUMS` and confirm the archive
is listed as OK before extracting it.

## Maintainer checklist

1. Keep the last released version in the checkout until the release cut.
   Preview with `npx commit-and-tag-version --dry-run`. Check that the
   proposed version matches the release branch. The tool updates
   `package.json`, both root versions in `package-lock.json`,
   `src/package.blood` and the `VERSION` constant in `src/cli.blood`.
   Use `node .versionrc.cjs` to check that all five values agree.

   Test with Node.js 22.12+, npm, Docker, Bash, curl and GnuPG from the root:
   `bash packaging/arch/validate.sh "$(mktemp -d)/out"`. When the checkout
   still matches the upgrade baseline, this rehearses a patch bump in a
   temporary copy without creating a release commit or tag. The validator
   checks the exact patch increment and exercises the consistency check
   with each bump target left behind in a separate test fixture.
   CI downloads both signed `v0.0.2` packages and verifies them against
   `packaging/bloodflow.asc`. A network-isolated Arch container upgrades
   each to the candidate, compares one-shot results against the previous
   executable, removes it and tests a fresh installation. Both installation
   paths check `--cli` and `--json`. The candidate uses a disposable signing
   key for these checks. The build output remains unsigned.
2. Merge the reviewed release branch into `main`. Run the release tool
   on `main` to generate the version changes, changelog, commit and tag.
   Check the preview before confirming the cut. Tagged builds require
   the committed versions to match the tag. Publish the stable GitHub
   release at `vX.Y.Z`. Leave release assets mutable until upload.
   Drafts, prereleases and older versions cannot trigger publication.
3. Review the build artifact and approve `release-signing`. The workflow
   uploads both archives, packages, databases, recipes, public key and
   checksums. The manifest signature uploads last. Retry an incomplete
   upload by running Publish stable packages on that tag. A completed
   version requires a new release for corrections.
4. With `PUBLISH_PAGES=true`, Pages deploys the docs and highest completed
   signed version together. Verify published packages checks the release
   and deployed files before optional AUR publication. See below for retries.
5. Back up the certification key and revocation certificate offline.
   Renew the signing subkey before 2028-12-27. Update `packaging/bloodflow.asc`
   and the `RELEASE_GPG_SUBKEY` environment secret with the public key
   and armored secret signing subkey respectively. Never upload the
    private certification key. Redistribute the renewed public key to users.

## Verify a published release

After upload, the read-only **Verify published packages** workflow checks
the requested tag against the highest stable release. It downloads the
release again, verifies the manifest with the public key in the checkout,
checks all 16 entries and validates the four package and index signatures.
Both pacman indexes must refer to the expected package names, versions,
filenames and checksums. The recipes must match the signed archives.

With `PUBLISH_PAGES=true` it also compares the hosted key, packages,
indexes and signatures byte for byte. It retries briefly while Pages
updates. If the repository is stale, rerun the Pages workflow on `main`,
then rerun **Verify published packages** with the expected tag. Verification
requires no signing secrets and does not upload files.

To repeat the checks locally, use a trusted checkout and an authenticated
GitHub CLI. The following command keeps the verified files in a new
directory. Replace `latest` with the expected `vX.Y.Z` to check a specific
deployment. Omit the final URL to check GitHub Releases alone.

```sh
assets=$(mktemp -d)
bash packaging/release.sh verify latest "$assets" \
  https://iop098321qwe.github.io/bloodflow
```

## Future AUR publication

Leave `AUR_PUBLISH_ENABLED=false` until registration is available. Check
the current AUR submission rules and ownership of both names. Register
a dedicated SSH public key. Set `AUR_SSH_PRIVATE_KEY` in `aur-publishing`
and configure `AUR_NAME`, `AUR_EMAIL` (public commit identity) and
`AUR_KNOWN_HOSTS` (a full known_hosts line verified against Arch's official
SSH host fingerprints). Set the repository variable `AUR_PUBLISH_ENABLED`
to `true`. Review both recipes and `.SRCINFO` files before approving the
environment. Run Publish reviewed AUR recipes on the latest signed tag to
backfill or retry. The job skips identical files and refuses downgrades.
