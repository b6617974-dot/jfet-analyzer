"""Vercel entry point. It serves the same Flask app as `python src/web.py`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from web import app  # noqa: E402, F401
