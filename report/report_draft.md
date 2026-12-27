# Odometry from Papers to Real Data: FAST-LIO2 and Point-LIO on ROS 2

**Author:** `[VERIFY: name, student ID]`
**Course / Assignment:** `[VERIFY: course code, assignment title]`
**Combination:** 13 (Paper 4: FAST-LIO2; Paper 5: Point-LIO)
**Date:** `[VERIFY]`

> **Draft status.** Sections 1–7 are drafted; every measured value, hardware
> spec, page/table reference, and unconfirmed paper claim is marked `[VERIFY]`.
> Replace tags only with confirmed or measured values. Target: ≤ 10 pages
> excluding references and appendices `[VERIFY: final page count]`.
> References use IEEE numeric style `[1]`.

---

## Abstract

This report replicates and compares two tightly coupled LiDAR–inertial odometry
systems on ROS 2: FAST-LIO2 [1] and Point-LIO [2], using their respective ROS 2
ports [3], [4]. Part 3 reproduces FAST-LIO2 on the course dataset and evaluates
absolute and relative trajectory error with `evo` [5]. Part 4 defines a
controlled comparison protocol, and Part 6 reports a single measurable bonus
extension (Point-LIO on the same sequence, or a single-parameter ablation).
Measured ATE/RPE values are `[VERIFY: insert measured summary or state that
measurements are reported in Sec. III/Appendix B]`; no results are fabricated.

**Keywords**— LiDAR-inertial odometry, ROS 2, FAST-LIO2, Point-LIO, trajectory
evaluation, ATE, RPE.

---

## I. Introduction

