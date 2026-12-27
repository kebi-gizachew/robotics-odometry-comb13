# Part 4 — FAST-LIO2 vs. Point-LIO Comparison

> All of our numbers come from the runs saved in `results/`. Page references for FAST-LIO2
> are to the arXiv preprint, as explained in `report/part2_paper_forms.md`.

## 4.1 Goal and controlled protocol

FAST-LIO2 [1] and Point-LIO [2] are compared under the same conditions:

- **Data:** UrbanLoco `HK-Data20190117` (`ulhk_4` in both papers), the full 321.6 s bag.
- **Ground truth:** NovAtel SPAN `INSPVAX`, 1 Hz, converted to TUM by `scripts/extract_gt.py`.
- **Machine:** Intel Core Ultra 7 255U, 7.5 GB RAM in WSL2, Ubuntu 22.04.5, ROS 2 Humble,
  the same workspace build.
- **Evaluation:** evo 1.38.0, `trans_part`, SE(3) alignment without scale correction, RPE
  over 10 m, estimate interpolated at the ground-truth stamps.
- **Playback:** rate 1.0, RViz closed for the main runs.
- **Configuration:** same topics, extrinsics, input downsampling and map resolution. The
  remaining differences are listed in Section 4.5.

## 4.2 Commands that produce the comparison data

```bash
# FAST-LIO2 (Part 3 script, records /Odometry)
bash scripts/run_part3_fastlio2.sh --bag "$BAG" --label fastlio2_part3

# Point-LIO on the same sequence (Part 6 script, records /aft_mapped_to_init)
bash scripts/run_part6_bonus.sh --mode same-sequence --method pointlio \
    --bag "$BAG" --gt "$GT_TUM" --gt-format tum --align se3 \
    --label pointlio_same_sequence
```

Evaluation is done by `scripts/eval_evo.py`; each run writes:
`<label>_ape.png`, `<label>_rpe.png`, `<label>_ape_stats.json`,
`<label>_rpe_stats.json`, `<label>_summary.json`, `summary.json`, `summary.csv`.

## 4.3 Quantitative comparison table

| Metric | FAST-LIO2 [1] (our run) | Point-LIO [2] (our run) | Source file / note |
|---|---|---|---|
| Dataset / sequence | UrbanLoco HK-Data20190117 (`ulhk_4`) | same | — |
| Playback rate | 1.0 | 1.0 | `run_manifest.txt` |
| Trajectory duration / length | 316.9 s / 601.6 m | 317 s / 607.1 m | ground truth 600.7 m |
| ATE RMSE (m) | 1.201 | 1.293 | `summary.csv` |
| ATE mean / median / std (m) | 1.071 / 0.843 / 0.542 | 1.137 / 1.091 / 0.616 | `summary.csv` |
| RPE RMSE (m, $\Delta$ = 10 m) | 0.993 | 1.009 | `summary.csv` |
| RPE mean / std (m) | 0.840 / 0.531 | 0.858 / 0.532 | `summary.csv` |
| Associated pose pairs (N) | 317 ATE / 50 RPE | 317 ATE / 50 RPE | `summary.csv` |
| Alignment / scale correction | SE(3) / none | SE(3) / none | same |
| End-to-end processing time / wall time | kept up at 1.0x; per-scan time not measured | same | — |
| Sensitivity: ATE / RPE RMSE with ground truth 0.5 s earlier (m) | 0.664 / 0.700 | 0.712 / 0.687 | `results/diagnostics/gt_minus_0.5s`, error log row 21 |
| ATE RMSE, horizontal / vertical (m) | 1.106 / 0.469 | 1.284 / 0.152 | `scripts/check_time_offset.py` |
| Paper-reported RMSE on `ulhk_4` (m) | 2.57 (FAST-LIO2 Table IV) | 2.17 (Point-LIO Table 5) | evaluation settings may differ |
| Run success / failures | 3167 / 3178 scans | 3173 / 3178 scans | `docs/error_log.md` |

## 4.4 Qualitative comparison

