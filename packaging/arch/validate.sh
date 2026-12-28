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
cp -r "$dest" "$tmp/repo"
export GNUPGHOME=$tmp/gpg
mkdir -m700 "$GNUPGHOME"
gpg --batch --passphrase '' --quick-gen-key 'Disposable build test' ed25519 sign 1d
SIGNER=$(gpg --with-colons --list-keys | awk -F: '/^fpr/ {print $10;exit}')
export SIGNER
gpg --armor --export "$SIGNER" > "$tmp/repo/bloodflow.asc"
bash packaging/arch/sign.sh "$tmp/repo"
gpg --verify "$tmp/repo/SHA256SUMS.sig" "$tmp/repo/SHA256SUMS"
docker run --rm --network none -u root -e SIGNER \
    -v "$tmp/repo:/repo:ro" -v "$PWD/packaging/arch:/scripts:ro" \
    bloodflow-arch:validation bash /scripts/test.sh
