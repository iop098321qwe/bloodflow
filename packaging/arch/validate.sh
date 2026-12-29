#!/usr/bin/env bash
set -euo pipefail
dest=$(realpath "$1")
[[ ! -e $dest ]]
shift
docker build -q -t bloodflow-arch:validation packaging/arch
id=$(docker create -v "$PWD:/src:ro" bloodflow-arch:validation \
    bash /src/packaging/arch/build.sh "$@")
trap 'docker rm -f "$id" >/dev/null; rm -rf "${tmp:?}"' EXIT
tmp=$(mktemp -d)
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
export BASELINE=0.0.1-1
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
    -v "$tmp/repo:/repo:ro" -v "$PWD/packaging/arch:/scripts:ro" \
    bloodflow-arch:validation bash /scripts/test.sh
