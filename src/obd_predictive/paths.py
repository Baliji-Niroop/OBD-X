"""Project directories resolved from the source checkout."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
