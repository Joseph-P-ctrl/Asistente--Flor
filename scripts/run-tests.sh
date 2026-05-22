#!/usr/bin/env bash
set -euo pipefail
python -m pytest apps/backend/tests
npm --prefix apps/desktop run test
