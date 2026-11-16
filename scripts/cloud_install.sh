#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-$PWD/.venv/cache/pip}"
if [[ -f requirements.cloud.lock.txt ]]; then
  .venv/bin/python -m pip install \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    -r requirements.cloud.lock.txt
else
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
  .venv/bin/python -m pip install numpy pandas scipy scikit-learn matplotlib streamlit pytest
fi
.venv/bin/python -m pip check
.venv/bin/python - <<'PY'
import torch
if torch.version.cuda is not None:
    raise SystemExit("CPU-only PyTorch is required; CUDA build detected.")
PY
.venv/bin/python scripts/check_environment.py
if [[ ! -f requirements.cloud.lock.txt ]]; then
  .venv/bin/python -m pip freeze > requirements.cloud.lock.txt
fi
