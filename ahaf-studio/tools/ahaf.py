#!/usr/bin/env python3
"""NFQ (نَفَقْ) production tool (file name kept from the AHAF era). Run with the studio venv (see setup.sh).

  python tools/ahaf.py prep     <slug>              scene timing from the narration -> render.json
  python tools/ahaf.py render   <slug> [--preview] [--scene s03,s04] [--force]
                                                    render only scenes whose data or engine code changed
  python tools/ahaf.py mix      <slug>              narration + SFX + bed, loudness -14 LUFS / -1.5 dBTP
  python tools/ahaf.py assemble <slug> [--preview]  concat scene clips + mux audio -> out/<slug>.mp4
  python tools/ahaf.py srt      <slug>              subtitles from the phrase timings
  python tools/ahaf.py qc       <slug> [--preview]  ffprobe, loudness, black/silence checks, contact sheet
  python tools/ahaf.py cover    <slug>              cover still -> out/cover.png
  python tools/ahaf.py stills   <slug> [s04:125 sheet ...]
                                                    review frames (default: every scene at 70%) -> out/stills/sheet.jpg
  python tools/ahaf.py docs     <slug>              script.md + storyboard.md from project.json and real timings
  python tools/ahaf.py caption  <slug>              publish/caption.md: post caption with sources (YouTube + social)
  python tools/ahaf.py all      <slug> [--preview]  prep, render, mix, assemble, srt, qc, caption

The narration (tools/voice.py build) must exist first. Outputs stay in projects/<slug>/out (git-ignored)."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import sfx  # noqa: E402

STUDIO = Path(__file__).resolve().parent.parent
ENGINE = STUDIO / "engine"
SR = 48000
DARK_MARK: set = set()  # visual types with light backgrounds (dark watermark); none since the v1 restyle
BRANDDIR = ENGINE / "public" / "brand"  # git-ignored (public repo); tools/brandkit.py rebuilds the derived files
LOGO = BRANDDIR / "nfq-identity.png"  # official NFQ identity image, unmodified
OUTRO = BRANDDIR / "nfq-outro-1080p.mp4"  # 1080p mezzanine of the official outro (picture unchanged, no audio)
SFX_DB = {"sea": -27, "wind": -30, "crowd": -27, "clock": -24, "footsteps": -26, "horn": -20, "impact_soft": -12,
          "riser": -22, "whoosh": -20, "pop": -20, "page_turn": -20, "pen": -24, "clank": -18, "tick": -20,
          "drop": -16, "stamp": -14, "slide": -20, "buzz": -24, "sting": -12}


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, **kw)


def proj(slug):
    pdir = STUDIO / "projects" / slug
    return pdir, json.loads((pdir / "project.json").read_text())


def read_wav(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        x = x.reshape(-1, w.getnchannels())
        return (np.repeat(x, 2, 1) if x.shape[1] == 1 else x), w.getframerate()


def write_wav(p, x):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ prep
def brand_cta():
    """The one closing request of every video (founder, 2026-12-16), from engine/src/brand.ts."""
    brand = (ENGINE / "src" / "brand.ts").read_text(encoding="utf-8")
    return {k: re.search(rf"{k}: '([^']+)'", brand).group(1)
            for k in ("narration", "captionAsk", "sloganNarration", "endSloganNarration", "endFollowNarration", "endPhraseNarration")}


# brand closings: no watermark, no default captions, designed fades to black. `closing-short` is the outro of every
# video from EP.002 v3 (founder standards, 2026-12-16, docs/standards.md): «للقصّةِ عُمقٌ آخر.» + the follow mark,
# at most 5 s with the pause before it. `closing-follow` (EP.002 v1-v2) and `closing` (EP.001) are superseded.
# `closing-question` is the outro from EP.003 (founder's hybrid directive, 2026-12-18, docs/hybrid-style.md §2):
# the video's discussion question, then the logo, then ONE follow request, 5-6 s with the short pause before it.
# Founder 2026-12-21: the channel's slogan comes after the question and before the follow request («شعار نَفَقْ…
# المفروض يطلع بالخاتمة بعد سؤال النقاش وقبل طلب المتابعة… عادي لو وصل دقيقة كاملة»): about 5.5 s more, so the
# outro limit is 11 s and the whole video still at most 60 s (6 s without the slogan, EP.003 v1).
# `closing-slogan` is THE outro from EP.004 (founder, 2026-12-21/22, official for every coming episode): the discussion
# question is the story's last line (its own scene, spoken and on screen, outside the outro), then a short cinematic
# pause of 0.3-0.5 s (that scene's `hold`, no fade to black: the scene hands over to the outro's ring), then the outro,
# 5-6 s: the identity image, the slogan spoken (approved EP.001 takes), the follow mark whose + turns into ✓. «تابع
# نَفَق» is spoken only if it still fits 6 s, else shown without voice (it does not fit with the 5.2 s slogan).
# Effects only, no music: the room tone under the story runs on through the outro, so it is not in END_VISUALS.
CLOSING = ("closing", "outro", "closing-follow", "closing-short", "closing-question", "closing-slogan")
END_VISUALS = ("closing", "closing-follow", "closing-short", "closing-question")  # the story bed stops at the first
OUTRO_MAX = {"closing-short": 5.0,     # founder standards 2026-12-16: 4-5 s at most with the pause
             "closing-question": 11.0,  # hybrid directive 2026-12-18: 5-6 s, + the slogan (2026-12-21)
             "closing-slogan": 6.0}     # founder 2026-12-22: the outro alone, 5-6 s; the pause is not counted
PAUSE_S = (0.4, 0.7)       # founder: a deliberate pause between the story's end and the outro
PAUSE_BY = {"closing-slogan": (0.3, 0.5)}   # «وقفة سينمائية قصيرة: 0.3–0.5 ثانية» (founder, 2026-12-22)
OUTRO_ALONE = ("closing-slogan",)           # limit on the outro scene alone (the question is part of the story)


def outro_check(P, scenes, fps):
    """Founder standards (2026-12-16): the story ends with a deliberate 0.4-0.7 s pause (the last story scene's `hold`,
    dimmed by its `fade_out`), then the outro: pause + outro scene <= 5 s (closing-short) or 6 s (closing-question).
    Returns (pause_s, outro_s, limit_s) or None."""
    k = next((i for i, s in enumerate(P["scenes"]) if s["visual"] in OUTRO_MAX), None)
    if k is None or k == 0:
        return None
    vis = P["scenes"][k]["visual"]
    OUTRO_MAX_S, (p0, p1) = OUTRO_MAX[vis], PAUSE_BY.get(vis, PAUSE_S)
    pause = float(P["scenes"][k - 1].get("hold", 0))
    outro = scenes[k]["dur"] / fps
    counted = outro if vis in OUTRO_ALONE else pause + outro
    ok_p, ok_o = p0 <= pause <= p1, counted <= OUTRO_MAX_S + 1e-6
    if not ok_p:
        print(f"prep: WARNING pause before the outro is {pause:.2f}s, the founder's range is {p0}-{p1} s "
              f"(`hold` of {P['scenes'][k - 1]['id']})")
    if not ok_o:
        print(f"prep: WARNING {'outro' if vis in OUTRO_ALONE else 'pause + outro'} = {counted:.2f}s, the founder's limit is "
              f"{OUTRO_MAX_S:g} s: shorten the outro's lead/hold")
    return pause, outro, OUTRO_MAX_S, (p0, p1), vis in OUTRO_ALONE


LEXICON = STUDIO / "lexicon" / "pronunciation.json"


def subtitle_map():
    """Latin name -> Arabic writing for subtitles, longest first. Founder rule (repeated four times, last 2026-12-16):
    foreign names are SPOKEN in English and WRITTEN in Arabic; Latin stays in the narration (voice input) only."""
    lex = json.loads(LEXICON.read_text(encoding="utf-8"))
    m = {k: v for k, v in lex.get("subtitle", {}).items() if not k.startswith("_")}
    for t in lex.get("terms", []):
        if t.get("screen_ar") and re.search(r"[A-Za-z]", t["screen"]):
            m.setdefault(t["screen"], t["screen_ar"])
    return sorted(m.items(), key=lambda kv: -len(kv[0]))


def subtitle_ar(text, smap):
    for latin, ar in smap:
        text = re.sub(r"(?<![A-Za-z])" + re.escape(latin) + r"(?![A-Za-z])", ar, text)
    return text


# ------------------------------------------------------------------ numbers in subtitles
# Founder (2026-12-18): numbers are WRITTEN as digits (2021, 300), never spelled out, though the narration says them in
# words. prep rewrites each subtitle line; one and two stay words («سفينةٌ واحدة»), and a few lone forms that are also
# ordinary words (خمس = a fifth, تسع = holds, عشر = a tenth) stay as they are and are reported for a look. A scale word
# on its own stays a word (EP.004: «آلاف الساعات» is thousands, not 1000; «مليون»، «مليار دولار»).
_DIAC = re.compile("[\u064B-\u0652\u0670\u0640]")
_UNITS = {"واحد": 1, "واحدة": 1, "اثنان": 2, "اثنين": 2, "اثنتان": 2, "اثنتين": 2, "ثلاث": 3, "ثلاثة": 3, "اربع": 4,
          "اربعة": 4, "خمس": 5, "خمسة": 5, "ست": 6, "ستة": 6, "سبع": 7, "سبعة": 7, "ثمان": 8, "ثماني": 8, "ثمانية": 8,
          "تسع": 9, "تسعة": 9}
_TEEN_HEAD = {"احد": 1, "احدي": 1, "اثنا": 2, "اثني": 2, "اثنتا": 2, "اثنتي": 2}
_TEN = {"عشر": 10, "عشرة": 10}
_TENS = {w + e: v for w, v in (("عشر", 20), ("ثلاث", 30), ("اربع", 40), ("خمس", 50), ("ست", 60), ("سبع", 70),
                               ("ثمان", 80), ("تسع", 90)) for e in ("ون", "ين")}
_HUND = {"مئة": 100, "مائة": 100, "مئتان": 200, "مئتين": 200, "مئتا": 200, "مائتان": 200, "مائتين": 200, "مائتا": 200}
_HUND.update({u + h: v * 100 for u, v in (("ثلاث", 3), ("اربع", 4), ("خمس", 5), ("ست", 6), ("سبع", 7), ("ثمان", 8),
                                          ("ثماني", 8), ("تسع", 9)) for h in ("مئة", "مائة")})
_SCALE = {"الف": 1000, "الفا": 1000, "الاف": 1000, "مليون": 10**6, "مليونا": 10**6, "ملايين": 10**6,
          "مليار": 10**9, "مليارا": 10**9, "مليارات": 10**9}
_DUAL = {"الفان": 2000, "الفين": 2000, "مليونان": 2 * 10**6, "مليونين": 2 * 10**6, "ملياران": 2 * 10**9,
         "مليارين": 2 * 10**9}
_NUMW = {**_UNITS, **_TEN, **_TENS, **_HUND, **_SCALE, **_DUAL}
_AMBIG = {"خمس", "تسع", "عشر"}
_PUNCT = re.compile(r'^([«"(\[]*)(.*?)([.,،؛:;!?؟…»")\]]*)$')


def _nw(w):
    w = _DIAC.sub("", w)
    return re.sub("[أإآ]", "ا", w).replace("ى", "ي")


def _num_value(ws):
    total = cur = 0
    for w in ws:
        if w in _UNITS or w in _TEEN_HEAD:
            cur += _UNITS.get(w) or _TEEN_HEAD[w]
        elif w in _TEN:
            cur += 10
        elif w in _TENS:
            cur += _TENS[w]
        elif w in _HUND:
            cur = cur * 100 if w in ("مئة", "مائة") and 0 < cur < 10 else cur + _HUND[w]
        elif w in _DUAL:
            total += _DUAL[w]
        elif w in _SCALE:
            total, cur = total + (cur or 1) * _SCALE[w], 0
    return total + cur


def digits_ar(text, notes=None):
    """Spelled-out Arabic numbers in a subtitle line -> digits («ألفين وواحد وعشرين» -> 2021, «ثلاثمئة» -> 300)."""
    parts = re.split(r"(\s+)", text)
    toks = [(i, *_PUNCT.match(t).groups()) for i, t in enumerate(parts) if t and not t.isspace()]

    def word(core, first):  # (prefix, normalised word) when core is a number word, else None
        n = _nw(core)
        if n in _NUMW or (first and n in _TEEN_HEAD):
            return "", n
        if n.startswith("و") and (_nw(core[1:]) in _NUMW or (first and _nw(core[1:]) in _TEEN_HEAD)):
            return core[0], _nw(core[1:])
        return None

    out, k = list(parts), 0
    while k < len(toks):
        i0, lead, core, trail = toks[k]
        w0 = word(core, True)
        if not w0 or (w0[1] in _TEEN_HEAD and not (k + 1 < len(toks) and _nw(toks[k + 1][2]) in _TEN)):
            k += 1
            continue
        ws, j, last_trail = [w0[1]], k, trail
        while not last_trail and j + 1 < len(toks):
            _, l2, c2, t2 = toks[j + 1]
            n2, prev = _nw(c2), ws[-1]
            joined = (not l2 and ((n2 in _TEN and (prev in _UNITS or prev in _TEEN_HEAD)) or
                                  (n2 in _SCALE and prev not in _SCALE) or
                                  (n2 in ("مئة", "مائة") and prev in _UNITS) or
                                  (c2.startswith("و") and _nw(c2[1:]) in _NUMW and _nw(c2[1:]) not in _SCALE)))
            if not joined:
                break
            ws.append(n2 if not (c2.startswith("و") and n2 not in _NUMW) else _nw(c2[1:]))
            j, last_trail = j + 1, t2
        v = _num_value(ws)
        single = j == k
        if single and (v <= 2 or ws[0] in _AMBIG or ws[0] in _SCALE):  # a lone scale word stays a word: «آلاف
            if notes is not None and ws[0] in _AMBIG:                    # الساعات» is not 1000, «مليار دولار» reads
                notes.append(f"kept «{core}» as a word (also a common non-number word): check the line")  # as a word
            k += 1
            continue
        txt = f"{v:,}" if v >= 10000 else str(v)
        out[i0] = f"{lead}{w0[0]}{txt}{last_trail}"
        for t in toks[k + 1:j + 1]:
            out[t[0]] = ""
            if out[t[0] - 1].isspace():
                out[t[0] - 1] = ""
        if notes is not None:
            notes.append(f"«{' '.join(parts[t[0]] for t in toks[k:j + 1])}» -> {txt}")
        k = j + 1
    return "".join(out)


def plate_path(slug, s):
    """public/-relative path of a scene's rendered 3D plate; warns when the scene wants one and it is missing."""
    if "plate3d" not in s:
        return None
    rel = f"projects/{slug}/plates/{s['id']}.mp4"
    if not (ENGINE / "public" / rel).exists():
        prev = f"projects/{slug}/plates/{s['id']}_preview.mp4"
        if (ENGINE / "public" / prev).exists():
            print(f"prep: {s['id']}: using the 3D preview plate (render the final with three-d/render.py)")
            return prev
        print(f"prep: WARNING {s['id']}: no 3D plate yet; run three-d/render.py {slug} {s['id']}")
        return None
    return rel


