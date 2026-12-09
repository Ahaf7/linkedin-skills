"""Film 1 (internal name «قطرة حبر»; never shown on screen). Track 1: intellectual security.

Sumi-e ink motion on white space. One drop of ink in clear water → the ink fills a head that hears only
one voice → a filter called «the question» stops it → many voices return, wider than one.
Ink is simulated (particles advected by an analytic curl-noise field, plus a noise-textured fill inside
the head), rendered as a density field in numpy; line art and type are Skia vectors. No images.

    python3 edit.py --half --stills 1,5,12   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 40.28
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

PAPER, INK, INDIGO, GREY, SOFT = "#F4F1EA", "#0D0D10", "#2E3F9E", "#A29E95", "#5E5B55"
INK_RGB = np.array([0.045, 0.047, 0.065], np.float32)

f = Film("film-1", palette=dict(bg=PAPER, accent=INDIGO, card_bg=PAPER, card_fg="#1d1c1a", card_muted="#6d6a64",
                                end_bg=PAPER, end_fg="#2a2926", end_logo="color"),
         watermark="color", hold=1.2, post=Post(grain=0.016, vignette=0.10))
f.caption_style = dict(color="#1b1a18", shadow=0.0, halo=PAPER)
f.no_caption |= {"l8"}                      # its three ideas are drawn as labelled ink icons
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end

T_D1 = 1.9                                  # first drop meets the water
T_D2 = ph("l3", 0).at + 1.05                # «ثمّ قطرة ثانية»
T_HEAD = L["l4"].at - 1.1                   # the water becomes a head
T_FULL = L["l4"].speechEnd                  # ink fills the head
T_FIL = L["l5"].at + 1.4                    # the filter slides in
T_Q = [ph("l6", i).at for i in range(4)]    # the four questions
T_OPEN = L["l7"].at - 0.4                   # many voices return
T_WIDE = ph("l7", 2).at                     # «ووطنك… أوسع»
T_ICON = L["l8"].at - 0.45
T_CLEAR = L["l9"].at - 0.5
T_LAST = L["l10"].at - 0.4
SURF_Y = 330

# ------------------------------------------------------------------ head profile (drawn here)
_HEAD = [(0.30, 1.00), (0.28, 0.86), (0.16, 0.74), (0.08, 0.58), (0.07, 0.40), (0.13, 0.22), (0.25, 0.09),
         (0.40, 0.02), (0.55, 0.00), (0.69, 0.05), (0.79, 0.15), (0.83, 0.27), (0.845, 0.355), (0.835, 0.395),
         (0.90, 0.48), (0.915, 0.505), (0.885, 0.53), (0.855, 0.545), (0.865, 0.575), (0.85, 0.60),
         (0.84, 0.612), (0.858, 0.635), (0.845, 0.665), (0.835, 0.715), (0.80, 0.765), (0.70, 0.79),
         (0.64, 0.82), (0.62, 0.88), (0.62, 1.00)]
HH = 640.0
HW = HH * 0.92
HX0, HY0 = 960 - 0.47 * HW, 270
HEAD_PTS = [(HX0 + x * HW, HY0 + y * HH) for x, y in _HEAD]
SKULL = (HX0 + 0.47 * HW, HY0 + 0.33 * HH)            # centre of the voices
FIL_Y = HY0 + 0.47 * HH
CHIN_Y = HY0 + 0.78 * HH


def catmull(pts, n=10):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(n):
            u = j / n
            u2, u3 = u * u, u * u * u
            out.append(tuple(0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u3) for k in (0, 1)))
    out.append(pts[-1])
    return out


HEAD_SMOOTH = catmull(HEAD_PTS)
HEAD_PATH = path(HEAD_SMOOTH)

# ------------------------------------------------------------------ camera (shared by Skia and the ink field)
def camera(t):
    z, cx, cy = 1.0, 960.0, 540.0
    k = ramp(t, L["l4"].at, T_FULL + 1.5, CAMERA)
    z, cy = lerp(z, 1.10, k), lerp(cy, 520, k)
    k = ramp(t, L["l5"].at - 0.2, T_FIL + 0.4, CAMERA)                 # make room for the questions
    z, cx, cy = lerp(z, 1.0, k), lerp(cx, 1190, k), lerp(cy, 540, k)
    k = ramp(t, T_OPEN - 0.3, T_OPEN + 1.4, CAMERA)
    z, cx, cy = lerp(z, 1.0, k), lerp(cx, 960, k), lerp(cy, 520, k)
    k = ramp(t, T_WIDE - 0.2, L["l7"].speechEnd + 0.6, CAMERA)        # «أوسع»: pull back
    z = lerp(z, 0.80, k)
    k = ramp(t, T_CLEAR - 0.2, T_CLEAR + 1.2, CAMERA)
    z, cx, cy = lerp(z, 0.86, k), lerp(cx, 960, k), lerp(cy, 560, k)
    k = ramp(t, T_LAST - 0.2, T_LAST + 1.2, CAMERA)
    z, cy = lerp(z, 0.74, k), lerp(cy, 640, k)
    dx, dy, dz = drift(t, 4.0, 0.05, 3)
    return z * (1 + dz), cx + dx, cy + dy


# ------------------------------------------------------------------ ink simulation (deterministic, precomputed)
FPS_ = 30
DT = 1.0 / FPS_
_rng = np.random.default_rng(11)
_K = _rng.uniform(-1, 1, (7, 2))
_K = _K / np.linalg.norm(_K, axis=1, keepdims=True) * _rng.uniform(2 * math.pi / 420, 2 * math.pi / 110, (7, 1))
_A = _rng.uniform(18, 34, 7) / np.linalg.norm(_K, axis=1)
_W = _rng.uniform(0.15, 0.5, 7)
_PH = _rng.uniform(0, 2 * math.pi, 7)


def curl(x, y, t):
    arg = _K[:, 0, None] * x[None] + _K[:, 1, None] * y[None] + (_W * t + _PH)[:, None]
    c_ = np.cos(arg)
    u = (_A[:, None] * _K[:, 1, None] * c_).sum(0)
    v = -(_A[:, None] * _K[:, 0, None] * c_).sum(0)
    return u, v


class InkDrop:
    """A drop of ink entering still water, as a procedural vortex ring (cap, stem, rolling ring) that
    slowly dissolves along a curl-noise field. pos(age) is a closed-form function, so any frame and its
    short history (the filaments) can be evaluated directly."""
    def __init__(self, t0, x0, n, seed, depth=390, scale=1.0):
        r = np.random.default_rng(seed)
        self.t0, self.x0, self.n, self.depth, self.sc = t0, x0, n, depth, scale
        role = r.random(n)
        self.ring, self.stem, self.cap = role < 0.70, (role >= 0.70) & (role < 0.93), role >= 0.93
        self.phi = r.uniform(0, 2 * math.pi, n)
        self.psi0 = r.uniform(0, 2 * math.pi, n)
        self.rr = np.abs(r.normal(0, 0.55, n)) + 0.15
        self.u = r.random(n) ** 0.8
        self.jx, self.jy = r.normal(0, 1, n), r.normal(0, 1, n)
        self.lobe = r.uniform(0, 2 * math.pi)
        self.spd = r.uniform(0.75, 1.25, n)

    def pos(self, age):
        if age <= 0:
            return None
        sc = self.sc
        e1 = 1 - math.exp(-age / 1.7)
        yc = SURF_Y + self.depth * sc * e1 + 6 * age          # ring centre sinks, then drifts
        R = sc * (16 + 150 * (1 - math.exp(-age / 2.1)))
        R = R * (1 + 0.28 * np.sin(3 * self.phi + self.lobe) * min(1, age / 3))
        a_ = sc * (8 + 52 * (1 - math.exp(-age / 2.6))) * self.rr
        psi = self.psi0 + 3.0 * (1 - math.exp(-age / 2.2)) * self.spd
        rad_ = R + a_ * np.cos(psi)
        x = self.x0 + rad_ * np.cos(self.phi)
        y = yc - a_ * np.sin(psi) + 0.16 * rad_ * np.sin(self.phi)
        # the stem: the path the drop took, thinning
        ys = SURF_Y + 4 + self.u * (yc - SURF_Y) * 0.92
        xs = self.x0 + self.jx * (3 + 12 * self.u + 4 * age) * sc
        x = np.where(self.stem, xs, x)
        y = np.where(self.stem, ys, y)
        # the cap: ink that stayed near the surface and spreads sideways
        xc = self.x0 + self.jx * (20 + 55 * math.sqrt(age)) * sc
        yc2 = SURF_Y + 5 + np.abs(self.jy) * (6 + 16 * math.sqrt(age)) * sc
        x = np.where(self.cap, xc, x)
        y = np.where(self.cap, yc2, y)
        # dissolution along the water's slow currents
        A = min(150.0, 4 + 24 * age ** 0.85) * sc
        u, v = curl(x, y, self.t0 + age)
        nrm = 1.0 / 55.0
        x = x + A * u * nrm
        y = y + A * v * nrm
        y = np.maximum(y, SURF_Y + 3)
        return np.stack([x, y], 1).astype(np.float32)


DROPS = [InkDrop(T_D1, 962, 3400, 1), InkDrop(T_D2, 1040, 2400, 2, depth=300, scale=0.8)]


# field ink inside the head: a noise texture on a quarter-resolution grid
G = 4                                               # design px per cell
GW, GH = 1920 // G, 1080 // G
_gx, _gy = np.meshgrid(np.arange(GW, dtype=np.float32), np.arange(GH, dtype=np.float32))


def _noise(seed):
    r = np.random.default_rng(seed)
    acc = np.zeros((GH, GW), np.float32)
    for sig, w in ((2, 0.25), (5, 0.35), (11, 0.6), (24, 0.8)):
        n = cv2.GaussianBlur(r.standard_normal((GH, GW)).astype(np.float32), (0, 0), sig)
        acc += w * n / (n.std() + 1e-6)
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    return acc


TEX, FLOWX, FLOWY = _noise(5), _noise(6), _noise(7)
_mask = np.zeros((GH, GW), np.uint8)
cv2.fillPoly(_mask, [np.array([(x / G, y / G) for x, y in HEAD_SMOOTH], np.int32)], 255)
HEAD_MASK = cv2.GaussianBlur(_mask.astype(np.float32) / 255.0, (0, 0), 1.2)
HEAD_MASK = HEAD_MASK * (_gy * G < CHIN_Y + 40)               # water fills the head, not the neck
HEAD_MASK = cv2.GaussianBlur(HEAD_MASK, (0, 0), 2.0)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def field_ink(t):
    """Ink inside the head (density, grid). Fills from the crown, stops at the filter, drains per question."""
    if t < T_HEAD or t > T_CLEAR + 1.5:
        return None
    mx = (_gx + 9 * (FLOWX - 0.5) * 2 + 3.0 * t) % GW
    my = (_gy + 9 * (FLOWY - 0.5) * 2 - 1.6 * t) % GH
    tex = cv2.remap(TEX, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    yd = _gy * G
    wob = (tex - 0.5) * 120
    # pour: the front descends from mid-skull (the cloud already there) to the chin
    yf = lerp(HY0 + 0.42 * HH, CHIN_Y + 40, ramp(t, T_HEAD + 0.6, T_FULL + 0.2, bezier(0.4, 0, 0.6, 1)))
    pres = smooth((yf - yd + wob) / 70.0)
    # the filter: clear water rises from the chin up to it
    yc = lerp(CHIN_Y + 60, FIL_Y + 10, ramp(t, T_FIL + 0.9, T_FIL + 3.4, bezier(0.3, 0, 0.5, 1)))
    pres *= 1 - smooth((yd - yc - wob * 0.4) / 50.0)
    # each question drains a quarter of what is held above the filter
    steps = sum(ramp(t, tq + 0.1, tq + 1.1, bezier(0.4, 0, 0.3, 1)) for tq in T_Q) / 4.0
    ytop = lerp(HY0 - 20, FIL_Y + 30, steps)
    pres *= smooth((yd - ytop + wob * 0.6) / 60.0)
    piled = 1 + 0.6 * np.exp(-np.clip(FIL_Y - yd, 0, None) / 45.0) * (t > T_FIL + 0.9) * (yd < FIL_Y + 6)
    dens = pres * (0.35 + 0.95 * tex) * piled
    fade_in = ramp(t, T_HEAD, T_HEAD + 1.6)
    fade_out = 1 - ramp(t, T_OPEN - 1.0, T_OPEN + 0.6)
    return dens * HEAD_MASK * 2.4 * fade_in * fade_out


def particle_ink(t):
    """Ink from the drops (density, grid)."""
    acc = None
    for d in DROPS:
        age = t - d.t0
        P = d.pos(age)
        if P is None:
            continue
        pts = P / G
        h, _, _ = np.histogram2d(pts[:, 1], pts[:, 0], bins=(GH, GW), range=((0, GH), (0, GW)))
        sig = 0.7 + min(3.2, 0.22 * age)
        blob = cv2.GaussianBlur(h.astype(np.float32), (0, 0), sig) * (sig / 0.7) ** 1.6 * 0.55
        acc = blob if acc is None else acc + blob
    if acc is None:
        return None
    return acc * (1 - ramp(t, T_HEAD + 0.2, T_HEAD + 2.0))


def ink_layer(canvas, t, p):
    a = None
    pi = particle_ink(t)
    fi = field_ink(t)
    for d in (pi, fi):
        if d is not None:
            a = d if a is None else a + d
    if a is None:
        return
    a = 1 - np.exp(-a * 0.55)
    z, cx, cy = camera(t)
    M = np.float32([[z, 0, (960 - cx * z) / G], [0, z, (540 - cy * z) / G]])
    a = cv2.warpAffine(a.astype(np.float32), M, (GW, GH), flags=cv2.INTER_LINEAR, borderValue=0)
    a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * 0.93
    canvas *= (1 - a)
    canvas += a * INK_RGB


# ------------------------------------------------------------------ vector layers
def background(c, t, p):
    c.drawColor(C(PAPER))
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 470, 1100, [(0, "#FBFAF6", 0.9), (1, PAPER, 0.0)])))


def trails(c, t):
    """Filaments: each strand is a particle's short history (closed form, no state)."""
    k = 1 - ramp(t, T_HEAD + 0.2, T_HEAD + 1.8)
    if k <= 0:
        return
    for d in DROPS:
        age = t - d.t0
        if age < 0.05:
            continue
        hist = [d.pos(max(0.01, age - 0.035 * j)) for j in range(0, 10)]
        H_ = np.stack(hist, 0)                       # (12, n, 2)
        for grp, (step, w_, al) in enumerate(((7, 1.0, 0.16), (11, 1.8, 0.10), (17, 3.0, 0.06))):
            pth = skia.Path()
            for i in range(grp, d.n, step):
                seg = H_[:, i]
                pth.moveTo(float(seg[0, 0]), float(seg[0, 1]))
                for q in seg[1:]:
                    pth.lineTo(float(q[0]), float(q[1]))
            c.drawPath(pth, paint(INK, al * k * min(1, age / 0.6) * (0.35 + 0.65 * math.exp(-age / 5.0)), stroke=w_))


