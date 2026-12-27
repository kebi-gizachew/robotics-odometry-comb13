# Part 6 — Individual Bonus: Measured Extension (Draft)

> **Rule:** Appendix B of the report and this file may contain **only measured
> results** from actual runs. Until a run completes on the target machine, cells
> stay `[VERIFY]`. No expected or fabricated numbers.

## 6.1 Chosen extension

Default extension (configurable in `configs/part6_sweep.yaml`):
**run Point-LIO [2] on the same sequence used for Part 3 (FAST-LIO2 [1]) and
compare ATE/RPE under an identical evo protocol.** This tests whether the
scan-level vs. point-wise update difference changes accuracy on the course
dataset.

Supported alternatives via `scripts/run_part6_bonus.sh`:

1. `--mode second-sequence` — run the chosen method on a second sequence.
2. `--mode ablation` — single-parameter sweep (`--method`, `--param`, `--values`)
   with all other variables controlled. Example candidates:
   - FAST-LIO2: `filter_size_surf` over 0.5, 0.3, 0.2 m (done)
   - Point-LIO: `point_filter_num` over `[VERIFY: chosen values]`

## 6.2 Procedure

```bash
# Default: Point-LIO on the same sequence as Part 3
bash scripts/run_part6_bonus.sh --mode same-sequence --method pointlio \
    --bag "$BAG" --gt "$GT_TUM" --gt-format tum --align se3

# Optional single-parameter ablation (example: filter_size_surf)
bash scripts/run_part6_bonus.sh --mode ablation --method fastlio2 \
    --bag "$BAG" --gt "$GT_TUM" --param filter_size_surf --values 0.5,0.3,0.2
```

Outputs go to `results/part6_bonus/<label>/` (gitignored bags, tracked
summaries/plots as appropriate). Every run records `run_manifest.txt`,
`config_used.yaml`, terminal logs, `odom_bag/`, and evo outputs when `--gt` is
supplied.

## 6.3 Controlled variables

- Same bag and same ground truth as the baseline `HK-Data20190117` / `HK-Data20190117_gt.tum`.
- Same evo settings (alignment, RPE delta, `t_max_diff`).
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

### Optional ablation (completed)

| Method | Parameter | Value | ATE RMSE (m) | RPE RMSE (m) | Notes |
|---|---|---|---|---|---|
| FAST-LIO2 | `filter_size_surf` | 0.5 (baseline) | 1.196 | 0.961 | 3169 scans |
| FAST-LIO2 | `filter_size_surf` | 0.3 | 1.232 | 1.047 | 3163 scans |
| FAST-LIO2 | `filter_size_surf` | 0.2 | 1.239 | 1.048 | 3138 scans, first 4 s (parked) missing |

## 6.5 Interpretation (write only after results exist)

- Compare relative difference between methods on the same data. `[VERIFY]`
- Note failure/divergence runs honestly, referencing `docs/error_log.md`. `[VERIFY]`
- Acknowledgments/limitations: single sequence or single parameter limits
  generality. `[VERIFY]`
