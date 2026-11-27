#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/verify_handoff.py
bash scripts/cloud_install.sh
.venv/bin/python scripts/verify_handoff.py --model
printf '\nKhôi phục xong. Mở artifacts/cnc3d-light-synced.html để xem thành phẩm.\n'
