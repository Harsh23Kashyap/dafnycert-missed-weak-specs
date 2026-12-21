"""Second implementation for AMENDMENT-2 (operator-set sensitivity on the Selection Set).

Written from AMENDMENT-2.md, PROTOCOL.md (primary endpoint scoring), the raw E1 JSON records and the
certificate file names. It imports nothing from src/ or scripts/ and nothing from the other validator.

What it does:
  1. Rebuilds the 491 x 34 method-by-operator detection matrix from the raw E1 JSON
     (run_options '--confirm-weak --gather-timing-data', folder Sample) and the certificate labels.
  2. Part A: enumerates all 2^22 supersets of the deployed 12 with a bitmask method (each method's
     detecting operators outside the deployed 12 as a 22-bit mask), not a matrix product, and
     recomputes every reported count, percentile, outcome tally and histogram cell.
  3. Part B: replays the 100,000 draws of stream 20261214 (numpy default_rng, one choice(34, 12,
     replace=False) per draw, as AMENDMENT-2 names the stream) and recomputes every summary; then draws
     100,000 sets from a separate stream and checks the headline share within a tolerance fixed here.
  4. Checks hashes of the record, the amendment and both seals, and that the reading rules follow
     from the shares.
  5. Feeds planted corruptions of the record and of the raw inputs through the same checks; each must
     be rejected.

Estimator (Chao 1987, bias-corrected, incidence form), T occasions, Q_k methods detected by exactly k:
  f0 = A Q1 (Q1-1) / (2 (Q2+1)),  A = (T-1)/T
  var = A Q1(Q1-1)/(2(Q2+1)) + A^2 Q1 (2Q1-1)^2 / (4 (Q2+1)^2) + A^2 Q1^2 Q2 (Q1-1)^2 / (4 (Q2+1)^4)
  log-normal interval f0/K to f0 K, K = exp(z sqrt(ln(1 + var/f0^2))), z = 0.975 normal quantile;
  0 to 0 when f0 = 0. Jackknife-1: Q1 (T-1)/T.
Outcome (PROTOCOL.md): O1 contains M and width <= 2M; inconclusive contains M and wider; O2 below M and
contains the class (a) count; O3 below M and does not; O4 above M.

Usage: python validate/validate_amendment2.py <amendment2.json> <out validation.json>
"""
import copy
import hashlib
import json
import math
import os
import re
import sys
import time
from statistics import NormalDist

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "datasets",
                  "zenodo-23326759-dafnycert", "image", "rootfs", "workspace")
E1_DIR = os.path.join(WS, ".cache", "dafnycert_weak")
CERT_DIR = os.path.join(WS, "dataset", "spec_certificates", "Sample")
E1_OPTIONS = "--confirm-weak --gather-timing-data"
DEPLOYED = ("AOD", "CAS", "CBE", "CES", "CIR", "COI", "INC", "LVR", "SAR", "VDL", "VER", "VSR")
STREAM_REPLAY = 20261214
STREAM_OWN = 777001  # separate stream for the tolerance check, chosen here
N_DRAWS = 100_000
PCT = (0, 2.5, 25, 50, 75, 97.5, 100)
Z = NormalDist().inv_cdf(0.975)
FLOAT_TOL = 1e-9
# fixed before the separate-stream draw was computed: two independent shares of 100,000 draws each
# near 0.31 differ by about 0.002 (one standard deviation); 0.01 is about 5 standard deviations
OWN_STREAM_TOL = 0.01
OP_RE = re.compile(r"^\d+(?:-\d+)*_([A-Z]{3})_")
SEAL_FILES = ("results/freeze.json", "results/freeze-amendment-2.json")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# raw inputs

