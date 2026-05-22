#!/usr/bin/env bash
set -euo pipefail
python -m ruff check apps/backend
npm --prefix apps/desktop run lint
