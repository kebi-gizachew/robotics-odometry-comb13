# Part 2 — Paper Extraction Forms

- **Paper 4:** FAST-LIO2 [1], ROS 2 port `SaxionMechatronics/FAST_LIO_ROS2` [3].
- **Paper 5:** Point-LIO [2], ROS 2 port `dfloreaa/point_lio_ros2` [4].

> **Page numbers.** For FAST-LIO2, pages, tables and equations refer to the open preprint
> arXiv:2107.06829v1 (20 pages). The journal version has pages 2053-2073, so its numbering
> can differ. For Point-LIO they refer to the published open-access article (pages 1 to 20).

---

## Form A — FAST-LIO2 [1]

| Field | Extraction | Location |
|---|---|---|
| Citation | W. Xu, Y. Cai, D. He, J. Lin, F. Zhang, *IEEE Trans. Robotics*, vol. 38, no. 4, pp. 2053-2073, Aug. 2022 | [1] |
| Research problem | Fast, robust and versatile LiDAR-inertial odometry and mapping with limited onboard computing | Abstract and Sec. I, p. 1 |
| Main idea 1 | Register raw points directly to the map, without feature extraction | Abstract, p. 1 |
| Main idea 2 | Keep the map in an incremental k-d tree, the **ikd-Tree**, with insertion, deletion, re-balancing and downsampling on the tree | Abstract, p. 1; Sec. V, pp. 6-10 |
| Estimator | Tightly coupled **iterated Kalman filter** on a manifold | Sec. IV-B, pp. 5-6 |
| State (24 dimensions) | attitude, position, velocity, gyroscope bias, accelerometer bias, gravity, LiDAR-IMU rotation and translation | Eq. (2), p. 4 |
| Use of the IMU | **Input** of the motion model: propagation at every IMU sample, then backward propagation to undistort the scan | Eqs. (1), (2), (6), pp. 4-5 |
| LiDAR residual | Point-to-plane distance; plane fitted to the 5 nearest map points | Eqs. (4), (9), p. 5 |
| Update rate | Once per scan, with scans of 10 ms to 100 ms | Sec. III, p. 4 |
| Map management | Local map cube around the LiDAR; far points are deleted when the map moves | Sec. V-A, p. 6 |
| Main parameters | map size 1000 m, map resolution 0.5 m, 1 of 4 points used | Sec. VI-A, p. 11 |
| Key claims | up to 100 Hz odometry and mapping outdoors; rotation up to 1000 deg/s indoors; FAST-LIO2 or one of its variants is best in 18 of 19 sequences | Abstract, p. 1; Sec. VI-C, p. 13 |
| Result on our sequence | RMSE **2.57 m** on `ulhk_4`; LILI-OM is better there with 2.29 m | Table IV, p. 13 |
| Sequence details | `ulhk_4` = `HK-Data20190117`, 5:18 min, 0.60 km | Table VIII, p. 18 |
| Stated limits | No loop detection or correction, so drift remains. With maps over 2000 m, drift can cause false matches with old map points | Sec. VI-C, pp. 12-13 |
| ROS 2 port | package `fast_lio`, launch `mapping_rviz.launch.py`, odometry on `/Odometry` | [3] |
| Role here | Part 3 replication, Part 4 comparison, Part 6 parameter sweep | — |

## Form B — Point-LIO [2]

