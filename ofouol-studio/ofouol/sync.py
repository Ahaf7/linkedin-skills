"""Lip-sync for footage the user uploads (screen recordings or cut chunks of an
episode): find where the upload sits inside the episode audio by
cross-correlation (GCC-PHAT), store the offset in project.json, and let shots
with "lipsync": true pick their 'in' point automatically.

    studio sync NAME media/upload.mov            -> "sync": {"media/upload.mov": 2581.43}
    shot: {"src": "media/upload.mov", "lipsync": true}"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .project import load_raw, resolve, build_timeline, resolve_src
from .util import StudioError, log, write_json

SR = 4000


def _mono(path, start=0.0, dur=None):
    import subprocess
    cmd = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", f"{start:.3f}"] if start else []) + \
          (["-t", f"{dur:.3f}"] if dur else []) + ["-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise StudioError(f"cannot read audio of {path}")
    return np.frombuffer(r.stdout, np.float32).copy()


def find_offset(upload, source, s0=0.0, s1=None, max_upload=60.0):
    """Return (offset, confidence) with source_time = upload_time + offset."""
    u = _mono(upload, 0.0, max_upload)
    s = _mono(source, s0, (s1 - s0) if s1 else None)
    if len(u) < SR * 2 or len(s) < len(u):
        raise StudioError("upload too short, or search window smaller than the upload")
    n = 1 << int(np.ceil(np.log2(len(s) + len(u))))
    U = np.fft.rfft(u - u.mean(), n)
    S = np.fft.rfft(s - s.mean(), n)
    R = S * np.conj(U)
    R /= np.abs(R) + 1e-9                                  # PHAT weighting: sharp peak, level-independent
    cc = np.fft.irfft(R, n)[: len(s) - len(u) + 1]
    k = int(np.argmax(cc))
    conf = float(cc[k] / (np.median(np.abs(cc)) * 6 + 1e-9))
    return s0 + k / SR, conf


def sync_project(name, upload: str, voice: str | None = None, window=900.0):
    raw, pdir = load_raw(name)
    cfg = resolve(raw, pdir)
    tl = build_timeline(cfg)
    clips = [c for c in tl.clips if voice in (None, c.id)]
    if not clips:
        raise StudioError("no voice clip to sync against")
    src = clips[0].src["path"]
    s0 = max(0.0, min(c.tin for c in clips) - window)
    s1 = max(c.tout for c in clips) + window
    up = resolve_src(upload, pdir)["path"]
    if not Path(up).exists():
        raise StudioError(f"upload not found: {up}")
    off, conf = find_offset(up, src, s0, s1)
    log(f"{upload}: starts at {off:.3f}s of {Path(src).name} (confidence {conf:.1f}; above ~3 is solid)")
    raw.setdefault("sync", {})[upload] = round(off, 3)
    write_json(pdir / "project.json", raw, indent=1)
    return off, conf
