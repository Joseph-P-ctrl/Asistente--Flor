#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL_ROOT="$ROOT_DIR/apps/backend/models"
MODEL_NAME="vosk-model-small-es-0.42"
MODEL_DIR="$MODEL_ROOT/$MODEL_NAME"
ZIP_PATH="$MODEL_ROOT/$MODEL_NAME.zip"
URL="https://alphacephei.com/vosk/models/$MODEL_NAME.zip"

if [ -d "$MODEL_DIR" ]; then
  echo "Model already exists in $MODEL_DIR"
  exit 0
fi

mkdir -p "$MODEL_ROOT"
curl -L "$URL" -o "$ZIP_PATH"
unzip -o "$ZIP_PATH" -d "$MODEL_ROOT"
rm -f "$ZIP_PATH"
echo "Model ready in $MODEL_DIR"
