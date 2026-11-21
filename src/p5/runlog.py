"""Run logging for Paper 5.

* Run IDs have the form ``P5-YYYYMMDD-NNN`` (UTC date, NNN counts from 001
  within the day).  The run directory is created atomically, so two processes
  cannot be given the same ID.
* ``runs/<id>/run.json`` records script, git commit (if available), Python /
  numpy / pandas versions, argv, SHA-256 of every input file, start and end
  time and the seed.
* ``logs/provenance_log.jsonl`` receives one JSON line per cleaning or
  exclusion step: what changed, count before and after, and why.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUNS_DIR = REPO_ROOT / "runs"
DEFAULT_LOGS_DIR = REPO_ROOT / "logs"

_RUN_ID_RE = re.compile(r"^P5-(\d{8})-(\d{3})$")


def utc_now() -> str:
    """Current UTC time, ISO 8601, second resolution."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: str | Path, chunk: int = 1 << 20) -> str:
    """Streaming SHA-256 of a file (never loads it whole)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def new_run_id(runs_dir: str | Path, today: datetime | None = None) -> str:
    """Allocate the next run ID for today and create its directory."""
    runs = Path(runs_dir)
    runs.mkdir(parents=True, exist_ok=True)
    day = (today or datetime.now(timezone.utc)).strftime("%Y%m%d")
    existing = []
    for p in runs.iterdir():
        m = _RUN_ID_RE.match(p.name)
        if m and m.group(1) == day:
            existing.append(int(m.group(2)))
    n = max(existing, default=0) + 1
    while True:
        run_id = f"P5-{day}-{n:03d}"
        try:
            os.mkdir(runs / run_id)  # atomic: fails if another process took it
            return run_id
        except FileExistsError:
            n += 1


def _git(args: list[str]) -> str | None:
    """Run a local (non-network) git command in the repo; None if unavailable."""
    try:
        out = subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, timeout=10, check=True
        )
        return out.stdout.strip()
    except Exception:
        return None


def library_versions() -> dict[str, str | None]:
    """Python, numpy and pandas versions."""
    versions: dict[str, str | None] = {"python": platform.python_version()}
    for mod in ("numpy", "pandas"):
        try:
            versions[mod] = __import__(mod).__version__
        except Exception:
            versions[mod] = None
    return versions


def log_step(
    step: str,
    what: str,
    before: int | None,
    after: int | None,
    why: str,
    run_id: str | None = None,
    logs_dir: str | Path = DEFAULT_LOGS_DIR,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append one cleaning / exclusion step to ``provenance_log.jsonl``."""
    entry: dict[str, Any] = {
        "time_utc": utc_now(),
        "run_id": run_id,
        "step": step,
        "what_changed": what,
        "count_before": before,
        "count_after": after,
        "why": why,
    }
    if extra:
        entry["extra"] = extra
    logs = Path(logs_dir)
    logs.mkdir(parents=True, exist_ok=True)
    with open(logs / "provenance_log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry


class Run:
    """One logged run.  Create with :func:`start_run`; call :meth:`finish` at the end."""

    def __init__(self, run_id: str, run_dir: Path, logs_dir: Path, record: dict[str, Any]):
        self.run_id = run_id
        self.dir = run_dir
        self.logs_dir = logs_dir
        self.record = record

    def _write(self) -> None:
        tmp = self.dir / "run.json.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.record, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, self.dir / "run.json")

    def log_step(self, step: str, what: str, before: int | None, after: int | None, why: str,
                 extra: dict[str, Any] | None = None) -> dict[str, Any]:
        """Append a provenance step tied to this run."""
        return log_step(step, what, before, after, why, run_id=self.run_id, logs_dir=self.logs_dir, extra=extra)

    def finish(self, status: str = "ok", outputs: Iterable[str | Path] = (), error: str | None = None) -> None:
        """Record end time, status and the SHA-256 of each output file."""
        outs = {}
        for o in outputs:
            op = Path(o)
            outs[str(op)] = sha256_file(op) if op.is_file() else None
        self.record.update({"end_time_utc": utc_now(), "status": status, "outputs_sha256": outs})
        if error:
            self.record["error"] = error
        self._write()


def start_run(
    script: str,
    argv: list[str] | None = None,
    seed: int | None = None,
    input_files: Iterable[str | Path] = (),
    runs_dir: str | Path = DEFAULT_RUNS_DIR,
    logs_dir: str | Path = DEFAULT_LOGS_DIR,
    hash_inputs: bool = True,
) -> Run:
    """Allocate a run ID, hash the inputs and write the initial run.json."""
    run_id = new_run_id(runs_dir)
    run_dir = Path(runs_dir) / run_id
    start = utc_now()
    inputs = {}
    for f in input_files:
        fp = Path(f)
        inputs[str(fp)] = sha256_file(fp) if (hash_inputs and fp.is_file()) else None
    record: dict[str, Any] = {
        "run_id": run_id,
        "script": script,
        "argv": list(argv if argv is not None else sys.argv),
        "seed": seed,
        "git_commit": _git(["rev-parse", "HEAD"]),
        "git_dirty": (bool(_git(["status", "--porcelain"])) if _git(["rev-parse", "HEAD"]) else None),
        "versions": library_versions(),
        "inputs_sha256": inputs,
        "inputs_hashed": hash_inputs,
        "start_time_utc": start,
        "end_time_utc": None,
        "status": "running",
    }
    run = Run(run_id, run_dir, Path(logs_dir), record)
    run._write()
    return run
