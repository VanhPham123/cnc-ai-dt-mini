#!/usr/bin/env python3
"""Run from the repository root: .venv/bin/python scripts/cnc.py --help."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cncdt.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
