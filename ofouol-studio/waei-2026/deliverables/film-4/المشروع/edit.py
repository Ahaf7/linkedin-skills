"""Film 4 (internal name; never shown on screen). Track 4: digital awareness.

The earlier vertical film (reference/film-4, kept and never pushed), recomposed for 1920×1080 and drawn
again in code (nothing of the vertical picture is stretched, cropped or reused). A phone lies on a wooden
table; its dark screen lights on a door, and the camera goes in. A knock; a message from an unknown
sender about a stopped stipend, with a countdown and a red button. An eye with a clock in it: hurry. The
red button becomes the door handle, and the door opens by itself on red light. A finger comes to it,
time slows and the colour drains: «تمهّل». The finger withdraws, the door closes, and each safe habit
slides a teal bolt shut. A knock that is not answered; the camera comes back out of the phone; a gold key.
Synthetic narration from the timeline (tools/vo_audar.py), no music.

    python3 edit.py --half --stills 6,13,18.5,24,31,37,52   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 37.6
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

INK, WALL, CASE = "#060709", "#0B0D12", "#1E120D"
RED, GOLD, TEAL = "#D23B33", "#D9B36C", "#3CC8B4"
FG, MUT, CARD, BRASS = "#EEF0F4", "#8A92A0", "#17181D", "#C9A15A"
WARM, COLD = "#E8BE78", "#DCE4F0"

f = Film("film-4", palette=dict(bg=INK, accent=GOLD, card_bg="#060608", end_bg="#050506"),
         watermark="white", hold=1.6, post=Post(grain=0.03, vignette=0.36))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end
REPORT = tuple(f.script["report"].split(" · "))    # («للإبلاغ: تطبيق «كلنا أمن»», «الرسائل الاحتيالية: 330330»)

# ------------------------------------------------------------------ times (all from the narration)
T_LIGHT = ph("l1", 0).at + 2.0                     # «بابًا لا تراه»: the screen shows a door
T_DIVE0 = ph("l1", 1).at - 0.3                     # the camera goes into the screen
T_DIVE1 = T_DIVE0 + 1.7
T_KNOCK = ph("l1", 2).at + 0.55                    # «قد يطرقه…»
T_MSG = L["l2"].at - 0.05                          # the message
T_FEAR = ph("l2", 1).at + 1.5                      # «ما الذي يخيفك»: underline
T_EYE = L["l3"].at - 0.12                          # hurry: the eye
T_EYE_END = ph("l3", 1).at - 0.1
T_LOCK = ph("l3", 1).at + 1.0                      # «لا يحتاج أن يكسر القفل»
T_AJAR = ph("l3", 2).at + 0.1                      # «أن تفتحه بنفسك»: it opens by itself
T_FIN = ph("l3", 2).at + 0.9                       # the finger comes in
T_SLOW = L["l5"].at - 0.05                         # time slows and the colour drains
T_GLINE = ph("l6", 1).at + 0.1                     # the gap becomes a gold line
T_GWIDE = ph("l6", 2).at + 0.3
T_RES = L["l7"].at - 0.25                          # time resumes
STEPS = [ph("l7", 0).at + 0.15, ph("l7", 1).at + 0.15, ph("l8", 0).at + 0.15, ph("l8", 1).at + 0.15, ph("l9", 0).at + 0.15]
ICON_AT = [max(STEPS[0], T_RES + 1.9)] + STEPS[1:]
T_REPORT = ph("l9", 2).at
T_LISTOUT = ph("l10", 0).at - 0.2
T_KNOCK2 = ph("l10", 0).at + 0.45
T_PB0 = ph("l10", 1).at - 0.3                      # back out of the screen
T_DIM = T_PB0 + 2.05                               # the phone locks
T_KEY = L["l11"].at - 0.45
T_TURN = ph("l11", 1).at + 0.05
TAU = 0.9                                          # how fast time comes to a stop


def te(t):
    """Story time: slows to a stop after T_SLOW, runs again from T_RES."""
    if t < T_SLOW:
        return t
    frozen = T_SLOW + TAU * (1 - math.exp(-(min(t, T_RES) - T_SLOW) / TAU))
    return frozen if t < T_RES else frozen + (t - T_RES)


# ------------------------------------------------------------------ procedural textures (numpy, no images)
def noise(h, w, sy, sx, rng):
    g = rng.random((h // sy + 4, w // sx + 4)).astype(np.float32)
    z = ndimage.zoom(g, (sy, sx), order=3)
    return z[:h, :w]


def ramp_rgb(v, stops):
    """v 0..1 → colour along [(pos, hex)]."""
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.array([rgb(h) for _, h in stops], np.float32) / 255.0
    return np.stack([np.interp(v, pos, cols[:, i]) for i in range(3)], -1)


def to_image(col):
    a = np.concatenate([np.clip(col, 0, 1), np.ones(col.shape[:2] + (1,), np.float32)], -1)
    u8 = np.ascontiguousarray((a * 255 + 0.5).astype(np.uint8))
    return skia.Image.fromarray(u8, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType)


def door_wood(w, h, seed=4):
    """Dark mahogany, vertical grain."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    warp = noise(h, w, 260, 30, rng)
    rings = np.sin(xx * 0.16 + 10.0 * warp + 2.0 * noise(h, w, 60, 8, rng))
    fibre = noise(h, w, 90, 2, rng)
    v = 0.42 + 0.16 * rings + 0.22 * (fibre - 0.5) + 0.10 * (noise(h, w, 300, 120, rng) - 0.5)
    return to_image(ramp_rgb(np.clip(v, 0, 1), [(0, "#160806"), (0.35, "#2E120C"), (0.6, "#4A1F14"), (1, "#6E3420")]))


