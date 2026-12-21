"""Second implementation of the Table 5 (RQ1) re-score. Imports nothing from src/ or scripts/.

From the paper's metric definition: weak is the positive class; a method's answer is sure_weak,
possible_weak, sure_strong or possible_strong ('sure' = Cert. column, 'possible' = Heur. column) or
unanswered. An unanswered method is an error: FP if the certificate says strong, FN if weak, so the
'all' MCC uses FP + unanswered-strong and FN + unanswered-weak. The 'clean' MCC is over the methods
that all three systems answer. Truth comes from the certificate file names
(<stem>__<method>__witness_weak.dfy or __proved_strong.dfy) in the seven corpus folders.

Usage: python validate/validate_table5.py <table5.json> <out validation.json>
"""
import copy
import hashlib
import json
import math
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "datasets",
                  "zenodo-23326759-dafnycert", "image", "rootfs", "workspace")
FOLDERS = ["dafny_synthesis__RQ1-GPT4", "dafny_synthesis__RQ2-GPT4", "dafny_synthesis__RQ3-GPT4",
           "dafny_synthesis__RQ3-PaLM2", "veribench_Easy", "veribench_Hard", "veribench_Medium"]
RUNS = {"DafnyCert": "dafnycert_20261004T081803", "VEB-Check": "veriequiv_original_20261004T081813",
        "ProofPulse": "proofPulse_20261004T081811"}
# paper Table 5, as printed
PAPER = {"DafnyCert": {"tp": 3286, "fp": 61, "tn": 526, "fn": 21, "unk_fn": 16, "mcc": 0.9004, "mcc_clean": 0.9226},
         "VEB-Check": {"tp": 3087, "fp": 108, "tn": 453, "fn": 0, "unk_fp": 26, "unk_fn": 236, "mcc": 0.6569, "mcc_clean": 0.8837},
         "ProofPulse": {"tp": 2873, "fp": 167, "tn": 412, "fn": 393, "unk_fp": 8, "unk_fn": 57, "mcc": 0.4881, "mcc_clean": 0.5228}}
PAPER_CLEAN = 3570
VALID = ("sure_weak", "possible_weak", "sure_strong", "possible_strong")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_raw():
    truth = {}
    for f in FOLDERS:
        for name in os.listdir(os.path.join(WS, "dataset", "spec_certificates", f)):
            if name.endswith(".dfy"):
                stem, method, kind = name[:-4].split("__")
                truth[(f"{f}/{stem}.dfy", method)] = {"witness_weak": True, "proved_strong": False}[kind]
    runs = {}
    for sysname, run in RUNS.items():
        path = os.path.join(WS, "results", run, f"{run}.json")
        ans = {}
        for r in json.load(open(path))["results"]:
            key = (r["relativePath"], r["method"])
            if key in ans:
                raise ValueError(f"{sysname}: two answers for {key}")
            ans[key] = r.get("confidenceClassification")
        runs[sysname] = ans
    return {"truth": truth, "runs": runs}


def phi(tp, fp, tn, fn):
    d = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    return (tp * tn - fp * fn) / math.sqrt(d) if d else 0.0


def confusion(ans, truth, keys):
    c = dict.fromkeys(("weak_cert", "weak_heur", "strong_cert", "strong_heur", "tp", "fp", "tn", "fn", "unk_fp", "unk_fn"), 0)
    for k in keys:
        a, weak = ans.get(k), truth[k]
        if a not in VALID:
            c["unk_fn" if weak else "unk_fp"] += 1
            continue
        says_weak = a in ("sure_weak", "possible_weak")
        c[("weak_" if says_weak else "strong_") + ("cert" if a.startswith("sure_") else "heur")] += 1
        c[("tp" if weak else "fp") if says_weak else ("fn" if weak else "tn")] += 1
    c["n"] = len(keys)
    c["mcc"] = phi(c["tp"], c["fp"] + c["unk_fp"], c["tn"], c["fn"] + c["unk_fn"])
    return c


def recompute(raw):
    truth, runs = raw["truth"], raw["runs"]
    clean = [k for k in truth if all(runs[s].get(k) in VALID for s in runs)]
    rows = {}
    for s, ans in runs.items():
        row = confusion(ans, truth, list(truth))
        row["mcc_clean"] = confusion(ans, truth, clean)["mcc"]
        row["missing_from_run"] = sum(k not in ans for k in truth)
        rows[s] = row
    return {"n_truth": len(truth), "truth_weak": sum(truth.values()), "clean_subset": len(clean), "rows": rows}


