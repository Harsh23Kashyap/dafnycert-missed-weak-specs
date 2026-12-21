"""Unpack the /workspace tree of the DafnyCert Docker image without Docker.

Reads the `docker save` archive in one streaming pass. Each layer is opened as an inner tar; members
under the chosen prefixes are extracted in layer order with tarfile's 'data' filter (no absolute
paths, no escapes from the target), and whiteout entries (.wh.<name>) delete what earlier layers
wrote. Every member seen under workspace/ is listed with its layer and size in listing.tsv, whether
extracted or skipped, so later stages know what exists without unpacking it.
"""
import argparse
import hashlib
import os
import shutil
import sys
import tarfile

WH = ".wh."


class HashingReader:
    """Pass-through reader that hashes every byte, so a piped archive is checked in the same pass."""

    def __init__(self, raw):
        self.raw, self.sha, self.n = raw, hashlib.sha256(), 0

    def read(self, size=-1):
        b = self.raw.read(size)
        self.sha.update(b)
        self.n += len(b)
        return b


def wanted(name, prefixes, skip):
    return any(name == p or name.startswith(p.rstrip("/") + "/") for p in prefixes) and not any(
        name == s or name.startswith(s.rstrip("/") + "/") for s in skip)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image_tar_gz")
    ap.add_argument("dest")
    ap.add_argument("--prefix", action="append", default=None)
    ap.add_argument("--skip", action="append", default=[])
    a = ap.parse_args()
    prefixes = a.prefix or ["workspace"]
    os.makedirs(a.dest, exist_ok=True)
    root = os.path.join(a.dest, "rootfs")
    os.makedirs(root, exist_ok=True)
    listing = open(os.path.join(a.dest, "listing.tsv"), "w")
    listing.write("layer\tpath\tsize\ttype\textracted\n")
    meta = {}
    src = HashingReader(sys.stdin.buffer if a.image_tar_gz == "-" else open(a.image_tar_gz, "rb"))
    with tarfile.open(fileobj=src, mode="r|gz") as outer:
        for m in outer:
            if not m.isfile():
                continue
            name = m.name
            f = outer.extractfile(m)
            if name.endswith(".json") or name in ("repositories", "index.json", "oci-layout"):
                meta[name] = f.read()
                with open(os.path.join(a.dest, name.replace("/", "__")), "wb") as g:
                    g.write(meta[name])
                continue
            if m.size < 1024:
                continue
            try:
                inner = tarfile.open(fileobj=f, mode="r|*")
            except tarfile.TarError:
                continue
            layer = name
            for im in inner:
                path = im.name.lstrip("./")
                if not path.startswith("workspace"):
                    continue
                base = os.path.basename(path)
                take = wanted(path, prefixes, a.skip)
                listing.write(f"{layer}\t{path}\t{im.size}\t{im.type.decode(errors='replace')}\t{int(take)}\n")
                if not take:
                    continue
                if base.startswith(WH):
                    target = os.path.join(root, os.path.dirname(path), base[len(WH):])
                    if base == ".wh..wh..opq":
                        target = os.path.join(root, os.path.dirname(path))
                        if os.path.isdir(target):
                            shutil.rmtree(target)
                        os.makedirs(target, exist_ok=True)
                    elif os.path.isdir(target) and not os.path.islink(target):
                        shutil.rmtree(target)
                    elif os.path.lexists(target):
                        os.remove(target)
                    continue
                if im.isdir():
                    os.makedirs(os.path.join(root, path), exist_ok=True)
                    continue
                if not (im.isfile() or im.issym()):
                    continue
                dst = os.path.join(root, path)
                if os.path.lexists(dst) and not os.path.isdir(dst):
                    os.remove(dst)
                try:
                    inner.extract(im, root, filter="data")
                except (tarfile.FilterError, OSError) as exc:
                    listing.write(f"{layer}\t{path}\t{im.size}\tERROR {type(exc).__name__}\t0\n")
        while src.read(1 << 20):
            pass
    listing.close()
    print("layers and metadata:", sorted(meta))
    print(f"input bytes {src.n} sha256 {src.sha.hexdigest()}")


if __name__ == "__main__":
    main()