def read_raw():
    labels = {}
    for name in sorted(os.listdir(CERT_DIR)):
        if not name.endswith(".dfy"):
            continue
        stem, method, kind = name[:-4].split("__")
        labels[(f"Sample/{stem}.dfy", method)] = {"witness_weak": 1, "proved_strong": 0}[kind]
    records = {}
    for name in sorted(os.listdir(E1_DIR)):
        if not name.endswith(".json"):
            continue
        rec = json.load(open(os.path.join(E1_DIR, name)))
        if rec.get("run_options") != E1_OPTIONS or not str(rec.get("relative_path", "")).startswith("Sample/"):
            continue
        key = (rec["relative_path"], rec["method_name"])
        if key in records:
            raise ValueError(f"two E1 records for {key}")
        records[key] = rec
    return {"labels": labels, "records": records}


def op_code(stem, mutant):
    if not mutant.startswith(stem + "__"):
        raise ValueError(f"{mutant} is not a mutant of {stem}")
    m = OP_RE.match(mutant[len(stem) + 2:])
    if m is None:
        raise ValueError(f"no operator code in {mutant}")
    return m.group(1)


def build_matrix(raw):
    keys = sorted(raw["labels"])
    ops = set()
    det, reach = [], []
    for key in keys:
        rec = raw["records"].get(key)
        if rec is None:
            det.append(set())
            reach.append(False)
            continue
        stem = rec["file"][:-4]
        p = rec.get("payload") or {}
        ops |= {op_code(stem, m["name"]) for m in p.get("mutants") or []}
        det.append({op_code(stem, c["mutant"]) for c in p.get("witness_candidate_checks") or []
                    if c.get("witness_found") is True})
        reach.append(rec.get("status") == "success" and (p.get("witness_baseline_size") or 0) > 0
                     and p.get("witness_baseline_empty") is False and (p.get("num_alive") or 0) > 0)
    ops = sorted(ops)
    col = {o: j for j, o in enumerate(ops)}
    mat = np.zeros((len(keys), len(ops)), dtype=np.int8)
    for i, s in enumerate(det):
        for o in s:
            mat[i, col[o]] = 1
    weak = np.array([raw["labels"][k] for k in keys], dtype=bool)
    return {"keys": keys, "ops": ops, "mat": mat, "weak": weak, "reach": np.array(reach, dtype=bool),
            "n_records": sum(1 for k in keys if k in raw["records"])}


# estimators, vectorized over sets

def chao2(T, q1, q2):
    T, q1, q2 = (np.asarray(x, dtype=float) for x in (T, q1, q2))
    A = (T - 1) / T
    f0 = A * q1 * (q1 - 1) / (2 * (q2 + 1))
    var = (A * q1 * (q1 - 1) / (2 * (q2 + 1)) + A ** 2 * q1 * (2 * q1 - 1) ** 2 / (4 * (q2 + 1) ** 2)
           + A ** 2 * q1 ** 2 * q2 * (q1 - 1) ** 2 / (4 * (q2 + 1) ** 4))
    pos = (f0 > 0) & (var > 0)
    f0s = np.where(pos, f0, 1.0)
    K = np.exp(Z * np.sqrt(np.log(1 + np.where(pos, var, 0.0) / f0s ** 2)))
    return f0, np.where(pos, f0 / K, 0.0), np.where(pos, f0 * K, 0.0), q1 * (T - 1) / T


def outcome(lo, hi, M, ca):
    lo, hi, M, ca = np.broadcast_arrays(lo, hi, M, ca)
    lab = np.empty(lo.shape, dtype="<U12")
    inside = (lo <= M) & (M <= hi)
    lab[inside & (hi - lo <= 2 * M)] = "O1"
    lab[inside & (hi - lo > 2 * M)] = "inconclusive"
    below = hi < M
    lab[below & (lo <= ca) & (ca <= hi)] = "O2"
    lab[below & ~((lo <= ca) & (ca <= hi))] = "O3"
    lab[lo > M] = "O4"
    return lab


def tally(lab):
    u, c = np.unique(lab, return_counts=True)
    return {str(a): int(b) for a, b in zip(u, c)}


