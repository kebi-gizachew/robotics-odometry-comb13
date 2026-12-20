# Part 2 — Paper Extraction Forms (Draft)

Papers for Combination 13:

- **Paper 4:** FAST-LIO2 — *FAST-LIO2: Fast Direct LiDAR-Inertial Odometry* [1]
  (ROS 2 port: `SaxionMechatronics/FAST_LIO_ROS2` [3]).
- **Paper 5:** Point-LIO — *Point-LIO: Robust High-Bandwidth LiDAR-Inertial
  Odometry* [2] (ROS 2 port: `dfloreaa/point_lio_ros2` [4]).

> Rule: every exact equation number, section/page/table number, and reported
> number must be confirmed from the PDF and written in place of `[VERIFY]`.
> No values below are fabricated.

---

## Form A — FAST-LIO2 [1]

| Field | Extraction | Source location |
|---|---|---|
| Full citation | W. Xu, Y. Cai, D. He, J. Lin, and F. Zhang, "FAST-LIO2: Fast Direct LiDAR-Inertial Odometry," *IEEE Trans. Robotics*, 2022, DOI: 10.1109/TRO.2022.3141876 `[VERIFY: vol., no., pp., year]` | [1] |
| Research problem | Computationally efficient, robust tightly coupled LiDAR-inertial odometry with direct registration of raw LiDAR points and incremental mapping | `[VERIFY: Sec./p.]` |
| Core representation | Incremental k-d tree (**ikd-Tree**) map supporting incremental insertion, deletion (downsampling), and kNN/box queries | `[VERIFY: Sec./p.]` |
| State / estimator | Tightly coupled **iterated extended Kalman filter (IEKF)** on manifold (IKFoM) `[VERIFY: state vector and Eq. numbers]` | `[VERIFY: Sec./p.]` |
| IMU handling | IMU-driven forward propagation between LiDAR scans, then iterated measurement update using LiDAR residuals `[VERIFY: propagation/update equations Eq. numbers]` | `[VERIFY]` |
| LiDAR residual / scan matching | Direct point-to-map plane residual on raw points; no explicit feature extraction required | `[VERIFY: Eq./Sec.]` |
| Mapping / map management | ikd-Tree incremental map with voxel downsampling (`filter_size_map`, `filter_size_surf` in ROS port) | `[VERIFY: Sec./p.]` |
| Supported LiDARs / sensors | Spinning (Velodyne, Ouster) and solid-state (Livox Avia, Horizon, MID-70), external IMU support | `[VERIFY: Sec./p.]` |
| Key claims | High-rate mapping (>100 Hz claim), direct registration, better accuracy than feature-based pipelines in stated experiments `[VERIFY exact claims and numbers]` | `[VERIFY: Abstract/experiments]` |
| Reported benchmark metrics | `[VERIFY: DO NOT copy until table/figure/page confirmed]` | `[VERIFY: Table/Fig./p.]` |
| Stated limitations | `[VERIFY: read Discussion/Conclusion]` | `[VERIFY: p.]` |
| ROS 2 port | `fast_lio` package; launches `mapping_rviz.launch.py` / `mapping_bag.launch.py`; odometry topic `/Odometry`; config via `config_path`/`config_file` | [3] + verified upstream source 2026-12-20 |
| Relevance to Assignment Parts 3–6 | Primary Part 3 replication target; Part 6 optional ablation (e.g., `filter_size_surf` / `point_filter_num`) | — |

**Notes / open verification for Form A**

- `[VERIFY]` exact definition of the IEKF state, the point-to-plane residual,
  and the update equation from the PDF before writing equations in the report.
- `[VERIFY]` which experiments/tables support the >100 Hz and accuracy claims.
- `[VERIFY]` whether the paper's evaluation uses SE(3) or Sim(3) alignment;
  report our own choice explicitly (`eval_evo.py` defaults to `sim3`).

---

## Form B — Point-LIO [2]

