# robotics-odometry-comb13

ROS 2 LiDAR-inertial odometry benchmark for **Combination 13: FAST-LIO2 vs.
Point-LIO**, with an `evo` ATE/RPE evaluation pipeline and a Part 6 bonus
extension.

> **Status of this repository scaffold (prepared 2026-12-20):** all configs,
> scripts, docs, and report drafts are in place and dry-run/syntax checked on a
> Windows/MSYS authoring host. ROS 2 (Humble) and `evo` were **not** installed on
> that host, so the workspace build and live bag runs must be executed on the
> target Ubuntu + ROS 2 machine. No metrics, hardware specs, or paper
> page/table numbers are fabricated anywhere in this repo; unconfirmed items are
> marked `[VERIFY]`.

---

## 1. Pinned upstream sources

| Package | Repository | Branch | Pinned commit |
|---|---|---|---|
| `fast_lio` (FAST-LIO2) | <https://github.com/SaxionMechatronics/FAST_LIO_ROS2.git> | `ros2` | `60c76192e83c078e5817f57aed05af2e2edfa23d` |
| `point_lio` (Point-LIO) | <https://github.com/dfloreaa/point_lio_ros2.git> | `main` | `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7` |

> **Assignment URL correction:** the sheet lists `dfloraaa/point_lio_ros2`, which
> returns "repository not found". The real upstream is `dfloreaa/point_lio_ros2`.
> See `docs/error_log.md` entry #1. Sources are fetched into `src/` by
> `scripts/fetch_sources.sh` and are gitignored (pinned commits recorded above
> and in `src/README.md`).

---

## 2. Prerequisites (target machine)

- Ubuntu 22.04 + **ROS 2 Humble** (upstream READMEs recommend Humble; other
  distros `[VERIFY]`).
- `colcon`, `rosdep`, `git`, `python3`, `ros-<distro>-pcl-ros`,
  `ros-<distro>-pcl-conversions`, `ros-<distro>-visualization-msgs`.
- **`livox_ros_driver2`** built in a separate workspace and sourced **before**
  building — required by both upstream packages (check their READMEs). Example:

```bash
mkdir -p ~/ws_livox/src && cd ~/ws_livox/src
git clone https://github.com/Livox-SDK/livox_ros_driver2.git
cd .. && source /opt/ros/humble/setup.bash
colcon build --symlink-install
source ~/ws_livox/install/setup.bash   # source this in every new shell before building/running
```

- `evo` for evaluation:

```bash
python3 -m pip install evo --upgrade --no-binary evo
```

---

## 3. Clone / fetch and build

```bash
# In the repo root (default location ~/Downloads/Robotics/comb-13 or your clone):
bash scripts/fetch_sources.sh          # clones/updates pinned commits into src/
bash scripts/build_ws.sh               # rosdep install + colcon build --symlink-install
source install/setup.bash
```

`scripts/build_ws.sh` sources `/opt/ros/${ROS_DISTRO:-humble}/setup.bash` and
checks that `livox_ros_driver2` is available (warns if not). Use `--dry-run` to
preview. `scripts/fetch_sources.sh` can also be dry-run and retries clones.

Workspace layout:

```
configs/    fastlio2_override.yaml, pointlio_override.yaml, part6_sweep.yaml
scripts/    fetch_sources.sh, build_ws.sh, run_part3_fastlio2.sh,
            run_part6_bonus.sh, eval_evo.py, record_check.sh
docs/       error_log.md, rviz_checklist.md
results/    part3/  part6_bonus/        (run outputs; large bags gitignored)
report/     part1_odometry_basics.md, part2_paper_forms.md,
            part4_comparison.md, part6_bonus.md, report_draft.md,
            references.bib, ieee_refs.md
src/        upstream packages fetched at pinned commits (gitignored)
```

---

## 4. Configure for your dataset

The sequence is UrbanLoco `HK-Data20190117`, called `ulhk_4` in both papers. Download
it (5.83 GB, resumable, already ROS 2 format) and extract the ground truth:

```bash
python3 -m pip install --user rosbags "scipy>=1.13,<1.16"
python3 scripts/fetch_dataset.py --jobs 4      # -> ~/bags/raw/HK-Data20190117
python3 scripts/extract_gt.py --bag ~/bags/raw/HK-Data20190117 \
    --out ~/bags/gt/HK-Data20190117_gt.tum --yaw-offset -90
```

`--yaw-offset -90` turns the SPAN body axes into the IMU axes. It affects only the
orientation (and so the RPE), not the positions.

Both configs are already set for this sequence. For another one, check:

- `configs/fastlio2_override.yaml` (used via `mapping_rviz.launch.py`'s
  `config_path`/`config_file` args).
