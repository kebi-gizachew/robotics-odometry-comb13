#!/usr/bin/env bash
# Part 6 bonus: one measurable extension, outputs to results/part6_bonus/.
#
# Modes:
#   same-sequence   (default) Run Point-LIO on the same sequence as Part 3.
#   second-sequence Run the chosen method on another sequence (--bag / --second-bag).
#   ablation        Single-parameter sweep (--param --values) with everything else fixed.
#
# Usage:
#   scripts/run_part6_bonus.sh --bag /path/to/bag [--gt /path/to/gt.tum] [options]
#
# Options:
#   --mode MODE         same-sequence | second-sequence | ablation (default: same-sequence)
#   --method NAME       pointlio | fastlio2 (default: pointlio for same/second-sequence,
#                       fastlio2 for ablation unless specified)
#   --bag PATH          ROS 2 bag for the run (second sequence in second-sequence mode)
#   --second-bag PATH   Alias for --bag in second-sequence mode
#   --config PATH       Base YAML override (default: configs/pointlio_override.yaml or
#                       configs/fastlio2_override.yaml based on --method)
#   --odom-topic TOPIC  Odometry topic (default: /aft_mapped_to_init for pointlio,
#                       /Odometry for fastlio2)
#   --param NAME        Parameter to sweep in ablation mode
#   --values CSV        Comma-separated values in ablation mode (default: 0.5,0.3,0.2
#                       for fastlio2/filter_size_surf or 4,3,1 for pointlio/point_filter_num)
#   --gt PATH           Ground-truth trajectory file (TUM by default) for evo evaluation
#   --gt-format FMT     evo format (default: tum)
#   --align MODE        evo alignment: none | se3 | sim3 (default: se3)
#   --out DIR           Output root (default: results/part6_bonus)
#   --rviz true|false   Launch RViz (default: false for batch runs)
#   --rate FLOAT        Bag playback rate (default: 1.0)
#   --duration SECONDS  Stop playback after N s (default: 0 = full bag)
#   --dry-run           Print planned commands without executing
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Clouds exceed the default Fast DDS shared-memory segment; see configs/fastdds_large_clouds.xml
export FASTRTPS_DEFAULT_PROFILES_FILE="${FASTRTPS_DEFAULT_PROFILES_FILE:-$ROOT/configs/fastdds_large_clouds.xml}"
# WSL2 only: RViz on the D3D12 GPU driver stalls the VM and hangs, so render on the CPU.
if grep -qi microsoft /proc/version; then export LIBGL_ALWAYS_SOFTWARE="${LIBGL_ALWAYS_SOFTWARE:-1}" LP_NUM_THREADS="${LP_NUM_THREADS:-6}"; fi
MODE="same-sequence"
METHOD=""
BAG=""
SECOND_BAG=""
CONFIG=""
ODOM_TOPIC=""
PARAM=""
VALUES=""
GT=""
GT_FORMAT="tum"
ALIGN="se3"
OUT="$ROOT/results/part6_bonus"
RVIZ="false"
RATE="1.0"
DURATION="0"
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --mode) MODE="$2"; shift ;;
    --method) METHOD="$2"; shift ;;
    --bag) BAG="$2"; shift ;;
    --second-bag) SECOND_BAG="$2"; shift ;;
    --config) CONFIG="$2"; shift ;;
    --odom-topic) ODOM_TOPIC="$2"; shift ;;
    --param) PARAM="$2"; shift ;;
    --values) VALUES="$2"; shift ;;
    --gt) GT="$2"; shift ;;
    --gt-format) GT_FORMAT="$2"; shift ;;
    --align) ALIGN="$2"; shift ;;
    --out) OUT="$2"; shift ;;
    --rviz) RVIZ="$2"; shift ;;
    --rate) RATE="$2"; shift ;;
    --duration) DURATION="$2"; shift ;;
    --dry-run) DRY_RUN=1 ;;
    -h|--help) sed -n '2,42p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

case "$MODE" in
  same-sequence|second-sequence|ablation) ;;
  *) echo "ERROR: --mode must be same-sequence, second-sequence, or ablation" >&2; exit 2 ;;
esac

if [ -z "$METHOD" ]; then
  if [ "$MODE" = "ablation" ]; then METHOD="fastlio2"; else METHOD="pointlio"; fi
