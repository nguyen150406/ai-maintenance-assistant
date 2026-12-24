"""Makes data/pipeline importable: the app answers with the code that the experiments measured.

`analyze`, `context`, `detect`, `safety` and `steps` need the standard library only. `evaluate` (the
retrieval system) needs the `rag` extra of backend/pyproject.toml; retrieval/service.py imports it when
AGENT_PROVIDER=rag.
"""

from __future__ import annotations

import sys

from app.core.settings import REPO_ROOT

DATA = REPO_ROOT / "data"
if str(DATA) not in sys.path:
    sys.path.append(str(DATA))

from pipeline import analyze, context, detect, safety, steps  # noqa: E402, F401
