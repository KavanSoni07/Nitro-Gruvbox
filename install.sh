#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
source ./lock.sh
(( EUID != 0 )) || { echo 'Run as your desktop user.' >&2; exit 1; }
mapfile -t packages < packages.txt
(( ${#packages[@]} > 0 )) || exit 1
for package in "${packages[@]}"; do
    [[ $package =~ ^[a-z0-9][a-z0-9+.-]+$ ]] || { echo "Invalid package name" >&2; exit 1; }
done
printf ' %s' "${packages[@]}"
echo
read -r -p 'Approve sudo for apt update and package installation? [y/N] ' answer
[[ $answer == [Yy] ]] || exit 1
check_desktop_idle() {
    python3 -B -c 'from desktop import verify_idle
try:
    verify_idle(True)
except ValueError as error:
    raise SystemExit(str(error))'
}
sudo -v
check_desktop_idle
sudo apt-get update
check_desktop_idle
sudo apt-get install -- "${packages[@]}"
