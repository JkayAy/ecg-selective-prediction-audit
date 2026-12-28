import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from p5 import runlog


def test_run_ids_increment_within_a_day():
    with tempfile.TemporaryDirectory() as d:
        day = datetime(2026, 11, 21, tzinfo=timezone.utc)
        ids = [runlog.new_run_id(d, day) for _ in range(3)]
        assert ids == ["P5-20261121-001", "P5-20261121-002", "P5-20261121-003"]
        assert runlog.new_run_id(d, datetime(2026, 11, 22, tzinfo=timezone.utc)) == "P5-20261122-001"


def test_run_json_and_provenance_log():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        inp = tmp / "in.bin"
        inp.write_bytes(b"abc")
        run = runlog.start_run("p5.test", ["--x", "1"], 7, [inp], tmp / "runs", tmp / "logs")
        run.log_step("drop_x", "removed 2 rows", 10, 8, "because")
        out = tmp / "out.txt"
        out.write_text("hello")
        run.finish("ok", [out])
        rec = json.loads((tmp / "runs" / run.run_id / "run.json").read_text())
        assert rec["script"] == "p5.test" and rec["argv"] == ["--x", "1"] and rec["seed"] == 7
        assert rec["inputs_sha256"][str(inp)] == runlog.sha256_file(inp)
        assert rec["inputs_sha256"][str(inp)].startswith("ba7816bf")  # SHA-256 of 'abc'
        assert rec["status"] == "ok" and rec["end_time_utc"] and rec["start_time_utc"]
        assert {"python", "numpy", "pandas"} <= set(rec["versions"])
        assert "git_commit" in rec
        line = json.loads((tmp / "logs" / "provenance_log.jsonl").read_text().splitlines()[0])
        assert (line["step"], line["count_before"], line["count_after"], line["run_id"]) == ("drop_x", 10, 8, run.run_id)
        assert line["why"] == "because" and line["what_changed"] == "removed 2 rows"
