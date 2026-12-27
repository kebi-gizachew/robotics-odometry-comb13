# Part 4 — FAST-LIO2 vs. Point-LIO Comparison Scaffold

> Status: **scaffold only.** Every cell marked `[VERIFY]` must be filled from
> actual runs on the target machine and actual `results/` files. Do not invent
> ATE/RPE values, runtimes, or hardware specifications.

## 4.1 Goal and controlled protocol

Compare FAST-LIO2 [1] and Point-LIO [2] under identical conditions:

- **Same dataset/bag** (`[VERIFY: bag name/path]`) and same ground truth
  (`[VERIFY: GT source/format]`).
- **Same ROS 2 distro / build flags / machine** (`[VERIFY]`).
- **Same evo protocol**: `trans_part`, same alignment (`[VERIFY: sim3/se3/None]`),
  same RPE delta (`[VERIFY: 1.0 m]`), same `t_max_diff`.
- **Dataset-matched configs**: both YAML overrides checked for LiDAR type,
  scan line, topics, timestamp unit, IMU rate, `acc_norm`, extrinsics,
  gravity convention. Any unavoidable difference must be listed in §4.5.
- **Same playback rate** (`--rate 1.0` unless justified `[VERIFY]`).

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

## 4.3 Quantitative comparison table (fill from measured results only)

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

## 4.4 Qualitative comparison matrix (paper claims vs. observations)

| Criterion | Paper claim FAST-LIO2 [1] | Paper claim Point-LIO [2] | Our observation on run |
|---|---|---|---|
| Update granularity | scan-level iterated EKF `[VERIFY p.]` | point-by-point updates `[VERIFY p.]` | `[VERIFY: verify from logs/behavior]` |
| Map representation | ikd-Tree incremental map `[VERIFY p.]` | map maintenance `[VERIFY p.]` | `[VERIFY]` |
| Robustness to aggressive motion | `[VERIFY p.]` | `[VERIFY p.]` | `[VERIFY: qualitative]` |
| Computational profile | `[VERIFY p.]` | `[VERIFY p.]` | `[VERIFY]` |
| RViz/cloud stability observed | — | — | `[VERIFY]` |
| Failure modes observed | — | — | `[VERIFY: link error_log.md entries]` |

## 4.5 Differences and threats to validity

- Parameter sets are **not** algorithmically identical (different YAML keys and
  defaults); list every difference here after confirming both override files.
- Ground-truth frame (LiDAR vs. IMU body frame) may require extrinsic handling
  `[VERIFY]`; record whether any transform was applied.
- Alignment choice (`sim3` vs. `se3`) changes ATE; state it and keep identical
  across both methods.
- Playback rate, CPU contention, GPU usage, and ROS middleware settings can
  affect runtime and real-time behaviour; record machine load `[VERIFY]`.
- Reported paper numbers are from different datasets/hardware and are **not**
  directly comparable to our measured values; compare only our two runs
  quantitatively. Paper values must be cited with confirmed page/table refs
  (`[VERIFY]`).

## 4.6 Discussion prompts (answer after measurement)

1. Which method yields lower ATE/RPE on our sequence, and is the difference
   larger than alignment/timestamp-association sensitivity? `[VERIFY]`
2. Does any observed failure match the papers' stated failure modes? `[VERIFY]`
3. Are runtime differences consistent with the update granularity difference?
   Support with measured wall time `[VERIFY]`.
