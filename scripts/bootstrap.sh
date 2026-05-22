#!/usr/bin/env bash
set -euo pipefail
npm --prefix apps/desktop install
python -m pip install -r apps/backend/requirements.txt
echo "Bootstrap complete"
