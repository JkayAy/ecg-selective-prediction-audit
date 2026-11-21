import csv
import json
import tempfile
from pathlib import Path

from helpers import hea_text, write_zip
from p5 import audit_chapman
from p5.audit_chapman import parse_header


def test_header_with_all_fields():
    h = parse_header(hea_text("JS00001", age="59", sex="Female", dx="426783006,164890007"))
    assert h["record_name"] == "JS00001" and h["fs"] == 500 and h["n_samples"] == 5000
    assert h["age"] == 59 and h["sex"] == "F" and h["dx_codes"] == ["426783006", "164890007"]


def test_header_with_missing_age_and_sex():
    for age, sex in ((None, None), ("NaN", "Unknown"), ("", "")):
        h = parse_header(hea_text("JS00002", age=age, sex=sex))
        assert h["age"] is None and h["sex"] is None
        assert h["dx_codes"] == ["426783006"]
    h = parse_header(hea_text("JS00003", dx=None))
    assert h["dx_codes"] == []


def test_header_odd_first_line_does_not_raise():
    h = parse_header("garbage\n#Dx: 1,2\n")
    assert h["n_samples"] is None and h["fs"] is None and h["dx_codes"] == ["1", "2"]


def _chapman_zip(path: Path) -> Path:
    p = "WFDBRecords/01/010/"
    members = {
        p + "JS00001.hea": hea_text("JS00001", dx="426783006"),                       # SR
        p + "JS00002.hea": hea_text("JS00002", dx="426177001,59118001", age=None),    # SB + RBBB
        p + "JS00003.hea": hea_text("JS00003", dx="426783006,164889003", sex=None),   # multi
        p + "JS00004.hea": hea_text("JS00004", dx="164890007"),                       # flutter only
        p + "JS00005.hea": hea_text("JS00005", dx="164889003,164890007"),             # AFIB + flutter
        p + "JS00006.hea": hea_text("JS00006", dx="59118001"),                        # none
        p + "JS00001.mat": b"not read here",
        "ConditionNames_SNOMED-CT.csv": "Acronym Name,Full Name,Snomed_CT\nSR,Sinus Rhythm,426783006\n"
                                         "AFIB,Atrial Fibrillation,164889003\n",
        "RECORDS": "WFDBRecords/01/010/JS00001\nWFDBRecords/01/010/JS99999\n",
        "__MACOSX/._junk.hea": "ignore me",
    }
    return write_zip(path, members)


def test_chapman_audit_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        z = _chapman_zip(tmp / "chapman.zip")
        code = audit_chapman.main(["--chapman-zip", str(z), "--out-dir", str(tmp / "m"),
                                   "--runs-dir", str(tmp / "runs"), "--logs-dir", str(tmp / "logs")])
        assert code == 0
        s = json.loads((tmp / "m" / "chapman_summary.json").read_text())
        assert s["n_records"] == 6
        assert s["class_counts"] == {"SR": 1, "SB": 1, "ST": 0, "SA": 0, "AFIB": 1, "multi": 1, "none": 2}
        assert s["n_multi_rhythm_class"] == 1 and s["n_none"] == 2
        assert s["n_flutter_164890007"] == 2
        assert s["n_records_more_than_one_dx_code"] == 3
        assert s["age_missing"] == 1 and s["sex_missing"] == 1
        assert s["n_distinct_snomed_codes"] == 5
        assert s["distinct_code_count_matches_expected"] is False
        assert s["rhythm_class_pair_counts"] == {"SR+AFIB": 1}
        assert "59118001" in s["snomed_codes_without_name_in_condition_names_file"]
        assert s["records_file"] == {"n_listed": 2, "n_listed_not_in_headers_seen": 1}
        rows = {r["record_id"]: r for r in csv.DictReader(open(tmp / "m" / "chapman_manifest.csv"))}
        assert set(rows) == {f"JS0000{i}" for i in range(1, 7)}  # __MACOSX junk skipped
        assert rows["JS00002"]["dx_codes"] == "426177001;59118001" and rows["JS00002"]["age"] == ""
        assert rows["JS00004"]["label_class"] == "none" and rows["JS00004"]["excluded_other"] == "1"
        assert rows["JS00001"]["n_samples"] == "5000" and rows["JS00001"]["fs"] == "500"


def test_limit_option():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        z = _chapman_zip(tmp / "chapman.zip")
        audit_chapman.main(["--chapman-zip", str(z), "--out-dir", str(tmp / "m"), "--runs-dir", str(tmp / "runs"),
                            "--logs-dir", str(tmp / "logs"), "--limit", "2"])
        s = json.loads((tmp / "m" / "chapman_summary.json").read_text())
        assert s["n_records"] == 2 and s["limit_applied"] == 2
