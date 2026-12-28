import csv
import json
import tempfile
from pathlib import Path

import pandas as pd

from helpers import PTBXL_RECORDS, ptbxl_zip
from p5 import audit_ptbxl
from p5.audit_ptbxl import patients_in_multiple_folds, split_for_fold


def _run(tmp: Path, records=None, extra=()):
    z = ptbxl_zip(tmp / "ptbxl.zip", records)
    argv = ["--ptbxl-zip", str(z), "--out-dir", str(tmp / "m"), "--runs-dir", str(tmp / "runs"),
            "--logs-dir", str(tmp / "logs"), *extra]
    code = audit_ptbxl.main(argv)
    summary = json.loads((tmp / "m" / "ptbxl_summary.json").read_text())
    return code, summary


def test_split_rule():
    assert [split_for_fold(f) for f in (1, 7, 8, 9, 10, 11, None)] == ["train", "train", "tune", "rulefit", "test", "unassigned", "unassigned"]


def test_manifest_and_summary_on_clean_data():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        code, s = _run(tmp)
        assert code == 0
        rows = list(csv.DictReader(open(tmp / "m" / "ptbxl_manifest.csv")))
        assert list(rows[0]) == ["ecg_id", "patient_id", "age", "sex", "strat_fold", "split",
                                 "label_class", "n_rhythm_labels", "excluded_other"]
        by_id = {int(r["ecg_id"]): r for r in rows}
        assert by_id[1]["label_class"] == "SR" and by_id[1]["split"] == "train"
        assert by_id[3]["split"] == "rulefit" and by_id[5]["split"] == "test"
        assert by_id[4]["label_class"] == "multi" and by_id[4]["n_rhythm_labels"] == "2"
        assert by_id[6]["label_class"] == "none" and by_id[6]["n_rhythm_labels"] == "0"
        assert by_id[7]["label_class"] == "none" and by_id[7]["excluded_other"] == "True"
        assert by_id[8]["label_class"] == "AFIB" and by_id[8]["excluded_other"] == "True"
        assert by_id[1]["sex"] == "M" and by_id[2]["sex"] == "F"
        assert by_id[9]["age"] == "" and by_id[9]["sex"] == ""
        assert s["n_records"] == 9 and s["n_patients"] == 9
        assert s["n_multi"] == 1 and s["n_none"] == 2
        assert s["counts_per_class_per_split"]["test"]["AFIB"] == 1
        assert s["counts_per_class_per_split"]["test"]["multi"] == 1
        assert s["counts_per_class_per_split"]["rulefit"]["ST"] == 1
        assert s["patients_in_more_than_one_fold"] == 0 and s["fold_integrity_ok"] is True
        assert s["age_missing"] == 1 and s["sex_missing"] == 1
        assert s["n_excluded_other_flagged"] == 2


def test_patient_in_two_folds_is_flagged():
    df = pd.DataFrame({"patient_id": [1, 1, 2], "strat_fold": [3, 5, 3]})
    assert patients_in_multiple_folds(df) == {"1": [3, 5]}
    clean = pd.DataFrame({"patient_id": [1, 1, 2], "strat_fold": [3, 3, 4]})
    assert patients_in_multiple_folds(clean) == {}


def test_injected_leak_in_zip_is_reported_and_fails_exit_code():
    records = list(PTBXL_RECORDS) + [(10, 1, 50, 0, {"SR": 0.0}, 10)]  # patient 1 also in test fold
    with tempfile.TemporaryDirectory() as d:
        code, s = _run(Path(d), records)
        assert code == 2
        assert s["patients_in_more_than_one_fold"] == 1
        assert s["fold_integrity_ok"] is False
        assert s["patients_in_more_than_one_fold_examples"] == {"1": [1, 10]}


def test_run_is_logged():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _run(tmp)
        runs = sorted(p.name for p in (tmp / "runs").iterdir())
        assert len(runs) == 1 and runs[0].startswith("P5-")
        rec = json.loads((tmp / "runs" / runs[0] / "run.json").read_text())
        assert rec["status"] == "ok" and rec["script"] == "p5.audit_ptbxl"
        assert any(len(v) == 64 for v in rec["inputs_sha256"].values())
        lines = [json.loads(x) for x in (tmp / "logs" / "provenance_log.jsonl").read_text().splitlines()]
        assert {ln["step"] for ln in lines} == {"ptbxl_label_assignment", "ptbxl_fold_integrity_check"}
        assert all(ln["run_id"] == runs[0] for ln in lines)
