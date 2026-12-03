#!/usr/bin/env bash
# OFOUOL Studio setup: run once per container from any folder.  bash setup.sh [--whisper]
set -euo pipefail
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing: apt-get install -y ffmpeg"; exit 1; }
ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || { echo "ffmpeg has no libx264"; exit 1; }
python3 -m pip install -q -r requirements.txt
if [ "${1:-}" = "--whisper" ]; then python3 -m pip install -q faster-whisper; fi
python3 - <<'PY'
from PIL import features
if not features.check("raqm"):
    raise SystemExit("Pillow has no raqm: Arabic letters would not join. Install libraqm0 (apt) and reinstall Pillow.")
import ofouol, studio  # noqa: F401
print("OFOUOL Studio ready.")
PY
