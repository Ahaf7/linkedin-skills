"""Checks. `preflight` runs before rendering (cheap, no video work); `final`
runs on the exported file: loudness, silence, black frames, durations, cut
points and a contact sheet, so a reviewer looks at one image, not the video."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import audio, registry
from .library import get_library
from .project import load, load_raw
from .textlayer import build_layers, glyph_problems
from .util import AR_DIACRITICS, StudioError, ffprobe, run, write_json

LATIN_PUNCT = re.compile(r"[!?;\"]")


def preflight(name, fmt=None) -> list[tuple[str, str]]:
    raw, pdir = load_raw(name)
    cfg, tl = load(name, fmt)
    lib = get_library()
    st = cfg["style"]["text"]
    issues: list[tuple[str, str]] = []
    add = lambda lvl, msg: issues.append((lvl, msg))

    for key in ("ar_font", "title_font"):
        if "ruqaa" in str(st.get(key, "")).lower():
            add("error", f"{key} {st[key]}: Ruq'ah is not used (owner, 2027-01-02); remove it, the title then uses {st['ar_font']}"
                if key == "title_font" else f"ar_font {st[key]}: Ruq'ah is not used (owner, 2027-01-02)")

    for i, q in enumerate(raw.get("cues", [])):
        ar = q.get("ar", "")
        if AR_DIACRITICS.search(ar) and not q.get("keep_tashkeel"):
            add("warn", f"cue {i}: diacritics (tashkeel) removed automatically: the identity uses none")
        if "\n" in ar or "\n" in q.get("en", ""):
            add("error", f"cue {i}: one line per cue (found a line break)")
        if LATIN_PUNCT.search(ar):
            add("warn", f"cue {i}: Latin punctuation in the Arabic line ({ar!r}): Lateef has no glyph for it")
        if not q.get("en"):
            add("warn", f"cue {i}: no English translation")
        bad = glyph_problems(ar, st["ar_font"])
        if bad:
            add("error", f"cue {i}: font {st['ar_font']} cannot draw {''.join(bad)!r}")
    body = [q for q in tl.cues if q.kind == "cue"]
    for q in body:
        if q.auto:
            add("warn", f"cue {q.idx}: timed by text length only: run `studio align` or give 'at' times")
        if q.end - q.start < 0.6:
            add("warn", f"cue {q.idx}: only {q.end - q.start:.2f}s on screen")
        clip = next((c for c in tl.clips if c.id == q.voice), None)
        if clip and (q.start < clip.start - 0.3 or q.end > clip.end + 0.6):
            add("warn", f"cue {q.idx}: runs outside its voice clip {clip.id} ({clip.start:.2f}-{clip.end:.2f}s)")
    for a, b in zip(body, body[1:]):
        if b.start < a.end - 0.01:
            add("error", f"cues {a.idx} and {b.idx} overlap")

    layers = build_layers(cfg, tl, cfg["W"], cfg["H"])
    W, H = cfg["W"], cfg["H"]
    safe = cfg["layout"].get("safe", {})
    for L in layers:
        x0, y0, x1, y1 = L.bbox
        if L.kind in ("ar", "en") and (x1 - x0) > cfg["layout"]["max_w"] * W + 2:
            add("error", f"{L.kind} line too wide ({(x1 - x0) / W:.0%} of width): {L.text}")
        if safe and (x0 < safe["left"] * W - 2 or x1 > safe["right"] * W + 2 or y0 < safe["top"] * H
                     or y1 > safe["bottom"] * H):
            add("error", f"{L.kind} '{L.text[:30]}' leaves the safe area {safe}")

    for s in tl.shots:
        if s.frames < 4:                           # the joined file loses frames around such a shot
            add("error", f"shot {s.idx}: only {s.frames} frame(s): remove it or move its cut")
        elif s.frames < tl.fps * 0.5:
            add("warn", f"shot {s.idx}: very short ({s.frames} frames)")
        if s.src["kind"] in ("video", "image") and not Path(s.src["path"]).exists():
            add("warn" if s.src.get("url") else "error",
                f"shot {s.idx}: media missing {s.src['path']}" + (" (run: studio fetch)" if s.src.get("url") else ""))
        if not s.spec.get("sfx") and not cfg.get("allow_silent_shots"):
            add("warn", f"shot {s.idx}: no sound of its own (identity: every shot gets a fitting sound)")
        for e in s.spec.get("sfx", []):
            nm = e if isinstance(e, str) else e.get("name")
            if nm not in lib.sfx:
                add("error", f"shot {s.idx}: unknown sound '{nm}'")
        try:
            lib.transition(s.transition)
        except StudioError as e:
            add("error", f"shot {s.idx}: {e}")
    for c in tl.clips:
        if not Path(c.src["path"]).exists():
            add("error" if not c.spec.get("url") else "warn", f"voice {c.id}: missing {c.src['path']}")
    for nm in (cfg["audio"].get("ambience") or cfg["style"].get("ambience") or []):
        if nm not in lib.sfx:
            add("error", f"unknown ambience sound '{nm}'")
    title = cfg.get("title") or {}
    if title and float(title.get("dur", 2.4)) > 3.0:
        add("warn", "title card longer than 3 s: keep it short (~2.4 s) and audible")
    issues += registry.check(cfg, tl)
    for c in tl.clips:
        if Path(c.src["path"]).exists():
            issues += cut_edges(c)
    return issues


def cut_edges(c, win=0.03, thresh_db=-16.0) -> list[tuple[str, str]]:
    """A cut that lands inside a word shows as high energy right at the edge."""
    out = []
    try:
        x = audio.read_audio(c.src["path"], max(0.0, c.tin - 0.05), c.dur + 0.1)
    except StudioError:
        return out
    ref = audio.gated_rms(x)
    k = int(win * audio.SR)
    o = int(0.05 * audio.SR)
    for label, seg in (("start", x[o:o + k]), ("end", x[-o - k:-o] if o else x[-k:])):
        if len(seg) == 0:
            continue
        r = audio.db(np.sqrt(np.mean(seg ** 2)) / max(ref, 1e-9))
        if r > thresh_db:
            out.append(("warn", f"voice {c.id}: loud at its {label} ({r:+.1f} dB vs speech): the cut may clip a "
                                f"word, move it to a pause (check with `studio transcribe` around it)"))
    return out


def final(name, fmt=None, video: Path | None = None) -> dict:
    cfg, tl = load(name, fmt)
    od = Path(cfg["dir"]) / "out"
    slug = cfg.get("meta", {}).get("slug") or Path(cfg["dir"]).name
    video = Path(video) if video else od / f"{slug}_{cfg['fmt']}.mp4"
    if not video.exists():
        raise StudioError(f"{video} not found: render first")
    res = {"file": str(video), "checks": []}
    add = lambda ok, name_, detail: res["checks"].append({"ok": ok, "check": name_, "detail": detail})

    info = ffprobe(video)
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    aus = [s for s in info["streams"] if s["codec_type"] == "audio"]
    vd = float(vs.get("duration", info["format"]["duration"]))
    ad = float(aus[0].get("duration", 0)) if aus else 0
    add(abs(vd - tl.duration) < 1.5 / tl.fps, "duration", f"video {vd:.3f}s, timeline {tl.duration:.3f}s")
    add(bool(aus) and abs(vd - ad) < 0.06, "audio length", f"audio {ad:.3f}s")
    add((int(vs["width"]), int(vs["height"])) == (cfg["W"], cfg["H"]), "size", f"{vs['width']}x{vs['height']}")
    loud = audio.measure_loudness(video)
    au = cfg["audio"]
    add(loud["lufs"] is not None and abs(loud["lufs"] - au["lufs"]) <= 1.0, "loudness",
        f"{loud['lufs']} LUFS (target {au['lufs']})")
    add(loud["true_peak"] is not None and loud["true_peak"] <= au["true_peak"] + 0.6, "true peak",
        f"{loud['true_peak']} dBFS (max {au['true_peak']})")
    r = run(["ffmpeg", "-v", "info", "-nostdin", "-i", video, "-af", "silencedetect=noise=-50dB:d=0.6",
             "-vn", "-f", "null", "-"], capture=True)
    sil = re.findall(r"silence_start: ([\d.]+)", r.stderr.decode(errors="replace"))
    add(not sil, "no silent stretch", f"silences at {sil}" if sil else "continuous sound, ending included")
    r = run(["ffmpeg", "-v", "info", "-nostdin", "-i", video, "-vf", "blackdetect=d=0.8:pix_th=0.025:pic_th=0.995",
             "-an", "-f", "null", "-"], capture=True)
    blk = re.findall(r"black_start:([\d.]+)", r.stderr.decode(errors="replace"))
    add(not blk, "no long black", f"black at {blk}" if blk else "ok")
    sheet = contact_sheet(cfg, tl, video, od / f"contact_{cfg['fmt']}.jpg")
    res["contact_sheet"] = str(sheet)
    res["ok"] = all(c["ok"] for c in res["checks"])
    write_json(od / f"qc_{cfg['fmt']}.json", res)
    return res


def contact_sheet(cfg, tl, video, out: Path, cols=6, thumb_w=220):
    pts = []
    for q in tl.cues:
        pts.append(((q.start + q.end) / 2, f"{'T' if q.kind == 'title' else q.idx} {q.start:.1f}s"))
    if not pts:
        pts = [((s.f0 + s.f1) / 2 / tl.fps, f"shot {s.idx}") for s in tl.shots]
    ims = []
    for t, label in pts:
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                            "-vf", f"scale={thumb_w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
                           stdout=subprocess.PIPE)
        if r.stdout:
            import io
            im = Image.open(io.BytesIO(r.stdout)).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, im.width, 16], fill=(0, 0, 0))
            d.text((4, 2), label, fill=(255, 255, 255))
            ims.append(im)
    if not ims:
        return None
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (20, 20, 20))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88)
    return out
