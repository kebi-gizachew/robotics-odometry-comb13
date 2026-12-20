# Part 1 — Odometry Basics (Draft)

> Scope: LiDAR–inertial odometry (LIO) fundamentals needed to interpret Parts 2–6.
> Any dataset/hardware-specific value is marked `[VERIFY]` and must be replaced
> with measured/confirmed values before submission.

## 1.1 Problem statement

Odometry estimates the sensor platform's motion over time from onboard
measurements, without requiring a prior map. A LiDAR–inertial odometry system
fuses:

- **LiDAR point clouds** $Z_k$ with per-point timestamps at times $t_k$, giving
  geometric constraints against a local map; and
- **IMU measurements** (specific force $a_m$ and angular rate $\omega_m$) at high
  rate, providing short-term motion prediction and gravity observability.

The state typically estimated is
$x = (R, p, v, b_a, b_g)$ (orientation, position, velocity, accelerometer and
gyroscope biases), with gravity $g$ either known or estimated
`[VERIFY: exact state definition in each paper, Eq./Sec. numbers]`.

The IMU measurement model is:

$$a_m = R^\top(\ddot p - g) + b_a + n_a, \qquad
\omega_m = \omega + b_g + n_g$$

with Gaussian noise $n_a, n_g$ and slowly varying biases
`[VERIFY: notation matches paper]`.

## 1.2 Two families of LiDAR-inertial fusion

1. **Loosely coupled** — LiDAR odometry and IMU integration are separate, then
   fused (e.g., EKF over poses). Simpler, but less robust under fast motion.
2. **Tightly coupled** — raw LiDAR residuals and IMU propagation are combined in
   one estimator (iterated EKF / factor graph). Both assigned papers
   (FAST-LIO2 [1], Point-LIO [2]) use tightly coupled LiDAR-inertial estimation.

## 1.3 Scan-to-map registration

Given a current scan and a local map, registration minimizes a point-to-plane
(or point-to-map) residual. FAST-LIO2 [1] performs **direct** registration on raw
points against an incrementally maintained map (ikd-Tree) and avoids explicit
feature extraction; the exact residual and update equations should be cited from
the paper `[VERIFY: Eq. numbers, Sec./page]`. Point-LIO [2] retains a similar
registration principle but performs point-by-point state updates to handle
high-bandwidth motion and aggressive dynamics `[VERIFY: paper Sec./Eq./page]`.

## 1.4 Trajectory evaluation metrics (evo)

Let estimated positions be $\hat p_i$ and reference (ground-truth) positions be
$p_i$ after optional rigid/scale alignment $S$ (Umeyama). We use the `evo`
toolbox [5] with `trans_part` error mode.

### Absolute Trajectory Error (ATE)

$$\mathrm{ATE}_{\mathrm{RMSE}} = \sqrt{\frac{1}{N}\sum_{i=1}^{N}
\lVert \mathrm{trans}\!\left(S(\hat T_i)^{-1} T_i\right)\rVert^2 }$$

ATE measures global consistency of the estimated trajectory against ground truth.
It requires temporal association between estimated and reference poses.

### Relative Pose Error (RPE)

For pose pairs separated by a fixed distance/time $\Delta$:

$$\mathrm{RPE}_{\mathrm{RMSE}} = \sqrt{\frac{1}{M}\sum_{j=1}^{M}
\lVert \mathrm{trans}\!\left((T_{j+\Delta}^{-1} T_j)^{-1}
((\hat T_{j+\Delta}^{-1} \hat T_j))\right)\rVert^2 }$$

RPE measures local drift per unit motion/time. This project evaluates RPE with
`--delta 1.0 --delta_unit m` by default `[VERIFY: final chosen delta for report]`.

### Alignment and reporting convention

| Setting | Value used in this repo | Notes |
|---|---|---|
| `evo_ape` error mode | `-r trans_part` | translation-only ATE |
| `evo_rpe` error mode | `-r trans_part` | translation-only RPE |
| Alignment | `sim3` (`--align --correct_scale`) by default | `se3` (`--align`) and `none` also supported; **must be reported consistently** |
| Max time diff | `0.01 s` default in `eval_evo.py` | adjust if bag/GT timestamps are noisy `[VERIFY]` |
| RPE delta | `1.0 m` default | `[VERIFY]` final value |
| Ground-truth format | TUM default | `kitti`, `euroc`, `bag` also supported `[VERIFY: actual GT format]` |

All numbers in this report must come from actual `results/` outputs and must not
be fabricated. Replace `[VERIFY]` tags with measured values and file paths.

## 1.5 Experimental platform and dataset (to be confirmed)

| Item | Value | Status |
|---|---|---|
| CPU | `[VERIFY: lscpu output]` | Not yet recorded on target machine |
| GPU | `[VERIFY: lspci / nvidia-smi]` | Not yet recorded |
| RAM | `[VERIFY: free -h]` | Not yet recorded |
| OS / kernel | `[VERIFY: uname -a on target host]` | Authoring host was Windows/MSYS; target must be Ubuntu |
| ROS 2 distro | `[VERIFY: echo $ROS_DISTRO]` | Humble recommended by upstream |
| Dataset / bag path | `[VERIFY: bag path and name]` | Manual input required |
| Ground truth source | `[VERIFY: motion-capture / SLAM benchmark GT]` | Manual input required |
| LiDAR model & rate | `[VERIFY]` | Must match override YAML |
| IMU model & rate | `[VERIFY]` | Must match override YAML |
| Extrinsics $T_{L}^{I}$ | `[VERIFY]` | Must match override YAML |

## 1.6 Reproduction pointers

1. Fetch pinned sources: `bash scripts/fetch_sources.sh`.
2. Build: `bash scripts/build_ws.sh` (after sourcing `livox_ros_driver2`).
3. Edit `configs/fastlio2_override.yaml` / `configs/pointlio_override.yaml` for
   the dataset (all `[VERIFY]` fields).
4. Run Part 3: `bash scripts/run_part3_fastlio2.sh --bag <BAG>`.
5. Evaluate: `python3 scripts/eval_evo.py ...` (see README).
6. Record real issues in `docs/error_log.md`.
