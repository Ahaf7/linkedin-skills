"""Download what a project needs (Mixkit B-roll by id, media and podcast audio
by URL) into the shared cache, once. Uses curl so the session proxy applies."""
from __future__ import annotations

import subprocess
from pathlib import Path

from .project import load
from .util import StudioError, log


def download(url: str, dest: Path, retries=3) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    r = subprocess.run(["curl", "-fsSL", "--retry", str(retries), "--retry-delay", "2", "-o", str(tmp), url],
                       stderr=subprocess.PIPE)
    if r.returncode != 0 or not tmp.exists() or tmp.stat().st_size < 1024:
        tmp.unlink(missing_ok=True)
        msg = r.stderr.decode(errors="replace").strip()
        if "403" in msg and "mixkit" in url:
            msg += " (Mixkit 403 = restricted licence for this clip, or this environment's network blocks the host)"
        log(f"  could not fetch {url}: {msg[-300:]}")
        return False
    tmp.replace(dest)
    return True


def fetch_project(name, fmt=None) -> dict:
    cfg, tl = load(name, fmt)
    got, missing = [], []
    items = [(s.src, f"shot {s.idx}") for s in tl.shots] + \
            [({**c.src, "url": c.spec.get("url") or c.src.get("url")}, f"voice {c.id}") for c in tl.clips]
    for src, label in items:
        p = src.get("path")
        if not p or Path(p).exists():
            continue
        if not src.get("url"):
            missing.append(f"{label}: {p} (no url: put the file there)")
            continue
        log(f"  fetching {label}: {src['url']}")
        (got if download(src["url"], Path(p)) else missing).append(f"{label}: {src['url']}")
    if any(c.spec.get("separate") for c in tl.clips):
        from .separate import model_path
        try:
            model_path()
        except StudioError as e:
            missing.append(str(e))
    if missing:
        log("missing:\n  " + "\n  ".join(missing))
    return {"fetched": got, "missing": missing}