def pct(x):
    x = np.asarray(x, dtype=float)
    return {str(p): float(np.percentile(x, p)) for p in PCT} if len(x) else {}


def wilson(k, n):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return [c - h, c + h]


# Part A by bitmask

def part_a(mx):
    ops, mat = mx["ops"], mx["mat"]
    dep = [ops.index(o) for o in DEPLOYED]
    extra = [j for j in range(len(ops)) if j not in dep]
    base = mat[:, dep].sum(axis=1)
    bits = np.zeros(len(mat), dtype=np.uint32)
    for b, j in enumerate(extra):
        bits |= mat[:, j].astype(np.uint32) << np.uint32(b)
    S = np.arange(1 << len(extra), dtype=np.uint32)
    size = 12 + np.bitwise_count(S).astype(np.int64)
    q1 = np.zeros(len(S), dtype=np.int64)
    q2 = np.zeros(len(S), dtype=np.int64)
    for i in np.flatnonzero(base == 1):
        hit = S & bits[i]
        q1 += hit == 0
        q2 += np.bitwise_count(hit) == 1
    for i in np.flatnonzero(base == 2):
        q2 += (S & bits[i]) == 0
    detected = base > 0
    M = int((mx["weak"] & ~detected).sum())
    ca = int((mx["weak"] & ~detected & mx["reach"]).sum())
    f0, lo, hi, j1 = chao2(size, q1, q2)
    lab = outcome(lo, hi, M, ca)
    inside = (lo <= M) & (M <= hi)
    by = {}
    for s in range(12, len(ops) + 1):
        sel = size == s
        by[str(s)] = {"sets": int(sel.sum()), "chao2_percentiles": pct(f0[sel]), "jack1_median": float(np.median(j1[sel])),
                      "interval_contains_M": int(inside[sel].sum()),
                      "share_interval_contains_M": float(inside[sel].mean()), "outcomes": tally(lab[sel])}
    o = tally(lab)
    overall = {"sets": int(len(S)), "chao2_percentiles": pct(f0), "interval_contains_M": int(inside.sum()),
               "share_interval_contains_M": float(inside.mean()), "outcomes": o, "share_O1": o.get("O1", 0) / len(S)}
    hist = np.zeros((len(ops) - 11, 101), dtype=np.int64)
    np.add.at(hist, (size - 12, np.minimum(np.floor(f0).astype(np.int64), 100)), 1)
    def ep(mask):
        k = int(np.flatnonzero(S == mask)[0])
        return {"T": int(size[k]), "Q1": int(q1[k]), "Q2": int(q2[k]), "chao2_unseen": float(f0[k]),
                "chao2_lognormal_lo": float(lo[k]), "chao2_lognormal_hi": float(hi[k]),
                "jack1_unseen": float(j1[k]), "outcome": str(lab[k])}
    return {"extra_operators": [ops[j] for j in extra], "S_obs": int(detected.sum()), "M": M, "class_a": ca,
            "detected_strong": int((detected & ~mx["weak"]).sum()),
            "endpoints": {"deployed_12": ep(0), "all_34": ep((1 << len(extra)) - 1)},
            "by_size": by, "overall": overall, "histogram": hist.tolist()}


# Part B

def eval_draws(mx, draws):
    mat, weak, reach = mx["mat"].astype(np.int64), mx["weak"], mx["reach"]
    n = len(draws)
    ind = np.zeros((n, mat.shape[1]), dtype=np.int64)
    ind[np.arange(n)[:, None], draws] = 1
    k = mat @ ind.T
    det = k > 0
    r = {"S_obs": det.sum(0), "M": (weak[:, None] & ~det).sum(0), "class_a": ((weak & reach)[:, None] & ~det).sum(0),
         "Q1": (k == 1).sum(0), "Q2": (k == 2).sum(0), "strong": ((~weak)[:, None] & det).sum(0)}
    r["f0"], r["lo"], r["hi"], r["jack1"] = chao2(np.full(n, 12), r["Q1"], r["Q2"])
    r["lab"] = outcome(r["lo"], r["hi"], r["M"], r["class_a"])
    r["inside"] = (r["lo"] <= r["M"]) & (r["M"] <= r["hi"])
    return r


