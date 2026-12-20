# RViz Run Checklist (Part 3 / Part 6)

Use this checklist while recording the required RViz demonstration. Tick each
line only after you observe it. Do not write results until measured.

## Before launching

- [ ] Ubuntu + ROS 2 sourced: `echo "$ROS_DISTRO"` prints your distro (e.g. `humble`).
- [ ] `livox_ros_driver2` workspace sourced if required by the upstream build.
- [ ] Workspace built and sourced: `source install/setup.bash`.
- [ ] `configs/fastlio2_override.yaml` or `configs/pointlio_override.yaml` edited
      for the dataset topics/type/extrinsics (all `[VERIFY]` tags checked).
- [ ] Bag path exists and contains LiDAR + IMU topics:
      `ros2 bag info <bag_path>`.
- [ ] `ros2 topic list` during playback shows the expected topics `[VERIFY names]`.
- [ ] Disk space checked; recording output disabled or directed outside Git-tracked
      paths (`results/` bag output is gitignored).

## Launch and visual checks

- [ ] Launch command from README (or `scripts/run_part3_fastlio2.sh`) starts with
      no fatal errors in the terminal.
- [ ] RViz opens (`rviz:=true`; for Point-LIO the `rviz2` command from README).
- [ ] Fixed frame set correctly (`camera_init` or dataset frame `[VERIFY]`).
- [ ] Point cloud display shows registered cloud topic (`/cloud_registered`)
      and map (`/Laser_map`) or Point-LIO equivalents `[VERIFY topics]`.
- [ ] Odometry/path display shows trajectory topic (`/Odometry` for FAST-LIO2;
      `/aft_mapped_to_init` for Point-LIO) `[VERIFY in live system]`.
- [ ] TF tree shows world→body transforms without repeated/fatal TF errors
      `[VERIFY exact frame names]`.
- [ ] Motion is consistent with the bag (no frozen cloud, no exploding map).
- [ ] Screen recording captures launch terminal + RViz + playback evidence
      (store raw media outside Git; `.gitignore` excludes raw videos).

## After the run

- [ ] Save terminal logs under `results/part3/<label>/logs/` or
      `results/part6_bonus/<label>/`.
- [ ] Record odometry bag/topic for `evo` (see `scripts/record_check.sh`).
- [ ] Run `scripts/eval_evo.py` with the confirmed ground truth; check
      `results/.../<label>_ape.png`, `_rpe.png`, `_summary.json`, summary CSV.
- [ ] Run `scripts/record_check.sh --mode verify --dir results/<...>/<label>`.
- [ ] Add any real errors to `docs/error_log.md` with exact terminal output.
- [ ] Fill measured numbers only in the report appendices/tables; keep
      `[VERIFY]` for anything not actually measured.

## Expected odometry topics from pinned source (verified 2026-12-20)

| Package | Odometry topic | Path topic | Notes |
|---|---|---|---|
| `fast_lio` | `/Odometry` | `/path` | `src/laserMapping.cpp` publisher |
| `point_lio` | `/aft_mapped_to_init` | `/path` | `/odom_corrected` used only by the corrected-odom launch files |
