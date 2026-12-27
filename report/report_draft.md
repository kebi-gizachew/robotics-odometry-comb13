# Odometry from Papers to Real Data: FAST-LIO2 and Point-LIO on ROS 2

**Author:** Kebron Gizachew (UGR/2666/16)  
**Assignment:** Robotics Assignment, Combination 13 and Part 6: FAST-LIO2 and Point-LIO  
**Date:** 27 December 2026

---

## Abstract

This report replicates and compares two tightly coupled LiDAR-inertial odometry systems on
ROS 2: FAST-LIO2 [1] and Point-LIO [2], using their ROS 2 ports [3], [4]. Both were run on the
UrbanLoco sequence `HK-Data20190117` [6], a 600.7 m urban drive that both papers call `ulhk_4`,
and evaluated with `evo` [5] against 1 Hz ground truth. After SE(3) alignment, FAST-LIO2 reached
an absolute trajectory error (ATE) of 1.201 m RMSE and Point-LIO 1.293 m. The relative pose error
(RPE) over 10 m was 0.993 m and 1.009 m. The difference between the methods is smaller than the
effect of an apparent 0.5 s offset in the ground-truth time, so we consider them about equally
accurate on this sequence. As a bonus, we varied the scan voxel size of FAST-LIO2; smaller voxels
did not improve accuracy.

**Keywords**: LiDAR-inertial odometry, ROS 2, FAST-LIO2, Point-LIO, trajectory evaluation, ATE, RPE.

---

## I. Introduction

Odometry estimates the motion of a platform from its own sensors. LiDAR-inertial odometry (LIO)
combines LiDAR scans, which describe the geometry around the robot, with fast IMU measurements,
which predict its motion between scans. It is a core part of mapping and autonomous navigation.
This assignment goes from the theory in two research papers to a reproducible ROS 2 experiment on
real data.

Section II summarizes the basics and the two papers. Section III describes the replication of
FAST-LIO2 (Part 3), Section IV compares it with Point-LIO (Part 4), Section V discusses the limits,
Section VI presents the bonus extension (Part 6), and Section VII concludes.

## II. Background and Paper Forms

### A. Odometry Fundamentals

A tightly coupled LIO filter predicts the state with the IMU and corrects it with LiDAR points
matched to a local map. Both papers estimate orientation, position, velocity, IMU biases and
gravity. Both use the distance from a point to a plane fitted to its five nearest map points:

$$z = u^\top\left({}^G T_I {}^I T_L {}^L p - q\right),$$

where $u$ is the plane normal and $q$ a point on the plane ([1], Eq. (9), p. 5; [2], Eq. (6), p. 5).

The accuracy is measured with ATE and RPE on the translation part [5]. With estimated poses
$\hat T_i$, ground-truth poses $T_i$ and the aligning transform $S$:

$$\mathrm{ATE}_{\mathrm{RMSE}}=\sqrt{\frac{1}{N}\sum_{i=1}^{N}\lVert\mathrm{trans}(T_i^{-1} S \hat T_i)\rVert^2},$$

$$\mathrm{RPE}_{\mathrm{RMSE}}=\sqrt{\frac{1}{M}\sum_{(i,j)}\lVert\mathrm{trans}\left((T_i^{-1}T_j)^{-1}(\hat T_i^{-1}\hat T_j)\right)\rVert^2},$$

where the poses $i$ and $j$ are 10 m apart. ATE shows global consistency and RPE local drift. We use
SE(3) alignment, without scale correction, because LiDAR gives true distances.

### B. Extracted Paper Forms (Summary)

| Aspect | FAST-LIO2 [1] | Point-LIO [2] |
|---|---|---|
| Estimator | iterated Kalman filter, one update per scan (pp. 5-6) | Kalman filter without iteration, one update per point (p. 7) |
| Use of the IMU | input of the motion model (p. 4) | measured output of the motion model (pp. 4-5) |
| Motion distortion | corrected by backward propagation (p. 5) | avoided by using each point's own time (p. 7) |
| Map | ikd-Tree (pp. 6-10) | ikd-Tree from FAST-LIO2 (p. 4) |
| Strongest case | fast motion at low computing cost (p. 1) | very aggressive motion, saturated IMU (p. 1) |
| RMSE on `ulhk_4` | 2.57 m (Table IV, p. 13) | 2.17 m (Table 5, p. 16) |

Page numbers for FAST-LIO2 refer to the preprint arXiv:2107.06829v1. The full forms, with the key
equations, are in `report/part2_paper_forms.md`.

## III. Part 3 — Replication of FAST-LIO2

### A. Setup

