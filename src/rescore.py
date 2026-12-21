"""Independent scorer for Table 5 of DafnyCert (weak is the positive class).

A system's answer for a method is one of sure_weak, possible_weak, sure_strong, possible_strong or
None (unanswered). 'sure' is a certified answer (Cert. columns), 'possible' a heuristic one (Heur.).
An unanswered method counts as FP when the certified truth is strong and as FN when it is weak, so
MCC 'all' is computed over every method; MCC 'clean' only over the methods every system answers.
"""
import math

ANSWERS = {"sure_weak", "possible_weak", "sure_strong", "possible_strong"}


def mcc(tp, fp, tn, fn):
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return (tp * tn - fp * fn) / den if den else 0.0


def score(answers, truth, subset=None):
    """answers, truth: dicts keyed by method id; truth values 'weak' or 'strong'."""
    keys = sorted(truth) if subset is None else sorted(subset)
    row = {"weak_cert": 0, "weak_heur": 0, "strong_cert": 0, "strong_heur": 0,
           "tp": 0, "fp": 0, "tn": 0, "fn": 0, "unk_fp": 0, "unk_fn": 0, "n": len(keys)}
    for k in keys:
        a, t = answers.get(k), truth[k]
        if a not in ANSWERS:
            row["unk_fp" if t == "strong" else "unk_fn"] += 1
            continue
        side = "weak" if a.endswith("weak") else "strong"
        row[f"{side}_{'cert' if a.startswith('sure') else 'heur'}"] += 1
        if side == "weak":
            row["tp" if t == "weak" else "fp"] += 1
        else:
            row["tn" if t == "strong" else "fn"] += 1
    row["mcc"] = mcc(row["tp"], row["fp"] + row["unk_fp"], row["tn"], row["fn"] + row["unk_fn"])
    return row


def clean_subset(systems, truth):
    return {k for k in truth if all(s.get(k) in ANSWERS for s in systems)}
