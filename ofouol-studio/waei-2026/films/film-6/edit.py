"""Film 6 (internal name «الخيط»; never shown on screen). Track 1: intellectual security.

One visual metaphor, pure motion graphics (vector, Skia): a person is a woven cloth in Sadu patterns
(family, homeland, faith, friends). Messages with hooks pull the threads out one by one, until a single
thread is left: a figure hanging from a string held by someone else. The thread is caught and knotted,
the cloth is woven back, it holds against a new tug, and it becomes the wall of a tent under the stars.
Sound: procedural effects and silence only, no music.

    python3 edit.py --half --stills 3,12,20   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 65.4
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

INK, CREAM, GOLD, STEEL = "#0B0908", "#EFE9DD", "#D9B36C", "#9AA3AD"
RED, RED_D, BLK, WHT, OCH, BRN = "#A3322A", "#6E1F1A", "#1E1714", "#E6DCC6", "#C98B3A", "#6B4A2E"

f = Film("film-6", palette=dict(bg=INK, accent=GOLD, card_bg="#0A0908", end_bg="#070605"), watermark="white",
         hold=1.4, post=Post(grain=0.045, vignette=0.36, seed=16))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end

# ------------------------------------------------------------------ the cloth
ROWS = [  # top to bottom: motif, height, colours
    ("stripe", 20, (BLK,)),
    ("teeth", 54, (RED, WHT)),          # 1 friends
    ("stripe", 12, (WHT,)),
    ("checks", 40, (BLK, OCH)),         # 3 homeland
    ("stripe", 14, (RED,)),
    ("diamonds", 80, (RED, WHT, BLK)),  # 5 family
    ("stripe", 14, (RED,)),
    ("chevron", 44, (WHT, BRN)),        # 7 faith
    ("stripe", 12, (WHT,)),
    ("teeth_d", 54, (BLK, RED)),
    ("stripe", 20, (BLK,)),
]
ROWS = [(k_, h_ * 1.22, c_) for k_, h_, c_ in ROWS]
FAMILY, HOME, FAITH, FRIENDS = 5, 3, 7, 1
X0, X1 = 110, 1620
WC = X1 - X0
HC = sum(r[1] for r in ROWS)            # 444
CX_CLOTH = (X0 + X1) / 2
THREAD_COL = {FAMILY: RED, HOME: OCH, FAITH: BRN, FRIENDS: RED}

# ------------------------------------------------------------------ beats (all from the narration)
T_BACK0 = L["l1"].at - 0.2                         # the camera leaves the loose thread
T_BACK1 = ph("l1", 1).at + 0.5
G0 = L["l2"].speechEnd                             # the silent pulls start here
PULLS = [  # row, bubble in, pull start, pull end, bubble centre, message
    (FAMILY, ph("l2", 1).at - 0.25, ph("l2", 2).at, G0 + 2.0, (1360, 150), "أهلك لا يفهمونك… نحن نفهمك"),
    (FAITH, G0 + 0.7, G0 + 1.4, G0 + 3.4, (720, 128), "لا تسأل أحدًا غيرنا"),
    (HOME, G0 + 2.7, G0 + 3.4, G0 + 5.3, (1330, 140), "لا مكان لك هنا"),
    (FRIENDS, G0 + 5.6, L["l3"].at - 0.3, L["l3"].at + 1.3, (1040, 150), "أصدقاؤك لا يستحقونك"),
]
T_LIFT = (ph("l3", 1).at - 0.3, ph("l3", 2).end)   # «يجعلك أخف»: the cloth gets thin and rises
T_HAND = (ph("l3", 2).at - 0.4, ph("l3", 2).end + 0.6)
T_COLL = (L["l4"].at - 0.1, ph("l4", 1).at + 0.1)  # «حتى لا يبقى منك»: rows collapse to one thread
T_MORPH = (ph("l4", 1).at - 0.1, ph("l4", 1).end + 0.5)   # «إلا خيط واحد»: the thread becomes a person
T_STRING = (ph("l4", 2).at - 0.3, ph("l4", 2).at + 0.7)   # «في يد غيرك»
T_KNOT = ph("l5", 1).at - 0.1                      # «يمكن أن يُمسك»: a gold thread ties him to the beam
T_CUT = T_KNOT + 0.95
T_BEAM = L["l5"].at - 0.3
T_R = [ph("l6", 0).at - 0.2, ph("l6", 1).at - 0.1, ph("l6", 2).at - 0.1, ph("l6", 3).at - 0.15]
REBUILD = [[FAMILY], [6, FAITH, 8], [2, HOME, 4], [0, FRIENDS, 9, 10]]
T_REP = ph("l6", 3).at
T_MONO = ph("l7", 0).at - 0.2                      # «لا يقوى بلون واحد»
T_COLOR = ph("l7", 1).at - 0.1                     # «بل بخيوط مختلفة»
T_HOLD = ph("l7", 2).at                            # «يمسك كل منها الآخر»: the rows close up
T_TUG = T_HOLD + 0.3                               # and a new hook tries, the cloth holds
T_TENT = (ph("l7", 3).at - 0.5, ph("l7", 3).at + 1.9)   # «وهكذا الوطن»
T_L5, T_L6, T_L8 = L["l5"].at, L["l6"].at, L["l8"].at

FX, FY0 = 1240, 455                                # the hanging figure (feet at FY + 185)
BAR_Y = 92                                         # the puppeteer's cross bar
PIVOT = (FX, BAR_Y)
BEAM_Y = 672
BOTTOM = 668                                       # the rebuilt cloth stands on the beam


# ------------------------------------------------------------------ helpers
def mixc(a, b, k):
    return mix_rgb(a, b, clamp(k)) if k > 0 else a


def pulse(t, t0, w=0.25):
    return math.exp(-((t - t0) / w) ** 2)


def mono_col(cc, k):
    r, g, b = rgb(cc)
    return mix_rgb(cc, mix_rgb(RED_D, "#D9988C", (0.3 * r + 0.59 * g + 0.11 * b) / 255), k)


def motif(c, kind, cols, y, h, mono=0.0, a=1.0):
    """One Sadu row across the cloth, drawn into the band y..y+h (fixed horizontal period)."""
    if h < 0.5 or a <= 0:
        return
    if mono > 0.001:
        cols = [mono_col(cc, mono) for cc in cols]
    R = skia.Rect.MakeLTRB(X0, y, X1, y + h)
    if kind == "stripe":
        c.drawRect(R, paint(cols[0], a))
    elif kind in ("teeth", "teeth_d"):
        ca, cb = cols
        c.drawRect(R, paint(cb, a))
        p_ = skia.Path()
        x, w = X0, 54
        while x < X1:
            if kind == "teeth":
                p_.moveTo(x, y + h); p_.lineTo(x + w / 2, y + h * 0.08); p_.lineTo(x + w, y + h)
            else:
                p_.moveTo(x, y); p_.lineTo(x + w / 2, y + h * 0.92); p_.lineTo(x + w, y)
            p_.close()
            x += w
        c.drawPath(p_, paint(ca, a))
        x = X0 + 27
        while x < X1:                                   # small dots between the teeth
            yy = y + h * (0.78 if kind == "teeth" else 0.22)
            c.drawCircle(x + 27, yy, max(0.6, h * 0.06), paint(cb if kind == "teeth" else ca, a))
            x += 54
    elif kind == "checks":
        ca, cb = cols
        c.drawRect(R, paint(cb, a))
        s, i, x = 20, 0, X0
        while x < X1:
            c.drawRect(skia.Rect.MakeXYWH(x, y + (0 if i % 2 == 0 else h / 2), s, h / 2), paint(ca, a))
            x += s
            i += 1
    elif kind == "diamonds":
        cr, cw, ck = cols
        c.drawRect(R, paint(cr, a))
        c.drawRect(skia.Rect.MakeLTRB(X0, y + h * 0.04, X1, y + h * 0.08), paint(cw, a))
        c.drawRect(skia.Rect.MakeLTRB(X0, y + h * 0.92, X1, y + h * 0.96), paint(cw, a))
        d, xc = 88, X0 + 44
        pw, pk, pr = skia.Path(), skia.Path(), skia.Path()
        while xc < X1 + 44:
            for pth, s in ((pw, 1.0), (pk, 0.62), (pr, 0.26)):
                hw, hh = (d / 2 - 5) * s, (h / 2 - h * 0.13) * s
                cy = y + h / 2
                pth.moveTo(xc, cy - hh); pth.lineTo(xc + hw, cy); pth.lineTo(xc, cy + hh); pth.lineTo(xc - hw, cy)
                pth.close()
            xc += d
        c.drawPath(pw, paint(cw, a))
        c.drawPath(pk, paint(ck, a))
        c.drawPath(pr, paint(cr, a))
    elif kind == "chevron":
        cw, cb = cols
        c.drawRect(R, paint(cw, a))
        pts, x, k = [], X0 - 22, 0
        while x < X1 + 44:
            pts.append((x, y + h * (0.24 if k % 2 == 0 else 0.76)))
            x += 22
            k += 1
        c.drawPath(path(pts), paint(cb, a, stroke=max(0.8, h * 0.3), cap="butt"))
    # weave texture: weft lines and the row edges
    tx = paint("#000000", 0.08 * a, stroke=1)
    yy = y + 2.5
    while yy < y + h - 1:
        c.drawLine(X0, yy, X1, yy, tx)
        yy += 4
    c.drawLine(X0, y + h, X1, y + h, paint("#000000", 0.3 * a, stroke=1.2))


def cloth(c, t, hs, top, xfrom=None, mono=None, a=1.0, reveal=None, gap=0.0):
    """The cloth stack: hs[i] effective row heights from y=top; xfrom[i] where the row's weave starts
    (the rest has been pulled out); reveal[i] where the shuttle has woven it so far (from the right)."""
    y = top
    for i, (kind, h0, cols) in enumerate(ROWS):
        h = hs[i]
        if h < 0.4:
            continue
        x_a = max(X0, xfrom[i] if xfrom else X0, reveal[i] if reveal else X0)
        if x_a < X1 - 1:
            c.save()
            c.clipRect(skia.Rect.MakeLTRB(x_a, y - 1, X1 + 1, y + h + 1))
            motif(c, kind, cols, y, h, mono[i] if mono else 0.0, a)
            c.restore()
        if xfrom and xfrom[i] > X0 + 1:                    # the bare warp where the thread was pulled out
            x = X0 + 4
            wp = paint(WHT, 0.42 * a, stroke=1.2)
            while x < min(xfrom[i], X1):
                c.drawLine(x, y, x, y + h, wp)
                x += 9
            fx = xfrom[i]
            for j in range(5):                              # frayed fibres at the edge
                yy = y + h * (0.15 + 0.17 * j)
                c.drawLine(fx, yy, fx - 6 - 5 * ((j * 7) % 3), yy + 3 * math.sin(t * 3 + j),
                           paint(THREAD_COL.get(i, WHT), 0.7 * a, stroke=1.1))
        y += h + gap
    # warp texture over the whole cloth
    tot = sum(hs)
    if tot > 1 and gap < 0.5:
        x = X0 + 3
        wp = paint("#000000", 0.05 * a, stroke=1)
        while x < X1:
            c.drawLine(x, top, x, top + tot, wp)
            x += 7
    return top + tot


def row_center(hs, top, i, gap=0.0):
    return top + sum(hs[:i]) + gap * sum(1 for h in hs[:i] if h >= 0.4) + hs[i] / 2


def background(c, t):
    c.drawColor(C(INK))
    c.drawRect(skia.Rect.MakeXYWH(-400, -400, 2720, 1880),
               paint(shader=rad(960, 260, 1250, [(0, "#3A2A1C", 0.95), (0.55, "#17110C", 0.9), (1, INK, 1.0)])))


def hook_glyph(c, x, y, a, rot=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(1.5, 1.5)
    p_ = paint(STEEL, a, stroke=2.4)
    pth = skia.Path()
    pth.moveTo(0, -16); pth.lineTo(0, 8); pth.quadTo(0, 22, -10, 22); pth.quadTo(-19, 21, -19, 9)
    c.drawPath(pth, p_)
    c.drawLine(-19, 9, -14, 15, paint(STEEL, a, stroke=2.0))
    c.drawCircle(0, -19, 3.2, paint(STEEL, a, stroke=1.6))
    c.restore()


def bubble(c, x, y, msg, a):
    if a <= 0.01:
        return
    w_ = text_size(msg, "tajawal-m", 40)[0] + 70
    rrect(c, x - w_ / 2 + 6, y - 38 + 12, w_, 76, 26, paint("#000000", 0.45 * a, blur=16))
    rrect(c, x - w_ / 2, y - 38, w_, 76, 26, paint("#17191D", 0.95 * a))
    rrect(c, x - w_ / 2, y - 38, w_, 76, 26, paint("#4A515C", 0.85 * a, stroke=1.5))
    tail = path([(x + w_ / 2 - 56, y + 36), (x + w_ / 2 - 36, y + 56), (x + w_ / 2 - 30, y + 36)], close=True)
    c.drawPath(tail, paint("#17191D", 0.95 * a))
    text(c, msg, x, y + 1, 40, "tajawal-m", CREAM, a)


# ------------------------------------------------------------------ the figure (one continuous thread)
def _resample(pts, n):
    pts = np.asarray(pts, np.float32)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, seg[-1], n)
    return np.stack([np.interp(s, seg, pts[:, 0]), np.interp(s, seg, pts[:, 1])], 1)


_HEAD = [(30 * math.sin(a_), -150 + 30 * math.cos(a_)) for a_ in np.linspace(0, 2 * math.pi, 40)]
PARTS = [[(-46, 185), (0, 40), (46, 185)],                         # legs
         [(0, -120), (0, 40)],                                     # body
         _HEAD,                                                    # head (a loop)
         [(-84, -12), (-48, -66), (0, -92), (48, -66), (84, -12)]]   # arms, raised like a puppet's
_LEN = [float(np.sum(np.linalg.norm(np.diff(np.asarray(p_), axis=0), axis=1))) for p_ in PARTS]
_N = [max(12, int(260 * l_ / sum(_LEN))) for l_ in _LEN]
FIG = [_resample(p_, n) for p_, n in zip(PARTS, _N)]
_cum = np.r_[0, np.cumsum(_LEN)] / sum(_LEN)
LINE = [np.stack([np.linspace(X0 + WC * _cum[j], X0 + WC * _cum[j + 1], n), np.zeros(n)], 1)
        for j, n in enumerate(_N)]


def swing(t):
    k = ramp(t, T_STRING[0], T_STRING[1])
    damp = 1 - ramp(t, T_CUT, T_CUT + 1.6)
    return math.radians(2.4) * math.sin(2 * math.pi * (t - T_STRING[0]) / 3.4) * k * damp


def _rot(pt, th, o):
    dx, dy = pt[0] - o[0], pt[1] - o[1]
    cs, sn = math.cos(th), math.sin(th)
    return (o[0] + dx * cs - dy * sn, o[1] + dx * sn + dy * cs)


def marionette(c, t, fig, a=1.0):
    """«في يد غيرك»: a cross bar comes down out of the dark and strings take the head and both hands;
    at «يمكن أن يُمسك» the strings are cut and the bar goes back up."""
    if t < T_STRING[0] or a <= 0.01:
        return
    ks = ramp(t, T_STRING[0], T_STRING[1], CAMERA)
    kg = ramp(t, T_STRING[0] + 0.15, T_STRING[0] + 0.8)
    kcut = ramp(t, T_CUT, T_CUT + 0.9) if t >= T_CUT else 0.0
    if kcut >= 0.999:
        return
    up = 340 * ramp(t, T_CUT + 0.1, T_CUT + 1.1, bezier(0.5, 0, 0.9, 1)) if t >= T_CUT else 0.0
    by = lerp(-110, BAR_Y, ks) - up
    th = swing(t) * 1.6
    o = (FX, by)
    B = [_rot((FX - 118, by), th, o), _rot((FX, by + 34), th, o), _rot((FX + 118, by), th, o)]
    P = [tuple(fig[3][0]), tuple(fig[2][np.argmin(fig[2][:, 1])]), tuple(fig[3][-1])]
    sp = paint("#D8D2C6", 0.85 * a * (1 - kcut), stroke=1.6)
    for (px, py), (bx, by_) in zip(P, B):
        if kcut <= 0:
            c.drawLine(px, py, lerp(px, bx, kg), lerp(py, by_, kg), sp)
        else:                                   # cut 40 % above the figure: the ends fly up and fall
            mx, my = lerp(px, bx, 0.4), lerp(py, by_ + up, 0.4)
            c.drawLine(mx, my - up, bx, by_, sp)
            lo = skia.Path()
            lo.moveTo(px, py)
            lo.quadTo(lerp(px, mx, 0.5) + 18 * kcut, lerp(py, my, 0.5) + 30 * kcut,
                      lerp(mx, px, 0.5 * kcut) + 26 * kcut, lerp(my, py, 0.6 * kcut) + 40 * kcut)
            c.drawPath(lo, sp)
    # the bar itself (dark steel, held by an unseen hand)
    c.save()
    c.translate(FX, by)
    c.rotate(math.degrees(th))
    ab = a * (1 - kcut)
    glow(c, 0, 0, 210, "#8FA0B4", 0.10 * ab)
    for x_, y_, w_, h_ in ((-130, -8, 260, 16), (-8, -50, 16, 100)):
        rrect(c, x_, y_, w_, h_, 8, paint(shader=lin((0, y_), (0, y_ + h_), [
            (0, "#8A929C", ab), (0.5, "#5A616B", ab), (1, "#353A41", ab)])))
        rrect(c, x_, y_, w_, h_, 8, paint("#C9D0D8", 0.5 * ab, stroke=1.0))
    c.restore()


def figure_pts(t, fy):
    th = swing(t)
    cs, sn = math.cos(th), math.sin(th)
    out = []
    for P_ in FIG:
        x, y = P_[:, 0] + FX, P_[:, 1] + fy
        dx, dy = x - PIVOT[0], y - PIVOT[1]
        out.append(np.stack([PIVOT[0] + dx * cs - dy * sn, PIVOT[1] + dx * sn + dy * cs], 1))
    return out


def morph(A, B, k, lift=60.0, stagger=0.0):
    """Point-to-point morph, part by part (stagger > 0: legs first, then body, head, arms)."""
    out = []
    n = len(A)
    for j, (a_, b_) in enumerate(zip(A, B)):
        kj = clamp((k - j * stagger) / max(1e-6, 1 - (n - 1) * stagger)) if stagger else k
        kj = CAMERA(kj) if stagger else kj
        m = a_ + (b_ - a_) * kj
        m[:, 1] -= lift * math.sin(math.pi * kj) * np.linspace(0.6, 1.0, len(m))
        out.append(m)
    return out


def draw_parts(c, parts, color, a, width=4.6):
    for P_ in parts:
        c.drawPath(path([tuple(q) for q in P_]), paint(color, a, stroke=width))
    for P_ in parts:
        c.drawPath(path([tuple(q) for q in P_]), paint(color, 0.18 * a, stroke=width * 3.2, blur=4))


def fig_y(t):
    return FY0 + 22 * ramp(t, T_CUT + 0.1, T_CUT + 0.8, CAMERA)


# ------------------------------------------------------------------ the tent (belonging)
_RNG = np.random.default_rng(66)
STARS = [(float(_RNG.uniform(0, 1920)), float(_RNG.uniform(0, 520) ** 1.0), float(_RNG.uniform(0.6, 2.0)),
          float(_RNG.uniform(0, 6.28))) for _ in range(150)]
VALANCE = [(440, 548), (560, 508), (760, 526), (960, 492), (1160, 526), (1360, 508), (1480, 548)]
ROOF = [(300, 702), (372, 540), (560, 428), (760, 470), (960, 398), (1160, 470), (1360, 428), (1548, 540), (1620, 702)]


def smooth(pts, n=12):
    out = []
    for (x0_, y0_), (x1_, y1_) in zip(pts[:-1], pts[1:]):
        for k in range(n):
            u = k / n
            out.append((x0_ + (x1_ - x0_) * u, y0_ + (y1_ - y0_) * (0.5 - 0.5 * math.cos(math.pi * u))))
    out.append(pts[-1])
    return out


def tent_back(c, t, a):
    c.drawRect(skia.Rect.MakeXYWH(0, 0, 1920, 1080), paint(shader=lin((0, 0), (0, 720), [
        (0, "#060912", a), (0.55, "#161326", a), (0.9, "#3B2618", a), (1, "#4A2E1B", a)])))
    for x, y, r, ph_ in STARS:
        tw = 0.55 + 0.45 * math.sin(t * 1.3 + ph_)
        c.drawCircle(x, y, r * 0.8, paint("#F4EEDF", a * 0.75 * tw * (1 - y / 700)))
    dunes = [(0, 650)] + [(x, 628 + 16 * math.sin(x / 210) + 10 * math.sin(x / 77)) for x in range(0, 1961, 40)] + [(1920, 1080), (0, 1080)]
    c.drawPath(path(dunes, close=True), paint("#1B120C", a))
    for x, s in ((170, 0.24), (300, 0.17), (1650, 0.2), (1790, 0.15), (1480, 0.12)):
        y = 640
        tp = [(x - 110 * s, y), (x - 60 * s, y - 70 * s), (x, y - 90 * s), (x + 60 * s, y - 70 * s), (x + 110 * s, y)]
        c.drawPath(path(tp, close=True), paint("#0E0907", a))
        glow(c, x, y - 18 * s, 60 * s, "#F0A050", 0.45 * a)
        c.drawCircle(x, y - 16 * s, 2.2, paint("#FFD9A0", 0.9 * a))
    c.drawRect(skia.Rect.MakeLTRB(0, 702, 1920, 1080), paint(shader=lin((0, 702), (0, 1080), [
        (0, "#1A120C", a), (1, "#0A0705", a)])))
    # the lit interior behind the cloth
    inner = [(452, 702)] + smooth(VALANCE) + [(1468, 702)]
    c.drawPath(path(inner, close=True), paint(shader=rad(960, 650, 620, [
        (0, "#E89A4A", 0.85 * a), (0.5, "#9A5426", 0.75 * a), (1, "#3A1E10", 0.9 * a)])))


def tent_front(c, t, a):
    if a <= 0.01:
        return
    body = smooth(ROOF) + list(reversed([(452, 702)] + smooth(VALANCE) + [(1468, 702)]))
    c.drawPath(path(body, close=True), paint("#120D0A", a))
    for x in range(330, 1620, 26):                     # the black goat-hair strips of the roof
        c.drawLine(x, 380, x + 8, 720, paint("#241A14", 0.35 * a, stroke=1.2))
    c.save()
    c.clipPath(path(body, close=True), skia.ClipOp.kDifference, True)
    c.restore()
    val = smooth(VALANCE)
    c.drawPath(path(val), paint("#2A1D14", a, stroke=10, cap="butt"))
    for i in range(0, len(val), 2):                      # fringe of the valance
        x, y = val[i]
        c.drawLine(x, y + 4, x, y + 16, paint(RED, 0.8 * a, stroke=2))
    for x in (560, 960, 1360):                         # poles
        y0_ = min(yv for xv, yv in smooth(VALANCE) if abs(xv - x) < 30)
        c.drawLine(x, y0_, x, 702, paint("#1A120D", a, stroke=7))
    # fire in front, people around it
    glow(c, 960, 770, 330, "#F09440", 0.42 * a)
    for i, (dx, hh, col) in enumerate(((-14, 46, "#E0662A"), (10, 58, "#F2A040"), (0, 34, "#FFD98A"))):
        fl = hh * (0.85 + 0.15 * math.sin(t * 9 + i * 2.1) + 0.08 * math.sin(t * 23 + i))
        pth = skia.Path()
        pth.moveTo(960 + dx - 16, 792); pth.quadTo(960 + dx - 14, 792 - fl * 0.6, 960 + dx + 2 * math.sin(t * 6 + i), 792 - fl)
        pth.quadTo(960 + dx + 14, 792 - fl * 0.6, 960 + dx + 16, 792); pth.close()
        c.drawPath(pth, paint(col, 0.9 * a))
    c.drawPath(path([(920, 796), (1000, 788)]), paint("#3A2416", a, stroke=6))
    c.drawPath(path([(924, 788), (996, 798)]), paint("#2E1C11", a, stroke=6))
    for x, s in ((800, 1.0), (1120, 0.95), (690, 0.8), (1235, 0.82)):
        y = 800
        c.drawCircle(x, y - 70 * s, 15 * s, paint("#0B0806", a))
        bod = skia.Path()
        bod.moveTo(x - 30 * s, y); bod.quadTo(x - 26 * s, y - 52 * s, x, y - 54 * s)
        bod.quadTo(x + 26 * s, y - 52 * s, x + 30 * s, y); bod.close()
        c.drawPath(bod, paint("#0B0806", a))


# ------------------------------------------------------------------ the whole scene, frame by frame
def pull_state(t):
    """kp per labelled row (0..1) during the pulls."""
    return {r: ramp(t, p0, p1, bezier(0.45, 0, 0.55, 1)) for r, _, p0, p1, _, _ in PULLS}


def camera(t):
    y5 = 470 - HC / 2 + sum(r[1] for r in ROWS[:FAMILY]) + ROWS[FAMILY][1] / 2
    k = ramp(t, T_BACK0, T_BACK1, CAMERA)
    z = lerp(3.1, 1.0, k)
    cx = lerp(X1 + 10, 960, k)
    cy = lerp(y5 + 10, 480, k)
    dx, dy, dz = drift(t, 4, 0.05, 6)
    return z + dz, cx + dx / z, cy + dy / z


def scene(c, t, p):
    kt = ramp(t, *T_TENT, CAMERA) if t >= T_TENT[0] else 0.0
    if kt < 1:
        background(c, t)
    if kt > 0:
        tent_back(c, t, kt)
    z, cx, cy = camera(t)
    with cam(c, z, cx, cy):
        if t < T_L5 - 0.05:
            phase_pull(c, t)
        else:
            phase_rebuild(c, t, kt)
    if kt > 0:
        tent_front(c, t, kt)
    # the cold of the pulls: less colour, a blue wash, a dark hand above
    kcold = ramp(t, PULLS[0][2], T_COLL[1], CAMERA) * (1 - ramp(t, T_KNOT, T_KNOT + 1.6))
    if kcold > 0.01:
        full = skia.Rect.MakeXYWH(0, 0, 1920, 1080)
        c.drawRect(full, paint("#808080", 0.55 * kcold, blend=skia.BlendMode.kSaturation))
        c.drawRect(full, paint("#0A1622", 0.3 * kcold))
    kh = ramp(t, *T_HAND) * (1 - ramp(t, T_CUT, T_CUT + 1.2))
    if kh > 0.01:
        c.drawRect(skia.Rect.MakeXYWH(0, 0, 1920, 420), paint(shader=lin((0, 0), (0, 420), [
            (0, "#000000", 0.8 * kh), (0.12, "#000000", 0.45 * kh), (1, "#000000", 0.0)])))
        glow(c, FX, -40, 420, RED_D, 0.22 * kh)


def phase_pull(c, t):
    kp = pull_state(t)
    lift = ramp(t, *T_LIFT, CAMERA)
    kc = ramp(t, *T_COLL, CAMERA) if t >= T_COLL[0] else 0.0
    hs = [h * (1 - 0.6 * kp.get(i, 0.0)) * (1 - 0.18 * lift) * (1 - kc) for i, (_, h, _) in enumerate(ROWS)]
    cyc = 470 - 50 * lift + 3 * math.sin(t * 1.7) * lift
    top = cyc - sum(hs) / 2
    xfrom = [X0 + WC * kp.get(i, 0.0) for i in range(len(ROWS))]
    c.drawRect(skia.Rect.MakeLTRB(X0 + 10, top + 24, X1 + 10, top + sum(hs) + 30),
               paint("#000000", 0.45 * (1 - kc), blur=24))
    cloth(c, t, hs, top, xfrom, a=1.0)
    # l1: what the cloth is made of
    words_ = ph("l1", 1).text.replace("،", "").replace(".", "").split()
    labels = f.script["on_screen"][:4]
    lens = np.cumsum([0] + [len(w_) for w_ in words_]) / sum(len(w_) for w_ in words_)
    p1 = ph("l1", 1)
    for wi, row, lab in zip((1, 2, 3, 4), (FAMILY, HOME, FAITH, FRIENDS), labels):
        t0 = p1.at + (p1.end - p1.at) * lens[wi] - 0.05
        a = ramp(t, t0, t0 + 0.4) * (1 - ramp(t, L["l2"].at + 0.2, L["l2"].at + 0.8))
        if a > 0:
            y = row_center(hs, top, row)
            c.drawLine(X1 + 14, y, X1 + 14 + 30 * a, y, paint(GOLD, 0.8 * a, stroke=1.6))
            text(c, lab, X1 + 58, y, 42, "tajawal-m", CREAM, a, ax=0.0, rise=8 * (1 - a))
            glowr = 0.25 * a * pulse(t, t0 + 0.3, 0.4)
            if glowr > 0.01:
                c.drawRect(skia.Rect.MakeLTRB(X0, y - hs[row] / 2, X1, y + hs[row] / 2), paint("#FFE7B0", glowr))
    # the loose end of the family row (the hook), then the hooks and the pulled threads
    y5 = row_center(hs, top, FAMILY)
    first = PULLS[0]
    catch0 = first[1] + 0.85
    if t < catch0 and kc <= 0:
        tw = 10 * pulse(t, 0.75, 0.12) + 12 * pulse(t, 1.55, 0.12) + 8 * pulse(t, catch0 - 0.1, 0.15)
        pth = skia.Path()
        pth.moveTo(X1, y5 + 8)
        pth.cubicTo(X1 + 18 + tw, y5 + 10, X1 + 22 + tw, y5 + 34, X1 + 8 + tw * 0.6, y5 + 46)
        c.drawPath(pth, paint(RED, 1.0, stroke=3.2))
        c.drawPath(pth, paint("#F0C4B0", 0.35, stroke=1.0))
    for row, t_in, p0, p1_, (bx, by), msg in PULLS:
        a_in = ramp(t, t_in, t_in + 0.45)
        a_out = 1 - ramp(t, p1_ + 0.2, p1_ + 0.8)
        a = a_in * a_out
        if a <= 0.005:
            continue
        k = kp[row]
        fly = ramp(t, p1_ + 0.1, p1_ + 0.8, bezier(0.5, 0, 0.9, 1))
        bxx = bx + 40 * k + 220 * fly
        byy = by - 26 + 26 * a_in - 22 * k - 150 * fly
        yr = row_center(hs, top, row)
        end0 = (X1 + 14, yr + 6)
        tip_rest = (bxx, byy + 31 + 70)
        kd = ramp(t, t_in + 0.35, t_in + 0.85)
        hx = lerp(tip_rest[0], end0[0], kd) if k <= 0 else lerp(end0[0], bxx - 10, k)
        hy = lerp(tip_rest[1], end0[1], kd) if k <= 0 else lerp(end0[1], byy + 31 + 60, k)
        if fly > 0:
            hx, hy = lerp(hx, bxx - 10, fly), lerp(hy, byy + 90, fly)
        c.drawLine(bxx - 10, byy + 31, hx, hy - 19, paint(STEEL, 0.75 * a, stroke=1.4))
        if t >= t_in + 0.85:                             # the thread held by the hook
            pth = skia.Path()
            pth.moveTo(X1, yr)
            pth.cubicTo(X1 + 70, yr + 10 + 30 * (1 - k), hx - 20, hy + 70, hx - 6, hy + 22)
            col = THREAD_COL[row]
            c.drawPath(pth, paint(col, a * (1 - 0.5 * fly), stroke=3.2))
            c.drawPath(pth, paint("#F6E6D0", 0.25 * a * (1 - fly), stroke=1.0))
        hook_glyph(c, hx, hy, a, rot=-12 * k)
        bubble(c, bxx, byy, msg, a)
    # l4: the last thread becomes a person, hanging from someone else's hand
    if kc > 0.6:
        km = clamp((t - T_MORPH[0]) / (T_MORPH[1] - T_MORPH[0])) if t >= T_MORPH[0] else 0.0
        line = [np.stack([P_[:, 0], np.full(len(P_), cyc)], 1) for P_ in LINE]
        fig = figure_pts(t, FY0)
        parts = morph(line, fig, km, lift=40, stagger=0.16) if km < 1 else fig
        col = mixc(WHT, "#CFC8BC", km)
        draw_parts(c, parts, col, ramp(t, T_COLL[1] - 0.3, T_COLL[1]))
        marionette(c, t, fig)


def phase_rebuild(c, t, kt):
    """From «لكن الخيط…» on: the knot, the loom beam, the weave coming back, the tent."""
    fy = fig_y(t)
    a_beam = ramp(t, T_BEAM, T_BEAM + 0.8) * (1 - kt)
    # the cloth: rows come back on the shuttle, stacked up from the beam
    vs, rev = [0.0] * len(ROWS), [X1 + 1] * len(ROWS)
    shuttle = None
    for j, (t0, rows) in enumerate(zip(T_R, REBUILD)):
        t_pass0 = t0 + (0.7 if j == 0 else 0.0)
        kpass = ramp(t, t_pass0, t_pass0 + 1.0, bezier(0.4, 0, 0.6, 1)) if t >= t_pass0 else 0.0
        kv = ramp(t, t_pass0, t_pass0 + 0.7)
        for r in rows:
            vs[r] = kv
            rev[r] = lerp(X1 + 1, X0, kpass)
        if 0 < kpass < 1:
            shuttle = (lerp(X1 + 60, X0 - 60, kpass), rows)
    mono_in = ramp(t, T_MONO, T_MONO + 0.8) if t >= T_MONO else 0.0
    mono = [mono_in * (1 - ramp(t, T_COLOR + 0.07 * i, T_COLOR + 0.07 * i + 0.5)) for i in range(len(ROWS))]
    hs = [h * v for (_, h, _), v in zip(ROWS, vs)]
    # one colour: the rows hold the pattern but loosen apart; different colours: they close up again
    gap = 9.0 * mono_in * (1 - ramp(t, T_HOLD - 0.1, T_HOLD + 0.5)) if t >= T_MONO else 0.0
    nvis = sum(1 for h in hs if h >= 0.4)
    top = BOTTOM - sum(hs) - gap * max(0, nvis - 1)
    # the tent: the cloth becomes its inner wall
    s = lerp(1.0, 0.5, kt)
    c.save()
    c.translate(lerp(CX_CLOTH, 960, kt), lerp(BOTTOM - HC / 2, 600, kt))
    c.scale(s, s)
    c.translate(-CX_CLOTH, -(BOTTOM - HC / 2))
    if sum(hs) > 1:
        c.drawRect(skia.Rect.MakeLTRB(X0 + 10, top + 24, X1 + 10, BOTTOM + 26),
                   paint("#000000", 0.4 * (1 - kt), blur=24))
        cloth(c, t, hs, top, None, mono, 1.0 - 0.15 * gap / 9.0, rev, gap)
    if shuttle:
        sx, rows = shuttle
        sy = row_center(hs, top, rows[len(rows) // 2], gap)
        pth = skia.Path()
        pth.moveTo(sx - 46, sy); pth.quadTo(sx - 20, sy - 13, sx + 40, sy - 7); pth.lineTo(sx + 50, sy)
        pth.lineTo(sx + 40, sy + 7); pth.quadTo(sx - 20, sy + 13, sx - 46, sy); pth.close()
        c.drawPath(pth, paint("#8A5A32"))
        c.drawPath(pth, paint(GOLD, 0.8, stroke=1.4))
        c.drawLine(sx + 50, sy, X1, sy, paint(GOLD, 0.5, stroke=1.2))
    # labels for what came back
    for j, (row, icon, lab) in enumerate(((FAMILY, "people", "أهلك"), (FAITH, "book", "أهل العلم"))):
        a = ramp(t, T_R[j] + (1.2 if j == 0 else 0.6), T_R[j] + (1.6 if j == 0 else 1.0)) * (1 - ramp(t, L["l7"].at, L["l7"].at + 0.5))
        if a > 0 and hs[row] > 1:
            y = row_center(hs, top, row, gap)
            draw_icon(c, icon, X1 + 66, y, 52, GOLD, a, 2.8, a)
            text(c, lab, X1 + 102, y, 38, "tajawal-m", CREAM, a, ax=0.0)
    # the beam and the knot
    if a_beam > 0:
        c.drawRect(skia.Rect.MakeLTRB(X0 - 50, BEAM_Y + 4, X1 + 50, BEAM_Y + 34), paint("#000000", 0.4 * a_beam, blur=10))
        rrect(c, X0 - 60, BEAM_Y, WC + 120, 26, 13, paint(shader=lin((0, BEAM_Y), (0, BEAM_Y + 26), [
            (0, "#9C6B3E", a_beam), (0.5, "#6E4524", a_beam), (1, "#3E2614", a_beam)])))
        for x in (X0 - 60, X1 + 34):
            rrect(c, x, BEAM_Y - 6, 26, 38, 8, paint("#4A2E18", a_beam))
    # the figure: hanging, knotted, then it becomes the first thread of the new weave
    kb = ramp(t, T_R[0], T_R[0] + 0.9, CAMERA) if t >= T_R[0] else 0.0
    a_fig = 1 - ramp(t, T_R[0] + 0.9, T_R[0] + 1.6)
    if a_fig > 0:
        fig = figure_pts(t, fy)
        yline = BOTTOM - ROWS[FAMILY][1] / 2
        line = [np.stack([P_[:, 0], np.full(len(P_), yline)], 1) for P_ in LINE]
        parts = morph(fig, line, kb, lift=-30) if kb > 0 else fig
        warm = ramp(t, T_KNOT + 0.4, T_KNOT + 1.4)
        draw_parts(c, parts, mixc("#CFC8BC", GOLD, warm), a_fig)
        if kb <= 0:
            marionette(c, t, fig)
        # the gold knot from the beam to his feet
        kk = ramp(t, T_KNOT, T_KNOT + 0.9, bezier(0.3, 0, 0.5, 1)) if t >= T_KNOT else 0.0
        if kk > 0:
            fx_, fy_ = FX, fy + 185
            kn = skia.Path()
            kn.moveTo(fx_, BEAM_Y + 2)
            kn.lineTo(fx_, fy_ + 8)
            kn.addCircle(fx_, fy_ + 2, 8)
            kn.moveTo(fx_ - 16, fy_ + 10); kn.quadTo(fx_, fy_ - 2, fx_ + 16, fy_ + 10)
            c.drawPath(partial(kn, kk), paint(GOLD, a_fig, stroke=3.0))
            glow(c, fx_, fy_ + 4, 60 * kk, GOLD, 0.35 * kk * a_fig)
    if kb > 0 and a_fig < 1:                       # the gold thread left behind on the beam line
        yline = BOTTOM - ROWS[FAMILY][1] / 2
        c.drawLine(X0, yline, X1, yline, paint(GOLD, 0.8 * (1 - ramp(t, T_R[0] + 1.2, T_R[0] + 1.9)), stroke=3))
    # the way to report, under the beam
    ar = ramp(t, T_REP, T_REP + 0.6) * (1 - ramp(t, L["l7"].at + 0.3, L["l7"].at + 0.9))
    if ar > 0:
        msg = disp(f.script["report"])
        w_ = text_size(msg, "plex-m", 34)[0]
        y, xc = 806, CX_CLOTH + 32
        rrect(c, xc - w_ / 2 - 44, y - 38, w_ + 88, 76, 38, paint("#0B0C0F", 0.85 * ar))
        rrect(c, xc - w_ / 2 - 44, y - 38, w_ + 88, 76, 38, paint(GOLD, 0.7 * ar, stroke=1.6))
        text(c, msg, xc, y + 2, 34, "plex-m", CREAM, ar)
        draw_icon(c, "shield", xc - w_ / 2 - 86, y, 64, GOLD, ramp(t, T_REP, T_REP + 0.9), 3.2, ar)
    # l7: a new hook tries, the weave holds
    at = ramp(t, T_TUG, T_TUG + 0.4) * (1 - ramp(t, T_TUG + 1.5, T_TUG + 2.0))
    if at > 0 and hs[FAMILY] > 1:
        yr = row_center(hs, top, FAMILY, gap)
        kd = ramp(t, T_TUG, T_TUG + 0.5)
        ktug = math.sin(math.pi * ramp(t, T_TUG + 0.5, T_TUG + 1.3, bezier(0.4, 0, 0.6, 1)))
        slip = ramp(t, T_TUG + 1.25, T_TUG + 1.9, bezier(0.5, 0, 0.9, 1))
        hx = X1 + 16 + 50 * ktug + 160 * slip
        hy = lerp(-60, yr + 6, kd) - 14 * ktug - 320 * slip
        c.drawLine(hx, -80, hx, hy - 19, paint(STEEL, 0.75 * at, stroke=1.4))
        if t > T_TUG + 0.5 and slip < 0.05:
            c.drawLine(X1, yr, hx - 6, hy + 22, paint(RED, at, stroke=3.2))
        hook_glyph(c, hx, hy, at, rot=-10 * ktug + 40 * slip)
    c.restore()


f.sk(scene, 0, END + 0.1, z=5, opaque=True)
f.post.set(PULLS[0][2], T_KNOT + 1.0, grain=0.06, vignette=0.46)
f.post.set(T_TENT[0], END, grain=0.035, vignette=0.3)


# ------------------------------------------------------------------ big lines (no captions for these)
def l5_text(c, t, p):
    a = ramp(t, T_L5 - 0.1, T_L5 + 0.3) * (1 - ramp(t, T_L6 - 0.5, T_L6 - 0.05))
    words(c, ph("l5", 0).text, 600, 420, t, ph("l5", 0).at - 0.05, 74, "amiri", CREAM, a)
    words(c, ph("l5", 1).text, 600, 548, t, ph("l5", 1).at - 0.05, 100, "amiri-b", GOLD, a, stagger=0.2)


def l8_text(c, t, p):
    a = ramp(t, T_L8 - 0.1, T_L8 + 0.3)
    words(c, ph("l8", 0).text, 960, 150, t, ph("l8", 0).at - 0.05, 76, "amiri", CREAM, a, shadow=0.6)
    words(c, ph("l8", 1).text, 960, 905, t, ph("l8", 1).at - 0.05, 96, "amiri-b", GOLD, a, stagger=0.2, shadow=0.6)


f.sk(l5_text, T_L5 - 0.1, T_L6, z=60)
f.sk(l8_text, T_L8 - 0.1, END + 0.1, z=60)

# ------------------------------------------------------------------ sound (no music: effects and silence)
f.amb(0.0, T_L5, "room_tone", db=-34, fade=(0.6, 0.8))
f.sfx(0.05, "swish:3", db=-27)
f.amb(0.62, 1.0, "creak", db=-22, fade=(0.05, 0.1))
f.amb(1.42, 1.85, "creak", db=-23, fade=(0.05, 0.1))
f.sfx(T_BACK0, "swish:5", db=-28)
p1 = ph("l1", 1)
for wi in range(1, 5):
    f.sfx(p1.at + (p1.end - p1.at) * wi / 5.2, f"tap:{40 + wi}", db=-33)
for j, (row, t_in, p0, p1_, _, _) in enumerate(PULLS):
    f.sfx(t_in + 0.05, f"notif:{45 + 2 * j}", db=-22)
    f.sfx(t_in + 0.85, f"click:{7 + j}", db=-27)
    f.amb(p0, p1_, "creak", db=-19 + (1 if j == 0 else 0), fade=(0.15, 0.25))
    f.sfx(p1_ - 0.05, f"swish:{11 + j}", db=-25)
f.sfx(ph("l3", 2).at - 0.2, "low_hit", db=-17)
f.amb(L["l4"].at - 0.4, T_KNOT, "night_wind", db=-31, fade=(1.0, 0.8))
f.sfx(T_COLL[0], "swish:21", db=-24)
f.sfx(T_MORPH[1] - 1.5, "reverse_swell", db=-23)
f.amb(T_STRING[0], T_CUT, "creak", db=-29, fade=(0.6, 0.2))
f.silence(L["l4"].speechEnd + 0.15, T_L5 - 0.2)
f.sfx(T_KNOT - 0.9, "reverse_swell:4", db=-24)
f.sfx(T_KNOT + 0.85, "loom_beat", db=-15)
f.sfx(T_CUT, "snip", db=-13)
f.sfx(T_CUT + 0.75, "impact_soft", db=-21)
f.amb(T_L5 + 0.5, T_TENT[0], "room_tone", db=-35, fade=(1.0, 0.8))
for j, t0 in enumerate(T_R):
    tp = t0 + (0.7 if j == 0 else 0.0)
    f.sfx(tp, f"whoosh:{3 + j}", db=-27)
    f.sfx(tp + 1.0, f"loom_beat:{31 + j}", db=-19)
f.sfx(T_REP + 0.3, "click:5", db=-24)
f.sfx(T_COLOR + 0.1, "swish:17", db=-29)
f.amb(T_TUG + 0.5, T_TUG + 1.3, "creak", db=-21, fade=(0.1, 0.15))
f.sfx(T_TUG + 1.25, "swish:19", db=-25)
f.amb(T_TENT[0], END + 0.6, "fire", db=-28, fade=(1.4, 1.2))
f.amb(T_TENT[0] + 0.3, END + 0.6, "crickets", db=-33, fade=(1.6, 1.2))
f.amb(T_TENT[0], END + 0.6, "wind_soft", db=-31, fade=(1.6, 1.2))

# ------------------------------------------------------------------ storyboard
f.scene(0.9, "الخيط السائب", "لقطة قريبة جدًّا لطرف خيط أحمر سائب من نسيج سدو، يرتجف كأن شيئًا يشدّه.")
f.scene(p1.end + 0.3, "النسيج", "تبتعد الكاميرا فيظهر النسيج كله، وتضيء صفوفه بأسمائها: أهله، وطنه، دينه، أصحابه.")
f.scene(PULLS[0][2] + 0.8, "الصنارة", "رسالة «أهلك لا يفهمونك… نحن نفهمك» تتدلى منها صنارة تعلق بالخيط وتسحبه بلطف.")
f.scene(PULLS[1][2] + 0.9, "خيط بعد خيط", "رسائل أخرى بلا تعليق: «لا تسأل أحدًا غيرنا»، «لا مكان لك هنا»؛ يفرغ كل صف ويبرد اللون.")
f.scene(PULLS[3][2] + 0.9, "أخف في أيديهم", "يُسحب آخر الصفوف المسماة، ويرقّ النسيج ويرتفع، ويظلم أعلى الشاشة.")
f.scene(T_STRING[1] + 0.3, "خيط واحد", "تنطوي الصفوف خيطًا واحدًا يتشكل إنسانًا معلقًا بخيط يصعد إلى يد لا تُرى.")
f.scene(T_CUT + 0.4, "يمكن أن يُمسك", "خيط ذهبي يعقده بعارضة النول، فيُقطع الخيط العلوي ويستقر الإنسان على قدميه.")
f.scene(T_R[1] + 1.2, "العودة", "يصير الإنسان خيط الصف الأول، ويعيد المكوك نسج الصفوف: «أهلك»، «أهل العلم».")
f.scene(T_REP + 1.0, "البلاغ", "يكتمل النسيج، وفوقه وسيلة البلاغ: تطبيق «كلنا أمن» ومركز البلاغات الأمنية 990.")
f.scene(T_TUG + 0.9, "يمسك بعضه بعضًا", "بلون واحد يبدو النسيج ضعيفًا، ثم تعود ألوانه؛ صنارة جديدة تشدّ فلا ينحلّ.")
f.scene(T_TENT[1] + 0.4, "وهكذا الوطن", "تبتعد الكاميرا: النسيج جدار بيت شعر مضاء تحت النجوم، ونار وأناس حولها.")
f.scene(ph("l8", 1).at + 1.2, "كن النسيج", "«لا تكن الخيط الذي يُسحب… كن النسيج الذي يحمي».")

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(ph("l1", 1).at - 0.15, "hit:70", db=-18)                        # «خيوطه أهله، ووطنه…»
f.sfx(ph("l2", 1).at - 0.15, "hit:71", db=-16)                       # «يكفيهم خيط واحد»
f.sfx(ph("l2", 2).at - 0.25, "swipe:80", db=-21)                     # «يسحب بلطف»
for j, (row, t_in, p0, p1_, _, _) in enumerate(PULLS):
    f.sfx(t_in + 0.05, f"pop:{81 + j}", db=-21)                      # a hook arrives
f.sfx(ph("l4", 1).at - 0.15, "hit:72", db=-15)                       # «إلّا خيط واحد»
f.sfx(ph("l4", 2).at - 0.15, "boom:73", db=-13)                      # «في يد غيرك», then silence
f.sfx(T_CUT, "hit:74", db=-14)                                       # the thread is cut free
f.sfx(T_REP - 0.08, "hit:77", db=-16)                                # «فبلّغ عنه»
f.sfx(T_HOLD - 0.05, "hit:75", db=-16)                               # «يمسك كلّ منها الآخر»
f.sfx(ph("l7", 3).at - 1.55, "rise:85", db=-25)                      # into…
f.sfx(ph("l7", 3).at - 0.15, "boom:76", db=-14)                      # «وهكذا الوطن»: the tent under the stars
f.sfx(ph("l8", 1).at - 0.15, "hit:78", db=-15)                       # «كن النّسيج الّذي يحمي»

f.finish()