def prep(slug):
    pdir, P = proj(slug)
    fps = P["format"]["fps"]
    smap = subtitle_map()
    b = brand_cta()
    want = {"cta-engage": b["narration"], "closing": f"{b['sloganNarration']} ⏸⏸ {b['narration']}"}
    for s in P["scenes"]:
        if s["visual"] in want and s["narration"] != want[s["visual"]]:
            print(f"prep: WARNING {s['id']} narration differs from the unified closing in brand.ts (founder rule): "
                  f"{want[s['visual']]}")
        if s["visual"] == "closing-short" and s["narration"] != f"{b['endPhraseNarration']} ⏸ {b['endFollowNarration']}":
            print(f"prep: WARNING {s['id']} the short outro says exactly: {b['endPhraseNarration']} ⏸ {b['endFollowNarration']} "
                  "(founder standards, docs/standards.md)")
        if s["visual"] == "closing-question":         # <the video's question>؟ ⏸⏸ <slogan> ⏸ <one request>
            tail = f" ⏸⏸ {b['endSloganNarration']} ⏸ {b['endFollowNarration']}"
            if not s["narration"].endswith(tail) or not s["narration"][:-len(tail)].strip().endswith("؟"):
                print(f"prep: WARNING {s['id']} the outro must be <question>؟{tail} (hybrid directive §2; the slogan "
                      "between the question and the follow request, founder 2026-12-21)")
            if len(s.get("onscreen") or []) < 1:
                print(f"prep: WARNING {s['id']} closing-question needs the question in onscreen[0] (\\n between its two lines)")
        if s["visual"] == "closing-slogan":           # <slogan> [⏸ <follow>]; the question ends the scene before it
            ok = (b["endSloganNarration"], f"{b['endSloganNarration']} ⏸ {b['endFollowNarration']}")
            if s["narration"] not in ok:
                print(f"prep: WARNING {s['id']} the outro says exactly: {ok[0]} (+ ⏸ {b['endFollowNarration']} only if it "
                      "fits 6 s), founder 2026-12-22")
            i = P["scenes"].index(s)
            if i == 0 or not P["scenes"][i - 1]["narration"].strip().endswith("؟"):
                print(f"prep: WARNING {s['id']} the story's last scene must end on the discussion question (founder 2026-12-22)")
        if s["visual"] == "closing-follow":           # <the video's question> ⏸⏸ <slogan> ⏸ <one request>
            tail = f" ⏸⏸ {b['endSloganNarration']} ⏸ {b['endFollowNarration']}"
            if not s["narration"].endswith(tail) or not s["narration"][:-len(tail)].strip().endswith("؟"):
                print(f"prep: WARNING {s['id']} the merged outro must be <question>؟{tail} (founder's fixed prompt)")
            if len(s.get("onscreen") or []) < 1:
                print(f"prep: WARNING {s['id']} closing-follow needs the question in onscreen[0] (\\n between its two lines)")
    vo = {}
    for s in P["scenes"]:
        f = pdir / "audio" / "vo" / f"{s['id']}.json"
        if f.exists():
            vo[s["id"]] = json.loads(f.read_text())
        else:                                        # layout work before the voice exists: 5 s, even cue spread
            print(f"prep: no narration for {s['id']} yet, using a 5 s placeholder")
            vo[s["id"]] = {"dur": 5.0, "cues": []}
    slogan_n = b["sloganNarration"].count("⏸") + 1   # phrases of the spoken slogan
    t, scenes = 0.0, []
    for i, s in enumerate(P["scenes"]):
        m = vo[s["id"]]
        notes = []  # spelled-out numbers rewritten as digits in the subtitles (founder 2026-12-18)
        lead = float(s.get("lead", 0))               # silence before the narration (s)
        start, end = t, t + lead + m["dur"] + float(s.get("hold", 0))
        a, b = round(start * fps), round(end * fps)
        scenes.append({
            "id": s["id"], "visual": s["visual"], "from": a, "dur": b - a, "start_s": round(a / fps, 3),
            "lead": round(lead * fps),
            "cues": [{"text": digits_ar(subtitle_ar(c["text"], smap), notes), "start": round((c["start"] + lead) * fps),
                      "end": round((c["end"] + lead) * fps)} for c in m["cues"]],
            "onscreen": s.get("onscreen", []), "captions": s.get("captions", s["visual"] not in CLOSING or s["visual"] == "closing"),
            # the closing subtitles only the request: the slogan is already written on screen under the outro
            "captionsFrom": s.get("captions_from", slogan_n if s["visual"] == "closing" else 0),
            # subtitles sit on the picture with no box (founder 2026-12-16): "dark" ink over bright sand or sky
            "captionTone": s.get("caption_tone", "light"),
            "captionStyle": s.get("caption_style", P.get("caption_style", "v2")),  # type v2, approved 2026-12-18
            "captionGold": s.get("caption_gold", []),  # key words in aged gold (type v2)
            "fromStill": s.get("from_still"),  # public/-relative picture the scene opens on
            # 3D plate rendered by three-d/render.py into public/ (founder's 3D directive, 2026-12-17)
            "plate": plate_path(slug, s),
            "captionY": s.get("caption_y"),  # lower the subtitles (up to 1380) where the 1265 band crosses a drawing
            "watermark": i > 0 and s["visual"] not in CLOSING, "darkMark": s["visual"] in DARK_MARK,
            "fadeOut": round(float(s.get("fade_out", 0)) * fps),  # dip to black over the scene's last frames
        })
        for n in notes:
            print(f"prep: {s['id']} subtitle number {n}")
        for c in scenes[-1]["cues"]:
            ok = json.loads(LEXICON.read_text(encoding="utf-8")).get("latin_ok", [])  # written in Latin on purpose (GPS)
            if scenes[-1]["captions"] and re.search(r"[A-Za-z]", re.sub("|".join(map(re.escape, ok)) or "^$", "", c["text"])):
                print(f"prep: WARNING {s['id']} subtitle still has Latin letters: «{c['text']}». Foreign names are "
                      "written in Arabic (founder rule): add the name to lexicon 'subtitle'")
        t = end
    total = round(t * fps)
    outro_check(P, scenes, fps)
    data = {"slug": slug, "fps": fps, "width": P["format"]["width"], "height": P["format"]["height"], "total": total,
            "scenes": scenes}
    pub = ENGINE / "public" / "projects" / slug
    pub.mkdir(parents=True, exist_ok=True)
    brand = {k: "brand/" + v.name for k, v in (("logo", LOGO), ("outro", OUTRO)) if v.exists()}
    if brand:
        data["brand"] = brand
    if len(brand) < 2:
        print("prep: NFQ brand files missing in engine/public/brand/ (copy the two originals there, then run "
              "tools/brandkit.py): outro and watermark fall back to lettering")
    if (pdir / "out" / "mix.wav").exists():
        shutil.copy(pdir / "out" / "mix.wav", pub / "mix.wav")
        data["audio"] = f"projects/{slug}/mix.wav"
    (pub / "render.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"prep: {len(scenes)} scenes, {total} frames = {total / fps:.2f}s")
    return data


# ------------------------------------------------------------------ render
def engine_hash():
    h = hashlib.sha1()
    files = sorted((ENGINE / "src").rglob("*")) + sorted((ENGINE / "public" / "textures").glob("*")) + \
        sorted((ENGINE / "public" / "fonts").glob("*")) + [LOGO, OUTRO] + \
        [ENGINE / "package.json", ENGINE / "render.mjs"]
    for f in files:
        if f.is_file():
            h.update(str(f.relative_to(ENGINE)).encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def quality(preview):
    # scene clips are intermediates (re-encoded once in assemble), so they are rendered fast and near-lossless
    return {"scale": 0.5, "crf": 22, "preset": "veryfast", "tag": "preview", "out_crf": 26} if preview else \
        {"scale": 1, "crf": 12, "preset": "veryfast", "tag": "final", "out_crf": 18}


def render(slug, preview=False, only=None, force=False):
    pdir, _ = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    q = quality(preview)
    bdir = pdir / ".build" / q["tag"]
    bdir.mkdir(parents=True, exist_ok=True)
    eh = engine_hash()
    items = []
    for s in data["scenes"]:
        if only and s["id"] not in only:
            continue
        key = hashlib.sha1(json.dumps([eh, s, q], ensure_ascii=False).encode()).hexdigest()
        out, kf = bdir / f"{s['id']}.mp4", bdir / f"{s['id']}.key"
        if not force and out.exists() and kf.exists() and kf.read_text() == key:
            continue
        items.append({"kind": "scene", "id": s["id"], "out": str(out), "key": key, "keyFile": str(kf)})
    if not items:
        print("render: nothing changed")
        return
    print(f"render ({q['tag']}): {', '.join(i['id'] for i in items)}")
    job = bdir / "job.json"
    job.write_text(json.dumps({"slug": slug, **q, "items": items}))
    sh(["node", "render.mjs", str(job)], cwd=ENGINE)


def cover(slug):
    pdir, P = proj(slug)
    out = pdir / "out"
    out.mkdir(exist_ok=True)
    job = pdir / ".build" / "cover.json"
    job.parent.mkdir(exist_ok=True)
    props = {"logo": "brand/" + LOGO.name} if LOGO.exists() else {}
    if P.get("cover", {}).get("visual"):
        props["variant"] = P["cover"]["visual"]
    job.write_text(json.dumps({"slug": slug, "scale": 1, "items": [{"kind": "cover", "out": str(out / "cover.png"), "props": props}]}))
    sh(["node", "render.mjs", str(job)], cwd=ENGINE)
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(out / "cover.png"), "-q:v", "2", str(out / "cover.jpg")])
    print(f"cover: {out / 'cover.png'}")


