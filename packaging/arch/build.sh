#!/usr/bin/env bash
# Run as builder inside the Arch image, with the checkout mounted at /src.
set -euo pipefail
version=$(sed -n 's/^    version: "\(.*\)"/\1/p' /src/src/package.blood)
[[ $version =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]]
[[ ${1:-v$version} == "v$version" ]]
python - "$version" <<'PY'
import json, sys
package = json.load(open("/src/package.json"))
lock = json.load(open("/src/package-lock.json"))
if not package["version"] == lock["version"] == lock["packages"][""]["version"] == sys.argv[1]:
    sys.exit("Blood and npm release versions differ")
PY
base=bloodflow-$version
out=$PWD/out
mkdir -p "$out" compiler "$base"/{licenses,vendor,src,tests}
# Local benchmarks leave Python bytecode in the checkout.
cp -P /src/{README.md,LICENSE,workspace.blood,package.lock} "$base/"
cp -P /src/src/*.blood "$base/src/"
cp -P /src/tests/{benchmark,compatibility,integration}.py "$base/tests/"
tool=blood-0.0.25-linux-x86_64.tar.gz
curl -fLsS --retry 3 -o "$tool" \
    "https://github.com/anomalyco/blood/releases/download/v0.0.25/$tool"
echo "0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84  $tool" | sha256sum -c -
tar xf "$tool" -C compiler
cp compiler/LICENSE "$base/licenses/Blood-MIT"
cp compiler/{THIRD-PARTY-NOTICES.md,UNICODE-LICENSE.txt} "$base/licenses/"
export PATH="$PWD/compiler:$PATH" BLOOD_CPU=generic
(
    cd "$base"
    blood pkg fetch
    cp "$HOME"/.cache/blood/v1/pkgs/.{git,tag,ws}-* vendor/
    while IFS= read -r hash; do
        cp -R "$HOME/.cache/blood/v1/pkgs/$hash" vendor/
    done < <(sed -n 's/.*hash: "blake3:\([a-f0-9]*\)"/\1/p' package.lock)
    blood check
    blood lint
)
tar czf "$out/$base-source.tar.gz" "$base"

package() {
    local name=$1 archive=$2
    mkdir "$name"
    (
        cd "$name"
        cp "$out/$archive" .
        if [[ $name == bloodflow ]]; then cp "../$tool" .; fi
        sed -e "s/@VERSION@/$version/g" \
            -e "s/@SHA256@/$(sha256sum "$archive" | cut -d' ' -f1)/g" \
            "/src/packaging/aur/$name/PKGBUILD.in" > PKGBUILD
        makepkg --printsrcinfo > .SRCINFO
        makepkg --cleanbuild --noconfirm
        bsdtar -tvf ./*.pkg.tar.zst | awk '$3 != "root" || $4 != "root" {exit 1}'
        namcap PKGBUILD ./*.pkg.tar.zst | tee lint.log
        if grep -q ' E: ' lint.log; then exit 1; fi
        cp ./*.pkg.tar.zst "$out/"
        cp PKGBUILD "$out/$name.PKGBUILD"
        cp .SRCINFO "$out/$name.SRCINFO"
    )
}
package bloodflow "$base-source.tar.gz"
cp "bloodflow/src/$base/bloodflow" "$base/"
tar czf "$out/$base-linux-x86_64.tar.gz" "$base"/{bloodflow,README.md,LICENSE,licenses}
mkdir portable
tar xzf "$out/$base-linux-x86_64.tar.gz" -C portable
python "$base/tests/integration.py" --binary "portable/$base/bloodflow"
package bloodflow-bin "$base-linux-x86_64.tar.gz"
cd "$out"
echo "v$version" > VERSION
repo-add bloodflow.db.tar.gz ./*.pkg.tar.zst
cp --remove-destination bloodflow.db.tar.gz bloodflow.db
cp --remove-destination bloodflow.files.tar.gz bloodflow.files
rm bloodflow.{db,files}.tar.gz