def drop(c, x, y_hit, t, t_hit, dur=1.6):
    """A falling drop in slow motion, then the ripples."""
    k = ramp(t, t_hit - dur, t_hit, bezier(0.55, 0, 0.9, 0.6))
    if t < t_hit:
        y = lerp(-60, y_hit - 18, k)
        st = 1.0 + 0.9 * k
        pth = skia.Path()
        r = 13
        pth.moveTo(x, y - r * 2.4 * st)
        pth.cubicTo(x + r * 0.5, y - r * 1.2 * st, x + r, y - r * 0.2, x + r, y + r * 0.3)
        pth.cubicTo(x + r, y + r * 1.1, x - r, y + r * 1.1, x - r, y + r * 0.3)
        pth.cubicTo(x - r, y - r * 0.2, x - r * 0.5, y - r * 1.2 * st, x, y - r * 2.4 * st)
        c.drawPath(pth, paint(INK, 0.10, blur=6 * k))           # motion smear
        c.drawPath(pth, paint(INK, 0.96))
    for j in range(3):
        u = (t - t_hit - 0.12 * j) / 2.4
        if 0 < u < 1:
            rx = 40 + 520 * (1 - (1 - u) ** 2.2)
            c.drawOval(skia.Rect.MakeXYWH(x - rx, y_hit - rx * 0.085, 2 * rx, rx * 0.17),
                       paint(SOFT, 0.45 * (1 - u) ** 1.5, stroke=1.6 - 0.4 * j))


