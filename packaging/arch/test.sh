#!/usr/bin/env bash
# Run only in a disposable container. Exercise signed sync and upgrades.
set -euo pipefail
[[ -e /.dockerenv && $EUID == 0 ]]
cd /repo
pacman-key --init
pacman-key --add bloodflow.asc
pacman-key --lsign-key "$SIGNER"
cat >> /etc/pacman.conf <<'EOF'
[bloodflow]
SigLevel = Required DatabaseRequired
Server = file:///repo
EOF
sed -i '/^\[core\]/,/^\[bloodflow\]/{ /^\[bloodflow\]/!d; }' /etc/pacman.conf
pacman -Sy
for pkg in bloodflow bloodflow-bin; do
    pacman -S --noconfirm "bloodflow/$pkg"
    bloodflow --help
    # Simulate the installed version preceding the first release.
    dir=$(find /var/lib/pacman/local -name "$pkg-[0-9]*" -type d)
    sed -i '/^%VERSION%$/{n;s/.*/0.0.0-1/;}' "$dir/desc"
    mv "$dir" "/var/lib/pacman/local/$pkg-0.0.0-1"
    pacman -Su --noconfirm
    [[ $(pacman -Q "$pkg") == "$(pacman -Sl bloodflow | awk -v p="$pkg" '$2==p {print p,$3}')" ]]
    pacman -R --noconfirm "$pkg"
    [[ ! -e /usr/bin/bloodflow ]]
done
