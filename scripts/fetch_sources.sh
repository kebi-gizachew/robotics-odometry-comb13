#!/usr/bin/env bash
# Fetch the two pinned upstream ROS 2 packages into src/.
# Usage: scripts/fetch_sources.sh [--dry-run]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRY_RUN=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    -h|--help) echo "Usage: $0 [--dry-run]"; exit 0 ;;
    *) echo "Unknown argument: $arg" >&2; exit 2 ;;
  esac
done

FAST_URL="https://github.com/SaxionMechatronics/FAST_LIO_ROS2.git"
FAST_BRANCH="ros2"
FAST_COMMIT="60c76192e83c078e5817f57aed05af2e2edfa23d"

# NOTE: assignment sheet says dfloraaa/point_lio_ros2 (404); real owner is dfloreaa.
POINT_URL="https://github.com/dfloreaa/point_lio_ros2.git"
POINT_BRANCH="main"
POINT_COMMIT="a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7"

fetch_repo() {
  local name="$1" url="$2" branch="$3" commit="$4"
  local dest="$ROOT/src/$name"

  if [ -d "$dest/.git" ]; then
    local current
    current="$(git -C "$dest" rev-parse HEAD 2>/dev/null || true)"
    if [ "$current" = "$commit" ]; then
      echo "[ok] $name already at pinned commit $commit"
      return 0
    fi
    echo "[update] $name at ${current:-unknown} -> $commit"
    if [ "$DRY_RUN" = 1 ]; then
      echo "  (dry-run) git -C $dest fetch --depth 1 origin $commit && git -C $dest checkout --detach $commit"
      return 0
    fi
    git -C "$dest" fetch --depth 1 origin "$commit"
    git -C "$dest" checkout --detach "$commit"
  else
    if [ "$DRY_RUN" = 1 ]; then
      echo "  (dry-run) git clone --depth 1 --branch $branch $url $dest"
      echo "  (dry-run) git -C $dest fetch --depth 1 origin $commit && git -C $dest checkout --detach $commit"
      return 0
    fi
    mkdir -p "$ROOT/src"
    rm -rf "$dest"
    local ok=0 attempt
    for attempt in 1 2 3; do
      echo "[clone] $name (attempt $attempt/3): $url (branch $branch)"
      if git clone --depth 1 --branch "$branch" "$url" "$dest"; then
        ok=1
        break
      fi
      rm -rf "$dest"
      sleep 3
    done
    if [ "$ok" -ne 1 ]; then
      echo "ERROR: failed to clone $url after 3 attempts." >&2
      echo "Check network access to github.com and re-run: bash scripts/fetch_sources.sh" >&2
      exit 1
    fi
    if ! git -C "$dest" fetch --depth 1 origin "$commit"; then
      echo "WARN: could not fetch pinned commit $commit; staying on branch tip ${branch}." >&2
      echo "      Record actual HEAD with: git -C $dest rev-parse HEAD" >&2
    else
      git -C "$dest" checkout --detach "$commit"
    fi
  fi

  if [ -f "$dest/.gitmodules" ]; then
    echo "[submodule] $name"
    if [ "$DRY_RUN" = 1 ]; then
      echo "  (dry-run) git -C $dest submodule update --init --recursive"
    else
      git -C "$dest" submodule update --init --recursive || \
        echo "WARN: submodule update failed for $name; check docs/error_log.md" >&2
    fi
  fi

  local head
  head="$(git -C "$dest" rev-parse HEAD 2>/dev/null || echo 'not checked out')"
  echo "[done] $name -> $head"
}

echo "Workspace root: $ROOT"
fetch_repo "FAST_LIO_ROS2" "$FAST_URL" "$FAST_BRANCH" "$FAST_COMMIT"
fetch_repo "point_lio_ros2" "$POINT_URL" "$POINT_BRANCH" "$POINT_COMMIT"

echo
echo "Expected pinned commits:"
echo "  FAST_LIO_ROS2 : $FAST_COMMIT"
echo "  point_lio_ros2: $POINT_COMMIT"
echo "Reminder: install and source livox_ros_driver2 before building (see README)."