def summarise(r, sel):
    n = int(sel.sum())
    k = int(r["inside"][sel].sum())
    return {"draws": n, "interval_contains_own_M": k, "share": k / n if n else None, "share_wilson95": wilson(k, n),
            "outcomes": tally(r["lab"][sel]) if n else {}, "S_obs_percentiles": pct(r["S_obs"][sel]),
            "M_percentiles": pct(r["M"][sel]), "Q1_percentiles": pct(r["Q1"][sel]),
            "chao2_percentiles": pct(r["f0"][sel]), "error_percentiles": pct((r["f0"] - r["M"])[sel]),
            "share_estimate_below_M": float(((r["f0"] < r["M"]) & sel).sum() / n) if n else None}


def part_b(mx):
    rng = np.random.default_rng(STREAM_REPLAY)
    draws = np.array([rng.choice(len(mx["ops"]), 12, replace=False) for _ in range(N_DRAWS)])
    r = eval_draws(mx, draws)
    dep = np.array([[mx["ops"].index(o) for o in DEPLOYED]])
    d = eval_draws(mx, dep)
    d_err = abs(float(d["f0"][0]) - float(d["M"][0]))
    every = np.ones(N_DRAWS, dtype=bool)
    out = {"unique_sets": len({tuple(sorted(x)) for x in draws.tolist()}), "detected_strong_max": int(r["strong"].max()),
           "all_draws": summarise(r, every), "draws_keeping_all_404": summarise(r, r["S_obs"] == int(d["S_obs"][0])),
           "deployed": {"S_obs": int(d["S_obs"][0]), "M": int(d["M"][0]), "Q1": int(d["Q1"][0]), "Q2": int(d["Q2"][0]),
                        "chao2_unseen": float(d["f0"][0]), "lo": float(d["lo"][0]), "hi": float(d["hi"][0]), "abs_error": d_err},
           "deployed_position": {
               "share_draws_S_obs_at_or_below": float((r["S_obs"] <= d["S_obs"][0]).mean()),
               "share_draws_Q1_at_or_below": float((r["Q1"] <= d["Q1"][0]).mean()),
               "share_draws_chao2_at_or_below": float((r["f0"] <= d["f0"][0]).mean()),
               "share_draws_abs_error_at_or_below": float((np.abs(r["f0"] - r["M"]) <= d_err).mean())}}
    rng2 = np.random.default_rng(STREAM_OWN)
    own = np.argsort(rng2.random((N_DRAWS, len(mx["ops"]))), axis=1)[:, :12]
    r2 = eval_draws(mx, own)
    out["own_stream"] = {"stream": STREAM_OWN, "method": "argsort of uniform keys, first 12 columns",
                         "share": float(r2["inside"].mean()), "share_O1": float((r2["lab"] == "O1").mean()),
                         "max_S_obs": int(r2["S_obs"].max())}
    return out


# comparison

def close(a, b):
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    return math.isclose(float(a), float(b), rel_tol=FLOAT_TOL, abs_tol=FLOAT_TOL)


def diff(path, got, rep, out):
    """Every leaf of `got` must be present and equal in `rep`."""
    if isinstance(got, dict):
        if not isinstance(rep, dict):
            out.append(f"{path}: not an object in the record")
            return
        for k, v in got.items():
            if k not in rep:
                out.append(f"{path}.{k}: absent from the record")
            else:
                diff(f"{path}.{k}", v, rep[k], out)
        extra = set(rep) - set(got)
        if extra and all(isinstance(k, str) for k in got):
            # tallies and percentile maps must not carry keys the recomputation lacks
            if path.endswith(("outcomes", "percentiles")):
                out.append(f"{path}: record has extra keys {sorted(extra)}")
    elif isinstance(got, list):
        if not isinstance(rep, list) or len(rep) != len(got):
            out.append(f"{path}: list length differs")
            return
        for i, (x, y) in enumerate(zip(got, rep)):
            diff(f"{path}[{i}]", x, y, out)
    elif not close(got, rep):
        out.append(f"{path}: recomputed {got!r}, record {rep!r}")


