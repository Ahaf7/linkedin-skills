"""Subtitle files (Arabic, English, bilingual SRT + VTT) and the ready-to-paste
post caption (Arabic + English + sources + the category's 5 hashtags)."""
from __future__ import annotations

from pathlib import Path

from .library import get_library


def _ts(t, sep=","):
    t = max(0.0, t)
    h, r = divmod(int(round(t * 1000)), 3600000)
    m, r = divmod(r, 60000)
    s, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def _cues(tl):
    return [q for q in tl.cues if q.kind == "cue" and (q.ar or q.en)]


def srt(tl, which="both") -> str:
    out = []
    for i, q in enumerate(_cues(tl), 1):
        lines = {"ar": [q.ar], "en": [q.en], "both": [q.ar, q.en]}[which]
        lines = [x for x in lines if x]
        if not lines:
            continue
        out.append(f"{i}\n{_ts(q.start)} --> {_ts(q.end)}\n" + "\n".join(lines) + "\n")
    return "\n".join(out)


def vtt(tl) -> str:
    body = []
    for q in _cues(tl):
        body.append(f"{_ts(q.start, '.')} --> {_ts(q.end, '.')}\n" + "\n".join(x for x in (q.ar, q.en) if x) + "\n")
    return "WEBVTT\n\n" + "\n".join(body)


def caption(cfg) -> str:
    """One complete caption block, ready to paste (user's standing request)."""
    meta = cfg.get("meta", {})
    brand = get_library().brand
    parts = []
    if meta.get("caption_ar"):
        parts.append(meta["caption_ar"].strip())
    if meta.get("caption_en"):
        parts.append(meta["caption_en"].strip())
    srcs = cfg.get("sources") or []
    if srcs:
        lines = ["المصادر | Sources:"]
        for s in srcs:
            bits = [s.get("program"), s.get("episode"), s.get("title"), s.get("speaker")]
            line = " — ".join(b for b in bits if b)
            if s.get("handles"):
                line += " (" + ", ".join(s["handles"]) + ")"
            if s.get("url"):
                line += f"\n{s['url']}"
                if s.get("t"):
                    line += f"  [{s['t'][0]} - {s['t'][1]}]"
            lines.append("• " + line)
        parts.append("\n".join(lines))
    cat = meta.get("category")
    tags = meta.get("hashtags") or (brand["hashtags"].get(cat, {}).get("tags") if cat else None)
    if tags:
        parts.append(" ".join(tags[:5]))
    return "\n\n".join(parts) + "\n"


def export_all(cfg, tl, od: Path):
    base = f"{cfg.get('meta', {}).get('slug') or Path(cfg['dir']).name}_{cfg['fmt']}"
    (od / f"{base}.ar.srt").write_text(srt(tl, "ar"), encoding="utf-8")
    (od / f"{base}.en.srt").write_text(srt(tl, "en"), encoding="utf-8")
    (od / f"{base}.srt").write_text(srt(tl, "both"), encoding="utf-8")
    (od / f"{base}.vtt").write_text(vtt(tl), encoding="utf-8")
    (od / "caption.txt").write_text(caption(cfg), encoding="utf-8")
