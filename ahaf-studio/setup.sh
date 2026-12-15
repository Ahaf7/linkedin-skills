#!/usr/bin/env bash
# One-time setup per container: Python venv for voice + audio tools, engine dependencies, voice model.
set -euo pipefail
cd "$(dirname "$0")"
VENV=${AHAF_VENV:-/home/user/ahaf-venv}
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q -r tools/requirements.txt
fi
command -v ffmpeg >/dev/null || { echo "ffmpeg is required"; exit 1; }
(cd engine && npm install --no-audit --no-fund --silent)
"$VENV/bin/python" tools/voice.py setup
echo "AHAF studio ready. Python: $VENV/bin/python"