def stills(slug, specs):
    """Review frames without a full render: scene:frame specs (or 'sheet' for the cast/vehicle model sheet),
    rendered at half size and tiled into ONE image to look at."""
    pdir, _ = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    sdir = pdir / "out" / "stills"
    if sdir.exists():
        shutil.rmtree(sdir)
    sdir.mkdir(parents=True)
    if not specs:
        specs = [f"{s['id']}:{int(s['dur'] * 0.7)}" for s in data["scenes"]]
    items = []
    for i, spec in enumerate(specs):
        out = str(sdir / f"{i:03d}.png")
        if spec.startswith("sheet"):
            page = int(spec.split(":")[1]) if ":" in spec else 0
            items.append({"kind": "still", "comp": "Sheet", "props": {"page": page}, "frame": 0, "out": out})
        else:
            sid, fr = (spec.split(":") + ["0"])[:2]
            items.append({"kind": "still", "comp": "Scene", "props": {"slug": slug, "sceneId": sid}, "frame": int(fr), "out": out})
    job = pdir / ".build" / "stills.json"
    job.parent.mkdir(exist_ok=True)
    job.write_text(json.dumps({"slug": slug, "items": items}))
    sh(["node", "render.mjs", str(job)], cwd=ENGINE)
    cols = min(6, len(items))
    rows = (len(items) + cols - 1) // cols
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(sdir / "%03d.png"), "-vf", f"scale=360:640,tile={cols}x{rows}",
        "-frames:v", "1", "-q:v", "3", str(sdir / "sheet.jpg")])
    print(f"stills: {len(items)} frames -> {sdir / 'sheet.jpg'}")


