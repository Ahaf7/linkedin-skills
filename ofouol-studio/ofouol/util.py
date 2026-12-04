"""Shared helpers: paths, JSON, time parsing, hashing, ffmpeg calls, logging."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # ofouol-studio/
LIB = ROOT / "library"
PROJECTS = ROOT / "projects"
CACHE = Path(os.environ.get("OFOUOL_CACHE", ROOT / ".cache"))
ENGINE_VERSION = "1.0.0"
_PKG = Path(__file__).resolve().parent


def code_sig(*names) -> str:
    """Fingerprint of engine source files, part of every cache key: changing the
    code that makes a segment or a mix re-renders exactly what it affects."""
    h = hashlib.sha1(ENGINE_VERSION.encode())
    for n in names:
        p = _PKG / n
        for f in sorted(p.glob("*.py")) if p.is_dir() else [p]:
            h.update(f.read_bytes())
    return h.hexdigest()[:12]

AR_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭ]")


def log(*a, **k):
    """Progress lines. With OFOUOL_LOG set (studio make), they go to that file instead
    of the terminal, so a whole run prints only its short summary."""
    dest = os.environ.get("OFOUOL_LOG")
    if dest:
        with open(dest, "a", encoding="utf-8") as f:
            print("[studio]", *a, file=f, **k)
    else:
        print("[studio]", *a, file=sys.stderr, flush=True, **k)


class StudioError(RuntimeError):
    pass


# ---------- JSON ----------
def read_json(path: Path | str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path | str, data, indent=2):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")
    tmp.replace(path)


def deep_merge(base, over):
    """Merge `over` into a copy of `base` (dicts merge, everything else replaces)."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = deep_merge(base[k], v) if k in base else v
        return out
    return over


def stable_hash(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True, ensure_ascii=False, default=str).encode())
        h.update(b"\x00")
    return h.hexdigest()[:16]


def file_sig(path: Path | str) -> list:
    """Cheap identity of a file for cache keys (path, size, mtime)."""
    p = Path(path)
    try:
        st = p.stat()
        return [str(p), st.st_size, int(st.st_mtime)]
    except FileNotFoundError:
        return [str(p), None]


# ---------- time ----------
def parse_time(v) -> float:
    """'1:43:51.2' | '39:40' | '12.5' | 12.5 -> seconds."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    parts = s.split(":")
    sec = 0.0
    for p in parts:
        sec = sec * 60 + float(p)
    return sec


def fmt_time(t: float, ms=True) -> str:
    t = max(0.0, float(t))
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{int(h)}:{int(m):02d}:{s:06.3f}" if ms else f"{int(h)}:{int(m):02d}:{int(s):02d}"
    return f"{int(m)}:{s:06.3f}" if ms else f"{int(m)}:{int(s):02d}"


def strip_tashkeel(text: str) -> str:
    return AR_DIACRITICS.sub("", text or "")


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# ---------- processes ----------
def need(tool: str):
    if not shutil.which(tool):
        raise StudioError(f"'{tool}' is not installed (see setup.sh)")


def run(cmd: list, capture=False, check=True, quiet=True) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    kw = {}
    if capture:
        kw.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    elif quiet:
        kw.update(stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    r = subprocess.run(cmd, **kw)
    if check and r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", "replace")[-2000:]
        raise StudioError(f"command failed ({r.returncode}): {' '.join(cmd[:8])} ...\n{err}")
    return r


def ffprobe(path) -> dict:
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
            capture=True)
    return json.loads(r.stdout)


def media_duration(path) -> float:
    info = ffprobe(path)
    d = info.get("format", {}).get("duration")
    if d:
        return float(d)
    for s in info.get("streams", []):
        if s.get("duration"):
            return float(s["duration"])
    return 0.0


def video_size(path):
    for s in ffprobe(path).get("streams", []):
        if s.get("codec_type") == "video":
            w, h = int(s["width"]), int(s["height"])
            rot = 0
            for sd in s.get("side_data_list", []) or []:
                if "rotation" in sd:
                    rot = abs(int(sd["rotation"]))
            if rot in (90, 270):
                w, h = h, w
            return w, h
    return None
