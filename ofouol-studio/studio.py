#!/usr/bin/env python3
"""OFOUOL Studio — command line.

    python3 studio.py new NAME --template speech-montage --theme ice
    python3 studio.py make NAME            # everything below in one call, short summary only
    python3 studio.py check NAME            # cheap checks, no rendering
    python3 studio.py fetch NAME            # download Mixkit shots / audio URLs
    python3 studio.py still NAME --t 12.5   # one frame as PNG (look at the design)
    python3 studio.py preview NAME          # 540p fast preview + contact sheet
    python3 studio.py render NAME [--format all]
    python3 studio.py qc NAME               # loudness, silence, black, sync, contact sheet
    python3 studio.py done NAME             # record shots/speakers as used
    python3 studio.py serve                 # web interface on http://localhost:8765

Run `python3 studio.py -h` or `studio.py CMD -h` for every option."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ofouol.util import PROJECTS, StudioError, log, read_json, write_json, parse_time  # noqa: E402


def _formats(args, cfg_formats):
    if getattr(args, "format", None) == "all":
        return list(cfg_formats)
    if getattr(args, "format", None):
        return [args.format]
    return list(cfg_formats)[:1]


def _project_formats(name):
    from ofouol.project import load_raw, resolve
    raw, pdir = load_raw(name)
    cfg = resolve(raw, pdir)
    return cfg.get("formats") or [cfg.get("format", "9x16")]


def cmd_new(a):
    from ofouol.library import get_library
    lib = get_library()
    tpl = lib.template(a.template)
    d = PROJECTS / a.name
    if (d / "project.json").exists() and not a.force:
        raise StudioError(f"{d} exists (use --force to overwrite)")
    proj = json.loads(json.dumps(tpl.get("project", {})))
    proj = {"template": a.template, **proj}
    proj.setdefault("meta", {})
    proj["meta"].update({"title": a.title or proj["meta"].get("title", a.name), "slug": a.name,
                         "date": dt.date.today().isoformat()})
    if a.theme:
        proj["theme"] = a.theme
    if a.format:
        proj["formats"] = a.format.split(",")
    (d / "media").mkdir(parents=True, exist_ok=True)
    write_json(d / "project.json", proj)
    print(d / "project.json")


def cmd_check(a):
    from ofouol.qc import preflight
    issues = preflight(a.name, a.format)
    order = {"error": 0, "warn": 1, "info": 2}
    for lvl, msg in sorted(issues, key=lambda x: order.get(x[0], 3)):
        print(f"{lvl.upper():5} {msg}")
    errs = sum(1 for l, _ in issues if l == "error")
    print(f"-- {errs} error(s), {sum(1 for l, _ in issues if l == 'warn')} warning(s)")
    return 1 if errs else 0


def cmd_fetch(a):
    from ofouol.fetch import fetch_project
    r = fetch_project(a.name)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 1 if r["missing"] else 0


def cmd_render(a, quality="final"):
    from ofouol.render import render
    outs = []
    for fmt in _formats(a, _project_formats(a.name)):
        outs.append(render(a.name, fmt, quality, parse_time(a.t_from), parse_time(a.t_to), a.workers))
    if quality == "preview" and not (a.t_from or a.t_to):
        from ofouol.project import load
        from ofouol.qc import contact_sheet
        for o in outs:
            fmt = o.stem.split("_")[-1]
            cfg, tl = load(a.name, fmt)
            s = contact_sheet(cfg, tl, o, o.parent / f"contact_preview_{fmt}.jpg", thumb_w=180)
            print(s)
    for o in outs:
        print(o)


def cmd_make(a):
    """check -> fetch -> render -> qc -> subs in one call, printing only a short summary
    (full progress in out/make.log). The cheapest way to produce or re-produce a video."""
    import os
    import time
    from ofouol.project import load_raw
    from ofouol.qc import preflight, final
    from ofouol.fetch import fetch_project
    from ofouol.render import render
    from ofouol.project import load
    from ofouol import subtitles
    _, pdir = load_raw(a.name)
    od = pdir / "out"
    od.mkdir(exist_ok=True)
    os.environ["OFOUOL_LOG"] = str(od / "make.log")
    (od / "make.log").write_text("", encoding="utf-8")
    t0 = time.time()
    issues = preflight(a.name)
    errs = [m for l, m in issues if l == "error"]
    warns = [m for l, m in issues if l == "warn"]
    print(f"check: {len(errs)} error(s), {len(warns)} warning(s)")
    for m in (errs + warns)[: a.show]:
        print("  " + m[:160])
    if errs:
        return 1
    r = fetch_project(a.name)
    if r["missing"]:
        print("missing media:")
        for m in r["missing"]:
            print("  " + m[:160])
        return 1
    quality = "preview" if a.preview else "final"
    rc = 0
    for fmt in _formats(a, _project_formats(a.name)):
        out = render(a.name, fmt, quality)
        line = f"{fmt}: {out.relative_to(pdir)}"
        if quality == "final":
            q = final(a.name, fmt)
            bad = [c for c in q["checks"] if not c["ok"]]
            line += "  qc PASS" if not bad else "  qc FAIL: " + "; ".join(f"{c['check']} {c['detail']}" for c in bad)
            rc |= 0 if q["ok"] else 1
            cfg, tl = load(a.name, fmt)
            subtitles.export_all(cfg, tl, od)
        print(line)
    if quality == "final":
        print(f"caption: {(od / 'caption.txt').relative_to(pdir)}")
    print(f"done in {time.time() - t0:.0f}s (details: out/make.log)")
    return rc


def cmd_still(a):
    from ofouol.project import load
    from ofouol.textlayer import build_layers
    from ofouol.video import render_still
    fmts = _formats(a, _project_formats(a.name))
    for fmt in fmts:
        cfg, tl = load(a.name, fmt)
        W, H = cfg["W"], cfg["H"]
        if a.half:
            W, H = W // 2, H // 2
        layers = build_layers(cfg, tl, W, H)
        times = [parse_time(t) for t in a.t] if a.t else \
            [(q.start + q.end) / 2 for q in tl.cues][: a.max]
        od = Path(cfg["dir"]) / "out" / "stills"
        od.mkdir(parents=True, exist_ok=True)
        for t in times:
            f = min(tl.frames - 1, int(round(t * tl.fps)))
            im = render_still(cfg, tl, layers, f, W, H, cfg.get("design"))
            p = od / f"still_{fmt}_{t:06.2f}.png"
            im.save(p)
            print(p)


def cmd_qc(a):
    from ofouol.qc import final
    rc = 0
    for fmt in _formats(a, _project_formats(a.name)):
        r = final(a.name, fmt, a.video)
        for c in r["checks"]:
            print(f"{'PASS' if c['ok'] else 'FAIL'}  {c['check']:<18} {c['detail']}")
        print("contact sheet:", r.get("contact_sheet"))
        rc |= 0 if r["ok"] else 1
    return rc


def cmd_subs(a):
    from ofouol.project import load
    from ofouol import subtitles
    for fmt in _formats(a, _project_formats(a.name)):
        cfg, tl = load(a.name, fmt)
        od = Path(cfg["dir"]) / "out"
        od.mkdir(exist_ok=True)
        subtitles.export_all(cfg, tl, od)
        print(od)


def cmd_caption(a):
    from ofouol.project import load
    from ofouol import subtitles
    cfg, _ = load(a.name)
    print(subtitles.caption(cfg))


def cmd_status(a):
    from ofouol.render import status
    for q, i, src, s, e, ok in status(a.name, a.format):
        print(f"{q:7} shot {i:3d} {s:7.2f}-{e:7.2f}s  {'cached ' if ok else 'pending'}  {src}")


def cmd_timeline(a):
    from ofouol.project import load
    cfg, tl = load(a.name, a.format)
    print(f"{cfg['fmt']} {cfg['W']}x{cfg['H']} {tl.fps}fps  duration {tl.duration:.2f}s  theme {cfg['theme_name']}")
    for c in tl.clips:
        print(f"voice {c.id:6} {c.start:6.2f}-{c.end:6.2f}s  src {c.tin:.2f}-{c.tout:.2f}  {c.speaker}")
    for q in tl.cues:
        print(f"cue   {str(q.idx):6} {q.start:6.2f}-{q.end:6.2f}s  {'(auto) ' if q.auto else ''}{q.ar} | {q.en}")
    for s in tl.shots:
        print(f"shot  {s.idx:<6} {s.f0 / tl.fps:6.2f}-{s.f1 / tl.fps:6.2f}s  {s.transition:10} {s.src.get('id')}  "
              f"{s.spec.get('sfx', '')}")


def cmd_align(a):
    from ofouol.align import align_project
    for n in align_project(a.name, a.model, a.force):
        print(n)


def cmd_transcribe(a):
    from ofouol.align import transcribe
    words = transcribe(a.file, parse_time(a.t_from) or 0.0, parse_time(a.t_to), a.lang, a.model)
    line, t0 = [], None
    for w in words:
        t0 = w["s"] if t0 is None else t0
        line.append(w["w"])
        if w["w"].endswith((".", "؟", "?", "،", ",")) or len(line) >= 10:
            print(f"{t0:9.2f}-{w['e']:9.2f}  {' '.join(line)}")
            line, t0 = [], None
    if line:
        print(f"{t0:9.2f}-{words[-1]['e']:9.2f}  {' '.join(line)}")


def cmd_separate(a):
    from ofouol.separate import vocals
    from ofouol.util import media_duration
    t0 = parse_time(a.t_from) or 0.0
    t1 = parse_time(a.t_to) or media_duration(a.file)
    wav, off = vocals(a.file, t0, t1 - t0, margin=0.0)
    print(wav)


def cmd_sync(a):
    from ofouol.sync import sync_project
    off, conf = sync_project(a.name, a.upload, a.voice)
    print(f"{a.upload}: episode time = upload time + {off:.3f}s  (confidence {conf:.1f})")
    return 0 if conf >= 3 else 1


def cmd_library(a):
    from ofouol.library import get_library
    s = get_library().summary()
    if a.kind:
        print(json.dumps(s[a.kind], ensure_ascii=False, indent=1))
    else:
        for k, v in s.items():
            print(f"{k}: {', '.join(v) if isinstance(v, (list, dict)) else v}")


def cmd_sfx(a):
    from ofouol.audio import sound, write_wav
    out = Path(a.out or "sfx_preview")
    out.mkdir(parents=True, exist_ok=True)
    from ofouol.library import get_library
    names = a.names or list(get_library().sfx)
    for n in names:
        x, meta = sound(n)
        write_wav(out / f"{n}.wav", x[: int(min(len(x), 48000 * a.seconds))], "pcm_s16le")
        print(out / f"{n}.wav", meta)


def cmd_done(a):
    from ofouol.project import load
    from ofouol.registry import mark_done
    cfg, tl = load(a.name)
    print(json.dumps(mark_done(cfg, tl), ensure_ascii=False))


def cmd_clean(a):
    import shutil
    from ofouol.project import project_dir
    d = project_dir(a.name) / ".build"
    shutil.rmtree(d, ignore_errors=True)
    print("removed", d)


def cmd_ui_bundle(a):
    """Embed a snapshot of the library in ui/index.html so the page also works
    on its own (phone / published page), without the local server."""
    import re
    from ofouol.library import get_library
    from ofouol.util import ROOT, read_json
    lib = get_library()
    s = lib.summary()
    s["brand"] = lib.brand
    reg = read_json(lib.root / "registry" / "broll.json")
    s["registry"] = {"used": reg["used"], "never": reg["never"]}
    blob = json.dumps(s, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    p = ROOT / "ui" / "index.html"
    html = p.read_text(encoding="utf-8")
    html, n = re.subn(r"/\*LIB\*/.*?/\*LIB\*/", lambda m: "/*LIB*/" + blob + "/*LIB*/", html, count=1, flags=re.S)
    if not n:
        raise StudioError("LIB markers not found in ui/index.html")
    p.write_text(html, encoding="utf-8")
    print(p, f"({len(blob) // 1024} KB library snapshot)")


def cmd_serve(a):
    from ofouol.server import serve
    serve(a.host, a.port)


def main(argv=None):
    p = argparse.ArgumentParser(prog="studio", description="OFOUOL Studio")
    sub = p.add_subparsers(dest="cmd", required=True)

    def sp(name, fn, help_, fmt=True, name_arg=True):
        s = sub.add_parser(name, help=help_)
        if name_arg:
            s.add_argument("name", help="project folder name in projects/ (or a path)")
        if fmt:
            s.add_argument("--format", help="9x16 | 16x9 | 1x1 | all (default: the project's first)")
        s.set_defaults(fn=fn)
        return s

    s = sp("new", cmd_new, "create a project from a template", fmt=False)
    s.add_argument("--template", default="speech-montage")
    s.add_argument("--theme")
    s.add_argument("--format", help="comma list, e.g. 9x16,1x1")
    s.add_argument("--title")
    s.add_argument("--force", action="store_true")
    sp("check", cmd_check, "pre-render checks (text, timing, safe area, B-roll registry, cut points)")
    sp("fetch", cmd_fetch, "download media the project points to", fmt=False)
    for nm, q in (("preview", "preview"), ("render", "final")):
        s = sp(nm, lambda a, q=q: cmd_render(a, q), f"{q} render (only changed segments are re-rendered)")
        s.add_argument("--from", dest="t_from", help="render only from this time (seconds or m:ss)")
        s.add_argument("--to", dest="t_to")
        s.add_argument("--workers", type=int)
    s = sp("still", cmd_still, "render single frames as PNG (cheapest visual check)")
    s.add_argument("--t", nargs="*", help="times; default: middle of each cue")
    s.add_argument("--max", type=int, default=4)
    s.add_argument("--half", action="store_true", help="half resolution")
    s = sp("qc", cmd_qc, "quality check of the exported video")
    s.add_argument("--video")
    sp("subs", cmd_subs, "write SRT/VTT subtitles and caption.txt")
    sp("caption", cmd_caption, "print the ready-to-paste post caption", fmt=False)
    sp("status", cmd_status, "which segments are cached")
    s = sp("make", cmd_make, "check, fetch, render, qc and subtitles in one call, short summary only")
    s.add_argument("--preview", action="store_true", help="540p preview instead of the final export")
    s.add_argument("--show", type=int, default=5, help="how many warnings to print")
    sp("timeline", cmd_timeline, "print the resolved timeline")
    s = sp("align", cmd_align, "time cues to the speech with Whisper (writes 'at' into project.json)", fmt=False)
    s.add_argument("--model", default="small")
    s.add_argument("--force", action="store_true")
    s = sub.add_parser("transcribe", help="word-timed transcript of a stretch of audio (cached)")
    s.add_argument("file")
    s.add_argument("--from", dest="t_from")
    s.add_argument("--to", dest="t_to")
    s.add_argument("--lang")
    s.add_argument("--model", default="small")
    s.set_defaults(fn=cmd_transcribe)
    s = sub.add_parser("separate", help="remove a music bed under speech (MDX-Net, cached); "
                                         "or set \"separate\": true on a voice clip")
    s.add_argument("file")
    s.add_argument("--from", dest="t_from")
    s.add_argument("--to", dest="t_to")
    s.set_defaults(fn=cmd_separate)
    s = sp("sync", cmd_sync, "find where an uploaded recording sits in the episode (for lipsync shots)", fmt=False)
    s.add_argument("upload", help="path inside the project, e.g. media/upload.mov")
    s.add_argument("--voice", help="voice clip id to search around (default: all)")
    s = sub.add_parser("library", help="list themes, fonts, sounds, transitions ...")
    s.add_argument("kind", nargs="?", help="formats|themes|templates|fonts|grades|motions|transitions|sounds|designs")
    s.set_defaults(fn=cmd_library)
    s = sub.add_parser("sfx", help="export library sounds as WAV to listen to")
    s.add_argument("names", nargs="*")
    s.add_argument("--out")
    s.add_argument("--seconds", type=float, default=8.0)
    s.set_defaults(fn=cmd_sfx)
    sp("done", cmd_done, "record the finished video's shots and speakers in the registry", fmt=False)
    sp("clean", cmd_clean, "delete cached segments and mixes", fmt=False)
    s = sub.add_parser("ui-bundle", help="refresh the library snapshot inside ui/index.html")
    s.set_defaults(fn=cmd_ui_bundle)
    s = sub.add_parser("serve", help="web interface")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)
    s.set_defaults(fn=cmd_serve)

    a = p.parse_args(argv)
    try:
        return a.fn(a) or 0
    except StudioError as e:
        log(f"error: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