| Field | Extraction | Source location |
|---|---|---|
| Full citation | D. He, W. Xu, and F. Zhang, "Point-LIO: Robust High-Bandwidth Light Detection and Ranging Inertial Odometry," *Advanced Intelligent Systems*, 2023, DOI: 10.1002/aisy.202200459 `[VERIFY: vol., no., article no., year]` | [2] |
| Research problem | LiDAR-inertial odometry robust to high-bandwidth motion and aggressive dynamics by updating state at the sampling time of each LiDAR point | `[VERIFY: Sec./p.]` |
| Core representation | Point-by-point sequential state update inside a tightly coupled filter; uses an incremental map (ikd-Tree in the upstream implementation) `[VERIFY paper Sec./p. for map]` | `[VERIFY]` |
| State / estimator | Tightly coupled point-wise Kalman-type filter (state includes pose/velocity/biases and possibly gravity `[VERIFY exact state vector]`) | `[VERIFY: Sec./Eq.]` |
| IMU handling | Uses IMU measurements at high rate; supports point-by-point fusion/propagation between LiDAR samples; supports IMU-as-input or output variants in ROS port `[VERIFY paper vs. port]` | `[VERIFY]` |
| LiDAR residual / scan matching | Per-point measurement update with point-to-plane residual, sequential per point `[VERIFY equations/timing]` | `[VERIFY: Eq./p.]` |
| Mapping / map management | Local map with downsampling; incremental map structure `[VERIFY paper details]` | `[VERIFY]` |
| Supported LiDARs / sensors | Livox series and common spinning LiDARs via ROS 2 port configs (`avia`, `horizon`, `mid360`, `ouster64`, `velody16`, `unilidar_l1/l2`) | [4] |
| Key claims | Robustness/accuracy under high-bandwidth and aggressive motion `[VERIFY exact claim + numbers]` | `[VERIFY: Abstract/experiments]` |
| Reported benchmark metrics | `[VERIFY: DO NOT copy until table/figure/page confirmed]` | `[VERIFY: Table/Fig./p.]` |
| Stated limitations | `[VERIFY: read Discussion/Conclusion]` | `[VERIFY: p.]` |
| ROS 2 port | `point_lio` package; launch files hardcode config per LiDAR (`mapping_velody16.launch.py`, etc.); odometry topic `/aft_mapped_to_init` (or `/odom_corrected` in corrected-odom launches) | [4] + verified upstream source 2026-12-20 |
| Relevance to Assignment Parts 3–6 | Part 4 comparison baseline and default Part 6 bonus extension (Point-LIO on same sequence); also parameter ablation candidate (`point_filter_num`) | — |

**Notes / open verification for Form B**

- Assignment sheet cites `dfloraaa/point_lio_ros2`; verified actual repository is
  `dfloreaa/point_lio_ros2` (documented in `docs/error_log.md`).
- `[VERIFY]` exact point-wise update equations, propagation frequency assumptions,
  and state definition from the PDF.
- `[VERIFY]` all reported numbers with page/table/figure references.

---

## Comparison of paper forms (qualitative, to be verified against PDFs)

| Aspect | FAST-LIO2 [1] | Point-LIO [2] |
|---|---|---|
| Update granularity | Per LiDAR scan, iterated EKF `[VERIFY]` | Per LiDAR point, sequential updates `[VERIFY]` |
| Map structure | ikd-Tree incremental map | ikd-Tree used in implementation `[VERIFY in paper]` |
| Feature extraction | Direct raw-point registration | Direct point-wise registration `[VERIFY]` |
| Motion regime emphasized | Fast motion, computational efficiency | High-bandwidth / aggressive motion `[VERIFY]` |
| Reported metrics to confirm | `[VERIFY: Table/Fig./p.]` | `[VERIFY: Table/Fig./p.]` |

## Equations to transcribe from PDFs (leave blank until verified)

- FAST-LIO2 IMU propagation: `[VERIFY: Eq. (n), p.]`
- FAST-LIO2 point-to-plane residual: `[VERIFY: Eq. (n), p.]`
- FAST-LIO2 iterated update: `[VERIFY: Eq. (n), p.]`
- Point-LIO point-wise update: `[VERIFY: Eq. (n), p.]`
- Point-LIO IMU/kinodynamic model: `[VERIFY: Eq. (n), p.]`