| Field | Extraction | Location |
|---|---|---|
| Citation | D. He, W. Xu, N. Chen, F. Kong, C. Yuan, F. Zhang, *Advanced Intelligent Systems*, vol. 5, no. 7, art. 2200459, 2023 | [2] |
| Research problem | Odometry for very aggressive motion, where scans are distorted and the IMU can saturate | Abstract and Sec. 1, p. 1 |
| Main idea 1 | **Point-by-point** update at the true sampling time of each point, which removes in-frame motion distortion | Abstract, p. 1; Sec. 4.4, p. 7 |
| Main idea 2 | Motion modelled as a random process, with the IMU as a measured **output** instead of an input | Sec. 4.2, pp. 4-5; Sec. 4.4, p. 7 |
| Estimator | Tightly coupled **extended Kalman filter** on a manifold, without iteration | Sec. 4.3, pp. 5-6; Sec. 4.4, p. 7 |
| State (24 dimensions) | attitude, position, velocity, gyroscope bias, accelerometer bias, gravity, angular velocity, acceleration | Eq. (4), p. 4 |
| Use of the IMU | Separate measurement update; a saturated channel is skipped | Eqs. (7), (14), pp. 5-6 |
| LiDAR residual | Point-to-plane distance for one point; plane from the 5 nearest map points within 5 m | Eqs. (6), (12), pp. 5-6 |
| Map management | ikd-Tree from FAST-LIO2 | Sec. 3, p. 4 |
| Main parameters | map size 2000 m, map resolution 0.25 m | Sec. 5.1, p. 7 |
| Key claims | 4-8 kHz odometry output; works at 75 rad/s, beyond the IMU range; accuracy and computing time comparable to other methods | Abstract, p. 1 |
| Result on our sequence | RMSE **2.17 m** on `ulhk_4`, against 2.57 m for FAST-LIO2 | Table 5, p. 16 |
| Computing time on our sequence | 20.54 ms per scan, against 20.14 ms for FAST-LIO2 | Table 7, p. 16 |
| Stated limits | LiDAR drivers deliver whole scans, so points are sorted and processed after a scan arrives (p. 7). Nearest-point search cannot run in parallel as in FAST-LIO2 (p. 16). Drift is higher on `lili_8` because parameters are not tuned per sequence (pp. 15-16) | Secs. 5.1, 6.1.2, 6.2 |
| ROS 2 port | package `point_lio`, node `pointlio_mapping`, odometry on `/aft_mapped_to_init` | [4] |
| Role here | Part 4 comparison and Part 6 main extension | — |

The assignment sheet gives `dfloraaa/point_lio_ros2`; the real repository is
`dfloreaa/point_lio_ros2` (`docs/error_log.md`, row 1).

---

## Comparison of the two forms

| Aspect | FAST-LIO2 [1] | Point-LIO [2] |
|---|---|---|
| State update | once per scan, iterated | once per point, not iterated |
| IMU | input of the motion model | measured output of the motion model |
| Motion distortion | corrected by backward propagation | avoided by using each point's own time |
| Map | ikd-Tree | ikd-Tree (from FAST-LIO2) |
| Residual | point-to-plane, raw points | point-to-plane, raw points |
| Strongest case | high speed at low computing cost | very aggressive motion, saturated IMU |
| RMSE on `ulhk_4` | 2.57 m | 2.17 m |

## Key equations

$\boxplus$ adds a small change to a state on the manifold, and $\boxminus$ is the difference
between two states.

**FAST-LIO2** (pp. 4-6)

- Propagation with each IMU sample, Eq. (6):
  $\hat x_{i+1} = \hat x_i \boxplus (\Delta t f(\hat x_i, u_i, 0))$
- Point-to-plane residual, Eq. (9):
  $z_j^\kappa = u_j^\top\left({}^G\hat T_{I_k}^\kappa {}^I\hat T_{L_k}^\kappa {}^L p_j - {}^G q_j\right)$
- Kalman gain, Eq. (14): $K = (H^\top R^{-1} H + P^{-1})^{-1} H^\top R^{-1}$.
  The inverted matrix has the size of the state, not of the measurement, which is much faster
  with thousands of points.

**Point-LIO** (pp. 4-6)

- Motion model, from Eq. (2): $\dot R = R\lfloor\omega\rfloor$, $\dot p = v$, $\dot v = R a + g$,
  $\dot\omega = w_g$, $\dot a = w_a$
- LiDAR measurement for one point, Eq. (6):
  $0 = u_k^\top\left({}^G T_{I_k}({}^I p_{m_k} - n_{L_k}) - {}^G q_k\right)$
- IMU measurement, Eq. (7): $\omega_m = \omega + b_g + n_g,\quad a_m = a + b_a + n_a$
- Update, Eqs. (20) and (21): $\delta x = K r,\quad
  K = \hat P H^\top (H \hat P H^\top + \mathcal{R})^{-1},\quad \bar x = \hat x \boxplus \delta x$
