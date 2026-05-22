#!/usr/bin/env bash
set -euo pipefail
( cd apps/backend && uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 ) &
( cd apps/desktop && npm run dev )
