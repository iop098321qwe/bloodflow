#!/usr/bin/env bash
# Check a signed release directory against a separately trusted public key.
# Optionally compare the deployed pacman repository with the verified files.
set -euo pipefail
export LC_ALL=C
tag=${1:?expected vX.Y.Z}
[[ $tag =~ ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]
version=${tag#v}
key=$(realpath "${3:?trusted public key required}")
site=${4:-}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "${2:?release directory required}"
trap 'echo "Verification failed for $tag at line $LINENO" >&2' ERR

gpg --dearmor < "$key" > "$tmp/trusted.gpg"
verify() {
    gpgv --keyring "$tmp/trusted.gpg" "$1.sig" "$1"
}
verify SHA256SUMS

# Check the complete inventory before interpreting any manifest paths.
signed=(bloodflow.{db,files} bloodflow{,-bin}-"$version"-1-x86_64.pkg.tar.zst)
repo=("${signed[@]}" "${signed[@]/%/.sig}")
files=(VERSION bloodflow.asc "bloodflow-$version-"{source,linux-x86_64}.tar.gz
       bloodflow{,-bin}.{PKGBUILD,SRCINFO} "${repo[@]}")
diff -u <(printf '%s\n' "${files[@]}" | sort) <(cut -c67- SHA256SUMS | sort)
sha256sum --strict --check SHA256SUMS
cmp VERSION <(printf '%s\n' "$tag")
# A renewed key can differ from an older release's export. The primary
# fingerprint must stay the same, and the checkout key verifies every file.
primary() {
    gpg --batch --homedir "$tmp" --with-colons --show-keys "$1" |
        awk -F: '$1=="pub" {pub=1} $1=="fpr" && pub {print $10; pub=0}'
}
trusted=$(primary "$key")
[[ $trusted =~ ^[A-F0-9]{40}$ && $(primary bloodflow.asc) == "$trusted" ]]
for file in "${signed[@]}"; do verify "$file"; done

# Verify metadata without executing the downloaded recipes or binaries.
for pkg in bloodflow bloodflow-bin; do
    base=$pkg-$version-1
    file=$base-x86_64.pkg.tar.zst
    digest=$(sha256sum "$file" | cut -d' ' -f1)
    for db in bloodflow.db bloodflow.files; do
        tar -xOf "$db" "$base/desc" | awk -v name="$pkg" -v version="$version-1" \
            -v file="$file" -v digest="$digest" '
            /^%NAME%$/      { getline; n = ($0 == name) }
            /^%VERSION%$/   { getline; v = ($0 == version) }
            /^%FILENAME%$/  { getline; f = ($0 == file) }
            /^%SHA256SUM%$/ { getline; s = ($0 == digest) }
            END { exit !(n && v && f && s) }'
    done
    tar -xOf bloodflow.files "$base/files" | grep -Fx 'usr/bin/bloodflow' >/dev/null
    if [[ $pkg == bloodflow ]]; then
        archive=bloodflow-$version-source.tar.gz
        required=(workspace.blood package.lock src/{main,package}.blood
                  tests/{benchmark,integration}.py)
    else
        archive=bloodflow-$version-linux-x86_64.tar.gz
        required=(bloodflow)
    fi
    tar -tzf "$archive" > "$tmp/members"
    for member in README.md LICENSE "${required[@]}"; do
        grep -Fxq "bloodflow-$version/$member" "$tmp/members"
    done
    if grep -E '(^|/)__pycache__(/|$)|\.py[co]$' "$tmp/members" >&2; then
        echo "Unexpected Python cache in $archive" >&2
        exit 1
    fi
    checksum=$(sha256sum "$archive" | cut -d' ' -f1)
    grep -Fxq "pkgname=$pkg" "$pkg.PKGBUILD"
    grep -Fxq "pkgver=$version" "$pkg.PKGBUILD"
    grep -Fq "sha256sums=('$checksum'" "$pkg.PKGBUILD"
    grep -Fxq "pkgname = $pkg" "$pkg.SRCINFO"
    grep -Fxq $'\tpkgver = '"$version" "$pkg.SRCINFO"
    grep -Fxq $'\tsha256sums = '"$checksum" "$pkg.SRCINFO"
done
echo "Verified $tag: ${#files[@]} checksums, five signatures, recipes and both pacman indexes."

[[ -n $site ]] || exit 0
compare_live() {
    local file=$1 url=$2
    curl --proto '=https' -fsSL --connect-timeout 5 --max-time 30 \
        -o "$tmp/live" "$url" && cmp "$file" "$tmp/live"
}
check_site() {
    local file
    compare_live "$key" "${site%/}/bloodflow.asc" || return 1
    for file in "${repo[@]}"; do
        compare_live "$file" "${site%/}/arch/x86_64/$file" || return 1
    done
}
# Pages may serve the preceding database briefly after deployment.
for attempt in {1..7}; do
    if check_site; then
        echo "Verified the published key and eight pacman files for $tag."
        exit 0
    fi
    if (( attempt < 7 )); then sleep 20; fi
done
echo "The deployed repository at $site does not match $tag." >&2
exit 1
