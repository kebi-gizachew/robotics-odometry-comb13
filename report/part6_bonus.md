# Part 6 — Individual Bonus: Measured Extension

> This file contains only measured results. The raw outputs are in `results/part6_bonus/`.

## 6.1 Chosen extension

Main extension (configurable in `configs/part6_sweep.yaml`):
**run Point-LIO [2] on the same sequence used for Part 3 (FAST-LIO2 [1]) and
compare ATE/RPE under an identical evo protocol.** This tests whether the
scan-level vs. point-wise update difference changes accuracy on this
sequence.

A second experiment changes one parameter of FAST-LIO2: `filter_size_surf`, the voxel size used
to thin each scan, at 0.5 m (baseline), 0.3 m and 0.2 m.

`scripts/run_part6_bonus.sh` also supports a second sequence (`--mode second-sequence`). We did
not run one.

## 6.2 Procedure

```bash
# Main extension: Point-LIO on the same sequence as Part 3
bash scripts/run_part6_bonus.sh --mode same-sequence --method pointlio \
    --bag "$BAG" --gt "$GT_TUM" --gt-format tum --align se3

# Parameter sweep: FAST-LIO2 filter_size_surf
bash scripts/run_part6_bonus.sh --mode ablation --method fastlio2 \
    --bag "$BAG" --gt "$GT_TUM" --param filter_size_surf --values 0.5,0.3,0.2
```

Outputs go to `results/part6_bonus/<label>/` (gitignored bags, tracked
summaries/plots as appropriate). Every run records `run_manifest.txt`,
`config_used.yaml`, terminal logs, `odom_bag/`, and evo outputs when `--gt` is
supplied.

## 6.3 Controlled variables

- Same bag and same ground truth as the baseline `HK-Data20190117` / `HK-Data20190117_gt.tum`.
- Same evo settings: SE(3) alignment, RPE over 10 m, estimate interpolated at the ground-truth stamps.
- Same machine, ROS 2 distro, build type, playback rate.
- In ablation mode, only the selected parameter changes between runs
  (`config_used.yaml` per run preserves evidence).

## 6.4 Measured results

### Primary extension: Point-LIO on the same sequence

| Run | Method | ATE RMSE (m) | RPE RMSE (m, $\Delta$=10 m) | Pairs | Status |
|---|---|---|---|---|---|
| Part 3 baseline | FAST-LIO2 | 1.201 | 0.993 | 317 ATE / 50 RPE | Completed |
| Bonus extension | Point-LIO | 1.293 | 1.009 | 317 ATE / 50 RPE | Completed |

### Repeat runs (same settings)

| Method | ATE RMSE (m), run 1 / 2 / 3 | RPE RMSE (m), run 1 / 2 / 3 | Scans, run 1 / 2 / 3 |
|---|---|---|---|
| FAST-LIO2 | 1.201 / 1.196 / 1.196 | 0.993 / 0.960 / 0.961 | 3167 / 3168 / 3169 |
| Point-LIO | 1.293 / 1.226 / 1.322 | 1.009 / 1.063 / 1.008 | 3173 / 3146 / 3171 |

Run 1 was headless and is the main result. Run 2 is in `results/diagnostics/*_rviz_repeat`.
Run 3 is the 0.5 m sweep run (FAST-LIO2) and the run in the demo video (Point-LIO, `results/demo`).

### Parameter sweep: FAST-LIO2 `filter_size_surf`

| Method | Parameter | Value | ATE RMSE (m) | RPE RMSE (m) | Notes |
|---|---|---|---|---|---|
| FAST-LIO2 | `filter_size_surf` | 0.5 (baseline) | 1.196 | 0.961 | 3169 scans |
| FAST-LIO2 | `filter_size_surf` | 0.3 | 1.232 | 1.047 | 3163 scans |
| FAST-LIO2 | `filter_size_surf` | 0.2 | 1.239 | 1.048 | 3138 scans, first 4 s (parked) missing |

The 0.5 m row is a separate run made for the sweep, so it differs slightly from the Part 3
baseline (1.201 m), which uses the same settings.

## 6.5 Interpretation

- **Point-LIO against FAST-LIO2.** Point-LIO's ATE is 0.092 m higher (about 7%) and its RPE is
  0.016 m higher. The ATE order was the same in all three repeats, but the uncertainty of the
  ground-truth time is larger than this difference. The point-by-point update brought no
  measurable benefit in this slow urban drive.
- **Voxel size.** Smaller voxels did not help. From 0.5 m to 0.2 m the ATE rose from 1.196 m to
  1.239 m (about 4%) and the RPE from 0.961 m to 1.048 m (about 9%). The map resolution stayed
  at 0.5 m, so extra scan points may add little new information. This explanation was not tested.
- **Missing scans.** The 0.2 m run processed 3138 of 3178 scans. The missing scans are mostly the
  first 4 s, when the car is parked.
- **Failures.** No final run diverged. Earlier runs lost 27% of the scans because of a middleware
  limit. They were replaced after the fix (`docs/error_log.md`, row 18).
- **Limits.** One sequence, one run per voxel size and three runs per method. The results are a
  measured case, not a general ranking.
