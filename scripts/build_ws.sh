#!/usr/bin/env bash
# Build the ROS 2 workspace (repo root) with colcon.
# Usage: scripts/build_ws.sh [--dry-run] [--no-fetch] [--ros-distro <name>]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRY_RUN=0
DO_FETCH=1
DISTRO="${ROS_DISTRO:-humble}"

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --no-fetch) DO_FETCH=0 ;;
    --ros-distro) DISTRO="$2"; shift ;;
    -h|--help)
      echo "Usage: $0 [--dry-run] [--no-fetch] [--ros-distro <name>]"
      exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

if [ "$DRY_RUN" != 1 ]; then
  if [ -f "/opt/ros/$DISTRO/setup.bash" ]; then
    # shellcheck disable=SC1090
    source "/opt/ros/$DISTRO/setup.bash"
  fi
  if ! command -v ros2 >/dev/null 2>&1; then
    echo "ERROR: ROS 2 not found (checked /opt/ros/$DISTRO/setup.bash and PATH)." >&2
    echo "Install ROS 2 (Humble recommended) or pass --ros-distro <name>." >&2
    exit 1
  fi
  echo "[ros] ROS_DISTRO=${ROS_DISTRO:-$DISTRO}"
fi

if [ "$DO_FETCH" = 1 ]; then
  if [ "$DRY_RUN" = 1 ]; then
    bash "$ROOT/scripts/fetch_sources.sh" --dry-run
  else
    bash "$ROOT/scripts/fetch_sources.sh"
  fi
fi

cd "$ROOT"

if [ "$DRY_RUN" = 1 ]; then
  echo "(dry-run) rosdep install --from-paths src --ignore-src -r -y"
  echo "(dry-run) colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release"
  echo "(dry-run) source install/setup.bash"
  exit 0
fi

if ! command -v rosdep >/dev/null 2>&1; then
  echo "WARN: rosdep not found; install dependencies manually (README prerequisites)." >&2
else
  rosdep install --from-paths src --ignore-src -r -y
fi

if command -v ros2 >/dev/null 2>&1; then
  if ! ros2 pkg prefix livox_ros_driver2 >/dev/null 2>&1; then
    echo "WARN: livox_ros_driver2 not found in sourced workspace." >&2
    echo "      Both upstream packages may fail to build without it (see README)." >&2
  fi
fi

colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release

echo
echo "Build finished. Source the workspace before running:"
echo "  source $ROOT/install/setup.bash"
