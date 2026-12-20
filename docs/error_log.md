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
| 9 | | | | | | |
| 10 | | | | | | |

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
