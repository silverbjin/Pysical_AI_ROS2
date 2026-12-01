#!/usr/bin/env bash
# Immutable source checkout. No sudo, no host service changes, no LFS asset download.
set -Eeuo pipefail
: "${CH16_SOURCE_SHA:?full source PIN required}"
: "${CH16_BOOTSTRAP_SHA256:?published bootstrap digest required}"
pin="$CH16_SOURCE_SHA"
[[ "$pin" =~ ^[0-9a-f]{40}$ && "$CH16_BOOTSTRAP_SHA256" =~ ^[0-9a-f]{64}$ ]] || exit 2
actual="$(sha256sum "${BASH_SOURCE[0]}" | cut -d' ' -f1)"
[[ "$actual" == "$CH16_BOOTSTRAP_SHA256" ]] || { echo CH16_BOOTSTRAP_SHA_DRIFT >&2; exit 2; }
export GIT_LFS_SKIP_SMUDGE=1
umask 077
work="${CH16_WORK_ROOT:-$HOME/ch16-owner}"
mkdir -p "$work/sources"
work="$(realpath "$work")"
case "$work/" in "$(realpath "$HOME")/"*) ;; *) echo CH16_HOME_PATH_REQUIRED >&2; exit 2;; esac
src="$work/sources/$pin"
if [[ ! -e "$src" ]]; then
  tmp="$(mktemp -d "$work/sources/.fetch.XXXXXXXX")"
  trap 'rm -rf -- "$tmp"' EXIT
  git -C "$tmp" init -q
  git -C "$tmp" remote add origin https://github.com/silverbjin/Pysical_AI_ROS2.git
  git -C "$tmp" -c core.autocrlf=false fetch --depth=1 --filter=blob:none origin "$pin"
  [[ "$(git -C "$tmp" rev-parse FETCH_HEAD)" == "$pin" ]] || exit 2
  git -C "$tmp" sparse-checkout init --cone
  git -C "$tmp" sparse-checkout set Ch15 Ch16
  git -C "$tmp" -c core.autocrlf=false checkout --detach "$pin"
  [[ ! -e "$src" ]] || exit 2
  mv -T "$tmp" "$src"
  trap - EXIT
fi
[[ ! -L "$src" && "$(git -C "$src" rev-parse HEAD)" == "$pin" ]] || exit 2
[[ "$(git -C "$src" remote get-url origin)" == https://github.com/silverbjin/Pysical_AI_ROS2.git ]] || exit 2
[[ -z "$(git -C "$src" status --porcelain --untracked-files=all)" ]] || { echo CH16_SOURCE_DIRTY >&2; exit 2; }
cmp "${BASH_SOURCE[0]}" "$src/Ch16/scripts/bootstrap_ch16.sh" || exit 2
export CH16_WORK_ROOT="$work" CH16_BOOTSTRAP_VERIFIED_SHA256="$actual"
echo "CH16_SOURCE_SHA256_VERIFIED pin=$pin bootstrap=$actual"
exec bash "$src/Ch16/scripts/verify_ch16.sh" "$@"
