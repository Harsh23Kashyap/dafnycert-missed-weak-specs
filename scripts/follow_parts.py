"""Stream a byte range of 429.zip to stdout while fetch_artifact.py is still downloading it.

The image archive is stored uncompressed in the zip (method 0, data at offset 149, 2,518,377,201
bytes), so its bytes can be piped to extract_image.py as soon as they arrive. Bytes are read from
finished parts, kept prefixes or finished pieces, waiting for whichever is missing. The finished
429.zip is still checked against Zenodo's MD5 by fetch_artifact.py.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_artifact import CHUNK, PIECE, SIZE  # noqa: E402


def locate(part_dir, x):
    """Return (path, offset in file, bytes available there) for zip offset x, or None if not here yet."""
    i = x // CHUNK
    start = i * CHUNK
    end = min(SIZE, start + CHUNK)
    part = os.path.join(part_dir, f"part{i:04d}")
    if os.path.exists(part) and os.path.getsize(part) == end - start:
        return part, x - start, end - x
    pre = os.path.join(part_dir, f"part{i:04d}.prefix")
    keep = 0
    if os.path.exists(pre):
        n = os.path.getsize(pre)
        keep = n - n % PIECE
        if x - start < keep:
            return pre, x - start, keep - (x - start)
    lo = start + keep + ((x - start - keep) // PIECE) * PIECE
    hi = min(end, lo + PIECE)
    piece = os.path.join(part_dir, f"piece{lo:012d}")
    if os.path.exists(piece) and os.path.getsize(piece) == hi - lo:
        return piece, x - lo, hi - x
    whole = os.path.join(os.path.dirname(part_dir), "429.zip")
    if os.path.exists(whole) and os.path.getsize(whole) == SIZE and not os.path.exists(part_dir):
        return whole, x, SIZE - x
    return None


def main():
    part_dir, first, length = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    out = sys.stdout.buffer
    x, stop = first, first + length
    while x < stop:
        try:
            hit = locate(part_dir, x)
            if hit is None:
                time.sleep(5)
                continue
            path, off, avail = hit
            with open(path, "rb") as f:
                f.seek(off)
                b = f.read(min(avail, stop - x, 1 << 22))
        except FileNotFoundError:
            continue
        if not b:
            time.sleep(1)
            continue
        out.write(b)
        x += len(b)
    out.flush()


if __name__ == "__main__":
    main()
