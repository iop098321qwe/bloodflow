#!/usr/bin/env bash
set -euo pipefail
dest=$(realpath "$1")
[[ ! -e $dest ]]
shift
export BASELINE=0.0.2-1
tmp=$(mktemp -d)
trap 'rm -rf "${tmp:?}"' EXIT
src=$PWD
node .versionrc.cjs
# Before the release cut, exercise a real upgrade in an isolated copy.
# Tagged builds must always match the committed checkout exactly.
if [[ -z ${1:-} ]] && grep -Fxq "    version: \"${BASELINE%-*}\"" src/package.blood; then
    src=$tmp/preview
    mkdir "$src"
    cp -R .versionrc.cjs package.json package-lock.json README.md LICENSE \
        workspace.blood package.lock src tests packaging "$src/"
    (
        cd "$src"
        npx --yes commit-and-tag-version@13.6.3 --release-as patch \
            --skip.changelog --skip.commit --skip.tag
    )
    node tests/versioning.cjs "$src"
fi
docker build -q -t bloodflow-arch:validation packaging/arch
id=$(docker create -v "$src:/src:ro" bloodflow-arch:validation \
    bash /src/packaging/arch/build.sh "$@")
trap 'docker rm -f "$id" >/dev/null; rm -rf "${tmp:?}"' EXIT
docker start -a "$id"
docker cp "$id:/build/out" "$dest"
cp -R "$dest" "$tmp/repo"
export GNUPGHOME=$tmp/gpg
mkdir -m700 "$GNUPGHOME"
gpg --batch --passphrase '' --quick-gen-key 'Disposable build test' ed25519 sign 1d
SIGNER=$(gpg --with-colons --list-keys | awk -F: '/^fpr/ {print $10;exit}')
export SIGNER
gpg --armor --export "$SIGNER" > "$tmp/test.asc"
cp "$tmp/test.asc" "$tmp/repo/bloodflow.asc"
bash packaging/arch/sign.sh "$tmp/repo"
bash packaging/verify.sh "$(<"$dest/VERSION")" "$tmp/repo" "$tmp/test.asc"

# Use the original public packages as upgrade fixtures. Keep them outside
# both the candidate repository and the unsigned build artifact.
previous=$tmp/previous
mkdir "$previous"
cp packaging/bloodflow.asc "$previous/"
gpg --dearmor < "$previous/bloodflow.asc" > "$tmp/release.gpg"
url=https://github.com/iop098321qwe/bloodflow/releases/download/v${BASELINE%-*}
for pkg in bloodflow bloodflow-bin; do
    file=$pkg-$BASELINE-x86_64.pkg.tar.zst
    for asset in "$file" "$file.sig"; do
        curl --proto '=https' -fsSL --retry 3 --max-time 90 \
            -o "$previous/$asset" "$url/$asset"
    done
    gpgv --keyring "$tmp/release.gpg" "$previous/$file.sig" "$previous/$file"
done
docker run --rm --network none -u root -e SIGNER -e BASELINE \
    -v "$previous:/previous:ro" \
    -v "$src/tests:/tests:ro" \
    -v "$tmp/repo:/repo:ro" -v "$PWD/packaging/arch:/scripts:ro" \
    bloodflow-arch:validation bash /scripts/test.sh
