#!/usr/bin/env bash
# Run only in a disposable container. Exercise signed sync and upgrades.
set -euo pipefail
[[ -e /.dockerenv && $EUID == 0 ]]
cd /repo
pacman-key --init
pacman-key --add bloodflow.asc
pacman-key --lsign-key "$SIGNER"
pacman-key --add /previous/bloodflow.asc
pacman-key --lsign-key 70FF8B8678131B53CA91A36031009B52802830BF
sed -i 's/^LocalFileSigLevel.*/LocalFileSigLevel = Required/' /etc/pacman.conf
cat >> /etc/pacman.conf <<'EOF'
[bloodflow]
SigLevel = Required DatabaseRequired
Server = file:///repo
EOF
sed -i '/^\[core\]/,/^\[bloodflow\]/{ /^\[bloodflow\]/!d; }' /etc/pacman.conf
pacman -Sy
version=$(<VERSION)
fixture=$(mktemp -d)
git -C "$fixture" init -q -b main
echo "local changes" > "$fixture/file"
check_install() {
    [[ $(pacman -Q "$pkg") == "$pkg ${version#v}-1" ]]
    [[ $(bloodflow --version) == "bloodflow ${version#v}" ]]
    bloodflow --doctor
    [[ $(bloodflow --json "$fixture") == "$before" ]]
    [[ $(bloodflow --cli "$fixture") == "$table" ]]
    [[ $(bloodflow "$fixture") == "$table" ]]
    [[ $(<"$fixture/file") == "local changes" ]]
}
remove_package() {
    pacman -R --noconfirm "$pkg"
    [[ ! -e /usr/bin/bloodflow ]]
}
for pkg in bloodflow bloodflow-bin; do
    [[ $(vercmp "${version#v}-1" "$BASELINE") -gt 0 ]]
    pacman -U --noconfirm "/previous/$pkg-$BASELINE-x86_64.pkg.tar.zst"
    [[ $(pacman -Q "$pkg") == "$pkg $BASELINE" ]]
    cp /usr/bin/bloodflow /tmp/previous-bloodflow
    table=$(bloodflow "$fixture")
    [[ $table == *REPOSITORY* ]]
    before=$(bloodflow --json "$fixture")
    [[ $before == *'"untracked":1'* ]]
    pacman -Su --noconfirm
    check_install
    python -B /tests/compatibility.py /tmp/previous-bloodflow /usr/bin/bloodflow
    remove_package
    pacman -S --noconfirm "bloodflow/$pkg"
    check_install
    remove_package
done
