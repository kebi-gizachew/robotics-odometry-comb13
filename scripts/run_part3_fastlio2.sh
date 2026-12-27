#!/usr/bin/env bash
# Part 3 primary replication: run FAST-LIO2 on a rosbag2 bag, optionally with RViz,
# record the odometry topic, and save logs under results/part3/<label>/.
#
# Usage:
#   scripts/run_part3_fastlio2.sh --bag /path/to/bag [options]
#
# Options:
#   --bag PATH          ROS 2 bag directory (or bag file); required unless --dry-run
#   --config PATH       YAML override file (default: configs/fastlio2_override.yaml)
#   --out DIR           Output root (default: results/part3)
#   --label NAME        Run label (default: fastlio2_part3)
#   --odom-topic TOPIC  Odometry topic to record/export (default: /Odometry)
#   --rviz true|false   Launch RViz via mapping_rviz.launch.py (default: true)
#   --rate FLOAT        Bag playback rate (default: 1.0)
#   --duration SECONDS  Stop playback after N s (default: 0 = full bag)
#   --dry-run           Print commands without executing them
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Clouds exceed the default Fast DDS shared-memory segment; see configs/fastdds_large_clouds.xml
export FASTRTPS_DEFAULT_PROFILES_FILE="${FASTRTPS_DEFAULT_PROFILES_FILE:-$ROOT/configs/fastdds_large_clouds.xml}"
# WSL2 only: RViz on the D3D12 GPU driver stalls the VM and hangs, so render on the CPU.
if grep -qi microsoft /proc/version; then export LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}" LP_NUM_THREADS="${LP_NUM_THREADS:-6}"; fi
BAG=""
CONFIG="$ROOT/configs/fastlio2_override.yaml"
OUT="$ROOT/results/part3"
LABEL="fastlio2_part3"
ODOM_TOPIC="/Odometry"
RVIZ="true"
RATE="1.0"
DURATION="0"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --bag) BAG="$2"; shift ;;
    --config) CONFIG="$2"; shift ;;
    --out) OUT="$2"; shift ;;
    --label) LABEL="$2"; shift ;;
    --odom-topic) ODOM_TOPIC="$2"; shift ;;
    --rviz) RVIZ="$2"; shift ;;
    --rate) RATE="$2"; shift ;;
    --duration) DURATION="$2"; shift ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

if [ ! -f "$CONFIG" ]; then
  echo "ERROR: config not found: $CONFIG" >&2
  exit 1
fi
if [ "$DRY_RUN" != 1 ] && [ -z "$BAG" ]; then
  echo "ERROR: --bag is required (use --dry-run to preview)." >&2
  exit 1
fi
if [ "$DRY_RUN" != 1 ] && [ ! -e "$BAG" ]; then
  echo "ERROR: bag not found: $BAG" >&2
  exit 1
fi

CFG_DIR="$(cd "$(dirname "$CONFIG")" && pwd)"
CFG_FILE="$(basename "$CONFIG")"
RUN_DIR="$OUT/$LABEL"

if [ "$DRY_RUN" = 1 ]; then
  echo "[dry-run] Part 3 FAST-LIO2 run"
  echo "  bag        : ${BAG:-<BAG_PATH_REQUIRED>}"
  echo "  config     : $CONFIG"
  echo "  odom topic : $ODOM_TOPIC"
  echo "  rviz       : $RVIZ"
  echo "  output dir : $RUN_DIR"
  echo "Command sequence (on ROS 2 host):"
  echo "  source /opt/ros/\${ROS_DISTRO:-humble}/setup.bash && source $ROOT/install/setup.bash"
  echo "  ros2 launch fast_lio mapping_rviz.launch.py use_sim_time:=true config_path:=$CFG_DIR config_file:=$CFG_FILE rviz:=$RVIZ > $RUN_DIR/logs/launch.log 2>&1 &"
  echo "  ros2 bag record -o $RUN_DIR/odom_bag $ODOM_TOPIC > $RUN_DIR/logs/record.log 2>&1 &"
  if [ "${DURATION%.*}" != "$DURATION" ] || [ "$DURATION" -gt 0 ] 2>/dev/null; then
    echo "  timeout $DURATION ros2 bag play $BAG --clock --rate $RATE > $RUN_DIR/logs/play.log 2>&1"
  else
    echo "  ros2 bag play $BAG --clock --rate $RATE > $RUN_DIR/logs/play.log 2>&1"
  fi
  echo "  # then SIGINT recorder and launch; see README for evo evaluation"
  exit 0
fi

