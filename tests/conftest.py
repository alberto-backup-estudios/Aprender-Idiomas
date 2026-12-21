import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


@pytest.fixture
def plan():
    return json.loads((RAIZ / "plan.json").read_text(encoding="utf-8"))
