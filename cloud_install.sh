#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install numpy pandas scipy scikit-learn matplotlib streamlit pytest
.venv/bin/python -m pip check
.venv/bin/python -m pip freeze > requirements.cloud.lock.txt
.venv/bin/python scripts/check_environment.py
# Initial bootstrap. After first successful setup, implementation agent should
# pin and reuse the validated lock for subsequent environments.