The repository is built on Ubuntu 22.04.5 (WSL2 on Windows 11), ROS 2 Humble with
`fast_lio` from [3] pinned at commit `60c7619…` and `point_lio` from [4] pinned
at `a8e2d0d…`. Because both upstream READMEs require `livox_ros_driver2` for
build, it was installed and sourced beforehand (commit `2144554…`).
Hardware: Intel Core Ultra 7 255U (14 logical CPUs), integrated Intel Graphics, 15.4 GB RAM (7.5 GB for WSL2); the GPU is not used. Dataset bag: UrbanLoco
`HK-Data20190117` (`ulhk_4` in both papers), 321.6 s, 600.7 m, Velodyne HDL-32E on
`/velodyne_points_0` (10 Hz) and IMU on `/imu/data` (100 Hz). Ground truth: NovAtel SPAN `INSPVAX`,
1 Hz, converted to TUM.
The car is parked for the first 84 s.

Dataset-dependent parameters were set in `configs/fastlio2_override.yaml`
(topics, `lidar_type`, `scan_line`, extrinsics, covariances). Changed from upstream: `lid_topic` = `/velodyne_points_0`,
`path_en` = true, `pcd_save_en` = false; for Point-LIO `lid_topic`, `acc_norm` = 0.0979
and `satu_acc` = 0.30, because the bag stores acceleration at 0.01 x m/s^2.

### B. Procedure

1. Fetch pinned sources: `bash scripts/fetch_sources.sh`.
2. Build: `bash scripts/build_ws.sh`; source `install/setup.bash`.
3. Run FAST-LIO2 with RViz and record `/Odometry`:
   `bash scripts/run_part3_fastlio2.sh --bag ~/bags/raw/HK-Data20190117 --label fastlio2_part3`.
4. Extract trajectory from the recorded bag to TUM and evaluate it (`<run>` is `results/part3/fastlio2_part3`):
   `python3 scripts/eval_evo.py --extract-bag <run>/odom_bag --bag-topic /Odometry --extract-out <run>/est.tum`
   `python3 scripts/eval_evo.py --est <run>/est.tum --ref ~/bags/gt/HK-Data20190117_gt.tum --format tum --label fastlio2_part3 --out-dir <run> --align se3`.
5. Inspect RViz (Appendix A) and record any errors in `docs/error_log.md`.

### C. Measured Results (Part 3)

| Metric | Value | Source |
|---|---|---|
| ATE RMSE (m) | 1.201 (paper: 2.57, [1], Table IV) | `results/part3/fastlio2_part3/summary.csv` |
| ATE mean / median / std (m) | 1.071 / 0.843 / 0.542 | same |
| RPE RMSE (m, $\Delta$ = 10 m) | 0.993 | same |
| Associated pairs (N) | 317 ATE, 50 RPE | same |
| Alignment | SE(3), no scale correction | command |
| Playback rate / run duration | 1.0 / full bag (321.6 s) | `run_manifest.txt` |
| Run status / issues | Completed, 3167 of 3178 scans; see `docs/error_log.md` rows 18-24 | error log |

![Trajectories and errors of all runs](../results/comparison.png)

*Fig. 1. Trajectories of the two main runs after SE(3) alignment, and ATE and RPE of all main and
bonus runs.*

![FAST-LIO2 absolute error along the path](../results/part3/fastlio2_part3/fastlio2_part3_ape_map.png)

*Fig. 2. FAST-LIO2 absolute error along the path (RMSE 1.201 m, maximum 2.495 m).*

![FAST-LIO2 relative error over time](../results/part3/fastlio2_part3/fastlio2_part3_rpe_raw.png)

*Fig. 3. FAST-LIO2 relative error over 10 m (RMSE 0.993 m).*

### D. Errors and Resolutions

The full list of 25 entries is in `docs/error_log.md`. The most important ones were:

| Problem | Cause | Solution |
|---|---|---|
| Point-LIO repository not found | typo in the assignment sheet (`dfloraaa`) | use `dfloreaa/point_lio_ros2` |
| 27% of the scans were lost | Fast DDS shared memory (512 KB) smaller than one cloud | 64 MB segment, `configs/fastdds_large_clouds.xml` |
| Acceleration at rest 0.0979 instead of 9.8 | the bag stores it at 0.01 x m/s^2 | `acc_norm` and `satu_acc` adapted for Point-LIO |
| Poses in the wrong order | the WSL2 clock steps back during a run | sort by sensor time |
| RPE of about 18 m | ground-truth axes turned 90 degrees | `--yaw-offset -90` |
| RViz stalled and could not be closed | WSL2 GPU driver | software rendering |

## IV. Part 4 — Comparison of FAST-LIO2 and Point-LIO

