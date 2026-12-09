#!/usr/bin/env bash
set -euo pipefail
# Distinct X window ID, not merely a changed title or indentation.
awk 'FILENAME==ARGV[1] {if ($1 ~ /^0x[0-9a-fA-F]+$/) seen[$1]=1;next}
  $1 ~ /^0x[0-9a-fA-F]+$/ && !($1 in seen) && tolower($0) ~ /figure [0-9]|actual urdf|trajectory|hip-local/ {print;found=1}
  END {exit !found}' "$1" "$2"
