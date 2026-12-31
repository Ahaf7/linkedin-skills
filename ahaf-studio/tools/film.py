#!/usr/bin/env python3
"""EP.005: the camera department. Plays the Blender plates of three-d/petrov_film.py over time, in linear light:
true parallax from depth, focus pulls with real disc bokeh, light groups that flicker, live CRT pictures on the curved glass,
lamps switched one by one, then lens and film (bloom, halation, grain, weave). No icon, no text: Remotion adds the NFQ caption.

film.py <plates> <out.mp4> [--from f] [--to f] [--scale .5] [--still f,f out.jpg]"""
import argparse
import math
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from petrov_art import SOVIET, geo  # noqa: E402

cv2.setNumThreads(1)
FPS, W, H, OVER = 30, 1080, 1920, 1.16                             # the plates are 16 % larger than the picture
FONT = cv2.FONT_HERSHEY_PLAIN
smooth = lambda x: x * x * (3 - 2 * x)
clip01 = lambda x: float(min(1, max(0, x)))
ramp = lambda f, a, b: smooth(clip01((f - a) / max(1e-6, b - a)))


# ------------------------------------------------------------------ pictures on the tubes (linear intensity, one phosphor)
@lru_cache(1)
def outlines():
    return geo()


def polar(lo, la):
    """Equal-area map around the pole, turned so that the track climbs the tall picture: America below, the USSR above."""
    th, r = np.radians(np.asarray(lo, float) + 33.8), 2 * np.sin(np.radians(90 - np.asarray(la, float)) / 2)
    return r * np.cos(th), r * np.sin(th)


def great(a, b, n=120):
    v = lambda p: np.array([math.cos(math.radians(p[1])) * math.cos(math.radians(p[0])), math.cos(math.radians(p[1])) * math.sin(math.radians(p[0])), math.sin(math.radians(p[1]))])
    A, B = v(a), v(b)
    w = math.acos(A @ B)
    t = np.linspace(0, 1, n)[:, None]
    P = (np.sin((1 - t) * w) * A + np.sin(t * w) * B) / math.sin(w)
    return np.degrees(np.arctan2(P[:, 1], P[:, 0])), np.degrees(np.arcsin(P[:, 2]))


SITE, AIM = (-104.8, 41.2), (37.6, 55.7)                          # a Minuteman field; the direction is schematic
PX = (1400, 1120)                                                  # drawing size of a tube picture


GLYPH = {"С": "01110 10001 10000 10000 10000 10001 01110", "Т": "11111 00100 00100 00100 00100 00100 00100", "А": "00100 01010 10001 10001 11111 10001 10001", "Р": "11110 10001 10001 11110 10000 10000 10000",
         "Ш": "10101 10101 10101 10101 10101 10101 11111"}


@lru_cache(4)
def raster(s, d):
    """Letters in a five-by-seven dot raster, as a character generator of the time writes them."""
    o = np.zeros((7 * d + d, len(s) * 6 * d + d), np.uint8)
    for i, c in enumerate(s):
        for y, row in enumerate(GLYPH[c].split()):
            for x, b in enumerate(row):
                if b == "1":
                    cv2.circle(o, (int((i * 6 + x + .8) * d * 16), int((y + .8) * d * 16)), int(d * .42 * 16), 255.0, -1, cv2.LINE_AA, 4)
    return o.astype(np.float32) / 255


@lru_cache(2)
def map_base():
    """Coast lines, the USA and the USSR in its 1983 borders (today's borders elsewhere are left out on purpose)."""
    w, h = PX
    im = np.zeros((h, w), np.uint8)
    S, cx, cy = 560, w * .5 - 560 * .23, h * .5 - 560 * .11
    P = lambda lo, la: np.stack([cx + S * polar(lo, la)[0], cy - S * polar(lo, la)[1]], -1).reshape(-1, 2)
    sh = lambda p, k=1: (np.round(p * 16 * k)).astype(np.int32).reshape(-1, 1, 2)
    for la in (0, 15, 30, 45, 60, 75):
        cv2.polylines(im, [sh(P(np.linspace(-180, 180, 361), np.full(361, la)))], False, 50, 1, cv2.LINE_AA, 4)
    for lo in range(-180, 180, 15):
        cv2.polylines(im, [sh(P(np.full(60, lo), np.linspace(-8, 86, 60)))], False, 44, 1, cv2.LINE_AA, 4)
    for ids, v, th in ((None, 105, 1), (("840",), 190, 2), (SOVIET, 190, 2)):
        m = np.zeros((h * 2, w * 2), np.uint8)
        for c, rings in outlines().items():
            if ids is None or c in ids:
                for q in rings:
                    if q[:, 1].max() > 0 and len(q) > 9:
                        cv2.fillPoly(m, [sh(P(q[:, 0], np.maximum(q[:, 1], -12)), 2)], 255, cv2.LINE_8, 4)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        for q in cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
            if len(q) > 26:
                q = cv2.GaussianBlur(np.pad(q[:, 0].astype(np.float32), ((6, 6), (0, 0)), "wrap"), (1, 7), 1.6)[6:-6] / 2
                cv2.polylines(im, [sh(q)], True, v, th, cv2.LINE_AA, 4)
    im = im.astype(np.float32) / 255
    for s, x, y in (("США", 596, 965), ("СССР", 452, 130)):
        g = raster(s, 7) * .8
        im[y:y + g.shape[0], x:x + g.shape[1]] = np.maximum(im[y:y + g.shape[0], x:x + g.shape[1]], g)
    a, b = great(SITE, AIM)
    return im, P(a, b)


Q = 60.0                                                           # OpenCV smooths lines on 8-bit pictures only: 60 = intensity 1
lv = lambda v: float(min(255, max(0, v * Q)))


def digits(seed, n):
    return "".join(str(x) for x in np.random.default_rng(seed).integers(0, 10, n))


def text(im, s, x, y, k=1.0, v=1.0, th=1):
    cv2.putText(im, s, (int(x), int(y)), FONT, k, lv(v), th, cv2.LINE_AA)


