#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
source ./lock.sh
exec python3 -B desktop.py
