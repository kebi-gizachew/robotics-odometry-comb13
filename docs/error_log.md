# Error Log — Combination 13 (FAST-LIO2 / Point-LIO)

Use one row per distinct issue. Keep entries factual: never invent terminal
errors or metrics. `[VERIFY]` means the value/behaviour still needs confirmation
on the target ROS 2 machine.

| # | Date | Symptom | Diagnosis | Fix / Workaround | Unresolved Attempts | Status |
|---|------|---------|-----------|------------------|---------------------|--------|
| 1 | 2026-12-20 | `git clone https://github.com/dfloraaa/point_lio_ros2.git` → `remote: Repository not found. fatal: repository ... not found` | Assignment URL typo: upstream owner is `dfloreaa` (Daniel Florea), not `dfloraaa` | Use `https://github.com/dfloreaa/point_lio_ros2.git`, pinned at `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7` in `scripts/fetch_sources.sh` | Checked GitHub search/profile to confirm owner `dfloreaa` | Resolved |
| 2 | 2026-12-20 | GitHub clone of `SaxionMechatronics/FAST_LIO_ROS2` timed out / connection refused; raw `main` README returned HTTP 404 | Default branch is `ros2` (not `main`); network to github.com was intermittent on the authoring host | `scripts/fetch_sources.sh` clones branch `ros2` pinned at `60c76192e83c078e5817f57aed05af2e2edfa23d` with retries; launch/config details fetched from raw `ros2` branch | Tarball download from codeload timed out; clone not yet completed on authoring host (Windows) | Workaround documented; re-run `scripts/fetch_sources.sh` on target Ubuntu host |
| 3 | 2026-12-20 | Authoring host is Windows 11 / MSYS (`MINGW64_NT`), no `/opt/ros`, no `ros2`, `colcon`, `rosdep`; `python3` alias points to Microsoft Store stub | ROS 2 Humble/Jazzy is Linux-only; the repo was cloned on Windows | Scripts target Ubuntu + ROS 2 (`source /opt/ros/${ROS_DISTRO}/setup.bash`); `eval_evo.py` is pure Python and can run on Windows once `evo` is installed; build/run must be done on Ubuntu/WSL2 with ROS 2 | Could not execute colcon build or bag playback on authoring host | Open — action required on target machine |
| 4 | 2026-12-20 | `pip3 list` shows no `evo` / `numpy` / `matplotlib`; `python3` not found on PATH (WindowsApps stub) | Python 3.13 exists at `C:/Users/kebis/AppData/Local/Programs/Python/Python313/python.exe`; evo not installed | `eval_evo.py` checks for `evo_ape`/`evo_rpe` and prints install instructions (`pip install evo --upgrade --no-binary evo`); on Ubuntu install via pip in a venv | Not installed on authoring host | Open — install on target machine |
| 5 | 2026-12-20 | Both upstream READMEs state `livox_ros_driver2` must be installed and sourced before building/running | Build dependency for Livox `CustomMsg` definitions used by FAST-LIO2 and Point-LIO | Install `livox_ros_driver2` (ROS 2 branch) into a separate workspace, source its `install/setup.bash` before `scripts/build_ws.sh`; for pure Velodyne/Ouster bags it must still be present at build time | Not yet built on target host | Open — install on target machine |
| 6 | 2026-12-20 | FAST-LIO2 `ros2 launch fast_lio mapping.launch.py` mentioned in upstream README does not exist on branch `ros2` | Upstream branch `ros2` ships `launch/mapping_rviz.launch.py` and `launch/mapping_bag.launch.py` (plus `gdb_debug_example.launch`) | `scripts/run_part3_fastlio2.sh` launches `fast_lio mapping_rviz.launch.py` with `config_path`/`config_file`/`rviz`/`use_sim_time` arguments | Verified launch file contents from upstream raw `ros2` branch | Resolved |
| 7 | 2026-12-20 | Point-LIO `mapping_*.launch.py` hardcodes `FindPackageShare('point_lio')/config/<lidar>.yaml`; no launch arg for an override config | Upstream launch file does not expose `config_path`/`config_file` | `scripts/run_part6_bonus.sh` launches `ros2 run point_lio pointlio_mapping --ros-args --params-file configs/pointlio_override.yaml ...` directly (and optionally `rviz2` with the package rviz config) | Alternative of copying override yaml into installed share dir avoided to keep repo clean | Resolved |
| 8 | 2026-12-20 | Point-LIO README references config `velodyne.yaml` but folder contains `velody16.yaml` | Upstream naming mismatch between README and `config/` | Template `configs/pointlio_override.yaml` is based on pinned `config/velody16.yaml`; parameters marked `[VERIFY]` | Verified folder listing via GitHub API | Resolved |
| 9 | 2026-12-24 | `record_check.sh` / `build_ws.sh` abort with `AMENT_TRACE_SETUP_FILES: unbound variable` | ROS 2 Humble setup files read unset variables, which `set -u` forbids | `set -eo pipefail` in those two scripts; 2026-12-26: `set +u` / `set -u` around the `source` lines in `run_part3_fastlio2.sh` and `run_part6_bonus.sh`, which had the same flaw but were only dry-run before | - | Resolved |
| 10 | 2026-12-26 | `evo_ape` / `evo_rpe` crash on start: `ValueError: numpy.dtype size changed, may indicate binary incompatibility. Expected 96 from C header, got 88 from PyObject` | pip-installed NumPy 2.2.6 is loaded with Ubuntu's apt SciPy 1.8.0, which was built for NumPy 1.x. Preflight passed because it only checks that the command exists | `python3 -m pip install --user "scipy>=1.13,<1.16"` | First pip attempts failed with `from versions: none` while the dataset download saturated the link | Resolved |
| 11 | 2026-12-26 | UrbanLoco download of 5.83 GB is slow and connections drop mid-transfer (`IncompleteRead`) | Link delivers about 0.6 MB/s | `scripts/fetch_dataset.py`: parallel HTTP range requests that keep partial data and resume. The official Dropbox folder already holds a ROS 2 `.db3`, so `rosbags-convert` is not needed | A first version discarded incomplete 16 MB chunks and made no progress | Resolved: 41817 messages, SQLite `quick_check` ok |
| 12 | 2026-12-26 | Config topic `/velodyne_points` does not exist in the bag | The ROS 2 release names it `/velodyne_points_0` | `lid_topic` changed in both configs | - | Resolved |
| 13 | 2026-12-26 | IMU acceleration at rest is 0.0979 instead of 9.8 (mean of the first 231 messages) | The bag stores acceleration at 0.01 x m/s^2. FAST-LIO2 divides by the measured resting norm, so it is unaffected; Point-LIO divides by the fixed `acc_norm` and would be wrong by a factor of 100 | `acc_norm: 0.0979`, `satu_acc: 0.30` in `pointlio_override.yaml` | - | Resolved |
| 14 | 2026-12-26 | Point clouds have only `x y z intensity ring`, no per-point `time` | Field is missing from this bag | None needed: both ports estimate point times from the yaw angle and a 10 Hz scan rate. `timestamp_unit` has no effect. Motion compensation is therefore approximate | - | Known limitation |
| 15 | 2026-12-26 | Ground truth is `novatel_oem7_msgs/INSPVAX`, which evo and the installed ROS packages cannot read | Custom message, 1 Hz | `scripts/extract_gt.py` registers the definition with `rosbags` and writes TUM in a local ENU frame; `eval_evo.py` interpolates the 10 Hz estimate at the 1 Hz ground-truth stamps | Nearest-stamp matching at 0.01 s would drop most poses | Resolved |
| 16 | 2026-12-26 | Evaluation defaulted to Sim(3) alignment | Sim(3) rescales the trajectory and hides scale error, although lidar odometry is metric | Default is now SE(3); RPE delta is 10 m because ground truth is 1 Hz | - | Resolved |
| 17 | 2026-12-26 | evo computes the metric, then crashes while plotting: `ImportError: cannot import name 'docstring' from 'matplotlib'` | apt Matplotlib 3.5.1 registers its `mpl_toolkits` at Python start-up and shadows the one of pip Matplotlib 3.10.9 | `eval_evo.py` points `mpl_toolkits` at the matching copy before starting evo. Checked with a synthetic trajectory with a known 0.1 m error: APE RMSE 0.09999 m | - | Resolved |
| 18 | 2026-12-26 | FAST-LIO2 publishes odometry at about 6 Hz instead of 10 Hz while the CPU is mostly idle; 2323 of 3178 scans processed, gaps up to 0.9 s | The cloud subscription is best effort and each cloud is over 1 MB, but the default Fast DDS shared-memory segment is 512 KB, so clouds that do not fit are dropped silently | 64 MB segment in `configs/fastdds_large_clouds.xml`, loaded by both run scripts. Result: 3167 (FAST-LIO2) and 3173 (Point-LIO) scans, no gap over 0.11 s | - | Resolved |
| 19 | 2026-12-26 | Extracted trajectory has up to 2.6 s jumps and time running backwards 160 times, although the node output is regular | The WSL2 system clock is stepped back by about 2 s several times per run, and the bag reader sorts by receive time | `eval_evo.py` sorts poses by sensor time (`header.stamp`) | - | Resolved |
| 20 | 2026-12-26 | RPE over 10 m is about 18 m although the trajectories overlap | The SPAN body frame is turned about 90 degrees from the IMU frame. Measured on the run: constant yaw of -87.6 deg, median spread 0.9 deg | `extract_gt.py --yaw-offset -90`. ATE is not affected | About 2.6 deg of yaw remains | Resolved |
| 21 | 2026-12-26 | ATE falls from 1.20 m to 0.66 m (FAST-LIO2) and from 1.29 m to 0.71 m (Point-LIO) when ground-truth stamps are moved 0.5 s earlier | Ground truth seems to be stamped late: its ROS stamps are 0.9-1.0 s after the GPS time inside the same messages, and the speed profiles match best at a 0.45 s shift | None applied to the main result, which uses the published stamps. Shifted values are reported only as a sensitivity check (`scripts/check_time_offset.py`) | The exact offset between the recording PC and GPS time is unknown | Known limitation |
| 22 | 2026-12-26 | evo stops or swallows the rest of a script when results already exist | evo asks whether to overwrite and reads the answer from stdin | `--no_warnings` and closed stdin in `eval_evo.py` | - | Resolved |
| 23 | 2026-12-27 | With RViz open, scans are lost for up to 3.3 s, RViz prints `D3D12: Removing Device.` and does not exit, even on SIGKILL; WSL had to be restarted | RViz on the WSL2 D3D12 GPU driver | Run scripts set `LIBGL_ALWAYS_SOFTWARE=1` on WSL. Same 45 s test: 426 scans, no gaps, clean exit | - | Resolved |
| 24 | 2026-12-26 | RViz shows no point cloud with the upstream FAST-LIO2 layout | The layout displays `/Laser_map`, which is published only when `map_en` is true | `configs/fastlio2.rviz` and `configs/pointlio.rviz` show `/cloud_registered` with a top-down view of the loop | - | Resolved |
| 25 | 2026-12-27 | With `--duration` in a real terminal, playback freezes at the start (`ros2 bag play` in process state `T`) | `timeout` puts the player in a background process group, and its keyboard handling then gets it stopped by the terminal | `</dev/null` on `ros2 bag play` in both run scripts | - | Resolved |

## Runtime error template (paste real terminal output, never invent it)

```
$ <exact command>
<exact error output>
```

- ROS 2 distro / bag / launch file:
- When it occurs (build / launch / playback / evo):
- Diagnosis:
- Fix / workaround:
- Unresolved attempts and why:

## Known `[VERIFY]` items before first run

- [ ] Dataset bag path, LiDAR topic, IMU topic, point-cloud timestamp field/unit,
      LiDAR type, scan lines, IMU rate, extrinsics, and gravity convention.
- [ ] Ground-truth format (TUM / KITTI / ROS bag topic) and whether it is in the
      LiDAR or IMU body frame; record any `evo` alignment choice (`SE(3)` vs
      `Sim(3)`) in the report.
- [ ] `rivz2` fixed frame and TF frames (`camera_init` / `body` as appropriate)
      confirmed in the running system.
- [ ] ROS 2 distro actually installed on the target machine (`echo $ROS_DISTRO`).
- [ ] `livox_ros_driver2` installed and sourced before build.
