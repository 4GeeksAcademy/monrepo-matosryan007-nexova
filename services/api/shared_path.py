"""Puts packages/shared on sys.path so `import nexova_shared` works from services/api,
the scripts and the tests. Import this module before any `nexova_shared` import."""
import sys
from pathlib import Path

SHARED = str(Path(__file__).resolve().parents[2] / "packages" / "shared")
if SHARED not in sys.path:
    sys.path.insert(0, SHARED)
