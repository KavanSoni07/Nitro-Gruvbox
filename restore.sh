#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077
if [[ ${1:-} == --check && $# == 1 ]]; then
    exec python3 -B review.py snapshot
fi
(( EUID != 0 )) || { echo 'Run as your desktop user.' >&2; exit 1; }
source ./lock.sh
exec python3 -B restore.py "$@"