- `configs/pointlio_override.yaml` (Point-LIO launch files hardcode their config
  path, so scripts run `pointlio_mapping` directly with `--params-file`).

Key items to confirm: LiDAR/IMU topics, `lidar_type` (1 Livox, 2 Velodyne,
3 Ouster), `scan_line`, `timestamp_unit` (0 s, 1 ms, 2 µs, 3 ns), IMU rate
(`imu_time_inte` for Point-LIO), saturation values, `acc_norm` (9.81 for m/s²,
1.0 for g), extrinsics `extrinsic_T`/`extrinsic_R`, and gravity convention.
Inspect the bag first:

```bash
ros2 bag info ~/bags/raw/HK-Data20190117
bash scripts/record_check.sh --mode preflight --bag ~/bags/raw/HK-Data20190117
```

---

## 5. Part 3 — FAST-LIO2 replication (RViz + evo)

Known topic from pinned source: FAST-LIO2 publishes odometry on `/Odometry`
(path `/path`, cloud `/cloud_registered`).

```bash
source install/setup.bash
bash scripts/run_part3_fastlio2.sh --bag ~/bags/raw/HK-Data20190117 \
    --config configs/fastlio2_override.yaml \
    --label fastlio2_part3 --rviz true
```

What the script does: launches
`ros2 launch fast_lio mapping_rviz.launch.py use_sim_time:=true config_path:=... config_file:=... rviz:=true`,
records `/Odometry` to `results/part3/fastlio2_part3/odom_bag`, plays the bag
with `--clock`, then stops both and saves logs + `run_manifest.txt` +
`config_used.yaml`. Use `--rate 1.0`, `--duration 0`, `--dry-run` as needed.

Both run scripts load `configs/fastdds_large_clouds.xml`. Without it, Fast DDS silently
drops about a quarter of the scans (see `docs/error_log.md`, row 18).

On WSL2 the scripts also set `LIBGL_ALWAYS_SOFTWARE=1`: RViz on the WSL GPU driver stalls
playback and hangs (row 23). The vehicle stands still for about the first 80 s of the bag.

Check how sensitive the ATE is to the ground-truth clock (row 21):

```bash
python3 scripts/check_time_offset.py --ref ~/bags/gt/HK-Data20190117_gt.tum \
    --est results/part3/fastlio2_part3/est.tum
```

RViz launch for a real sensor (upstream style, not bag):

```bash
ros2 launch fast_lio mapping_rviz.launch.py config_path:=configs \
    config_file:=fastlio2_override.yaml rviz:=true
```

Follow `docs/rviz_checklist.md` while recording the RViz demonstration.

### Evaluate with evo

```bash
# 1) Extract recorded odometry bag to TUM (requires sourced ROS 2)
python3 scripts/eval_evo.py --extract-bag results/part3/fastlio2_part3/odom_bag \
    --bag-topic /Odometry --extract-out results/part3/fastlio2_part3/est.tum

# 2) ATE + RPE against ground truth
python3 scripts/eval_evo.py \
    --est results/part3/fastlio2_part3/est.tum \
    --ref ~/bags/gt/HK-Data20190117_gt.tum \
    --format tum \
    --out-dir results/part3/fastlio2_part3 \
    --label fastlio2_part3 \
    --align se3
```

`--align` choices map to evo flags: `none`, `se3` (`--align`, default), `sim3`
(`--align --correct_scale`; hides scale error, so not used here). Default RPE delta is
10 m (`--rpe-delta`, `--rpe-delta-unit`) because the ground truth is 1 Hz. `eval_evo.py` writes:

- `<label>_ape.png`, `<label>_rpe.png` (unless `--no-plots`)
- `<label>_ape_stats.json`, `<label>_rpe_stats.json`, `<label>_summary.json`
- merged `summary.json` + `summary.csv`
- `<label>_ape_evo.log`, `<label>_rpe_evo.log`

and prints an APE/RPE summary table. It never fabricates metrics; a failed evo
call exits non-zero and keeps logs. Supports `--format kitti|euroc|bag` too.

Verify artifacts:

```bash
bash scripts/record_check.sh --mode verify \
    --dir results/part3/fastlio2_part3 --gt
```

---

## 6. Part 6 — Bonus extension (measured only)

Default: Point-LIO on the same sequence (topic `/aft_mapped_to_init`), or choose
second-sequence / single-parameter ablation. Plan manifest:
`configs/part6_sweep.yaml`.

