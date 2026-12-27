# Part 1 — Odometry Basics

> LiDAR-inertial odometry (LIO) fundamentals needed to read Parts 2 to 6.
> Reference numbers follow `report/ieee_refs.md`.

## 1.1 Problem statement

Odometry estimates how a sensor platform moves over time from onboard
measurements, without a prior map. A LiDAR-inertial system fuses:

- **LiDAR points**, sampled one after another during a scan, which give geometric
  constraints against a local map; and
- **IMU measurements** (acceleration $a_m$ and angular rate $\omega_m$) at a higher
  rate, which predict short-term motion and make gravity observable.

The core state is $x = (R, p, v, b_\omega, b_a, g)$: orientation, position, velocity,
gyroscope bias, accelerometer bias and gravity. The two papers extend it differently:

- **FAST-LIO2** adds the LiDAR-IMU extrinsic rotation and translation
  ([1], Eq. (2), Sec. IV-A).
- **Point-LIO** adds the angular velocity and acceleration of the body
  ([2], Eq. (4), Sec. 4.2.1).

Both states have 24 dimensions. The usual IMU measurement model is

$$a_m = R^\top(\ddot p - g) + b_a + n_a, \qquad
\omega_m = \omega + b_\omega + n_\omega$$

with Gaussian noise $n_a, n_\omega$ and slowly changing (random-walk) biases.

## 1.2 Two ways to fuse LiDAR and IMU

1. **Loosely coupled**: the IMU gives an initial pose for a separate scan registration.
   Simpler, but usually less robust and accurate ([2], Sec. 2.3).
2. **Tightly coupled**: LiDAR residuals and IMU data are combined in one estimator, by
   Kalman filtering or optimization. FAST-LIO2 [1] and Point-LIO [2] are both tightly
   coupled Kalman filters.

## 1.3 Scan-to-map registration

Both methods use the same geometric idea. A LiDAR point is moved to the global frame with
the current pose, its five nearest map points are found, and a small plane is fitted to
them. The residual is the distance from the point to that plane:

$$z = u^\top\left({}^G T_I~{}^I T_L~{}^L p - q\right)$$

where $u$ is the plane normal and $q$ a point on the plane ([1], Eq. (9), Sec. IV-B).
Point-LIO uses the same type of residual for one point at a time ([2], Eqs. (6) and (12)).
The difference is **when** the state is updated: FAST-LIO2 updates once per scan, Point-LIO
updates at the time of each point.

## 1.4 Trajectory evaluation (evo)

Let $\hat T_i$ be the estimated pose, $T_i$ the ground-truth pose and $S$ the rigid
transform that aligns the two trajectories (Umeyama). We use `evo` [5] with the
translation part of the error (`trans_part`).

**Absolute Trajectory Error (ATE, called APE in evo)** measures global consistency:

$$\mathrm{ATE}_{\mathrm{RMSE}} = \sqrt{\frac{1}{N}\sum_{i=1}^{N}
\lVert \mathrm{trans}(T_i^{-1}~S~\hat T_i)\rVert^2 }$$

**Relative Pose Error (RPE)** measures local drift over pose pairs $(i, j)$ that are a fixed
distance $\Delta$ apart:

$$\mathrm{RPE}_{\mathrm{RMSE}} = \sqrt{\frac{1}{M}\sum_{(i,j)}
\lVert \mathrm{trans}\left((T_i^{-1} T_j)^{-1}
(\hat T_i^{-1} \hat T_j)\right)\rVert^2 }$$

### Settings used for every result in this repository

| Setting | Value | Reason |
|---|---|---|
| Error part | `trans_part` | translation error in metres |
| Alignment | SE(3) (`--align`) | LiDAR odometry has metric scale; Sim(3) would hide scale error |
| RPE distance $\Delta$ | 10 m | ground truth is only 1 Hz, so 1 m steps are too short |
| Time association | estimate interpolated at the 1 Hz ground-truth stamps | nearest-stamp matching at 0.01 s would drop most poses |
| Trajectory format | TUM | written by `scripts/extract_gt.py` and `scripts/eval_evo.py` |

## 1.5 Experimental platform and dataset

| Item | Value |
|---|---|
| CPU | Intel Core Ultra 7 255U, 14 logical CPUs |
| GPU | integrated Intel Graphics, not used by either method |
| RAM | 15.4 GB, of which 7.5 GB is available to WSL2 |
| OS | Ubuntu 22.04.5 in WSL2 on Windows 11, kernel 6.18.58.1-microsoft-standard-WSL2 |
| ROS 2 / evo | Humble / 1.38.0 |
| Dataset | UrbanLoco [6], sequence `HK-Data20190117` (`ulhk_4` in both papers) |
| Length | 321.6 s and 600.7 m; the car is parked for the first 84 s |
| LiDAR | Velodyne HDL-32E, 32 lines, 10 Hz, topic `/velodyne_points_0`, 3178 scans |
| IMU | Xsens MTi-10, 100 Hz, topic `/imu/data` |
| Ground truth | NovAtel SPAN (`INSPVAX`), 1 Hz, 318 poses |
| Extrinsics LiDAR to IMU | translation (0, 0, 0.28) m, identity rotation |

## 1.6 How to reproduce

The commands are in `README.md`. Problems met on the way are in `docs/error_log.md`.
