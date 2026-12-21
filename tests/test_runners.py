import importlib.util
import os
import sys

import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PKG, "scripts", f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ext = load("run_extension")
base = load("run_baseline")


def test_outcome_rules():
    assert ext.classify(10, 40, 27, 20) == "O1"
    assert ext.classify(0, 60, 27, 20) == "inconclusive"
    assert ext.classify(2, 15, 27, 12) == "O2"
    assert ext.classify(0, 0, 27, 12) == "O3"
    assert ext.classify(30, 50, 27, 12) == "O4"


def test_reachable_needs_inputs_and_alive_mutants():
    ok = {"status": "success", "admissible_inputs": 200, "baseline_empty": False, "num_alive": 4}
    assert ext.reachable(ok)
    assert not ext.reachable(dict(ok, num_alive=0))
    assert not ext.reachable(dict(ok, admissible_inputs=0))
    assert not ext.reachable(dict(ok, baseline_empty=True))
    assert not ext.reachable(None)


@pytest.mark.parametrize("mod", [ext, base])
def test_runners_refuse_a_broken_seal(mod, monkeypatch):
    monkeypatch.setattr(mod.integrity, "check_seal", lambda pkg: ["changed: PROTOCOL.md"])
    monkeypatch.setattr(sys, "argv", ["x", "trial"])
    with pytest.raises(SystemExit, match="seal broken"):
        mod.main()


@pytest.mark.parametrize("mod,sub", [(ext, "extension"), (base, "baseline")])
def test_runners_refuse_to_overwrite(mod, sub, monkeypatch, tmp_path):
    monkeypatch.setattr(mod.integrity, "check_seal", lambda pkg: [])
    monkeypatch.setattr(mod, "PKG", str(tmp_path))
    (tmp_path / "results" / sub / "trial").mkdir(parents=True)
    monkeypatch.setattr(sys, "argv", ["x", "trial"])
    with pytest.raises(SystemExit, match="never overwritten"):
        mod.main()


def test_baseline_compare_flags_any_difference():
    rows = {k: dict(v) for k, v in base.REPORTED.items()}
    ours = {"rows": rows, "clean_subset": 3570}
    assert base.compare(ours) == []
    rows["DafnyCert"]["fn"] = 20
    assert base.compare(ours)[0]["field"] == "fn"
