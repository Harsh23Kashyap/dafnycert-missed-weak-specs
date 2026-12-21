"""Download the DafnyCert Zenodo archive (10.5281/zenodo.23326759) in parallel byte ranges.

A single connection to Zenodo stalled at about 7 KB/s on 9 Dec 2026, and 64 MB ranges at about
50 KB/s per connection kept hitting curl's 900 s limit and restarting from zero. So each unfinished
64 MB part keeps the bytes it already has (part*.tmp becomes part*.prefix) and the rest is fetched
as 4 MB pieces named by absolute offset, each retried on its own. The joined file is checked against
the MD5 that the Zenodo record lists.
"""
import argparse
import concurrent.futures as cf
import hashlib
import os
import subprocess
import sys

URL = "https://zenodo.org/api/records/23326759/files/429.zip/content"
SIZE = 2520612435
MD5 = "7189d90b8f6323ec4f040b743b2645a4"
CHUNK = 64 * 1024 * 1024
PIECE = 4 * 1024 * 1024


def part_bounds(i):
    start = i * CHUNK
    return start, min(SIZE, start + CHUNK)


def prefix_len(part_dir, i):
    start, end = part_bounds(i)
    tmp = os.path.join(part_dir, f"part{i:04d}.tmp")
    pre = os.path.join(part_dir, f"part{i:04d}.prefix")
    if os.path.exists(tmp) and not os.path.exists(pre):
        os.replace(tmp, pre)
    if os.path.exists(pre):
        n = os.path.getsize(pre)
        if n > end - start:
            os.remove(pre)
            return 0
        return n - n % PIECE
    return 0


def pieces_for(part_dir, i):
    start, end = part_bounds(i)
    off = start + prefix_len(part_dir, i)
    out = []
    while off < end:
        out.append((off, min(end, off + PIECE)))
        off += PIECE
    return out


def fetch_piece(part_dir, lo, hi):
    path = os.path.join(part_dir, f"piece{lo:012d}")
    want = hi - lo
    if os.path.exists(path) and os.path.getsize(path) == want:
        return lo, "cached"
    for _ in range(10):
        subprocess.run(["curl", "-sL", "-m", "300", "-r", f"{lo}-{hi - 1}", "-o", path + ".tmp", URL], check=False)
        if os.path.exists(path + ".tmp") and os.path.getsize(path + ".tmp") == want:
            os.replace(path + ".tmp", path)
            return lo, "ok"
    return lo, "failed"


def assemble_part(part_dir, i):
    start, end = part_bounds(i)
    path = os.path.join(part_dir, f"part{i:04d}")
    if os.path.exists(path) and os.path.getsize(path) == end - start:
        return
    pre = os.path.join(part_dir, f"part{i:04d}.prefix")
    keep = prefix_len(part_dir, i)
    pieces = pieces_for(part_dir, i)
    with open(path + ".join", "wb") as f:
        if keep:
            with open(pre, "rb") as g:
                f.write(g.read(keep))
        for lo, _ in pieces:
            with open(os.path.join(part_dir, f"piece{lo:012d}"), "rb") as g:
                f.write(g.read())
    if os.path.getsize(path + ".join") != end - start:
        sys.exit(f"part {i} assembled to the wrong size")
    os.replace(path + ".join", path)
    if os.path.exists(pre):
        os.remove(pre)
    for lo, _ in pieces:
        os.remove(os.path.join(part_dir, f"piece{lo:012d}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dest_dir")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    part_dir = os.path.join(a.dest_dir, "429.zip.parts")
    os.makedirs(part_dir, exist_ok=True)
    n = (SIZE + CHUNK - 1) // CHUNK
    todo = []
    for i in range(n):
        start, end = part_bounds(i)
        p = os.path.join(part_dir, f"part{i:04d}")
        if not (os.path.exists(p) and os.path.getsize(p) == end - start):
            todo.append(i)
    jobs = [(lo, hi) for i in todo for lo, hi in pieces_for(part_dir, i)]
    print(f"{n - len(todo)} of {n} parts done; {len(jobs)} pieces to fetch", flush=True)
    failed = []
    done = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for lo, status in ex.map(lambda r: fetch_piece(part_dir, *r), jobs):
            done += 1
            print(f"piece {done}/{len(jobs)} at {lo} {status}", flush=True)
            if status == "failed":
                failed.append(lo)
    if failed:
        sys.exit(f"{len(failed)} pieces failed; rerun to resume")
    for i in todo:
        assemble_part(part_dir, i)
    out = os.path.join(a.dest_dir, "429.zip")
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    with open(out, "wb") as f:
        for i in range(n):
            with open(os.path.join(part_dir, f"part{i:04d}"), "rb") as g:
                while True:
                    b = g.read(1 << 22)
                    if not b:
                        break
                    f.write(b)
                    md5.update(b)
                    sha.update(b)
    if md5.hexdigest() != MD5:
        sys.exit(f"md5 mismatch: {md5.hexdigest()}")
    for i in range(n):
        os.remove(os.path.join(part_dir, f"part{i:04d}"))
    os.rmdir(part_dir)
    print(f"md5 {md5.hexdigest()} OK\nsha256 {sha.hexdigest()}")


if __name__ == "__main__":
    main()
