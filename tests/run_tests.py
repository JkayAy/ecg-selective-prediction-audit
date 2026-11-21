"""Fallback runner when pytest is not installed: ``python3 tests/run_tests.py``."""

import importlib
import inspect
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import conftest  # noqa: F401,E402  (puts src/ on sys.path)

failed = passed = 0
for path in sorted(HERE.glob("test_*.py")):
    mod = importlib.import_module(path.stem)
    for name, fn in inspect.getmembers(mod, inspect.isfunction):
        if not name.startswith("test_") or fn.__module__ != mod.__name__:
            continue
        try:
            fn()
            passed += 1
            print(f"PASS {path.stem}::{name}")
        except Exception:
            failed += 1
            print(f"FAIL {path.stem}::{name}")
            traceback.print_exc()
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
