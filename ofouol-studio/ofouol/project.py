"""Load a project.json, merge it with the library (defaults <- template <- theme
<- project), and build the frame-exact timeline: voice clips, cues, shots."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from .library import get_library
from .util import (CACHE, PROJECTS, StudioError, deep_merge, parse_time, read_json,
                   strip_tashkeel, log)

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


# ------------------------------------------------------------------ loading
def project_dir(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.suffix == ".json":
        return p.resolve().parent
    if p.is_dir() and (p / "project.json").exists():
        return p.resolve()
    d = PROJECTS / name_or_path
    if (d / "project.json").exists():
        return d
    raise StudioError(f"project '{name_or_path}' not found (looked in {d})")


def load_raw(name_or_path: str) -> tuple[dict, Path]:
    d = project_dir(name_or_path)
    return read_json(d / "project.json"), d


def resolve(raw: dict, pdir: Path, fmt: str | None = None) -> dict:
    """Return the fully merged settings for one output format."""
    lib = get_library()
    cfg = deep_merge(lib.defaults, {})
    tpl_name = raw.get("template")
    if tpl_name:
        tpl = dict(lib.template(tpl_name))
        tpl.pop("label", None); tpl.pop("about", None); tpl.pop("project", None)
        cfg = deep_merge(cfg, tpl)
    cfg = deep_merge(cfg, raw)
    theme_name = cfg.get("theme", "ice")
    style = deep_merge(lib.theme(theme_name), cfg.get("style", {}))
    fmt = fmt or (cfg.get("formats") or [cfg.get("format", "9x16")])[0]
    f = lib.format(fmt)
    layout = deep_merge(f["layout"], cfg.get("layout", {}).get(fmt, {}))
    cfg.update(style=style, fmt=fmt, W=f["w"], H=f["h"], layout=layout, dir=str(pdir),
               theme_name=theme_name)
    return cfg


# ------------------------------------------------------------------ media refs
def resolve_src(src: str, pdir: Path) -> dict:
    """Shot/voice source -> {'kind': video|image|color, 'path'|'color', 'url'?}."""
    if not src:
        raise StudioError("empty source")
    if src.startswith("mixkit:"):
        cid = src.split(":", 1)[1]
        return {"kind": "video", "path": CACHE / "media" / "mixkit" / f"{cid}.mp4",
                "url": f"https://assets.mixkit.co/videos/{cid}/{cid}-1080.mp4", "id": src}
    if src.startswith("color:"):
        return {"kind": "color", "color": src.split(":", 1)[1], "id": src}
    if src.startswith(("http://", "https://")):
        from .util import stable_hash
        ext = Path(src.split("?")[0]).suffix or ".mp4"
        return {"kind": "image" if ext.lower() in IMAGE_EXT else "video",
                "path": CACHE / "media" / "url" / f"{stable_hash(src)}{ext}", "url": src, "id": src}
    kind = "image"
    if src.startswith("image:"):
        src = src.split(":", 1)[1]
    p = Path(src)
    if not p.is_absolute():
        p = pdir / p
    if p.suffix.lower() not in IMAGE_EXT:
        kind = "video"
    return {"kind": kind, "path": p, "id": src}


# ------------------------------------------------------------------ timeline
@dataclass
class Clip:
    idx: int
    id: str
    src: dict
    tin: float
    tout: float
    start: float = 0.0
    speaker: str = ""
    lang: str = "ar"
    spec: dict = field(default_factory=dict)

    @property
    def dur(self):
        return self.tout - self.tin

    @property
    def end(self):
        return self.start + self.dur


@dataclass
class Cue:
    idx: int
    ar: str
    en: str
    start: float
    end: float
    kind: str = "cue"          # cue | title
    voice: str | None = None
    auto: bool = False         # timed by text length, not aligned


@dataclass
class Shot:
    idx: int
    spec: dict
    src: dict
    f0: int
    f1: int
    transition: str            # transition INTO this shot
    section: bool = False

    @property
    def frames(self):
        return self.f1 - self.f0


@dataclass
class Timeline:
    fps: int
    frames: int
    clips: list
    cues: list
    shots: list
    lead_in: float

    @property
    def duration(self):
        return self.frames / self.fps


def build_timeline(cfg: dict) -> Timeline:
    fps = int(cfg["fps"])
    pdir = Path(cfg["dir"])
    tl = cfg["timeline"]
    title = cfg.get("title") or {}
    lead_in = float(tl.get("lead_in", 0.0))
    has_title = bool(title.get("ar") or title.get("en"))
    title_end = has_title and tl.get("title_at", "end") == "end"      # the owner's rule: title card closes the video
    if has_title and not title_end:
        lead_in = max(lead_in, float(title.get("dur", 2.4)))

    # voice clips, laid end to end
    clips, t = [], lead_in
    for i, v in enumerate(cfg.get("voice", [])):
        tin, tout = parse_time(v.get("in", 0)), parse_time(v.get("out"))
        if tout is None or tout <= tin:
            raise StudioError(f"voice[{i}] needs out > in (got in={v.get('in')} out={v.get('out')})")
        gap = float(v.get("gap", tl.get("voice_gap", 0.2) if i else 0.0))
        c = Clip(i, v.get("id", f"v{i + 1}"), resolve_src(v["src"], pdir), tin, tout, t + gap,
                 v.get("speaker", ""), v.get("lang", "ar"), v)
        clips.append(c)
        t = c.end
    end_t = t + float(tl.get("tail", 0.5)) if clips else max(t, float(tl.get("min_dur", 6.0)))
    title_t = None
    if title_end:
        title_t = (t + float(tl.get("title_gap", 0.25))) if clips else max(0.0, end_t - float(title.get("dur", 2.4)))
        end_t = title_t + float(title.get("dur", 2.4))
    if cfg.get("duration"):
        end_t = float(cfg["duration"])
    frames = int(round(end_t * fps))
    dur = frames / fps
    by_id = {c.id: c for c in clips}

    # cues
    cues: list[Cue] = []
    if has_title:
        t0, t1 = (title_t, dur) if title_end else (0.0, lead_in)
        cues.append(Cue(-1, strip_tashkeel(title.get("ar", "")), title.get("en", ""), t0, t1, "title"))
    pending: dict[str, list] = {}
    last_voice = clips[0].id if clips else None
    for i, q in enumerate(cfg.get("cues", [])):
        # Quran and poetry keep their tashkeel when the cue says so ("keep_tashkeel": true)
        ar = (q.get("ar", "") if q.get("keep_tashkeel") else strip_tashkeel(q.get("ar", ""))).strip()
        en = (q.get("en") or "").strip()
        voice = q.get("voice", last_voice)
        last_voice = voice
        if "t" in q:
            s, e = (parse_time(x) for x in q["t"])
            cues.append(Cue(i, ar, en, s, e, voice=voice))
        elif "at" in q:
            if voice not in by_id:
                raise StudioError(f"cue {i} uses 'at' but voice '{voice}' does not exist")
            c = by_id[voice]
            s, e = (parse_time(x) for x in q["at"])
            cues.append(Cue(i, ar, en, c.start + (s - c.tin), c.start + (e - c.tin), voice=voice))
        else:
            cue = Cue(i, ar, en, 0, 0, voice=voice, auto=True)
            cues.append(cue)
            pending.setdefault(voice, []).append(cue)
    for vid, group in pending.items():           # spread un-timed cues over their clip
        c = by_id.get(vid)
        span = (c.start, c.end) if c else (lead_in, dur)
        w = [max(4, len(x.ar) or len(x.en)) for x in group]
        tot, acc = sum(w), span[0]
        for x, wi in zip(group, w):
            x.start = acc
            acc += (span[1] - span[0]) * wi / tot
            x.end = acc
    cues.sort(key=lambda x: (x.start, x.idx))
    gap_fill = float(tl.get("cue_fill_gap", 0.35))
    body = [q for q in cues if q.kind == "cue"]
    for a, b in zip(body, body[1:]):            # close tiny gaps so text does not flicker
        if 0 < b.start - a.end <= gap_fill:
            a.end = b.start
        if a.end > b.start:
            a.end = b.start

    # shots
    specs = cfg.get("shots", [])
    if not specs:
        raise StudioError("project has no shots")
    body_by_idx = {q.idx: q for q in body}
    bounds: list = [None] * (len(specs) + 1)
    bounds[0], bounds[-1] = 0.0, dur
    lead = float(tl.get("shot_lead", 0.0))        # the picture changes a touch before its line
    for i, s in enumerate(specs):
        if "until" in s:                          # ends at a time, at the title card, or at a cue's start: "cue:4"
            u = s["until"]
            if u == "title":
                if title_t is None:
                    raise StudioError(f"shot {i} until 'title' but the video has no closing title card")
                bounds[i + 1] = title_t - lead
            elif isinstance(u, str) and u.startswith("cue:"):
                k = int(u[4:])
                if k not in body_by_idx:
                    raise StudioError(f"shot {i} until cue:{k} but that cue does not exist")
                bounds[i + 1] = max(0.0, body_by_idx[k].start - lead)
            else:
                bounds[i + 1] = parse_time(u)
        elif "dur" in s and bounds[i] is not None:   # after an un-timed shot, 'dur' cannot anchor
            bounds[i + 1] = bounds[i] + float(s["dur"])
    bounds[-1] = dur
    # fill the unknown bounds evenly between known ones
    i = 0
    while i < len(bounds):
        if bounds[i] is None:
            j = i
            while bounds[j] is None:
                j += 1
            a, b, n = bounds[i - 1], bounds[j], j - i + 1
            for k in range(i, j):
                bounds[k] = a + (b - a) * (k - i + 1) / n
            i = j
        i += 1
    fb = [min(frames, max(0, int(round(b * fps)))) for b in bounds]
    for k in range(1, len(fb)):
        fb[k] = max(fb[k], fb[k - 1] + 1)
    if fb[-1] != frames:
        log(f"note: shot timings end at {fb[-1] / fps:.2f}s, video is {dur:.2f}s; last shot adjusted")
        fb[-1] = frames
        if fb[-1] <= fb[-2]:
            raise StudioError("shot durations exceed the video length; shorten earlier shots")
    style = cfg["style"]
    shots = []
    for i, s in enumerate(specs):
        s = dict(s)
        s.update(s.get("by_format", {}).get(cfg["fmt"], {}))
        if title_t is not None and i > 0 and abs(fb[i] / fps - (title_t - lead)) < 2 / fps:
            s["_title"] = True                    # the cut into the title card gets its own sound
        tr = s.get("transition") or (style["transitions"]["section"] if s.get("section")
                                     else style["transitions"]["default"])
        if i == 0:
            tr = s.get("transition", "cut")
        if s.get("lipsync"):                      # footage synced to the speech (see sync.py)
            off = (cfg.get("sync") or {}).get(s["src"])
            if off is None:
                raise StudioError(f"shot {i}: lipsync needs `studio sync <project> {s['src']}` first")
            t0 = fb[i] / fps
            want = s["lipsync"] if isinstance(s["lipsync"], str) else None
            c = next((c for c in clips if (want in (None, c.id)) and c.start - 0.05 <= t0 < c.end), None) or \
                next((c for c in clips if want in (None, c.id)), None)
            if c is None:
                raise StudioError(f"shot {i}: no voice clip to lip-sync with")
            s["in"] = max(0.0, c.tin + (t0 - c.start) - off)
        shots.append(Shot(i, s, resolve_src(s["src"], pdir), fb[i], fb[i + 1], tr, bool(s.get("section"))))
    return Timeline(fps, frames, clips, cues, shots, lead_in)


def load(name_or_path: str, fmt: str | None = None):
    raw, pdir = load_raw(name_or_path)
    cfg = resolve(raw, pdir, fmt)
    return cfg, build_timeline(cfg)
