#!/usr/bin/env python3
"""Extract SPAN-CPT ground truth from an UrbanLoco Hong Kong ROS 2 bag to TUM.

Reads /novatel_data/inspvax (novatel_oem7_msgs/INSPVAX, 1 Hz) without needing
the novatel ROS package. Position: WGS84 -> local ENU at the first fix.
Orientation: NovAtel roll/pitch/azimuth (body x right, y forward, z up) -> ENU.
Stamps are header.stamp, i.e. the same ROS clock as the lidar and IMU.

Usage: python3 scripts/extract_gt.py --bag <bag dir or .db3> --out gt.tum [--yaw-offset DEG]
"""
import argparse
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from rosbags.typesys import Stores, get_types_from_msg, get_typestore

DEFS = {
    "novatel_oem7_msgs/msg/Oem7Header": """string message_name
uint16 message_id
uint8 message_type
uint32 sequence_number
uint8 time_status
uint16 gps_week_number
uint32 gps_week_milliseconds
uint32 receiver_status
float32 idle_time""",
    "novatel_oem7_msgs/msg/InertialSolutionStatus": "uint32 status",
    "novatel_oem7_msgs/msg/PositionOrVelocityType": "uint32 type",
    "novatel_oem7_msgs/msg/INSExtendedSolutionStatus": "uint32 status",
    "novatel_oem7_msgs/msg/INSPVAX": """std_msgs/Header header
Oem7Header nov_header
InertialSolutionStatus ins_status
PositionOrVelocityType pos_type
float64 latitude
float64 longitude
float64 height
float32 undulation
float64 north_velocity
float64 east_velocity
float64 up_velocity
float64 roll
float64 pitch
float64 azimuth
float32 latitude_stdev
float32 longitude_stdev
float32 height_stdev
float32 north_velocity_stdev
float32 east_velocity_stdev
float32 up_velocity_stdev
float32 roll_stdev
float32 pitch_stdev
float32 azimuth_stdev
INSExtendedSolutionStatus ext_sol_status
uint16 time_since_update""",
}
TOPIC = "/novatel_data/inspvax"
A, E2 = 6378137.0, 6.69437999014e-3  # WGS84


def ecef(lat, lon, h):
    n = A / np.sqrt(1 - E2 * np.sin(lat) ** 2)
    return np.array([(n + h) * np.cos(lat) * np.cos(lon),
                     (n + h) * np.cos(lat) * np.sin(lon),
                     (n * (1 - E2) + h) * np.sin(lat)])


def rot(axis, a):
    c, s = np.cos(a), np.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]],
                     "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def quat(r):
    """Rotation matrix -> x, y, z, w (largest eigenvector of Bar-Itzhack's K)."""
    k = np.array([
        [r[0, 0] - r[1, 1] - r[2, 2], r[1, 0] + r[0, 1], r[2, 0] + r[0, 2], r[2, 1] - r[1, 2]],
        [r[1, 0] + r[0, 1], r[1, 1] - r[0, 0] - r[2, 2], r[2, 1] + r[1, 2], r[0, 2] - r[2, 0]],
        [r[2, 0] + r[0, 2], r[2, 1] + r[1, 2], r[2, 2] - r[0, 0] - r[1, 1], r[1, 0] - r[0, 1]],
        [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], np.trace(r)]]) / 3
    return np.linalg.eigh(k)[1][:, 3]


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bag", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--yaw-offset", type=float, default=0.0,
                   help="Rotate the SPAN body frame about its z axis by this many degrees "
                        "to reach the IMU frame (only affects orientation).")
    a = p.parse_args()
    bag = Path(a.bag).expanduser()
    files = sorted(bag.glob("*.db3")) if bag.is_dir() else [bag]
    if not files:
        sys.exit(f"ERROR: no .db3 in {bag}")

    ts = get_typestore(Stores.ROS2_HUMBLE)
    types = {}
    for name, text in DEFS.items():
        types.update(get_types_from_msg(text, name))
    ts.register(types)

    msgs = []
    for f in files:
        db = sqlite3.connect(f"file:{f}?mode=ro", uri=True)
        msgs += [ts.deserialize_cdr(d, "novatel_oem7_msgs/msg/INSPVAX") for (d,) in db.execute(
            "select data from messages where topic_id=(select id from topics where name=?) "
            "order by timestamp", (TOPIC,))]
    if not msgs:
        sys.exit(f"ERROR: no {TOPIC} messages in {bag}")

    lat0, lon0 = np.radians(msgs[0].latitude), np.radians(msgs[0].longitude)
    origin = ecef(lat0, lon0, msgs[0].height)
    sl, cl, so, co = np.sin(lat0), np.cos(lat0), np.sin(lon0), np.cos(lon0)
    enu = np.array([[-so, co, 0], [-sl * co, -sl * so, cl], [cl * co, cl * so, sl]])

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pos, last = [], -np.inf
    with out.open("w", newline="\n") as fh:
        for m in msgs:
            t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
            if t <= last:
                continue
            last = t
            x = enu @ (ecef(np.radians(m.latitude), np.radians(m.longitude), m.height) - origin)
            r = (rot("z", -np.radians(m.azimuth)) @ rot("x", np.radians(m.pitch))
                 @ rot("y", np.radians(m.roll)) @ rot("z", np.radians(a.yaw_offset)))
            pos.append(x)
            fh.write(f"{t:.9f} " + " ".join(f"{v:.9f}" for v in (*x, *quat(r))) + "\n")

    pos = np.array(pos)
    length = np.linalg.norm(np.diff(pos, axis=0), axis=1).sum()
    std = np.array([[m.latitude_stdev, m.longitude_stdev, m.height_stdev] for m in msgs])
    print(f"poses={len(pos)} path_length={length:.1f} m -> {out}")
    print(f"ins_status={dict(Counter(int(m.ins_status.status) for m in msgs))} (3 = solution good)")
    print(f"pos_type={dict(Counter(int(m.pos_type.type) for m in msgs))} "
          "(56 = INS_RTKFIXED, 55 = INS_RTKFLOAT, 54 = INS_PSRDIFF, 53 = INS_PSRSP)")
    print(f"reported 1-sigma lat/lon/height [m]: median={np.median(std, 0).round(3)} max={std.max(0).round(3)}")


if __name__ == "__main__":
    main()