def check(record, got):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
    for k in ("n_truth", "truth_weak", "clean_subset"):
        add(f"{k} recomputed", record.get(k) == got[k], f"{got[k]} vs {record.get(k)}")
    add("same systems", sorted(record.get("rows", {})) == sorted(got["rows"]))
    for s, row in got["rows"].items():
        rr = record.get("rows", {}).get(s, {})
        for k, v in row.items():
            ok = math.isclose(v, rr.get(k, float("nan")), abs_tol=1e-12) if isinstance(v, float) else rr.get(k) == v
            add(f"{s} {k} recomputed", ok, f"{v} vs {rr.get(k)}")
    add("identity: tp+fp+tn+fn+unk = n_truth for every system",
        all(sum(r[k] for k in ("tp", "fp", "tn", "fn", "unk_fp", "unk_fn")) == got["n_truth"] for r in got["rows"].values()))
    add("identity: cert+heur columns = answered for every system",
        all(r["weak_cert"] + r["weak_heur"] + r["strong_cert"] + r["strong_heur"] == r["tp"] + r["fp"] + r["tn"] + r["fn"]
            for r in got["rows"].values()))
    # the record's list of differences from the paper must be exactly what the recomputation finds
    found = []
    for s, rep in PAPER.items():
        for k, v in rep.items():
            g = round(got["rows"][s][k], 4) if k.startswith("mcc") else got["rows"][s][k]
            if g != v:
                found.append((s, k))
    if got["clean_subset"] != PAPER_CLEAN:
        found.append((None, "clean_subset"))
    listed = [(d.get("system"), d["field"]) for d in record.get("differences_from_paper", [])]
    add("record's differences from the paper match the recomputation", sorted(map(str, listed)) == sorted(map(str, found)),
        f"recomputed {found}")
    return checks, found


def main():
    rec_path, out = sys.argv[1], sys.argv[2]
    if os.path.exists(out):
        sys.exit(f"refusing to overwrite {out}")
    record = json.load(open(rec_path))
    raw = read_raw()
    got = recompute(raw)
    checks, found = check(record, got)

    def caught(rec, r=None):
        return [c["name"] for c in check(rec, got if r is None else recompute(r))[0] if not c["ok"]]
    tests = []

    def mut(name, fn, on_raw=False):
        if on_raw:
            r = {"truth": dict(raw["truth"]), "runs": {s: dict(a) for s, a in raw["runs"].items()}}
            fn(r)
            c = caught(record, r)
        else:
            r = copy.deepcopy(record)
            fn(r)
            c = caught(r)
        tests.append({"name": name, "target": "raw inputs" if on_raw else "record", "rejected": bool(c), "caught_by": c[:4]})

    def swap_rows(r):
        r["rows"]["DafnyCert"], r["rows"]["ProofPulse"] = r["rows"]["ProofPulse"], r["rows"]["DafnyCert"]
    mut("reorder: DafnyCert and ProofPulse rows swapped", swap_rows)
    mut("score change: DafnyCert MCC plus 0.0001", lambda r: r["rows"]["DafnyCert"].__setitem__("mcc", r["rows"]["DafnyCert"]["mcc"] + 1e-4))
    mut("count change: VEB-Check tp minus 1", lambda r: r["rows"]["VEB-Check"].__setitem__("tp", r["rows"]["VEB-Check"]["tp"] - 1))
    mut("membership change: clean subset 3578 to 3570", lambda r: r.__setitem__("clean_subset", 3570))
    mut("membership change: one paper difference dropped from the record", lambda r: r["differences_from_paper"].pop())

    def flip(r):
        k = sorted(r["truth"])[0]
        r["truth"][k] = not r["truth"][k]
    mut("label flip: one certificate label flipped", flip, on_raw=True)

    def drop(r):
        k = sorted(r["truth"])[0]
        del r["truth"][k]
    mut("membership change: one certificate removed", drop, on_raw=True)

    def answer_flip(r):
        a = r["runs"]["DafnyCert"]
        k = next(k for k in sorted(a) if a[k] == "sure_weak")
        a[k] = "sure_strong"
    mut("label flip: one DafnyCert answer sure_weak to sure_strong", answer_flip, on_raw=True)
    benign = [{"name": "JSON round trip", "accepted": not caught(json.loads(json.dumps(record)))}]
    passed = all(c["ok"] for c in checks) and all(t["rejected"] for t in tests) and all(b["accepted"] for b in benign)
    res = {"validator": "validate/validate_table5.py", "record": os.path.relpath(os.path.abspath(rec_path), PKG),
           "inputs": {os.path.relpath(os.path.abspath(rec_path), PKG): sha(rec_path),
                      **{f"results/{run}/{run}.json (artifact)": sha(os.path.join(WS, "results", run, f"{run}.json")) for run in RUNS.values()},
                      "certificate files in 7 corpus folders": len(raw["truth"])},
           "passed": passed, "n_checks": len(checks), "n_failed": sum(not c["ok"] for c in checks), "checks": checks,
           "corruption_tests": tests, "benign_controls": benign,
           "recomputed": {"primary_endpoint": {s: got["rows"][s]["mcc"] for s in got["rows"]}, "clean_subset": got["clean_subset"],
                          "n_truth": got["n_truth"], "differences_from_paper": [f"{s or 'corpus'} {k}" for s, k in found]},
           "notes": ["The validation tests that the record is a faithful computation from the shipped runs. Differences from the "
                     "printed Table 5 (clean subset 3,578 against 3,570, ProofPulse clean MCC 0.5230 against 0.5228) are "
                     "reproduced here, not explained; their cause is not tested by this validator."]}
    with open(out, "x") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps({"passed": passed, "n_checks": len(checks), "n_failed": res["n_failed"],
                      "corruptions_rejected": f"{sum(t['rejected'] for t in tests)} of {len(tests)}",
                      "paper_differences": res["recomputed"]["differences_from_paper"]}))
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])


if __name__ == "__main__":
    main()
