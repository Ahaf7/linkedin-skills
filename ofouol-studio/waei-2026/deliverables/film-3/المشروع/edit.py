"""Film 3 (internal name; never shown on screen). Track 3: security and intellectual awareness.

Night network map: a city made of light points. One amber point is sent; it becomes three, nine, a
whole city. Then one point decides not to forward: it turns white-green, the line to it breaks, and
the dark flows back through everything that came after it. Three line-drawn signs, then a finger that
stops over the send button and does not press. All drawn in code (Skia): no images, no music.

    python3 edit.py --half --stills 4,12,20   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 20.7
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

NAVY, NAVY2, STREET, DIM = "#050913", "#0B1428", "#1A2A4C", "#33456C"
AMBER, HOT, GREEN, FG, MUT = "#F2A33A", "#FFE2B0", "#C2F5D9", "#EEF1F6", "#8D99B2"

f = Film("film-3", palette=dict(bg=NAVY, accent=AMBER, card_bg="#060B17", end_bg="#05080F"),
         watermark="white", hold=1.6, post=Post(grain=0.022, vignette=0.36))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end
REPORT = "للإبلاغ: تطبيق «كلنا أمن»"

T_PRESS = ph("l3", 0).at + 0.05          # «ضغطة منك»
T_THREE = ph("l3", 1).at + 0.12          # «ثلاثة بعدك»
T_ALL = ph("l3", 2).end + 1.0            # the whole city is lit
T_CUT = L["l4"].at - 0.42                # the storm stops dead
T_DIVE = L["l4"].speechEnd + 0.15        # camera dives to the one point
T_PULSE = ph("l5", 0).at + 0.1           # a new message travels to it...
T_GREEN = T_PULSE + 0.95                 # ...and it decides
T_BREAK = T_GREEN + 0.9                  # the line to it breaks
T_DARK = ph("l5", 1).at + 0.2            # the dark flows back through what came after it
T_SIGNS = L["l5"].speechEnd + 0.4        # the three signs
T_FINAL = L["l8"].speechEnd + 0.2        # the finger
O_XY = (930.0, 515.0)

# ------------------------------------------------------------------ the city (fixed seed)
rng = np.random.default_rng(31)


def river_y(x):
    return 790 + 80 * math.sin(x / 330 + 0.6) + 34 * math.sin(x / 140 + 1.3)


def make_nodes():
    pts, grid, cell = [], {}, 24
    for _ in range(70000):
        x, y = rng.uniform(26, 1894), rng.uniform(26, 1054)
        d = math.hypot((x - O_XY[0]) / 1000, (y - O_XY[1]) / 580)
        if d > 1.05 or rng.random() > clamp((1.08 - d) / 0.4):
            continue
        if abs(y - river_y(x)) < 40:
            continue
        r = 25 + 24 * d
        gx, gy, k = int(x // cell), int(y // cell), int(r // cell) + 1
        ok = all((px - x) ** 2 + (py - y) ** 2 >= r * r
                 for i in range(gx - k, gx + k + 1) for j in range(gy - k, gy + k + 1)
                 for px, py in grid.get((i, j), ()))
        if ok:
            pts.append((x, y))
            grid.setdefault((gx, gy), []).append((x, y))
    return np.array(pts, float)


P = make_nodes()
N = len(P)
DX = P[:, None, :] - P[None, :, :]
D = np.hypot(DX[..., 0], DX[..., 1])
NEAR = np.argsort(D, axis=1)
side = np.array([np.sign(y - river_y(x)) for x, y in P])
DO = np.hypot(P[:, 0] - O_XY[0], P[:, 1] - O_XY[1])
o = int(np.argmin(DO))

# streets: a 3-nearest graph (no street through the river except three bridges)
streets = set()
for i in range(N):
    for j in NEAR[i, 1:4]:
        if side[i] != side[j]:
            continue
        streets.add((min(i, int(j)), max(i, int(j))))
for bx in (430, 980, 1500):
    near = [i for i in np.argsort(np.abs(P[:, 0] - bx)) if abs(P[i, 1] - river_y(P[i, 0])) < 110][:12]
    a = [i for i in near if side[i] < 0]
    b = [i for i in near if side[i] > 0]
    if a and b:
        streets.add((min(a[0], b[0]), max(a[0], b[0])))
streets = sorted(streets, key=lambda e: max(DO[e[0]], DO[e[1]]))
ST_D = np.array([max(DO[a], DO[b]) for a, b in streets])
NODE_ORDER = np.argsort(DO)
NODE_D = DO[NODE_ORDER]

# the forwarding tree: each one forwards to (up to) three near people who have not seen it yet
parent = -np.ones(N, int)
depth = -np.ones(N, int)
depth[o] = 0
queue, qi = [o], 0
# the first three: clearly apart
def _ang(j):
    return math.atan2(P[j][1] - P[o][1], P[j][0] - P[o][0])


cand = [int(j) for j in NEAR[o, 1:60] if 80 < D[o, j] < 240]
for sep in (1.8, 1.4, 1.0, 0.5):
    first = [cand[0]]
    for j in cand[1:]:
        if all(abs((_ang(j) - _ang(k) + math.pi) % (2 * math.pi) - math.pi) > sep for k in first):
            first.append(j)
        if len(first) == 3:
            break
    if len(first) == 3:
        break
for j in first:
    parent[j], depth[j] = o, 1
queue += first
qi = 1
while True:
    while qi < len(queue):
        u = queue[qi]
        qi += 1
        if depth[u] == 0:
            continue
        cs = [int(v) for v in NEAR[u, 1:14] if depth[v] < 0 and D[u, v] < 175 and side[v] == side[u]]
        cs.sort(key=lambda v: D[u, v] * rng.uniform(0.75, 1.35))
        for v in cs[:3]:
            parent[v], depth[v] = u, depth[u] + 1
            queue.append(v)
    left = np.where(depth < 0)[0]
    if not len(left):
        break
    seen = np.where(depth >= 0)[0]
    sub = D[np.ix_(left, seen)]
    a, b = np.unravel_index(np.argmin(sub), sub.shape)
    v, u = int(left[a]), int(seen[b])
    parent[v], depth[v] = u, depth[u] + 1
    queue.append(v)

# lighting times: faster and faster (the delay shrinks with every generation)
TL = np.zeros(N)
TL[o] = T_PRESS
for v in queue[1:]:
    d = depth[v]
    TL[v] = T_THREE if d == 1 else TL[parent[v]] + max(0.09, 0.8 * 0.83 ** (d - 2)) * rng.uniform(0.85, 1.2)
late = depth >= 2
mx = TL[late].max()
TL[late] = T_THREE + (TL[late] - T_THREE) * (T_ALL - T_THREE) / (mx - T_THREE)
TR = np.where(depth == 1, 0.55, np.clip(0.55 * (TL - TL[np.maximum(parent, 0)]), 0.08, 0.45))
TR[o] = 0

# the one who stops: a depth-1 node whose branch is a third or less of the city
kids = {i: [] for i in range(N)}
for v in range(N):
    if parent[v] >= 0:
        kids[int(parent[v])].append(v)


def subtree(r):
    out, st = [], [r]
    while st:
        u = st.pop()
        out.append(u)
        st += kids[u]
    return out


branches = sorted(((len(subtree(j)), j) for j in first), reverse=True)
SZ, STOP = next(((n, j) for n, j in branches if n <= 0.4 * N), branches[-1])
SUB = [v for v in subtree(STOP) if v != STOP]
TD = np.full(N, np.inf)
dmax = max(depth[v] for v in SUB) - depth[STOP]
for v in SUB:
    TD[v] = T_DARK + (depth[v] - depth[STOP] - 1) / max(1, dmax - 1) * (L["l5"].speechEnd - 0.3 - T_DARK) + rng.uniform(0, 0.08)
SUB_C = P[SUB].mean(axis=0)
print(f"  city: {N} people, {len(streets)} streets, {int(depth.max())} generations, "
      f"stop branch {SZ} ({SZ / N:.0%}), all lit {TL.max():.2f}s")

# frontier-following camera for the spread (precomputed, smoothed)
_TS = np.arange(T_PRESS, T_ALL + 1.0, 1 / 60)
_R = np.array([np.percentile(DO[TL <= t], 92) if (TL <= t).sum() > 3 else 40 for t in _TS])
_R = np.convolve(np.pad(_R, (30, 30), mode="edge"), np.ones(61) / 61, mode="valid")
_Z = np.minimum.accumulate(np.clip(540 / (_R + 200), 1.0, 2.7))


def camera(t):
    """(zoom, cx, cy) in world units."""
    ox, oy = O_XY
    if t < T_PRESS:
        return lerp(3.1, 2.7, clamp(t / T_PRESS)), ox, oy
    if t < T_ALL + 1.0:
        z = float(np.interp(t, _TS, _Z))
        k = (2.7 - z) / 1.7
        return z, lerp(ox, 960, k), lerp(oy, 540, k)
    if t < T_DIVE:
        return 1.0 + 0.04 * ramp(t, T_ALL + 1, T_DIVE, bezier(0.4, 0, 0.6, 1)), 960, 540
    sx, sy = P[STOP]
    mx_, my_ = (sx + SUB_C[0]) / 2, (sy + SUB_C[1]) / 2
    if t < T_DARK:
        k = ramp(t, T_DIVE, T_PULSE + 0.6, CAMERA)
        z = lerp(1.04, 2.35, k) + 0.12 * ramp(t, T_PULSE + 0.6, T_DARK)
        return z, lerp(960, sx, k), lerp(540, sy, k)
    if t < T_SIGNS:
        k = ramp(t, T_DARK - 0.1, L["l5"].speechEnd, CAMERA)
        return lerp(2.47, 1.18, k), lerp(sx, mx_, k), lerp(sy, my_, k)
    k = ramp(t, T_SIGNS, T_SIGNS + 1.8, CAMERA)
    return lerp(1.18, 1.0, k) + 0.05 * ramp(t, T_SIGNS + 1.8, END), lerp(mx_, 960, k), lerp(my_, 540, k)


def to_screen(x, y, t):
    z, cx, cy = camera(t)
    return (x - cx) * z + 960, (y - cy) * z + 540


def light(t):
    """Global level of the city lights."""
    return 1 - 0.68 * ramp(t, T_SIGNS, T_SIGNS + 1.4) - 0.2 * ramp(t, T_FINAL, T_FINAL + 1.2)


# ------------------------------------------------------------------ sprites
def _sprite(col, hard=0.22):
    s = skia.Surface(96, 96)
    with s as c:
        c.clear(skia.ColorTRANSPARENT)
        c.drawCircle(48, 48, 48, paint(shader=rad(48, 48, 48, [(0, col, 1), (hard, col, 0.42), (0.55, col, 0.12), (1, col, 0)])))
    return s.makeImageSnapshot()


SP_AMB, SP_HOT, SP_GRN = _sprite(AMBER), _sprite(HOT, 0.3), _sprite(GREEN, 0.26)
_SAM = skia.SamplingOptions(skia.FilterMode.kLinear)


def spr(c, img, x, y, r, a):
    if a <= 0.004 or r <= 0.3:
        return
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(min(1.0, a))
    p.setBlendMode(skia.BlendMode.kPlus)
    c.drawImageRect(img, skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), _SAM, p)


# ------------------------------------------------------------------ the world (drawn inside the camera)
def reveal_r(t):
    if t < 8:
        return 60 + 420 * ENTER(t / 8)
    i = np.searchsorted(_TS, t)
    front = _R[min(i, len(_R) - 1)] if t >= T_PRESS else 0
    return max(480 + 30 * (t - 8), front + 320) if t < T_ALL + 1 else 3000


def river(c, t, rv):
    xs = np.linspace(-60, 1980, 120)
    top = [(x, river_y(x) - 30) for x in xs]
    bot = [(x, river_y(x) + 30) for x in xs[::-1]]
    a = clamp((rv - 300) / 500)
    if a <= 0:
        return
    c.drawPath(path(top + bot, True), paint("#02050B", 0.9 * a))
    c.drawPath(path(top), paint(STREET, 0.7 * a, stroke=1.4))
    c.drawPath(path(bot[::-1]), paint(STREET, 0.7 * a, stroke=1.4))


def streets_layer(c, t, rv, lv):
    n0 = int(np.searchsorted(ST_D, rv - 140))
    n1 = int(np.searchsorted(ST_D, rv))
    for lo, hi, a in ((0, n0, 0.85), (n0, n1, 0.4)):
        if hi <= lo:
            continue
        pth = skia.Path()
        for a_, b_ in streets[lo:hi]:
            pth.moveTo(*P[a_])
            pth.lineTo(*P[b_])
        c.drawPath(pth, paint(STREET, a * (0.55 + 0.45 * lv), stroke=1.15))
    m = int(np.searchsorted(NODE_D, rv))
    if m:
        pts = [skia.Point(*P[i]) for i in NODE_ORDER[:m]]
        c.drawPoints(skia.Canvas.kPoints_PointMode, pts, paint(DIM, 0.9, stroke=3.2))


def lit_amount(t):
    """Per node: 0 (dark) .. 1 (lit), and the ignition flash."""
    age = t - TL
    on = np.clip(age / 0.12, 0, 1)
    flash = np.where(age >= 0, np.exp(-np.maximum(age, 0) / 0.22), 0)
    off = np.clip((t - TD) / 0.4, 0, 1)
    return on * (1 - off), flash * (1 - off)


def network(c, t, lv, z):
    on, flash = lit_amount(t)
    # flicker while the rumour «sounds true»
    fl = ramp(t, L["l4"].at, L["l4"].at + 1.0) * (1 - ramp(t, T_DIVE, T_DIVE + 1))
    phase = np.arange(N) * 2.399
    flick = 1 - fl * 0.28 * (0.5 + 0.5 * np.sin(t * 6.1 + phase) * np.sin(t * 2.3 + phase * 0.7))
    # settled edges in one path, moving ones one by one
    settled = skia.Path()
    edge_a = 0.24 * lv
    for v in queue[1:]:
        u = parent[v]
        t1 = TL[v]
        if t < t1 - TR[v]:
            continue
        x0, y0 = P[u]
        x1, y1 = P[v]
        if v == STOP and t >= T_BREAK:
            continue
        if t >= TD[v] - 0.3:                      # the dark flows along the line, from the source side
            k = clamp((t - (TD[v] - 0.3)) / 0.3)
            if k < 1:
                c.drawLine(lerp(x0, x1, k), lerp(y0, y1, k), x1, y1, paint(AMBER, edge_a * (1 - k), stroke=1.3 / z ** 0.3))
            continue
        if t < t1:
            k = (t - (t1 - TR[v])) / max(1e-3, TR[v])
            hx, hy = lerp(x0, x1, k), lerp(y0, y1, k)
            c.drawLine(x0, y0, hx, hy, paint(AMBER, 0.55 * lv, stroke=1.6 / z ** 0.3))
            spr(c, SP_HOT, hx, hy, 9 / z ** 0.4, 0.8 * lv)
            continue
        settled.moveTo(x0, y0)
        settled.lineTo(x1, y1)
    c.drawPath(settled, paint(AMBER, edge_a, stroke=1.25 / z ** 0.3))
    # the one who stops: the line to it breaks
    if t >= T_BREAK:
        u = parent[STOP]
        x0, y0 = P[u]
        x1, y1 = P[STOP]
        k = ramp(t, T_BREAK, T_BREAK + 0.7, ENTER)
        c.drawLine(x0, y0, lerp(x1, x0, 0.42 * k + 0.08), lerp(y1, y0, 0.42 * k + 0.08), paint(AMBER, edge_a * (1 - 0.3 * k), stroke=1.3 / z ** 0.3))
        spr(c, SP_HOT, lerp(x1, x0, 0.42 * k + 0.08), lerp(y1, y0, 0.42 * k + 0.08), 10 / z ** 0.4, 0.9 * (1 - k))
    # a new message travelling towards it, that stops at the break
    if T_PULSE <= t < T_BREAK + 0.3:
        u = parent[STOP]
        k = ramp(t, T_PULSE, T_GREEN, bezier(0.3, 0, 0.6, 1)) * 0.86
        x, y = lerp(P[u][0], P[STOP][0], k), lerp(P[u][1], P[STOP][1], k)
        spr(c, SP_HOT, x, y, 12 / z ** 0.4, 0.95 * (1 - ramp(t, T_GREEN, T_BREAK + 0.3)))
    # the lights
    core = paint(AMBER, 1.0)
    for i in np.nonzero(on > 0.01)[0]:
        if i == STOP and t >= T_GREEN:
            continue
        b = on[i] * flick[i] * lv
        x, y = P[i]
        fi = flash[i]
        spr(c, SP_AMB, x, y, (15 + 10 * fi) / z ** 0.5, 0.55 * b)
        if fi > 0.02:
            spr(c, SP_HOT, x, y, (9 + 22 * fi) / z ** 0.5, 0.9 * fi * lv)
        core.setColor4f(C(mix_rgb(AMBER, HOT, 0.5 * fi), min(1.0, b * 1.1)))
        c.drawCircle(x, y, 2.6 / z ** 0.35, core)
    # the first point, before anyone presses
    if t < T_PRESS + 0.6:
        x, y = P[o]
        pul = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.7)
        a = ramp(t, 0.25, 1.4) * (1 - on[o])
        spr(c, SP_AMB, x, y, (22 + 6 * pul) / z ** 0.5, (0.45 + 0.25 * pul) * a)
        c.drawCircle(x, y, 3.0 / z ** 0.35, paint(AMBER, a))
    # the one who stops: amber -> white-green
    if t >= T_GREEN:
        x, y = P[STOP]
        k = ramp(t, T_GREEN, T_GREEN + 1.0)
        g = max(lv, 0.8) * (1 - 0.75 * ramp(t, T_FINAL, T_FINAL + 1.2))
        spr(c, SP_AMB, x, y, 16 / z ** 0.5, 0.55 * (1 - k))
        spr(c, SP_GRN, x, y, (16 + 26 * k) / z ** 0.5, (0.35 + 0.4 * k) * g)
        c.drawCircle(x, y, (2.6 + 1.2 * k) / z ** 0.35, paint(mix_rgb(AMBER, GREEN, k), 1.0))
        if t < T_GREEN + 1.6:      # one soft ring: the decision
            r = lerp(6, 46, ramp(t, T_GREEN, T_GREEN + 1.6, ENTER))
            c.drawCircle(x, y, r / z ** 0.5, paint(GREEN, 0.5 * (1 - ramp(t, T_GREEN, T_GREEN + 1.6)), stroke=1.2 / z ** 0.4))


def world(c, t):
    z, cx, cy = camera(t)
    dx, dy, dz = drift(t, 2.5, 0.05, 3)
    lv = light(t)
    rv = reveal_r(t)
    with cam(c, z * (1 + dz), cx + dx / z, cy + dy / z):
        river(c, t, rv)
        streets_layer(c, t, rv, lv)
        network(c, t, lv, z)


# ------------------------------------------------------------------ the three cards (screen space)
def _mosaic():
    """A pixelated (unreadable) photo of a guarded site: a tower, a fence, a building."""
    w, h, cs = 330, 104, 11
    s = skia.Surface(w, h)
    rng_ = np.random.default_rng(5)
    with s as c:
        c.clear(C("#0F1A30"))
        for gx in range(w // cs + 1):
            for gy in range(h // cs + 1):
                x, y = gx * cs + cs / 2, gy * cs + cs / 2
                v = 0.15 + 0.25 * (y / h)
                if 60 < x < 92 and y > 10:
                    v += 0.5                                   # tower
                if 200 < x < 300 and y > 48:
                    v += 0.42                                  # building
                if y > 78 and (int(x) // 22) % 2 == 0:
                    v += 0.3                                   # fence posts
                v += rng_.uniform(-0.08, 0.08)
                c.drawRect(skia.Rect.MakeXYWH(gx * cs, gy * cs, cs, cs), paint(mix_rgb("#14213D", "#6A7FA6", clamp(v)), 1))
    return s.makeImageSnapshot()


MOSAIC = _mosaic()


def fwd_icon(c, x, y, a, col=AMBER):
    p = paint(col, a, stroke=2.4)
    for dx in (0, 10):
        c.drawPath(path([(x + dx, y + 12), (x + dx + 2, y + 4), (x + dx + 9, y)]), p)
        c.drawPath(path([(x + dx + 5, y - 5), (x + dx + 10, y), (x + dx + 5, y + 5)]), p)


def bars(c, x0, y, widths, a):
    for i, w_ in enumerate(widths):
        rrect(c, x0 - w_, y + i * 26, w_, 10, 5, paint("#3A4A70", 0.9 * a))


CARDS = [  # (phrase, x, y, kind)
    (ph("l2", 0), 1360, 350, "news"),
    (ph("l2", 1), 560, 470, "photo"),
    (ph("l2", 2), 1310, 700, "warn"),
]
T_GATHER = L["l2"].speechEnd + 0.05


def card(c, t, i, ph_, x, y, kind):
    k_in = ramp(t, ph_.at - 0.1, ph_.at + 0.6)
    te = T_GATHER + 0.16 * i
    k_out = ramp(t, te, te + 0.8, bezier(0.55, 0, 0.85, 0.45))
    if k_in <= 0 or k_out >= 1:
        return
    ox, oy = to_screen(*P[o], t)
    bob = math.sin(t * 1.3 + i * 2.1) * 6
    cx, cy = lerp(x, ox, k_out), lerp(y + bob + 18 * (1 - k_in), oy, k_out)
    sc = lerp(1.0, 0.02, k_out) * lerp(0.94, 1.0, k_in)
    a = k_in * (1 - ramp(k_out, 0.55, 0.9))
    w_, h_ = 400, 196
    c.save()
    c.translate(cx, cy)
    c.rotate(math.sin(t * 0.9 + i) * 1.4)
    c.scale(sc, sc)
    rrect(c, -w_ / 2, -h_ / 2 + 10, w_, h_, 24, paint("#000000", 0.45 * a, blur=16))
    rrect(c, -w_ / 2, -h_ / 2, w_, h_, 22, paint(NAVY2, 0.72 * a))
    rrect(c, -w_ / 2, -h_ / 2, w_, h_, 22, paint("#7488B5", 0.5 * a, stroke=1.4))
    xr = w_ / 2 - 28
    fwd_icon(c, -w_ / 2 + 24, -h_ / 2 + 26, 0.85 * a)
    if kind == "news":
        text(c, "خبر", xr, -h_ / 2 + 38, 34, "cairo", FG, a, ax=1.0)
        bars(c, xr, -18, [330, 300, 220], a)
        text(c, "المصدر: مجهول", xr, h_ / 2 - 30, 24, "cairo-sb", MUT, a, ax=1.0)
    elif kind == "photo":
        text(c, "صورة", xr, -h_ / 2 + 38, 34, "cairo", FG, a, ax=1.0)
        p = skia.Paint(AntiAlias=True)
        p.setAlphaf(a)
        c.drawImageRect(MOSAIC, skia.Rect.MakeXYWH(-165, -34, 330, 104), _SAM, p)
    else:
        text(c, "تحذير عاجل", xr - 58, -h_ / 2 + 38, 34, "cairo", FG, a, ax=1.0)
        tri = path([(xr - 22, -h_ / 2 + 22), (xr, -h_ / 2 + 58), (xr - 44, -h_ / 2 + 58)], True)
        c.drawPath(tri, paint(AMBER, a, stroke=2.6))
        c.drawLine(xr - 22, -h_ / 2 + 34, xr - 22, -h_ / 2 + 46, paint(AMBER, a, stroke=2.6))
        c.drawCircle(xr - 22, -h_ / 2 + 52, 1.6, paint(AMBER, a))
        bars(c, xr, -12, [340, 310, 260, 150], a)
    c.restore()
    if k_out > 0.4:
        spr(c, SP_AMB, cx, cy, 30, 0.7 * ramp(k_out, 0.4, 1.0) * (1 - ramp(t, te + 0.8, te + 1.2)))


# ------------------------------------------------------------------ the three signs (screen space)
SIGN_C = (960, 470)


def p_doc():
    out = [skia.Path(), skia.Path(), skia.Path()]
    out[0].addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-62, -88, 124, 168), 10, 10))
    for i, w_ in enumerate((84, 84, 60, 72)):
        out[1].moveTo(42, -54 + i * 26)
        out[1].lineTo(42 - w_, -54 + i * 26)
    out[2].addCircle(-58, 70, 38)
    out[2].moveTo(-76, 70)
    out[2].lineTo(-63, 84)
    out[2].lineTo(-40, 56)
    return out


def p_photo():
    a, b, s_ = skia.Path(), skia.Path(), skia.Path()
    a.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-104, -72, 208, 144), 10, 10))
    b.moveTo(-70, 56)
    b.lineTo(-56, -40)
    b.lineTo(-42, 56)
    b.moveTo(-62, 0)
    b.lineTo(-49, 0)
    b.moveTo(-6, 56)
    b.lineTo(-6, 2)
    b.lineTo(70, 2)
    b.lineTo(70, 56)
    b.moveTo(-96, 56)
    b.lineTo(96, 56)
    s_.moveTo(-130, -98)
    s_.lineTo(130, 98)
    return [a, b, s_]


def p_shield():
    a, b = skia.Path(), skia.Path()
    a.moveTo(0, -96)
    a.lineTo(76, -68)
    a.quadTo(76, 50, 0, 98)
    a.quadTo(-76, 50, -76, -68)
    a.close()
    b.moveTo(0, -44)
    b.lineTo(0, 18)
    return [a, b]


ICON_PATHS = {"doc": p_doc(), "photo": p_photo(), "shield": p_shield()}


def sign(c, name, x, y, sc, k, a, col=GREEN, w=4.0):
    if a <= 0.004 or k <= 0:
        return
    ps = ICON_PATHS[name]
    c.save()
    c.translate(x, y)
    c.scale(sc, sc)
    n = len(ps)
    for i, p_ in enumerate(ps):
        kk = clamp(k * n - i)
        if kk <= 0:
            continue
        if name == "photo" and i == 2:                 # the strike cuts through the frame
            c.drawPath(partial(p_, kk), paint(NAVY, a, stroke=w * 3.2 / sc))
            c.drawPath(partial(p_, kk), paint(FG, a, stroke=w / sc))
            continue
        c.drawPath(partial(p_, kk), paint(col, a, stroke=w / sc))
    if name == "shield" and k >= 0.99:
        c.drawCircle(0, 44, 5.5, paint(col, a))
    c.restore()


def signs(c, t):
    if t < T_SIGNS + 0.6 or t > T_FINAL + 1.2:
        return
    out = 1 - ramp(t, T_FINAL, T_FINAL + 0.9)
    l6, l7, l8 = L["l6"], L["l7"], L["l8"]
    cx, cy = SIGN_C
    # 1) the official source, checked
    k1 = ramp(t, ph("l6", 0).at + 0.1, ph("l6", 0).at + 1.9, bezier(0.4, 0, 0.3, 1))
    m1 = ramp(t, l7.at - 0.1, l7.at + 0.8, CAMERA)
    g1 = 1 - ramp(t, l8.at - 0.2, l8.at + 0.5)
    x1, s1 = lerp(cx, 1470, m1), lerp(1.25, 0.66, m1)
    sign(c, "doc", x1, cy, s1, k1, out * g1 * lerp(1, 0.55, m1))
    # «a fence that protects everyone»
    kf = ramp(t, ph("l6", 2).at, ph("l6", 2).at + 1.6, bezier(0.4, 0, 0.3, 1))
    if kf > 0:
        ring = skia.Path()
        ring.addCircle(x1, cy, 205 * s1 / 1.25)
        p = paint(GREEN, 0.75 * out * g1 * lerp(1, 0.55, m1), stroke=2.6)
        p.setPathEffect(skia.DashPathEffect.Make([16, 13], t * 6))
        c.drawPath(partial(ring, kf), p)
    # 2) do not publish what touches the country's security
    k2 = ramp(t, ph("l7", 0).at + 0.1, ph("l7", 0).end + 0.2, bezier(0.4, 0, 0.3, 1))
    m2 = ramp(t, l8.at - 0.1, l8.at + 0.8, CAMERA)
    x2, s2 = lerp(cx, 450, m2), lerp(1.3, 0.66, m2)
    sign(c, "photo", x2, cy, s2, k2, out * g1 * lerp(1, 0.55, m2))
    # «do not be an echo»: rings start and die
    if ph("l7", 1).at <= t <= ph("l7", 1).end + 1.2:
        for j in range(3):
            t0 = ph("l7", 1).at + 0.3 + j * 0.42
            if t >= t0:
                kk = ramp(t, t0, t0 + 1.1, ENTER)
                p = paint(AMBER, 0.5 * (1 - kk) * out, stroke=2.0)
                p.setPathEffect(skia.DashPathEffect.Make([10, 14], 0))
                c.drawCircle(x2, cy, lerp(150, 250, kk) * s2 / 1.3, p)
    # 3) report to the competent authorities
    k3 = ramp(t, ph("l8", 0).at + 0.4, ph("l8", 0).at + 1.9, bezier(0.4, 0, 0.3, 1))
    sign(c, "shield", cx, cy - 10, 1.25, k3, out)
    if t >= ph("l8", 0).at + 1.2:
        a = ramp(t, ph("l8", 0).at + 1.2, ph("l8", 0).at + 1.8) * out
        text(c, REPORT, cx, cy + 185, 44, "cairo-sb", FG, a)
    # ... not the group chats
    if t >= ph("l8", 1).at:
        a = ramp(t, ph("l8", 1).at, ph("l8", 1).at + 0.5) * out
        draw_icon(c, "chat", 680, cy - 10, 120, MUT, a=0.85 * a, width=3)
        ks = ramp(t, ph("l8", 1).at + 0.45, ph("l8", 1).at + 0.95)
        if ks > 0:
            c.drawLine(612, cy - 78, lerp(612, 748, ks), lerp(cy - 78, cy + 58, ks), paint(NAVY, a, stroke=10))
            c.drawLine(612, cy - 78, lerp(612, 748, ks), lerp(cy - 78, cy + 58, ks), paint(FG, a, stroke=3))


# ------------------------------------------------------------------ the finger that does not press
BTN = (960, 650)


def finger_path():
    a = skia.Path()
    a.moveTo(-34, 420)
    a.lineTo(-34, 36)
    a.arcTo(skia.Rect.MakeXYWH(-34, 2, 68, 68), 180, 180, False)
    a.lineTo(34, 236)
    a.quadTo(70, 206, 104, 236)
    a.lineTo(104, 420)
    n = skia.Path()
    n.moveTo(-20, 66)
    n.lineTo(-20, 34)
    n.arcTo(skia.Rect.MakeXYWH(-20, 14, 40, 40), 180, 180, False)
    n.lineTo(20, 66)
    n.quadTo(0, 74, -20, 66)
    k = skia.Path()
    k.moveTo(-22, 146)
    k.quadTo(0, 154, 22, 146)
    k.moveTo(-22, 160)
    k.quadTo(0, 166, 18, 160)
    k.moveTo(-24, 262)
    k.quadTo(0, 270, 24, 262)
    return a, n, k


FINGER = finger_path()


def plane(c, x, y, a, col):
    p = path([(x + 26, y - 22), (x - 28, y - 2), (x - 6, y + 4), (x + 26, y - 22), (x + 2, y + 26), (x - 6, y + 4)])
    c.drawPath(p, paint(col, a, stroke=3.0))


def final(c, t):
    if t < T_FINAL:
        return
    a = ramp(t, T_FINAL + 0.4, T_FINAL + 1.4)
    bx, by = BTN
    t9b = ph("l9", 1).at
    cool = ramp(t, t9b + 1.6, t9b + 2.8)
    col = mix_rgb(AMBER, "#7F8DA6", cool)
    # the button wants to be pressed (pulses), until the decision
    if cool < 1:
        per = (t - T_FINAL) % 1.5
        r = lerp(70, 118, ENTER(per / 1.5))
        c.drawCircle(bx, by, r, paint(AMBER, 0.35 * a * (1 - per / 1.5) * (1 - cool), stroke=2))
    c.drawCircle(bx, by, 70, paint(NAVY2, a))
    c.drawCircle(bx, by, 70, paint(col, 0.95 * a, stroke=3))
    plane(c, bx + 2, by, a, col)
    # the finger: comes in, slows, stops above the button (its shadow never meets it)
    kf = ramp(t, T_FINAL + 0.9, ph("l9", 0).end - 0.1, bezier(0.15, 0.6, 0.25, 1))
    if kf <= 0:
        return
    tr = 1.3 * math.sin(t * 9.1) * math.sin(t * 2.3) * ramp(t, ph("l9", 0).end, ph("l9", 0).end + 0.5)
    tx, ty = lerp(1720, bx + 12, kf) + tr, lerp(1300, by - 4, kf) + tr * 0.6
    gap = lerp(80, 34, kf)
    a_, n_, k_ = FINGER
    for layer in ("shadow", "body"):
        c.save()
        if layer == "shadow":
            c.translate(tx + gap * 0.7, ty + gap)
        else:
            c.translate(tx, ty)
        c.rotate(-32)
        c.scale(1.45, 1.45)
        fade = lin((0, 240), (0, 470), [(0, "#000000", 1.0), (1, "#000000", 0.0)])
        c.saveLayer(skia.Rect.MakeXYWH(-90, -40, 260, 520), None)
        if layer == "shadow":
            c.drawPath(a_, paint("#000000", 0.6, blur=14))
        else:
            c.drawPath(a_, paint(NAVY2, 1.0))
            c.drawPath(a_, paint(FG, 0.92, stroke=3.2))
            c.drawPath(n_, paint(FG, 0.7, stroke=2.4))
            c.drawPath(k_, paint(FG, 0.5, stroke=2.2))
        m = skia.Paint(Shader=fade)
        m.setBlendMode(skia.BlendMode.kDstIn)
        c.drawRect(skia.Rect.MakeXYWH(-90, -40, 260, 520), m)
        c.restore()
        c.restore()


# ------------------------------------------------------------------ big lines
def big(c, t):
    l1 = L["l1"]
    if t < l1.end + 1.0:
        a = 1 - ramp(t, l1.end + 0.2, l1.end + 0.9)
        words(c, "لم يكتبها أحد منّا…", 960, 238, t, ph("l1", 0).at, 72, "amiri-b", FG, a, stagger=0.2, fade=0.5)
        words(c, "لكنّنا جميعًا أرسلناها.", 960, 338, t, ph("l1", 1).at, 72, "amiri-b", FG, a, stagger=0.2, fade=0.5)
    l4 = L["l4"]
    if l4.at - 0.6 <= t <= T_DIVE + 0.6:
        k = ramp(t, l4.at - 0.6, l4.at) * (1 - ramp(t, T_DIVE - 0.2, T_DIVE + 0.5))
        c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 520, 820, [(0, "#02040A", 0.82 * k), (0.6, "#02040A", 0.55 * k), (1, "#02040A", 0.0)])))
        a = 1 - ramp(t, T_DIVE - 0.2, T_DIVE + 0.4)
        words(c, "هكذا تبدو الشّائعة حقيقةً؛", 960, 400, t, ph("l4", 0).at, 74, "amiri-b", FG, a, stagger=0.22, fade=0.5)
        words(c, "لا لأنّها صدقت…", 960, 520, t, ph("l4", 1).at, 74, "amiri-b", FG, a, stagger=0.22, fade=0.5)
        words(c, "بل لأنّها تكرّرت.", 960, 640, t, ph("l4", 2).at, 74, "amiri-b", AMBER, a, stagger=0.3, fade=0.55)
    l9 = L["l9"]
    if t >= l9.at - 0.2:
        a = 1 - ramp(t, END - 0.5, END)
        words(c, "الأمن لا يبدأ من الحدود…", 960, 214, t, ph("l9", 0).at, 72, "amiri-b", FG, a, stagger=0.22, fade=0.5)
        words(c, "بل من إصبع قرّر ألّا يرسل.", 960, 318, t, ph("l9", 1).at, 72, "amiri-b", GREEN, a, stagger=0.28, fade=0.55)
    if t >= l9.speechEnd - 0.4:
        text(c, REPORT, 960, 1000, 34, "cairo-sb", MUT, ramp(t, l9.speechEnd - 0.4, l9.speechEnd + 0.4) * (1 - ramp(t, END - 0.5, END)))


def scene(c, t, p):
    c.drawColor(C(NAVY))
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 470, 1150, [(0, "#0D1730", 0.85), (1, NAVY, 0.0)])))
    world(c, t)
    for i, (ph_, x, y, kind) in enumerate(CARDS):
        card(c, t, i, ph_, x, y, kind)
    signs(c, t)
    final(c, t)
    big(c, t)


f.sk(scene, 0, END + 0.05, z=0, opaque=True)
f.no_caption |= set()

# ------------------------------------------------------------------ storyboard frames
f.scene(1.0, "نقطة واحدة", "سماء كحلية وشوارع مدينة باهتة، ونقطة كهرمانية واحدة تنبض")
f.scene(ph("l1", 1).end - 0.2, "لم يكتبها أحد منا", "الجملة الأولى فوق النقطة")
f.scene(ph("l2", 2).at + 1.2, "ثلاث بطاقات", "خبر بلا مصدر، وصورة مموهة لموقع أمني، وتحذير عاجل")
f.scene(T_GATHER + 1.1, "تصير نقطة", "البطاقات تنكمش إلى النقطة الواحدة")
f.scene(T_THREE + 0.4, "ثلاثة بعدك", "الضغطة الأولى تصل إلى ثلاثة")
f.scene(ph("l3", 2).at + 0.9, "ثم مدينة", "انتشار أسي على الشبكة والكاميرا تبتعد")
f.scene(T_ALL + 0.3, "المدينة كلها", "عاصفة الإشعارات في ذروتها قبل القطع التام")
f.scene(ph("l4", 2).end - 0.2, "لأنها تكررت", "المدينة كهرمانية مرتجفة والجملة فوقها")
f.scene(T_GREEN + 1.2, "واحد قرر", "تقريب إلى نقطة واحدة تصير بيضاء مخضرة")
f.scene(T_BREAK + 0.8, "الخط ينقطع", "الخط الذاهب إليها ينقطع")
f.scene(L["l5"].speechEnd - 0.1, "الظلام يعود", "الظلام يعود من عندها إلى كل ما بعدها")
f.scene(ph("l6", 2).end, "سياج", "مصدر رسمي موثق، وسياج يحيط به")
f.scene(ph("l7", 1).at + 1.0, "لا تنشر", "صورة مشطوبة، وأصداء تموت قبل أن تكبر")
f.scene(ph("l8", 1).end, "بلّغ", "درع البلاغ ونص «كلنا أمن»، ومجموعات المحادثة مشطوبة")
f.scene(L["l9"].speechEnd + 0.4, "ألّا يرسل", "إصبع يتوقف فوق زر الإرسال ولا يضغط")

# ------------------------------------------------------------------ sound (no music)
f.amb(0.0, T_CUT, "night_air", db=-38, fade=(1.0, 0.0))
f.amb(0.0, T_CUT, "city_far", db=-42, fade=(2.0, 0.0))
f.sfx(0.55, "send:35", db=-27)                                        # one «send»
for i, (ph_, *_r) in enumerate(CARDS):
    f.sfx(ph_.at, f"tap:{44 + i}", db=-31)                           # light clicks
f.sfx(T_GATHER + 0.5, "whoosh", db=-32)
f.sfx(T_PRESS, "send:36", db=-21)
for j in range(3):
    f.sfx(T_THREE + j * 0.07, f"notif:{45 + j}", db=-27)
gen2 = sorted(TL[depth == 2])
for j, tt in enumerate(gen2[:9]):
    f.sfx(float(tt), f"notif:{50 + j}", db=-30)
f.amb(gen2[0] if gen2 else T_THREE + 0.6, T_CUT, "notif_storm:46", db=-21, fade=(1.6, 0.0))
f.silence(T_CUT, L["l4"].at - 0.05)
f.amb(L["l4"].at - 0.1, T_DIVE + 0.2, "hum:7", db=-38, fade=(0.8, 0.6))   # low hum under the paradox
f.silence(T_DIVE + 0.2, T_PULSE)
f.sfx(T_PULSE, "send:37", db=-33)
f.sfx(T_GREEN + 0.05, "glass_tap:9", db=-30)
f.sfx(T_BREAK, "snip", db=-27)
f.sfx(T_DARK + 0.1, "breath_out", db=-24)                             # one breath
f.sfx(T_DARK + 0.4, "hum_off", db=-33)
f.amb(T_SIGNS - 0.3, T_FINAL + 0.4, "night_air:61", db=-43, fade=(1.5, 1.5))
f.amb(T_SIGNS - 0.3, END, "room_tone", db=-47, fade=(1.5, 1.0))
f.sfx(ph("l6", 0).at + 0.1, "pen_tick", db=-33)
f.sfx(ph("l7", 0).at + 0.1, "pen_tick:51", db=-33)
f.sfx(ph("l7", 0).end, "snip:16", db=-31)
f.sfx(ph("l8", 0).at + 0.4, "low_hit", db=-31)
f.sfx(T_FINAL + 0.4, "tap", db=-33)
f.silence(L["l9"].speechEnd + 0.2, END)

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(ph("l1", 1).at - 0.15, "hit:70", db=-17)                        # «لكنّنا جميعًا أرسلناها»
for i, (ph_, *_r) in enumerate(CARDS):
    f.sfx(ph_.at - 0.35, f"glitch:{90 + i}", db=-22)                 # three unverified cards (ends as each appears)
f.sfx(T_PRESS - 0.04, "hit:71", db=-17)                              # «ضغطة منك»
f.sfx(T_ALL - 1.4, "rise:80", db=-25)                                # the city lights up...
f.sfx(T_ALL, "boom:76", db=-13)                                      # ...all of it, then silence
f.sfx(ph("l4", 2).at - 0.15, "hit:73", db=-16)                       # «بل لأنّها تكرّرت»
f.sfx(T_DIVE - 0.4, "swoosh:83", db=-21)                             # the dive to the one point
f.sfx(T_BREAK, "hit:74", db=-17)                                     # the line to it breaks
f.sfx(ph("l6", 0).at - 0.05, "pop:84", db=-21)                       # «تثبّت من المصدر الرّسميّ»
f.sfx(ph("l6", 2).at - 0.25, "swipe:85", db=-22)                      # the fence
f.sfx(ph("l7", 0).at - 0.05, "pop:86", db=-21)                       # «لا تنشر»
f.sfx(ph("l8", 0).at + 0.35, "hit:75", db=-17)                       # the report shield
f.sfx(T_FINAL, "swipe:87", db=-22)                                   # the finger comes in
f.sfx(ph("l9", 1).at - 0.15, "hit:77", db=-14)                       # «بل من إصبع قرّر ألّا يرسل»

f.finish()
