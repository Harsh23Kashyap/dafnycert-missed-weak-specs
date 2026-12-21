import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "extract_image.py"


def layer(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def test_layers_apply_in_order_with_whiteouts(tmp_path):
    l1 = layer({"workspace/keep.txt": b"one" * 400, "workspace/gone.txt": b"x" * 2000, "etc/passwd": b"p" * 2000})
    l2 = layer({"workspace/keep.txt": b"two" * 400, "workspace/.wh.gone.txt": b""})
    img = tmp_path / "img.tar.gz"
    with tarfile.open(img, "w:gz") as t:
        for name, data in [("manifest.json", json.dumps([{"Layers": ["a/layer.tar", "b/layer.tar"]}]).encode()),
                           ("a/layer.tar", l1), ("b/layer.tar", l2)]:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(SCRIPT), str(img), str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    root = out / "rootfs"
    assert (root / "workspace/keep.txt").read_bytes() == b"two" * 400
    assert not (root / "workspace/gone.txt").exists()
    assert not (root / "etc").exists()
    assert "sha256" in r.stdout and (out / "manifest.json").exists()
