"""Tests for the training pipeline: config, signals, rules, lock guard, and a synthetic end-to-end run."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

import conftest  # noqa: F401
from helpers import make_mat5
from p5 import config as pconfig
from p5 import lock as plock
from p5 import rules as prules
from p5 import signals as psig

LEADS_PTB = ["I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6"]
LEADS_CHAP = ["I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6"]


def _hea(name: str, fs: int, n: int, leads: list[str], fname: str) -> str:
    lines = [f"{name} {len(leads)} {fs} {n}"]
    lines += [f"{fname} 16 1000/mV 16 0 0 0 0 {ld}" for ld in leads]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ config

def test_config_loads_and_grid():
    cfg = pconfig.load_config()
    g = pconfig.threshold_grid(cfg)
    assert len(g) == 60 and g[0] == 0.99 and g[-1] == 0.40
    assert len(cfg.file_sha256) == 64 and cfg["ensembles"]["A"]["seeds"] == [0, 1, 2, 3, 4]


# ------------------------------------------------------------------ signals

def test_ptbxl_reader_reorders_leads():
    n = 1000
    data = np.stack([np.full(n, i, dtype="<i2") for i in range(12)], axis=1)  # column i holds value i
    leads = LEADS_PTB[::-1]  # reversed order in header
    rec = psig.read_ptbxl(_hea("00001_lr", 100, n, leads, "00001_lr.dat"), data.tobytes())
    # canonical lead I is the last stored column (value 11)
    assert rec.data.shape == (12, n)
    assert rec.data[0, 0] == 11 and rec.data[11, 0] == 0


def test_chapman_reader_resamples_and_zscores():
    t = np.arange(5000) / 500.0
    arr = np.stack([(1000 * np.sin(2 * np.pi * (1 + i) * t)).astype("<i2") for i in range(12)])
    rec = psig.read_chapman(_hea("JS00001", 500, 5000, LEADS_CHAP, "JS00001.mat"), make_mat5(arr))
    assert rec.data.shape == (12, 5000)
    pre = psig.preprocess(rec)
    assert pre.x.shape == (12, 1000) and pre.x.dtype == np.float32
    assert np.allclose(pre.x.mean(axis=1), 0, atol=1e-5) and np.allclose(pre.x.std(axis=1), 1, atol=1e-3)


def test_missing_lead_and_malformed_header_rejected():
    n = 1000
    data = np.zeros((n, 11), dtype="<i2")
    try:
        psig.read_ptbxl(_hea("x", 100, n, LEADS_PTB[1:], "x.dat"), data.tobytes())
        raise AssertionError("expected SignalError")
    except psig.SignalError:
        pass
    bad = "JS01052 12 500 500000/mV 16 0 15 31255 0 I\nJS01052.mat 16+24 1000/mV 16 0 0 -4430 0 II\n"
    try:
        psig.read_chapman(bad, b"")
        raise AssertionError("expected SignalError")
    except psig.SignalError:
        pass


def test_flat_lead_zeroed_and_nonfinite_rejected():
    x = np.random.default_rng(0).normal(size=(12, 1000))
    x[3] = 5.0
    pre = psig.zscore(x)
    assert pre.flat_leads == 1 and np.all(pre.x[3] == 0)
    x[0, 0] = np.nan
    try:
        psig.zscore(x)
        raise AssertionError("expected SignalError")
    except psig.SignalError:
        pass


# ------------------------------------------------------------------ rules

def _scores(n: int, seed: int, err_scale: float):
    rng = np.random.default_rng(seed)
    s = 1 - 0.6 * rng.beta(0.4, 4, n)
    correct = rng.random(n) > err_scale * (1 - s) * 2
    return s, correct


def test_cp_upper_matches_known_values():
    assert prules.cp_upper(0, 10, 0.90) > 0.2  # 1 - 0.1**(1/10) = 0.2057
    assert abs(prules.cp_upper(0, 10, 0.90) - (1 - 0.1 ** 0.1)) < 1e-9
    assert prules.cp_upper(5, 5, 0.9) == 1.0


def test_grid_rule_outcomes():
    grid = [round(0.99 - 0.01 * i, 2) for i in range(60)]
    s = np.concatenate([np.full(300, 0.999), np.linspace(0.989, 0.41, 1700)])  # 300 above the strictest value
    perfect = np.ones(2000, bool)
    assert prules.fit_grid_rule(s, perfect, grid, 0.05, "c", 100, 0.9).outcome == prules.NOT_BINDING
    few = np.linspace(0.5, 0.41, 2000)  # nothing above 0.99
    assert prules.fit_grid_rule(few, perfect, grid, 0.05, "c", 100, 0.9).outcome == prules.ATTAIN_FAIL
    wrong_low = s >= 0.8  # all errors below 0.8
    f = prules.fit_grid_rule(s, wrong_low, grid, 0.05, "b", 100, 0.9)
    assert f.outcome == prules.BINDING and 0.70 <= f.threshold <= 0.80


def test_patient_subsample_deterministic_one_per_patient():
    rid = np.array([str(i) for i in range(1, 11)])
    pid = np.array(["3", "1", "1", "2", "3", "3", "10", "2", "1", "4"])
    a = prules.patient_subsample(rid, pid, 4000)
    b = prules.patient_subsample(rid, pid, 4000)
    assert np.array_equal(a, b) and len(a) == 5
    assert sorted(pid[a].tolist(), key=int) == ["1", "2", "3", "4", "10"]


def test_ladder_steps_to_two_percent_when_not_binding():
    cfg = pconfig.load_config()
    n = 3000
    s = np.concatenate([np.full(400, 0.999), np.linspace(0.989, 0.405, n - 400)])
    correct = np.ones(n, bool)
    correct[s < 0.62] = np.arange((s < 0.62).sum()) % 10 != 0  # ~3% overall error, all in the low tail
    rid = np.array([str(i) for i in range(n)])
    res = prules.fit_all(s, correct, rid, rid, cfg)
    assert res["ladder"][0]["rule_c"]["outcome"] == prules.NOT_BINDING
    assert res["alpha"] == 0.02 and res["Y_points"] == 0.8 and res["h2_status"] == "estimable"


# ------------------------------------------------------------------ lock guard

def test_lock_guard_blocks_held_out_until_locked():
    with tempfile.TemporaryDirectory() as d:
        ld = Path(d) / "lock"
        for split in ("ptbxl_test", "chapman", "chapman_flutter", "anything_else"):
            try:
                plock.require_lock(split, ld, check_tag=False)
                raise AssertionError(f"expected LockError for {split}")
            except plock.LockError:
                pass
        plock.require_lock("ptbxl_rulefit", ld)  # open split
        try:
            plock.write_lock(1, [], "t", ld, require_clean_git=False, enforce_coverage=False)
            raise AssertionError("empty lock must be refused")
        except plock.LockError:
            pass
        f = Path(d) / "w.pt"
        f.write_bytes(b"weights")
        try:
            plock.write_lock(1, [f], "t", ld, require_clean_git=False)  # coverage enforced
            raise AssertionError("incomplete lock must be refused")
        except plock.LockError:
            pass
        plock.write_lock(1, [f], "p5-lock1-test", ld, require_clean_git=False, enforce_coverage=False)
        plock.require_lock("ptbxl_test", ld, check_tag=False)
        try:
            plock.require_lock("ptbxl_test", ld)  # tag does not exist
            raise AssertionError("missing tag must fail")
        except plock.LockError:
            pass
        for split in ("chapman", "chapman_flutter"):
            try:
                plock.require_lock(split, ld, check_tag=False)
                raise AssertionError("chapman needs lock 2")
            except plock.LockError:
                pass
        f.write_bytes(b"changed")
        try:
            plock.require_lock("ptbxl_test", ld, check_tag=False)
            raise AssertionError("tampered file must fail")
        except plock.LockError:
            pass


def test_required_lock_files_include_code_and_note():
    req = plock.required_files(1)
    assert "prereg/preregistration_note_v1.0_FROZEN.md" in req and "src/p5/rules.py" in req


def test_pinned_inputs_match():
    pconfig.verify_pinned_inputs(pconfig.load_config())


# ------------------------------------------------------------------ end to end (synthetic, smoke)

def _synthetic_split(n: int, seed: int, n_patients: int | None = None):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 5, n)
    t = np.arange(1000) / 100.0
    x = np.empty((n, 12, 1000), np.float32)
    for i in range(n):
        f = 0.8 + 0.5 * y[i]
        sig = np.sin(2 * np.pi * f * t)[None, :] + 0.8 * rng.normal(size=(12, 1000))
        x[i] = psig.zscore(sig).x
    pids = rng.integers(0, n_patients or n, n)
    return {"x": x, "y": y.astype(np.int64), "record_id": np.array([str(i + seed * 1000) for i in range(n)]),
            "patient_id": np.array([str(p) for p in pids])}


def test_end_to_end_synthetic_smoke():
    from p5 import train as ptrain
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        arr = d / "arrays"
        arr.mkdir()
        for name, n, seed in (("ptbxl_train", 200, 1), ("ptbxl_tune", 120, 2), ("ptbxl_rulefit", 300, 3)):
            np.savez(arr / f"{name}.npz", **_synthetic_split(n, seed, n_patients=n * 9 // 10))
        cfg = json.loads(pconfig.DEFAULT_CONFIG.read_text())
        cfg["search"]["n_configs"] = 2
        cfg["search"]["space"]["base_width"]["values"] = [8]
        cfg["ensembles"]["A"]["seeds"] = [0, 1, 2, 3, 4]
        cpath = d / "cfg.json"
        cpath.write_text(json.dumps(cfg))
        runs = d / "runs"
        common = ["--config", str(cpath), "--array-dir", str(arr), "--device", "cpu", "--smoke",
                  "--max-epochs", "3", "--runs-dir", str(runs), "--logs-dir", str(d / "logs")]
        assert ptrain.main(["search", *common]) == 0
        search_run = sorted(runs.iterdir())[-1]
        sel = json.loads((search_run / "search_results.json").read_text())
        assert len(sel["trials"]) == 2
        assert ptrain.main(["ensemble", "--set", "A", "--search-run", str(search_run), *common]) == 0
        ens_run = sorted(runs.iterdir())[-1]
        summ = json.loads((ens_run / "ensemble_summary.json").read_text())
        assert len(summ["members"]) == 5 and summ["temperature"] > 0
        assert summ["fold8_log_loss_tempered"] <= summ["fold8_log_loss_untempered"] + 1e-9
        scores = ens_run / "predictions" / "fold9_scores.csv"
        assert sum(1 for _ in open(scores)) == 301
        assert prules.main(["--scores", str(scores), "--config", str(cpath), "--smoke", "--runs-dir", str(runs), "--logs-dir", str(d / "logs")]) == 0
        rules_run = sorted(runs.iterdir())[-1]
        res = json.loads((rules_run / "rules_fold9.json").read_text())
        assert res["fold9_n_records"] == 300 and 0 < res["rule_a"]["coverage"] <= 1
        # determinism: the same ensemble twice gives identical fold-9 scores
        assert ptrain.main(["ensemble", "--set", "A", "--search-run", str(search_run), *common]) == 0
        again = sorted(p for p in runs.iterdir() if (p / "predictions").exists())[-1]
        assert (again / "predictions" / "fold9_scores.csv").read_bytes() == scores.read_bytes()


def test_ladder_not_estimable_when_never_binding():
    cfg = pconfig.load_config()
    n = 3000
    s = np.concatenate([np.full(400, 0.999), np.linspace(0.989, 0.405, n - 400)])
    correct = np.ones(n, bool)
    correct[s < 0.62] = np.arange((s < 0.62).sum()) % 30 != 0  # ~1% overall error: never binding
    rid = np.array([str(i) for i in range(n)])
    res = prules.fit_all(s, correct, rid, rid, cfg)
    assert [r["rule_c"]["outcome"] for r in res["ladder"]] == [prules.NOT_BINDING, prules.NOT_BINDING]
    assert res["h2_status"] == "not_estimable" and res["Y_points"] is None


def test_build_arrays_on_synthetic_zips():
    import pandas as pd
    from helpers import write_zip
    from p5 import build_arrays as pb
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        md = d / "manifests"
        md.mkdir()
        rng = np.random.default_rng(1)
        # PTB-XL: 4 records in rulefit (one is 'none'), one in train
        ptb, rows = {}, []
        for ecg_id, split, lab in ((1, "rulefit", "SR"), (2, "rulefit", "AFIB"), (3, "rulefit", "none"),
                                   (4, "train", "SB"), (5, "rulefit", "ST")):
            base = f"{ecg_id:05d}_lr"
            data = rng.integers(-500, 500, size=(1000, 12)).astype("<i2")
            ptb[f"ptb-xl-1.0.3/records100/00000/{base}.hea"] = _hea(base, 100, 1000, LEADS_PTB, base + ".dat")
            ptb[f"ptb-xl-1.0.3/records100/00000/{base}.dat"] = data.tobytes()
            rows.append({"ecg_id": ecg_id, "patient_id": 10 + ecg_id % 2, "age": 50, "sex": "M",
                         "strat_fold": 9, "split": split, "label_class": lab, "n_rhythm_labels": 1,
                         "excluded_other": False})
        pd.DataFrame(rows).to_csv(md / "ptbxl_manifest.csv", index=False)
        pz = write_zip(d / "ptb.zip", ptb)
        # Chapman: JS1 ok, JS2/JS3 duplicate pair (both removed), JS4 malformed header, JS5 'multi'
        chap, crows = {}, []
        for rid, lab in (("JS1", "SR"), ("JS2", "SB"), ("JS3", "SB"), ("JS4", "ST"), ("JS5", "multi")):
            arr = rng.integers(-500, 500, size=(12, 5000)).astype("<i2")
            hea = _hea(rid, 500, 5000, LEADS_CHAP, rid + ".mat")
            if rid == "JS4":
                hea = f"{rid} 12 500 500000/mV 16 0 15 31255 0 I\n"
            chap[f"WFDBRecords/01/010/{rid}.hea"] = hea
            chap[f"WFDBRecords/01/010/{rid}.mat"] = make_mat5(arr)
            crows.append({"record_id": rid, "age": 60, "sex": "F", "dx_codes": "", "label_class": lab,
                          "n_rhythm_labels": 1, "n_samples": 5000, "fs": 500, "excluded_other": 0})
        pd.DataFrame(crows).to_csv(md / "chapman_manifest.csv", index=False)
        pd.DataFrame([{"group_id": "G1", "record_id": r} for r in ("JS2", "JS3")]).to_csv(
            md / "chapman_duplicates.csv", index=False)
        cz = write_zip(d / "chap.zip", chap)
        out = d / "arrays"
        assert pb.main(["--ptbxl-zip", str(pz), "--chapman-zip", str(cz), "--manifests", str(md),
                        "--out", str(out), "--splits", "ptbxl_rulefit", "chapman",
                        "--runs-dir", str(d / "runs"), "--logs-dir", str(d / "logs")]) == 0
        z = np.load(out / "ptbxl_rulefit.npz")
        assert z["record_id"].tolist() == ["1", "2", "5"] and z["y"].tolist() == [0, 4, 2]
        assert z["x"].shape == (3, 12, 1000)
        c = np.load(out / "chapman.npz")
        assert c["record_id"].tolist() == ["JS1"] and c["x"].shape == (1, 12, 1000)
