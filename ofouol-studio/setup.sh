#!/usr/bin/env bash
# OFOUOL Studio setup: run once per container from any folder.
#   bash setup.sh            core (render, mix, checks)
#   bash setup.sh --whisper  + transcribe/align      --separate  + music removal      --all  both
set -euo pipefail
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "ffmpeg is missing: apt-get install -y ffmpeg"; exit 1; }
enc="$(ffmpeg -hide_banner -encoders 2>/dev/null)"
[[ "$enc" == *libx264* ]] || { echo "ffmpeg has no libx264"; exit 1; }
python3 -m pip install -q -r requirements.txt
for arg in "$@"; do
  case "$arg" in
    --whisper) python3 -m pip install -q faster-whisper ;;
    --separate) python3 -m pip install -q onnxruntime ;;
    --all) python3 -m pip install -q faster-whisper onnxruntime ;;
  esac
done
python3 - <<'PY'
from PIL import features
if not features.check("raqm"):
    raise SystemExit("Pillow has no raqm: Arabic letters would not join. Install libraqm0 (apt) and reinstall Pillow.")
import ofouol, studio  # noqa: F401
print("OFOUOL Studio ready.")
PY
