#!/usr/bin/env python3
"""Download UrbanLoco HK-Data20190117 (= "ulhk_4" in the FAST-LIO2 paper).

Official ROS 2 (sqlite3) bag, linked from https://github.com/weisongwen/UrbanLoco
License: CC BY-NC-SA 4.0. Size: 5,830,840,320 bytes.
Resumable: finished chunks are recorded next to the file; just re-run it.

Usage: python3 scripts/fetch_dataset.py [--out ~/bags/raw/HK-Data20190117] [--jobs 8]
"""
import argparse
import os
import sqlite3
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = "https://www.dropbox.com/scl/fo/zrsmoddbq96t4go1wbxwp/"
KEY = "?rlkey=rk11n8tt62ejbg8mbixrm6quz&dl=1"
META = BASE + "AHZELUna4i-qJ7vu2BSpYmI/hk/HK-Data20190117/metadata.yaml" + KEY
BAG = BASE + "AASfO_xQAX70Dc5fdK8JmGA/hk/HK-Data20190117/HK-Data20190117_0.db3" + KEY
SIZE = 5830840320
MESSAGES = 41817
CHUNK = 8 * 1024 * 1024


def get_chunk(i, fd):
    pos, hi = i * CHUNK, min((i + 1) * CHUNK, SIZE) - 1
    stalls = 0
    while pos <= hi:
        start = pos
        try:
            req = urllib.request.Request(BAG, headers={"Range": f"bytes={pos}-{hi}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                if r.status != 206:
                    raise OSError(f"expected HTTP 206, got {r.status}")
                while pos <= hi:
                    data = r.read1(1 << 18)
                    if not data:
                        break
                    os.pwrite(fd, data, pos)  # keep partial progress if the link drops
                    pos += len(data)
        except Exception as exc:
            print(f"chunk {i} at byte {pos}: {exc}", flush=True)
        stalls = 0 if pos > start else stalls + 1
        if stalls >= 10:
            raise RuntimeError(f"chunk {i} failed; re-run to resume")
        if stalls:
            time.sleep(min(60, 2 ** stalls))
    return i


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="~/bags/raw/HK-Data20190117")
    p.add_argument("--jobs", type=int, default=8)
    a = p.parse_args()
    out = Path(a.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(META, out / "metadata.yaml")
    final = out / "HK-Data20190117_0.db3"
    part, state = Path(str(final) + ".part"), Path(str(final) + ".chunks")

    if not final.exists():
        done = {int(x) for x in state.read_text().split()} if state.exists() and part.exists() else set()
        fd = os.open(part, os.O_RDWR | os.O_CREAT, 0o644)
        os.ftruncate(fd, SIZE)
        total = -(-SIZE // CHUNK)
        todo = [i for i in range(total) if i not in done]
        t0 = time.time()
        with open(state, "w") as st, ThreadPoolExecutor(a.jobs) as ex:
            st.write("".join(f"{i}\n" for i in sorted(done)))
            st.flush()
            for n, f in enumerate(as_completed([ex.submit(get_chunk, i, fd) for i in todo]), 1):
                st.write(f"{f.result()}\n")
                st.flush()
                rate = n * CHUNK / (time.time() - t0) / 1e6
                print(f"{len(done) + n}/{total} chunks  {rate:.2f} MB/s", flush=True)
        os.fsync(fd)
        os.close(fd)
        part.rename(final)
        state.unlink()

    db = sqlite3.connect(f"file:{final}?mode=ro", uri=True)
    n = db.execute("select count(*) from messages").fetchone()[0]
    ok = db.execute("pragma quick_check").fetchone()[0]
    print(f"messages={n} (expected {MESSAGES}) quick_check={ok}")
    return 0 if n == MESSAGES and ok == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
