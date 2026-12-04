#!/usr/bin/env bash
# End-to-end check with synthetic media (no network). Run after changing the engine.
# Uses its own cache so it never touches real projects:  bash tests/smoke.sh
set -euo pipefail
cd "$(dirname "$0")/.."
export OFOUOL_CACHE="${OFOUOL_CACHE:-$PWD/.cache/smoke}"
[ -f projects/_demo/media/upload.mp4 ] || python3 tests/make_demo_media.py
S="python3 studio.py"
$S check _demo
python3 tests/test_separate.py
$S sync _demo media/upload.mp4 | tail -1
$S still _demo --half --max 3
$S preview _demo --format all
$S render _demo
$S qc _demo --format 9x16
echo "smoke test passed"
