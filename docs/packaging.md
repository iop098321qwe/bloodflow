# Arch Linux packages

These instructions apply after the first signed `v0.0.1` release. Both
x86_64 packages install `/usr/bin/bloodflow`. Choose one. The `bloodflow`
recipe builds from source with the pinned Blood compiler; `bloodflow-bin`
uses the prebuilt archive. Pacman installs a compiled package in either case.
Install `tmux` and `lazygit` for the dashboard's Enter shortcut.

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

## Enable automatic updates

Append this section to `/etc/pacman.conf`, leaving `$arch` literal:

```ini
[bloodflow]
SigLevel = Required DatabaseRequired
Server = https://iop098321qwe.github.io/bloodflow/arch/$arch
```

Run `sudo pacman -Syu bloodflow` or `sudo pacman -Syu bloodflow-bin`.
Normal `sudo pacman -Syu` upgrades include BloodFlow. To uninstall, use
`sudo pacman -R bloodflow` (or `bloodflow-bin`) and remove the section.

## Install a single release

After trusting the key, download the package and its detached signature
from [GitHub Releases](https://github.com/iop098321qwe/bloodflow/releases).
For example:

```sh
url=https://github.com/iop098321qwe/bloodflow/releases/download/v0.0.1
pkg=bloodflow-bin-0.0.1-1-x86_64.pkg.tar.zst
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

1. Match `VERSION` in `src/cli.blood`, `src/package.blood`, `package.json`
   and `package-lock.json` to the release version. Test with Docker, Bash,
   curl and GnuPG from the root:
   `bash packaging/arch/validate.sh "$(mktemp -d)/out" v0.0.2`.
   CI downloads both signed `v0.0.1` packages and verifies them against
   `packaging/bloodflow.asc`. A network-isolated Arch container upgrades
   each to the candidate, checks the version and scan results, removes it
   and tests a fresh installation. The candidate uses a disposable signing
   key for these checks. The build output remains unsigned.
2. Merge to `main`, then publish a stable GitHub release tagged `vX.Y.Z`
   at the reviewed commit. Leave release assets mutable until upload.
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
