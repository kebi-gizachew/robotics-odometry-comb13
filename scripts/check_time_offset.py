#!/usr/bin/env python3
"""How much does a clock offset between ground truth and estimate change the ATE?

For each offset dt the estimate is sampled at (ground-truth stamp + dt), SE(3)-aligned
and compared. Also finds the dt that best matches the two speed profiles, which does
not depend on the alignment. This is a sensitivity check, not the headline metric.

Usage: python3 scripts/check_time_offset.py --ref gt.tum --est est.tum [est2.tum ...]
"""
import argparse

import numpy as np


def sample(e, t):
    return np.column_stack([np.interp(t, e[:, 0], e[:, k]) for k in (1, 2, 3)])


def ate(g, e, dt):
    t = g[:, 0] + dt
    ok = (t > e[0, 0]) & (t < e[-1, 0])
    p, q = sample(e, t[ok]), g[ok, 1:4]
    a, b = p - p.mean(0), q - q.mean(0)
    u, _, v = np.linalg.svd(b.T @ a)
    r = b - a @ (u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v).T
    return [np.sqrt((x ** 2).sum(1).mean()) for x in (r, r[:, :2], r[:, 2:])]


def speed_mismatch(g, e, dt):
    # Drop the ends, where a shifted stamp can leave the estimate's time range.
    se = np.linalg.norm(np.diff(sample(e, g[:, 0] + dt), axis=0), axis=1)[3:-3]
    sg = np.linalg.norm(np.diff(g[:, 1:4], axis=0), axis=1)[3:-3]
    return np.sqrt(np.mean((se - sg) ** 2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ref", required=True)
    p.add_argument("--est", required=True, nargs="+")
    a = p.parse_args()
    g = np.loadtxt(a.ref)
    grid = np.round(np.arange(-1.5, 1.501, 0.05), 2)
    for f in a.est:
        e = np.loadtxt(f)
        print(f"\n{f}\n  dt[s]  ATE RMSE 3D / horizontal / vertical [m]")
        for dt in (-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5):
            print("  {:5.2f}  {:.3f} / {:.3f} / {:.3f}".format(dt, *ate(g, e, dt)))
        best = min(grid, key=lambda d: ate(g, e, d)[0])
        sp = min(grid, key=lambda d: speed_mismatch(g, e, d))
        print(f"  lowest ATE {ate(g, e, best)[0]:.3f} m at dt={best:.2f} s; "
              f"speed profiles match best at dt={sp:.2f} s")


if __name__ == "__main__":
    main()