fi
case "$METHOD" in
  pointlio|fastlio2) ;;
  *) echo "ERROR: --method must be pointlio or fastlio2" >&2; exit 2 ;;
esac

if [ -z "$CONFIG" ]; then
  if [ "$METHOD" = "pointlio" ]; then
    CONFIG="$ROOT/configs/pointlio_override.yaml"
  else
    CONFIG="$ROOT/configs/fastlio2_override.yaml"
  fi
fi
if [ ! -f "$CONFIG" ]; then
  echo "ERROR: config not found: $CONFIG" >&2
  exit 1
fi

if [ -z "$ODOM_TOPIC" ]; then
  if [ "$METHOD" = "pointlio" ]; then ODOM_TOPIC="/aft_mapped_to_init"; else ODOM_TOPIC="/Odometry"; fi
fi

if [ -n "$SECOND_BAG" ]; then BAG="$SECOND_BAG"; fi

if [ "$MODE" = "ablation" ]; then
  if [ -z "$PARAM" ]; then
    if [ "$METHOD" = "fastlio2" ]; then PARAM="filter_size_surf"; else PARAM="point_filter_num"; fi
  fi
  if [ -z "$VALUES" ]; then
    if [ "$METHOD" = "fastlio2" ] && [ "$PARAM" = "filter_size_surf" ]; then
      VALUES="0.5,0.3,0.2"
    elif [ "$METHOD" = "pointlio" ] && [ "$PARAM" = "point_filter_num" ]; then
      VALUES="4,3,1"
    else
      echo "ERROR: --values is required for custom parameter $PARAM" >&2
      exit 2
    fi
  fi
  if [ -z "$BAG" ] && [ "$DRY_RUN" != 1 ]; then
    echo "ERROR: --bag is required in ablation mode." >&2
    exit 1
  fi
  if ! grep -Eq "^[[:space:]]*${PARAM}:" "$CONFIG"; then
    echo "ERROR: parameter '${PARAM}' not found in $CONFIG" >&2
    exit 1
  fi
else
  if [ -z "$BAG" ] && [ "$DRY_RUN" != 1 ]; then
    echo "ERROR: --bag is required (use --dry-run to preview)." >&2
    exit 1
  fi
fi
if [ "$DRY_RUN" != 1 ] && [ -n "$BAG" ] && [ ! -e "$BAG" ]; then
  echo "ERROR: bag not found: $BAG" >&2
  exit 1
fi
if [ "$DRY_RUN" != 1 ] && [ -n "$GT" ] && [ ! -f "$GT" ]; then
  echo "ERROR: ground truth not found: $GT" >&2
  exit 1
fi

source_ros_and_ws() {
  set +u  # ROS 2 setup files read unset variables
  local distro="${ROS_DISTRO:-humble}"
  if [ -f "/opt/ros/$distro/setup.bash" ]; then
    # shellcheck disable=SC1090
    source "/opt/ros/$distro/setup.bash"
  fi
  if ! command -v ros2 >/dev/null 2>&1; then
    echo "ERROR: ros2 not found. Source ROS 2 ($distro) first." >&2
    exit 1
  fi
  if [ ! -f "$ROOT/install/setup.bash" ]; then
    echo "ERROR: workspace not built: $ROOT/install/setup.bash missing. Run scripts/build_ws.sh." >&2
    exit 1
  fi
  # shellcheck disable=SC1091
  source "$ROOT/install/setup.bash"
  set -u
}

# Create a parameter-overridden config copy (single parameter, scalar values only).
make_config_variant() {
  local base="$1" param="$2" val="$3" dest="$4"
  if [ -z "$param" ]; then
    cp "$base" "$dest"
    return 0
  fi
  if ! [[ "$val" =~ ^[A-Za-z0-9_.-]+$ ]]; then
    echo "ERROR: unsafe value '$val' for parameter override." >&2
    exit 2
  fi
  awk -v p="$param" -v v="$val" '
    BEGIN { re = "^[[:space:]]*" p "[[:space:]]*:" }
    $0 ~ re {
      match($0, /^[[:space:]]*/)
      indent = substr($0, 1, RLENGTH)
      print indent p ": " v "  # part6 override"
      next
    }
    { print }
  ' "$base" > "$dest"
  if ! grep -Eq "^[[:space:]]*${param}:[[:space:]]*${val}([[:space:]]|$)" "$dest"; then
    echo "ERROR: failed to override $param in $dest" >&2
    exit 1
  fi
}