set +u  # ROS 2 setup files read unset variables
DISTRO="${ROS_DISTRO:-humble}"
if [ -f "/opt/ros/$DISTRO/setup.bash" ]; then
  # shellcheck disable=SC1090
  source "/opt/ros/$DISTRO/setup.bash"
fi
if ! command -v ros2 >/dev/null 2>&1; then
  echo "ERROR: ros2 not found. Source ROS 2 ($DISTRO) first." >&2
  exit 1
fi
if [ ! -f "$ROOT/install/setup.bash" ]; then
  echo "ERROR: workspace not built: $ROOT/install/setup.bash missing. Run scripts/build_ws.sh." >&2
  exit 1
fi
# shellcheck disable=SC1091
source "$ROOT/install/setup.bash"
set -u

# Play only what the algorithm subscribes to; other bag topics use message packages
# (ublox_msgs, novatel_oem7_msgs) that are not installed.
PLAY_TOPICS="$(sed -nE 's/^[[:space:]]*(lid|imu)_topic:[[:space:]]*"([^"]+)".*/\2/p' "$CONFIG" | xargs)"

mkdir -p "$RUN_DIR/logs"
cp "$CONFIG" "$RUN_DIR/config_used.yaml"

{
  echo "label=$LABEL"
  echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "host=$(uname -a)"
  echo "ros_distro=${ROS_DISTRO:-$DISTRO}"
  echo "git_commit=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
  echo "bag=$BAG"
  echo "config=$CONFIG"
  echo "odom_topic=$ODOM_TOPIC"
  echo "rviz=$RVIZ"
  echo "rate=$RATE"
  echo "duration=$DURATION"
} > "$RUN_DIR/run_manifest.txt"

LAUNCH_PID=""
REC_PID=""

# Interrupt a process and its children, give them 10 s, then force them.
stop_tree() {
  local pids p i
  pids="$1 $(pgrep -P "$1" | xargs)"
  kill -INT $pids 2>/dev/null
  for i in $(seq 20); do kill -0 $pids 2>/dev/null || return 0; sleep 0.5; done
  kill -KILL $pids 2>/dev/null
}

cleanup() {
  set +e
  for pid in "$REC_PID" "$LAUNCH_PID"; do
    [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && stop_tree "$pid"
    [ -n "$pid" ] && wait "$pid" 2>/dev/null
  done
}
trap cleanup EXIT

echo "[launch] FAST-LIO2 (rviz=$RVIZ) ..."
ros2 launch fast_lio mapping_rviz.launch.py \
  use_sim_time:=true \
  config_path:="$CFG_DIR" \
  config_file:="$CFG_FILE" \
  rviz_cfg:="$ROOT/configs/fastlio2.rviz" \
  rviz:="$RVIZ" > "$RUN_DIR/logs/launch.log" 2>&1 &
LAUNCH_PID=$!

sleep 5
if ! kill -0 "$LAUNCH_PID" 2>/dev/null; then
  echo "ERROR: launch exited early. See $RUN_DIR/logs/launch.log" >&2
  tail -n 40 "$RUN_DIR/logs/launch.log" >&2 || true
  exit 1
fi

echo "[record] $ODOM_TOPIC -> $RUN_DIR/odom_bag"
ros2 bag record -o "$RUN_DIR/odom_bag" "$ODOM_TOPIC" > "$RUN_DIR/logs/record.log" 2>&1 &
REC_PID=$!
sleep 2

echo "[play] $BAG (rate=$RATE)"
set +e
if [ "$DURATION" != "0" ] && [ "$DURATION" != "0.0" ]; then
  timeout "$DURATION" ros2 bag play "$BAG" --topics $PLAY_TOPICS --clock --rate "$RATE" </dev/null > "$RUN_DIR/logs/play.log" 2>&1
  PLAY_RC=$?
else
  ros2 bag play "$BAG" --topics $PLAY_TOPICS --clock --rate "$RATE" </dev/null > "$RUN_DIR/logs/play.log" 2>&1
  PLAY_RC=$?
fi
set -e
echo "play_rc=$PLAY_RC" >> "$RUN_DIR/run_manifest.txt"
sleep 2

cleanup
LAUNCH_PID=""; REC_PID=""
trap - EXIT

echo "[done] logs in $RUN_DIR"
echo "Next: export odometry bag to TUM and evaluate:"
echo "  python3 scripts/eval_evo.py --extract-bag $RUN_DIR/odom_bag --bag-topic $ODOM_TOPIC --extract-out $RUN_DIR/est.tum"
echo "  python3 scripts/eval_evo.py --est $RUN_DIR/est.tum --ref <GT_TUM> --format tum --label $LABEL --out-dir $RUN_DIR --align se3"
