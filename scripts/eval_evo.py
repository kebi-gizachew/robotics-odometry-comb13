#!/usr/bin/env python3
"""Run evo_ape and evo_rpe against ground truth and save plots + JSON/CSV summaries.

Requires the `evo` CLI tools (`evo_ape`, `evo_rpe`) on PATH:
    pip install evo --upgrade --no-binary evo

Examples:
    # Extract nav_msgs/Odometry from a rosbag2 recording to TUM (needs ROS 2 sourced)
    python3 scripts/eval_evo.py --extract-bag results/part3/run/odom_bag \
        --bag-topic /Odometry --extract-out results/part3/run/est.tum

    # Evaluate ATE and RPE
    python3 scripts/eval_evo.py --est results/part3/run/est.tum \
        --ref /path/to/groundtruth.tum --format tum \
        --out-dir results/part3/run --label fastlio2 --align sim3

Outputs in --out-dir:
    <label>_ape.png, <label>_rpe.png        (trajectory / error plots from evo)
    <label>_ape_stats.json, <label>_rpe_stats.json  (raw evo stats)
    <label>_summary.json                    (both metrics for this run)
    summary.json, summary.csv               (merged across runs in this out-dir)
    <label>_ape_evo.log, <label>_rpe_evo.log
Nothing is fabricated: if evo fails, the script exits non-zero and keeps logs.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ALIGN_FLAGS = {
    "none": [],
    "se3": ["--align"],
    "sim3": ["--align", "--correct_scale"],
}
STAT_KEYS = ["rmse", "mean", "median", "std", "min", "max", "sse", "npairs"]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Evaluate trajectory with evo ATE/RPE and write summaries.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--est", help="Estimated trajectory file (e.g. TUM).")
    p.add_argument("--ref", help="Reference/ground-truth trajectory file.")
    p.add_argument("--out-dir", default="results/part3", help="Directory for outputs.")
    p.add_argument("--label", default="run", help="Run label used in filenames.")
    p.add_argument("--format", default="tum",
                   choices=["tum", "kitti", "euroc", "bag"],
                   help="Trajectory format passed to evo.")
    p.add_argument("--align", default="sim3", choices=["none", "se3", "sim3"],
                   help="Alignment passed to evo: none | se3 (--align) | sim3 (--align --correct_scale).")
    p.add_argument("--rpe-delta", type=float, default=1.0,
                   help="RPE delta.")
    p.add_argument("--rpe-delta-unit", default="m",
                   choices=["m", "s", "deg", "rad", "f"],
                   help="RPE delta unit.")
    p.add_argument("--t-max-diff", type=float, default=0.01,
                   help="Max timestamp difference for association (seconds).")
    p.add_argument("--no-plots", action="store_true", help="Do not save trajectory/error plots.")
    p.add_argument("--keep-zips", action="store_true",
                   help="Keep evo --save_results .zip files.")
    p.add_argument("--timeout", type=int, default=600,
                   help="Timeout per evo command in seconds.")
    p.add_argument("--extract-bag", metavar="BAG",
                   help="Mode: extract nav_msgs/Odometry from rosbag2 BAG to TUM and exit.")
    p.add_argument("--bag-topic", default="",
                   help="Odometry topic for --extract-bag (auto-detect if empty).")
    p.add_argument("--extract-out", default="",
                   help="Output TUM path for --extract-bag.")
    return p.parse_args()


def log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# rosbag2 -> TUM extraction
# ---------------------------------------------------------------------------
def _detect_storage_id(bag: str) -> str:
    p = Path(bag)
    if p.is_file():
        if p.suffix == ".mcap":
            return "mcap"
        return "sqlite3"
    if p.is_dir():
        if any(p.glob("*.mcap")):
            return "mcap"
        return "sqlite3"
    return "sqlite3"


def extract_bag_to_tum(bag: str, topic: str, out_path: str) -> int:
    try:
        import rosbag2_py
        from rclpy.serialization import deserialize_message
        from nav_msgs.msg import Odometry
    except Exception as exc:  # pragma: no cover - depends on ROS env
        sys.stderr.write(
            "ERROR: ROS 2 Python packages (rosbag2_py, rclpy, nav_msgs) are required "
            f"for --extract-bag: {exc}\n"
            "Run this on the ROS 2 host after: source /opt/ros/<distro>/setup.bash\n"
        )
        return 2

    if not os.path.exists(bag):
        sys.stderr.write(f"ERROR: bag not found: {bag}\n")
        return 1
    if not out_path:
        sys.stderr.write("ERROR: --extract-out is required with --extract-bag\n")
        return 1

    storage_id = _detect_storage_id(bag)
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=bag, storage_id=storage_id),
        rosbag2_py.ConverterOptions(
            input_serialization_format="cdr",
            output_serialization_format="cdr",
        ),
    )

    topics = reader.get_all_topics_and_types()
    if not topic:
        for t in topics:
            if t.type == "nav_msgs/msg/Odometry":
                topic = t.name
                break
    if not topic:
        names = ", ".join(f"{t.name} [{t.type}]" for t in topics)
        sys.stderr.write(f"ERROR: no nav_msgs/msg/Odometry topic found. Topics: {names}\n")
        return 1

    available = {t.name: t.type for t in topics}
    if topic not in available:
        sys.stderr.write(
            f"ERROR: topic '{topic}' not in bag. Available: "
            + ", ".join(f"{n} [{ty}]" for n, ty in available.items()) + "\n"
        )
        return 1

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out_p.open("w", encoding="utf-8", newline="\n") as fh:
        while reader.has_next():
            tname, data, _ts = reader.read_next()
            if tname != topic:
                continue
            msg = deserialize_message(data, Odometry)
            stamp = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
            pos = msg.pose.pose.position
            q = msg.pose.pose.orientation
            fh.write(
                f"{stamp:.9f} {pos.x:.9f} {pos.y:.9f} {pos.z:.9f} "
                f"{q.x:.9f} {q.y:.9f} {q.z:.9f} {q.w:.9f}\n"
            )
            count += 1
    if count == 0:
        sys.stderr.write(f"ERROR: no messages on topic '{topic}' extracted from {bag}\n")
        return 1
    log(f"[extract] wrote {count} poses from '{topic}' -> {out_p}")
    return 0


# ---------------------------------------------------------------------------
# evo helpers
# ---------------------------------------------------------------------------
def find_stats(node):
    """Find the dict containing evo statistics inside parsed results JSON."""
    if isinstance(node, dict):
        if "rmse" in node:
            return node
        for v in node.values():
            found = find_stats(v)
            if found is not None:
                return found
    elif isinstance(node, list):
        for v in node:
            found = find_stats(v)
            if found is not None:
                return found
    return None


def parse_result_zip(zip_path: Path):
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = [n for n in zf.namelist() if n.endswith("stats.json")]
        if not names:
            names = [n for n in zf.namelist() if n.endswith(".json")]
        if not names:
            raise RuntimeError(f"no stats JSON inside {zip_path}: {zf.namelist()}")
        stats = None
        for name in names:
            data = json.loads(zf.read(name).decode("utf-8"))
            stats = find_stats(data)
            if stats is not None:
                break
        if stats is None:
            raise RuntimeError(f"could not locate rmse stats in {zip_path}")
        return stats


def run_evo(metric: str, args: argparse.Namespace, out_dir: Path) -> dict:
    exe = shutil.which(f"evo_{metric}")
    if not exe:
        sys.stderr.write(
            f"ERROR: evo_{metric} not found on PATH.\n"
            "Install evo: python3 -m pip install evo --upgrade --no-binary evo\n"
        )
        raise SystemExit(2)

    ref = str(Path(args.ref).resolve())
    est = str(Path(args.est).resolve())
    stats_zip = out_dir / f"{args.label}_{metric}_results.zip"
    plot_path = out_dir / f"{args.label}_{metric}.png"
    evo_log = out_dir / f"{args.label}_{metric}_evo.log"

    cmd = [exe, args.format, ref, est, "-r", "trans_part"]
    if metric == "ape":
        pass
    else:
        cmd += ["--delta", str(args.rpe_delta), "--delta_unit", args.rpe_delta_unit]
    cmd += ALIGN_FLAGS[args.align]
    cmd += ["--t_max_diff", str(args.t_max_diff)]
    cmd += ["--save_results", str(stats_zip)]
    if not args.no_plots:
        cmd += ["--save_plot", str(plot_path)]

    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")

    log(f"[evo] {' '.join(cmd)}")
    try:
        proc = subprocess.run(
            cmd, env=env, capture_output=True, text=True, timeout=args.timeout
        )
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"ERROR: evo_{metric} timed out after {args.timeout}s\n")
        raise SystemExit(1)

    evo_log.write_text(
        "$ " + " ".join(cmd) + "\n\n--- STDOUT ---\n" + proc.stdout
        + "\n--- STDERR ---\n" + proc.stderr + f"\n--- EXIT ---\n{proc.returncode}\n",
        encoding="utf-8",
    )
    if proc.returncode != 0:
        sys.stderr.write(
            f"ERROR: evo_{metric} failed (exit {proc.returncode}). Log: {evo_log}\n"
        )
        sys.stderr.write(proc.stderr[-2000:] + "\n")
        raise SystemExit(proc.returncode)

    if not stats_zip.exists():
        sys.stderr.write(f"ERROR: expected evo results zip missing: {stats_zip}\n")
        raise SystemExit(1)

    stats = parse_result_zip(stats_zip)
    (out_dir / f"{args.label}_{metric}_stats.json").write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf-8"
    )
    if not args.keep_zips:
        stats_zip.unlink(missing_ok=True)
    return stats


def merge_summary(out_dir: Path, rows: list[dict]) -> None:
    summary_json = out_dir / "summary.json"
    existing: list[dict] = []
    if summary_json.exists():
        try:
            loaded = json.loads(summary_json.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                existing = loaded
            elif isinstance(loaded, dict) and isinstance(loaded.get("runs"), list):
                existing = loaded["runs"]
        except Exception:
            existing = []

    def key(r: dict):
        return (r.get("label"), r.get("metric"))

    merged = [r for r in existing if key(r) not in {key(n) for n in rows}]
    merged.extend(rows)
    merged.sort(key=key)
    summary_json.write_text(
        json.dumps({"runs": merged}, indent=2) + "\n", encoding="utf-8"
    )

    columns = [
        "label", "metric", "rmse", "mean", "median", "std", "min", "max",
        "sse", "npairs", "align", "format", "rpe_delta", "rpe_delta_unit",
    ]
    summary_csv = out_dir / "summary.csv"
    with summary_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in merged:
            writer.writerow({c: row.get(c, "") for c in columns})


def main() -> int:
    args = parse_args()

    if args.extract_bag:
        return extract_bag_to_tum(args.extract_bag, args.bag_topic, args.extract_out)

    if not args.est or not args.ref:
        sys.stderr.write("ERROR: --est and --ref are required (or use --extract-bag).\n")
        return 2
    for label, path in (("est", args.est), ("ref", args.ref)):
        if not Path(path).is_file():
            sys.stderr.write(f"ERROR: --{label} file not found: {path}\n")
            return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for metric in ("ape", "rpe"):
        stats = run_evo(metric, args, out_dir)
        row = {
            "label": args.label,
            "metric": metric,
            "align": args.align,
            "format": args.format,
            "rpe_delta": args.rpe_delta if metric == "rpe" else "",
            "rpe_delta_unit": args.rpe_delta_unit if metric == "rpe" else "",
        }
        for k in STAT_KEYS:
            row[k] = stats.get(k, "")
        rows.append(row)

    (out_dir / f"{args.label}_summary.json").write_text(
        json.dumps({"label": args.label, "metrics": rows}, indent=2) + "\n",
        encoding="utf-8",
    )
    merge_summary(out_dir, rows)

    log("")
    log(f"=== evo summary: {args.label} ({args.format}, align={args.align}) ===")
    for row in rows:
        log(
            f"  {row['metric'].upper():3s}  rmse={row['rmse']}  mean={row['mean']}  "
            f"std={row['std']}  min={row['min']}  max={row['max']}  npairs={row['npairs']}"
        )
    if not args.no_plots:
        log(f"  plots: {out_dir}/{args.label}_ape.png, {out_dir}/{args.label}_rpe.png")
    log(f"  JSON : {out_dir}/{args.label}_summary.json")
    log(f"  CSV  : {out_dir}/summary.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
