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
    --bag "$BAG" --gt "$GT_TUM" --gt-format tum --align sim3 \
    --label pointlio_same_sequence
```

Evaluation is done by `scripts/eval_evo.py`; each run writes:
`<label>_ape.png`, `<label>_rpe.png`, `<label>_ape_stats.json`,
`<label>_rpe_stats.json`, `<label>_summary.json`, `summary.json`, `summary.csv`.

## 4.3 Quantitative comparison table (fill from measured results only)

| Metric | FAST-LIO2 [1] (our run) | Point-LIO [2] (our run) | Source file / note |
|---|---|---|---|
| Dataset / sequence | `[VERIFY]` | `[VERIFY]` | — |
| Playback rate | `[VERIFY]` | `[VERIFY]` | — |
| Trajectory duration / length | `[VERIFY]` | `[VERIFY]` | from bag info / evo |
| ATE RMSE (m) | `[VERIFY: measured]` | `[VERIFY: measured]` | `summary.csv` |
| ATE mean / median / std (m) | `[VERIFY: measured]` | `[VERIFY: measured]` | `summary.csv` |
| RPE RMSE (m, $\Delta$ = `[VERIFY]` m) | `[VERIFY: measured]` | `[VERIFY: measured]` | `summary.csv` |
| RPE mean / std (m) | `[VERIFY: measured]` | `[VERIFY: measured]` | `summary.csv` |
| Associated pose pairs (N) | `[VERIFY]` | `[VERIFY]` | evo stats |
| Alignment / scale correction | `[VERIFY]` | `[VERIFY]` | must match |
| End-to-end processing time / wall time | `[VERIFY: measured]` | `[VERIFY: measured]` | terminal timestamps |
| CPU/GPU load (if measured) | `[VERIFY]` | `[VERIFY]` | e.g., `pidstat`, `nvidia-smi` |
| Run success / failures | `[VERIFY]` | `[VERIFY]` | `docs/error_log.md` |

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