def side_data(im, f, x, n=26, k=1.15, tick=5, v=.42):
    """Columns of small changing figures: texture of a working display, never a readable claim."""
    for i in range(n):
        y = 70 + i * 38
        s = (f + i * 3) // (tick * (2 + i % 4))
        a = v * (1.6 if (f + i * 3) % (tick * (2 + i % 4)) < 2 else 1)
        text(im, digits(1000 * i + s, 4) + " " + digits(77 * i + s // 2, 3), x, y, k, a)


def missile(im, x, y, ang, L, v=1.7, f=0):
    """The display's own symbol for a missile, drawn by the beam: nose at (x, y), flying along ang (radians, picture axes)."""
    c, s = math.cos(ang), math.sin(ang)
    P = lambda q: np.round(np.array([[(x + (u - 1) * L * c - w * L * s) * 16, (y + (u - 1) * L * s + w * L * c) * 16] for u, w in q])).astype(np.int32).reshape(-1, 1, 2)
    fill = lambda q, k: cv2.fillPoly(im, [P(q)], lv(k), cv2.LINE_AA, 4)
    r = .105
    fill([(-.05, -r), (.70, -r), (.80, -r * .86), (.90, -r * .52), (1, 0), (.90, r * .52), (.80, r * .86), (.70, r), (-.05, r)], v)
    for q in (-1, 1):
        fill([(.24, q * r), (-.02, q * .27), (-.12, q * .27), (-.05, q * r)], v)
        fill([(.60, q * r), (.50, q * .19), (.44, q * .19), (.44, q * r)], v)
    for a in (.68, .34):                                              # joints of the stages stay dark
        cv2.polylines(im, [P([(a, -r), (a, r)])], False, lv(.12), max(2, int(L * .03)), cv2.LINE_AA, 4)
    for w, k in ((-.055, .30), (0, .52), (.055, .36)):                # exhaust
        k *= 1 + .35 * math.sin(f * 2.1 + w * 60)
        cv2.polylines(im, [P([(-.12, w), (-.12 - k, w * .5)])], False, lv(v * .8), max(2, int(L * .035)), cv2.LINE_AA, 4)


@lru_cache(1)
def fan():
    """Five tracks from one field, spread a little so that each symbol can be read; schematic, like the first."""
    base, path = map_base()
    d = np.gradient(path, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]
    u = np.linspace(0, 1, len(path))[:, None]
    return [path + nrm * k * np.sin(np.clip(u * 1.5, 0, 1) * np.pi / 2) for k in (0, 120, -120, 235, -235)]


FIVE_T = (-60, 4, 10, 16, 22)                                       # when each launch is reported (frames of the shot)


def tube_five(f, ghost=False):
    im = np.ascontiguousarray((map_base()[0] * .62 * Q).astype(np.uint8))
    for n, (path, t0) in enumerate(zip(fan(), FIVE_T)):
        g = f - t0
        if g < 0:
            continue
        i = int(min(.60, .60 if n == 0 else (.50, .50, .38, .38)[n - 1] * ramp(g, -3, 13)) * (len(path) - 1)) + (f // 5 if n == 0 else 0)
        i = max(3, i)
        q = np.round(path[:i + 1] * 16).astype(np.int32)
        cv2.polylines(im, [q.reshape(-1, 1, 2)], False, lv(.8), 3, cv2.LINE_AA, 4)
        for m in range(0, i - 6, 6):
            cv2.circle(im, tuple(int(v) for v in q[m]), 4 * 16, lv(1.2), -1, cv2.LINE_AA, 4)
        e, d = path[i], path[i] - path[i - 3]
        if not ghost:                                                # the afterglow keeps the track, not the symbol, or its shape would smear
            missile(im, e[0], e[1], math.atan2(d[1], d[0]), 104, 1.8 + 1.6 * math.exp(-g / 3), f)
    side_data(im, f, PX[0] - 190)
    text(im, "26 09 83", 60, 74, 2.0, .7, 2)
    return im.astype(np.float32) / Q


def tube_track(f, ghost=False, g0=.44, v=1 / 900, gone=None, n=5):
    """The five tracks later on: they crawl over the pole. With `gone` they are dropped one by one until the map is empty."""
    im = np.ascontiguousarray((map_base()[0] * .62 * Q).astype(np.uint8))
    for k, path in enumerate(fan()[:n]):
        a = 1.0
        if gone is not None and f >= gone + 6 * k:
            q = f - gone - 6 * k
            a = 0 if q > 6 else (1.5 if q % 3 == 0 else .15)
        if a == 0:
            continue
        i = int(min(.93, g0 - .045 * k + v * (f // 4 * 4)) * (len(path) - 1))
        q = np.round(path[:i + 1] * 16).astype(np.int32)
        cv2.polylines(im, [q.reshape(-1, 1, 2)], False, lv(.8 * a), 3, cv2.LINE_AA, 4)
        for m in range(0, i - 6, 6):
            cv2.circle(im, tuple(int(c) for c in q[m]), 4 * 16, lv(1.2 * a), -1, cv2.LINE_AA, 4)
        d = path[i] - path[i - 3]
        if not ghost:
            missile(im, path[i][0], path[i][1], math.atan2(d[1], d[0]), 104, 1.9 * a, f)
    side_data(im, f, PX[0] - 190)
    text(im, "26 09 83", 60, 74, 2.0, .7, 2)
    return im.astype(np.float32) / Q


tube_quiet = lambda f, ghost=False: tube_track(f, ghost, g0=.86, gone=6)      # the time has passed: nothing came
tube_drop = lambda f, ghost=False: tube_track(f, ghost, g0=.70, gone=22)
tube_far = lambda f, ghost=False: tube_track(f, ghost, g0=.58, v=1 / 500)


def tube_ask(f, off=46):
    """The question: the alert still stands on the tube. Then the set is switched off: the picture falls to a line, then to a point."""
    if f < off:
        return tube_alert(f + 70)
    w, h = PX
    g, im = f - off, np.zeros((h, w), np.float32)
    a, b = max(.006, .55 ** (g * 1.6)), 1.0 if g < 3 else max(.012, .50 ** (g - 2))
    n, m = max(6, int(h * a)), max(16, int(w * b))
    p = cv2.resize(tube_alert(off + 70), (m, n), interpolation=cv2.INTER_AREA)
    p = p * min(14, .35 / a) + (2.5 if g > 1 else .3)
    im[h // 2 - n // 2:h // 2 - n // 2 + n, w // 2 - m // 2:w // 2 - m // 2 + m] = np.minimum(p, 9)
    if b < .05:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        q = np.hypot(xx - w / 2, yy - h / 2)
        im += 8 * np.exp(-(q / 13) ** 2) + .8 * np.exp(-(q / 60) ** 2)
    return im


def tube_map(f, start=8, speed=1 / 96, ghost=False):
    """The operations picture: grid, coast lines, a flash at the site, then the track creeps out in radar steps."""
    base, path = map_base()
    im = np.ascontiguousarray((base * .80 * Q).astype(np.uint8))
    w, h = PX
    if f >= start:
        g = f - start
        fl = math.exp(-g / 5.0) * 3.2 + (.65 + .35 * (g % 14 < 7))
        p = path[0]
        cv2.circle(im, (int(p[0] * 16), int(p[1] * 16)), 6 * 16, lv(fl), -1, cv2.LINE_AA, 4)
        for q in range(1, 3):
            cv2.circle(im, (int(p[0]), int(p[1])), int(16 + g * 2.6 * q % 60), lv(.45 * math.exp(-g / 26)), 1, cv2.LINE_AA)
        st = max(0, g - 8)                                         # the symbol glides, a dot stays behind every 5 frames
        n = int(min(.66, st * speed) * (len(path) - 1))
        if n > 1 and ghost:
            cv2.polylines(im, [np.round(path[:n + 1] * 16).astype(np.int32).reshape(-1, 1, 2)], False, lv(.95), 3, cv2.LINE_AA, 4)
        elif n > 1:
            q = np.round(path[:n + 1] * 16).astype(np.int32)
            cv2.polylines(im, [q.reshape(-1, 1, 2)], False, lv(.95), 3, cv2.LINE_AA, 4)
            for m in range(0, n + 1, 5):
                cv2.circle(im, tuple(int(v) for v in q[m]), 5 * 16, lv(1.5), -1, cv2.LINE_AA, 4)
            e = path[n]
            fr = (g - 8) % 5
            d = path[n] - path[max(0, n - 3)]
            missile(im, e[0], e[1], math.atan2(d[1], d[0]), 100, 1.8 + 1.0 * math.exp(-fr / 1.5), f)
            e, b = e - d / (np.linalg.norm(d) + 1e-6) * 50, 72
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cv2.line(im, (int(e[0] + sx * b), int(e[1] + sy * b)), (int(e[0] + sx * b), int(e[1] + sy * (b - 10))), lv(1.1), 2, cv2.LINE_AA)
                    cv2.line(im, (int(e[0] + sx * b), int(e[1] + sy * b)), (int(e[0] + sx * (b - 10)), int(e[1] + sy * b)), lv(1.1), 2, cv2.LINE_AA)
            text(im, digits(st // 5 + 5, 5), e[0] + 84, e[1] - 12, 1.7, 1.1, 2)
            text(im, digits(st // 5 + 9, 4), e[0] + 84, e[1] + 16, 1.7, .8, 2)
    side_data(im, f, w - 190)
    text(im, "26 09 83", 60, 74, 2.0, .7, 2)
    im = im.astype(np.float32) / Q
    if start <= f < start + 24:                                    # the flash is light spilling in the phosphor, not a drawn ball
        x, y = path[0].astype(int)
        yy, xx = np.mgrid[-150:151, -150:151]
        q = np.hypot(xx, yy)
        g = f - start
        b = math.exp(-g / 4.5) * (5.5 * np.exp(-(q / 13) ** 2) + 1.1 * np.exp(-(q / 42) ** 2) + .3 * np.exp(-(q / 95) ** 2))
        im[y - 150:y + 151, x - 150:x + 151] += b[:im[y - 150:y + 151].shape[0]].astype(np.float32)
    return im


def tube_limb(f):
    """The officer's own picture (S6): the Earth's edge, half in sun, half in night. Then figures start to come in."""
    w, h = PX
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx, yy = xx / w, yy / h
    r = np.hypot((xx - .46) * 1.25, yy - 2.02)
    disc = np.clip((1.52 - r) / .004, 0, 1)
    sun = 1 / (1 + np.exp((xx - .50 - .16 * (yy - .6)) / .035))
    n = cloud()
    im = disc * (.03 + .70 * sun * (.45 + .85 * n)) + np.exp(-((r - 1.522) / .006) ** 2) * (.12 + 1.1 * sun)
    o = np.zeros((h, w), np.uint8)
    side_data(o, f, 60, 8, 1.3, 4, .7)
    side_data(o, f + 40, w - 210, 8, 1.3, 4, .7)
    return im.astype(np.float32) + o.astype(np.float32) / Q


@lru_cache(1)
def cloud():
    r, v = np.random.default_rng(9), np.zeros(PX[::-1], np.float32)
    for c, a in ((7, .5), (19, .3), (47, .2), (110, .14)):
        v += a * cv2.resize(r.random((c, int(c * 2.2))).astype(np.float32), PX, interpolation=cv2.INTER_CUBIC)
    return np.clip((v - .42) * 2.6, 0, 1)


def tube_alert(f):
    """Lines of figures come in one after another; СТАРТ in the middle of the frame, blinking slowly."""
    w, h = PX
    im = np.zeros((h, w), np.uint8)
    rows = min(22, 5 + f // 2)
    for i in range(rows):
        new = i == rows - 1
        s = "  ".join(digits(31 * i + q + (f // 9 if i > 12 else 0), c) for q, c in enumerate((2, 6, 4, 5, 3, 5)))
        if 8 <= i <= 12:
            continue
        if i < 8:                                                     # the first lines leave room for the symbol of what is reported
            text(im, s[:9], 110, 90 + i * 45, 3.3, 1.3 if new else .50, 2)
            text(im, s[-9:], 990, 90 + i * 45, 3.3, 1.3 if new else .50, 2)
            continue
        text(im, s, 110, 90 + i * 45, 3.3, 1.3 if new else .50, 2)
    missile(im, 700, 62 + 26 * math.exp(-f / 14), -math.pi / 2, 208, 1.7 if f % 26 < 18 else .8, f)
    on = 1.7 if (f % 26) < 18 else .35
    cv2.rectangle(im, (300, 430), (1100, 640), lv(.5 * on), 4, cv2.LINE_AA)
    im = im.astype(np.float32) / Q
    word = raster("СТАРТ", 20)
    y0, x0 = 535 - word.shape[0] // 2, 700 - word.shape[1] // 2
    im[y0:y0 + word.shape[0], x0:x0 + word.shape[1]] += word * on
    return im


GHOST = (tube_map, tube_five, tube_track, tube_quiet, tube_drop, tube_far)
PHOS = np.array([.30, 1.0, .56], np.float32)


def phosphor(fn, f, lines=300, persist=3):
    """Beam, persistence, scan lines, a slow hum bar, a trace of jitter."""
    im = fn(f)
    for p in range(1, persist + 1):
        if f - p >= 0:
            im = np.maximum(im, (fn(f - p, ghost=True) if fn in GHOST else fn(f - p)) * .52 ** p)
    h, w = im.shape
    im = cv2.GaussianBlur(im, (0, 0), 1.3) * 1.15 + .30 * cv2.GaussianBlur(im, (0, 0), 9) + .10 * cv2.resize(cv2.GaussianBlur(cv2.resize(im, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 8), (w, h))
    y = np.arange(h, dtype=np.float32)
    scan = .62 + .38 * np.cos(2 * np.pi * y * lines / h) + .0
    hum = 1 + .07 * np.cos(2 * np.pi * (y / h - f * .011))
    fl = 1 + .035 * math.sin(f * 2.9) + .02 * math.sin(f * 1.3)
    j = .5 * math.sin(f * 1.7)
    im = cv2.warpAffine(im, np.float32([[1, 0, j], [0, 1, 0]]), (w, h))
    return (im + .016) * (scan * hum * fl)[:, None]


# ------------------------------------------------------------------ plates
class Shot:
    def __init__(self, d, scale):
        import json
        self.d, self.s = Path(d), scale
        self.cam = json.loads((self.d / "cam.json").read_text())
        self.c = {}
        w, h = self.cam["size"]
        self.k = min(1.0, scale * W * OVER / w)
        self.size = (int(round(w * self.k)), int(round(h * self.k)))
        self.layers = [l for l in ("bg", "cd", "fg") if (self.d / f"{l}_z.npy").exists()]

    def get(self, n, ch=4):
        if n not in self.c:
            p = self.d / f"{n}.npy"
            if not p.exists():
                self.c[n] = None
            else:
                v = np.load(p).astype(np.float32)
                if self.k < .999:
                    v = cv2.resize(v, self.size, interpolation=cv2.INTER_NEAREST if n.endswith(("_z", "_uv", "_id")) else cv2.INTER_AREA)
                self.c[n] = v
        return self.c[n]


@lru_cache(64)
def disc(r):
    n = int(math.ceil(r))
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.clip(r + .5 - np.hypot(x, y), 0, 1).astype(np.float32)
    return k / k.sum()


def blur(v, r):
    if r < .6:
        return v
    if r <= 7:
        return cv2.filter2D(v, -1, disc(round(r * 4) / 4), borderType=cv2.BORDER_REPLICATE)
    q = 2 if r <= 16 else 4
    s = cv2.resize(v, (v.shape[1] // q, v.shape[0] // q), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.filter2D(s, -1, disc(round(r / q * 4) / 4), borderType=cv2.BORDER_REPLICATE), (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR)


def defocus(v, coc):
    """v premultiplied RGBA, coc in px (h, w): interpolate between a few disc blurs."""
    mx = float(np.percentile(coc, 99.7))
    if mx < .8:
        return v
    R = [0.0]
    for r in (1.6, 3.5, 7, 13, 22, 34):
        R.append(min(r, mx))
        if r >= mx:
            break
    out, c = np.zeros_like(v), np.clip(coc, 0, R[-1])
    stack = [blur(v, r) for r in R]
    for i in range(len(R) - 1):
        t = np.clip((c - R[i]) / (R[i + 1] - R[i]), 0, 1)
        m = ((c >= R[i]) & ((c < R[i + 1]) | (i == len(R) - 2)))[..., None]
        out += m * (stack[i] * (1 - t[..., None]) + stack[i + 1] * t[..., None])
    return out


def compose(sh, f, look):
    """One frame in linear light. look: dict(gain={group: g}, move=(dx, dy, dz) metres, focus m, ap px·m, tube fn, ids fn, fg=(dx, dy) px)."""
    sw, sht = sh.size
    ow, oh = int(round(W * sh.s)), int(round(H * sh.s))
    fl = sh.cam["lens"] / 36 * sht                                    # focal length in px (sensor height 36 mm)
    dx, dy, dz = look.get("move", (0, 0, 0))
    X, Y = np.meshgrid(np.arange(ow, dtype=np.float32) + (sw - ow) / 2, np.arange(oh, dtype=np.float32) + (sht - oh) / 2)
    zoom = look.get("zoom", 1.0)
    X, Y = (X - sw / 2) / zoom, (Y - sht / 2) / zoom
    if look.get("pan"):                                               # shift of the frame inside the plate, in parts of its width and height
        X, Y = X + look["pan"][0] * sw, Y + look["pan"][1] * sht
    if look.get("aim"):                                               # bring the middle of the tube to the middle of the picture
        m = next(sh.get(f"{l}_uv") for l in ("fg", "bg") if sh.get(f"{l}_uv") is not None)
        m = (m[..., 2] > .5) & (np.abs(m[..., 0] - .5) < .02) & (np.abs(m[..., 1] - .5) < .02)
        ys, xs = np.nonzero(m)
        X, Y = X + look["aim"] * (xs.mean() - sw / 2), Y + look["aim"] * (ys.mean() - sht / 2)
    roll = look.get("roll", 0.0)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        X, Y = c * X - s * Y, s * X + c * Y
    out = None
    for l in sh.layers:
        v = None
        tag = look.get("tag", "")
        for g, k in look["gain"].items():
            p = sh.get(f"{l}_{g}{tag}") if (sh.d / f"{l}_{g}{tag}.npy").exists() else sh.get(f"{l}_{g}")
            if p is None or k == 0:
                continue
            q = p * np.array([k, k, k, 0], np.float32)
            if g == "cold" and sh.get(f"{l}_id") is not None and look.get("ids"):
                idm = sh.get(f"{l}_id")
                on = idm[..., 2] > .5
                n = np.round(idm[..., 0] * 1000).astype(int) * on
                lut = np.array([1.0] + [look["ids"](i) for i in range(1, n.max() + 1)], np.float32)
                q[..., :3] *= cv2.GaussianBlur(lut[n], (0, 0), .7)[..., None]
            v = q if v is None else v + q
            al = p[..., 3]
        v[..., 3] = al
        if l in look.get("keep", {}):                                 # the part of the layer that belongs to it: small lettering of other objects can slip into a hold-out pass
            x0, x1, y0, y1 = look["keep"][l]
            m = np.zeros(v.shape[:2] + (1,), np.float32)
            m[int(y0 * sht):int(y1 * sht), int(x0 * sw):int(x1 * sw)] = 1
            v *= m
        uv = sh.get(f"{l}_uv")
        if uv is not None and look.get("tube") is not None:
            m = uv[..., 2]
            t = look["tube"]
            th, tw = t.shape
            spanx = max(40, np.ptp(np.where(m.max(0) > .5)[0])) if (m > .5).any() else tw
            q = min(1.0, spanx * 1.25 / tw)
            if q < 1:
                t = cv2.resize(t, (int(tw * q), int(th * q)), interpolation=cv2.INTER_AREA)
            th, tw = t.shape
            mm = np.maximum(m, 1e-4)
            pic = cv2.remap(t, uv[..., 0] / mm * (tw - 1), (1 - uv[..., 1] / mm) * (th - 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            v[..., :3] += (np.maximum(pic, 0) * m * look.get("tube_k", 1.0))[..., None] * PHOS
        if look.get("paint"):
            look["paint"](v, sh)
        z = sh.get(f"{l}_z")
        Z = z[..., 0] / np.maximum(z[..., 1], 1e-3)
        Z = np.where(z[..., 1] < .02, np.nan, Z)
        if np.isnan(Z).any():
            Z = np.where(np.isnan(Z), np.nanmedian(Z), Z).astype(np.float32)
        Z = np.maximum(Z.astype(np.float32), .05)
        # parallax: where in the plate does this output pixel look, given the depth it finds there
        qx, qy = X + sw / 2, Y + sht / 2
        lx, ly = (sh.s * q for q in look.get("fg", (0, 0))) if l == "fg" else (0, 0)
        if l == "cd" and look.get("cord"):                             # a cord between a fixed end and a moving one: (dy px, x px, row of the moving end, row of the fixed end)
            cy, cx, r0, r1 = look["cord"]
            c = min(cy / H, .92 * (r1 - r0)) / (r1 - r0)
            row = Y / oh * 1.0 + .5
            src = np.where(row < r1, (row - c * r1) / (1 - c), row)              # linear stretch between the two ends, solved for the place it came from
            wt = np.clip((r1 - src) / (r1 - r0), 0, 1)
            lx, ly = cx * sh.s * wt, (row - src) * oh
        for _ in range(3):
            zz = cv2.remap(Z, qx.astype(np.float32), qy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            zz = cv2.blur(zz, (3, 3)) if l == "fg" else zz
            k = np.maximum(.05, zz - dz) / zz
            qx, qy = sw / 2 + X * k + fl * dx / zz - lx, sht / 2 + Y * k - fl * dy / zz - ly
        look["oob"] = max(look.get("oob", 0), float(np.mean((qx < 0) | (qy < 0) | (qx > sw - 1) | (qy > sht - 1))))
        v = cv2.remap(v, qx.astype(np.float32), qy.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        v[..., 3] = np.clip(v[..., 3], 0, 1)
        v = np.maximum(v, 0)
        zz = np.maximum(.05, cv2.remap(Z, qx.astype(np.float32), qy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - dz)
        coc = look.get("ap", 0) * sh.s * np.abs(1 / zz - 1 / max(.05, look.get("focus", 2) - dz))
        if l == "fg":
            coc = cv2.dilate(coc, np.ones((3, 3), np.uint8))
        v = defocus(v, coc)
        out = v[..., :3] if out is None else out * (1 - v[..., 3:]) + v[..., :3]
    return out


@lru_cache(1)
def grain_bank():
    r = np.random.default_rng(1)
    return [cv2.GaussianBlur(r.normal(0, 1, (H + 64, W + 64, 3)).astype(np.float32) * np.array([1.0, .8, 1.25], np.float32), (0, 0), .85) for _ in range(3)]


def film(x, f, s, expo=1.0, sat=.92):
    """Lens and stock: haze and halation around lamps, an S curve that keeps red red, grain in the middle tones."""
    h, w = x.shape[:2]
    x = np.maximum(x, 0) * expo
    q = cv2.resize(x, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    hot = np.maximum(q - .35, 0)
    hot = np.minimum(hot, 6)
    b1, b2, b3 = (cv2.GaussianBlur(hot, (0, 0), r * s) for r in (3.0, 11, 46))
    glow = b1 * np.array([.16, .07, .05], np.float32) + b2 * np.array([.085, .055, .050], np.float32) + b3 * .060
    x = x + cv2.resize(glow, (w, h), interpolation=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = ((xx / w - .5) / .62) ** 2 + ((yy / h - .5) / .66) ** 2
    x *= (1 - .42 * np.clip(rr, 0, 1.3) ** 1.3)[..., None]
    L = (x @ np.array([.2627, .678, .0593], np.float32))[..., None]
    x = L + (x - L) * sat
    x = np.maximum(x, 0)
    pk = x.max(2, keepdims=True)                                     # tone-map the peak, keep the hue, let only the hottest bleach
    t = pk * (2.35 * pk + .02) / (pk * (2.30 * pk + .62) + .11)
    y = x / np.maximum(pk, 1e-6) * t
    wh = np.clip((pk - 1.8) / 9, 0, 1) * .75
    y = y * (1 - wh) + t * wh * np.array([1, .86, .76], np.float32) + y * 0
    y = np.clip(y + np.array([.0016, .0022, .0030], np.float32), 0, 1) ** (1 / 2.2)
    r = np.random.default_rng(f + 7)
    g = grain_bank()[f % 3]
    ox, oy = r.integers(0, 64, 2)
    g = g[oy:oy + H, ox:ox + W]
    if s != 1:
        g = cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA) * 1.4
    l = y.max(2, keepdims=True)
    y = y + g * (.010 + .034 * np.sqrt(np.clip(l, 0, 1)) * (1 - .75 * l))
    return np.clip(y, 0, 1)


# ------------------------------------------------------------------ what the satellite saw: a real photograph (NASA, STS-96, GPN-2000-001065, public domain)
GLINT = [(489, 694), (577, 660), (660, 638), (321, 728), (200, 650)]                      # its brightest cloud tops, in px of the crop below
GLINT_T = (9, 16, 23, 30, 37)                                                            # when the sensor takes each for a launch (frames of the shot)


@lru_cache(1)
def orbit(plates):
    v = cv2.imread(str(Path(plates) / "glint.jpg"))[:, 330:1151, ::-1].astype(np.float32) / 255
    v = cv2.fastNlMeansDenoisingColored((v * 255).astype(np.uint8), None, 3, 6, 5, 15).astype(np.float32) / 255
    g = cv2.GaussianBlur(v, (0, 0), 7)                                                     # film grain of the dark sea: smoothed, our own grain comes later
    k = np.clip((g.max(2) - .30) / .16, 0, 1)[..., None]
    v = v * k + cv2.GaussianBlur(v, (0, 0), 3.5) * (1 - k)
    v = np.maximum(v, 0) ** 2.2
    sky = np.clip((np.mgrid[0:v.shape[0], 0:v.shape[1]][1] * .265 + 330 - np.mgrid[0:v.shape[0], 0:v.shape[1]][0]) / 130, 0, 1)[..., None]
    return (v * (1 - .80 * sky)).astype(np.float32)                                        # reflections of the shuttle's window in the dark sky are held down


def clouds(F, f, plates, s):
    """One camera move over two shots: first as the sensor sees it (one colour, scanned, bright = launch), then as it was: sun on clouds."""
    src, w, h = orbit(plates), int(round(W * s)), int(round(H * s))
    g = F - 1245
    z = 1.44 - .22 * smooth(clip01(g / 120))
    k = h / src.shape[0] * z
    cx, cy = 474 - .16 * g, 730 - 6 * smooth(clip01(g / 120)) - 40 / z
    M = np.float32([[k, 0, w / 2 - cx * k], [0, k, h * .52 - cy * k]])
    x = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    x = np.maximum(x, 0)
    P = [(M @ np.array([a, b, 1.0])) for a, b in GLINT]
    lum = x @ np.array([.25, .6, .15], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    turn = ramp(F, 1300, 1318)                                         # the word «sun»: the picture gets its colour back
    out = 0
    if turn < 1:
        m = np.clip(lum * 1.1 - .06, 0, 1) ** 1.25 * .50
        o = np.zeros((h, w), np.uint8)
        for (px, py), t0 in zip(P, GLINT_T):
            q = g - t0
            if q < 0:
                continue
            d2 = (xx - px) ** 2 + (yy - py) ** 2
            m = m + (1.9 + 5 * math.exp(-q / 3)) * np.exp(-d2 / (15 * s) ** 2) + .30 * np.exp(-d2 / (60 * s) ** 2)
            b = int((62 + 70 * math.exp(-q / 2.5)) * s)
            th = max(1, int(3 * s))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    c = (int(px + sx * b), int(py + sy * b))
                    cv2.line(o, c, (c[0], int(c[1] - sy * b * .5)), lv(1.3), th, cv2.LINE_AA)
                    cv2.line(o, c, (int(c[0] - sx * b * .5), c[1]), lv(1.3), th, cv2.LINE_AA)
            cv2.putText(o, digits(GLINT_T.index(t0) * 7 + g // 6, 5), (int(px + 72 * s), int(py - 44 * s)), FONT, 2.3 * s, lv(1.0), th, cv2.LINE_AA)
        m = m + o.astype(np.float32) / Q
        m = cv2.GaussianBlur(m, (0, 0), 1.2 * s + .01) + .22 * cv2.GaussianBlur(m, (0, 0), 12 * s)
        scan = .60 + .40 * np.cos(2 * np.pi * np.arange(h) / max(2.0, 6.4 * s)) if s > .45 else np.full(h, .72)
        bar = 1 + .10 * np.exp(-(((np.arange(h) / h - g * .021) % 1) / .05) ** 2)          # the scanning line runs down the picture
        m = (m + .012) * (scan * bar * (1 + .03 * math.sin(g * 2.9)))[:, None].astype(np.float32)
        out = m[..., None] * PHOS * (1 - turn)
    if turn > 0:
        c = x * np.array([1.10, 1.0, .84], np.float32) * .52
        for n, (px, py) in enumerate(P):                              # the same five places: sunlight, glittering as the angle changes
            a = .75 + .25 * math.sin(g * .23 + n * 1.9)
            d2 = (xx - px) ** 2 / 1.8 + (yy - py) ** 2 * 2.2
            c = c + (a * (.9 * np.exp(-d2 / (30 * s) ** 2) * np.clip(lum * 2.2, 0, 1) + .10 * np.exp(-d2 / (120 * s) ** 2)))[..., None] * np.array([1.25, .92, .55], np.float32)
        out = out + c * turn
    return out.astype(np.float32)


# ------------------------------------------------------------------ the first ten seconds, shot by shot
def strike(f, t0):
    """Old tubes behind the glass catching: two false starts, then they hold and breathe a little."""
    g = f - t0
    if g < 0:
        return 0.0
    k = {0: .55, 1: .12, 2: .02, 3: .80, 4: .35, 5: .75}.get(int(g), 1.0)
    return k * (1 + .035 * math.sin(f * 2.3) + .025 * math.sin(f * .71))


breathe = lambda f: math.sin(2 * math.pi * f / 118)
CUTS = [("wide", 0, 57), ("crt", 57, 108), ("shoulder", 108, 139), ("hand", 139, 167), ("log", 167, 203), ("relay", 203, 234), ("map", 234, 272), ("macro", 272, 308), ("five", 308, 344),
        # the officer on duty; no launch button, a telephone
        ("duty", 344, 394), ("rank", 394, 438), ("keys", 438, 494), ("phone2", 494, 538),
        # the alarm went up by itself; what will he say?
        ("up", 538, 578), ("command", 578, 625), ("hover", 625, 683),
        # the crew checks: no fault
        ("crew", 683, 735), ("test", 735, 773),
        # only five?
        ("only", 773, 836), ("pov", 836, 890), ("still", 890, 927),
        # he lifts the receiver
        ("lift", 927, 992), ("empty", 992, 1048), ("alone", 1048, 1109),
        # the wait
        ("clock", 1109, 1168), ("breath", 1168, 1204), ("quiet", 1204, 1245),
        # what the satellite saw
        ("clouds", 1245, 1365),
        # perhaps they would have seen it without him; he did not know
        ("drop", 1365, 1408), ("others", 1408, 1450), ("wait", 1450, 1510),
        # in his place
        ("seat", 1510, 1555), ("ask", 1555, 1619), ("end", 1619, 1798)]
SAME = {"end": "wide", "ask": "crt", "five": "map", "rank": "shoulder", "up": "relay", "hover": "hand", "test": "relay", "only": "map", "still": "shoulder", "alone": "wide", "breath": "duty",
        "quiet": "map", "drop": "command", "others": "crew", "wait": "duty", "seat": "pov"}        # shots that look again at a plate, from another framing


def look_wide(f, F):
    a = strike(F, 9)
    return dict(gain=dict(alarm=.62 * a, cold=.50, crt=.55), zref=4.0, move=(.006 - .012 * f / 57, .006 * f / 57, .02 + .34 * f / 57), focus=2.1 + 5.2 * ramp(f, 2, 16), ap=9,
                fg=(0, .9 * breathe(f)), tube=phosphor(tube_limb, f + 20), tube_k=.8), 1.9


def look_crt(f, F):
    pull = ramp(f, 34, 45)
    return dict(gain=dict(alarm=.60 * strike(F, -99), cold=.80, crt=1.0), zref=1.1, move=(-.007 + .014 * f / 51, .002, .02 + .10 * f / 51), focus=.86 + 5.4 * pull, ap=17,
                tube=phosphor(tube_alert, f), tube_k=1.0), 1.9


def look_shoulder(f, F):
    p = .80 + .20 * math.sin(2 * math.pi * F / 40)
    return dict(gain=dict(alarm=.95 * p, cold=.42), move=(.012 - .026 * f / 31, .002 * breathe(f + 20), .02 + .05 * f / 31), focus=.80, ap=20, fg=(0, 1.3 * breathe(f + 25)), tube=phosphor(tube_alert, f + 40), tube_k=.7), 2.6


def look_hand(f, F):
    return dict(gain=dict(alarm=.62 * strike(F, -99), cold=.40, crt=.8), move=(.010 - .012 * f / 28, 0, .012 + .030 * f / 28), focus=.60, ap=15, keep=dict(fg=(0, 1, 0, .55)), fg=(1.2 * math.sin(f * .33), 1.6 * math.sin(f * .45) + 34 * ramp(f, 1, 17) - 9 * ramp(f, 19, 27)),
                tube=phosphor(tube_alert, f + 51), tube_k=.8), 2.3


def look_log(f, F):
    n = 8
    tag = f"_f{f}" if f < n else ""
    p = .62 + .38 * math.sin(2 * math.pi * F / 40)
    return dict(gain=dict(alarm=.95 * p, cold=1.0), move=(-.005 + .003 * f / 36, .003 * f / 36, .004 + .035 * f / 36), focus=.335, ap=7, tag=tag), 1.7


RELAY_T = [2, 7, 11, 14, 19, 22, 26]                                 # frames at which the call moves one cabinet row on (relay clicks)


def look_relay(f, F):
    n = sum(f >= t for t in RELAY_T)
    last = RELAY_T[n - 1] if n else 0

    def ids(i):
        h = (i * 2654435761) % 997 / 997
        if i % 11 < n * 1.6 and i % 3 != 1:
            return 7.0 + 9.0 * math.exp(-(f - last) / 2.0) * (i % 11 >= (n - 1) * 1.6)
        return .8 if h > .7 else .05
    return dict(gain=dict(alarm=.55 * (.8 + .2 * math.sin(2 * math.pi * F / 40)), cold=.62), move=(-.022 + .044 * f / 31, .0, .02 + .06 * f / 31), focus=.62 + .34 * ramp(f, 4, 20), ap=15, ids=ids), 2.4


def look_map(f, F):
    return dict(gain=dict(alarm=1.0 * (.8 + .2 * math.sin(2 * math.pi * F / 40)), cold=1.5, crt=.8), move=(-.006 + .010 * f / 38, .0, .01 + .09 * f / 38), focus=.66, ap=11,
                tube=phosphor(tube_map, f), tube_k=1.15), 1.45


def look_macro(f, F):
    g = f + 38
    return dict(gain=dict(alarm=1.0 * (.8 + .2 * math.sin(2 * math.pi * F / 40)), cold=.60, crt=.7), move=(.003 - .006 * f / 38, -.008 + .018 * f / 38, .0 + .030 * f / 38), focus=.36, ap=7,
                tube=phosphor(tube_map, g), tube_k=1.0), 1.45


def look_five(f, F):
    return dict(gain=dict(alarm=1.0 * (.8 + .2 * math.sin(2 * math.pi * F / 40)), cold=1.2, crt=.8), move=(.004 - .008 * f / 36, .0, .05 + .07 * f / 36), focus=.66, ap=11,
                tube=phosphor(tube_five, f), tube_k=1.15), 1.45


def look_ask(f, F):
    """«Would you believe the screen?»: closer and closer to it, then it is switched off and only a point of light is left."""
    k = 1 - ramp(f, 45, 52)
    z = 1.12 + .30 * smooth(f / 63) + .75 * ramp(f, 44, 63)
    return dict(gain=dict(alarm=.34 * k, cold=.55 * k + .02, crt=.8 * k), move=(0, 0, 0), zoom=z, aim=ramp(f, -30, 54), focus=.86, ap=17, tube=phosphor(tube_ask, f, persist=2), tube_k=1.0), 1.9


def look_end(f, F):
    """After the story: the alarm is dark, the hall falls out of focus behind the channel image."""
    d = 1 - .45 * ramp(f, 0, 40)
    return dict(gain=dict(alarm=0, cold=.40 * d, crt=.30 * d), move=(.0, .0, .24 - .20 * f / 179), focus=.62, ap=17, tube=phosphor(tube_limb, f + 20), tube_k=.28 * d), 1.7


red = lambda F, lo=.8, T=40: lo + (1 - lo) * math.sin(2 * math.pi * F / T)     # the panel's slow pulse


def look_duty(f, F):
    return dict(gain=dict(alarm=.66 * red(F, .85), cold=.55, crt=.7), zref=2.4, pan=(-.058 + .012 * f / 50, 0), move=(0, 0, .02 + .16 * f / 50), focus=1.55 + 3 * (1 - ramp(f, 3, 15)), ap=15, fg=(0, 1.1 * breathe(f)), tube=phosphor(tube_track, f), tube_k=.9), 1.9


def look_rank(f, F):
    """His shoulder: two stripes, two stars, wool. The red light travels over it."""
    return dict(gain=dict(alarm=1.0 * red(F, .70), cold=.62), zoom=1.42 - .05 * f / 44, pan=(.10 - .05 * f / 44, -.03), move=(0, 0, 0), focus=.80, ap=20, fg=(0, 1.3 * breathe(f + 60)), tube=phosphor(tube_track, f + 50), tube_k=.7), 2.6


def look_keys(f, F):
    """His desk: keys, small lamps, a toggle. Nothing here launches anything."""
    return dict(gain=dict(alarm=.60 * red(F), cold=.85, crt=.8), zoom=1.12, pan=(-.075 + .15 * smooth(f / 55), .0), move=(0, 0, .012), focus=.47 - .10 * smooth(f / 55), ap=11, tube=phosphor(tube_limb, f), tube_k=.8), 2.0


def look_phone2(f, F):
    p = ramp(f, 2, 15)
    return dict(gain=dict(alarm=.60 * red(F), cold=.80, crt=.9), move=(.003 - .006 * f / 44, 0, .025 + .06 * f / 44), focus=3.2 - 2.58 * p, ap=15, tube=phosphor(tube_track, f + 90), tube_k=.9), 1.9


UP_T = [1, 3, 5, 8, 10, 13, 15, 18, 21, 24, 27, 30]


def look_up(f, F):
    """The same cabinet, now fast and to the other side: the alarm goes up by itself."""
    n = sum(f >= t for t in UP_T)

    def ids(i):
        c = 11 - i % 12
        return 12.0 if c == n - 1 else (5.0 if c < n else .06)
    return dict(gain=dict(alarm=.42 * red(F), cold=.55), zoom=1.22, move=(.040 - .085 * f / 40, 0, .02 + .05 * f / 40), focus=.62 + .30 * ramp(f, 0, 30), ap=15, ids=ids), 2.4


def look_command(f, F):
    k = ramp(f, 0, 5)
    return dict(gain=dict(alarm=.75 * k * red(F, .75, 24), cold=.42, crt=.75), zref=3.6, move=(.03 - .05 * f / 47, 0, .05 + .50 * f / 47), focus=3.4, ap=16, tube=phosphor(tube_far, f + 30), tube_k=.85), 1.9


def look_hover(f, F):
    """«What will he report?» The hand waits over the receiver, moves back a little, stays."""
    y = 26 - 30 * ramp(f, 8, 24) + 16 * ramp(f, 34, 50)
    return dict(gain=dict(alarm=.60 * red(F), cold=.45, crt=.8), zoom=1.20, pan=(-.02, .03), move=(-.010 + .016 * f / 58, 0, .010 + .045 * f / 58), focus=.60, ap=15, keep=dict(fg=(0, 1, 0, .55)), fg=(1.4 * math.sin(f * .41) - 6 * ramp(f, 8, 24), y + 1.8 * math.sin(f * .53)),
                tube=phosphor(tube_alert, f + 60), tube_k=.8), 2.3


def look_crew(f, F):
    """The crew runs its checks: lamp row after lamp row is called up and answers."""
    def ids(i):
        for first, count, t0 in ((105, 8, 3), (50, 7, 17), (98, 7, 31)):    # the three lamp rows in view, one after the other
            if first <= i < first + count:
                q = f - t0 - (i - first) * 1.6
                return .06 if q < 0 else 4.5 + 16 * math.exp(-q / 2.5)
        return .3
    return dict(gain=dict(alarm=.62 * red(F), cold=.80, crt=.8), zref=1.9, move=(-.014 + .028 * f / 52, 0, .10 + .14 * f / 52), focus=1.75 + 1.9 * ramp(f, 14, 32), ap=14, ids=ids, tube=phosphor(tube_limb, f), tube_k=.7), 2.7


def look_test(f, F):
    """«No fault»: every lamp of the row holds, steady."""
    n = ramp(f, 0, 9) * 12

    def ids(i):
        return 6.0 if i % 12 < n else .06
    return dict(gain=dict(alarm=.26 * red(F), cold=.70), zoom=1.62, pan=(.10, -.09), move=(.0, -.006 + .012 * f / 38, .01 + .03 * f / 38), focus=.70, ap=13, ids=ids), 2.3


def look_only(f, F):
    """Five on a map with room for hundreds: the picture draws back from them."""
    return dict(gain=dict(alarm=1.0 * red(F), cold=1.2, crt=.8), zoom=1.42 - .38 * smooth(f / 62), move=(0, 0, .02), focus=.66, ap=11, tube=phosphor(tube_track, f + 20), tube_k=1.1), 1.45


def look_pov(f, F):
    p = ramp(f, 20, 36)
    return dict(gain=dict(alarm=.62 * red(F), cold=.62, crt=.8), zref=1.4, move=(.010 - .016 * f / 54, 0, .01 + .11 * f / 54), focus=.86 + 3.4 * (1 - p), ap=13, tube=phosphor(tube_limb, f + 60), tube_k=.95), 1.9


def look_still(f, F):
    """Everything waits for him."""
    k = 1 - .45 * ramp(f, 0, 30)
    return dict(gain=dict(alarm=.80 * k * red(F, .85, 60), cold=.36 * k), zoom=1.10 + .06 * f / 37, pan=(-.03, .0), move=(0, 0, 0), focus=.80, ap=20, fg=(0, .8 * breathe(f + 25)), tube=phosphor(tube_alert, f + 40), tube_k=.7), 2.6


def look_lift(f, F):
    """The receiver goes up 11 cm; the cord follows. The hand was already heard on it."""
    u = 1 - ramp(f, 1, 24) - .035 * math.sin(clip01((f - 22) / 16) * math.pi)
    y, x = 405 * u + 1.6 * math.sin(f * .37), -40 * u + 1.2 * math.sin(f * .29)
    return dict(gain=dict(alarm=.50 * red(F, .85, 60), cold=.75, crt=.8), move=(-.002 + .004 * f / 65, 0, .030 + .035 * f / 65), focus=.66, ap=11, fg=(x, y), cord=(y, x, .49, .745), keep=dict(fg=(0, 1, 0, .60), cd=(0, .32, 0, 1)), tube=phosphor(tube_alert, f + 77), tube_k=.8), 2.1


def look_empty(f, F):
    """The empty cradle while he says it."""
    return dict(gain=dict(alarm=.42 * red(F, .85, 60), cold=.90, crt=.8), move=(.003 - .006 * f / 56, 0, .020 + .030 * f / 56), focus=.33, ap=6), 2.1


def look_alone(f, F):
    a = red(F, .8, 60)
    return dict(gain=dict(alarm=.62 * a, cold=.30, crt=.45), zref=4.0, zoom=1.52 - .16 * smooth(f / 61), pan=(-.06 + .03 * f / 61, .17 - .03 * f / 61), move=(0, 0, .04), focus=2.1, ap=10, fg=(0, .9 * breathe(f)), tube=phosphor(tube_limb, f + 20), tube_k=.8), 2.0


def hands(minutes, blur=0.0):
    """The hands of the wall clock, laid on its dial in the plate: dark steel, a soft shadow, blurred when they run."""
    def paint(v, sh):
        h, w = v.shape[:2]
        fl, d = sh.cam["lens"] / 36 * h, 1.25 - .030
        cx, cy, R = w / 2 + fl * .012 / d, h / 2 - fl * .075 / d, fl * .150 / d
        def cover(ox, oy, soft):
            m = np.zeros((h, w), np.float32)
            N = 1 if blur < .05 else 8
            for q in range(N):
                t = minutes + blur * (q / N - .5)
                o = np.zeros((h, w), np.uint8)
                for a, L, th in ((t / 720 * 2 * math.pi, .50, .050), (t / 60 * 2 * math.pi, .80, .034)):
                    c, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
                    b = np.array([cx + ox, cy + oy])
                    p = np.array([b - c * R * .13 + n * R * th * .6, b - c * R * .13 - n * R * th * .6, b + c * R * L - n * R * th * .35, b + c * R * L + n * R * th * .35])
                    cv2.fillPoly(o, [np.round(p * 16).astype(np.int32).reshape(-1, 1, 2)], 255, cv2.LINE_AA, 4)
                cv2.circle(o, (int((cx + ox) * 16), int((cy + oy) * 16)), int(R * .055 * 16), 255, -1, cv2.LINE_AA, 4)
                m += o.astype(np.float32) / 255 / N
            return cv2.GaussianBlur(m, (0, 0), soft)[..., None]
        v[..., :3] *= 1 - .45 * cover(R * .035, R * .05, R * .022)
        a = cover(0, 0, .7)
        v[..., :3] = v[..., :3] * (1 - a) + v[..., :3] * .09 * a
    return paint


def look_clock(f, F):
    """About 23 minutes of waiting pass on the dial. The start is only «after midnight»: no source here gives the minute."""
    q = lambda x: 9 + 23 * ramp(x, 9, 50)
    return dict(gain=dict(alarm=.42 * red(F, .75, 60), cold=.85), zref=1.2, pan=(.035, .0), move=(0, 0, .0 + .09 * f / 59), focus=1.22, ap=8, paint=hands(q(f), q(f + .5) - q(f - .5))), 1.75


def look_breath(f, F):
    a = red(F, .8, 60)
    return dict(gain=dict(alarm=.40 * a, cold=.36, crt=.55), zref=2.4, zoom=1.50 + .05 * f / 36, pan=(.12, .10), move=(0, 0, .02), focus=1.55, ap=15, fg=(0, 1.5 * breathe(f * 1.4)), tube=phosphor(tube_far, f + 90), tube_k=.8), 2.2


def look_quiet(f, F):
    """The tracks are dropped one by one; the red light on the case dies with them. Nothing came."""
    k = 1 - ramp(f, 14, 34)
    return dict(gain=dict(alarm=.9 * k, cold=1.35, crt=.8), zoom=1.04 + .05 * f / 41, move=(0, 0, .02), focus=.66, ap=11, tube=phosphor(tube_quiet, f), tube_k=1.1), 1.45


def look_drop(f, F):
    k = 1 - ramp(f, 26, 40)
    return dict(gain=dict(alarm=.60 * k, cold=.50, crt=.75), zref=3.6, zoom=1.12, pan=(.0, .04), move=(-.03 + .05 * f / 43, 0, .30 - .24 * f / 43), focus=3.4, ap=16, tube=phosphor(tube_drop, f), tube_k=.85), 1.9


def look_others(f, F):
    ids = lambda i: 5.0 if (i * 2654435761 + f // 7 * 389) % 997 / 997 > .35 else .10
    return dict(gain=dict(alarm=0, cold=.75, crt=.8), zref=1.9, zoom=1.16, pan=(.05, -.02), move=(.03 - .05 * f / 42, 0, .03), focus=3.3 - 1.55 * ramp(f, 6, 24), ap=14, ids=ids, tube=phosphor(tube_limb, f + 30), tube_k=.7), 3.0


def look_wait(f, F):
    """«But he did not know»: the red light of that night is back on him alone; the picture leaves him there."""
    return dict(gain=dict(alarm=.62 * red(F, .85, 60), cold=.20, crt=.5), zref=2.4, zoom=1.34 - .30 * smooth(f / 60), pan=(.10 - .08 * smooth(f / 60), .07 - .06 * smooth(f / 60)), move=(0, 0, .02), focus=1.55, ap=17, fg=(0, 1.1 * breathe(f)), tube=phosphor(tube_track, f), tube_k=.7), 2.0


def look_seat(f, F):
    """«If you were in his place»: his chair, his telephone; then we turn to the screen."""
    u = smooth(clip01(f / 45))
    return dict(gain=dict(alarm=.55 * red(F, .85), cold=.60, crt=.9), zref=1.4, zoom=1.02 + .16 * u, pan=(-.02 + .125 * u, -.02 * u), move=(0, 0, .02), focus=.70 + .15 * u, ap=12, tube=phosphor(tube_alert, f + 25), tube_k=1.0), 1.9


LOOK = dict(duty=look_duty, rank=look_rank, keys=look_keys, phone2=look_phone2, up=look_up, command=look_command, hover=look_hover, crew=look_crew, test=look_test, only=look_only, pov=look_pov, still=look_still, lift=look_lift,
            empty=look_empty, alone=look_alone, clock=look_clock, breath=look_breath, quiet=look_quiet, drop=look_drop, others=look_others, wait=look_wait, seat=look_seat,
            five=look_five, ask=look_ask, end=look_end, wide=look_wide, crt=look_crt, shoulder=look_shoulder, hand=look_hand, log=look_log, relay=look_relay, map=look_map, macro=look_macro)
_S = {}


def frame(args):
    F, plates, s = args
    n, a, b = next(c for c in CUTS if c[1] <= F < c[2])
    if n == "clouds":
        y = film(clouds(F, F - a, plates, s), F, s, 1.35)
        return (y * 255 + np.random.default_rng(F).uniform(-.5, .5, y.shape).astype(np.float32)).clip(0, 255).astype(np.uint8)
    if n not in _S:
        _S.clear()
        _S[n] = Shot(Path(plates) / SAME.get(n, n), s)
    look, expo = LOOK[n](F - a, F)
    r = np.random.default_rng(F)                                      # gate weave: well under a pixel
    look["roll"] = look.get("roll", 0) + .0004 * math.sin(F * .31)
    mv = look["move"]
    look["move"] = (mv[0] + .0006 * math.sin(F * .19) * look["focus"] ** .5, mv[1] + .0005 * math.sin(F * .27 + 1) * look["focus"] ** .5, mv[2])
    push = look["move"][2]                                            # most of a push is lens, little is travel: near edges tear if the plate must show what it never saw
    look["zoom"] = look.get("zoom", 1.0) * (1 + .70 * push / look.get("zref", look["focus"]))
    look["move"] = (*look["move"][:2], .30 * push)
    y = film(compose(_S[n], F - a, look), F, s, expo)
    if look["oob"] > .0005:
        print(f"frame {F} ({n}): {look['oob']:.1%} of the picture looks past the plate's edge", flush=True)
    return (y * 255 + r.uniform(-.5, .5, y.shape).astype(np.float32)).clip(0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plates"), ap.add_argument("out"), ap.add_argument("--from", dest="a", type=int, default=0), ap.add_argument("--to", dest="b", type=int, default=310)
    ap.add_argument("--scale", type=float, default=1.0), ap.add_argument("--still")
    q = ap.parse_args()
    if q.still:
        fs = [int(x) for x in q.still.split(",")]
        with Pool(4) as p:
            ims = p.map(frame, [(f, q.plates, q.scale) for f in fs], chunksize=1)
        cols = 6
        rows = [np.hstack(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols]))) for i in range(0, len(ims), cols)] if len(ims) > cols else [np.hstack(ims)]
        cv2.imwrite(q.out, np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
        return
    w, h = int(round(W * q.scale)), int(round(H * q.scale))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "9",
                           "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709", q.out], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for im in p.imap(frame, [(f, q.plates, q.scale) for f in range(q.a, q.b)], chunksize=6):
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