```bash
# Default: Point-LIO on same sequence as Part 3
bash scripts/run_part6_bonus.sh --mode same-sequence --method pointlio \
    --bag ~/bags/raw/HK-Data20190117 --gt ~/bags/gt/HK-Data20190117_gt.tum --gt-format tum --align se3

# Second sequence
bash scripts/run_part6_bonus.sh --mode second-sequence --method pointlio \
    --bag /path/to/second_bag --gt /path/to/gt2.tum

# Single-parameter ablation (example: FAST-LIO2 filter_size_surf)
bash scripts/run_part6_bonus.sh --mode ablation --method fastlio2 \
    --bag ~/bags/raw/HK-Data20190117 --gt ~/bags/gt/HK-Data20190117_gt.tum \
    --param filter_size_surf --values 0.5,0.3,0.2

# Preview without ROS:
bash scripts/run_part6_bonus.sh --dry-run --mode ablation \
    --param filter_size_surf --values 0.5,0.3,0.2
```

Outputs: `results/part6_bonus/<label>/` with logs, manifest, `config_used.yaml`,
`odom_bag/`, `est.tum`, evo plots/JSON/CSV when `--gt` is given. Ablation copies
the base YAML and overrides one scalar parameter per run; other parameters stay
identical.

For Point-LIO with RViz, add `--rviz true`; the layout is `configs/pointlio.rviz`.

### Demo video

```bash
for s in fastlio2 pointlio; do
  python3 -s scripts/record_rviz.py --out docs/media/raw/demo/$s.mp4 -- scripts/demo_session.sh $s
done
for s in sweep eval; do
  python3 -s scripts/record_rviz.py --no-rviz --out docs/media/raw/demo/$s.mp4 -- scripts/demo_session.sh $s
done
python3 -s scripts/make_demo_video.py --out docs/media/raw/demo_video.mp4
```

`demo_session.sh` runs the real commands. Remove `results/demo` and the sweep folders first when
repeating: `ros2 bag record` does not overwrite. The cut times are in `make_demo_video.py`.
`scripts/compare_results.py` prints the table of all runs and draws `results/comparison.png`.

---

## 7. Recording topics / environment checks

```bash
# Preflight: host, ROS, workspace, evo, files, optional bag
bash scripts/record_check.sh --mode preflight --bag ~/bags/raw/HK-Data20190117

# Record specific topics for N seconds (example)
bash scripts/record_check.sh --mode record \
    --out results/part3/topics_bag --topics "/Odometry /path" --duration 30

# Verify a run directory (add --gt if evo outputs are expected)
bash scripts/record_check.sh --mode verify --dir results/part3/fastlio2_part3 --gt
```

---

## 8. Report and deliverables

- `report/part1_odometry_basics.md` — Part 1 fundamentals, metric definitions,
  platform/dataset table (`[VERIFY]`).
- `report/part2_paper_forms.md` — structured forms for FAST-LIO2 and Point-LIO
  with every paper value/page/table left `[VERIFY]` until PDF-checked.
- `report/part4_comparison.md` — controlled comparison scaffold.
- `report/part6_bonus.md` — bonus extension procedure + measured-only results.
- `report/report_draft.md` — Sections 1–7 IEEE-style draft, Appendix A
  (checklist) and Appendix B (bonus measured results only); ≤10 pages excluding
  references/appendices `[VERIFY: final page count]`.
- `report/references.bib`, `report/ieee_refs.md` — IEEE numeric references.
- `docs/error_log.md` — Symptom | Diagnosis | Fix/Workaround | Unresolved
  Attempts | Status (pre-filled with real setup findings).
- `docs/rviz_checklist.md` — RViz run checklist.

**Never fabricate** ATE/RPE values, hardware specs, paper page/table numbers, or
terminal errors. Use `[VERIFY]` until confirmed/measured; only put measured
values in Appendix B.

---

## 9. Manual inputs still needed from you

1. **Dataset bag path** and `ros2 bag info` output (topics, LiDAR/IMU types,
   rates, point timestamp unit), plus **second bag path** if doing the
   second-sequence bonus.
2. **Ground-truth file path and format** (TUM/KITTI/EUROC/bag topic), its frame
   (LiDAR vs IMU body), and preferred evo alignment (`se3` vs `sim3`).
3. **PDF confirmations** for `[VERIFY]` items: exact venue/volume/pages of both
   papers, equation/section/table/page numbers, and paper-reported metrics.
4. **Target machine specs** (`uname -a`, `echo $ROS_DISTRO`, CPU/GPU/RAM) and
   confirmation that `livox_ros_driver2` is built/sourced.
5. **RViz screen recording** (and confirmation of frame names/topic visibility in
   the live system) plus your measured run results/logs to fill Parts 3, 4, 6
   and Appendix B.