def surface(c, t):
    a = 0.55 * ramp(t, 0.1, 1.0) * (1 - ramp(t, T_HEAD - 0.4, T_HEAD + 0.6))
    if a <= 0:
        return
    pts = []
    for i in range(121):
        x = 96 + (1824 - 96) * i / 120
        wob = 0.0
        for th in (T_D1, T_D2):
            d = abs(x - (962 if th == T_D1 else 1040))
            age = t - th
            if age > 0:
                wob += 5 * math.sin(d / 26 - age * 9) * math.exp(-age * 1.1) * math.exp(-d / 500)
        pts.append((x, SURF_Y + wob))
    c.drawPath(path(pts), paint(GREY, a, stroke=1.4))


def voices(c, t):
    """Thin sound rings around the head: they go out one by one; later they return, wider."""
    n = 14
    cx, cy = SKULL
    gone_t = [lerp(ph("l4", 1).at, ph("l4", 2).at + 0.2, i / (n - 1)) for i in range(n)]
    back_t = [T_OPEN + 0.18 * i for i in range(n)]
    widen = ramp(t, T_WIDE - 0.1, L["l7"].speechEnd + 0.8, CAMERA)
    for i in range(n):
        a_in = ramp(t, L["l4"].at - 0.3 + 0.05 * i, L["l4"].at + 0.6 + 0.05 * i)
        a_out = ramp(t, gone_t[n - 1 - i], gone_t[n - 1 - i] + 0.35)
        a_back = ramp(t, back_t[i], back_t[i] + 0.8) * (1 - ramp(t, T_ICON - 0.2, T_ICON + 0.4))
        a = max(a_in * (1 - a_out), a_back)
        if a <= 0.01:
            continue
        R = (360 + 14 * i) * (1 + 1.35 * widen * (0.3 + 0.7 * i / n))
        nn, ph_ = 16 + 3 * (i % 5), i * 1.7
        amp = 3.5 + (i % 3) * 1.5
        pts = []
        for j in range(181):
            th = 2 * math.pi * j / 180
            r = R + amp * math.sin(nn * th + ph_ + t * (1.2 + 0.1 * i))
            pts.append((cx + r * math.cos(th), cy + r * math.sin(th) * 0.92))
        col = INDIGO if (i == 6 and t > T_OPEN) else GREY
        c.drawPath(path(pts, True), paint(col, 0.55 * a, stroke=1.3))
    # the one voice that remains
    k1 = ramp(t, ph("l4", 2).at + 0.1, ph("l4", 2).at + 0.9) * (1 - ramp(t, T_FIL - 0.4, T_FIL + 0.6))
    if k1 > 0:
        pts = []
        for j in range(241):
            th = 2 * math.pi * j / 240
            r = 372 + 10 * math.sin(7 * th + t * 2.0) + 4 * math.sin(23 * th - t * 3)
            pts.append((cx + r * math.cos(th), cy + r * math.sin(th) * 0.92))
        c.drawPath(path(pts, True), paint(INK, 0.9 * k1, stroke=7))


