#!/usr/bin/env bash
# Select the highest stable release, independent of GitHub's Latest flag.
set -euo pipefail
if [[ $1 == verify ]]; then
    GITHUB_REPOSITORY=${GITHUB_REPOSITORY:-iop098321qwe/bloodflow}
fi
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
    verify)
        [[ -n $ready && $latest == "$ready" && ( $2 == latest || $2 == "$ready" ) ]] || {
            echo "Expected $2; latest stable release: $latest, signed: $ready" >&2
            exit 1
        }
        ;;
    pages) [[ -n $ready ]] || exit 0 ;;
    *) exit 2 ;;
esac

mkdir -p "$3"
gh release download "$ready" -R "$GITHUB_REPOSITORY" \
    -p 'bloodflow*' -p VERSION -p 'SHA256SUMS*' --dir "$3"
bash packaging/verify.sh "$ready" "$3" packaging/bloodflow.asc "${4:-}"
if [[ $1 == pages ]]; then
    cd "$3"
    mkdir -p "$GITHUB_WORKSPACE/site/arch/x86_64"
    cp bloodflow{,-bin}-"${ready#v}"-1-x86_64.pkg.tar.zst{,.sig} \
        bloodflow.{db,files}{,.sig} "$GITHUB_WORKSPACE/site/arch/x86_64/"
fi