# Interrupt a process and its children, give them 10 s, then force them.
stop_tree() {
  local pids p i
  pids="$1 $(pgrep -P "$1" | xargs)"
  kill -INT $pids 2>/dev/null
  for i in $(seq 20); do kill -0 $pids 2>/dev/null || return 0; sleep 0.5; done
  kill -KILL $pids 2>/dev/null
}

run_one() {
  local label="$1" method="$2" bag="$3" cfg="$4" odom_topic="$5"
  local run_dir="$OUT/$label"
  local cfg_dir cfg_file

  if [ "$DRY_RUN" = 1 ]; then
    echo "[dry-run] Part 6 run: $label"
    echo "  method    : $method"
    echo "  bag       : ${bag:-<BAG_PATH_REQUIRED>}"
    echo "  config    : $cfg"
    echo "  odom topic: $odom_topic"
    echo "  out dir   : $run_dir"
    echo "  commands  :"
    if [ "$method" = "fastlio2" ]; then
      echo "    ros2 launch fast_lio mapping_rviz.launch.py use_sim_time:=true config_path:=$(dirname "$cfg") config_file:=$(basename "$cfg") rviz:=$RVIZ > $run_dir/logs/launch.log 2>&1 &"
    else
      echo "    ros2 run point_lio pointlio_mapping --ros-args -r __node:=laserMapping -p use_sim_time:=true --params-file $cfg > $run_dir/logs/launch.log 2>&1 &"
      if [ "$RVIZ" = "true" ]; then
        echo "    rviz2 -d configs/pointlio.rviz > $run_dir/logs/rviz.log 2>&1 &"
      fi
    fi
    echo "    ros2 bag record -o $run_dir/odom_bag $odom_topic > $run_dir/logs/record.log 2>&1 &"
    echo "    ros2 bag play ${bag:-<BAG_PATH_REQUIRED>} --clock --rate $RATE > $run_dir/logs/play.log 2>&1"
    if [ -n "$GT" ]; then
      echo "    python3 $ROOT/scripts/eval_evo.py --extract-bag $run_dir/odom_bag --bag-topic $odom_topic --extract-out $run_dir/est.tum"
      echo "    python3 $ROOT/scripts/eval_evo.py --est $run_dir/est.tum --ref $GT --format $GT_FORMAT --out-dir $run_dir --label $label --align $ALIGN"
    fi
    return 0
  fi

  # Play only what the algorithm subscribes to; other bag topics use message packages
  # (ublox_msgs, novatel_oem7_msgs) that are not installed.
  local play_topics
  play_topics="$(sed -nE 's/^[[:space:]]*(lid|imu)_topic:[[:space:]]*"([^"]+)".*/\2/p' "$cfg" | xargs)"

  mkdir -p "$run_dir/logs"
  cp "$cfg" "$run_dir/config_used.yaml"
  {
    echo "label=$label"
    echo "mode=$MODE"
    echo "method=$method"
    echo "date_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "host=$(uname -a)"
    echo "ros_distro=${ROS_DISTRO:-unknown}"
    echo "git_commit=$(git -C "$ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "bag=$bag"
    echo "config=$cfg"
    echo "odom_topic=$odom_topic"
    echo "rviz=$RVIZ"
    echo "rate=$RATE"
    echo "duration=$DURATION"
    echo "ground_truth=${GT:-none}"
    echo "align=$ALIGN"
  } > "$run_dir/run_manifest.txt"

  local launch_pid="" rec_pid="" rviz_pid=""
  cleanup_one() {
    set +e
    for pid in "$rec_pid" "$rviz_pid" "$launch_pid"; do
      [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && stop_tree "$pid"
      [ -n "$pid" ] && wait "$pid" 2>/dev/null
    done
  }

  echo "[run:$label] launching $method ..."
  if [ "$method" = "fastlio2" ]; then
    cfg_dir="$(cd "$(dirname "$cfg")" && pwd)"
    cfg_file="$(basename "$cfg")"
    ros2 launch fast_lio mapping_rviz.launch.py \
      use_sim_time:=true \
      config_path:="$cfg_dir" \
      config_file:="$cfg_file" \
      rviz:="$RVIZ" > "$run_dir/logs/launch.log" 2>&1 &
    launch_pid=$!
  else
    ros2 run point_lio pointlio_mapping --ros-args \
      -r __node:=laserMapping \
      -p use_sim_time:=true \
      --params-file "$cfg" > "$run_dir/logs/launch.log" 2>&1 &
    launch_pid=$!
    if [ "$RVIZ" = "true" ]; then
      rviz2 -d "$ROOT/configs/pointlio.rviz" \
        > "$run_dir/logs/rviz.log" 2>&1 &
      rviz_pid=$!
    fi
  fi

  sleep 5
  if ! kill -0 "$launch_pid" 2>/dev/null; then
    echo "ERROR: [$label] launch exited early. See $run_dir/logs/launch.log" >&2
    tail -n 40 "$run_dir/logs/launch.log" >&2 || true
    cleanup_one
    return 1
  fi

  echo "[run:$label] recording $odom_topic ..."
  ros2 bag record -o "$run_dir/odom_bag" "$odom_topic" \
    > "$run_dir/logs/record.log" 2>&1 &
  rec_pid=$!
  sleep 2

  echo "[run:$label] playing bag ..."
  set +e
  if [ "$DURATION" != "0" ] && [ "$DURATION" != "0.0" ]; then
    timeout "$DURATION" ros2 bag play "$bag" --topics $play_topics --clock --rate "$RATE" </dev/null \
      > "$run_dir/logs/play.log" 2>&1
    local play_rc=$?
  else
    ros2 bag play "$bag" --topics $play_topics --clock --rate "$RATE" </dev/null \
      > "$run_dir/logs/play.log" 2>&1
    local play_rc=$?
  fi
  set -e
  echo "play_rc=$play_rc" >> "$run_dir/run_manifest.txt"
  sleep 2

  cleanup_one

  if [ -n "$GT" ]; then
    echo "[run:$label] extracting trajectory and evaluating with evo ..."
    python3 "$ROOT/scripts/eval_evo.py" \
      --extract-bag "$run_dir/odom_bag" \
      --bag-topic "$odom_topic" \
      --extract-out "$run_dir/est.tum" > "$run_dir/logs/extract.log" 2>&1
    python3 "$ROOT/scripts/eval_evo.py" \
      --est "$run_dir/est.tum" \
      --ref "$GT" \
      --format "$GT_FORMAT" \
      --out-dir "$run_dir" \
      --label "$label" \
      --align "$ALIGN" | tee "$run_dir/logs/eval.log"
  else
    echo "[run:$label] no --gt given; run eval_evo.py manually later."
  fi
  echo "[run:$label] done -> $run_dir"
}

if [ "$DRY_RUN" != 1 ]; then
  source_ros_and_ws
fi

mkdir -p "$OUT"

if [ "$MODE" = "ablation" ]; then
  IFS=',' read -r -a VALUE_ARR <<< "$VALUES"
  idx=0
  for val in "${VALUE_ARR[@]}"; do
    val="${val// /}"
    idx=$((idx + 1))
    safe_val="$(printf '%s' "$val" | tr -c 'A-Za-z0-9_.-' '_')"
    variant="$OUT/${METHOD}_${PARAM}_${safe_val}_config_used.yaml"
    if [ "$DRY_RUN" = 1 ]; then
      : # dry-run: do not write files; path shown for preview only
    else
      make_config_variant "$CONFIG" "$PARAM" "$val" "$variant"
    fi
    label="${METHOD}_${PARAM}_${safe_val}"
    run_one "$label" "$METHOD" "$BAG" "$variant" "$ODOM_TOPIC"
    rm -f "$variant"
  done
else
  if [ "$MODE" = "same-sequence" ]; then
    label="${METHOD}_same_sequence"
  else
    label="${METHOD}_second_sequence"
  fi
  run_one "$label" "$METHOD" "$BAG" "$CONFIG" "$ODOM_TOPIC"
fi

echo
echo "Part 6 outputs: $OUT"
echo "Report only measured values (see configs/part6_sweep.yaml and report/part6_bonus.md)."