def check(record, mx, a, b, hashes_ok=True):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("matrix shape 491 x 34", mx["mat"].shape == (491, 34), str(mx["mat"].shape))
    add("matrix methods equal record", record["matrix"]["methods"] == len(mx["keys"]))
    add("operator list equal record (same order)", record["matrix"]["operators"] == mx["ops"])
    add("certified weak 431, record agrees", int(mx["weak"].sum()) == 431 == record["matrix"]["certified_weak"],
        str(int(mx["weak"].sum())))
    add("E1 records present 489 of 491", mx["n_records"] == 489, str(mx["n_records"]))
    allop = mx["mat"].sum(axis=1) > 0
    add("detected by any of 34 = 404, M = 27", int(allop.sum()) == 404 and int((mx["weak"] & ~allop).sum()) == 27)
    add("deployed 12 detect the same 404 as all 34", a["S_obs"] == int(allop.sum()))
    pa = record["part_a_supersets"]
    add("extra operators equal record", pa["extra_operators"] == a["extra_operators"])
    for k, rk in (("S_obs", "S_obs"), ("M", "M"), ("class_a", "class_a"), ("detected_strong", "detected_strong")):
        add(f"Part A {k}", a[k] == pa["checks"][rk], f"{a[k]} vs {pa['checks'][rk]}")
    add("Part A every superset detects the same", pa["checks"]["every_superset_detects_same"] is True)
    for part, got, rep in (("Part A endpoints", a["endpoints"], pa["endpoints"]),
                           ("Part A by_size", a["by_size"], pa["by_size"]),
                           ("Part A overall", a["overall"], pa["overall"]),
                           ("Part A histogram", a["histogram"], pa["histogram"]["counts"])):
        d = []
        diff(part, got, rep, d)
        add(part + " recomputed exactly", not d, "; ".join(d[:5]))
    add("Part A histogram rows", pa["histogram"]["rows_set_size"] == list(range(12, 35)))
    add("Part A histogram totals", sum(map(sum, pa["histogram"]["counts"])) == 1 << 22)
    add("Part A set counts are binomial", all(pa["by_size"][str(s)]["sets"] == math.comb(22, s - 12) for s in range(12, 35)))
    pb = record["part_b_random_12"]
    add("Part B draws and stream", pb["draws"] == N_DRAWS and pb["resampling_stream"] == STREAM_REPLAY)
    for key in ("unique_sets", "detected_strong_max", "all_draws", "draws_keeping_all_404", "deployed", "deployed_position"):
        d = []
        diff(f"Part B {key}", b[key], pb[key], d)
        add(f"Part B {key} recomputed exactly", not d, "; ".join(d[:5]))
    add("Part B own stream share within 0.01 of record",
        abs(b["own_stream"]["share"] - pb["all_draws"]["share"]) <= OWN_STREAM_TOL,
        f"own {b['own_stream']['share']:.5f} vs record {pb['all_draws']['share']:.5f}")
    add("Part B own stream: no random 12 keeps all 404", b["own_stream"]["max_S_obs"] < 404, str(b["own_stream"]["max_S_obs"]))
    add("Part B outcome tally sums to draws", sum(pb["all_draws"]["outcomes"].values()) == N_DRAWS)
    rr = record["reading_rules"]
    add("reading rule A follows from share", rr["A_share_O1"] == pa["overall"]["share_O1"]
        and rr["A_operator_set_dependent"] == (pa["overall"]["share_O1"] < 0.5))
    add("reading rule B follows from share", rr["B_share_contains_own_M"] == pb["all_draws"]["share"]
        and rr["B_property_of_chosen_cover"] == (pb["all_draws"]["share"] < 0.5))
    add("Part C recorded as not run", record["part_c_transfer_set"]["ran"] is False)
    add("hashes and seals", hashes_ok)
    return checks


