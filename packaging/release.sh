#!/usr/bin/env bash
# Select the highest stable release, independent of GitHub's Latest flag.
set -euo pipefail
releases=$(gh api --paginate "repos/$GITHUB_REPOSITORY/releases?per_page=100" \
    --jq '.[] | select(.draft == false and .prerelease == false) |
    [.tag_name, any(.assets[]; .name == "SHA256SUMS.sig")] | @tsv' |
    awk '$1 ~ /^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/' |
    sort -Vr)
latest=$(awk 'NR==1 {print $1}' <<< "$releases")
ready=$(awk '$2=="true" {print $1;exit}' <<< "$releases")
case $1 in
    check)
        [[ -n $latest && $latest == "$2" && $ready != "$2" ]]
        exit
        ;;
    aur) [[ -n $ready && $latest == "$ready" && $ready == "$2" ]] ;;
    pages) [[ -n $ready ]] || exit 0 ;;
    *) exit 2 ;;
esac

key=$(realpath packaging/bloodflow.asc)
mkdir -p "$3"
cd "$3"
gh release download "$ready" -R "$GITHUB_REPOSITORY" \
    -p 'bloodflow*' -p VERSION -p 'SHA256SUMS*'
gpg --dearmor < "$key" > keyring.gpg
gpgv --keyring "$PWD/keyring.gpg" SHA256SUMS.sig SHA256SUMS
sha256sum --strict -c SHA256SUMS
grep -Fx "$ready" VERSION
for file in VERSION bloodflow{,-bin}.{PKGBUILD,SRCINFO} \
    bloodflow{,-bin}-"${ready#v}"-1-x86_64.pkg.tar.zst{,.sig} \
    bloodflow.{db,files}{,.sig}; do
    grep -Fqx "  $file" < <(cut -c65- SHA256SUMS)
done
if [[ $1 == pages ]]; then
    mkdir -p "$GITHUB_WORKSPACE/site/arch/x86_64"
    cp bloodflow{,-bin}-"${ready#v}"-1-x86_64.pkg.tar.zst{,.sig} \
        bloodflow.{db,files}{,.sig} "$GITHUB_WORKSPACE/site/arch/x86_64/"
fi
