#!/usr/bin/env bash
# Isolated CI availability probe; never install/extract packages or modify APT sources.
set -eo pipefail
cd /work
OUT=/work/ci-results/ch13-w08-bt-probe
mkdir -p "$OUT"
apt-get update 2>&1 | tee "$OUT/apt-update.log"
base=https://snapshots.ros.org/jazzy/2026-10-05/ubuntu/pool/main/r
rc=0
while read -r pkg ver hash; do
  file="${pkg}_${ver}_amd64.deb"
  url="$base/$pkg/$file"
  apt-cache policy "$pkg" > "$OUT/$pkg.policy.txt"
  apt-cache show "$pkg" > "$OUT/$pkg.current.txt"
  printf '%s\n' "$url" > "$OUT/$pkg.url.txt"
  tmp="$(mktemp -d)"
  if curl --proto '=https' --proto-redir '=https' --connect-timeout 15 --max-time 90 -fSL "$url" -o "$tmp/$file" > "$OUT/$pkg.download.log" 2>&1; then
    actual="$(sha256sum "$tmp/$file" | cut -d' ' -f1)"
    printf 'expected=%s\nactual=%s\n' "$hash" "$actual" > "$OUT/$pkg.sha.txt"
    if [[ "$actual" == "$hash" ]] && [[ "$(dpkg-deb -f "$tmp/$file" Package)" == "$pkg" ]] && [[ "$(dpkg-deb -f "$tmp/$file" Version)" == "$ver" ]] && [[ "$(dpkg-deb -f "$tmp/$file" Architecture)" == amd64 ]]; then
      echo "EXACT_SNAPSHOT_PASS $pkg" | tee "$OUT/$pkg.result.txt"
    else
      echo "EXACT_SNAPSHOT_MISMATCH $pkg" | tee "$OUT/$pkg.result.txt"; rc=1
    fi
  else
    echo "EXACT_SNAPSHOT_UNAVAILABLE $pkg" | tee "$OUT/$pkg.result.txt"; rc=1
  fi
  rm -f -- "$tmp/$file"
  rmdir -- "$tmp"
done <<'PINS'
ros-jazzy-py-trees-ros 2.6.0-1noble.20261006.034533 ad720943b8e008ea4c1bbf5b57926576b2dffd8e046b65875b0a85f41f7b4489
ros-jazzy-py-trees-ros-interfaces 2.1.2-1noble.20260911.113643 7efb8737c16f719c587c45bf634a673f23eea7375c0bff74c7a0faea28238876
PINS
exit "$rc"
