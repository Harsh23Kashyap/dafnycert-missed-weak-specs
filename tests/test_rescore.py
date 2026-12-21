from src import rescore


def test_mcc_matches_table5_rows():
    assert round(rescore.mcc(3286, 61, 526, 37), 4) == 0.9004
    assert round(rescore.mcc(3087, 134, 453, 236), 4) == 0.6569
    assert round(rescore.mcc(2873, 175, 412, 450), 4) == 0.4881


def test_unanswered_fold_into_fp_and_fn():
    truth = {"a": "weak", "b": "strong", "c": "weak", "d": "strong"}
    answers = {"a": "sure_weak", "b": None, "c": None, "d": "possible_strong"}
    r = rescore.score(answers, truth)
    assert (r["tp"], r["fp"], r["tn"], r["fn"], r["unk_fp"], r["unk_fn"]) == (1, 0, 1, 0, 1, 1)
    assert (r["weak_cert"], r["strong_heur"]) == (1, 1)


def test_clean_subset_requires_every_system():
    truth = {"a": "weak", "b": "strong"}
    s1 = {"a": "sure_weak", "b": "sure_strong"}
    s2 = {"a": "possible_weak"}
    assert rescore.clean_subset([s1, s2], truth) == {"a"}
