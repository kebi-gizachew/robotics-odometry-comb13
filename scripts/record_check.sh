#!/usr/bin/env bash
# Environment / recording / artifact checks for Parts 3 and 6.
#
# Modes:
#   preflight  Check host, ROS 2, workspace build, tools, configs, optional bag.
#   record     Record a set of ROS topics to a bag for a duration.
#   verify     Check that a run output directory contains the expected artifacts.
#
# Usage:
#   scripts/record_check.sh [--mode preflight] [--bag PATH]
#   scripts/record_check.sh --mode record --out results/part3/topics_bag \
#       --topics "/Odometry /path" --duration 30
#   scripts/record_check.sh --mode verify --dir results/part3/fastlio2_part3 [--gt]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="preflight"
BAG=""
OUT=""
TOPICS=""
DURATION="0"
DIR=""
HAS_GT=0
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="$2"; shift ;;
    --bag) BAG="$2"; shift ;;
    --out) OUT="$2"; shift ;;
    --topics) TOPICS="$2"; shift ;;
    --duration) DURATION="$2"; shift ;;
    --dir) DIR="$2"; shift ;;
    --gt) HAS_GT=1 ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

PASS=0
FAIL=0
WARN=0

ok()   { PASS=$((PASS + 1)); echo "[PASS] $*"; }
bad()  { FAIL=$((FAIL + 1)); echo "[FAIL] $*"; }
warn() { WARN=$((WARN + 1)); echo "[WARN] $*"; }