### A. Controlled Protocol

Both methods used the same bag, ground truth, computer, ROS 2 build, playback rate and evo
settings. Topics, extrinsics, input downsampling and map resolution (0.5 m) are also the same. The
remaining differences are listed in `report/part4_comparison.md`.

### B. Quantitative Comparison

| Metric | FAST-LIO2 | Point-LIO |
|---|---|---|
| ATE RMSE (m) | 1.201 | 1.293 |
| ATE RMSE, three runs (m) | 1.196 to 1.201 | 1.226 to 1.322 |
| ATE RMSE, horizontal / vertical (m) | 1.106 / 0.469 | 1.284 / 0.152 |
| RPE RMSE over 10 m (m) | 0.993 | 1.009 |
| ATE / RPE RMSE with ground truth 0.5 s earlier (m) | 0.664 / 0.700 | 0.712 / 0.687 |
| RMSE reported in the paper (m) | 2.57 | 2.17 |
| Scans processed, of 3178 | 3167 | 3173 |
| Speed | real time; time per scan not measured | real time; time per scan not measured |

### C. Discussion

**Accuracy.** FAST-LIO2 is slightly better, by 0.092 m ATE (about 7%), and this order was the same
in three repeats. However, the ground truth seems to be stamped about 0.5 s late. Correcting this
lowers both ATE values by more than 0.5 m and reverses the RPE order. The two methods are therefore
about equally accurate on this sequence.

**Why they are close.** They share the map structure, the residual and the sensor data. Point-LIO
is made for aggressive motion, but this car reaches only 6.1 m/s and 0.47 rad/s, and the IMU never
saturates. The bag also has no time for each point, which reduces the benefit of updating point by
point.

**Difference from the papers.** Our errors are lower than the published ones, and the order is
reversed. The papers do not state their trajectory alignment, and the software and ground-truth
processing can differ. Our Point-LIO map is also coarser than in its paper (0.5 m instead of
0.25 m). We did not test these reasons separately, so we do not claim an improvement.

**Behaviour in RViz.** Both methods drew a consistent map of the block and returned close to the
start. No final run diverged.

## V. Discussion and Limitations

- The results come from one slow urban sequence and one computer. They do not cover aggressive
  motion, which is the main purpose of Point-LIO.
- The ground-truth time is uncertain by about 0.5 s, which affects the ATE more than the choice of
  method. The main results use the original time stamps.
- Point times are missing in the bag, so both ports estimate them from the yaw angle.
- The two methods have different parameters and cannot be configured identically.
- Time per scan and computer load were not measured, so we make no statement about efficiency.

## VI. Part 6 — Individual Bonus Extension

The main extension runs Point-LIO on the Part 3 sequence with the same evaluation. Its ATE was
1.293 m, against 1.201 m for FAST-LIO2, so updating at every point brought no measurable benefit in
this slow drive.

A second experiment changed only the FAST-LIO2 scan voxel size (`filter_size_surf`). The ATE was
1.196 m at 0.5 m, 1.232 m at 0.3 m and 1.239 m at 0.2 m. Using more points did not help here, and
the 0.2 m run also processed the fewest scans (3138). All values are in Appendix B, and the
procedure is in `report/part6_bonus.md`.

## VII. Conclusion

FAST-LIO2 and Point-LIO were built and run on ROS 2 Humble, and both followed the 600.7 m urban loop
in real time without diverging. FAST-LIO2 reached 1.201 m ATE and 0.993 m RPE, and Point-LIO
1.293 m and 1.009 m. The difference is small compared with the uncertainty of the ground-truth time,
so neither method is clearly better on this sequence. In the bonus experiment, a smaller voxel size
did not improve FAST-LIO2.

The main lesson is that the system around the algorithm matters as much as the algorithm. Lost
messages, wrong units, rotated axes and clock errors changed the results more than the choice of
method did. A useful next step would be a sequence with fast motion and real point times, where the
two methods should differ more.

---

## References

[1] W. Xu, Y. Cai, D. He, J. Lin, and F. Zhang, "FAST-LIO2: Fast direct
LiDAR-inertial odometry," *IEEE Transactions on Robotics*, vol. 38, no. 4,
pp. 2053-2073, Aug. 2022, doi: 10.1109/TRO.2022.3141876. Preprint: arXiv:2107.06829.

[2] D. He, W. Xu, N. Chen, F. Kong, C. Yuan, and F. Zhang, "Point-LIO: Robust
high-bandwidth light detection and ranging inertial odometry," *Advanced
Intelligent Systems*, vol. 5, no. 7, art. no. 2200459, 2023,
doi: 10.1002/aisy.202200459.

