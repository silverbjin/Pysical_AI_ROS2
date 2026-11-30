#!/usr/bin/env bash
set -Eeuo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
umask 077
export PYTHONDONTWRITEBYTECODE=1
exec python3 "$here/owner_runner.py" "$@"