Odometry is the estimation of a platform's motion from onboard sensor data.
LiDAR–inertial odometry (LIO) fuses geometrically informative LiDAR scans with
high-rate IMU measurements to estimate pose and velocity, and is a core
front-end for SLAM and autonomous navigation. This assignment ("Odometry from
Papers to Real Data") asks us to move from the theoretical formulations in two
research papers to a reproducible ROS 2 implementation and quantitative
evaluation on real data.

The report is organized as follows. Section II summarizes odometry fundamentals
and the extracted paper forms. Section III covers the Part 3 replication of
FAST-LIO2. Section IV presents the Part 4 comparison scaffold and measured
comparison. Section V discusses limitations, Section VI reports the Part 6 bonus
extension, and Section VII concludes. Appendices contain the RViz/run checklist
and the measured bonus results (Appendix B).

## II. Background and Paper Forms

### A. Odometry Fundamentals

A tightly coupled LIO estimator propagates a navigation state
$x=(R,p,v,b_a,b_g)$ with IMU measurements and updates it using LiDAR residuals
against a local map. FAST-LIO2 [1] uses an iterated error-state Kalman filter
with direct raw-point registration against an incrementally maintained
ikd-Tree map; Point-LIO [2] performs point-by-point updates to support
high-bandwidth, aggressive motion. Exact state definitions, residual equations,
and update equations will be transcribed from the papers `[VERIFY: Eq. numbers
and page/section numbers from PDFs]`.

Evaluation uses absolute trajectory error (ATE) and relative pose error (RPE) in
translation (`trans_part` [5]). For estimated positions $\hat p_i$ and reference
positions $p_i$ after an alignment transform $S$:

$$\mathrm{ATE}_{\mathrm{RMSE}}=\sqrt{\frac{1}{N}\sum_{i=1}^{N}\left\|S(\hat p_i)-p_i\right\|^2},$$

$$\mathrm{RPE}_{\mathrm{RMSE}}=\sqrt{\frac{1}{M}\sum_{j=1}^{M}\left\|\Delta \hat p_j-\Delta p_j\right\|^2},$$

where $\Delta$ denotes relative motion over a fixed distance/time interval
`[VERIFY: use exact evo definitions and chosen delta in final text]`.

### B. Extracted Paper Forms (Summary)

| Aspect | FAST-LIO2 [1] | Point-LIO [2] |
|---|---|---|
| Estimator | Tightly coupled iterated EKF `[VERIFY p.]` | Tightly coupled point-wise updates `[VERIFY p.]` |
| Registration | Direct raw-point scan-to-map `[VERIFY p.]` | Point-by-point scan-to-map `[VERIFY p.]` |
| Map | ikd-Tree incremental map `[VERIFY p.]` | Incremental map `[VERIFY p.]` |
| Emphasized regime | Efficiency and robustness for fast motion `[VERIFY p.]` | High-bandwidth / aggressive motion `[VERIFY p.]` |
| Paper-reported metrics | `[VERIFY: Table/Fig./p. — do not fabricate]` | `[VERIFY: Table/Fig./p. — do not fabricate]` |

Full forms are in `report/part2_paper_forms.md`.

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

Dataset-dependent parameters were set in `configs/fastlio2_override.yaml`
(topics, `lidar_type`, `scan_line`, `timestamp_unit`, `acc_norm`/covariances,
extrinsics, IMU rate). Changed from upstream: `lid_topic` = `/velodyne_points_0`,
`path_en` = true, `pcd_save_en` = false; for Point-LIO `lid_topic`, `acc_norm` = 0.0979
and `satu_acc` = 0.30, because the bag stores acceleration at 0.01 x m/s^2.

### B. Procedure

1. Fetch pinned sources: `bash scripts/fetch_sources.sh`.
2. Build: `bash scripts/build_ws.sh`; source `install/setup.bash`.
3. Run FAST-LIO2 with RViz and record `/Odometry`:
   `bash scripts/run_part3_fastlio2.sh --bag <BAG> --label fastlio2_part3`.
4. Extract trajectory from the recorded bag to TUM and evaluate:
   `python3 scripts/eval_evo.py --extract-bag <run>/odom_bag --bag-topic /Odometry --extract-out <run>/est.tum`
   `python3 scripts/eval_evo.py --est <run>/est.tum --ref <GT> --format tum --label fastlio2_part3 --out-dir <run> --align se3`.
5. Inspect RViz (Appendix A) and record any errors in `docs/error_log.md`.

### C. Measured Results (Part 3)

| Metric | Value | Source |
|---|---|---|
| ATE RMSE (m) | 1.201 (paper: 2.57, FAST-LIO2 Table IV) | `results/part3/fastlio2_part3/summary.csv` |
| ATE mean / median / std (m) | 1.071 / 0.843 / 0.542 | same |
| RPE RMSE (m, $\Delta$ = 10 m) | 0.993 | same |
| Associated pairs (N) | 317 ATE, 50 RPE | same |
| Alignment | SE(3), no scale correction | command |
| Playback rate / run duration | 1.0 / full bag (321.6 s) | `run_manifest.txt` |
| Run status / issues | Completed, 3167 of 3178 scans; see `docs/error_log.md` rows 18-24 | error log |

Figures: `[VERIFY: insert <run>/fastlio2_part3_ape.png and _rpe.png from actual
run; caption with measured values]`.

### D. Errors and Resolutions

Summary of actual issues encountered during replication: `[VERIFY: summarize
entries from docs/error_log.md after running; include exact symptoms/fixes]`.
Known pre-run findings recorded there: incorrect assignment URL
(`dfloraaa` → `dfloreaa`), FAST-LIO2 default branch is `ros2`, launch is
`mapping_rviz.launch.py` (not `mapping.launch.py`), and assignment host lacked
ROS 2.

## IV. Part 4 — Comparison of FAST-LIO2 and Point-LIO

### A. Controlled Protocol

Both methods are run on the same bag and ground truth, with the same ROS 2
build, machine, playback settings, and evo configuration (`trans_part`, same
alignment, same RPE delta, same `t_max_diff`). Method-specific configuration
differences are documented from `configs/fastlio2_override.yaml` and
`configs/pointlio_override.yaml`.

### B. Quantitative Comparison (Measured Only)

| Metric | FAST-LIO2 [1] (ours) | Point-LIO [2] (ours) |
|---|---|---|
| ATE RMSE (m) | 1.201 | 1.293 |
| RPE RMSE (m), 10 m | 0.993 | 1.009 |
| Processing/wall time | real time at 1.0x; per-scan time not measured | real time at 1.0x; per-scan time not measured |
| Run success / failures | completed, 3167/3178 scans | completed, 3173/3178 scans |

### C. Qualitative Discussion

Observed differences in map stability, RViz trajectory quality, and failure
modes are `[VERIFY: describe from actual logs/recordings]`. Qualitative paper
claims must be cited with confirmed page/section references
`[VERIFY: FAST-LIO2 p.; Point-LIO p.]`. Full scaffold is in
`report/part4_comparison.md`.

## V. Discussion and Limitations

- Results are limited to one sequence and one hardware
  setup; generalization is not claimed.
- Parameter equivalence between the two systems is inherently approximate due
  to differing parameterizations. Differences are listed in
  `report/part4_comparison.md`.
- Alignment choice (`sim3` vs. `se3`) and timestamp association affect ATE/RPE;
  a single protocol was fixed (SE(3), 10 m RPE delta).
- Real-time runtime measurements depend on CPU/GPU load and are reported only
  if measured `[VERIFY]`.
- Any divergence or crash is reported as-is with logs in `docs/error_log.md`.

## VI. Part 6 — Individual Bonus Extension

The chosen extension is running Point-LIO [2] on the same sequence as Part 3
and comparing ATE/RPE under the identical evo protocol; an alternative
single-parameter ablation is supported by `scripts/run_part6_bonus.sh`
(e.g., FAST-LIO2 `filter_size_surf` or Point-LIO `point_filter_num`). The
procedure is documented in `report/part6_bonus.md`. Only measured results are
reported in Appendix B; chosen parameter values and outcomes are `[VERIFY:
fill from results/part6_bonus/]`.

## VII. Conclusion

This work set up a reproducible ROS 2 workspace pinning FAST-LIO2 and Point-LIO
source versions, a parameterized run/evaluation pipeline with `evo`, and a
controlled comparison/bonus scaffold. Part 3 replication achieved `[VERIFY:
measured ATE/RPE and run status]`; the Part 4 comparison found `[VERIFY:
measured comparison]`; the Part 6 bonus extension found `[VERIFY: measured
result]`. All numbers in the final report must derive from saved `results/`
artifacts, and any unresolved issues are documented in `docs/error_log.md`.

---

## References

[1] W. Xu, Y. Cai, D. He, J. Lin, and F. Zhang, "FAST-LIO2: Fast direct
LiDAR-inertial odometry," *IEEE Transactions on Robotics*, 2022,
doi: 10.1109/TRO.2022.3141876. `[VERIFY: vol., no., pp.]`

[2] D. He, W. Xu, and F. Zhang, "Point-LIO: Robust high-bandwidth light
detection and ranging inertial odometry," *Advanced Intelligent Systems*, 2023,
doi: 10.1002/aisy.202200459. `[VERIFY: vol., no., pp./article no.]`

[3] SaxionMechatronics, "FAST_LIO_ROS2," GitHub repository. [Online]. Available:
https://github.com/SaxionMechatronics/FAST_LIO_ROS2 (branch `ros2`, commit
`60c76192e83c078e5817f57aed05af2e2edfa23d`).