| Criterion | FAST-LIO2 [1] | Point-LIO [2] | What we observed |
|---|---|---|---|
| State update | once per scan, iterated Kalman filter (Sec. IV-B, pp. 5-6) | once per point, Kalman filter without iteration (Sec. 4.4, p. 7) | both gave a 10 Hz trajectory, because Point-LIO was set to publish once per scan |
| Map | ikd-Tree (Sec. V, pp. 6-10) | ikd-Tree (Sec. 3, p. 4) | both maps showed the same streets, without visible doubling |
| Aggressive motion | rotation up to 1000 deg/s (Abstract, p. 1) | 75 rad/s, beyond the IMU range (Abstract, p. 1) | **not tested**: our car reached only 6.1 m/s and 0.47 rad/s |
| Computing time on `ulhk_4` | 20.14 ms per scan ([2], Table 7, p. 16) | 20.54 ms per scan ([2], Table 7, p. 16) | both kept up with real time; time per scan was not measured |
| RViz | — | — | stable with software rendering; the WSL2 GPU driver stalled (error log, row 23) |
| Failures | — | — | no divergence in any final run. Early scan loss came from the ROS 2 middleware, not from the methods (row 18) |

## 4.5 Differences and threats to validity

- **Settings are not identical.** The two programs have different noise parameters. Point-LIO
  also needs a fixed `acc_norm` (0.0979 here), while FAST-LIO2 measures gravity by itself.
- **Point-LIO does not use its paper settings.** The paper uses a 0.25 m map resolution and a
  2000 m map (Sec. 5.1, p. 7). We used 0.5 m and 1000 m, the values of the ROS 2 port. Our
  FAST-LIO2 values (0.5 m, 1000 m, 1 of 4 points) match its paper (Sec. VI-A, p. 11).
- **Ground-truth time.** The ground truth seems to be stamped about 0.5 s late (error log,
  row 21). This changes the ATE more than the choice of method does.
- **Ground-truth frame.** The SPAN axes are turned 90 degrees from the IMU axes. We corrected
  this with `--yaw-offset -90`. The distance between the two sensors was not corrected.
- **No point times in the bag.** Both ports estimate them from the yaw angle (row 14).
- **Paper values are only a rough reference.** The sequence is the same, but neither paper
  states its trajectory alignment, and the hardware and software versions differ.
- **One sequence only.** The result cannot be generalized to other environments.

## 4.6 Discussion

**1. Which method is more accurate here, and is the difference meaningful?**
FAST-LIO2 is slightly better: 1.201 m against 1.293 m ATE (0.092 m, about 7%) and 0.993 m
against 1.009 m RPE. Three runs of each method gave 1.196 to 1.201 m for FAST-LIO2 and 1.226 to
1.322 m for Point-LIO, so the ATE order was the same each time. However, shifting the ground
truth by 0.5 s lowers both ATE values by more than 0.5 m, about six times the difference between
the methods, and it reverses the RPE order (0.700 m against 0.687 m). We therefore conclude that
the two methods perform **about equally well** on this sequence.

**2. Why are they so close?**
They share the same map structure, the same point-to-plane residual and the same sensor data.
Point-LIO is designed for fast motion and a saturated IMU, and neither occurs here. The car
drives at 6.1 m/s at most, turns at 0.47 rad/s at most, and is parked for 84 s. The advantage of
updating at each point's own time is also reduced, because the bag has no real point times.

**3. Why do our values differ from the papers?**
The papers report 2.57 m for FAST-LIO2 and 2.17 m for Point-LIO, so Point-LIO is better there.
We measured lower errors and the opposite order. Possible reasons are a different alignment or
ground-truth processing, the ROS 2 ports, and our coarser map for Point-LIO. We did not test
these reasons one by one, so our lower values do not show an improvement over the papers.

**4. Where does the error come from?**
A large part seems to be timing, not drift. At the 5.6 m/s where the FAST-LIO2 error peaks
(2.50 m), a 0.5 s offset alone moves the position by about 2.8 m. With the shifted ground truth
the ATE falls to 0.664 m and 0.712 m. FAST-LIO2 is better horizontally (1.106 m against 1.284 m)
and Point-LIO vertically (0.152 m against 0.469 m).

**5. Did a failure described in the papers occur?**
No. There was no divergence, IMU saturation or false map matching. Our real problems were in the
system around the methods: lost messages, clock steps, units and frames.

**6. Does the update method change the running time?**
We cannot say from our data, because we did not measure time per scan. Both methods processed
over 99.6% of the scans at normal speed. The Point-LIO paper also reports almost equal times on
this sequence (20.54 ms and 20.14 ms).
