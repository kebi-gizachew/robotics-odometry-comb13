#!/usr/bin/env bash
# The commands shown in the demo video, one session per part. Each command is printed
# and then really executed. Recorded with scripts/record_rviz.py.
# Usage: scripts/demo_session.sh fastlio2 | pointlio | sweep | eval
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
source /opt/ros/humble/setup.bash
BAG=/home/kebis/bags/raw/HK-Data20190117
GT=/home/kebis/bags/gt/HK-Data20190117_gt.tum
OUT=results/demo
run() { printf '\n\033[1;36m$ %s\033[0m\n' "$*"; eval "$*"; }

case "$1" in
  fastlio2)
    R=$OUT/fastlio2_part3
    run "scripts/run_part3_fastlio2.sh --bag $BAG --config configs/fastlio2_override.yaml --rviz true --out $OUT"
    sleep 4; clear
    run "python3 scripts/eval_evo.py --extract-bag $R/odom_bag --bag-topic /Odometry --extract-out $R/est.tum 2>/dev/null"
    run "find $R -type f | sort"
    run "wc -l $R/est.tum"
    sleep 8 ;;
  pointlio)
    run "scripts/run_part6_bonus.sh --method pointlio --config configs/pointlio_override.yaml --bag $BAG --gt $GT --rviz true --out $OUT | grep -v '^\[evo\]'"
    sleep 6 ;;
  sweep)
    run "sed -n '/single_parameter_ablation/,/success/p' configs/part6_sweep.yaml"
    sleep 6
    run "scripts/run_part6_bonus.sh --mode ablation --method fastlio2 --param filter_size_surf --values 0.5,0.3,0.2 --bag $BAG --gt $GT | grep -E '^\[run|APE|RPE|evo summary'"
    sleep 6; clear
    run "find results/part6_bonus -maxdepth 2 | grep -E 'filter_size_surf|pointlio' | grep -E 'odom_bag|est.tum|config_used|summary.csv|logs' | sort"
    run "grep -H filter_size_surf results/part6_bonus/fastlio2_*/config_used.yaml"
    sleep 8 ;;
  eval)
    run "python3 scripts/eval_evo.py --est results/part3/fastlio2_part3/est.tum --ref $GT --label fastlio2_part3 --out-dir results/part3/fastlio2_part3 | grep -v '^\[evo\]'"
    sleep 4
    run "python3 scripts/eval_evo.py --est results/part6_bonus/pointlio_same_sequence/est.tum --ref $GT --label pointlio_same_sequence --out-dir results/part6_bonus/pointlio_same_sequence | grep -v '^\[evo\]'"
    sleep 5
    run "python3 scripts/compare_results.py --ref $GT"
    sleep 10 ;;
  *) sed -n '2,5p' "$0"; exit 2 ;;
esac