[3] SaxionMechatronics, "FAST_LIO_ROS2," GitHub repository. [Online]. Available:
https://github.com/SaxionMechatronics/FAST_LIO_ROS2 (branch `ros2`, commit
`60c76192e83c078e5817f57aed05af2e2edfa23d`, accessed Dec. 20, 2026).

[4] D. Florea and Point-LIO contributors, "point_lio_ros2," GitHub repository.
[Online]. Available: https://github.com/dfloreaa/point_lio_ros2 (branch `main`,
commit `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7`, accessed Dec. 20, 2026).

[5] M. Grupp, "evo: Python package for the evaluation of odometry and SLAM,"
2017. [Online]. Available: https://github.com/MichaelGrupp/evo (version 1.38.0).

[6] W. Wen, Y. Zhou, G. Zhang, S. Fahandezh-Saadi, X. Bai, W. Zhan, M. Tomizuka,
and L.-T. Hsu, "UrbanLoco: A full sensor suite dataset for mapping and
localization in urban scenes," in *Proc. IEEE Int. Conf. Robotics and Automation
(ICRA)*, 2020, pp. 2310-2316, doi: 10.1109/ICRA40945.2020.9196526.

---

## Appendix A — RViz Run Checklist (Summary)

Completed for the two recorded runs. The full checklist is in `docs/rviz_checklist.md`.

- [x] ROS 2 Humble and the workspace sourced.
- [x] Bag topics checked: `/velodyne_points_0` and `/imu/data`.
- [x] Override files checked: LiDAR type, scan lines, extrinsics, IMU rate, `acc_norm`.
- [x] FAST-LIO2 and Point-LIO started with the run scripts; RViz opened.
- [x] Fixed frame `camera_init`; child frame of the odometry is `body` for FAST-LIO2.
- [x] Registered cloud `/cloud_registered` and path `/path` visible for both methods.
- [x] Screen recorded. The video is submitted separately and is not stored in Git.
- [x] Logs and odometry saved; Point-LIO evaluated with evo during the recording.

## Appendix B — Part 6 Bonus: Measured Results Only

### B.1 Main extension: Point-LIO on the same sequence

| Run | Method | ATE RMSE (m) | RPE RMSE (m) | Pairs | Source |
|---|---|---|---|---|---|
| Part 3 baseline | FAST-LIO2 | 1.201 | 0.993 | 317 / 50 | `results/part3/fastlio2_part3/summary.csv` |
| Bonus extension | Point-LIO | 1.293 | 1.009 | 317 / 50 | `results/part6_bonus/pointlio_same_sequence/summary.csv` |

Evaluation settings: SE(3) alignment, RPE delta 10 m, estimate interpolated at
the 1 Hz ground-truth stamps, bag `HK-Data20190117`, `HK-Data20190117_gt.tum`.

#### Repeat runs (same settings)

| Method | ATE RMSE (m), run 1 / 2 / 3 | RPE RMSE (m), run 1 / 2 / 3 | Scans, run 1 / 2 / 3 |
|---|---|---|---|
| FAST-LIO2 | 1.201 / 1.196 / 1.196 | 0.993 / 0.960 / 0.961 | 3167 / 3168 / 3169 |
| Point-LIO | 1.293 / 1.226 / 1.322 | 1.009 / 1.063 / 1.008 | 3173 / 3146 / 3171 |

Run 1 was headless and is the main result. Run 2 is in `results/diagnostics/*_rviz_repeat`.
Run 3 is the 0.5 m sweep run (FAST-LIO2) and the run in the demo video (Point-LIO, `results/demo`).

### B.2 Parameter sweep

| Method | Parameter | Value | ATE RMSE (m) | RPE RMSE (m) | Source |
|---|---|---|---|---|---|
| FAST-LIO2 | `filter_size_surf` | 0.5 (baseline) | 1.196 | 0.961 | `results/part6_bonus/fastlio2_filter_size_surf_0.5` |
| FAST-LIO2 | `filter_size_surf` | 0.3 | 1.232 | 1.047 | `..._0.3` |
| FAST-LIO2 | `filter_size_surf` | 0.2 | 1.239 | 1.048 | `..._0.2` |

### B.3 Notes and failures

- All final runs completed: two main runs, three sweep runs and the repeats. None diverged.
- Earlier FAST-LIO2 runs lost 27% of the scans because of the middleware limit. They were replaced
  after the fix (`docs/error_log.md`, row 18).
- The 0.5 m sweep run repeats the Part 3 settings in a separate run, so its values differ slightly
  from the baseline.
- From 0.5 m to 0.2 m voxels, the ATE rose by about 4% and the RPE by about 9%.
