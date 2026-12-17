#!/usr/bin/env bash
# NFQ 3D: Blender 5.3 as a Python module (bpy, from PyPI) in its own venv, so the main venv stays untouched.
# Cycles renders on the CPU; no GPU or Blender install needed. Idempotent: re-running only checks.
set -euo pipefail
VENV=/home/user/nfq3d-venv
PYBIN=$(command -v python3.13 || true)
[ -n "$PYBIN" ] || { echo "setup: python3.13 not found (bpy 5.3 needs it)"; exit 1; }
if [ ! -x "$VENV/bin/python" ]; then
  if command -v uv >/dev/null; then uv venv -q -p "$PYBIN" "$VENV"; else "$PYBIN" -m venv "$VENV"; fi
fi
if ! "$VENV/bin/python" -c "import bpy" 2>/dev/null; then
  if command -v uv >/dev/null; then VIRTUAL_ENV=$VENV uv pip install -q bpy==5.3.1 numpy
  else "$VENV/bin/pip" install -q bpy==5.3.1 numpy; fi
fi
"$VENV/bin/python" -c "import bpy; print('nfq3d: Blender', bpy.app.version_string, '(Cycles CPU)')"