def head(c, t):
    k = ramp(t, T_HEAD, T_HEAD + 1.6, bezier(0.4, 0, 0.3, 1))
    a = 1 - ramp(t, T_ICON - 0.3, T_ICON + 0.3) + ramp(t, T_CLEAR - 0.3, T_CLEAR + 0.6)
    a = clamp(a)
    if k <= 0 or a <= 0:
        return
    col = INK
    c.drawPath(partial(HEAD_PATH, k), paint(col, 0.10 * a, stroke=9, blur=5))
    c.drawPath(partial(HEAD_PATH, k), paint(col, 0.92 * a, stroke=3.2))
    # clear water inside the head after the filter (a faint indigo wash)
    kw = ramp(t, T_FIL + 1.2, T_FIL + 3.4) * (1 - ramp(t, T_ICON - 0.3, T_ICON + 0.3)) + \
        0.6 * ramp(t, T_CLEAR, T_CLEAR + 1.5)
    if kw > 0:
        c.save()
        c.clipPath(path(HEAD_SMOOTH, True), skia.ClipOp.kIntersect, True)
        top = lerp(FIL_Y, HY0 - 20, ramp(t, T_OPEN - 0.6, T_OPEN + 1.2))
        c.drawRect(skia.Rect.MakeXYWH(HX0 - 40, top, HW + 80, CHIN_Y - HY0 + 80),
                   paint(shader=lin((0, FIL_Y), (0, CHIN_Y + 60), [(0, INDIGO, 0.10 * kw), (1, INDIGO, 0.03 * kw)])))
        c.restore()


