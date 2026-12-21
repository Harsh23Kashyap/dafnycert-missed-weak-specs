"""Independent validator for the capture-recapture extension.

Written from PROTOCOL.md, the shipped E1 records and certificate file names, and the
published estimator formulas. It does not import any module from src/ or scripts/.

Formulas (incidence data, T occasions, Q_k = methods detected by exactly k occasions):
  Chao2, bias-corrected (Chao 1987; Chao and Chiu 2016):
      f0 = ((T-1)/T) * Q1 (Q1-1) / (2 (Q2+1))
      var = A Q1(Q1-1)/(2(Q2+1)) + A^2 Q1(2Q1-1)^2/(4(Q2+1)^2) + A^2 Q1^2 Q2 (Q1-1)^2/(4(Q2+1)^4),  A = (T-1)/T
      log-normal 95% interval for the unseen count: f0/K to f0*K, K = exp(z sqrt(log(1 + var/f0^2))),
      z the 0.975 normal quantile (1.959964); Chao's rounded 1.96 is also reported
  iChao2 (Chao et al. 2014, Biometrics 70):
      f0 + ((T-3)/(4T)) (Q3/Q4) max(Q1 - ((T-3)/(2(T-1))) Q2 Q3 / Q4, 0)
  Incidence jackknife (Burnham and Overton 1978):
      first order  Q1 (T-1)/T
      second order Q1 (2T-3)/T - Q2 (T-2)^2 / (T (T-1)), reported as max(0, .) because an unseen
      count cannot be negative; the untruncated value is kept as jack2_unseen_raw

Usage:
  python validate/validate_extension.py <extension.json> <out validation.json>
"""
import copy
import hashlib
import json
import math
import os
import random
import re
import sys
import time
from statistics import NormalDist

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "datasets",
                  "zenodo-23326759-dafnycert", "image", "rootfs", "workspace")
E1_DIR = os.path.join(WS, ".cache", "dafnycert_weak")
CERT_DIR = os.path.join(WS, "dataset", "spec_certificates")
E1_OPTIONS = "--confirm-weak --gather-timing-data"
DEPLOYED = ["AOD", "CAS", "CBE", "CES", "CIR", "COI", "INC", "LVR", "SAR", "VDL", "VER", "VSR"]
COHORTS = {
    "selection_set": ["Sample"],
    "dafny_synthesis": ["dafny_synthesis__RQ1-GPT4", "dafny_synthesis__RQ2-GPT4",
                        "dafny_synthesis__RQ3-GPT4", "dafny_synthesis__RQ3-PaLM2"],
}
PAPER = {"selection_set": {"certified_weak": 431, "detected": 404},
         "dafny_synthesis": {"certified_weak": 51, "detected": 50}}
