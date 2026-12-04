"""Put the repository root on sys.path so `from src...` works under pytest.

Without this, `pytest` only finds the `src` package when it happens to be run
from the repository root with the root already on the path. With it, the suite
runs the same way locally and in CI.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