def filter_mesh(c, t):
    k = ramp(t, T_FIL, T_FIL + 1.1, ENTER)
    a = k * (1 - ramp(t, T_OPEN - 0.6, T_OPEN + 0.4))
    if a <= 0:
        return
    x0, x1 = HX0 + 0.06 * HW, HX0 + 0.86 * HW
    off = lerp(900, 0, k)
    c.save()
    c.clipPath(path(HEAD_SMOOTH, True), skia.ClipOp.kIntersect, True)
    y = FIL_Y
    for j in range(3):
        c.drawLine(x0 + off, y - 8 + 8 * j, x1 + off, y - 8 + 8 * j, paint(INDIGO, 0.85 * a, stroke=1.4))
    for i in range(int((x1 - x0) / 14)):
        xx = x0 + off + 14 * i
        c.drawLine(xx, y - 12, xx + 6, y + 12, paint(INDIGO, 0.6 * a, stroke=1.1))
    c.restore()
    # the name of the filter
    kq = ramp(t, ph("l5", 2).at, ph("l5", 2).at + 0.6)
    up = ramp(t, T_Q[0] - 0.6, T_Q[0] + 0.1, CAMERA)
    if kq > 0:
        ly = lerp(FIL_Y, 300, up)
        lx = lerp(HX0 + HW + 120, 1500, up)
        text(c, "السّؤال", lx, ly, lerp(76, 84, up), "amiri-b", INDIGO, kq * a, ax=0.5 if up > 0.5 else 0.0)
        if up < 1:
            c.drawLine(HX0 + 0.86 * HW + 10, FIL_Y, lx - 16, FIL_Y, paint(INDIGO, 0.6 * kq * (1 - up), stroke=1.2))


