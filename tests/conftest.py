"""Shared pytest configuration for Hinsdale Terminal tests.

- Puts the repo root on sys.path so `modules.*` imports work regardless of
  how pytest is invoked.
- Puts `modules/` itself on sys.path because `modules/executor/__init__.py`
  uses top-level absolute imports (`from executor.flash_loan import ...`).
- Excludes tests/test_build.py from pytest collection: it is a standalone
  smoke-check *script* (run via `python tests/test_build.py`) that executes
  at import time, requires a populated .env, and calls sys.exit() at module
  level — which would abort pytest collection.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "modules")):
    if p not in sys.path:
        sys.path.insert(0, p)

# test_build.py is a legacy standalone script, not a pytest module.
collect_ignore = ["test_build.py"]
