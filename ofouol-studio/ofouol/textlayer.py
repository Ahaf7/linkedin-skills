"""Text layers: Arabic line + English line per cue, title card, speaker tag and
the fixed ofouol watermark. Each layer is a small 8-bit mask with a position
and a frame range; compose.py blends them onto the footage."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .library import get_library
from .util import LIB, log

ARABIC = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")


@dataclass
class Layer:
    kind: str          # ar | en | title_ar | title_en | tag | wm | design
    f0: int
    f1: int
    mask: np.ndarray   # uint8 h x w
    x: int
    y: int
    fade_in: int = 0
    fade_out: int = 0
    opacity: float = 1.0
    text: str = ""

    @property
    def bbox(self):
        h, w = self.mask.shape
        return self.x, self.y, self.x + w, self.y + h

    def alpha_at(self, f: int) -> float:
        if f < self.f0 or f >= self.f1:
            return 0.0
        a = self.opacity
        if self.fade_in and f - self.f0 < self.fade_in:
            a *= (f - self.f0 + 1) / (self.fade_in + 1)
        if self.fade_out and self.f1 - 1 - f < self.fade_out:
            a *= (self.f1 - f) / (self.fade_out + 1)
        return a


@lru_cache(maxsize=64)
def font(key: str, size: int) -> ImageFont.FreeTypeFont:
    path, spec = get_library().font_path(key)
    f = ImageFont.truetype(str(path), max(4, int(size)), layout_engine=ImageFont.Layout.RAQM)
    axes = {k: v for k, v in spec.items() if k in ("wght", "opsz", "slnt", "wdth")}
    if axes:
        try:
            names = [a["name"].decode() if isinstance(a["name"], bytes) else a["name"]
                     for a in f.get_variation_axes()]
            vals = []
            for a, n in zip(f.get_variation_axes(), names):
                tag = {"Weight": "wght", "Optical size": "opsz", "Optical Size": "opsz",
                       "Slant": "slnt", "Width": "wdth"}.get(n, n)
                vals.append(axes.get(tag, a.get("default", a["minimum"])))
            f.set_variation_by_axes(vals)
        except Exception as e:  # static font or no variation support
            log(f"font {key}: variation not applied ({e})")
    return f


def is_arabic(s: str) -> bool:
    return bool(ARABIC.search(s or ""))


def _kw(text):
    return dict(direction="rtl", language="ar") if is_arabic(text) else dict(language="en")


def text_width(text: str, f, tracking: float = 0.0) -> float:
    if not text:
        return 0.0
    if tracking and not is_arabic(text):
        return sum(f.getlength(ch) for ch in text) + tracking * (len(text) - 1)
    return f.getlength(text, **_kw(text))


def draw_line(canvas: Image.Image, text: str, f, cx: float, baseline: float, tracking: float = 0.0):
    d = ImageDraw.Draw(canvas)
    if tracking and not is_arabic(text):
        x = cx - text_width(text, f, tracking) / 2
        for ch in text:
            d.text((x, baseline), ch, font=f, fill=255, anchor="ls")
            x += f.getlength(ch) + tracking
    else:
        d.text((cx, baseline), text, font=f, fill=255, anchor="ms", **_kw(text))


def _crop_layer(canvas: Image.Image, kind, f0, f1, **kw) -> Layer | None:
    bb = canvas.getbbox()
    if not bb:
        return None
    m = np.asarray(canvas.crop(bb), dtype=np.uint8).copy()
    return Layer(kind, f0, f1, m, bb[0], bb[1], **kw)


def _icon(name: str, size: int) -> Image.Image:
    im = Image.open(LIB / "icons" / f"{name}.png").convert("RGBA").split()[-1]
    return im.resize((size, size), Image.LANCZOS)


def en_lines(text, f, trk, max_w):
    """The English line as is, or split at the space that gives two balanced
    lines when it is too wide (it wraps instead of shrinking)."""
    if not text or text_width(text, f, trk) <= max_w or " " not in text:
        return [text]
    words = text.split()
    pairs = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(pairs, key=lambda p: max(text_width(p[0], f, trk), text_width(p[1], f, trk))))


def cue_font_sizes(cfg, tl, W, H):
    """One size for the whole video (identity rule), shrunk only if the longest
    line would leave the safe width."""
    lay, st = cfg["layout"], cfg["style"]["text"]
    unit = min(W, H)
    max_w = lay["max_w"] * W
    ar = lay["ar_size"] * unit * float(st.get("ar_scale", 1.0))
    body = [q for q in tl.cues if q.kind == "cue"]
    widest = max([text_width(q.ar, font(st["ar_font"], int(ar))) for q in body if q.ar] or [0])
    if widest > max_w:
        ar *= max_w / widest
    en = ar * lay["en_scale"] * float(st.get("en_scale", 1.0))
    trk = float(st.get("en_tracking", 0.12))
    f_en = font(st["en_font"], int(en))
    widest = max([max(text_width(l, f_en, trk * en) for l in en_lines(_case(q.en, st), f_en, trk * en, max_w))
                  for q in body if q.en] or [0])
    if widest > max_w:
        en *= max_w / widest
    return int(ar), int(en)


def _case(s, st):
    return s.upper() if st.get("en_upper") else s


def build_layers(cfg, tl, W, H) -> list[Layer]:
    lay, st = cfg["layout"], cfg["style"]["text"]
    fps = tl.fps
    unit = min(W, H)
    cx = W * lay.get("x", 0.5)
    fade = max(0, int(round(float(st.get("fade_ms", 90)) / 1000 * fps)))
    ar_px, en_px = cue_font_sizes(cfg, tl, W, H)
    far, fen = font(st["ar_font"], ar_px), font(st["en_font"], en_px)
    trk = float(st.get("en_tracking", 0.12)) * en_px
    ar_base = lay["ar_y"] * H
    en_base = ar_base + lay["en_offset"] * ar_px
    layers: list[Layer] = []
    for q in tl.cues:
        f0, f1 = int(round(q.start * fps)), int(round(q.end * fps))
        if f1 <= f0:
            continue
        if q.kind == "title":
            tsize = lay["title_size"] * unit
            tf = font(st.get("title_font", st["ar_font"]), int(tsize))
            if q.ar and text_width(q.ar, tf) > lay["max_w"] * W:
                tsize *= lay["max_w"] * W / text_width(q.ar, tf)
                tf = font(st.get("title_font", st["ar_font"]), int(tsize))
            tb = lay["title_y"] * H
            for kind, text, ff, base, tr in (
                    ("title_ar", q.ar, tf, tb, 0),
                    ("title_en", _case(q.en, st), font(st["en_font"], int(tsize * lay["en_scale"])),
                     tb + lay.get("title_en_offset", lay["en_offset"]) * tsize, float(st.get("en_tracking", 0.12)) * tsize * lay["en_scale"])):
                if not text:
                    continue
                c = Image.new("L", (W, H), 0)
                draw_line(c, text, ff, cx, base, tr)
                L = _crop_layer(c, kind, f0, f1, fade_in=fade * 2, fade_out=fade * 2, text=text)
                if L:
                    layers.append(L)
            continue
        for kind, text, ff, base, tr, op in (("ar", q.ar, far, ar_base, 0, 1.0),
                                             ("en", _case(q.en, st), fen, en_base, trk,
                                              float(st.get("en_opacity", 0.92)))):
            if not text:
                continue
            c = Image.new("L", (W, H), 0)
            lines = en_lines(text, ff, tr, lay["max_w"] * W) if kind == "en" else [text]
            for k, line in enumerate(lines):
                draw_line(c, line, ff, cx, base + k * float(lay.get("en_leading", 1.23)) * en_px, tr)
            L = _crop_layer(c, kind, f0, f1, fade_in=fade, fade_out=fade, opacity=op, text=text)
            if L:
                layers.append(L)

    # speaker tag: shown while that speaker's clip plays (merged across clips)
    tag = cfg.get("tag", {})
    if tag.get("enabled", True):
        tsize = int(lay["tag_size"] * unit)
        runs = []
        for c in tl.clips:
            label = c.spec.get("tag", c.speaker)
            if not label:
                continue
            f0, f1 = int(round(c.start * fps)), int(round(c.end * fps))
            if runs and runs[-1][0] == label and f0 - runs[-1][2] <= fps:
                runs[-1][2] = f1
            else:
                runs.append([label, f0, f1])
        for label, f0, f1 in runs:
            text = label if is_arabic(label) else label.upper()
            ff = font(st.get("tag_font_ar" if is_arabic(text) else "tag_font", st["en_font"]), tsize)
            c = Image.new("L", (W, H), 0)
            draw_line(c, text, ff, cx, lay["tag_y"] * H, 0 if is_arabic(text) else 0.16 * tsize)
            L = _crop_layer(c, "tag", f0, f1, fade_in=fade * 2, fade_out=fade * 2,
                            opacity=float(tag.get("opacity", 0.85)), text=text)
            if L:
                layers.append(L)

    # fixed watermark: platform icons + handle, centred under the captions
    wm = cfg.get("watermark", {})
    if wm.get("enabled", True):
        brand = get_library().brand["watermark"]
        isz = int(lay["wm_size"] * unit)
        y = int(wm.get("y", lay.get("wm_y", 0)) * H) if (wm.get("y") or lay.get("wm_y")) else \
            int(en_base + lay["wm_offset"] * ar_px)
        tf = font(st.get("wm_font", st["en_font"]), int(isz * 1.05))
        text = wm.get("text", brand["text"])
        icons = wm.get("icons", brand["icons"])
        gap = int(isz * 0.42)
        trk_wm = float(wm.get("tracking", 0.34)) * isz
        tw = text_width(text, tf, trk_wm)
        lead_wm = int(isz * 0.62)                 # a wider gap between the icons and the handle
        total = len(icons) * isz + max(0, len(icons) - 1) * gap + lead_wm + gap + tw
        c = Image.new("L", (W, H), 0)
        x = int(cx - total / 2)
        for name in icons:
            c.paste(_icon(name, isz), (x, y - isz // 2), _icon(name, isz))
            x += isz + gap
        draw_line(c, text, tf, x + lead_wm + tw / 2, y + isz * 0.36, trk_wm)
        L = _crop_layer(c, "wm", 0, tl.frames, opacity=float(wm.get("opacity", 0.78)), text=text)
        if L:
            layers.append(L)
    return layers


def glyph_problems(text: str, font_key: str) -> list[str]:
    """Characters the font cannot draw (needs fontTools; silently skipped otherwise)."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return []
    cmap = _cmap(font_key)
    return sorted({ch for ch in text if not ch.isspace() and ord(ch) not in cmap
                   and ch not in "‌‍‏‎"})


@lru_cache(maxsize=16)
def _cmap(font_key):
    from fontTools.ttLib import TTFont
    path, _ = get_library().font_path(font_key)
    return set(TTFont(str(path), lazy=True).getBestCmap().keys())