def questions(c, t):
    a = 1 - ramp(t, T_OPEN - 0.5, T_OPEN + 0.3)
    if t < T_Q[0] - 0.2 or a <= 0:
        return
    qs = ["من قال؟", "ولماذا الآن؟", "وأين الدّليل؟", "ومن المستفيد؟"]
    for i, q in enumerate(qs):
        y = 430 + 120 * i
        words(c, q, 1500, y, t, T_Q[i], 68, "amiri-b", INK, a=a, stagger=0.22, fade=0.45, rise=10)
        kk = ramp(t, T_Q[i] + 0.25, T_Q[i] + 0.9)
        if kk > 0:
            c.drawLine(1500 - 170 * kk, y + 50, 1500 + 170 * kk, y + 50, paint(INDIGO, 0.35 * a, stroke=1.2))


def icons_scene(c, t):
    a = ramp(t, T_ICON, T_ICON + 0.6) * (1 - ramp(t, T_CLEAR - 0.6, T_CLEAR))
    if a <= 0:
        return
    items = [("chat", "حاور أهلك ومعلّميك", 1440, ph("l8", 0).at),
             ("book", "مصادر تعرفها", 960, ph("l8", 1).at),
             ("flag", "أبلغ عن المحتوى المتطرّف", 480, ph("l8", 2).at)]
    for ic, lab, x, t0 in items:
        k = ramp(t, t0 - 0.1, t0 + 1.3, bezier(0.4, 0, 0.3, 1))
        if k <= 0:
            continue
        glow(c, x, 430, 170, "#ffffff", 0.5 * a)
        draw_icon(c, ic, x, 430, 170, INK, k, 4.6, a)
        c.save()
        c.translate(4, 5)
        draw_icon(c, ic, x, 430, 170, INK, k, 9, 0.08 * a)        # wet-ink bleed
        c.restore()
        text(c, lab, x, 600, 44, "amiri-b", INK, a * ramp(t, t0 + 0.4, t0 + 1.0), rise=8 * (1 - ramp(t, t0 + 0.4, t0 + 1.0)))
    kr = ramp(t, ph("l8", 2).at + 0.6, ph("l8", 2).at + 1.3) * a
    if kr > 0:
        msg = disp(f.script["report"])
        w_ = text_size(msg, "plex-m", 32)[0]
        rrect(c, 960 - w_ / 2 - 36, 790 - 34, w_ + 72, 68, 34, paint(INDIGO, 0.75 * kr, stroke=1.6))
        text(c, msg, 960, 792, 32, "plex-m", "#1d1c1a", kr)