# ------------------------------------------------------------------ audio
def place(buf, x, t, gain_db=0.0):
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[: j - i] * (10 ** (gain_db / 20))


def fit(x, n, fade=0.4):
    """Loop or trim a clip to n samples with short fades."""
    if len(x) < n:
        x = np.tile(x, (n // len(x) + 1, 1))
    x = x[:n].copy()
    k = min(int(fade * SR), n // 3)
    if k > 1:
        w = np.linspace(0, 1, k)[:, None]
        x[:k] *= w
        x[-k:] *= w[::-1]
    return x


def mix(slug):
    pdir, P = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    fps = data["fps"]
    n = int(round(data["total"] / fps * SR))
    voice, fx = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    acfg = P.get("audio", {})
    for s, ps in zip(data["scenes"], P["scenes"]):
        t0, sdur = s["from"] / fps, s["dur"] / fps
        v, sr = read_wav(pdir / "audio" / "vo" / f"{s['id']}.wav")
        assert sr == SR, sr
        place(voice, v, t0 + s.get("lead", 0) / fps)
        for e in ps.get("sfx", []):
            cue = s["cues"][min(e.get("cue", 0), len(s["cues"]) - 1)]
            off = e.get("off", 0)
            if e.get("anchor") == "scene":                # locked to the scene start (e.g. the outro soundtrack)
                at = float(off)
            elif isinstance(off, str) and off.startswith("end"):
                at = cue["end"] / fps + float(off[3:] or 0)
            else:
                at = cue["start"] / fps + float(off)
            db = e.get("db", SFX_DB.get(e["name"], -20))
            if e.get("len") == "scene":
                a, _ = sfx.make(e["name"])
                place(fx, fit(a, int(sdur * SR)), t0, db)
            elif e.get("until"):                          # runs on over the cuts until a phrase of another scene starts
                u = next(q for q in data["scenes"] if q["id"] == e["until"]["scene"])
                stop = (u["from"] + u["cues"][e["until"].get("cue", 0)]["start"]) / fps + e["until"].get("off", 0)
                a, _ = sfx.make(e["name"], stop - t0 - at)
                place(fx, a, t0 + at, db)
            elif e.get("len") == "exact":                 # generated to length (e.g. the closing bed): from `at` to the scene end
                a, _ = sfx.make(e["name"], sdur - at)
                place(fx, a, t0 + at, db)
            else:
                a, meta = sfx.make(e["name"])
                place(fx, a, t0 + at - meta.get("peak", 0), db)
    bed_db = acfg.get("bed_db", -32)
    if acfg.get("bed"):
        a, _ = sfx.make(acfg["bed"] if acfg["bed"] in sfx.SOUNDS else "sea_far")
        # the story bed stops before the closing (it has its own light bed): it fades out over the gap
        stop = next((s["from"] / fps for s in data["scenes"] if s["visual"] in END_VISUALS), None)
        nb = n if stop is None else int(stop * SR)
        place(fx, fit(a, nb, 1.5), 0, bed_db)
    env = np.abs(voice).max(1)                       # duck SFX/bed 4 dB under the voice (smoothed)
    k = int(0.25 * SR)
    env = np.convolve((env > 0.02).astype(np.float32), np.ones(k) / k, "same")
    fx = fx * (1 - 0.37 * np.clip(env, 0, 1))[:, None]
    out = voice + fx
    odir = pdir / "out"
    odir.mkdir(exist_ok=True)
    raw = odir / "mix_raw.wav"
    write_wav(raw, out)
    write_wav(odir / "voice.wav", voice)            # narration-only stem on the video timeline (for re-edits)
    write_wav(odir / "fx.wav", fx)                  # effects + beds stem, ducked, same scale as voice.wav (level checks)
    lufs, tp = acfg.get("lufs", -14), acfg.get("tp", -1.5)
    tp -= 0.5  # margin: AAC encoding adds about +0.5 dB of true peak
    first = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(re.findall(r"\{[^{}]+\}", first)[-1])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "2", str(odir / "mix.wav")])
    raw.unlink()
    shutil.copy(odir / "mix.wav", ENGINE / "public" / "projects" / slug / "mix.wav")
    print(f"mix: {n / SR:.2f}s -> {odir / 'mix.wav'}")


# ------------------------------------------------------------------ assemble, srt, qc
def assemble(slug, preview=False):
    pdir, _ = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    q = quality(preview)
    bdir, odir = pdir / ".build" / q["tag"], pdir / "out"
    lst = bdir / "concat.txt"
    lst.write_text("".join(f"file '{bdir / (s['id'] + '.mp4')}'\n" for s in data["scenes"]))
    video = bdir / "video.mp4"
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)])
    name = f"{slug}{'_preview' if preview else ''}.mp4"
    # one final encode: full-range JPEG-sourced frames -> broadcast BT.709 limited range, yuv420p (platform-safe)
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(odir / "mix.wav"), "-map", "0:v", "-map", "1:a",
        "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(q["out_crf"]), "-profile:v", "high", "-r", str(data["fps"]),
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(odir / name)])
    print(f"assemble: {odir / name}")
    return odir / name


def ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(slug):
    pdir, _ = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    fps, lines, k = data["fps"], [], 1
    for s in data["scenes"]:
        for c in s["cues"]:
            a, b = (s["from"] + c["start"]) / fps, (s["from"] + c["end"]) / fps + 0.15
            lines.append(f"{k}\n{ts(a)} --> {ts(b)}\n{c['text']}\n")
            k += 1
    out = pdir / "out" / f"{slug}.ar.srt"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"srt: {k - 1} cues -> {out}")


def qc(slug, preview=False):
    pdir, P = proj(slug)
    odir = pdir / "out"
    mp4 = odir / f"{slug}{'_preview' if preview else ''}.mp4"
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)],
                                      capture_output=True, text=True, check=True).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    dur = float(probe["format"]["duration"])
    eb = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1])
    TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)[-1])
    bd = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-vf", "blackdetect=d=0.4:pix_th=0.06", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
    # the official NFQ outro fades in from and out to black by design, and a scene's `fade_out` dips to black on
    # purpose (the pause before the closing): those designed fades are not gaps
    rj = ENGINE / "public" / "projects" / slug / "render.json"
    if rj.exists():
        R = json.loads(rj.read_text())
        fr = R["fps"]
        spans = sorted([(s["from"] / fr, (s["from"] + s["dur"]) / fr) for s in R["scenes"] if s["visual"] in CLOSING] +
                       [((s["from"] + s["dur"] - s["fadeOut"]) / fr, (s["from"] + s["dur"]) / fr)
                        for s in R["scenes"] if s.get("fadeOut")])
        merged = []
        for a_, e_ in spans:
            if merged and a_ <= merged[-1][1] + 0.05:
                merged[-1][1] = max(merged[-1][1], e_)
            else:
                merged.append([a_, e_])
        blacks = [b for b in blacks if not any(a_ - 0.1 <= float(b[0]) and float(b[1]) <= e_ + 0.1 for a_, e_ in merged)]
    sd = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-af", "silencedetect=n=-45dB:d=1.2", "-vn", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    silences = re.findall(r"silence_start: ([\d.]+)", sd)
    W, H, FPS = P["format"]["width"], P["format"]["height"], P["format"]["fps"]
    exp_w, exp_h = (W // 2, H // 2) if preview else (W, H)
    # founder's hybrid directive (2026-12-18): 45-60 s including the outro, 100-130 narration words (was 40-60 s).
    # A project approved under an earlier rule records its exception in project.json "qc" (min_s, max_s, note)
    q = P.get("qc", {})
    lo, hi = q.get("min_s", 45), q.get("max_s", 60)
    words = sum(nwords(s["narration"]) for s in P["scenes"])
    if not q and not 100 <= words <= 130:
        print(f"qc: WARNING narration has {words} words (founder: about 100-130)")
    checks = {
        "size": (int(v["width"]), int(v["height"])) == (exp_w, exp_h),
        "fps": v["r_frame_rate"] == f"{FPS}/1",
        "video codec h264": v["codec_name"] == "h264", "pixel format yuv420p": v.get("pix_fmt") == "yuv420p",
        "audio codec aac": a["codec_name"] == "aac", "audio 48 kHz": a["sample_rate"] == "48000",
        f"duration {lo}-{hi} s": lo <= dur <= hi,
        "loudness -14 +-1 LUFS": abs(I - P["audio"]["lufs"]) <= 1.0, "true peak <= -1.0 dBTP": TP <= -1.0,
        "no black gaps": not blacks, "no silences > 1.2 s": not silences,
    }
    if rj.exists() and any(s["visual"] in OUTRO_MAX for s in R["scenes"]):
        po = outro_check(P, R["scenes"], R["fps"])
        if po:
            (p0, p1), alone = po[3], po[4]
            checks[f"story-end pause {p0}-{p1} s ({po[0]:.2f})"] = p0 <= po[0] <= p1
            cnt = po[1] if alone else po[0] + po[1]
            checks[f"{'outro' if alone else 'pause + outro'} <= {po[2]:g} s ({cnt:.2f})"] = cnt <= po[2] + 1e-6
    sheet = odir / f"contact{'_preview' if preview else ''}.jpg"
    sh(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", "fps=1/2.5,scale=216:-1,tile=8x4:padding=6:color=white",
        "-frames:v", "1", "-q:v", "3", str(sheet)])
    rep = {"file": mp4.name, "width": v["width"], "height": v["height"], "fps": v["r_frame_rate"], "duration_s": round(dur, 2),
           "video": v["codec_name"], "audio": a["codec_name"], "loudness_lufs": I, "true_peak_dbtp": TP,
           "black_segments": blacks, "silence_starts": silences, "checks": checks, "passed": all(checks.values()),
           "contact_sheet": sheet.name}
    (odir / f"qc{'_preview' if preview else ''}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    for k, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {k}")
    print(f"qc: {dur:.2f}s  {I} LUFS  {TP} dBTP  -> {'PASSED' if rep['passed'] else 'FAILED'}")
    return rep


