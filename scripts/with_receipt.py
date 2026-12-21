"""Run one command and keep a gzip receipt of it (prt.integrity.run_with_receipt).

Usage: with_receipt.py <receipt.json.gz> <timeout_s> -- <command ...>
Prints the child's stdout and stderr and exits with its return code (124 on timeout).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

receipt, timeout = sys.argv[1], int(sys.argv[2])
cmd = sys.argv[sys.argv.index("--") + 1:]
r = integrity.run_with_receipt(cmd, receipt, timeout=timeout)
sys.stdout.write(r["stdout"])
sys.stderr.write(r["stderr"])
sys.exit(124 if r["timed_out"] else r["returncode"])
