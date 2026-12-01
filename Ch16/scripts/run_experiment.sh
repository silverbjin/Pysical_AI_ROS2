#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 && "$1" == /* ]] || exit 2
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 "$here/scripts/g05_single_runner.py" "$1"