# ------------------------------------------------------------------ docs
def nwords(text):
    """Arabic words of a narration as the founder counts them (pause marks and punctuation are not words)."""
    return len([w for w in re.sub(r"[⏸…،.:؟!«»]", " ", text).split() if w])


def docs(slug):
    """script.md (narration with the timing and word count of every segment) and storyboard.md (scene by scene:
    timing, picture, on-screen text, camera and animation): outputs 2 and 3 of the founder's fixed prompt."""
    pdir, P = proj(slug)
    data = json.loads((ENGINE / "public" / "projects" / slug / "render.json").read_text())
    fps = data["fps"]
    sc = {s["id"]: s for s in data["scenes"]}

    def tm(fr):
        return f"{fr / fps:05.2f}"
    words = sum(nwords(s["narration"]) for s in P["scenes"])
    dur = data["total"] / fps
    out = [f"# النص النهائي — {P['title']}", "",
           f"المدة {dur:.1f} ث · {words} كلمة · الصوت {P['voice']['voice']} ({P['voice']['engine']}, tempo {P['voice'].get('tempo', 1)})",
           "", "علامات الوقفة: ⏸ قصيرة، ⏸⏸ طويلة. النص المشكول هو ما يُرسل للصوت؛ الترجمة بلا تشكيل.", "",
           "| المقطع | الزمن | الوظيفة | الكلمات |", "|---|---|---|---|"]
    out += [f"| {s['id']} | {tm(sc[s['id']]['from'])}–{tm(sc[s['id']]['from'] + sc[s['id']]['dur'])} | {s['role']} | {nwords(s['narration'])} |"
            for s in P["scenes"]]
    out += [f"| **المجموع** | **{dur:.1f} ث** | | **{words}** |", ""]
    for s in P["scenes"]:
        r = sc[s["id"]]
        out += [f"## {s['id']} · {tm(r['from'])}–{tm(r['from'] + r['dur'])} · {s['role']} · {nwords(s['narration'])} كلمة", "",
                s["narration"], "", "المصادر: " + (", ".join(s.get("sources", [])) or "—"), ""]
    (pdir / "script.md").write_text("\n".join(out), encoding="utf-8")
    sb = [f"# لوحة القصة — {P['title']}", "",
          "| المشهد | الزمن | المدة | الصورة والحركة | النص على الشاشة | الكاميرا | الصوت | المصادر |",
          "|---|---|---|---|---|---|---|---|"]
    for s in P["scenes"]:
        r = sc[s["id"]]
        txt = " / ".join(o["text"].replace("\n", " ") for o in s.get("onscreen", [])) or "—"
        fx = ", ".join(e["name"] for e in s.get("sfx", [])) or "—"
        sb.append(f"| {s['id']} `{s['visual']}` | {tm(r['from'])}–{tm(r['from'] + r['dur'])} | {r['dur'] / fps:.1f} ث | {s.get('animation', '')} "
                  f"| {txt} | {s.get('camera') or '—'} | {fx} | {', '.join(s.get('sources', [])) or '—'} |")
    sb += [""] + scene_plan(pdir, P, sc, fps)
    (pdir / "storyboard.md").write_text("\n".join(sb) + "\n", encoding="utf-8")
    print(f"docs: {pdir / 'script.md'} ({dur:.1f} s, {words} words), {pdir / 'storyboard.md'}")


