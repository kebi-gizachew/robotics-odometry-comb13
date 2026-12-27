#!/usr/bin/env python3
"""Run a command in an xterm and record that terminal together with the RViz window.

Only those windows are captured (RViz left, terminal right), at real-time speed and
1920x1036, so that the demo editor can add a 44 px caption bar. --no-rviz records only
the terminal.
Run with -s so that Ubuntu's OpenCV finds the NumPy it was built for:

  python3 -s scripts/record_rviz.py --out docs/media/raw/fastlio2_rviz.mp4 -- \\
      scripts/run_part3_fastlio2.sh --bag ~/bags/raw/HK-Data20190117 --rviz true \\
      --out results/diagnostics --label fastlio2_recording
"""
import argparse
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QApplication

SIZE, SPLIT, FPS, TITLE = (1920, 1036), 1280, 10, "LIO run"


def frame_window(pattern):
    """Outermost window (with its title bar) of the client whose title matches."""
    def info(*a):
        return subprocess.run(["xwininfo", *a], capture_output=True, text=True).stdout
    m = re.search(r"^\s*(0x[0-9a-f]+) \"" + pattern + r"\"", info("-root", "-tree"), re.M)
    if not m:
        return None
    wid = m[1]
    while True:
        p = re.search(r"Parent window id: (0x[0-9a-f]+)(.*)", info("-id", wid, "-children"))
        if not p or "root window" in p[2] or p[1] == "0x0":
            return int(wid, 16)
        wid = p[1]


def grab(screen, wid):
    im = screen.grabWindow(wid).toImage().convertToFormat(QImage.Format_RGB32)
    if im.isNull():
        return None
    b = im.bits()
    b.setsize(im.byteCount())
    a = np.frombuffer(b, np.uint8).reshape(im.height(), im.width(), 4)[:, :, :3]
    return a.copy()


def crop(img):
    """Cut the shadow that WSLg draws around a window: keep the rows/columns of the frame."""
    h, w = img.shape[:2]
    return img[31:h - 41, 37:w - 37]


def fit(img, w, h):
    """Scale down only if needed, keep the aspect ratio, pad with black."""
    k = min(w / img.shape[1], h / img.shape[0], 1.0)
    if k < 1:
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    out = np.zeros((h, w, 3), np.uint8)
    out[:img.shape[0], :img.shape[1]] = img[:h, :w]
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--no-rviz", action="store_true")
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    cmd = shlex.join([c for c in a.command if c != "--"])
    if not cmd:
        p.error("no command given")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    app = QApplication(["record", "-platform", "xcb"])
    screen = app.primaryScreen()
    shell = f"echo {shlex.quote('$ ' + cmd)}; {cmd}; echo; echo \"exit code $?\"; sleep 8"
    geom, font = ("150x40", "14") if a.no_rviz else ("69x54", "11")
    term = subprocess.Popen(["xterm", "-T", TITLE, "-fa", "DejaVu Sans Mono", "-fs", font, "-bg", "#101216",
                             "-fg", "#e8e8e8", "-geometry", geom, "-e", "bash", "-c", shell])
    want = ("term",) if a.no_rviz else ("rviz", "term")
    writer, last, ids = None, {}, dict.fromkeys(want)
    start, n, looked = time.monotonic(), 0, -9.0
    while term.poll() is None:
        now = time.monotonic()
        if now - looked > 2:
            ids = {k: frame_window(r"[^\"]*- RViz" if k == "rviz" else TITLE) for k in want}
            looked = now
        for k, wid in ids.items():
            img = grab(screen, wid) if wid else None
            if img is not None and img.shape[0] > 150 and img.any():
                w = SIZE[0] if a.no_rviz else SPLIT if k == "rviz" else SIZE[0] - SPLIT
                last[k] = fit(crop(img), w, SIZE[1])
        if writer is None:
            if "term" not in last:
                time.sleep(0.1)
                start = time.monotonic()
                continue
            writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"avc1"), FPS, SIZE)
            if not writer.isOpened():
                sys.exit("ERROR: no H.264 encoder")
        canvas = np.zeros((SIZE[1], SIZE[0], 3), np.uint8)
        if a.no_rviz:
            canvas[:] = last["term"]
        else:
            canvas[:, SPLIT:] = last["term"]
            if "rviz" in last:
                canvas[:, :SPLIT] = last["rviz"]
        due = int((time.monotonic() - start) * FPS) + 1
        while n < due:              # repeat frames when capture is slow: keeps real time
            writer.write(canvas)
            n += 1
        time.sleep(max(0, start + n / FPS - time.monotonic()))
    if writer is None:
        sys.exit("ERROR: the terminal window never appeared")
    writer.release()
    print(f"{out}: {n / FPS:.0f} s, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