def last_drop(c, t):
    """The end: a single clean drop lands in clear water and leaves no stain."""
    th = T_LAST + 0.5
    if t < th - 1.4 or t > END + 0.2:
        return
    a = 1.0
    k = ramp(t, th - 1.4, th, bezier(0.55, 0, 0.9, 0.6))
    cx = SKULL[0]
    y_s = HY0 + 0.12 * HH
    if t < th:
        y = lerp(HY0 - 260, y_s - 10, k)
        c.drawCircle(cx, y, 9, paint("#8fa0d8", 0.85 * a))
    u = (t - th) / 2.0
    if 0 < u < 1:
        rx = 20 + 220 * (1 - (1 - u) ** 2)
        c.drawOval(skia.Rect.MakeXYWH(cx - rx, y_s - rx * 0.09, 2 * rx, rx * 0.18), paint(INDIGO, 0.35 * (1 - u), stroke=1.4))


def fg(c, t, p):
    z, cx, cy = camera(t)
    with cam(c, z, cx, cy):
        surface(c, t)
        trails(c, t)
        drop(c, 962, SURF_Y, t, T_D1, 1.6)
        if t > T_D2 - 1.4:
            drop(c, 1040, SURF_Y, t, T_D2, 1.2)
        voices(c, t)
        head(c, t)
        filter_mesh(c, t)
        last_drop(c, t)
        # the voices of the ink, half drowned in it
        for s_, x, y, t0, dur in (("مظلوم", 880, 600, ph("l2", 1).at + 0.1, 3.4), ("هم السّبب", 1110, 690, ph("l2", 2).at, 3.0),
                                  ("لا تسأل", 860, 520, ph("l3", 1).at + 0.1, 3.6), ("لا تسمع لغيرنا", 1120, 600, ph("l3", 2).at, 3.0)):
            kk = ramp(t, t0, t0 + 0.8) * (1 - ramp(t, t0 + dur, t0 + dur + 1.0))
            if kk > 0:
                text(c, s_, x, y, 58, "amiri-b", INK, 0.62 * kk, blur=5 * (1 - kk))
    # type that does not move with the camera
    words(c, "لا يبدأ الظّلام بليل كامل…\nبل بقطرة.", 960, 175, t, L["l1"].at, 72, "amiri-b", INK,
          a=1 - ramp(t, L["l1"].speechEnd + 0.8, L["l1"].speechEnd + 1.5), stagger=0.33, fade=0.6, line_gap=1.45)
    questions(c, t)
    icons_scene(c, t)
    if t > T_LAST - 0.2:
        words(c, "عقل يسأل…\nلا يغرق.", 960, 905, t, L["l10"].at, 84, "amiri-b", INK, stagger=0.45, fade=0.7, line_gap=1.25)


f.sk(background, 0, END + 0.05, z=0, opaque=True)
f.draw(ink_layer, 0, END + 0.05, z=5)
f.sk(fg, 0, END + 0.05, z=10)

# ------------------------------------------------------------------ storyboard frames
f.scene(1.2, "القطرة", "فراغ أبيض وخط ماء رفيع، وقطرة حبر تسقط بتباطؤ")
f.scene(L["l1"].speechEnd - 0.3, "لا يبدأ الظلام بليل كامل", "الحبر يتفتح تحت السطح، والجملة الأولى فوق")
f.scene(ph("l2", 2).at + 0.8, "مظلوم… هم السبب", "كلمات باهتة تطفو بين خيوط الحبر")
f.scene(ph("l3", 2).at + 0.8, "القطرة الثانية", "قطرة ثانية: «لا تسأل… لا تسمع لغيرنا»")
f.scene(ph("l4", 1).at + 0.6, "الرأس والأصوات", "خط رأس جانبي يحيط بالحبر، وحوله موجات أصوات رفيعة تنطفئ")
f.scene(T_FULL + 0.6, "صوت واحد", "امتلأ الرأس حبرًا ولم يبق إلا صوت واحد سميك، ثم صمت")
f.scene(ph("l5", 2).at + 0.5, "المصفاة", "مصفاة نيلية تنزلق في الرأس، والماء تحتها يصفو: «السؤال»")
f.scene(T_Q[3] + 1.2, "الأسئلة الأربعة", "كل سؤال يصفّي ربع الحبر فوق المصفاة")
f.scene(ph("l7", 1).at + 1.0, "أصوات كثيرة", "الأصوات تعود حول الرأس الصافي، وبينها لون نيلي")
f.scene(L["l7"].speechEnd + 0.3, "أوسع من صوت واحد", "الدوائر تتسع والكاميرا تبتعد")
f.scene(L["l8"].speechEnd - 0.3, "حاور، تحقّق، أبلغ", "ثلاث أيقونات بخط الحبر وشريط البلاغ الرسمي")
f.scene(L["l9"].speechEnd - 0.4, "رأس صافٍ", "الرأس صافٍ تمامًا")
f.scene(L["l10"].speechEnd + 0.6, "عقل يسأل… لا يغرق", "قطرة نظيفة لا تترك أثرًا، والجملة الأخيرة")