# measured on this machine (4 CPU cores, no GPU), docs/hybrid-style.md: seconds per 1080x1920 frame
RATE_S = {"2D": 0.075, "2.5D": 0.1, "3D": 26.6}
RENDER_CAP_S = 2 * 3600  # founder's hybrid directive: a whole episode renders in 2 h at most, else lighter shots


def scene_plan(pdir, P, sc, fps):
    """The founder's scene plan (hybrid directive §9): per scene its goal, technique (2D / 2.5D / 3D) and why, camera,
    elements, sound, transition, estimated render cost and a lighter way; then the 2 h render cap. A scene's `plan`
    block in project.json holds the words; technique defaults to 3D for a `plate3d` scene, else 2D."""
    rows = ["## مخطط المشاهد (توجيه الأسلوب الهجين §9)", "",
            "| المشهد | المدة | الهدف السردي | التقنية | سبب الاختيار | الكاميرا | العناصر | المؤثرات | الانتقال | التكلفة التقديرية | بديل أخف |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    total, share = 0.0, {}
    for s in P["scenes"]:
        pl, r = s.get("plan", {}), sc[s["id"]]
        tech = pl.get("technique") or ("3D" if "plate3d" in s else "2D")
        stats = pdir / ".build" / "plates" / f"{s['id']}_final.stats.json"
        rate = RATE_S.get(tech, RATE_S["2D"])
        if tech == "3D" and stats.exists():
            rate = json.loads(stats.read_text()).get("per_frame_s") or rate
        cost = r["dur"] * rate
        total += cost
        share[tech] = share.get(tech, 0) + r["dur"]
        rows.append(f"| {s['id']} | {r['dur'] / fps:.1f} ث | {pl.get('goal', s.get('role', '—'))} | {tech} | {pl.get('why', '—')} "
                    f"| {s.get('camera') or '—'} | {s.get('animation') or '—'} | {', '.join(e['name'] for e in s.get('sfx', [])) or '—'} "
                    f"| {pl.get('transition', '—')} | {cost / 60:.1f} د | {pl.get('lighter', '—')} |")
    frames = sum(share.values()) or 1
    mix = " · ".join(f"{k} {100 * v / frames:.0f}٪" for k, v in sorted(share.items()))
    over = total > RENDER_CAP_S
    rows += ["", f"التوزيع: {mix} (الاسترشادي 2D 65٪ · 2.5D 25٪ · 3D 10٪). زمن التصيير التقديري {total / 60:.0f} دقيقة"
             + (" — **فوق سقف الساعتين: استبدلي أثقل اللقطات بأسلوب أخف واذكريه في التقرير.**" if over else " (تحت سقف الساعتين).")]
    if over:
        print(f"docs: WARNING estimated render {total / 3600:.1f} h > 2 h cap: replace the heaviest shots with a lighter style")
    return rows


# ------------------------------------------------------------------ caption
CAPTION_LIMITS = {"youtube": 5000, "social": 2200}  # YouTube description; Instagram's cap (TikTok allows more)
# pinned comment limits: YouTube comments 10,000 chars, Instagram 2,200, TikTok 150
PINNED_LIMITS = {"youtube": 10000, "instagram": 2200, "tiktok": 150}
SHORT_TITLE_MAX = 45   # founder (2026-12-21): a short title for the Short in every caption; YouTube allows 100, the feed cuts sooner


def check_sources(pdir, P, C):
    srcmd = pdir / "research" / "sources.md"
    listed = set(re.findall(r"^\|\s*(S\d+)\s*\|", srcmd.read_text(encoding="utf-8"), re.M)) if srcmd.exists() else set()
    cited = [s["id"] for s in C["sources"]]
    used = {c for s in P["scenes"] for c in s.get("sources", [])}
    errs = [f"{c} is used by a scene but not cited" for c in sorted(used - set(cited))]
    errs += [f"{c} is not in research/sources.md" for c in cited if c not in listed]
    if errs:
        sys.exit("caption: " + "; ".join(errs))
    return cited


def caption(slug):
    """Founder rule: every video ships with its sources. From EP.002 (fixed prompt, 2026-12-16): a post caption of
    at most two lines ending on a discussion question, a pinned comment with the sources, and an explicit list of
    uncertain or disputed facts. Only sources listed in research/sources.md (read and used) may be cited, and every
    source a scene relies on must be cited. Projects with the older long caption ("body") keep the old layout."""
    pdir, P = proj(slug)
    C = P.get("caption")
    if not C:
        print('caption: no "caption" block in project.json, skipped (see CLAUDE.md, after every video)')
        return
    cited = check_sources(pdir, P, C)
    if "lines" in C:
        return caption_v2(pdir, P, C, cited)
    brand = (ENGINE / "src" / "brand.ts").read_text(encoding="utf-8")
    sign = [re.search(rf"{k}: '([^']+)'", brand).group(1) for k in ("tagline", "slogan")]
    sign[0] = "نَفَقْ | NFQ: " + sign[0]
    handle = re.search(r"handle: '([^']+)'", brand)
    if handle:                                      # the channel's account name on every platform (founder, 2026-12-16)
        sign.append(f"حساباتنا: {handle.group(1)}")

    def build(links, tags):
        out = list(C["body"]) + ([" ", C["question"]] if C.get("question") else []) + [" ", brand_cta()["captionAsk"]]
        out += [" ", "المصادر:"]
        for s in C["sources"]:
            out.append(f"• {s['name']}")
            if links:
                urls = s.get("url") or []
                out += [f"  {u}" for u in ([urls] if isinstance(urls, str) else urls)]
        if C.get("note"):
            out += [" ", C["note"]]
        out += [" ", *sign, " ", " ".join(tags)]
        return "\n".join(o.strip() for o in out)

    tags = C["hashtags"]
    texts = {"youtube": build(True, tags + (["#Shorts"] if P.get("kind") == "short" and "#Shorts" not in tags else [])),
             "social": build(False, [t for t in tags if t != "#Shorts"])}
    names = {"youtube": "YouTube (الوصف، مع الروابط)", "social": "TikTok وReels وInstagram (بلا روابط)"}
    md = [f"# الكابشن: {P['title']}", "",
          f"> يُولَّد بالأمر `ahaf.py caption {slug}` من كتلة `caption` في `project.json` ومن `research/sources.md`. "
          "لا يُنشر إلا باعتماد المؤسس.", ""]
    for k, t in texts.items():
        n, lim = len(t), CAPTION_LIMITS[k]
        md += [f"## {names[k]} · {n} حرفًا من {lim}", "", "```text", t, "```", ""]
        print(f"caption: {k} {n}/{lim} chars" + ("  OVER LIMIT" if n > lim else ""))
    (pdir / "publish").mkdir(exist_ok=True)
    (pdir / "publish" / "caption.md").write_text("\n".join(md), encoding="utf-8")
    print(f"caption: {len(cited)} sources -> {pdir / 'publish' / 'caption.md'}")


def caption_v2(pdir, P, C, cited):
    lines = [l.strip() for l in C["lines"]]
    errs = []
    if not 1 <= len(lines) <= 2:
        errs.append("the caption is at most two lines")
    if not lines[-1].rstrip().endswith(("؟", "?")):
        errs.append("the caption ends on a discussion question")
    brand = (ENGINE / "src" / "brand.ts").read_text(encoding="utf-8")
    handle = re.search(r"handle: '([^']+)'", brand).group(1)
    tags = C.get("hashtags", [])
    if len(tags) != 5:                          # founder (2026-12-16): five hashtags per video, no more, no less
        errs.append(f"exactly 5 hashtags per video, found {len(tags)}")
    # founder (2026-12-21): from EP.003 on, a short title for the Short sits in the caption file, ready to copy
    title = (C.get("short_title") or "").strip()
    ep = int(re.sub(r"\D", "", str(P.get("episode", ""))) or 0)
    if not title and ep >= 3:
        errs.append('a short title for the Short ("short_title" in the caption block)')
    if title and (len(title) > SHORT_TITLE_MAX or re.search("[A-Za-z#]", title)):
        errs.append(f"short_title: at most {SHORT_TITLE_MAX} characters, Arabic only, no hashtags ({len(title)} now)")
    if errs:
        sys.exit("caption: " + "; ".join(errs) + " (founder's fixed prompt and rules)")
    # founder (2026-12-16): the hashtags go inside the caption, after a blank line, so it is copied in one piece
    post = "\n".join(lines) + ("\n\n" + " ".join(tags) if tags else "")

    def pinned(links):
        out = [C.get("pinned_intro", "المصادر:")]
        for s in C["sources"]:
            out.append(f"• {s['name']}")
            if links:
                urls = s.get("url") or []
                out += [f"  {u}" for u in ([urls] if isinstance(urls, str) else urls)]
        if C.get("pinned_flags"):
            out += [""] + C["pinned_flags"]
        return "\n".join(out)
    shorts = list(dict.fromkeys(s.get("short", s["name"]) for s in C["sources"]))
    tiktok = "المصادر: " + "، ".join(shorts)
    pins = {"youtube": pinned(True), "instagram": pinned(False), "tiktok": tiktok}
    names = {"youtube": "YouTube (مع الروابط)", "instagram": "Instagram وReels (بلا روابط)", "tiktok": "TikTok (حدّ التعليق 150 حرفًا)"}
    md = [f"# الكابشن والتعليق المثبت: {P['title']}", "",
          f"> يُولَّد بالأمر `ahaf.py caption {P['slug']}` من كتلة `caption` في `project.json` ومن `research/sources.md` "
          "(البرومت الثابت، المخرجات 4–6). لا يُنشر إلا باعتماد المؤسس.", ""]
    if title:
        md += [f"## عنوان الشورت · {len(title)} حرفًا", "", "يُنسخ في خانة العنوان.", "",
               "```text", title, "```", ""]
    md += [f"## كابشن النشر مع الوسوم (لكل المنصات) · سطران ثم الوسوم · {len(post)} حرفًا", "",
          "يُنسخ كما هو في خانة الوصف.", "", "```text", post, "```", "",
          f"الحساب: `{handle}`", ""]
    for k, t in pins.items():
        n, lim = len(t), PINNED_LIMITS[k]
        md += [f"## التعليق المثبت: {names[k]} · {n} حرفًا من {lim}", "", "```text", t, "```", ""]
        print(f"caption: pinned {k} {n}/{lim} chars" + ("  OVER LIMIT" if n > lim else ""))
    if C.get("flags"):
        md += ["## تنبيهات الدقة (معلومات مختلف عليها أو غير مؤكدة)", ""] + [f"{i + 1}. {x}" for i, x in enumerate(C["flags"])] + [""]
    (pdir / "publish").mkdir(exist_ok=True)
    (pdir / "publish" / "caption.md").write_text("\n".join(md), encoding="utf-8")
    if title:
        print(f"caption: short title ({len(title)} chars): {title}")
    print(f"caption: {len(lines)} lines, {len(cited)} sources, {len(C.get('flags', []))} flags -> {pdir / 'publish' / 'caption.md'}")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, slug, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    preview, force = "--preview" in args, "--force" in args
    only = args[args.index("--scene") + 1].split(",") if "--scene" in args else None
    if cmd in ("prep", "all"):
        prep(slug)
    if cmd in ("render", "all"):
        render(slug, preview, only, force)
    if cmd in ("mix", "all"):
        mix(slug)
        prep(slug)                                   # refresh render.json with the audio path (Studio preview)
    if cmd in ("assemble", "all"):
        assemble(slug, preview)
    if cmd in ("srt", "all"):
        srt(slug)
    if cmd in ("qc", "all"):
        qc(slug, preview)
    if cmd in ("caption", "all"):
        caption(slug)
    if cmd == "cover":
        cover(slug)
    if cmd == "docs":
        docs(slug)
    if cmd == "stills":
        stills(slug, [a for a in args if not a.startswith("--")])


if __name__ == "__main__":
    main()
