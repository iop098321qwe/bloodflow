#!/usr/bin/env bash
set -euo pipefail
cd "$1"
sign() {
    gpg --batch --local-user "$SIGNER" --detach-sign "$1"
}
for file in ./*.pkg.tar.zst bloodflow.db bloodflow.files; do
    sign "$file"
done
sha256sum VERSION bloodflow* > SHA256SUMS
sign SHA256SUMS
sha256sum -c SHA256SUMS