SEEDS = [20261209, 20261210, 20261211, 20261212, 20261213]
N_BOOT = 2000
EXACT_TOL = 1e-9
# fixed before the bootstrap was computed: pooled percentiles from a separate
# implementation and random stream must agree within 1.5 methods
BOOT_TOL = 1.5
Z975 = NormalDist().inv_cdf(0.975)
OP_RE = re.compile(r"^\d+(?:-\d+)*_([A-Z]{3})_")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dir_digest(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(os.path.basename(p).encode() + b"\0" + sha256(p).encode() + b"\n")
    return h.hexdigest()


# raw inputs

def load_truth():
    """(relative_path, method) -> 'weak' | 'strong' from certificate file names."""
    truth = {}
    for cohort, folders in COHORTS.items():
        for folder in folders:
            for name in os.listdir(os.path.join(CERT_DIR, folder)):
                if not name.endswith(".dfy"):
                    continue
                stem, method, kind = name[:-4].split("__")
                label = {"witness_weak": "weak", "proved_strong": "strong"}[kind]
                key = (f"{folder}/{stem}.dfy", method)
                if key in truth:
                    raise ValueError(f"duplicate certificate {key}")
                truth[key] = {"label": label, "cohort": cohort}
    return truth


def operator_of(stem, mutant_name):
    if not mutant_name.startswith(stem + "__"):
        raise ValueError(f"mutant {mutant_name} does not belong to {stem}")
    m = OP_RE.match(mutant_name[len(stem) + 2:])
    if not m:
        raise ValueError(f"no operator code in {mutant_name}")
    return m.group(1)


def load_e1():
    """(relative_path, method) -> condensed E1 record."""
    out, files = {}, []
    for name in os.listdir(E1_DIR):
        if not name.endswith(".json"):
            continue
        path = os.path.join(E1_DIR, name)
        rec = json.load(open(path))
        if rec.get("run_options") != E1_OPTIONS:
            continue
        files.append(path)
        stem = rec["file"][:-4]
        p = rec.get("payload") or {}
        key = (rec["relative_path"], rec["method_name"])
        if key in out:
            raise ValueError(f"duplicate E1 record {key}")
        out[key] = {
            "status": rec.get("status"),
            "generated": sorted({operator_of(stem, m["name"]) for m in p.get("mutants") or []}),
            "detecting": sorted({operator_of(stem, c["mutant"]) for c in p.get("witness_candidate_checks") or []
                                 if c.get("witness_found") is True}),
            "num_alive": p.get("num_alive") or 0,
            "baseline_size": p.get("witness_baseline_size") or 0,
            "baseline_empty": p.get("witness_baseline_empty"),
        }
    return out, files


# estimators

def estimates(T, freq, z=None):
    """freq: list of detection counts (k >= 1), one per detected method."""
    Q = {k: sum(1 for x in freq if x == k) for k in (1, 2, 3, 4)}
    Q1, Q2, Q3, Q4 = Q[1], Q[2], Q[3], Q[4]
    A = (T - 1) / T
    f0 = A * Q1 * (Q1 - 1) / (2 * (Q2 + 1))
    var = (A * Q1 * (Q1 - 1) / (2 * (Q2 + 1))
           + A ** 2 * Q1 * (2 * Q1 - 1) ** 2 / (4 * (Q2 + 1) ** 2)
           + A ** 2 * Q1 ** 2 * Q2 * (Q1 - 1) ** 2 / (4 * (Q2 + 1) ** 4))
    if f0 > 0:
        K = math.exp((z or Z975) * math.sqrt(math.log(1 + var / f0 ** 2)))
        lo, hi = f0 / K, f0 * K
    else:
        lo = hi = 0.0  # convention in the record when f0 = 0; checked as such
    if Q4 > 0:
        ichao = f0 + ((T - 3) / (4 * T)) * (Q3 / Q4) * max(Q1 - ((T - 3) / (2 * (T - 1))) * Q2 * Q3 / Q4, 0)
    else:
        ichao = f0
    jack1 = Q1 * (T - 1) / T
    jack2_raw = Q1 * (2 * T - 3) / T - Q2 * (T - 2) ** 2 / (T * (T - 1))
    jack2 = max(0.0, jack2_raw)
    return {"T": T, "S_obs": len(freq), "Q1": Q1, "Q2": Q2, "Q3": Q3, "Q4": Q4,
            "chao2_unseen": f0, "chao2_var": var, "chao2_lognormal_lo": lo, "chao2_lognormal_hi": hi,
            "ichao2_unseen": ichao, "jack1_unseen": jack1, "jack2_unseen": jack2,
            "jack2_unseen_raw": jack2_raw}


def score_outcome(lo, hi, M, class_a):
    if lo <= M <= hi:
        return "O1" if hi - lo <= 2 * M else "inconclusive"
    if hi < M:
        return "O2" if lo <= class_a <= hi else "O3"
    return "O4"


def recompute_cohort(cohort, truth, e1, bootstrap):
    keys = sorted(k for k, v in truth.items() if v["cohort"] == cohort)
    weak = [k for k in keys if truth[k]["label"] == "weak"]
    occasions = sorted({op for k in keys if k in e1 for op in e1[k]["generated"]})
    T = len(occasions)
    det = {k: [op for op in e1[k]["detecting"] if op in occasions] for k in keys if k in e1}
    detected = [k for k in keys if det.get(k)]
    detected_strong = [k for k in detected if truth[k]["label"] == "strong"]
    missed = [k for k in weak if not det.get(k)]

    def reachable(k):
        r = e1.get(k)
        return (r is not None and r["status"] == "success" and r["baseline_size"] > 0
                and r["baseline_empty"] is False and r["num_alive"] > 0)

    class_a = sum(1 for k in missed if reachable(k))
    est = estimates(T, [len(det[k]) for k in detected])
    out = {
        "_freq": [len(det[k]) for k in detected],
        "methods": len(keys), "files": len({k[0] for k in keys}),
        "e1_records": sum(1 for k in keys if k in e1),
        "methods_without_e1_record": sum(1 for k in keys if k not in e1),
        "certified_weak": len(weak), "detected": len(detected), "detected_strong": len(detected_strong),
        "true_missed": len(missed), "missed_reachable_class_a": class_a,
        "missed_unreachable_class_b": len(missed) - class_a,
        "operators": occasions, "missed_methods": [list(k) for k in missed],
        "all_operators": est,
        "outcome": score_outcome(est["chao2_lognormal_lo"], est["chao2_lognormal_hi"], len(missed), class_a),
    }
    out["abs_error"] = {n: abs(est[n] - len(missed)) for n in ("chao2_unseen", "ichao2_unseen", "jack1_unseen", "jack2_unseen")}
    out["abs_error"]["naive_zero"] = len(missed)
    dep_ops = [o for o in DEPLOYED if o in occasions]
    dep_det = {k: [o for o in v if o in dep_ops] for k, v in det.items()}
    dep_detected = [k for k in keys if dep_det.get(k)]
    out["deployed_12_operators"] = {
        "operators_present": dep_ops, "detected": len(dep_detected),
        "true_missed": sum(1 for k in weak if not dep_det.get(k)),
        "estimates": estimates(len(dep_ops), [len(dep_det[k]) for k in dep_detected]),
    }
    if bootstrap:
        out["bootstrap"] = cluster_bootstrap(keys, det, T)
    return out


def cluster_bootstrap(keys, det, T):
    files = sorted({k[0] for k in keys})
    idx = {f: i for i, f in enumerate(files)}
    # per file: counts of detected methods with exactly 1 and exactly 2 detecting occasions
    q1 = np.zeros(len(files))
    q2 = np.zeros(len(files))
    for k in keys:
        n = len(det.get(k, []))
        if n == 1:
            q1[idx[k[0]]] += 1
        elif n == 2:
            q2[idx[k[0]]] += 1
    A = (T - 1) / T
    chao, jack, per_seed = [], [], []
    for seed in SEEDS:
        rng = np.random.default_rng(seed + 7919)  # separate stream from any producer seed use
        draw = rng.integers(0, len(files), size=(N_BOOT, len(files)))
        Q1 = q1[draw].sum(axis=1)
        Q2 = q2[draw].sum(axis=1)
        c = A * Q1 * (Q1 - 1) / (2 * (Q2 + 1))
        j = Q1 * A
        chao.append(c)
        jack.append(j)
        per_seed.append([float(np.percentile(c, 2.5)), float(np.percentile(c, 97.5))])
    chao = np.concatenate(chao)
    jack = np.concatenate(jack)
    return {"resamples": int(chao.size),
            "chao2": [float(np.percentile(chao, 2.5)), float(np.percentile(chao, 97.5))],
            "jack1": [float(np.percentile(jack, 2.5)), float(np.percentile(jack, 97.5))],
            "chao2_per_seed": per_seed}


# comparison

def close(a, b, tol=EXACT_TOL):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol


def validate(record, truth, e1, seal_ok, bootstrap=True):
    """Return (checks, recomputed). Each check is {name, ok, detail}."""
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("seal: every sealed file matches results/freeze.json", seal_ok[0], seal_ok[1])
    rec_seeds = record.get("seeds")
    add("seeds and resamples as registered", rec_seeds == SEEDS and record.get("n_boot_per_seed") == N_BOOT,
        f"seeds={rec_seeds} n_boot={record.get('n_boot_per_seed')}")

    # split: the two cohorts are disjoint and each has its registered folders only
    sel = {k for k, v in truth.items() if v["cohort"] == "selection_set"}
    dev = {k for k, v in truth.items() if v["cohort"] == "dafny_synthesis"}
    add("split: primary and development cohorts share no method or file",
        not (sel & dev) and not ({k[0] for k in sel} & {k[0] for k in dev}),
        f"{len(sel)} primary methods, {len(dev)} development methods")

    recomputed = {}
    for cohort in COHORTS:
        r = record.get(cohort) or {}
        mine = recompute_cohort(cohort, truth, e1, bootstrap)
        recomputed[cohort] = mine
        for f in ("methods", "files", "e1_records", "methods_without_e1_record", "certified_weak", "detected",
                  "detected_strong", "true_missed", "missed_reachable_class_a", "missed_unreachable_class_b"):
            add(f"{cohort}: count {f}", r.get(f) == mine[f], f"record {r.get(f)}, recomputed {mine[f]}")
        add(f"{cohort}: occasion set", sorted(r.get("operators") or []) == mine["operators"],
            f"{len(mine['operators'])} occasions recomputed")
        rec_missed = sorted(tuple(x) for x in r.get("missed_methods") or [])
        add(f"{cohort}: missed-method membership", rec_missed == sorted(tuple(x) for x in mine["missed_methods"]),
            f"record {len(rec_missed)}, recomputed {len(mine['missed_methods'])}")
        # identities
        add(f"{cohort}: identity methods = weak + strong (strong = methods - weak)",
            r.get("methods") == sum(1 for k, v in truth.items() if v["cohort"] == cohort),
            "")
        add(f"{cohort}: identity certified_weak = detected - detected_strong + true_missed",
            r.get("certified_weak") == (r.get("detected", 0) - r.get("detected_strong", 0) + r.get("true_missed", 0)))
        add(f"{cohort}: identity class a + class b = true missed",
            r.get("missed_reachable_class_a", 0) + r.get("missed_unreachable_class_b", 0) == r.get("true_missed"))
        add(f"{cohort}: identity e1_records + without record = methods",
            r.get("e1_records", 0) + r.get("methods_without_e1_record", 0) == r.get("methods"))
        add(f"{cohort}: identity len(missed_methods) = true missed", len(rec_missed) == r.get("true_missed"))
        ra = r.get("all_operators") or {}
        add(f"{cohort}: identity T = number of occasions", ra.get("T") == len(r.get("operators") or []))
        add(f"{cohort}: identity S_obs = detected", ra.get("S_obs") == r.get("detected"))
        add(f"{cohort}: interval ordered lo <= estimate <= hi",
            (ra.get("chao2_lognormal_lo", 1) <= ra.get("chao2_unseen", 0) <= ra.get("chao2_lognormal_hi", -1))
            or (ra.get("chao2_unseen") == 0 and ra.get("chao2_lognormal_lo") == 0 == ra.get("chao2_lognormal_hi")))
        # paper numbers
        for f, v in PAPER[cohort].items():
            add(f"{cohort}: {f} equals the paper ({v})", mine[f] == v, f"recomputed {mine[f]}")
        add(f"{cohort}: runner's paper checks true", r.get("check_detected_weak_matches_paper") is True
            and r.get("check_weak_matches_paper") is True)
        # estimators
        for f, v in mine["all_operators"].items():
            if f == "jack2_unseen_raw":
                continue
            add(f"{cohort}: all_operators.{f}", close(ra.get(f), v), f"record {ra.get(f)}, recomputed {v}")
        for f, v in mine["abs_error"].items():
            add(f"{cohort}: abs_error.{f}", close((r.get("abs_error") or {}).get(f), v),
                f"record {(r.get('abs_error') or {}).get(f)}, recomputed {v}")
        add(f"{cohort}: outcome", r.get("outcome") == mine["outcome"], f"record {r.get('outcome')}, recomputed {mine['outcome']}")
        rd = r.get("deployed_12_operators") or {}
        md = mine["deployed_12_operators"]
        add(f"{cohort}: deployed operators present", rd.get("operators_present") == md["operators_present"])
        add(f"{cohort}: deployed detected and missed", rd.get("detected") == md["detected"]
            and rd.get("true_missed") == md["true_missed"], f"recomputed {md['detected']} / {md['true_missed']}")
        for f, v in md["estimates"].items():
            if f == "jack2_unseen_raw":
                continue
            add(f"{cohort}: deployed.{f}", close((rd.get("estimates") or {}).get(f), v),
                f"record {(rd.get('estimates') or {}).get(f)}, recomputed {v}")
        if bootstrap:
            b = mine["bootstrap"]
            for name, key in (("chao2", "bootstrap_chao2"), ("jack1", "bootstrap_jack1")):
                rb = r.get(key) or {}
                lo, hi = rb.get("pooled_2.5"), rb.get("pooled_97.5")
                ok = (rb.get("resamples") == b["resamples"] and len(rb.get("per_seed") or []) == len(SEEDS)
                      and close(lo, b[name][0], BOOT_TOL) and close(hi, b[name][1], BOOT_TOL))
                add(f"{cohort}: bootstrap {name} pooled percentiles within {BOOT_TOL}", ok,
                    f"record {lo} to {hi}, recomputed {b[name][0]:.3f} to {b[name][1]:.3f}")
                if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
                    add(f"{cohort}: bootstrap {name} ordered and nonnegative", 0 <= lo <= hi)
    return checks, recomputed


def seal_status(pkg, overrides=None):
    seal = json.load(open(os.path.join(pkg, "results", "freeze.json")))
    bad = []
    for rel, want in seal["files"].items():
        got = (overrides or {}).get(rel) or sha256(os.path.join(pkg, rel))
        if got != want:
            bad.append(rel)
    return (not bad and "PROTOCOL.md" in seal["files"],
            f"{len(seal['files'])} sealed files, mismatched: {bad}")


# planted corruptions

def corruption_tests(record, truth, e1, seal_ok):
    tests = []

    def run(name, rec=None, tr=None, ee=None, seal=None, expect_reject=True):
        checks, _ = validate(rec if rec is not None else record, tr if tr is not None else truth,
                             ee if ee is not None else e1, seal if seal is not None else seal_ok, bootstrap=False)
        failed = [c["name"] for c in checks if not c["ok"]]
        rejected = bool(failed)
        entry = {"name": name, "rejected": rejected, "failed_checks": failed[:6]}
        if expect_reject:
            tests.append(entry)
        else:
            entry["accepted"] = not rejected
            entry.pop("rejected")
            benign.append(entry)

    benign = []
    sel = "selection_set"

    r = copy.deepcopy(record); a = r[sel]["all_operators"]; a["Q1"], a["Q2"] = a["Q2"], a["Q1"]
    run("reorder: swap the Q1 and Q2 frequency counts", rec=r)
    r = copy.deepcopy(record); a = r[sel]["all_operators"]
    a["chao2_lognormal_lo"], a["chao2_lognormal_hi"] = a["chao2_lognormal_hi"], a["chao2_lognormal_lo"]
    run("reorder: swap the two ends of the Chao2 interval", rec=r)
    r = copy.deepcopy(record); r[sel]["missed_reachable_class_a"], r[sel]["missed_unreachable_class_b"] = \
        r[sel]["missed_unreachable_class_b"], r[sel]["missed_reachable_class_a"]
    run("reorder: swap the class (a) and class (b) counts", rec=r)
    r = copy.deepcopy(record); r[sel]["all_operators"]["chao2_unseen"] += 0.01
    run("score change: Chao2 point estimate +0.01", rec=r)
    r = copy.deepcopy(record); r[sel]["all_operators"]["chao2_lognormal_hi"] += 2.0
    run("score change: Chao2 upper bound +2 (interval would then reach 27 only with +1.6)", rec=r)
    r = copy.deepcopy(record); r[sel]["abs_error"]["jack1_unseen"] = 3.0
    run("score change: jackknife-1 absolute error set to 3", rec=r)
    r = copy.deepcopy(record); r[sel]["deployed_12_operators"]["estimates"]["chao2_unseen"] = 27.0
    run("score change: deployed Chao2 set to the true 27", rec=r)
    r = copy.deepcopy(record); r[sel]["missed_methods"] = r[sel]["missed_methods"][1:]
    run("membership change: one missed method removed from the list", rec=r)
    r = copy.deepcopy(record)
    det_key = next(k for k in sorted(e1) if truth.get(k, {}).get("cohort") == sel and e1[k]["detecting"])
    r[sel]["missed_methods"][0] = list(det_key)
    run("membership change: a missed method replaced by a detected one", rec=r)
    r = copy.deepcopy(record); r[sel]["operators"] = r[sel]["operators"][:-1]
    run("membership change: one occasion dropped from the operator list", rec=r)
    r = copy.deepcopy(record); r[sel]["outcome"] = "O1"
    run("label flip: outcome O2 relabelled O1", rec=r)
    r = copy.deepcopy(record); r[sel]["detected"] += 1
    run("count change: detected 404 to 405", rec=r)

    # raw-input corruptions: the untouched record must no longer match
    t = copy.deepcopy(truth)
    k_flip = next(k for k in sorted(t) if t[k]["cohort"] == sel and t[k]["label"] == "weak" and k in e1 and e1[k]["detecting"])
    t[k_flip]["label"] = "strong"
    run("label flip (raw): one detected certified-weak method relabelled strong", tr=t)
    t = copy.deepcopy(truth)
    k_flip2 = next(k for k in sorted(t) if t[k]["cohort"] == sel and t[k]["label"] == "strong")
    t[k_flip2]["label"] = "weak"
    run("label flip (raw): one certified-strong method relabelled weak", tr=t)
    ee = copy.deepcopy(e1)
    k_drop = next(k for k in sorted(ee) if truth.get(k, {}).get("cohort") == sel and ee[k]["detecting"])
    del ee[k_drop]
    run("membership change (raw): one E1 record dropped", ee=ee)
    t = copy.deepcopy(truth)
    k_move = next(k for k in sorted(t) if t[k]["cohort"] == sel)
    t[k_move]["cohort"] = "dafny_synthesis"
    run("split change (raw): one primary method moved to the development cohort", tr=t)
    ee = copy.deepcopy(e1)
    singles = [k for k in sorted(ee) if truth.get(k, {}).get("cohort") == sel and len(ee[k]["detecting"]) == 1]
    ee[singles[0]]["detecting"] = []
    run("score change (raw): witness_found cleared on a singly detected method", ee=ee)
    ee = copy.deepcopy(e1)
    keys = [k for k in sorted(ee) if truth.get(k, {}).get("cohort") == sel]
    k1 = next(k for k in keys if len(ee[k]["detecting"]) == 1)
    k2 = next(k for k in keys if not ee[k]["detecting"] and truth[k]["label"] == "weak")
    ee[k1], ee[k2] = ee[k2], ee[k1]
    run("reorder (raw): E1 records of a detected and a missed method swapped", ee=ee)
    run("hash: one sealed file altered (PROTOCOL.md digest changed)",
        seal=seal_status(PKG, {"PROTOCOL.md": "0" * 64}))

    # benign controls: these must be accepted
    r = copy.deepcopy(record); random.Random(1).shuffle(r[sel]["missed_methods"])
    random.Random(2).shuffle(r[sel]["operators"])
    run("benign: missed-method list and operator list shuffled", rec=r, expect_reject=False)
    r = copy.deepcopy(record); r["started"] = "2000-01-01T00:00:00+0000"
    run("benign: timestamp changed", rec=r, expect_reject=False)
    return tests, benign


def _freq(recomputed, cohort):
    return recomputed[cohort]["_freq"]


def main():
    rec_path, out_path = sys.argv[1], sys.argv[2]
    if os.path.exists(out_path):
        sys.exit(f"refusing to overwrite {out_path}")
    t0 = time.time()
    record = json.load(open(rec_path))
    truth = load_truth()
    e1, e1_files = load_e1()
    cert_files = [os.path.join(CERT_DIR, f, n) for fs in COHORTS.values() for f in fs
                  for n in os.listdir(os.path.join(CERT_DIR, f)) if n.endswith(".dfy")]
    seal_ok = seal_status(PKG)
    checks, recomputed = validate(record, truth, e1, seal_ok, bootstrap=True)
    receipt = os.path.join(os.path.dirname(os.path.dirname(rec_path)), "receipts",
                           os.path.basename(os.path.dirname(rec_path)) + ".json.gz")
    if os.path.exists(receipt):
        import gzip
        rc = json.loads(gzip.open(receipt).read())
        summary = json.loads(rc["stdout"].strip().splitlines()[-1])
        checks.append({"name": "receipt: exit 0 and outcomes match the record",
                       "ok": rc["returncode"] == 0 and summary.get("selection_set") == record["selection_set"]["outcome"]
                       and summary.get("dafny_synthesis") == record["dafny_synthesis"]["outcome"],
                       "detail": os.path.relpath(receipt, PKG)})
    tests, benign = corruption_tests(record, truth, e1, seal_ok)
    sel = recomputed["selection_set"]
    out = {
        "validator": os.path.relpath(os.path.abspath(__file__), PKG),
        "record": os.path.relpath(os.path.abspath(rec_path), PKG),
        "inputs": {
            os.path.relpath(os.path.abspath(rec_path), PKG): sha256(rec_path),
            "PROTOCOL.md": sha256(os.path.join(PKG, "PROTOCOL.md")),
            "results/freeze.json": sha256(os.path.join(PKG, "results", "freeze.json")),
            f"E1 records ({len(e1_files)} files, run_options '{E1_OPTIONS}'), digest of sorted name+sha256": dir_digest(e1_files),
            f"certificate file names ({len(cert_files)} files in 5 folders), digest": dir_digest(cert_files),
        },
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests) and all(b["accepted"] for b in benign),
        "n_checks": len(checks),
        "n_failed": sum(1 for c in checks if not c["ok"]),
        "checks": checks,
        "corruption_tests": tests,
        "benign_controls": benign,
        "recomputed": {
            "primary_endpoint": {
                "chao2_unseen": sel["all_operators"]["chao2_unseen"],
                "chao2_lognormal_95": [sel["all_operators"]["chao2_lognormal_lo"], sel["all_operators"]["chao2_lognormal_hi"]],
                "true_missed": sel["true_missed"], "class_a": sel["missed_reachable_class_a"], "outcome": sel["outcome"],
            },
            "selection_set_bootstrap": sel["bootstrap"],
            "dafny_synthesis_bootstrap": recomputed["dafny_synthesis"]["bootstrap"],
            "dafny_synthesis_outcome": recomputed["dafny_synthesis"]["outcome"],
        },
        "conventions_found": {
            "lognormal_quantile": {
                "finding": "The record's Chao2 bounds use the exact 0.975 normal quantile, not Chao's rounded 1.96. "
                           "A first validator dry run (scratch file, not a record) used 1.96 and differed in the 5th significant digit.",
                "selection_set_bounds_with_1.96": [
                    estimates(sel["all_operators"]["T"], _freq(recomputed, "selection_set"), z=1.96)["chao2_lognormal_lo"],
                    estimates(sel["all_operators"]["T"], _freq(recomputed, "selection_set"), z=1.96)["chao2_lognormal_hi"]],
                "outcome_with_1.96": score_outcome(
                    *[estimates(sel["all_operators"]["T"], _freq(recomputed, "selection_set"), z=1.96)[f]
                      for f in ("chao2_lognormal_lo", "chao2_lognormal_hi")],
                    sel["true_missed"], sel["missed_reachable_class_a"]),
            },
            "jackknife2_truncation": {
                "finding": "The record truncates a negative second-order jackknife at 0; PROTOCOL.md does not state this. "
                           "It matters only on the development-exposed Dafny-Synthesis cohort.",
                "dafny_synthesis_jack2_raw": recomputed["dafny_synthesis"]["all_operators"]["jack2_unseen_raw"],
                "dafny_synthesis_abs_error_raw": abs(recomputed["dafny_synthesis"]["all_operators"]["jack2_unseen_raw"]
                                                    - recomputed["dafny_synthesis"]["true_missed"]),
                "selection_set_jack2_raw": sel["all_operators"]["jack2_unseen_raw"],
            },
        },
        "tolerances": {"deterministic fields": EXACT_TOL, "bootstrap pooled percentiles (methods)": BOOT_TOL},
        "notes": [
            "Bootstrap uses its own random stream (seed + 7919) and keeps T fixed at the cohort's occasion count; "
            "it is compared within the tolerance fixed above, not exactly.",
            "When the Chao2 point estimate is 0 the record reports the interval as 0 to 0; the validator applies the same convention.",
            "Class (a) is recomputed as: E1 record present, status success, witness_baseline_size > 0, "
            "witness_baseline_empty false, num_alive > 0.",
        ],
        "seconds": round(time.time() - t0, 1),
    }
    with open(out_path, "x") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"passed": out["passed"], "n_checks": out["n_checks"], "n_failed": out["n_failed"],
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)}/{len(tests)}",
                      "benign_accepted": f"{sum(b['accepted'] for b in benign)}/{len(benign)}"}))


if __name__ == "__main__":
    main()