[4] D. Florea and Point-LIO contributors, "point_lio_ros2," GitHub repository.
[Online]. Available: https://github.com/dfloreaa/point_lio_ros2 (branch `main`,
commit `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7`).

[5] M. Grupp, "evo: Python package for the evaluation of odometry and SLAM,"
2017. [Online]. Available: https://github.com/MichaelGrupp/evo.

[6] `[VERIFY: dataset reference]`

---

## Appendix A — RViz Run Checklist (Summary)

Full checklist: `docs/rviz_checklist.md`.

- [ ] Source ROS 2 and workspace (`install/setup.bash`); confirm
      `echo $ROS_DISTRO`.
- [ ] Verify bag topics with `ros2 bag info <BAG>` `[VERIFY: topic names]`.
- [ ] Confirm override YAML values (LiDAR type, timestamp unit, IMU rate,
      extrinsics, `acc_norm`).
- [ ] Launch FAST-LIO2 via `mapping_rviz.launch.py` or Part 3 script; RViz opens.
- [ ] Fixed frame and TF display correct `[VERIFY: frame names, e.g.
      camera_init/body]`.
- [ ] Registered cloud `/cloud_registered` and trajectory visible
      `[VERIFY: Point-LIO topics]`.
- [ ] Record screen/terminal evidence; don't commit raw video.
- [ ] Save logs and odometry bag; run `eval_evo.py`; verify artifacts with
      `scripts/record_check.sh --mode verify --dir <run_dir> --gt`.

## Appendix B — Part 6 Bonus: Measured Results Only

> Fill only from actual `results/part6_bonus/` outputs. No fabricated values.
> If a run has not been performed, keep `[VERIFY]`.

### B.1 Default extension: Point-LIO on the same sequence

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

### B.2 Optional single-parameter ablation

| Method | Parameter | Value | ATE RMSE (m) | RPE RMSE (m) | Source |
|---|---|---|---|---|---|
| FAST-LIO2 | `filter_size_surf` | 0.5 (baseline) | 1.196 | 0.961 | `results/part6_bonus/fastlio2_filter_size_surf_0.5` |
| FAST-LIO2 | `filter_size_surf` | 0.3 | 1.232 | 1.047 | `..._0.3` |
| FAST-LIO2 | `filter_size_surf` | 0.2 | 1.239 | 1.048 | `..._0.2` |

### B.3 Notes and failures

- Runs attempted / failed: `[VERIFY: exact outcome and link to docs/error_log.md]`
- Observations: `[VERIFY: measured-only interpretation]`
