#!/usr/bin/env python3
"""Cut the recorded sessions into one captioned demo video (1920x1080, 30 fps).

Input: docs/media/raw/demo/{fastlio2,pointlio,sweep,eval}.mp4 from record_rviz.py and
results/comparison.png. Only cuts, speed-ups and captions; every speed-up is written on
screen. Usage: python3 -s scripts/make_demo_video.py --out docs/media/raw/demo_video.mp4
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "docs/media/raw/demo"
W, H, BAR, FPS, SRC = 1920, 1080, 44, 30, 10
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


def text(img, xy, s, size, bold=False, fill=(240, 240, 240), anchor="lm"):
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text(xy, s, font=ImageFont.truetype(FONT % ("-Bold" if bold else ""), size),
                            fill=fill, anchor=anchor)
    return np.array(im)


class Clip:
    def __init__(self, name):
        self.c = cv2.VideoCapture(str(RAW / f"{name}.mp4"))
        self.n, self.i, self.f = int(self.c.get(cv2.CAP_PROP_FRAME_COUNT)), -1, None

    def at(self, t):
        """Frame at time t (s); t only moves forward within a segment."""
        k = min(int(t * SRC), self.n - 1)
        if k < self.i or k > self.i + 400:
            self.c.set(cv2.CAP_PROP_POS_FRAMES, k)
            self.i = k - 1
        while self.i < k:
            ok, f = self.c.read()
            if not ok:
                break
            self.f, self.i = f, self.i + 1
        return self.f


def bar(caption, speed):
    b = np.full((BAR, W, 3), (60, 38, 20), np.uint8)
    b = text(b, (18, BAR // 2), caption, 22, True)
    s = "real time" if speed == 1 else f"playback {speed:g}x speed"
    return text(b, (W - 18, BAR // 2), s if speed else "", 20, anchor="rm")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"avc1"), FPS, (W, H))
    total, marks = 0, []

    def segment(name, t0, t1, speed, caption):
        nonlocal total
        clip, head = Clip(name), bar(caption, speed)
        t1 = clip.n / SRC + t1 if t1 <= 0 else t1
        marks.append((total / FPS, caption, speed))
        for k in range(int((t1 - t0) / speed * FPS)):
            f = clip.at(t0 + k * speed / FPS)
            if name in ("sweep", "eval"):   # terminal only: enlarge to full height, centre
                f = cv2.resize(f[:948, :1655], (1809, H - BAR), interpolation=cv2.INTER_CUBIC)
                f = cv2.copyMakeBorder(f, 0, 0, 55, 56, cv2.BORDER_CONSTANT, value=(22, 18, 16))
            out.write(np.vstack([head, f]))
            total += 1

    def still(img, secs, label):
        nonlocal total
        marks.append((total / FPS, label, 0))
        for _ in range(int(secs * FPS)):
            out.write(img)
            total += 1

    def card(lines, secs):
        img = np.full((H, W, 3), (34, 24, 16), np.uint8)
        y = H // 2 - 60 * (len(lines) - 1) // 2 - 20
        for i, s in enumerate(lines):
            img = text(img, (W // 2, y), s, 54 if i == 0 else 30, i == 0, anchor="mm")
            y += 90 if i == 0 else 56
        still(img, secs, lines[0])

    def side_by_side(t0, t1, speed, caption):
        nonlocal total
        clips, head = [Clip("fastlio2"), Clip("pointlio")], bar(caption, speed)
        marks.append((total / FPS, caption, speed))
        for k in range(int((t1 - t0) / speed * FPS)):
            t = t0 + k * speed / FPS
            v = [cv2.resize(c.at(t + o)[96:1000, 373:1254], (958, 983), interpolation=cv2.INTER_AREA)
                 for c, o in zip(clips, (PLAY["fastlio2"], PLAY["pointlio"]))]
            f = np.zeros((H, W, 3), np.uint8)
            f[:BAR], f[BAR + 53:, :958], f[BAR + 53:, 962:] = head, v[0], v[1]
            f[BAR:BAR + 53] = LABELS
            out.write(f)
            total += 1

    PLAY = {"fastlio2": 6.5, "pointlio": 6.5}  # playback start in each recording, s
    LABELS = np.full((53, W, 3), (30, 26, 22), np.uint8)
    LABELS = text(LABELS, (479, 26), "FAST-LIO2", 28, True, anchor="mm")
    LABELS = text(LABELS, (1441, 26), "Point-LIO", 28, True, anchor="mm")
    # --- edit list: segment(clip, from s, to s, speed, caption); times <= 0 count from the end ---
    card(["FAST-LIO2 vs. Point-LIO in ROS 2", "Combination 13, Addis Ababa University robotics assignment",
          "Dataset: UrbanLoco HK-Data20190117 (ulhk_4), 322 s, 0.60 km",
          "1  FAST-LIO2 (Part 3)     2  Point-LIO     3  Part 6 sweep     4  evo evaluation"], 5)
    c = "1  FAST-LIO2 (Part 3): "
    segment("fastlio2", 0, 12, 1, c + "launch and bag playback")
    segment("fastlio2", 12, 88, 30, c + "vehicle parked")
    segment("fastlio2", 88, 326, 8, c + "map and path")
    segment("fastlio2", 328, 349, 1, c + "run finished, output files")
    c = "2  Point-LIO, same bag and same view: "
    segment("pointlio", 0, 12, 1, c + "launch and bag playback")
    segment("pointlio", 12, 88, 30, c + "vehicle parked")
    segment("pointlio", 88, 326, 8, c + "map and path")
    segment("pointlio", 328, 334, 1, c + "run finished")
    segment("pointlio", 334, 341, 4, c + "evo running")
    segment("pointlio", 341, 352, 1, c + "output and metrics")
    side_by_side(82, 320, 16, "Side by side: same recorded runs, same time in the bag")
    side_by_side(320, 323, 1, "Side by side: final maps")
    c = "3  Part 6 sweep, FAST-LIO2 filter_size_surf: "
    segment("sweep", 0, 13, 1, c + "plan and command")
    segment("sweep", 13, 334, 80, c + "0.5 m run")
    segment("sweep", 334, 356, 4, c + "0.5 m result")
    segment("sweep", 356, 677, 80, c + "0.3 m run")
    segment("sweep", 677, 698, 4, c + "0.3 m result")
    segment("sweep", 698, 1018, 80, c + "0.2 m run")
    segment("sweep", 1018, 1031, 4, c + "0.2 m result")
    segment("sweep", 1031, 1036, 1, c + "all results")
    segment("sweep", 1036, 1051, 1, c + "output folders and configurations")
    segment("eval", 0, -3, 1, "4  Evaluation against ground truth with evo")
    fig = cv2.imread(str(ROOT / "results/comparison.png"))
    still(np.vstack([bar("4  Comparison of all runs (lower is better)", 0), fig]), 12, "comparison figure")
    out.release()
    for t, c, s in marks:
        print(f"{int(t // 60)}:{int(t % 60):02d}  {c}" + (f"  [{s:g}x]" if s else ""))
    print(f"total {int(total / FPS // 60)}:{int(total / FPS % 60):02d}  {Path(a.out).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