case "$MODE" in
  preflight)
    echo "=== Preflight check: $(uname -a) ==="
    DISTRO="${ROS_DISTRO:-unknown}"
    if [ -f "/opt/ros/${ROS_DISTRO:-humble}/setup.bash" ]; then
      # shellcheck disable=SC1090
      source "/opt/ros/${ROS_DISTRO:-humble}/setup.bash"
      DISTRO="${ROS_DISTRO:-humble}"
    fi
    if [ "$DISTRO" != "unknown" ] || command -v ros2 >/dev/null 2>&1; then
      ok "ROS 2 detected (ROS_DISTRO=$DISTRO)"
    else
      bad "ROS 2 not found (source /opt/ros/<distro>/setup.bash)"
    fi
    for c in ros2 colcon rosdep; do
      if command -v "$c" >/dev/null 2>&1; then ok "$c found"; else bad "$c not found"; fi
    done
    for c in evo_ape evo_rpe; do
      if command -v "$c" >/dev/null 2>&1; then ok "$c found"; else
        bad "$c not found (install evo: pip install evo --upgrade --no-binary evo)"
      fi
    done
    if command -v python3 >/dev/null 2>&1; then ok "python3 found: $(python3 --version 2>&1)"; else bad "python3 not found"; fi

    for f in scripts/fetch_sources.sh scripts/build_ws.sh scripts/run_part3_fastlio2.sh \
             scripts/run_part6_bonus.sh scripts/eval_evo.py \
             configs/fastlio2_override.yaml configs/pointlio_override.yaml \
             configs/part6_sweep.yaml docs/error_log.md; do
      if [ -f "$ROOT/$f" ]; then ok "file $f"; else bad "missing $f"; fi
    done

    for d in "$ROOT/src/FAST_LIO_ROS2" "$ROOT/src/point_lio_ros2"; do
      if [ -d "$d/.git" ]; then ok "source repo $(basename "$d") present"; else
        warn "source repo missing: $d (run scripts/fetch_sources.sh)"
      fi
    done

    if [ -f "$ROOT/install/setup.bash" ]; then ok "workspace built (install/setup.bash)"; else
      bad "workspace not built (run scripts/build_ws.sh)"
    fi

    if command -v ros2 >/dev/null 2>&1; then
      if ros2 pkg prefix fast_lio >/dev/null 2>&1; then ok "package fast_lio built"; else warn "package fast_lio not built/sourced"; fi
      if ros2 pkg prefix point_lio >/dev/null 2>&1; then ok "package point_lio built"; else warn "package point_lio not built/sourced"; fi
      if ros2 pkg prefix livox_ros_driver2 >/dev/null 2>&1; then ok "livox_ros_driver2 sourced"; else warn "livox_ros_driver2 not sourced"; fi
    fi

    if [ -n "$BAG" ]; then
      if [ -e "$BAG" ]; then
        ok "bag exists: $BAG"
        if command -v ros2 >/dev/null 2>&1; then
          echo "--- ros2 bag info ---"
          ros2 bag info "$BAG" || warn "ros2 bag info failed"
        fi
      else
        bad "bag not found: $BAG"
      fi
    fi

    echo "=== Summary: PASS=$PASS FAIL=$FAIL WARN=$WARN ==="
    [ "$FAIL" -eq 0 ]
    ;;

  record)
    if [ -z "$OUT" ] || [ -z "$TOPICS" ]; then
      echo "ERROR: --out and --topics are required in record mode." >&2
      exit 2
    fi
    if [ "$DRY_RUN" = 1 ]; then
      echo "(dry-run) ros2 bag record -o $OUT $TOPICS"
      exit 0
    fi
    DISTRO="${ROS_DISTRO:-humble}"
    if [ -f "/opt/ros/$DISTRO/setup.bash" ]; then
      # shellcheck disable=SC1090
      source "/opt/ros/$DISTRO/setup.bash"
    fi
    if ! command -v ros2 >/dev/null 2>&1; then
      echo "ERROR: ros2 not found." >&2
      exit 1
    fi
    mkdir -p "$(dirname "$OUT")"
    # shellcheck disable=SC2086
    if [ "$DURATION" != "0" ] && [ "$DURATION" != "0.0" ]; then
      set +e
      timeout -s INT "$DURATION" ros2 bag record -o "$OUT" $TOPICS
      rc=$?
      set -e
      if [ -d "$OUT" ]; then echo "[PASS] recorded bag: $OUT (timeout rc=$rc)"; exit 0; fi
      echo "[FAIL] bag directory not created: $OUT" >&2
      exit 1
    else
      echo "Recording until Ctrl-C: $TOPICS -> $OUT"
      # shellcheck disable=SC2086
      ros2 bag record -o "$OUT" $TOPICS
    fi
    ;;

  verify)
    if [ -z "$DIR" ]; then
      echo "ERROR: --dir is required in verify mode." >&2
      exit 2
    fi
    [ -d "$DIR" ] && ok "run dir exists: $DIR" || bad "run dir missing: $DIR"
    for f in run_manifest.txt config_used.yaml logs/launch.log logs/record.log logs/play.log; do
      if [ -e "$DIR/$f" ]; then ok "present: $f"; else bad "missing: $f"; fi
    done
    if [ -d "$DIR/odom_bag" ]; then ok "present: odom_bag"; else bad "missing: odom_bag"; fi
    if [ -f "$DIR/est.tum" ]; then ok "present: est.tum"; else warn "missing: est.tum (run eval_evo.py --extract-bag)"; fi
    if [ "$HAS_GT" = 1 ]; then
      for f in summary.json summary.csv; do
        if [ -f "$DIR/$f" ]; then ok "present: $f"; else bad "missing: $f"; fi
      done
      shopt -s nullglob
      plots=("$DIR"/*_ape.png "$DIR"/*_rpe.png)
      shopt -u nullglob
      if [ "${#plots[@]}" -gt 0 ]; then
        ok "plots present: ${plots[*]}"
      else
        warn "no *_ape.png / *_rpe.png plots found"
      fi
    fi
    echo "=== Summary: PASS=$PASS FAIL=$FAIL WARN=$WARN ==="
    [ "$FAIL" -eq 0 ]
    ;;

  *)
    echo "ERROR: unknown mode: $MODE" >&2
    exit 2
    ;;
esac