def table_wood(w, h, seed=9):
    """Top view of a dark table: horizontal planks, each with its own grain."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    plank = 230
    idx = (yy // plank).astype(int)
    shift = rng.uniform(0, 40, idx.max() + 1).astype(np.float32)[idx]
    tone = rng.uniform(-0.07, 0.07, idx.max() + 1).astype(np.float32)[idx]
    warp = noise(h, w, 24, 320, rng)
    rings = np.sin(yy * 0.12 + shift + 9.0 * warp)
    fibre = noise(h, w, 2, 120, rng)
    v = 0.40 + 0.15 * rings + 0.22 * (fibre - 0.5) + tone + 0.08 * (noise(h, w, 160, 400, rng) - 0.5)
    seam = np.exp(-((yy % plank) / 2.2) ** 2) + np.exp(-((plank - yy % plank) / 2.2) ** 2)
    v = v * (1 - 0.65 * seam)
    return to_image(ramp_rgb(np.clip(v, 0, 1), [(0, "#0D0604"), (0.4, "#26130B"), (0.65, "#3C1F12"), (1, "#5A3019")]))


def plaster(w, h, seed=2):
    rng = np.random.default_rng(seed)
    v = 0.5 + 0.5 * (noise(h, w, 40, 40, rng) - 0.5) + 0.3 * (noise(h, w, 4, 4, rng) - 0.5)
    return to_image(ramp_rgb(np.clip(v, 0, 1), [(0, "#07080B"), (0.5, "#0D0F14"), (1, "#151821")]))


# ------------------------------------------------------------------ the hallway (frame coordinates at rest)
DX0, DX1, DY0, DY1 = 1080, 1520, 96, 1000           # the door
DW, DH = DX1 - DX0, DY1 - DY0
FLOOR = DY1
F_ = 1500.0                                        # perspective focal length
KNOB = (1490, 600)
BTN = (1388, 600)                                  # the red button sits where the handle is
BOLT_Y = [200, 330, 460, 760, 880]
DOOR_IMG = door_wood(DW * 2, DH * 2)
WALL_IMG = plaster(1100, 640)
TABLE_IMG = table_wood(2600, 1500)


def ajar(t):
    """Door angle: a crack of light, opens by itself on «أن تفتحه بنفسك», closes after time resumes."""
    k_open = ramp(te(t), T_AJAR, T_AJAR + 2.4, bezier(0.3, 0, 0.2, 1))
    k_shut = ramp(t, T_RES + 0.5, T_RES + 1.8, bezier(0.5, 0, 0.3, 1))
    crack = math.radians(1.6) * (1 - k_shut)
    return crack + math.radians(15) * k_open * (1 - k_shut)


def door_matrix(phi):
    m = skia.Matrix.Translate(DX0, 548)
    m.preConcat(skia.Matrix.MakeAll(math.cos(phi), 0, 0, 0, 1, 0, math.sin(phi) / F_, 0, 1))
    m.preConcat(skia.Matrix.Translate(-DX0, -548))
    return m


def proj(x, y, phi):
    u, v = x - DX0, y - 548
    w = 1 + u * math.sin(phi) / F_
    return DX0 + u * math.cos(phi) / w, 548 + v / w


def light_col(t):
    """The light beyond the door: warm, then red with the message, cold while time stops."""
    c = mix_rgb(WARM, RED, ramp(t, T_MSG + 0.3, T_MSG + 1.4))
    return mix_rgb(c, COLD, ramp(t, T_SLOW, T_SLOW + 1.0) * (1 - ramp(t, T_RES, T_RES + 0.8)))


def gap_alpha(t):
    return 0.85 * (1 - 0.75 * ramp(t, T_RES + 1.2, T_RES + 2.2)) * (1 - ramp(t, STEPS[4], STEPS[4] + 2.0))


def hall_cam(t):
    """Rest (identity) for the dive, the steps and the way out; pushes in toward the button in between."""
    k_in = ramp(t, T_EYE_END, T_SLOW + 1.5, CAMERA)
    k_out = ramp(t, T_RES + 0.2, T_RES + 2.2, CAMERA)
    k = k_in * (1 - k_out)
    z = 1.0 + 0.24 * k + 0.06 * ramp(t, T_SLOW + 1.5, T_RES, bezier(0.4, 0, 0.6, 1)) * (1 - k_out)
    return z, lerp(960, 1190, k), lerp(540, 590, k)


def wall(c, t):
    c.drawRect(skia.Rect.MakeLTRB(-900, -700, 2900, FLOOR), paint(WALL))
    c.drawImageRect(WALL_IMG, skia.Rect.MakeLTRB(-900, -700, 2900, FLOOR))
    c.drawRect(skia.Rect.MakeLTRB(-900, -700, 2900, FLOOR), paint(shader=rad(1300, 420, 900, [(0, "#2A2228", 0.55), (1, WALL, 0.0)])))
    lc = light_col(t)
    c.drawRect(skia.Rect.MakeLTRB(-900, FLOOR, 2900, FLOOR + 700), paint(shader=lin((0, FLOOR), (0, FLOOR + 160), [(0, "#14100F", 1), (1, "#050405", 1)])))
    c.drawLine(-900, FLOOR, 2900, FLOOR, paint("#241B19", 1, stroke=1.2))
    # light under the door
    c.drawRect(skia.Rect.MakeLTRB(DX0 + 10, FLOOR - 3, DX1 - 4, FLOOR + 2), paint(lc, 0.55 * gap_alpha(t), blur=3))


def casing(c, t):
    """The door frame and the bolt keepers on the latch side."""
    pad = 30
    outer = skia.Rect.MakeLTRB(DX0 - pad, DY0 - pad, DX1 + pad, FLOOR)
    c.drawRect(skia.Rect.MakeLTRB(DX0 - pad - 14, DY0 - pad - 14, DX1 + pad + 14, FLOOR), paint("#000000", 0.55, blur=14))
    c.drawRect(outer, paint(shader=lin((DX0 - pad, 0), (DX1 + pad, 0), [(0, "#2B1710", 1), (0.5, CASE, 1), (1, "#2E1912", 1)])))
    c.drawRect(outer, paint("#4A2A1C", 0.8, stroke=2))
    c.drawRect(skia.Rect.MakeLTRB(DX0 - 6, DY0 - 6, DX1 + 6, FLOOR), paint("#050303", 1))
    for y in BOLT_Y:
        rrect(c, DX1 + 7, y - 16, 16, 32, 3, paint("#2A2D33", 1))
        c.drawRect(skia.Rect.MakeXYWH(DX1 + 10, y - 7, 10, 14), paint("#08090B", 1))


def beyond(c, t):
    lc = light_col(t)
    c.drawRect(skia.Rect.MakeLTRB(DX0, DY0, DX1, DY1), paint(shader=rad(DX1, 520, 700, [(0, lc, 1.0), (0.55, lc, 0.55), (1, "#120808", 1.0)])))


def door_body(c, t):
    """The door in its own (door-local = rest frame) coordinates."""
    c.drawImageRect(DOOR_IMG, skia.Rect.MakeLTRB(DX0, DY0, DX1, DY1))
    c.drawRect(skia.Rect.MakeLTRB(DX0, DY0, DX1, DY1), paint(shader=lin((0, DY0), (0, DY1), [(0, "#000000", 0.05), (0.7, "#000000", 0.25), (1, "#000000", 0.55)])))
    # panels: two tall above the lock rail, two below
    cols = [(DX0 + 52, DX0 + 200), (DX0 + 240, DX1 - 52)]
    rows = [(DY0 + 52, DY0 + 440), (DY0 + 560, DY1 - 112)]
    for x0, x1 in cols:
        for y0, y1 in rows:
            r = skia.Rect.MakeLTRB(x0, y0, x1, y1)
            c.drawRect(r, paint("#000000", 0.16))
            c.drawLine(x0, y0, x1, y0, paint("#000000", 0.6, stroke=5, cap="butt"))
            c.drawLine(x0, y0, x0, y1, paint("#000000", 0.5, stroke=5, cap="butt"))
            c.drawLine(x0, y1, x1, y1, paint("#C98A62", 0.16, stroke=3, cap="butt"))
            c.drawLine(x1, y0, x1, y1, paint("#C98A62", 0.12, stroke=3, cap="butt"))
            ir = skia.Rect.MakeLTRB(x0 + 18, y0 + 18, x1 - 18, y1 - 18)
            c.drawRect(ir, paint(shader=lin((x0, y0), (x1, y1), [(0, "#FFD8B0", 0.05), (1, "#000000", 0.18)])))
            c.drawRect(ir, paint("#000000", 0.35, stroke=1.5))
    c.drawLine(DX1 - 1.5, DY0, DX1 - 1.5, DY1, paint("#9A5A3A", 0.35, stroke=2))
    # brass knob and keyhole (the button covers them until «لا تضغط»)
    kx, ky = KNOB
    c.drawCircle(kx + 4, ky + 6, 22, paint("#000000", 0.5, blur=6))
    c.drawCircle(kx, ky, 20, paint(shader=rad(kx - 6, ky - 7, 26, [(0, "#F3D99A", 1), (0.5, BRASS, 1), (1, "#5E4318", 1)])))
    glint = math.exp(-max(0.0, t - T_LOCK) / 0.35) if t >= T_LOCK else 0.0
    rrect(c, kx - 11, ky + 38, 22, 62, 8, paint(shader=lin((kx - 11, 0), (kx + 11, 0), [(0, "#5E4318", 1), (0.5, "#9C7A3C", 1), (1, "#4A3412", 1)])))
    c.drawCircle(kx, ky + 60, 5, paint("#070505", 1))
    c.drawRect(skia.Rect.MakeXYWH(kx - 2, ky + 62, 4, 14), paint("#070505", 1))
    glow(c, kx, ky + 66, 60, GOLD, 0.5 * glint)
    red_button(c, t)
    # the icon of the current safe habit, drawn on the door
    door_icon(c, t)


def red_button(c, t):
    if t < T_EYE_END - 0.05:
        return
    gone = ramp(t, ICON_AT[0] + 0.4, ICON_AT[0] + 1.3)
    if gone >= 1:
        return
    struck = ramp(t, ICON_AT[0], ICON_AT[0] + 0.5)
    a = ramp(t, T_EYE_END - 0.05, T_EYE_END + 0.25) * (1 - gone)
    x, y = BTN
    pulse = 0.5 + 0.5 * math.sin(te(t) * 5)
    col = mix_rgb(RED, "#5A3B38", struck)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 132, y - 32, 264, 64), 32, 32), paint(RED, 0.35 * a * (1 - struck) * pulse, blur=14))
    rrect(c, x - 128, y - 29, 256, 58, 29, paint(col, a))
    text(c, "حدّث بياناتك الآن", x, y + 1, 25, "tajawal-b", FG, a)
    if struck > 0:
        c.drawLine(x - 140, y + 4, lerp(x - 140, x + 140, struck), y + 4 - 8 * struck, paint(FG, a, stroke=3))


# ------------------------------------------------------------------ the safe habits: an icon on the door, a bolt, a list
ROWS = ["لا تضغط على رابط مشبوه", "تحقّق من الجهة الرسمية بنفسك", "لا تشارك كلمة المرور ولا رمز التحقق",
        "لا تنشر ما لا تقبل أن يراه غريب", "إن ساومك أحد: لا تدفع، وبلّغ فورًا"]
ICON_C = (1290, 330)


def magnifier(c, x, y, k, k2, a):
    p = paint(TEAL, a, stroke=7)
    c.drawPath(partial(path([(x - 20 + 62 * math.cos(math.radians(d)), y - 20 + 62 * math.sin(math.radians(d))) for d in range(45, 406, 6)]), k), p)
    if k > 0.6:
        kk = (k - 0.6) / 0.4
        c.drawLine(x + 24, y + 24, lerp(x + 24, x + 74, kk), lerp(y + 24, y + 74, kk), paint(TEAL, a, stroke=10))
    if k2 > 0:
        c.drawPath(partial(path([(x - 48, y - 20), (x - 28, y + 2), (x + 8, y - 44)]), k2), paint(TEAL, a, stroke=7))


def pin_to_lock(c, x, y, k, k2, a):
    for i in range(4):
        cx = x - 105 + i * 70
        fade = 1 - k2 if i in (1, 2) else 1.0
        rrect(c, cx - 26, y - 26, 52, 52, 10, paint("#101216", 0.9 * a * k * fade))
        rrect(c, cx - 26, y - 26, 52, 52, 10, paint(TEAL, 0.55 * a * k * fade, stroke=2))
        c.drawCircle(cx, y, 7, paint(FG, a * k * fade))
    if k2 > 0:
        draw_icon(c, "lock", x, y - 6, 120, TEAL, k=k2, width=5.5, a=a)


def door_icon(c, t):
    x, y = ICON_C
    for i, ti in enumerate(ICON_AT):
        nxt = ICON_AT[i + 1] if i + 1 < len(ICON_AT) else T_LISTOUT
        if not (ti - 0.1 <= t <= nxt):
            continue
        k = ramp(t, ti, ti + 0.9)
        a = 1 - ramp(t, nxt - 0.35, nxt)
        glow(c, x, y, 170, TEAL, 0.12 * a * k)
        if i == 0:
            draw_icon(c, "link_off", x, y, 150, TEAL, k=k, width=5.5, a=a)
        elif i == 1:
            magnifier(c, x, y, k, ramp(t, ti + 1.1, ti + 1.6), a)
        elif i == 2:
            pin_to_lock(c, x, y, k, ramp(t, ti + 1.2, ti + 1.9), a)
        elif i == 3:
            draw_icon(c, "photo_off", x, y, 150, TEAL, k=k, width=5.5, a=a)
        else:
            draw_icon(c, "flag", x, y, 150, TEAL, k=k, width=5.5, a=a)


def bolts(c, t):
    """Each safe habit slides one bolt from the frame into the door (frame coordinates, door shut)."""
    for i, y in enumerate(BOLT_Y):
        tb = ICON_AT[i] + 0.6
        if t < tb - 0.3:
            continue
        k = ramp(t, tb - 0.3, tb + 0.1, bezier(0.6, 0, 0.2, 1))
        glint = math.exp(-(t - tb - 0.1) / 0.35) if t >= tb + 0.1 else 0.0
        if T_KNOCK2 <= t:
            glint = max(glint, 0.8 * math.exp(-(t - T_KNOCK2) / 0.4))
        bx = lerp(DX1 + 24, DX1 - 30, k)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx - 4, y - 10, 62, 20), 6, 6), paint(TEAL, 0.35 + 0.4 * glint, blur=10))
        rrect(c, bx, y - 6, 54, 12, 4, paint(mix_rgb("#1D6F66", TEAL, 0.6 + 0.4 * glint), 1))
        glow(c, DX1 + 2, y, 50, TEAL, 0.5 * glint)


def step_list(c, t):
    if t < STEPS[0] - 0.2 or t > T_LISTOUT + 0.7:
        return
    out = 1 - ramp(t, T_LISTOUT, T_LISTOUT + 0.6)
    xr = 950
    for i, (row, ts) in enumerate(zip(ROWS, STEPS)):
        if t < ts:
            break
        k = ramp(t, ts, ts + 0.6)
        active = i + 1 >= len(STEPS) or t < STEPS[i + 1]
        y = 300 + i * 96
        col = FG if active else mix_rgb(FG, MUT, ramp(t, STEPS[i + 1], STEPS[i + 1] + 0.5))
        text(c, f"0{i + 1}", xr, y + 2, 24, "mono-sb", TEAL, out * k, ax=1.0, rise=10 * (1 - k))
        text(c, disp(row), xr - 52, y, 38, "tajawal-m", col, out * k, ax=1.0, rise=10 * (1 - k))
    if t >= T_REPORT - 0.1:
        a = ramp(t, T_REPORT, T_REPORT + 0.6) * out
        x0, y0, w_, h_ = 330, 784, 620, 112
        rrect(c, x0, y0, w_, h_, 18, paint("#0E1214", 0.92 * a))
        rrect(c, x0, y0, w_, h_, 18, paint(TEAL, 0.6 * a, stroke=1.6))
        draw_icon(c, "shield", x0 + w_ - 52, y0 + h_ / 2, 62, TEAL, a=a, width=2.6)
        text(c, REPORT[0], x0 + w_ - 104, y0 + 36, 30, "tajawal-b", FG, a, ax=1.0)
        text(c, REPORT[1], x0 + w_ - 104, y0 + 78, 28, "tajawal-m", MUT, a, ax=1.0)


# ------------------------------------------------------------------ the message (left of the door)
def countdown(t):
    x = max(0.0, te(t) - T_MSG - 0.6)
    left = max(0, int(86399 - (x + 1.6 * x * x)))
    return f"{left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"


def message(c, t):
    if t < T_MSG or t > T_EYE + 0.05:
        return
    k = ramp(t, T_MSG, T_MSG + 0.6)
    x0, y0, w_, h_ = 190, 236 - 40 * (1 - k), 700, 520
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 + 8, y0 + 18, w_, h_), 30, 30), paint("#000000", 0.6 * k, blur=26))
    rrect(c, x0, y0, w_, h_, 30, paint(CARD, 0.97 * k))
    rrect(c, x0, y0, w_, h_, 30, paint("#2C2F38", k, stroke=1.4))
    xr = x0 + w_ - 40
    c.drawCircle(xr - 26, y0 + 62, 26, paint("#2A2C33", k))
    text(c, "؟", xr - 26, y0 + 62, 28, "tajawal-b", MUT, k)
    text(c, "مرسل غير معروف", xr - 70, y0 + 48, 32, "tajawal-b", FG, k, ax=1.0)
    text(c, "رسالة نصية · الآن", xr - 70, y0 + 84, 22, "tajawal", MUT, k, ax=1.0)
    c.drawLine(x0 + 30, y0 + 122, x0 + w_ - 30, y0 + 122, paint("#2C2F38", k, stroke=1.2))
    # «سيتم إيقاف صرف مكافأتك خلال 24 ساعة / لعدم تحديث بياناتك.»
    yl = y0 + 178
    parts = [("سيتم", "tajawal-m", FG), ("إيقاف صرف مكافأتك", "tajawal-b", RED), ("خلال 24 ساعة", "tajawal-m", FG)]
    x = xr
    sp = 9
    for s, fnt, col in parts:
        w = text_size(s, fnt, 31)[0]
        text(c, s, x, yl, 31, fnt, col, k, ax=1.0)
        if col == RED:
            ku = ramp(t, T_FEAR, T_FEAR + 0.7)
            if ku > 0:
                c.drawLine(x, yl + 26, x - w * ku, yl + 26, paint(RED, k, stroke=3))
        x -= w + sp
    text(c, "لعدم تحديث بياناتك.", xr, yl + 52, 31, "tajawal-m", FG, k, ax=1.0)
    text(c, "تنتهي المهلة خلال", xr, y0 + 318, 24, "tajawal", MUT, k, ax=1.0)
    text(c, countdown(t), x0 + 40, y0 + 318, 42, "mono-sb", "#F0645A", k, ax=0.0)
    c.drawLine(x0 + 30, y0 + 366, x0 + w_ - 30, y0 + 366, paint("#2C2F38", k, stroke=1.2))
    bx, by = x0 + w_ / 2, y0 + 444
    pulse = 0.5 + 0.5 * math.sin(t * 5)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx - 222, by - 38, 444, 76), 38, 38), paint(RED, 0.35 * k * pulse, blur=16))
    rrect(c, bx - 216, by - 35, 432, 70, 35, paint(RED, k))
    text(c, "حدّث بياناتك الآن", bx, by + 1, 31, "tajawal-b", FG, k)
    text(c, "محاكاة لرسالة احتيالية · لأغراض توعوية فقط", x0 + w_ / 2, y0 + h_ + 34, 21, "tajawal", MUT, 0.9 * k)


# ------------------------------------------------------------------ the finger (silhouette, rim-lit)
def finger_paths():
    a = skia.Path()
    a.moveTo(-32, 520)
    a.lineTo(-32, 34)
    a.arcTo(skia.Rect.MakeXYWH(-32, 2, 64, 64), 180, 180, False)
    a.lineTo(32, 240)
    a.quadTo(66, 210, 98, 240)
    a.lineTo(98, 520)
    n = skia.Path()
    n.moveTo(-19, 62)
    n.lineTo(-19, 32)
    n.arcTo(skia.Rect.MakeXYWH(-19, 13, 38, 38), 180, 180, False)
    n.lineTo(19, 62)
    n.quadTo(0, 70, -19, 62)
    return a, n


FINGER = finger_paths()
BTN_OPEN = proj(*BTN, math.radians(16.6))
TIP = (BTN_OPEN[0] - 40, BTN_OPEN[1] + 44)          # where the finger stops, short of the button


def finger(c, t):
    if t < T_FIN - 0.1 or t > T_RES + 1.6:
        return
    s = te(t)
    k = ramp(s, T_FIN, T_SLOW + TAU, bezier(0.2, 0.55, 0.25, 1))
    back = ramp(t, T_RES + 0.1, T_RES + 1.4, bezier(0.5, 0, 0.8, 0.5))
    tr = 1.0 * math.sin(s * 8.3) * math.sin(s * 1.9) * (1 - ramp(s, T_SLOW, T_SLOW + 1))
    x = lerp(TIP[0] - 380, TIP[0], k) - 300 * back + tr
    y = lerp(TIP[1] + 620, TIP[1], k) + 560 * back + tr * 0.6
    a_, n_ = FINGER
    c.save()
    c.translate(x, y)
    c.rotate(24)
    c.saveLayer(skia.Rect.MakeXYWH(-80, -40, 260, 620), None)
    c.drawPath(a_, paint("#000000", 0.55, blur=18))
    c.drawPath(a_, paint(shader=lin((-32, 0), (98, 0), [(0, "#151215", 1), (0.5, "#3A3337", 1), (1, "#6C6066", 1)])))
    c.drawPath(a_, paint(shader=lin((0, 0), (0, 420), [(0, "#000000", 0.0), (1, "#000000", 0.55)])))
    c.drawPath(a_, paint(shader=lin((98, 0), (-32, 0), [(0, "#F2DED0", 0.85), (0.4, "#F2DED0", 0.25), (1, "#F2DED0", 0.0)]), stroke=2.6))
    c.drawPath(n_, paint("#C8B4AA", 0.4, stroke=1.8))
    m = skia.Paint(Shader=lin((0, 260), (0, 560), [(0, "#000000", 1.0), (1, "#000000", 0.0)]))
    m.setBlendMode(skia.BlendMode.kDstIn)
    c.drawRect(skia.Rect.MakeXYWH(-80, -40, 260, 620), m)
    c.restore()
    c.restore()


# ------------------------------------------------------------------ dust in the light (it stops with time)
rng = np.random.default_rng(14)
DUST = rng.uniform(0, 1, (160, 4))


def dust(c, t):
    s = te(t)
    p = paint("#F2E2CC", 1.0)
    for x0, y0, sp, ph_ in DUST:
        y = 40 + ((y0 * 1000 - s * (5 + 9 * sp)) % 1000)
        x = 260 + x0 * 1560 + 12 * math.sin(s * 0.35 + ph_ * 9)
        a = 0.05 + 0.16 * (0.5 + 0.5 * math.sin(s * 1.1 + ph_ * 20))
        p.setAlphaf(a)
        c.drawCircle(x, y, 0.9 + 1.3 * sp, p)


def hall(c, t, use_cam=True):
    """The hallway with the door, in rest-frame coordinates (the hallway camera applied when asked)."""
    z, cx, cy = hall_cam(t) if use_cam else (1.0, 960, 540)
    knock = 0.0
    for tk in (T_KNOCK, T_KNOCK + 0.22, T_KNOCK2, T_KNOCK2 + 0.22):
        if tk <= t < tk + 0.18:
            knock = 1.8 * math.sin((t - tk) * 90) * (1 - (t - tk) / 0.18)
    with cam(c, z, cx, cy):
        wall(c, t)
        casing(c, t)
        phi = ajar(t)
        c.save()
        c.clipRect(skia.Rect.MakeLTRB(DX0, DY0, DX1, DY1), True)
        beyond(c, t)
        c.restore()
        # light spilling through the gap onto the floor
        gx = proj(DX1, DY1, phi)[0]
        kk = phi / math.radians(16.6)
        lc = light_col(t)
        if kk > 0.12:
            c.drawPath(path([(gx, FLOOR), (DX1, FLOOR), (DX1 + 560 * kk, FLOOR + 300), (gx + 80 * kk, FLOOR + 300)], True),
                       paint(shader=lin((0, FLOOR), (0, FLOOR + 260), [(0, lc, 0.32 * kk), (1, lc, 0.0)])))
        c.save()
        c.translate(knock, 0)
        c.concat(door_matrix(phi))
        door_body(c, t)
        c.restore()
        # the bright edge of the gap
        ga = gap_alpha(t)
        if ga > 0.01:
            x0, y0 = proj(DX1, DY0 + 4, phi)
            x1, y1 = proj(DX1, DY1 - 4, phi)
            c.drawLine(x0 + 2, y0, x1 + 2, y1, paint(lc, 0.5 * ga, stroke=14, blur=10))
            c.drawLine(x0 + 2, y0, x1 + 2, y1, paint(lc, ga, stroke=2.4))
        bolts(c, t)
        finger(c, t)
        dust(c, t)


# ------------------------------------------------------------------ the phone on the table (opening and closing)
SC = 0.70                                          # hallway → screen scale
ZE = 1 / SC                                        # camera zoom at which the screen is the hallway at rest
SCR = (-184, -394, 368, 788)                       # screen rect (phone-local)
SCR_C = (1300, 540)                                # hallway point at the centre of the screen


def table_cam(t):
    """(zoom, frame x of the phone centre, rotation). Into the screen at the start, back out at the end."""
    if t < T_PB0:
        za = lerp(0.78, 0.9, ramp(t, 0, T_DIVE0, bezier(0.3, 0, 0.5, 1)))
        ra = lerp(-14, -11, ramp(t, 0, T_DIVE0))
        k = ramp(t, T_DIVE0, T_DIVE1, CAMERA)
        return za * (ZE / za) ** k, lerp(960, SCR_C[0], k), lerp(ra, 0, k)
    k = ramp(t, T_PB0 + 0.3, T_PB0 + 2.0, CAMERA)
    return ZE * (0.86 / ZE) ** k, lerp(SCR_C[0], 960, k), lerp(0, -9, k)


def screen_rect_frame(t):
    z, fx, _ = table_cam(t)
    x, y, w, h = SCR
    return fx + x * z, 540 + y * z, w * z, h * z, 44 * z


def table(c, t):
    z, fx, rot = table_cam(t)
    c.save()
    c.translate(fx, 540)
    c.scale(z, z)
    c.drawImageRect(TABLE_IMG, skia.Rect.MakeXYWH(-1300, -750, 2600, 1500))
    c.drawRect(skia.Rect.MakeXYWH(-1300, -750, 2600, 1500), paint(shader=rad(40, -60, 1100, [(0, "#000000", 0.0), (0.6, "#000000", 0.35), (1, "#000000", 0.8)])))
    c.rotate(rot)
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-186, -388, 400, 820), 58, 58), paint("#000000", 0.75, blur=26))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-200, -410, 400, 820), 58, 58),
                paint(shader=lin((-200, -410), (200, 410), [(0, "#24262C", 1), (0.5, "#0E0F12", 1), (1, "#1A1C21", 1)])))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-200, -410, 400, 820), 58, 58), paint("#454952", 0.9, stroke=2.4))
    rrect(c, 199, -250, 5, 90, 2, paint("#2A2D33", 1))
    rrect(c, -204, -270, 5, 60, 2, paint("#2A2D33", 1))
    x, y, w, h = SCR
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 44, 44)
    c.save()
    c.clipRRect(rr, True)
    c.drawColor(C("#030304"))
    on = ramp(t, T_LIGHT, T_LIGHT + 0.7) * (1 - ramp(t, T_DIM, T_DIM + 0.8))
    if on > 0.003:
        c.save()
        c.scale(SC, SC)
        c.translate(-SCR_C[0], -SCR_C[1])
        hall(c, t, use_cam=False)
        c.restore()
        if on < 1:
            c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint("#030304", 1 - on))
    c.drawPath(path([(x, y + 150), (x + 170, y), (x + 270, y), (x, y + 390)], True),
               paint(shader=lin((x, y), (x + 220, y + 220), [(0, "#B9C3D6", 0.08), (1, "#B9C3D6", 0.0)])))
    rrect(c, -42, y + 14, 84, 24, 12, paint("#000000", 0.95))
    c.restore()
    c.restore()


def in_phone(t):
    """0 = the full hallway on screen; 1 = the phone on the table (clip from the screen rect to the frame)."""
    if t < T_PB0:
        return 1 - ramp(t, T_DIVE1, T_DIVE1 + 0.8, CAMERA)
    return ramp(t, T_PB0, T_PB0 + 0.7, CAMERA)


# ------------------------------------------------------------------ the eye: hurry
LASH = np.linspace(0.07, 0.93, 38)


def quad_pt(p0, c_, p1, s):
    return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * c_[0] + s * s * p1[0],
            (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * c_[1] + s * s * p1[1])


def eye(c, t):
    c.drawColor(C("#0A0405"))
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 520, 980, [(0, "#3E1612", 1), (0.6, "#1A0807", 1), (1, "#060203", 1)])))
    s = 1.0 + 0.07 * ramp(t, T_EYE, T_EYE_END, lambda x: x)
    c.save()
    c.translate(960, 520)
    c.scale(s, s)
    c.translate(-960, -520)
    o = ramp(t, T_EYE, T_EYE + 0.4)
    P0, P1 = (360, 520), (1560, 520)
    UC, LC = (960, 520 - 360 * o), (960, 520 + 300 * o)
    shape = skia.Path()
    shape.moveTo(*P0)
    shape.quadTo(*UC, *P1)
    shape.quadTo(*LC, *P0)
    shape.close()
    c.save()
    c.clipPath(shape, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect.MakeLTRB(300, 100, 1620, 900), paint(shader=rad(960, 540, 640, [(0, "#E7DAD4", 1), (0.6, "#C2A8A2", 1), (1, "#6E5250", 1)])))
    c.drawRect(skia.Rect.MakeLTRB(300, 100, 1620, 900), paint(shader=lin((0, 330), (0, 470), [(0, "#2A0C0A", 0.75), (1, "#2A0C0A", 0.0)])))
    ix, iy, ir = 960, 520, 172
    c.drawCircle(ix, iy, ir, paint(shader=rad(ix, iy, ir, [(0, "#D39A52", 1), (0.38, "#B07034", 1), (0.75, "#6A3A18", 1), (1, "#2E1709", 1)])))
    for i in range(150):
        a_ = i * math.tau / 150
        r0, r1 = 66, ir - 8
        col, al = ("#F0C281", 0.16) if i % 2 else ("#1E0E05", 0.25)
        c.drawLine(ix + r0 * math.cos(a_), iy + r0 * math.sin(a_), ix + r1 * math.cos(a_), iy + r1 * math.sin(a_), paint(col, al, stroke=1.6))
    sweep = 34 + 120 * ramp(t, T_EYE + 0.3, T_EYE_END, lambda x: x)
    wedge = skia.Path()
    wedge.moveTo(ix, iy)
    wedge.arcTo(skia.Rect.MakeXYWH(ix - ir + 6, iy - ir + 6, 2 * ir - 12, 2 * ir - 12), 150, sweep, False)
    wedge.close()
    c.drawPath(wedge, paint(RED, 0.62))
    c.drawCircle(ix, iy, 142, paint("#F6E9DC", 0.45, stroke=1.6))
    for i in range(60):
        a_ = i * math.tau / 60
        r0 = 124 if i % 5 == 0 else 132
        c.drawLine(ix + r0 * math.cos(a_), iy + r0 * math.sin(a_), ix + 142 * math.cos(a_), iy + 142 * math.sin(a_), paint("#F6E9DC", 0.5, stroke=1.4))
    c.drawCircle(ix, iy, ir, paint("#170A05", 0.85, stroke=9))
    x = t - T_EYE
    am = math.radians(-90 + 70 * x + 60 * x * x)
    ah = am / 12 + math.radians(-30)
    c.drawCircle(ix, iy, 62 + 5 * math.sin(t * 6), paint("#050202", 1))
    c.drawLine(ix, iy, ix + 128 * math.cos(am), iy + 128 * math.sin(am), paint("#F4ECE4", 0.95, stroke=3.2))
    c.drawLine(ix, iy, ix + 82 * math.cos(ah), iy + 82 * math.sin(ah), paint("#F4ECE4", 0.95, stroke=4.4))
    c.drawOval(skia.Rect.MakeXYWH(1018, 432, 52, 34), paint("#FFFFFF", 0.88, blur=1.5))
    c.drawCircle(905, 590, 7, paint("#FFFFFF", 0.35))
    c.restore()
    # lids and lashes
    up = skia.Path()
    up.moveTo(*P0)
    up.quadTo(*UC, *P1)
    c.drawPath(up, paint("#120706", 1, stroke=12))
    crease = skia.Path()
    crease.moveTo(420, 470)
    crease.quadTo(960, 520 - 470 * o, 1500, 470)
    c.drawPath(crease, paint("#2E110E", 0.65, stroke=4))
    lo = skia.Path()
    lo.moveTo(*P0)
    lo.quadTo(*LC, *P1)
    c.drawPath(lo, paint("#3A1A16", 0.85, stroke=4))
    for sv in LASH:
        px, py = quad_pt(P0, UC, P1, sv)
        dx, dy = (UC[0] - P0[0]) * (1 - sv) + (P1[0] - UC[0]) * sv, (UC[1] - P0[1]) * (1 - sv) + (P1[1] - UC[1]) * sv
        n = math.hypot(dx, dy) or 1
        nx, ny = dy / n, -dx / n
        if ny > 0:
            nx, ny = -nx, -ny
        ln = 16 + 18 * math.sin(math.pi * sv)
        lean = (sv - 0.5) * 0.9
        c.drawLine(px, py, px + (nx + lean) * ln, py + ny * ln, paint("#0E0605", 1, stroke=3))
    c.restore()


# ------------------------------------------------------------------ the key: awareness
STARS = np.random.default_rng(31).uniform(0, 1, (220, 4))
SPARK = np.random.default_rng(32).uniform(0, 1, (46, 4))


def key_shape():
    p = skia.Path()
    p.addCircle(-150, 0, 70)
    p.addCircle(-150, 0, 32, skia.PathDirection.kCCW)
    p.addRect(skia.Rect.MakeLTRB(-84, -12, 214, 12))
    p.addRect(skia.Rect.MakeLTRB(-96, -19, -80, 19))
    p.addRect(skia.Rect.MakeLTRB(148, 12, 172, 48))
    p.addRect(skia.Rect.MakeLTRB(188, 12, 210, 38))
    return p


KEY = key_shape()


def key_scene(c, t):
    c.drawColor(C("#020203"))
    p = paint("#FFFFFF", 1.0)
    for x0, y0, sz, ph_ in STARS:
        p.setAlphaf(0.12 + 0.5 * (0.5 + 0.5 * math.sin(t * (0.6 + sz) + ph_ * 30)) * sz)
        c.drawCircle(x0 * 1920, y0 * 1080, 0.6 + 1.4 * sz, p)
    a = ramp(t, T_KEY, T_KEY + 0.6)
    cx, cy = 960, 470
    glow(c, cx, cy, 420, GOLD, 0.2 * a)
    for x0, y0, sz, ph_ in SPARK:
        rr = 120 + 240 * x0
        ang = ph_ * math.tau + (t - T_KEY) * (0.15 + 0.2 * sz)
        yy = cy + rr * 0.5 * math.sin(ang) - 20 * (t - T_KEY) * sz
        p.setColor4f(C(GOLD, (0.25 + 0.5 * sz) * a * (0.5 + 0.5 * math.sin(t * 3 + ph_ * 9))))
        c.drawCircle(cx + rr * math.cos(ang), yy, 1.2 + 1.8 * sz, p)
    spin = math.cos(math.tau * ramp(t, T_TURN, T_TURN + 1.3, bezier(0.5, 0, 0.4, 1)))
    c.save()
    c.translate(cx, cy)
    c.rotate(-28 + 3 * math.sin((t - T_KEY) * 0.8))
    c.scale(spin if abs(spin) > 0.02 else math.copysign(0.02, spin or 1.0), 1.0)
    c.drawPath(KEY, paint(GOLD, 0.45 * a, blur=22))
    c.drawPath(KEY, paint(shader=lin((-220, -70), (220, 70), [(0, "#FFF0B8", a), (0.35, "#E2B962", a), (0.7, "#9B6F25", a), (1, "#E8C779", a)])))
    c.drawPath(KEY, paint("#6B4A15", 0.6 * a, stroke=2))
    c.drawLine(-80, -8, 210, -8, paint("#FFF6D6", 0.6 * a, stroke=2.4))
    c.restore()


def key_text(c, t):
    if t < T_KEY + 0.2:
        return
    a = 1 - ramp(t, END - 0.5, END)
    text(c, "لا تفتح الباب لكل طارق", 960, 180, 46, "tajawal-m", FG, 0.9 * a * ramp(t, T_KEY + 0.3, T_KEY + 1.0))
    s1, s2 = "وعيك…", "مفتاح أمانك."
    w1 = text_size(s1, "amiri-b", 92)[0]
    w2 = text_size(s2, "amiri-b", 92)[0]
    xr = 960 + (w1 + w2 + 30) / 2
    words(c, s1, xr - w1 / 2, 800, t, ph("l11", 0).at, 92, "amiri-b", "#EAD29A", a, stagger=0.2, fade=0.45, glow_=0.2)
    words(c, s2, xr - w1 - 30 - w2 / 2, 800, t, ph("l11", 1).at, 92, "amiri-b", GOLD, a, stagger=0.25, fade=0.5, glow_=0.25)


# ------------------------------------------------------------------ layers
def scene(c, t, p):
    c.drawColor(C(INK))
    a_key = ramp(t, T_KEY, T_KEY + 0.6)
    a_eye = ramp(t, T_EYE, T_EYE + 0.12) * (1 - ramp(t, T_EYE_END - 0.12, T_EYE_END))
    if a_key < 1 and a_eye < 1:
        ip = in_phone(t)
        if ip > 0.001:
            table(c, t)
        if ip < 0.999:
            x, y, w, h, r = screen_rect_frame(t)
            rx, ry, rw, rh = lerp(x, 0, 1 - ip), lerp(y, 0, 1 - ip), lerp(w, 1920, 1 - ip), lerp(h, 1080, 1 - ip)
            c.save()
            c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx, ry, rw, rh), r * ip, r * ip), True)
            hall(c, t)
            message(c, t)
            c.restore()
    for a_, fn in ((a_eye, eye), (a_key, key_scene)):
        if a_ <= 0.001:
            continue
        if a_ < 0.999:
            lp = skia.Paint()
            lp.setAlphaf(a_)
            c.saveLayer(None, lp)
            fn(c, t)
            c.restore()
        else:
            fn(c, t)
    if T_EYE - 0.02 <= t <= T_EYE + 0.25:                # a red flash on the cut
        c.drawRect(skia.Rect.MakeWH(1920, 1080), paint("#E03A2E", 0.22 * (1 - ramp(t, T_EYE, T_EYE + 0.25))))


f.sk(scene, 0, END + 0.05, z=0, opaque=True)


def freeze(canvas, t, p):
    """While time stops the colour drains to a cold grey."""
    k = ramp(t, T_SLOW, T_SLOW + 1.2) * (1 - ramp(t, T_RES, T_RES + 0.7))
    if k <= 0.003:
        return
    lum = canvas @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    cold = lum[..., None] * np.array([0.88, 0.94, 1.05], np.float32)
    canvas *= 1 - 0.88 * k
    canvas += cold * (0.88 * k)


f.draw(freeze, T_SLOW - 0.05, T_RES + 0.75, z=40)


def to_screen(x, y, t):
    z, cx, cy = hall_cam(t)
    return (x - cx) * z + 960, (y - cy) * z + 540


def overlay(c, t, p):
    """Above the freeze: the big lines, the gold line, the list, the closing words."""
    l5, l6 = L["l5"], L["l6"]
    if l5.at - 0.5 <= t <= T_RES + 0.6:
        k = ramp(t, l5.at - 0.5, l5.at + 0.2) * (1 - ramp(t, T_RES, T_RES + 0.6))
        c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=lin((0, 0), (1150, 0), [(0, "#000000", 0.8 * k), (0.62, "#000000", 0.5 * k), (1, "#000000", 0.0)])))
        a5 = 1 - ramp(t, l6.at - 0.7, l6.at - 0.2)
        words(c, "المحتال لا يخترق هاتفك دائمًا…", 520, 400, t, ph("l5", 0).at, 58, "tajawal-b", FG, a5, stagger=0.2, fade=0.45)
        s_a, s_b = "أحيانًا يحاول اختراق", "قرارك."
        wa = text_size(disp(s_a), "tajawal-b", 58)[0]
        wb = text_size(disp(s_b), "tajawal-b", 58)[0]
        xr = 520 + (wa + wb + 16) / 2
        words(c, s_a, xr - wa / 2, 490, t, ph("l5", 1).at, 58, "tajawal-b", FG, a5, stagger=0.22, fade=0.45)
        words(c, s_b, xr - wa - 16 - wb / 2, 490, t, ph("l5", 1).at + 0.66, 58, "tajawal-b", GOLD, a5, stagger=0.22, fade=0.45)
        a6 = 1 - ramp(t, T_RES, T_RES + 0.5)
        if t >= l6.at - 0.1:
            words(c, "تمهّل.", 520, 270, t, ph("l6", 0).at, 150, "amiri-b", GOLD, a6, stagger=0.2, fade=0.45, glow_=0.3)
            words(c, "هذه اللّحظة…", 520, 432, t, ph("l6", 1).at, 54, "tajawal-b", FG, a6, stagger=0.25, fade=0.45)
            words(c, "هي خطّ دفاعك الأوّل.", 520, 504, t, ph("l6", 2).at, 54, "tajawal-b", FG, a6, stagger=0.22, fade=0.45)
    if T_GLINE <= t <= T_RES + 0.8:
        gx0, gy0 = to_screen(*proj(*BTN, ajar(t)), t)
        gx1, gy1 = to_screen(*TIP, t)
        a = ramp(t, T_GLINE, T_GLINE + 0.5) * (1 - ramp(t, T_RES, T_RES + 0.8))
        mx, my = (gx0 + gx1) / 2, (gy0 + gy1) / 2 + 10
        kw = ramp(t, T_GWIDE, T_GWIDE + 1.4, bezier(0.5, 0, 0.2, 1))
        half = lerp(30, 1150, kw)
        c.drawLine(mx - half, my, mx + half, my, paint(shader=lin((mx - half, 0), (mx + half, 0),
                   [(0, GOLD, 0.0), (0.2, GOLD, a), (0.8, GOLD, a), (1, GOLD, 0.0)]), stroke=2.6))
        glow(c, mx, my, 60, GOLD, 0.6 * a)
    step_list(c, t)
    key_text(c, t)


f.sk(overlay, 0, END + 0.05, z=60)

# ------------------------------------------------------------------ storyboard frames
f.scene(1.6, "الهاتف على الطاولة", "هاتف بشاشة سوداء على طاولة خشبية في ضوء خافت")
f.scene(T_LIGHT + 0.9, "باب لا تراه", "تضيء الشاشة على باب خشبي موارب")
f.scene(T_DIVE1 + 1.2, "الباب", "تدخل الكاميرا الشاشة: باب خشبي في ممر مظلم، وخيط ضوء دافئ من شقه")
f.scene(T_FEAR + 0.9, "الرسالة", "رسالة من مرسل غير معروف: إيقاف صرف المكافأة، وعداد مهلة، وزر أحمر، والضوء يحمر")
f.scene(T_EYE + 1.4, "الاستعجال", "عين تتسع وساعة تدور في قزحيتها")
f.scene(T_AJAR + 2.2, "يفتحه بنفسه", "الزر الأحمر صار مقبض الباب، والباب ينفتح وحده على ضوء أحمر")
f.scene(ph("l5", 1).at + 1.4, "اختراق قرارك", "إصبع يقترب من الزر، والزمن يتباطأ واللون يبرد")
f.scene(T_GWIDE + 1.0, "تمهل", "يتوقف الزمن قبل اللمس، والمسافة بين الإصبع والزر خط ذهبي")
f.scene(ICON_AT[1] + 1.9, "مزلاج لكل خطوة", "الباب مغلق، والرابط مشطوب، وكل خطوة وقائية مزلاج فيروزي")
f.scene(ICON_AT[2] + 2.1, "رمز التحقق", "أربع خانات تصير قفلًا")
f.scene(T_REPORT + 0.9, "البلاغ", "خمسة مزاليج، وبطاقة البلاغ: كلنا أمن و330330")
f.scene(T_KNOCK2 + 0.3, "يطرق ولا يفتح له", "طرقة على الباب المغلق، والمزاليج تلمع")
f.scene(T_PB0 + 1.7, "العودة إلى الجيب", "تخرج الكاميرا من الشاشة إلى الهاتف على الطاولة")
f.scene(ph("l11", 1).at + 1.0, "وعيك مفتاح أمانك", "مفتاح ذهبي يدور في الظلام")

# ------------------------------------------------------------------ sound (no music)
f.amb(0.0, T_DIVE1 + 0.5, "room_tone", db=-41, fade=(1.0, 0.8))
f.sfx(T_LIGHT, "glass_tap", db=-31)
f.sfx(T_DIVE0 + 0.3, "whoosh", db=-34)
f.amb(T_DIVE1, T_SLOW, "room_tone:2", db=-43, fade=(0.8, 0.0))
f.sfx(T_KNOCK, "door_knock", db=-17)
f.sfx(T_MSG, "notif", db=-27)
f.sfx(T_MSG + 0.08, "vibrate:9", db=-30)
f.amb(T_MSG + 0.6, T_EYE_END + 1.6, "clock", db=-35, fade=(0.3, 0.8))
f.amb(T_FEAR - 1.0, T_SLOW, "heartbeat_slow", db=-34, fade=(1.2, 0.0))
f.sfx(T_EYE, "low_hit", db=-25)
f.sfx(T_EYE_END - 0.05, "whoosh:3", db=-35)
f.sfx(T_LOCK, "lock_click", db=-29)
f.sfx(T_AJAR, "door_creak", db=-23)
f.amb(T_AJAR + 0.4, T_SLOW, "hum", db=-40, fade=(1.0, 0.0))
f.sfx(T_SLOW, "projector_stop", db=-27)
f.silence(T_SLOW + 1.1, T_RES)
f.sfx(T_GLINE + 0.1, "glass_ring:25", db=-35)
f.sfx(T_RES - 0.1, "reverse_swell", db=-31)
f.sfx(T_RES + 1.0, "door_creak:12", db=-33)
f.amb(T_RES + 0.4, T_PB0 + 0.4, "room_tone:3", db=-44, fade=(1.0, 0.6))
for i, ti in enumerate(ICON_AT):
    f.sfx(ti + 0.4, f"lock_close:{62 + i}", db=-22)
f.sfx(T_REPORT + 0.05, "tap:45", db=-31)
f.sfx(T_KNOCK2, "door_knock:62", db=-16)
f.sfx(T_PB0 + 0.1, "whoosh:7", db=-34)
f.sfx(T_DIM, "lock_click:3", db=-30)
f.sfx(T_KEY + 0.2, "glass_ring:9", db=-33)
f.sfx(T_TURN, "lock_turn", db=-23)
f.silence(L["l11"].speechEnd + 0.2, END)

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(T_LIGHT - 1.4, "rise:80", db=-25)                              # the screen shows a door
f.sfx(T_LIGHT, "hit:70", db=-17)
f.sfx(T_DIVE0 + 0.1, "swoosh:81", db=-20)                            # into the screen
f.sfx(T_MSG + 0.25, "glitch:90", db=-21)                             # the message
f.sfx(T_FEAR, "pop:82", db=-21)                                      # «ما الّذي يخيفك»
f.sfx(T_EYE, "hit:71", db=-16)                                       # hurry: the eye
f.sfx(ph("l3", 2).at - 0.15, "hit:72", db=-17)                        # «إذا أقنعك أن تفتحه بنفسك»
f.sfx(T_SLOW, "boom:73", db=-12)                                     # time stops, then silence
f.sfx(T_RES, "hit:74", db=-16)                                       # time resumes
for i, ti in enumerate(ICON_AT):
    f.sfx(ti + 0.38, f"pop:{83 + i}", db=-21)                        # each safe habit
f.sfx(ph("l9", 1).at - 0.15, "hit:76", db=-17)                       # «فلا تدفع»
f.sfx(T_REPORT - 0.08, "hit:75", db=-16)                             # «وبلّغ فورًا»
f.sfx(T_PB0 - 0.1, "swoosh:91", db=-21)                              # back out of the screen
f.sfx(T_KEY - 1.4, "rise:92", db=-25)                                # the gold key
f.sfx(T_KEY + 0.2, "hit:77", db=-15)
f.sfx(ph("l11", 1).at - 0.15, "boom:78", db=-13)                     # «مفتاح أمانك»

f.finish()
