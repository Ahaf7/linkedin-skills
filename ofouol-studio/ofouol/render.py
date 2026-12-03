"""Render orchestration: plan segments, render only what changed (in parallel),
build the sound mix once per change, then join and mux without re-encoding."""
from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import audio, subtitles
from .library import get_library
from .project import load
from .textlayer import build_layers
from .util import StudioError, log, run, write_json
from .video import render_segment, segment_key


def out_dir(cfg) -> Path:
    d = Path(cfg["dir"]) / "out"
    d.mkdir(parents=True, exist_ok=True)
    return d


def slug(cfg):
    return cfg.get("meta", {}).get("slug") or Path(cfg["dir"]).name


def plan(name, fmt=None, quality="final"):
    cfg, tl = load(name, fmt)
    q = cfg["render"][quality]
    s = float(q.get("scale", 1.0))
    W, H = int(round(cfg["W"] * s / 2) * 2), int(round(cfg["H"] * s / 2) * 2)
    layers = build_layers(cfg, tl, W, H)
    lib = get_library()
    build = Path(cfg["dir"]) / ".build" / cfg["fmt"] / quality
    build.mkdir(parents=True, exist_ok=True)
    jobs = []
    for k, shot in enumerate(tl.shots):
        nxt = tl.shots[k + 1] if k + 1 < len(tl.shots) else None
        job = {"cfg": cfg, "shot": shot, "W": W, "H": H, "fps": tl.fps, "q": q,
               "tin": lib.transition(shot.transition) if k > 0 else None,
               "tout": lib.transition(nxt.transition) if nxt else None,
               "layers": [L for L in layers if L.f0 < shot.f1 and L.f1 > shot.f0],
               "designs": cfg.get("design") or [], "frames_total": tl.frames}
        key = segment_key(job)
        job["out"] = str(build / f"seg_{k:03d}_{key}.mp4")
        jobs.append(job)
    return cfg, tl, (W, H), layers, jobs


def render(name, fmt=None, quality="final", t_from=None, t_to=None, workers=None, keep_going=False) -> Path:
    t_start = time.time()
    cfg, tl, (W, H), layers, jobs = plan(name, fmt, quality)
    if t_from is not None or t_to is not None:
        a = int((t_from or 0) * tl.fps)
        b = int((t_to if t_to is not None else tl.duration) * tl.fps)
        jobs = [j for j in jobs if j["shot"].f0 < b and j["shot"].f1 > a]
        if not jobs:
            raise StudioError("no shots in that time range")
    todo = [j for j in jobs if not Path(j["out"]).exists()]
    log(f"{cfg['fmt']} {quality} {W}x{H} @{tl.fps}fps, {tl.duration:.2f}s, "
        f"{len(jobs)} segments ({len(jobs) - len(todo)} cached, {len(todo)} to render)")
    nw = workers or int(cfg["render"].get("workers") or 0) or max(1, min(len(todo), (os.cpu_count() or 2) - 1, 4))
    threads = max(1, (os.cpu_count() or 2) // max(1, nw))
    for j in todo:
        j["threads"] = threads
    if todo:
        if nw == 1 or len(todo) == 1:
            for j in todo:
                render_segment(j)
                log(f"  shot {j['shot'].idx} done")
        else:
            with ProcessPoolExecutor(nw) as ex:
                futs = {ex.submit(render_segment, j): j for j in todo}
                for fu in as_completed(futs):
                    j = futs[fu]
                    try:
                        fu.result()
                        log(f"  shot {j['shot'].idx} done")
                    except Exception as e:
                        if not keep_going:
                            raise
                        log(f"  shot {j['shot'].idx} FAILED: {e}")

    # sound (cached by its own key)
    adir = Path(cfg["dir"]) / ".build" / "audio"
    akey = audio.mix_key(cfg, tl)
    mix = adir / f"mix_{akey}.wav"
    report_p = adir / f"mix_{akey}.json"
    if not mix.exists():
        log("  mixing sound ...")
        rep = audio.build_mix(cfg, tl, mix, adir / f"voice_{akey}.wav")
        write_json(report_p, rep)

    # join + mux
    od = out_dir(cfg)
    part = t_from is not None or t_to is not None
    base = f"{slug(cfg)}_{cfg['fmt']}" if quality == "final" else f"preview_{cfg['fmt']}"
    out = od / (base + ("_part" if part else "") + ".mp4")
    lst = Path(cfg["dir"]) / ".build" / cfg["fmt"] / quality / "concat.txt"
    lst.write_text("".join(f"file '{Path(j['out']).resolve()}'\n" for j in jobs))
    a0 = jobs[0]["shot"].f0 / tl.fps
    a1 = jobs[-1]["shot"].f1 / tl.fps
    kbps = cfg["render"][quality].get("audio_kbps", 256)
    run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-f", "concat", "-safe", "0", "-i", lst,
         "-ss", f"{a0:.4f}", "-t", f"{a1 - a0:.4f}", "-i", mix,
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", f"{kbps}k",
         "-t", f"{a1 - a0:.4f}", "-movflags", "+faststart", out])
    if not part:
        _write_sidecars(cfg, tl, layers, od, quality, (W, H))
        _prune(jobs, Path(jobs[0]["out"]).parent)
    log(f"done: {out}  ({time.time() - t_start:.1f}s)")
    return out


def _write_sidecars(cfg, tl, layers, od, quality, size):
    """Timeline + subtitles + post caption next to the video."""
    tl_json = {
        "format": cfg["fmt"], "size": size, "fps": tl.fps, "duration": round(tl.duration, 3),
        "clips": [{"id": c.id, "speaker": c.speaker, "src": c.src.get("id"), "in": c.tin, "out": c.tout,
                   "start": round(c.start, 3), "end": round(c.end, 3)} for c in tl.clips],
        "cues": [{"i": q.idx, "kind": q.kind, "ar": q.ar, "en": q.en, "start": round(q.start, 3),
                  "end": round(q.end, 3), "auto": q.auto} for q in tl.cues],
        "shots": [{"i": s.idx, "src": s.src.get("id"), "start": round(s.f0 / tl.fps, 3),
                   "end": round(s.f1 / tl.fps, 3), "transition": s.transition,
                   "sfx": s.spec.get("sfx", [])} for s in tl.shots],
        "layers": [{"kind": L.kind, "text": L.text, "bbox": L.bbox, "f0": L.f0, "f1": L.f1} for L in layers],
    }
    write_json(od / f"timeline_{cfg['fmt']}_{quality}.json", tl_json)
    if quality == "final":
        subtitles.export_all(cfg, tl, od)


def _prune(jobs, d: Path):
    keep = {Path(j["out"]).name for j in jobs}
    for p in d.glob("seg_*.mp4"):
        if p.name not in keep:
            p.unlink(missing_ok=True)


def status(name, fmt=None):
    rows = []
    for quality in ("preview", "final"):
        cfg, tl, size, layers, jobs = plan(name, fmt, quality)
        for j in jobs:
            s = j["shot"]
            rows.append((quality, s.idx, s.src.get("id"), round(s.f0 / tl.fps, 2), round(s.f1 / tl.fps, 2),
                         Path(j["out"]).exists()))
    return rows
