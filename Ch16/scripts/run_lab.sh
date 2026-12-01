#!/usr/bin/env bash
set -Eeuo pipefail
[[ $# == 2 && "$1" =~ ^16\.[1-8]$ && "$2" == --guide ]] || exit 2
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cat "$here/docs/LAB_16_${1#16.}_GUIDE_KO.md"
