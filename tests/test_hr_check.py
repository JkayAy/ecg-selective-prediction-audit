import csv
import json
import tempfile
from pathlib import Path

import numpy as np

from helpers import make_mat5, write_zip
from p5 import hr_check


def synth(hr, fs, dur=10.0, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(dur * fs)) / fs
    x = np.zeros_like(t)
    for c in np.arange(0.4, dur, 60.0 / hr):
        x += np.exp(-0.5 * ((t - c) / 0.012) ** 2)
    x += 0.5 * np.sin(2 * np.pi * 0.3 * t) + 0.03 * rng.standard_normal(t.size)
    return x


def test_rates_recovered_within_5pct():
    for fs in (500, 100):
        for hr in (45, 75, 130):
            r = hr_check.heart_rate(synth(hr, fs), fs)
            assert abs(r["hr_bpm"] - hr) / hr < 0.05, (fs, hr, r)
            assert r["quality_ok"], (fs, hr, r)


def test_flat_signal_flagged():
    for x in (np.zeros(5000), np.full(5000, 17.0)):
        r = hr_check.heart_rate(x, 500)
        assert r["quality_ok"] is False and r["n_peaks"] < 4


def _wfdb(sig12, name="00001_lr", fs=100):
    n = sig12.shape[0]
    hea = f"{name} 12 {fs} {n}\n" + "".join(
        f"{name}.dat 16 1000.0(0)/mV 16 0 0 0 0 {l}\n" for l in
        ["I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6"])
    return hea, sig12.astype("<i2").tobytes()


def test_wfdb16_reader_and_zip_pipeline():
    n = 1000
    sig = np.zeros((n, 12), dtype=np.int16)
    sig[:, 1] = np.round(synth(75, 100, 10.0) * 500).astype(np.int16)
    sig[:, 0] = 7  # other channel must not be read
    hea, dat = _wfdb(sig)
    fs, x = hr_check.read_wfdb16(hea, dat, channel=1)
    assert fs == 100 and x.shape == (n,) and (x == sig[:, 1]).all()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        z = write_zip(d / "p.zip", {"ptb/records100/00000/00001_lr.hea": hea,
                                    "ptb/records100/00000/00001_lr.dat": dat})
        rows, info = hr_check.run_ptbxl(str(z), {"SR": ["1", "2"]}, 5, None, np.random.default_rng(0))
        assert info["missing_in_zip"] == 1 and len(rows) == 1
        assert abs(rows[0]["hr_bpm"] - 75) < 4 and rows[0]["quality_ok"]


def test_chapman_end_to_end_with_manifests():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        sig = np.zeros((12, 5000), dtype=np.int16)
        sig[1] = np.round(synth(130, 500, 10.0) * 500).astype(np.int16)
        members = {"W/A1.mat": make_mat5(sig), "W/A2.mat": make_mat5(sig), "W/A3.mat": make_mat5(sig)}
        z = write_zip(d / "c.zip", members)
        md = d / "man"
        md.mkdir()
        (md / "chapman_manifest.csv").write_text(
            "record_id,age,sex,dx_codes,label_class,n_rhythm_labels,n_samples,fs,excluded_other\n"
            "A1,50,M,426177001,ST,1,5000,500,0\n"
            "A2,50,M,164890007,none,0,5000,500,1\n"
            "A3,50,M,426177001,ST,1,5000,500,0\n")
        (md / "chapman_duplicates.csv").write_text(
            "group_id,record_id,n_in_group,signal_sha256,hash_method,dx_codes,label_class,group_dx_conflict,group_class_conflict\n"
            "G1,A3,2,x,int16_array,426177001,ST,0,0\n")
        (md / "ptbxl_manifest.csv").write_text("ecg_id,patient_id,age,sex,strat_fold,split,label_class,n_rhythm_labels,excluded_other\n")
        summary, rid = hr_check.run_check(str(z), None, md, n=10, seed=1, runs_dir=d / "runs",
                                          logs_dir=d / "logs", hash_inputs=False, argv=["t"])
        assert rid.startswith("P5-")
        rows = list(csv.DictReader(open(md / "hr_check_records.csv")))
        assert sorted((r["record_id"], r["label_class"]) for r in rows) == [("A1", "ST"), ("A2", "none_flutter")]
        assert all(abs(float(r["hr_bpm"]) - 130) < 7 for r in rows)
        st = json.load(open(md / "hr_check_summary.json"))["results"]["chapman"]["ST"]
        assert st["n"] == 1 and st["frac_hr_gt_100"] == 1.0
        assert (d / "logs" / "provenance_log.jsonl").is_file()