def seal_ok(seal_rel):
    seal = json.load(open(os.path.join(PKG, seal_rel)))
    files = seal.get("files", {})
    bad = [f for f, h in files.items() if not os.path.exists(os.path.join(PKG, f))
           or sha256_file(os.path.join(PKG, f)) != (h if isinstance(h, str) else h.get("sha256"))]
    return files, bad


def main():
    rec_path, out_path = sys.argv[1], sys.argv[2]
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    t0 = time.time()
    record = json.load(open(rec_path))
    raw = read_raw()
    mx = build_matrix(raw)
    a = part_a(mx)
    b = part_b(mx)
    seal_detail = {}
    hashes_ok = True
    for s in SEAL_FILES:
        files, bad = seal_ok(s)
        seal_detail[s] = {"files": len(files), "mismatched": bad}
        hashes_ok &= not bad and bool(files)
    a2_seal = json.load(open(os.path.join(PKG, "results/freeze-amendment-2.json"))).get("files", {})
    hashes_ok &= "AMENDMENT-2.md" in a2_seal and "scripts/run_amendment2.py" in a2_seal
    checks = check(record, mx, a, b, hashes_ok)

    def rejected(rec, m=None):
        mm = mx if m is None else m
        aa, bb = (a, b) if m is None else (part_a(mm), part_b(mm))
        return [c["name"] for c in check(rec, mm, aa, bb, hashes_ok) if not c["ok"]]

    tests = []

    def rec_mut(name, fn):
        r = copy.deepcopy(record)
        fn(r)
        caught = rejected(r)
        tests.append({"name": name, "target": "record", "rejected": bool(caught), "caught_by": caught})

    def raw_mut(name, fn):
        r = {"labels": dict(raw["labels"]), "records": dict(raw["records"])}
        fn(r)
        caught = rejected(record, build_matrix(r))
        tests.append({"name": name, "target": "raw inputs", "rejected": bool(caught), "caught_by": caught})

    def swap_ops(r):
        o = r["matrix"]["operators"]
        o[0], o[1] = o[1], o[0]
    rec_mut("reorder: swap two operators in the record's operator list", swap_ops)
    rec_mut("reorder: swap two set-size rows of the histogram",
            lambda r: r["part_a_supersets"]["histogram"]["counts"].insert(0, r["part_a_supersets"]["histogram"]["counts"].pop(5)))
    rec_mut("score change: deployed-12 Chao2 plus 0.01",
            lambda r: r["part_a_supersets"]["endpoints"]["deployed_12"].__setitem__("chao2_unseen", r["part_a_supersets"]["endpoints"]["deployed_12"]["chao2_unseen"] + 0.01))
    rec_mut("score change: overall median Chao2 plus 0.5",
            lambda r: r["part_a_supersets"]["overall"]["chao2_percentiles"].__setitem__("50", r["part_a_supersets"]["overall"]["chao2_percentiles"]["50"] + 0.5))
    rec_mut("score change: Part B share 0.30909 to 0.51",
            lambda r: r["part_b_random_12"]["all_draws"].__setitem__("share", 0.51))
    rec_mut("count change: one superset moved from O2 to O1",
            lambda r: (r["part_a_supersets"]["overall"]["outcomes"].__setitem__("O1", r["part_a_supersets"]["overall"]["outcomes"]["O1"] + 1),
                       r["part_a_supersets"]["overall"]["outcomes"].__setitem__("O2", r["part_a_supersets"]["overall"]["outcomes"]["O2"] - 1)))
    rec_mut("label flip: reading rule B set to false",
            lambda r: r["reading_rules"].__setitem__("B_property_of_chosen_cover", False))
    rec_mut("label flip: all-34 outcome O2 to O3",
            lambda r: r["part_a_supersets"]["endpoints"]["all_34"].__setitem__("outcome", "O3"))
    rec_mut("membership change: extra operator list loses one entry",
            lambda r: r["part_a_supersets"]["extra_operators"].pop())

    def flip_label(r):
        k = next(k for k, v in sorted(r["labels"].items()) if v == 1)
        r["labels"][k] = 0
    raw_mut("label flip: one certified-weak method relabelled strong in the certificates", flip_label)

    def drop_record(r):
        k = sorted(r["records"])[0]
        del r["records"][k]
    raw_mut("membership change: one E1 record removed", drop_record)

    def drop_witness(r):
        for k in sorted(r["records"]):
            rec = r["records"][k]
            checks_ = (rec.get("payload") or {}).get("witness_candidate_checks") or []
            hits = [c for c in checks_ if c.get("witness_found") is True]
            if len(hits) == 1:
                rec2 = copy.deepcopy(rec)
                for c in rec2["payload"]["witness_candidate_checks"]:
                    c["witness_found"] = False
                r["records"][k] = rec2
                return
    raw_mut("membership change: one detected method loses its only witness", drop_witness)

    benign = []
    r = copy.deepcopy(record)
    r["started"], r["finished"] = "2000-01-01T00:00:00+0000", "2000-01-01T00:00:01+0000"
    benign.append({"name": "timestamps changed", "accepted": not rejected(r)})
    r = json.loads(json.dumps(record))
    benign.append({"name": "JSON round trip", "accepted": not rejected(r)})

    passed = all(c["ok"] for c in checks) and all(t["rejected"] for t in tests) and all(x["accepted"] for x in benign)
    out = {
        "validator": "validate/validate_amendment2.py",
        "record": os.path.relpath(os.path.abspath(rec_path), PKG),
        "inputs": {os.path.relpath(os.path.abspath(rec_path), PKG): sha256_file(rec_path),
                   "AMENDMENT-2.md": sha256_file(os.path.join(PKG, "AMENDMENT-2.md")),
                   "PROTOCOL.md": sha256_file(os.path.join(PKG, "PROTOCOL.md")),
                   **{s: sha256_file(os.path.join(PKG, s)) for s in SEAL_FILES},
                   "E1 records (Sample, run_options '--confirm-weak --gather-timing-data')": len(raw["records"]),
                   "certificate files (Sample)": len(raw["labels"])},
        "seals": seal_detail,
        "passed": passed,
        "n_checks": len(checks),
        "n_failed": sum(not c["ok"] for c in checks),
        "checks": checks,
        "corruption_tests": tests,
        "benign_controls": benign,
        "recomputed": {"primary_endpoint": {"deployed_12": a["endpoints"]["deployed_12"], "all_34": a["endpoints"]["all_34"]},
                       "part_a_overall": a["overall"], "part_b_share": b["all_draws"]["share"],
                       "part_b_share_wilson95": b["all_draws"]["share_wilson95"], "part_b_own_stream": b["own_stream"]},
        "tolerances": {"recomputed fields": f"relative and absolute {FLOAT_TOL}, integers exact",
                       "separate-stream Part B share": OWN_STREAM_TOL},
        "notes": ["Matrix rebuilt from raw E1 JSON, not from the run record; methods with no E1 record are all-zero rows.",
                  "Class (a): E1 record present, status success, witness_baseline_size > 0, witness_baseline_empty false, num_alive > 0.",
                  "Part B replay uses the draw call the amendment's stream implies (default_rng(20261214), choice(34, 12, replace=False) per draw); the separate stream checks the share without that call.",
                  "Percentiles use numpy's default linear interpolation."],
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_path, "x") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"passed": passed, "n_checks": len(checks), "n_failed": out["n_failed"],
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)} of {len(tests)}",
                      "benign_accepted": f"{sum(x['accepted'] for x in benign)} of {len(benign)}", "seconds": out["seconds"]}))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])


if __name__ == "__main__":
    main()
