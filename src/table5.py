"""Re-score Table 5 from the shipped runs with the independent scorer in src/rescore.py."""
import glob
import json
import os

from src import incidence, rescore

RUNS = {
    "VEB-Check": "veriequiv_original_20261004T081813",
    "ProofPulse": "proofPulse_20261004T081811",
    "DafnyCert": "dafnycert_20261004T081803",
}
CORPUS_FOLDERS = ["dafny_synthesis__RQ1-GPT4", "dafny_synthesis__RQ2-GPT4", "dafny_synthesis__RQ3-GPT4",
                  "dafny_synthesis__RQ3-PaLM2", "veribench_Easy", "veribench_Hard", "veribench_Medium"]


def load_answers(workspace, run):
    path = glob.glob(os.path.join(workspace, "results", run, f"{run}.json"))[0]
    with open(path) as f:
        d = json.load(f)
    out = {}
    for r in d["results"]:
        key = (r["relativePath"], r["method"])
        if key in out:
            raise ValueError(f"duplicate {key} in {run}")
        c = r.get("confidenceClassification")
        out[key] = c if c in rescore.ANSWERS else None
    return out


def table5(workspace, folders=CORPUS_FOLDERS):
    truth = incidence.truth_labels(os.path.join(workspace, "dataset", "spec_certificates"), folders)
    answers = {name: load_answers(workspace, run) for name, run in RUNS.items()}
    clean = rescore.clean_subset(list(answers.values()), truth)
    rows = {}
    for name, a in answers.items():
        row = rescore.score(a, truth)
        row["mcc_clean"] = rescore.score(a, truth, subset=clean)["mcc"]
        row["missing_from_run"] = sum(1 for k in truth if k not in a)
        rows[name] = row
    return {"n_truth": len(truth), "truth_weak": sum(v == "weak" for v in truth.values()),
            "clean_subset": len(clean), "rows": rows}
