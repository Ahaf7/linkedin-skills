"""Account memory kept in the repo: which B-roll is used or banned, which
videos, topics and speakers were already published."""
from __future__ import annotations

import datetime as dt

from .util import LIB, read_json, write_json

BROLL = LIB / "registry" / "broll.json"
VIDEOS = LIB / "registry" / "videos.json"


def broll():
    return read_json(BROLL)


def videos():
    return read_json(VIDEOS)


def check(cfg, tl) -> list[tuple[str, str]]:
    reg = broll()
    issues = []
    seen = {}
    for s in tl.shots:
        sid = s.src.get("id")
        if s.src["kind"] == "color":
            continue
        if sid in reg["never"]:
            issues.append(("error", f"shot {s.idx}: {sid} is on the never-use list ({reg['never'][sid]})"))
        elif sid in reg["used"] and not s.spec.get("reuse_ok"):
            issues.append(("warn", f"shot {s.idx}: {sid} was already used in {reg['used'][sid]} (pick a fresh shot "
                                   f"or set \"reuse_ok\": true)"))
        if sid in reg.get("windows", {}):
            issues.append(("info", f"shot {s.idx}: {sid} usable window: {reg['windows'][sid]}"))
        if sid in seen and not s.spec.get("repeat_ok"):
            issues.append(("warn", f"shot {s.idx}: {sid} repeats shot {seen[sid]} inside this video"))
        seen.setdefault(sid, s.idx)
    vids = videos()
    speakers = {c.speaker for c in tl.clips if c.speaker} | set(cfg.get("meta", {}).get("speakers", []))
    if vids and speakers:
        last = set(vids[-1].get("speakers", []))
        rep = speakers & last
        if rep:
            issues.append(("warn", f"speaker(s) {', '.join(sorted(rep))} were in the previous video "
                                   f"('{vids[-1]['title']}'): vary the voices"))
        recent = [v for v in vids[-5:]]
        for sp in speakers:
            k = sum(sp in v.get("speakers", []) for v in recent)
            if k >= 2:
                issues.append(("warn", f"speaker {sp} appears in {k} of the last {len(recent)} videos"))
    title = (cfg.get("meta", {}).get("title") or "").strip()
    if title and any(title == v.get("title") for v in vids):
        issues.append(("warn", f"a video titled '{title}' already exists: topics should not repeat"))
    issues += content_rules(cfg, tl)
    return issues


def content_rules(cfg, tl) -> list[tuple[str, str]]:
    """The owner's standing rules on research, sources and reciters (IDENTITY.md)."""
    from .library import get_library
    issues = []
    meta = cfg.get("meta", {})
    res = meta.get("research") or {}
    refs = [r for r in res.get("references", []) if r]
    if not (res.get("summary") or "").strip() or len(refs) < 2:
        issues.append(("warn", "meta.research: research the topic in depth first (facts, story, exact texts, "
                               "several voices) and note a summary + at least 2 reliable references"))
    single = get_library().brand.get("single_network", {})
    names = [n for n in single.get("programs", []) if n]
    srcs = cfg.get("sources", [])
    if srcs and names:
        def from_net(x):
            text = " ".join(str(x.get(k, "")) for k in ("network", "program", "url"))
            return any(n in text for n in names)
        if all(from_net(x) for x in srcs):
            issues.append(("warn", f"all sources are {single.get('label', 'one network')} shows: mix in other "
                                   f"networks ({', '.join(single.get('others', [])[:6])} ...)"))
    if meta.get("category") == "poetry" and tl.clips:
        lips = [(s.f0 / tl.fps, s.f1 / tl.fps) for s in tl.shots if s.spec.get("lipsync")]
        for c in tl.clips:
            seen = sum(max(0.0, min(b, c.end) - max(a, c.start)) for a, b in lips)
            if seen < 0.5 * c.dur:
                issues.append(("warn", f"voice {c.id} ({c.speaker or 'reciter'}): poetry uses only reciters filmed on "
                                       f"camera; add a lipsync shot of the recording over this clip"))
    return issues


def mark_done(cfg, tl):
    reg = broll()
    meta = cfg.get("meta", {})
    label = f"{meta.get('title', cfg['dir'])} ({meta.get('date') or dt.date.today().isoformat()})"
    for s in tl.shots:
        sid = s.src.get("id")
        if sid and s.src["kind"] != "color" and sid.startswith("mixkit:"):
            reg["used"].setdefault(sid, label)
    write_json(BROLL, reg, indent=1)
    vids = videos()
    entry = {"n": (vids[-1]["n"] + 1) if vids else 1, "date": meta.get("date") or dt.date.today().isoformat(),
             "title": meta.get("title", ""), "title_en": meta.get("title_en", ""),
             "category": meta.get("category", ""), "theme": cfg.get("theme_name"),
             "speakers": sorted({c.speaker for c in tl.clips if c.speaker} | set(meta.get("speakers", [])))}
    if not any(v.get("title") == entry["title"] and v.get("date") == entry["date"] for v in vids):
        vids.append(entry)
        write_json(VIDEOS, vids, indent=1)
    return entry
