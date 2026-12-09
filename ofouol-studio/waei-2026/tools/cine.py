"""cine.py: the small compositor behind the five «ملتقى وعي 2026» films.

One film = one Python script (films/NN-slug/edit.py) that builds a Comp:

    c = Comp("01-laqta", dur=75.0)
    c.video("mixkit:44058", 4.0, 3.5, src_in=2.0, grade="silver", zoom=(1.0, 1.08))
    c.text("اللقطة الثالثة", 6.0, 9.0, size=120, font="Amiri-Bold")
    c.draw(fn, 0, 4)                      # any python drawing on the RGB float canvas
    c.sfx(4.0, "click", db=-8)
    c.amb(0, 20, "room_tone", db=-30)
    c.render()                            # out/<name>.mp4 (+ stems, timeline.json)

Design units are 1920x1080 at 30 fps; --half renders 960x540 for quick looks. The 2026
films (PROMPT.md) are 100% programmatic motion graphics on top of this compositor: see
mg.py for the vector layer (Skia), captions, watermark, sources card, end card and the
final mix. No generated images or video are used anywhere.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]          # waei-2026/
STUDIO = ROOT.parent                                  # ofouol-studio/
CACHE = STUDIO / ".cache"
MEDIA = CACHE / "media"
FONTS = STUDIO / "library" / "fonts"
sys.path.insert(0, str(STUDIO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ofouol import sfxgen as G  # noqa: E402  procedural sound helpers (numpy only)

FPS = 30
SR = 48000
ARGS = set(sys.argv[1:])
HALF = "--half" in ARGS
S = 0.5 if HALF else 1.0
W, H = int(1920 * S), int(1080 * S)

FILTERS = json.loads((STUDIO / "library" / "filters.json").read_text())
FILTERS = {k: (v["vf"] if isinstance(v, dict) else v) for k, v in FILTERS.items()}
GRADES = {
    # film 1: silver black and white, lifted blacks, soft highlights
    "silver": "hue=s=0,eq=contrast=1.22:brightness=-0.015:gamma=0.97,curves=all='0/0.035 0.25/0.2 0.5/0.48 0.8/0.82 1/0.95'",
    "silver_dark": "hue=s=0,eq=contrast=1.3:brightness=-0.06:gamma=0.92,curves=all='0/0.02 0.5/0.42 1/0.9'",
    "day_soft": "eq=saturation=0.92:contrast=1.04,curves=all='0/0.02 0.5/0.5 1/0.97',colorbalance=rh=0.03:bh=-0.03",
    # film 2: teal water, amber dawn, cold night
    "water": "eq=saturation=0.85:contrast=1.08:brightness=-0.03,colorbalance=bs=0.08:gs=0.03:rh=-0.06,curves=all='0/0.02 0.5/0.47 1/0.94'",
    "night_cold": "eq=saturation=0.55:contrast=1.12:brightness=-0.07:gamma=0.92,colorbalance=bs=0.14:bm=0.08:rm=-0.06:rs=-0.04,curves=all='0/0.015 0.5/0.42 1/0.9'",
    "dawn_amber": "eq=saturation=0.95:contrast=1.06,colorbalance=rm=0.06:gm=0.01:bm=-0.07:rh=0.04:bh=-0.05,curves=all='0/0.03 0.5/0.52 1/0.97'",
    # film 3: earth, sadu red, cold phone light
    "earth": "eq=saturation=0.82:contrast=1.08:gamma=0.98,colorbalance=rs=0.05:gs=0.01:bs=-0.06:rm=0.05:bm=-0.05,curves=all='0/0.03 0.5/0.48 1/0.95'",
    "earth_dark": "eq=saturation=0.75:contrast=1.14:brightness=-0.05:gamma=0.93,colorbalance=rs=0.06:bs=-0.05:rm=0.05:bm=-0.06,curves=all='0/0.02 0.5/0.43 1/0.92'",
    "phone_cold": "eq=saturation=0.45:contrast=1.12:brightness=-0.05,colorbalance=bs=0.12:bm=0.1:rm=-0.07,curves=all='0/0.02 0.5/0.44 1/0.92'",
    # film 4: night with warm practicals, cold screen
    "night_warm": "eq=saturation=0.7:contrast=1.14:brightness=-0.08:gamma=0.9,colorbalance=rs=0.05:bs=0.06:rm=0.05:bm=-0.02,curves=all='0/0.01 0.5/0.38 1/0.9'",
    "screen_cold": "eq=saturation=0.5:contrast=1.15:brightness=-0.07:gamma=0.92,colorbalance=bs=0.16:bm=0.1:rm=-0.08,curves=all='0/0.01 0.5/0.4 1/0.92'",
    # film 5: clean white, desaturated office
    "white_clean": "eq=saturation=0.2:contrast=1.1:brightness=0.02,curves=all='0/0.0 0.5/0.55 1/1'",
    "office_pale": "eq=saturation=0.38:contrast=1.04:brightness=0.01,colorbalance=bs=0.04:bm=0.03:rh=-0.02,curves=all='0/0.05 0.5/0.52 1/0.96'",
    "none": "null",
}
GRADES.update({k: v for k, v in FILTERS.items() if k not in GRADES})


def src_path(src: str) -> Path:
    if src.startswith("mixkit:"):
        return MEDIA / "mixkit" / f"{src.split(':', 1)[1]}.mp4"
    if src.startswith("commons:"):
        return MEDIA / "commons" / src.split(":", 1)[1]
    p = Path(src)
    return p if p.is_absolute() else ROOT / p


@lru_cache(None)
def probe(path: str):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return {"w": int(st["width"]), "h": int(st["height"]), "fps": float(num) / float(den),
            "dur": float(d["format"]["duration"])}


def ease(x, kind="inout"):
    x = min(1.0, max(0.0, x))
    if kind == "in":
        return x * x * x
    if kind == "out":
        return 1 - (1 - x) ** 3
    if kind == "linear":
        return x
    return x * x * (3 - 2 * x)


def env(t, t0, t1, fi=0.0, fo=0.0):
    """0..1 envelope with fade in/out (seconds)."""
    if t < t0 or t > t1:
        return 0.0
    a = 1.0
    if fi > 0:
        a = min(a, (t - t0) / fi)
    if fo > 0:
        a = min(a, (t1 - t) / fo)
    return max(0.0, min(1.0, a))


# ----------------------------------------------------------------- video layers
class VideoLayer:
    def __init__(self, src, start, dur, src_in=0.0, speed=1.0, reverse=False, grade="none",
                 rect=None, fit="cover", zoom=(1.0, 1.0), pan=((0, 0), (0, 0)), fade=(0.0, 0.0),
                 opacity=1.0, blend="normal", z=0, hold=False, flip=False, anchor=(0.5, 0.5),
                 extra_vf="", name=""):
        self.src, self.start, self.dur = src, float(start), float(dur)
        self.src_in, self.speed, self.reverse = float(src_in), float(speed), reverse
        self.grade = GRADES.get(grade, grade)
        r = rect or (0, 0, 1920, 1080)
        self.rect = tuple(int(round(v * S)) for v in r)
        self.fit, self.zoom, self.pan, self.fade = fit, zoom, pan, fade
        self.opacity, self.blend, self.z, self.hold, self.flip = opacity, blend, z, hold, flip
        self.anchor, self.extra_vf, self.name = anchor, extra_vf, name or src
        self.proc = None
        self.k = -1
        self.frame = None
        self.nframes = max(1, int(round(self.dur * FPS)))

    @property
    def end(self):
        return self.start + self.dur

    def _open(self):
        path = str(src_path(self.src))
        if not Path(path).exists():
            raise FileNotFoundError(path)
        info = probe(path)
        rw, rh = self.rect[2], self.rect[3]
        need = self.dur * self.speed + 0.5
        vf = []
        if self.speed != 1.0:
            vf.append(f"setpts=PTS/{self.speed}")
        vf.append(f"fps={FPS}")
        if self.fit == "cover":
            vf.append(f"scale={rw}:{rh}:force_original_aspect_ratio=increase:flags=lanczos")
            vf.append("scale=ceil(iw/2)*2:ceil(ih/2)*2")
            ax, ay = self.anchor
            vf.append(f"crop={rw}:{rh}:(iw-{rw})*{ax}:(ih-{rh})*{ay}")
        else:
            vf.append(f"scale={rw}:{rh}:force_original_aspect_ratio=decrease:flags=lanczos")
            vf.append(f"pad={rw}:{rh}:(ow-iw)/2:(oh-ih)/2:black")
        if self.flip:
            vf.append("hflip")
        if rw % 2 or rh % 2:
            # eq/hue convert to 4:2:0 and drop an odd column or row (405 -> 404), which shears the raw frames
            vf.append("format=yuv444p")
        vf.append(self.grade)
        if self.extra_vf:
            vf.append(self.extra_vf)
        vf.append("tpad=stop_mode=clone:stop_duration=30")
        if self.reverse:
            vf.append(f"trim=end_frame={self.nframes},reverse")
        src_in = self.src_in
        if src_in + self.dur * self.speed > info["dur"] - 0.05 and not self.hold:
            src_in = max(0.0, info["dur"] - self.dur * self.speed - 0.05)
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{src_in:.3f}", "-t", f"{need:.3f}", "-i", path,
               "-vf", ",".join(vf), "-frames:v", str(self.nframes), "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=rw * rh * 3 * 2)
        self.k = -1

    def get(self, t):
        k = min(self.nframes - 1, max(0, int(round((t - self.start) * FPS))))
        if self.proc is None or k < self.k:
            self._open()
        rw, rh = self.rect[2], self.rect[3]
        while self.k < k:
            buf = self.proc.stdout.read(rw * rh * 3)
            if len(buf) < rw * rh * 3:
                break
            self.frame = np.frombuffer(buf, np.uint8).reshape(rh, rw, 3)
            self.k += 1
        if self.frame is None:
            self.frame = np.zeros((rh, rw, 3), np.uint8)
        return self.frame

    def close(self):
        if self.proc:
            self.proc.stdout.close()
            self.proc.kill()
            self.proc.wait()
            self.proc = None

    def composite(self, canvas, t):
        a = env(t, self.start, self.end, *self.fade) * self.opacity
        if a <= 0.001:
            return
        fr = self.get(t).astype(np.float32) / 255.0
        p = (t - self.start) / max(1e-6, self.dur)
        z0, z1 = self.zoom
        (px0, py0), (px1, py1) = self.pan
        z = z0 + (z1 - z0) * ease(p, "linear")
        px, py = px0 + (px1 - px0) * ease(p, "linear"), py0 + (py1 - py0) * ease(p, "linear")
        if abs(z - 1.0) > 1e-4 or px or py:
            rh, rw = fr.shape[:2]
            M = np.float32([[z, 0, (1 - z) * rw / 2 + px * rw], [0, z, (1 - z) * rh / 2 + py * rh]])
            fr = cv2.warpAffine(fr, M, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        x, y, rw, rh = self.rect
        dst = canvas[y:y + rh, x:x + rw]
        blend_into(dst, fr, a, self.blend)


def blend_into(dst, src, a, mode="normal", alpha=None):
    """dst, src float32 HxWx3; a scalar; alpha optional HxW mask."""
    m = a if alpha is None else (alpha[..., None] * a)
    if mode == "normal":
        dst += (src - dst) * m
    elif mode == "screen":
        dst += ((1 - (1 - dst) * (1 - src)) - dst) * m
    elif mode == "add":
        dst += src * m
    elif mode == "multiply":
        dst += (dst * src - dst) * m
    np.clip(dst, 0, 1, out=dst)


# ----------------------------------------------------------------- text
def font(name="Tajawal-Bold", size=64):
    p = FONTS / (name if name.endswith((".ttf", ".otf")) else name + ".ttf")
    if not p.exists():
        cands = sorted(FONTS.glob(name + "*"))
        p = cands[0]
    return _font(str(p), int(round(size * S)))


@lru_cache(None)
def _font(path, size):
    f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    if "[" in Path(path).name:   # variable font: pick a weight if asked through the name
        pass
    return f


@lru_cache(512)
def text_rgba(s, fname="Tajawal-Bold", size=64, color=(255, 255, 255), tracking=0, line_gap=1.35,
              shadow=0.0, glow=0.0, wght=None, align="center"):
    """Render (multi-line) Arabic or Latin text to a tight RGBA image (premultiplied later)."""
    f = font(fname, size)
    if wght is not None:
        try:
            f = ImageFont.truetype(f.path, f.size, layout_engine=ImageFont.Layout.RAQM)
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    lines = s.split("\n")
    is_ar = any("؀" <= ch <= "ۿ" for ch in s)
    kw = {"direction": "rtl", "language": "ar"} if is_ar else {}
    tmp = ImageDraw.Draw(Image.new("L", (8, 8)))
    boxes = [tmp.textbbox((0, 0), ln or " ", font=f, **kw) for ln in lines]
    lh = int(f.size * line_gap)
    wmax = max(b[2] - b[0] for b in boxes)
    pad = int(f.size * 0.6)
    Wt, Ht = wmax + 2 * pad, lh * (len(lines) - 1) + (boxes[-1][3] - min(b[1] for b in boxes)) + 2 * pad
    mask = Image.new("L", (Wt, Ht), 0)
    d = ImageDraw.Draw(mask)
    top = min(b[1] for b in boxes)
    for i, (ln, b) in enumerate(zip(lines, boxes)):
        w = b[2] - b[0]
        x = pad + ((wmax - w) / 2 if align == "center" else (wmax - w if align == "right" else 0)) - b[0]
        d.text((x, pad + i * lh - top), ln, font=f, fill=255, **kw)
    out = np.zeros((Ht, Wt, 4), np.float32)
    m = np.asarray(mask, np.float32) / 255.0
    if glow > 0:
        g = np.asarray(mask.filter(ImageFilter.GaussianBlur(f.size * 0.25)), np.float32) / 255.0 * glow
        m_glow = np.clip(g, 0, 1)
    else:
        m_glow = None
    if shadow > 0:
        sh = np.asarray(mask.filter(ImageFilter.GaussianBlur(f.size * 0.12)), np.float32) / 255.0 * shadow
        out[..., 3] = np.maximum(out[..., 3], sh)
    col = np.array(color, np.float32) / 255.0
    out[..., :3] = col * m[..., None]
    out[..., 3] = np.maximum(out[..., 3], m)
    if m_glow is not None:
        out[..., :3] = np.maximum(out[..., :3], col * m_glow[..., None])
        out[..., 3] = np.maximum(out[..., 3], m_glow)
    return out


def paste_rgba(canvas, rgba, cx, cy, a=1.0, scale=1.0, mask_fn=None):
    """Composite a premultiplied-ish RGBA (color already multiplied by coverage) centred at
    design coords (cx, cy)."""
    if a <= 0.001:
        return
    img = rgba
    if abs(scale - 1.0) > 1e-3:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = img.shape[:2]
    x0, y0 = int(round(cx * S - w / 2)), int(round(cy * S - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xa >= xb or ya >= yb:
        return
    sub = img[ya - y0:yb - y0, xa - x0:xb - x0]
    k = np.full(sub.shape[:2], a, np.float32)
    if mask_fn is not None:
        k = k * mask_fn(sub.shape[1], sub.shape[0], xa - x0, ya - y0, w, h)
    al = sub[..., 3] * k
    dst = canvas[ya:yb, xa:xb]
    dst *= (1 - al[..., None])
    dst += sub[..., :3] * k[..., None]
    np.clip(dst, 0, 1, out=dst)


import re as _re
_TASHKEEL = _re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")


def bare(s):
    """On-screen text carries no tashkeel (only the scripts the trainee reads do)."""
    return _TASHKEEL.sub("", s)


class TextLayer:
    def __init__(self, s, t0, t1, x=960, y=540, size=72, font="Tajawal-Bold", color=(240, 236, 228),
                 fade=(0.5, 0.5), rise=14, wipe=None, z=50, shadow=0.55, glow=0.0, scale=(1.0, 1.0),
                 tracking=0, line_gap=1.35, opacity=1.0, wght=None, words=False, stagger=0.18):
        self.s, self.t0, self.t1 = bare(s), float(t0), float(t1)
        self.x, self.y, self.size, self.font, self.color = x, y, size, font, tuple(color)
        self.fade, self.rise, self.wipe, self.z = fade, rise, wipe, z
        self.shadow, self.glow, self.scale = shadow, glow, scale
        self.line_gap, self.opacity, self.wght = line_gap, opacity, wght
        self.words, self.stagger = words, stagger
        self.start, self.end = self.t0, self.t1

    def composite(self, canvas, t):
        a = env(t, self.t0, self.t1, *self.fade) * self.opacity
        if a <= 0.001:
            return
        p = (t - self.t0) / max(1e-6, self.t1 - self.t0)
        sc = self.scale[0] + (self.scale[1] - self.scale[0]) * p
        fi = self.fade[0] if self.fade[0] > 0 else 0.001
        rise = self.rise * (1 - ease((t - self.t0) / fi, "out"))
        if self.words:
            self._words(canvas, t, a, sc, rise)
            return
        img = text_rgba(self.s, self.font, self.size, self.color, 0, self.line_gap, self.shadow, self.glow, self.wght)
        mask_fn = None
        if self.wipe:
            dur = self.wipe if isinstance(self.wipe, (int, float)) and not isinstance(self.wipe, bool) else 0.9
            q = ease((t - self.t0) / dur, "out")
            def mask_fn(w, h, ox, oy, fw, fh, q=q):
                # right-to-left reveal with a soft edge
                xs = (np.arange(w) + ox) / fw
                edge = 1 - q * 1.15
                m = np.clip((xs - edge) / 0.15, 0, 1)
                return np.broadcast_to(m[None, :], (h, w))
        paste_rgba(canvas, img, self.x, self.y + rise, a, sc, mask_fn)

    def _words(self, canvas, t, a, sc, rise):
        lines = self.s.split("\n")
        f = font(self.font, self.size)
        lh = self.size * self.line_gap
        y0 = self.y - lh * (len(lines) - 1) / 2
        n = 0
        for li, ln in enumerate(lines):
            ws = ln.split(" ")
            imgs = [text_rgba(w, self.font, self.size, self.color, 0, self.line_gap, self.shadow, self.glow, self.wght) for w in ws]
            pad = int(f.size * 0.6)
            widths = [im.shape[1] - 2 * pad for im in imgs]
            space = f.getlength(" ") / S
            total = sum(widths) / S + space * (len(ws) - 1)
            x = self.x + total / 2            # start at the right edge (RTL)
            for w_img, wd in zip(imgs, widths):
                wd = wd / S
                tw = self.t0 + n * self.stagger
                aw = a * ease((t - tw) / 0.35, "out") if t >= tw else 0.0
                rw = self.rise * (1 - ease((t - tw) / 0.5, "out")) if t >= tw else self.rise
                paste_rgba(canvas, w_img, x - wd / 2, y0 + li * lh + rw, aw, sc)
                x -= wd + space
                n += 1


class DrawLayer:
    """Any procedural graphic: fn(canvas, t, p) where p is 0..1 over the layer."""
    def __init__(self, fn, t0, t1, z=10):
        self.fn, self.start, self.end, self.z = fn, float(t0), float(t1), z

    def composite(self, canvas, t):
        if self.start <= t <= self.end:
            self.fn(canvas, t, (t - self.start) / max(1e-6, self.end - self.start))


# ----------------------------------------------------------------- post
_GRAIN = {}


def grain_frames(n=10, seed=7, mono=True, size=1.0):
    key = (n, seed, W, H, size)
    if key not in _GRAIN:
        rng = np.random.default_rng(seed)
        fr = []
        gh, gw = int(H / (1.6 * size)) + 1, int(W / (1.6 * size)) + 1
        for _ in range(n):
            g = rng.standard_normal((gh, gw)).astype(np.float32)
            g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
            g = cv2.GaussianBlur(g, (0, 0), 0.6 * S + 0.2)
            fr.append((g / (g.std() + 1e-6)).astype(np.float16))
        _GRAIN[key] = fr
    return _GRAIN[key]


@lru_cache(4)
def vignette_mask(strength=0.35, w=None, h=None):
    w, h = w or W, h or H
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    r = np.sqrt(nx * nx * 0.85 + ny * ny)
    return (1 - strength * np.clip(r - 0.35, 0, None) ** 1.6).astype(np.float32)


class Post:
    def __init__(self, grain=0.035, vignette=0.32, flicker=0.0, weave=0.0, seed=1, grain_size=1.0):
        self.grain, self.vignette, self.flicker, self.weave = grain, vignette, flicker, weave
        self.rng = np.random.default_rng(seed)
        self.grain_size = grain_size
        self.overrides = []     # (t0, t1, dict)

    def set(self, t0, t1, **kw):
        self.overrides.append((t0, t1, kw))

    def params(self, t):
        p = dict(grain=self.grain, vignette=self.vignette, flicker=self.flicker, weave=self.weave)
        for t0, t1, kw in self.overrides:
            if t0 <= t < t1:
                p.update(kw)
        return p

    def apply(self, canvas, t, f):
        p = self.params(t)
        if p["flicker"]:
            canvas *= 1 + p["flicker"] * (self.rng.random() - 0.5) * 2
        if p["vignette"]:
            canvas *= vignette_mask(round(p["vignette"], 3))[..., None]
        if p["grain"]:
            g = grain_frames(size=self.grain_size)[f % 10].astype(np.float32)
            lum = canvas.mean(2)
            amt = p["grain"] * (0.55 + 0.9 * lum * (1 - lum) * 2)
            canvas += (g * amt)[..., None]
        np.clip(canvas, 0, 1, out=canvas)
        return canvas


# ----------------------------------------------------------------- audio
def _mono_to_st(x):
    x = np.asarray(x, np.float32)
    return np.stack([x, x], 1) if x.ndim == 1 else x


class Audio:
    def __init__(self, dur):
        self.n = int(math.ceil(dur * SR)) + SR
        self.stems = {"amb": np.zeros((self.n, 2), np.float32), "sfx": np.zeros((self.n, 2), np.float32)}
        self.log = []

    def add(self, stem, t, x, db=0.0, fade=(0.0, 0.0), pan=0.0, dur=None):
        x = _mono_to_st(x)
        if dur is not None:
            m = int(dur * SR)
            if len(x) < m:   # loop with crossfade
                reps = int(math.ceil(m / len(x))) + 1
                x = np.concatenate([x] * reps)[:m]
            x = x[:m].copy()
        else:
            x = x.copy()
        fi, fo = int(fade[0] * SR), int(fade[1] * SR)
        if fi:
            x[:fi] *= np.linspace(0, 1, fi)[:, None] ** 2
        if fo:
            x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
        if pan:
            x[:, 0] *= min(1, 1 - pan)
            x[:, 1] *= min(1, 1 + pan)
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        j = min(self.n, i + len(x))
        self.stems[stem][i:j] += x[: j - i] * (10 ** (db / 20))

    def write(self, path_prefix, dur):
        n = int(round(dur * SR))
        mix = sum(self.stems.values())[:n]
        paths = {}
        for k, v in list(self.stems.items()) + [("mix", mix)]:
            p = f"{path_prefix}_{k}.wav"
            write_wav(p, v[:n])
            paths[k] = p
        return paths


def write_wav(path, x):
    x = np.clip(np.asarray(x, np.float32), -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        a = np.frombuffer(w.readframes(n), "<i2").astype(np.float32) / 32768
    a = a.reshape(-1, ch)
    if ch == 1:
        a = np.repeat(a, 2, 1)
    if sr != SR:
        idx = np.arange(int(len(a) * SR / sr)) * sr / SR
        a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in range(2)], 1)
    return a.astype(np.float32)


# ----------------------------------------------------------------- composition
class Comp:
    def __init__(self, name, dur, bg=(0, 0, 0), post=None, title=""):
        self.name, self.dur, self.title = name, float(dur), title
        self.layers = []
        self.bg = np.array(bg, np.float32) / 255.0
        self.post = post or Post()
        self.audio = Audio(dur)
        self.out = ROOT / "films" / name / "out"
        self.out.mkdir(parents=True, exist_ok=True)
        self.markers = []

    # picture
    def video(self, src, start, dur, **kw):
        lay = VideoLayer(src, start, dur, **kw)
        self.layers.append(lay)
        return lay

    def text(self, s, t0, t1, **kw):
        lay = TextLayer(s, t0, t1, **kw)
        self.layers.append(lay)
        return lay

    def draw(self, fn, t0, t1, z=10):
        lay = DrawLayer(fn, t0, t1, z)
        self.layers.append(lay)
        return lay

    def mark(self, t, label):
        self.markers.append((t, label))

    # sound
    def sfx(self, t, sound, db=0.0, **kw):
        x = sound_of(sound)
        self.audio.add("sfx", t, x, db, **kw)
        self.audio.log.append({"t": round(t, 3), "stem": "sfx", "sound": sound if isinstance(sound, str) else "custom", "db": db})

    def amb(self, t0, t1, sound, db=-24.0, fade=(1.5, 1.5), **kw):
        x = sound_of(sound, dur=t1 - t0)
        self.audio.add("amb", t0, x, db, fade=fade, dur=t1 - t0, **kw)
        self.audio.log.append({"t": [round(t0, 3), round(t1, 3)], "stem": "amb", "sound": sound if isinstance(sound, str) else "custom", "db": db})

    # render
    def render(self, frames=None, stills=None):
        layers = sorted(self.layers, key=lambda l: getattr(l, "z", 0))
        N = int(round(self.dur * FPS))
        tag = "_half" if HALF else ""
        stem = self.out / f"{self.name}{tag}"
        if stills is not None:
            return self._stills(layers, stills, stem)
        wavs = self.audio.write(str(self.out / f"{self.name}_audio"), self.dur)
        vid = str(stem) + "_picture.mp4"
        enc = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium" if not HALF else "veryfast",
               "-crf", "16" if not HALF else "22", "-pix_fmt", "yuv420p", "-tune", "grain" if not HALF else "film",
               "-x264-params", "keyint=48:min-keyint=24", "-movflags", "+faststart", vid]
        p = subprocess.Popen(enc, stdin=subprocess.PIPE)
        for f in range(N):
            t = f / FPS
            canvas = self.frame(layers, t, f)
            p.stdin.write((canvas * 255 + 0.5).astype(np.uint8).tobytes())
            for l in layers:
                if isinstance(l, VideoLayer) and l.proc and t > l.end + 0.1:
                    l.close()
            if f % (FPS * 5) == 0:
                print(f"  {self.name}: {t:5.1f}s / {self.dur:.1f}s", flush=True)
        p.stdin.close()
        p.wait()
        for l in layers:
            if isinstance(l, VideoLayer):
                l.close()
        final = str(stem) + ".mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", wavs["mix"], "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest",
                        "-movflags", "+faststart", final], check=True)
        os.remove(vid)
        self.write_timeline()
        print("  wrote", final)
        return final

    def frame(self, layers, t, f):
        canvas = np.empty((H, W, 3), np.float32)
        canvas[:] = self.bg
        for l in layers:
            if l.start - 0.001 <= t <= l.end + 0.001:
                l.composite(canvas, t)
        return self.post.apply(canvas, t, f)

    def _stills(self, layers, times, stem):
        ims = []
        for t in times:
            f = int(round(t * FPS))
            ims.append(Image.fromarray((self.frame(layers, t, f) * 255).astype(np.uint8)))
            for l in layers:
                if isinstance(l, VideoLayer):
                    l.close()
        cols = 4
        tw, th = 480, 270
        sheet = Image.new("RGB", (tw * cols, (th + 20) * ((len(ims) + cols - 1) // cols)), (0, 0, 0))
        d = ImageDraw.Draw(sheet)
        for i, (t, im) in enumerate(zip(times, ims)):
            im = im.resize((tw, th))
            x, y = (i % cols) * tw, (i // cols) * (th + 20)
            sheet.paste(im, (x, y + 20))
            d.text((x + 4, y + 3), f"{t:.1f}s", fill=(255, 220, 120))
        out = str(stem) + "_stills.jpg"
        sheet.save(out, quality=85)
        print("  wrote", out)
        return out

    def write_timeline(self):
        tl = {"name": self.name, "fps": FPS, "size": [1920, 1080], "duration": self.dur, "layers": [], "audio": self.audio.log,
              "markers": self.markers}
        for l in sorted(self.layers, key=lambda l: l.start):
            if isinstance(l, VideoLayer):
                tl["layers"].append({"type": "video", "src": l.src, "file": str(src_path(l.src).relative_to(STUDIO)) if str(src_path(l.src)).startswith(str(STUDIO)) else l.src,
                                     "start": round(l.start, 3), "dur": round(l.dur, 3), "src_in": round(l.src_in, 3),
                                     "speed": l.speed, "reverse": l.reverse, "grade": l.grade, "rect": [int(v / S) for v in l.rect],
                                     "zoom": l.zoom, "fade": l.fade, "opacity": l.opacity, "blend": l.blend})
            elif isinstance(l, TextLayer):
                tl["layers"].append({"type": "text", "text": l.s, "start": l.t0, "end": l.t1, "font": l.font, "size": l.size,
                                     "pos": [l.x, l.y]})
            else:
                tl["layers"].append({"type": "graphic", "fn": getattr(l.fn, "__name__", "draw"), "start": l.start, "end": l.end})
        (self.out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))


# ----------------------------------------------------------------- sounds
_SND = {}


def sound_of(s, dur=None):
    if not isinstance(s, str):
        return s
    key = (s, round(dur or 0, 2))
    if key in _SND:
        return _SND[key]
    from importlib import import_module
    sfx = import_module("sfx")
    name, _, arg = s.partition(":")
    fn = getattr(sfx, name, None) or G.GENERATORS.get(name)
    if fn is None:
        raise KeyError(s)
    kw = {}
    if dur and "dur" in fn.__code__.co_varnames[:fn.__code__.co_argcount]:
        kw["dur"] = max(0.5, min(dur + 0.5, 40.0))
    if arg:
        kw["seed"] = int(arg)
    x = fn(**kw)
    x = x[0] if isinstance(x, tuple) else x
    _SND[key] = np.asarray(x, np.float32)
    return _SND[key]
