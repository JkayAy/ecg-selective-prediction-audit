"""Lock steps and held-out access guard (pre-registration v1.0 section 9).

Lock (1), before any inference on PTB-XL fold 10 or Chapman: hash the model
weights, rule thresholds, configs, preprocessing and analysis code (git commit)
and the pre-registration note, and write ``lock/lock1.json``. The author then
pushes a signed tag (GitHub) whose name is recorded in the file.

Lock (2), before the first Chapman inference: ``lock/lock2.json`` marks the
harmonisation and thresholds final.

``require_lock(split)`` is called by the loader before held-out arrays reach a
model: ``ptbxl_test`` needs lock 1, ``chapman`` needs locks 1 and 2, and every
hash in the lock file must still match the file on disk.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Iterable

from .config import REPO_ROOT
from .runlog import sha256_file, utc_now

LOCK_DIR = REPO_ROOT / "lock"
# Deny by default: only these splits load without a lock. fold 10 needs lock 1;
# every other split name (Chapman and any later Chapman subset) needs locks 1 and 2.
OPEN_SPLITS = {"ptbxl_train", "ptbxl_tune", "ptbxl_rulefit"}
LOCK1_ONLY = {"ptbxl_test"}

# Files every lock must cover (pre-registration section 9). Paths relative to the repo.
REQUIRED_ALWAYS = (
    "prereg/preregistration_note_v1.0_FROZEN.md",
    "configs/pipeline_v1.0.json",
    "configs/label_map_v0.1.json",
    "manifests/ptbxl_manifest.csv",
    "manifests/chapman_manifest.csv",
    "manifests/chapman_duplicates.csv",
)


class LockError(RuntimeError):
    pass


def _git(*args: str) -> str | None:
    try:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def required_files(step: int, root: Path = REPO_ROOT) -> list[str]:
    """Repo-relative paths a lock must include: the fixed list plus every src/p5/*.py."""
    req = list(REQUIRED_ALWAYS) + sorted(str(p.relative_to(root)) for p in (root / "src" / "p5").glob("*.py"))
    return req


def _check_coverage(step: int, keys: list[str], enforce: bool) -> None:
    if not enforce:
        return
    missing = [r for r in required_files(step) if r not in keys]
    if missing:
        raise LockError(f"lock {step} does not cover required files: {missing[:8]}")
    if step == 1:
        if not any(k.endswith(".pt") for k in keys):
            raise LockError("lock 1 must cover the ensemble member checkpoints (*.pt)")
        if not any(k.endswith("rules_fold9.json") for k in keys):
            raise LockError("lock 1 must cover the fitted rule thresholds (rules_fold9.json)")


def write_lock(step: int, files: Iterable[str | Path], tag: str, lock_dir: str | Path = LOCK_DIR,
               require_clean_git: bool = True, enforce_coverage: bool = True) -> Path:
    if step not in (1, 2):
        raise ValueError("lock step is 1 or 2")
    ld = Path(lock_dir)
    out = ld / f"lock{step}.json"
    if out.exists():
        raise LockError(f"{out} already exists; locks are written once")
    if step == 2 and not (ld / "lock1.json").exists():
        raise LockError("lock 2 needs lock 1")
    commit = _git("rev-parse", "HEAD")
    # tracked files only: run folders and arrays are untracked by design and are hashed below instead
    dirty = bool(_git("status", "--porcelain", "--untracked-files=no"))
    if require_clean_git and (commit is None or dirty):
        raise LockError("working tree must be a clean git checkout to lock")
    hashes = {}
    for f in files:
        p = Path(f)
        if not p.is_file():
            raise LockError(f"missing file to lock: {p}")
        key = str(p.resolve().relative_to(REPO_ROOT)) if p.resolve().is_relative_to(REPO_ROOT) else str(p)
        hashes[key] = sha256_file(p)
    _check_coverage(step, list(hashes), enforce_coverage)
    if not hashes:
        raise LockError("a lock must hash at least one file")
    rec = {"step": step, "time_utc": utc_now(), "git_commit": commit, "git_dirty": dirty, "tag": tag,
           "files_sha256": hashes}
    ld.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return out


def verify_lock(step: int, lock_dir: str | Path = LOCK_DIR, check_tag: bool = True) -> dict:
    f = Path(lock_dir) / f"lock{step}.json"
    if not f.exists():
        raise LockError(f"lock {step} has not been written ({f})")
    rec = json.loads(f.read_text())
    if not rec.get("files_sha256"):
        raise LockError(f"lock {step} hashes no files")
    if check_tag:
        _check_coverage(step, list(rec["files_sha256"]), True)
        tagged = _git("rev-parse", f"{rec['tag']}^{{commit}}")
        if tagged is None:
            raise LockError(f"tag {rec['tag']} not found; push and fetch the signed tag first")
        if _git("merge-base", "--is-ancestor", rec["git_commit"], tagged) is None:
            raise LockError(f"locked commit {rec['git_commit']} is not contained in tag {rec['tag']}")
    for rel, h in rec["files_sha256"].items():
        p = Path(rel) if Path(rel).is_absolute() else REPO_ROOT / rel
        if not p.is_file() or sha256_file(p) != h:
            raise LockError(f"locked file changed or missing: {rel}")
    return rec


def require_lock(split: str, lock_dir: str | Path = LOCK_DIR, check_tag: bool = True) -> None:
    if split in OPEN_SPLITS:
        return
    steps = (1,) if split in LOCK1_ONLY else (1, 2)
    for step in steps:
        verify_lock(step, lock_dir, check_tag)


def collect_lock_files(step: int, run_dirs: list[str | Path]) -> list[Path]:
    """Required files plus, from each run folder, its run.json and every artefact that fixes a model or a rule."""
    files = [REPO_ROOT / r for r in required_files(step)]
    files += [p for p in sorted((REPO_ROOT / "scripts").glob("*")) if p.is_file()]
    files += [REPO_ROOT / "configs" / "sensitivity_v1.0.json"]
    for d in run_dirs:
        d = Path(d)
        for pat in ("run.json", "search_results.json", "ensemble_summary.json", "rules_fold9.json",
                    "checkpoints/*.pt", "predictions/fold9_scores.csv", "predictions/logits.npz"):
            files += sorted(d.glob(pat))
    seen, out = set(), []
    for f in files:
        if f.resolve() not in seen and f.is_file():
            seen.add(f.resolve())
            out.append(f)
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Write lock 1 or 2 (pre-registration section 9).")
    ap.add_argument("--step", type=int, choices=[1, 2], required=True)
    ap.add_argument("--tag", required=True, help="name of the signed tag the author will push for this lock")
    ap.add_argument("--runs", nargs="+", required=True, help="run folders whose artefacts are locked")
    a = ap.parse_args(argv)
    files = collect_lock_files(a.step, a.runs)
    out = write_lock(a.step, files, a.tag)
    rec = json.loads(out.read_text())
    print(f"{out}: {len(rec['files_sha256'])} files, commit {rec['git_commit']}, tag to push: {rec['tag']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
