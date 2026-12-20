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
   - FAST-LIO2: `filter_size_surf` over `[VERIFY: chosen values]`
   - Point-LIO: `point_filter_num` over `[VERIFY: chosen values]`

## 6.2 Procedure

```bash
# Default: Point-LIO on the same sequence as Part 3
bash scripts/run_part6_bonus.sh --mode same-sequence --method pointlio \
    --bag "$BAG" --gt "$GT_TUM" --gt-format tum --align sim3

# Optional single-parameter ablation (example: filter_size_surf)
bash scripts/run_part6_bonus.sh --mode ablation --method fastlio2 \
    --bag "$BAG" --gt "$GT_TUM" --param filter_size_surf --values 0.5,0.3,0.2
```

Outputs go to `results/part6_bonus/<label>/` (gitignored bags, tracked
summaries/plots as appropriate). Every run records `run_manifest.txt`,
`config_used.yaml`, terminal logs, `odom_bag/`, and evo outputs when `--gt` is
supplied.

## 6.3 Controlled variables

- Same bag and same ground truth as the baseline `[VERIFY: bag/GT filenames]`.
- Same evo settings (alignment, RPE delta, `t_max_diff`).
- Same machine, ROS 2 distro, build type, playback rate.
- In ablation mode, only the selected parameter changes between runs
  (`config_used.yaml` per run preserves evidence).

## 6.4 Measured results

### Primary extension: Point-LIO on the same sequence

| Run | Method | ATE RMSE (m) | RPE RMSE (m, $\Delta$=`[VERIFY]`) | Pairs | Status |
|---|---|---|---|---|---|
| Part 3 baseline | FAST-LIO2 | `[VERIFY: measured]` | `[VERIFY: measured]` | `[VERIFY]` | `[VERIFY: pending run]` |
| Bonus extension | Point-LIO | `[VERIFY: measured]` | `[VERIFY: measured]` | `[VERIFY]` | `[VERIFY: pending run]` |

### Optional ablation (if chosen)

| Method | Parameter | Value | ATE RMSE (m) | RPE RMSE (m) | Notes |
|---|---|---|---|---|---|
| `[VERIFY]` | `[VERIFY]` | `[VERIFY]` | `[VERIFY: measured]` | `[VERIFY: measured]` | `[VERIFY]` |

## 6.5 Interpretation (write only after results exist)

- Compare relative difference between methods on the same data. `[VERIFY]`
- Note failure/divergence runs honestly, referencing `docs/error_log.md`. `[VERIFY]`
- Acknowledgments/limitations: single sequence or single parameter limits
  generality. `[VERIFY]`
