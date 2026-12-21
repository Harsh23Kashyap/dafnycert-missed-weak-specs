import math

import numpy as np

from src import capture


def matrix_from_counts(t, q, undetected=0):
    rows = []
    for k, n in q.items():
        for _ in range(n):
            r = [0] * t
            for j in range(k):
                r[j] = 1
            rows.append(r)
    rows += [[0] * t] * undetected
    return np.array(rows)


def test_frequency_counts_ignore_undetected_rows():
    m = matrix_from_counts(10, {1: 5, 2: 2, 3: 13}, undetected=7)
    t, s_obs, q = capture.frequency_counts(m)
    assert (t, s_obs, q[1], q[2], q[3]) == (10, 20, 5, 2, 13)


def test_hand_computed_values():
    m = matrix_from_counts(10, {1: 5, 2: 2, 3: 13})
    e = capture.estimate_all(m)
    assert math.isclose(e["chao2_unseen"], 0.9 * 5 * 4 / 6)
    assert math.isclose(e["jack1_unseen"], 4.5)
    assert math.isclose(e["jack2_unseen"], 5 * 17 / 10 - 2 * 64 / 90)
    lo, hi = e["chao2_lognormal_lo"], e["chao2_lognormal_hi"]
    assert 0 < lo < e["chao2_unseen"] < hi


def test_no_singletons_gives_zero_unseen():
    m = matrix_from_counts(8, {2: 4, 5: 10})
    e = capture.estimate_all(m)
    assert e["chao2_unseen"] == 0 and e["chao2_lognormal_hi"] == 0


def test_chao2_recovers_homogeneous_population():
    rng = np.random.default_rng(1)
    errs = []
    for _ in range(200):
        m = (rng.random((300, 20)) < 0.08).astype(int)
        t, s_obs, q = capture.frequency_counts(m)
        s, _, _ = capture.chao2_bc(t, s_obs, q)
        errs.append(s - 300)
    assert abs(np.mean(errs)) < 0.03 * 300


def test_ichao2_is_at_least_chao2():
    m = matrix_from_counts(12, {1: 9, 2: 4, 3: 3, 4: 1, 6: 20})
    t, s_obs, q = capture.frequency_counts(m)
    assert capture.ichao2(t, s_obs, q)[1] >= capture.chao2_bc(t, s_obs, q)[2]


def test_cluster_bootstrap_is_seeded_and_resamples_files():
    m = matrix_from_counts(10, {1: 6, 2: 3, 4: 11}, undetected=5)
    files = np.arange(len(m)) // 2
    a = capture.cluster_bootstrap(m, files, 50, seed=3)
    b = capture.cluster_bootstrap(m, files, 50, seed=3)
    assert np.array_equal(a, b) and a.std() > 0
