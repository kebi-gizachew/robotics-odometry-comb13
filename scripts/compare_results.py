#!/usr/bin/env python3
"""Table and figure comparing all evaluated runs against the same ground truth.

Reads the summary.csv files written by eval_evo.py (no metric is recomputed) and draws
results/comparison.png. Usage: python3 scripts/compare_results.py --ref gt.tum
"""
import argparse
import csv
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message="Unable to import Axes3D")  # 3D is not used
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RUNS = [  # name, method, run directory
    ("FAST-LIO2 (Part 3)", "fastlio2", "results/part3/fastlio2_part3"),
    ("Point-LIO (Part 6)", "pointlio", "results/part6_bonus/pointlio_same_sequence"),
    ("FAST-LIO2 surf 0.5 m", "fastlio2", "results/part6_bonus/fastlio2_filter_size_surf_0.5"),
    ("FAST-LIO2 surf 0.3 m", "fastlio2", "results/part6_bonus/fastlio2_filter_size_surf_0.3"),
    ("FAST-LIO2 surf 0.2 m", "fastlio2", "results/part6_bonus/fastlio2_filter_size_surf_0.2"),
]
COLOR = {"fastlio2": "#257de0", "pointlio": "#f47230"}
INK, MUTED = "#191919", "#666666"


def aligned(est, ref):
    """Estimate (sampled at ground-truth stamps) after SE(3) alignment, and ground truth."""
    e, g = np.loadtxt(est), np.loadtxt(ref)
    ok = np.isin(np.round(g[:, 0], 3), np.round(e[:, 0], 3))
    p, q = e[:, 1:4], g[ok, 1:4]
    a, b = p - p.mean(0), q - q.mean(0)
    u, _, v = np.linalg.svd(b.T @ a)
    return a @ (u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v).T + q.mean(0), g[:, 1:4]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ref", required=True)
    p.add_argument("--out", default=str(ROOT / "results/comparison.png"))
    a = p.parse_args()

    rows = []
    for name, method, d in RUNS:
        f = ROOT / d / "summary.csv"
        if not f.exists():
            print(f"(skipped, not run: {name})")
            continue
        m = {r["metric"]: r for r in csv.DictReader(f.open())}
        rows.append((name, method, ROOT / d, m, sum(1 for _ in (ROOT / d / "est.tum").open())))

    print("\nHK-Data20190117 (ulhk_4), SE(3) alignment, RPE over 10 m, all values in metres\n")
    print(f"{'run':<22}{'scans':>7}{'ATE rmse':>10}{'mean':>8}{'max':>8}{'RPE rmse':>10}{'mean':>8}{'max':>8}")
    print("-" * 81)
    for name, _, _, m, n in rows:
        print(f"{name:<22}{n:>7}" + "".join(
            f"{float(m[k][s]):>{w}.3f}" for k, s, w in
            (("ape", "rmse", 10), ("ape", "mean", 8), ("ape", "max", 8),
             ("rpe", "rmse", 10), ("rpe", "mean", 8), ("rpe", "max", 8))))

    plt.rcParams.update({"font.size": 13, "text.color": INK, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": "#cccccc"})
    fig, (t, b, c) = plt.subplots(1, 3, figsize=(19.2, 10.36), dpi=100,
                                  gridspec_kw={"width_ratios": [1.75, 1, 1]})
    for name, method, d, _, _ in rows[:2]:
        est, gt = aligned(next(d.glob("*_est_at_gt.tum")), a.ref)
        if method == "fastlio2":
            t.plot(gt[:, 0], gt[:, 1], color=INK, lw=2, ls=(0, (4, 3)), label="Ground truth", zorder=3)
        t.plot(est[:, 0], est[:, 1], color=COLOR[method], lw=2, label=name.split(" (")[0])
    t.set(aspect="equal", xlabel="East (m)", ylabel="North (m)")
    t.set_title("Trajectories after SE(3) alignment", loc="left", fontsize=16, pad=14)
    t.legend(frameon=False, loc="center", fontsize=14)
    t.grid(color="#eeeeee", lw=1)
    t.set_axisbelow(True)
    y = np.arange(len(rows))[::-1]
    for ax, k, title in ((b, "ape", "ATE RMSE (m)"), (c, "rpe", "RPE RMSE over 10 m (m)")):
        v = [float(r[3][k]["rmse"]) for r in rows]
        ax.barh(y, v, height=0.35, color=[COLOR[r[1]] for r in rows])
        for yi, x in zip(y, v):
            ax.text(x + 0.02 * max(v), yi, f"{x:.2f}", va="center", color=INK)
        ax.set_xlim(0, max(v) * 1.18)
        ax.set_yticks(y, [r[0].replace(" (", "\n(").replace(" surf", "\nsurf") for r in rows] if ax is b else [""] * len(y))
        ax.tick_params(length=0)
        ax.set_xticks([])
        ax.set_title(title, loc="left", fontsize=16, pad=14)
        ax.spines["bottom"].set_visible(False)
    for ax in (t, b, c):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(pad=2.5, w_pad=2)
    fig.savefig(a.out)
    print(f"\nfigure: {Path(a.out).resolve().relative_to(ROOT)}")


if __name__ == "__main__":
    main()