# ------------------------------------------------------------------ sound (no music)
f.amb(0.0, T_D1 + 0.2, "room_tone", db=-46, fade=(0.5, 0.2))
f.sfx(T_D1 - 0.02, "drip", db=-9)
f.sfx(T_D1, "impact_soft", db=-22)
f.amb(T_D1 + 0.1, T_HEAD + 1.0, "water_room", db=-34, fade=(1.2, 1.2))
f.sfx(L["l2"].at - 0.4, "breath_out", db=-34)
f.sfx(T_D2 - 0.02, "drip:2", db=-11)
f.sfx(T_D2, "impact_soft:2", db=-25)
for i in range(4):
    f.sfx(lerp(ph("l4", 1).at, ph("l4", 2).at, i / 3), f"glass_tap:{20 + i}", db=-34 - 2 * i)
f.amb(ph("l4", 2).at, T_FULL + 0.15, "fridge_hum", db=-27, fade=(1.0, 0.15))
f.silence(T_FULL + 0.25, L["l5"].at - 0.15)
f.sfx(T_FIL, "whoosh:3", db=-34)
f.amb(L["l5"].at, T_OPEN, "room_tone", db=-44, fade=(1.0, 0.8))
f.sfx(ph("l5", 2).at, "glass_tap", db=-14)
for i, tq in enumerate(T_Q):
    f.sfx(tq + 0.05, f"glass_tap:{2 + i}", db=-21)
f.amb(T_OPEN, T_ICON + 0.6, "wind_soft", db=-40, fade=(1.2, 1.0))
f.sfx(T_WIDE - 0.3, "reverse_swell", db=-30)
for i in range(3):
    f.sfx(ph("l8", i).at, f"tap:{30 + i}", db=-27)
f.amb(T_ICON, T_LAST, "water_room:3", db=-43, fade=(1.0, 1.0))
f.sfx(L["l9"].speechEnd + 0.25, "breath_out:2", db=-31)
f.sfx(T_LAST + 0.5, "drip:9", db=-19)
f.amb(T_LAST, f.dur, "room_tone", db=-46, fade=(1.0, 1.0))

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(T_D1 - 1.4, "rise:80", db=-24)                                 # into the first drop
f.sfx(T_D1, "hit:70", db=-14)
f.sfx(ph("l2", 1).at - 0.05, "pop:82", db=-22)                       # «أنت مظلوم»
f.sfx(T_D2, "hit:71", db=-16)                                        # the second drop
f.sfx(T_HEAD - 0.4, "swoosh:83", db=-22)                             # the water becomes a head
f.sfx(ph("l4", 2).at - 0.1, "pop:84", db=-21)                        # «حتّى لا يبقى فيه إلّا صوت واحد»
f.sfx(T_FULL + 0.03, "hit:72", db=-13)                               # ink fills the head, then silence
f.sfx(T_FIL - 0.1, "swipe:85", db=-20)                               # the filter slides in
f.sfx(ph("l5", 2).at - 0.15, "hit:73", db=-15)                       # «السّؤال»
for i, tq in enumerate(T_Q):
    f.sfx(tq + 0.03, f"pop:{86 + i}", db=-20)                        # the four questions
f.sfx(T_OPEN - 0.4, "swoosh:90", db=-22)                             # many voices return
f.sfx(T_WIDE - 0.08, "hit:74", db=-15)                               # «ووطنك… أوسع»
for i in range(3):
    f.sfx(ph("l8", i).at - 0.03, f"pop:{91 + i}", db=-21)            # the three icons
f.sfx(T_CLEAR - 0.25, "swoosh:94", db=-23)                            # the clear head
f.sfx(L["l10"].at - 0.15, "hit:75", db=-14)                          # «عقل يسأل»
f.sfx(ph("l10", 1).at - 0.15, "boom:76", db=-12)                     # «لا يغرق»

f.finish()
