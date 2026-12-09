"""ARCHIVED (2026-12-09): the earlier noir rebuild of film 4, made when the vertical original was not in this
environment. Replaced by edit.py (the original recomposed horizontally). Kept, not used: running it would
overwrite films/film-4/out/. Its last render is in films/film-4/out/noir/ (git-ignored).

Film 4 (internal name; never shown on screen). Track 4: digital awareness.

Noir 2.5D: the phone stands in the dark like a door. A knock: a message about a stopped stipend. The
screen-door opens inward (a perspective hinge) on cold light and a shadow. A finger comes to the red
link; time stops before the touch, and the gap becomes a gold line: the first line of defence. Each
safe habit slides a bolt shut. The shadow comes back behind frosted glass, knocks, and leaves. A gold
key. All drawn in code (Skia + numpy): no images, no music.

    python3 edit.py --half --stills 9.8,27,38   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 39.5
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

INK, WALL, STEEL, COLD, RED, GOLD, FG, MUT = "#050507", "#090A0E", "#2C323D", "#C9D8EE", "#C9302C", "#D9B36C", "#EEF0F4", "#8A92A0"

f = Film("film-4", palette=dict(bg=INK, accent=GOLD, card_bg="#060608", end_bg="#050506"),
         watermark="white", hold=1.6, post=Post(grain=0.03, vignette=0.42))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end
REPORT = tuple(f.script["report"].split(" · "))    # («للإبلاغ: تطبيق «كلنا أمن»», «الرسائل الاحتيالية: 330330»)

# ------------------------------------------------------------------ geometry (world = design units)
DX, DY = 960, 520
BX0, BX1, BY0, BY1 = 760, 1160, 125, 915           # phone body (the door)
SX0, SX1, SY0, SY1 = 776, 1144, 141, 899           # screen (the door panel)
SW = SX1 - SX0
FLOOR = BY1
F_ = 1400.0                                        # perspective focal length

# ------------------------------------------------------------------ times
T_CASE = ph("l1", 0).at + 1.6                      # «بابًا لا تراه»: the door frame appears
T_KNOCK = ph("l1", 2).at + 0.85                    # «قد يطرقه…»
T_WAKE = T_KNOCK + 0.55
T_OPEN = L["l2"].at                                # the message opens
T_FEAR = ph("l2", 1).at + 1.7                      # «ما الذي يخيفك»: underline
T_COUNT = L["l3"].at + 0.1                         # urgency
T_LOCK0 = ph("l3", 1).at + 0.9                     # «لا يحتاج أن يكسر القفل»
T_AJAR = ph("l3", 2).at + 0.2                      # «أن تفتحه بنفسك»
T_DIVE = L["l3"].speechEnd + 0.05
T_STOP = ph("l6", 0).at                            # «تمهّل.»: time stops
T_GLINE = ph("l6", 1).at + 0.1                     # the gap glows
T_GWIDE = ph("l6", 2).at + 0.3                     # ...the first line of defence
T_RES = L["l7"].at - 0.25                          # time resumes
T_BOLTS = [ph("l7", 0).end - 0.3, ph("l7", 1).end - 0.6, ph("l8", 0).end - 0.6, ph("l8", 1).end - 0.6]
T_GLASS = L["l9"].at - 0.4                         # frosted glass, the shadow returns
T_HOLD_SH = ph("l9", 1).at                         # «فلا تدفع»
T_REPORT = ph("l9", 2).at
T_KNOCK2 = ph("l10", 0).at + 0.5
T_LEAVE = ph("l10", 1).at + 0.2
T_KEY = L["l11"].at
T_TURN = ph("l11", 1).at + 0.2


def te(t):
    """Story time: frozen between T_STOP and T_RES."""
    return t if t < T_STOP else (T_STOP if t < T_RES else t - (T_RES - T_STOP))


def ajar(t):
    """Door angle (radians): opens inward on «أن تفتحه بنفسك», closes after «لا تضغط»."""
    k = ramp(t, T_AJAR, T_AJAR + 2.4, bezier(0.3, 0, 0.2, 1)) * (1 - ramp(t, T_RES + 0.5, T_RES + 1.6, bezier(0.5, 0, 0.3, 1)))
    return math.radians(33) * k


def door_matrix(phi):
    m = skia.Matrix.Translate(SX0, DY)
    m.preConcat(skia.Matrix.MakeAll(math.cos(phi), 0, 0, 0, 1, 0, math.sin(phi) / F_, 0, 1))
    m.preConcat(skia.Matrix.Translate(-SX0, -DY))
    return m


def proj(x, y, phi):
    u, v = x - SX0, y - DY
    w = 1 + u * math.sin(phi) / F_
    return SX0 + u * math.cos(phi) / w, DY + v / w


PILL = (SX1 - 174, SY0 + 384)                       # the red link (the door handle)
PILL_AJ = proj(*PILL, math.radians(33))
TIP = (PILL_AJ[0] + 16, PILL_AJ[1] + 36)            # where the finger stops


# ------------------------------------------------------------------ camera
def camera(t):
    if t < T_DIVE - 0.2:
        k = ramp(t, 0, 11.0, bezier(0.3, 0, 0.5, 1))
        z = lerp(0.9, 1.0, k) + 0.12 * ramp(t, 11.0, T_DIVE, bezier(0.4, 0, 0.6, 1))
        return z, 960, 520
    zc = 1.0 + 0.12 * 1.0
    if t < T_RES:
        k = ramp(t, T_DIVE - 0.2, T_DIVE + 2.0, CAMERA)
        z = lerp(zc, 1.75, k) + 0.08 * ramp(te(t), T_DIVE + 2.0, T_STOP, bezier(0.4, 0, 0.6, 1))
        cx = lerp(960, PILL_AJ[0] - 200 / z, k)
        cy = lerp(520, PILL_AJ[1] - 70 / z, k)
        return z, cx, cy
    zs = 1.83
    k = ramp(t, T_RES + 0.2, T_RES + 2.4, CAMERA)
    z = lerp(zs, 1.0, k) + 0.05 * ramp(t, T_GLASS, T_KEY, bezier(0.4, 0, 0.6, 1)) - 0.04 * ramp(t, T_KEY, END, CAMERA)
    return z, lerp(PILL_AJ[0] - 200 / zs, 1160, k), lerp(PILL_AJ[1] - 70 / zs, 530, k)


def to_screen(x, y, t):
    z, cx, cy = camera(t)
    return (x - cx) * z + 960, (y - cy) * z + 540


# ------------------------------------------------------------------ the room
rng = np.random.default_rng(4)
DUST = rng.uniform(0, 1, (150, 4))


def room(c, t):
    c.drawRect(skia.Rect.MakeXYWH(-800, -600, 3600, FLOOR + 600), paint(WALL))
    c.drawRect(skia.Rect.MakeXYWH(-800, -600, 3600, FLOOR + 600), paint(shader=rad(960, 430, 820, [(0, "#1A1F2A", 0.75), (1, WALL, 0.0)])))
    c.drawRect(skia.Rect.MakeXYWH(-800, FLOOR, 3600, 900), paint(shader=lin((0, FLOOR), (0, FLOOR + 420), [(0, "#12141A", 1), (1, "#040405", 1)])))
    c.drawLine(-800, FLOOR, 2800, FLOOR, paint("#1E222B", 1, stroke=1.2))
    c.drawOval(skia.Rect.MakeXYWH(960 - 430, FLOOR - 40, 860, 110), paint(shader=rad(960, FLOOR + 10, 430, [(0, "#A9B9D3", 0.20), (1, "#A9B9D3", 0.0)])))
    # the overhead light: a cone with floating dust (frozen with time)
    cone = path([(900, -120), (1020, -120), (1420, FLOOR), (500, FLOOR)], True)
    c.drawPath(cone, paint(shader=lin((0, -120), (0, FLOOR), [(0, "#B8C8E2", 0.10), (1, "#B8C8E2", 0.015)])))
    s = te(t)
    p = paint("#DCE6F5", 1.0)
    for x0, y0, sp, ph_ in DUST:
        y = -100 + ((y0 * 1100 + s * (6 + 10 * sp)) % 1100)
        half = lerp(60, 460, (y + 120) / (FLOOR + 120))
        x = 960 + (x0 - 0.5) * 2 * half + 14 * math.sin(s * 0.4 + ph_ * 9)
        a = 0.10 + 0.22 * (0.5 + 0.5 * math.sin(s * 1.1 + ph_ * 20))
        p.setAlphaf(a)
        c.drawCircle(x, y, 1.1 + 1.4 * sp, p)


def casing(c, t):
    """The door frame around the phone: drawn on «a door you cannot see»."""
    k = ramp(t, T_CASE, T_CASE + 1.8, bezier(0.4, 0, 0.3, 1))
    if k <= 0:
        return
    gold = ramp(t, T_TURN + 0.5, T_TURN + 1.8)
    col = mix_rgb(STEEL, GOLD, gold)
    for pad, a in ((34, 0.9), (50, 0.45)):
        pth = path([(BX0 - pad, FLOOR), (BX0 - pad, BY0 - pad), (BX1 + pad, BY0 - pad), (BX1 + pad, FLOOR)])
        c.drawPath(partial(pth, k), paint(col, a * (1 + 0.4 * gold), stroke=2.2))
    c.drawLine(BX0 - 70, FLOOR, BX1 + 70, FLOOR, paint(col, 0.6 * k, stroke=2))


def phone_body(c, t):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(BX0, BY0 + 10, BX1, BY1 + 6), 58, 58), paint("#000000", 0.7, blur=22))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(BX0, BY0, BX1, BY1), 56, 56),
                paint(shader=lin((BX0, 0), (BX1, 0), [(0, "#15171C", 1), (0.5, "#0E1014", 1), (1, "#1A1D23", 1)])))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(BX0, BY0, BX1, BY1), 56, 56), paint("#3B414D", 0.9, stroke=2))
    c.drawLine(BX0 + 60, BY0 + 1.5, BX1 - 60, BY0 + 1.5, paint("#9FB0CC", 0.45, stroke=1.4))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(BX1 - 1, 300, 5, 86), 2, 2), paint("#2A2E36", 1))


# ------------------------------------------------------------------ what is behind the door
def beyond(c, t):
    """Cold light and a shadow standing in it (seen through the gap)."""
    c.drawRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), paint(shader=rad(1120, 420, 520, [(0, COLD, 1), (0.6, "#8496B5", 1), (1, "#3C4A63", 1)])))
    sh = skia.Path()
    sh.addCircle(1108, 352, 36)
    sh.moveTo(1030, SY1)
    sh.lineTo(1036, 470)
    sh.quadTo(1044, 420, 1108, 410)
    sh.quadTo(1172, 420, 1180, 470)
    sh.lineTo(1186, SY1)
    sh.close()
    c.drawPath(sh, paint("#07080B", 0.94, blur=4))


def spill(c, t, phi):
    """Light through the gap onto the floor, with the shadow's long shadow."""
    if phi <= 0.01:
        return
    gx = proj(SX1, SY1, phi)[0]
    k = phi / math.radians(33)
    c.drawPath(path([(gx, FLOOR), (SX1, FLOOR), (SX1 + 620 * k, FLOOR + 400), (gx + 60 * k, FLOOR + 400)], True),
               paint(shader=lin((0, FLOOR), (0, FLOOR + 330), [(0, COLD, 0.28 * k), (1, COLD, 0.0)])))
    c.drawPath(path([(1090, FLOOR), (1130, FLOOR), (1130 + 420 * k, FLOOR + 400), (1080 + 300 * k, FLOOR + 400)], True),
               paint("#040405", 0.75 * k, blur=6))
    c.drawLine(gx, SY0 + 6, gx, SY1 - 6, paint(COLD, 0.6 * k, stroke=2.2))


# ------------------------------------------------------------------ the screen (the door panel), in screen-local world coords
def countdown(t):
    x = max(0.0, te(t) - T_COUNT)
    left = int(7199 - (3 * x + 5 * x * x))
    return f"{left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"


def panel(c, t):
    on = ramp(t, T_WAKE, T_WAKE + 0.4)
    dim = 1 - 0.55 * ramp(t, T_RES + 1.6, T_RES + 2.6)
    glass = ramp(t, T_GLASS, T_GLASS + 1.2)
    rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), 42, 42)
    c.save()
    c.clipRRect(rr, True)
    c.drawColor(C("#040506"))
    # off: black glass and a reflection
    c.drawPath(path([(SX0, SY0 + 120), (SX0 + 140, SY0), (SX0 + 230, SY0), (SX0, SY0 + 330)], True),
               paint(shader=lin((SX0, SY0), (SX0 + 200, SY0 + 200), [(0, "#9FB0CC", 0.07), (1, "#9FB0CC", 0.0)])))
    if on > 0:
        a = on * dim * (1 - glass)
        c.drawRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), paint(shader=lin((0, SY0), (0, SY1), [(0, "#1B2436", a), (1, "#0B0E15", a)])))
        opened = ramp(t, T_OPEN, T_OPEN + 0.6)
        # lock screen: the time and a banner
        la = a * (1 - opened)
        text(c, "10:24", DX, SY0 + 210, 92, "tajawal-m", FG, 0.9 * la)
        text(c, "الأحد", DX, SY0 + 272, 26, "tajawal", MUT, 0.9 * la)
        kb = ramp(t, T_WAKE + 0.25, T_WAKE + 0.8, ENTER)
        by = lerp(SY0 - 120, SY0 + 330, kb)
        if la > 0 and kb > 0:
            rrect(c, SX0 + 16, by, SW - 32, 112, 22, paint("#D9DEE7", 0.16 * la))
            text(c, "رسالة نصية · الآن", SX1 - 36, by + 30, 19, "tajawal-m", MUT, la, ax=1.0)
            text(c, "عاجل: سيتم إيقاف صرف مكافأتك…", SX1 - 36, by + 72, 22, "tajawal-m", FG, la, ax=1.0)
        if opened > 0:
            oa = a * opened
            text(c, "05•• ••• ••37", DX, SY0 + 66, 26, "tajawal-m", FG, oa)
            text(c, "رقم غير محفوظ", DX, SY0 + 100, 18, "tajawal", MUT, oa)
            c.drawLine(SX0 + 20, SY0 + 128, SX1 - 20, SY0 + 128, paint("#2A3242", oa, stroke=1))
            rrect(c, SX1 - 334, SY0 + 168, 316, 360, 24, paint("#222B3B", oa))
            lines = ["عاجل: سيتم إيقاف صرف", "مكافأتك اليوم لوجود", "نقص في بياناتك."]
            for i, s in enumerate(lines):
                text(c, s, SX1 - 40, SY0 + 214 + i * 40, 25, "tajawal-m", FG, oa, ax=1.0)
            ku = ramp(t, T_FEAR, T_FEAR + 0.7)                       # what scares you, underlined
            if ku > 0:
                c.drawLine(SX1 - 40, SY0 + 234, SX1 - 40 - 140 * ku, SY0 + 234, paint(RED, oa, stroke=2.6))
                c.drawLine(SX1 - 40, SY0 + 274, SX1 - 40 - 120 * ku, SY0 + 274, paint(RED, oa, stroke=2.6))
            # the red link: the door handle
            gone = ramp(t, T_RES + 0.9, T_RES + 1.5)
            col = mix_rgb(RED, "#3D424C", gone)
            px, py = PILL
            rrect(c, px - 130, py - 29, 260, 58, 29, paint(col, oa))
            if gone < 1:
                c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(px - 134, py - 33, 268, 66), 33, 33),
                            paint(RED, 0.35 * oa * (1 - gone) * (0.5 + 0.5 * math.sin(te(t) * 5)), stroke=2))
            text(c, "حدّث بياناتك الآن", px, py + 1, 24, "tajawal-b", FG, oa)
            if gone > 0:
                c.drawLine(px - 140, py + 24, lerp(px - 140, px + 140, gone), lerp(py + 24, py - 24, gone), paint(FG, oa, stroke=3))
            if t >= T_COUNT:
                ca = oa * ramp(t, T_COUNT, T_COUNT + 0.4) * (1 - gone)
                text(c, "تنتهي المهلة خلال " + countdown(t), SX1 - 40, SY0 + 470, 21, "tajawal-m", "#E59A94", ca, ax=1.0)
    # frosted glass: the shadow returns, knocks, leaves
    if glass > 0:
        back = glass * (1 - ramp(t, T_LEAVE + 0.4, T_LEAVE + 2.4))
        c.drawRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), paint(shader=rad(DX, 430, 520, [(0, "#7F93B6", back), (1, "#1E2636", back * 0.9)])))
        kin = ramp(t, T_GLASS + 0.3, T_HOLD_SH, bezier(0.3, 0, 0.3, 1))
        kout = ramp(t, T_LEAVE, T_LEAVE + 2.0, bezier(0.5, 0, 0.8, 0.6))
        sc = lerp(0.62, 1.0, kin) * lerp(1.0, 0.55, kout)
        bl = lerp(26, 9, kin) + 20 * kout
        sa = back * kin * (1 - kout)
        if sa > 0.01:
            c.save()
            c.translate(DX + 10, SY1)
            c.scale(sc, sc)
            sh = skia.Path()
            sh.addCircle(0, -560, 62)
            sh.moveTo(-170, 0)
            sh.lineTo(-160, -380)
            sh.quadTo(-140, -470, 0, -478)
            sh.quadTo(140, -470, 160, -380)
            sh.lineTo(170, 0)
            sh.close()
            c.drawPath(sh, paint("#06070A", 0.85 * sa, blur=bl))
            if T_KNOCK2 - 0.4 <= t <= T_KNOCK2 + 1.2:             # a hand comes to the glass
                kk = ramp(t, T_KNOCK2 - 0.4, T_KNOCK2) * (1 - ramp(t, T_KNOCK2 + 0.7, T_KNOCK2 + 1.2))
                c.drawCircle(120, -330, 46, paint("#06070A", 0.8 * sa * kk, blur=bl * 0.8))
            c.restore()
        # frost texture
        c.drawRect(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), paint("#C8D3E6", 0.05 * back))
    c.restore()


def door(c, t):
    phi = ajar(t)
    shake = 0.0
    for tk in (T_KNOCK, T_KNOCK + 0.21, T_KNOCK2, T_KNOCK2 + 0.21):
        if tk <= t < tk + 0.18:
            shake = 1.6 * math.sin((t - tk) * 90) * (1 - (t - tk) / 0.18)
    if phi > 0.002:
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(SX0, SY0, SX1, SY1), 42, 42), True)
        beyond(c, t)
        c.restore()
    c.save()
    c.translate(shake, 0)
    c.concat(door_matrix(phi))
    panel(c, t)
    c.restore()
    spill(c, t, phi)


# ------------------------------------------------------------------ the bolts: each safe habit closes one
ROWS = [(300, "link_off", "لا تضغط الرابط"),
        (430, "office", "تحقّق من الجهة الرسمية"),
        (560, "key", "لا تشارك كلمة المرور ولا الرمز"),
        (690, "photo_off", "لا تنشر ما لا تقبل أن يراه غريب")]
COL_R = 1840


def bolts(c, t):
    if t < T_BOLTS[0] - 0.4:
        return
    gold = ramp(t, T_TURN + 0.8, T_TURN + 2.0)
    for (y, icon, label), tb in zip(ROWS, T_BOLTS):
        k = ramp(t, tb - 0.25, tb + 0.15, bezier(0.6, 0, 0.2, 1))
        if t < tb - 0.4:
            continue
        a = ramp(t, tb - 0.4, tb)
        col = mix_rgb(FG, GOLD, gold)
        # the bolt slides from the frame into the door
        bx = lerp(BX1 + 70, BX1 + 8, k)
        rrect(c, bx, y - 8, 56, 16, 4, paint(mix_rgb(STEEL, GOLD, 0.35 + 0.65 * gold), a))
        c.drawRect(skia.Rect.MakeXYWH(BX1 + 34, y - 18, 8, 36), paint("#3B414D", a))
        glint = math.exp(-max(0.0, t - tb - 0.12) / 0.25) if t >= tb + 0.12 else 0
        for tk in (T_KNOCK2, T_KNOCK2 + 0.21):
            if t >= tk:
                glint = max(glint, 0.7 * math.exp(-(t - tk) / 0.3))
        glow(c, BX1 + 20, y, 46, GOLD, 0.55 * glint * a)
        # its line, label and sign
        kl = ramp(t, tb, tb + 0.7)
        c.drawLine(BX1 + 140, y, lerp(BX1 + 140, COL_R - 590, kl), y, paint(STEEL, 0.9 * a, stroke=1.4))
        text(c, label, COL_R - 64, y, 34, "tajawal-m", col, a * kl, ax=1.0)
        draw_icon(c, icon, COL_R - 18, y, 54, col, k=kl, width=2.6, a=a)


def report_card(c, t):
    if t < T_REPORT - 0.1:
        return
    a = ramp(t, T_REPORT, T_REPORT + 0.6)
    x0, y0, w_, h_ = COL_R - 610, 764, 610, 112
    rrect(c, x0, y0, w_, h_, 18, paint("#11141A", 0.92 * a))
    rrect(c, x0, y0, w_, h_, 18, paint(GOLD, 0.55 * a, stroke=1.6))
    draw_icon(c, "shield", COL_R - 52, y0 + h_ / 2, 62, GOLD, a=a, width=2.6)
    text(c, REPORT[0], COL_R - 104, y0 + 36, 30, "tajawal-b", FG, a, ax=1.0)
    text(c, REPORT[1], COL_R - 104, y0 + 78, 28, "tajawal-m", MUT, a, ax=1.0)


# ------------------------------------------------------------------ the finger (silhouette, rim-lit)
def finger_paths():
    a = skia.Path()
    a.moveTo(-32, 460)
    a.lineTo(-32, 34)
    a.arcTo(skia.Rect.MakeXYWH(-32, 2, 64, 64), 180, 180, False)
    a.lineTo(32, 230)
    a.quadTo(66, 200, 98, 230)
    a.lineTo(98, 460)
    n = skia.Path()
    n.moveTo(-19, 62)
    n.lineTo(-19, 32)
    n.arcTo(skia.Rect.MakeXYWH(-19, 13, 38, 38), 180, 180, False)
    n.lineTo(19, 62)
    n.quadTo(0, 70, -19, 62)
    return a, n


FINGER = finger_paths()


def finger(c, t):
    if t < L["l5"].at - 0.4 or t > T_RES + 1.6:
        return
    s = te(t)
    k = ramp(s, L["l5"].at - 0.4, T_STOP, bezier(0.2, 0.55, 0.25, 1))
    back = ramp(t, T_RES + 0.1, T_RES + 1.4, bezier(0.5, 0, 0.8, 0.5))
    tr = 1.2 * math.sin(s * 8.3) * math.sin(s * 1.9) * ramp(s, T_STOP - 2.5, T_STOP - 0.6)
    x = lerp(TIP[0] + 430, TIP[0], k) + 300 * back + tr
    y = lerp(TIP[1] + 640, TIP[1], k) + 520 * back + tr * 0.6
    a_, n_ = FINGER
    c.save()
    c.translate(x, y)
    c.rotate(-26)
    c.saveLayer(skia.Rect.MakeXYWH(-80, -40, 260, 560), None)
    c.drawPath(a_, paint("#000000", 0.55, blur=18))
    c.drawPath(a_, paint("#08090B", 1.0))
    c.drawPath(a_, paint(shader=lin((-32, 0), (60, 0), [(0, "#C9D8EE", 0.55), (0.25, "#C9D8EE", 0.0), (1, "#C9D8EE", 0.0)]), stroke=2.2))
    c.drawPath(n_, paint("#9FB0CC", 0.25, stroke=1.6))
    m = skia.Paint(Shader=lin((0, 250), (0, 520), [(0, "#000000", 1.0), (1, "#000000", 0.0)]))
    m.setBlendMode(skia.BlendMode.kDstIn)
    c.drawRect(skia.Rect.MakeXYWH(-80, -40, 260, 560), m)
    c.restore()
    c.restore()


# ------------------------------------------------------------------ the gold key
def key(c, t):
    if t < T_KEY:
        return
    a = ramp(t, T_KEY, T_KEY + 0.5)
    kx = ramp(t, T_KEY, T_TURN, bezier(0.2, 0.6, 0.3, 1))
    kt = ramp(t, T_TURN, T_TURN + 0.6, bezier(0.5, 0, 0.3, 1))
    px, py = PILL
    x = lerp(px + 380, px + 64, kx)
    c.save()
    c.translate(x, py)
    c.scale(1.0, lerp(1.0, 0.18, kt) if kt < 0.5 else lerp(0.18, 1.0, (kt - 0.5) * 2) * 0.999 + 0.001)
    p = paint(GOLD, a, stroke=4.2)
    c.drawCircle(70, 0, 30, p)
    c.drawCircle(70, 0, 11, paint(GOLD, a * 0.8, stroke=2.6))
    c.drawLine(40, 0, -66, 0, p)
    c.drawLine(-66, 0, -66, 20, p)
    c.drawLine(-46, 0, -46, 15, p)
    c.restore()
    glow(c, x, py, 170, GOLD, 0.22 * a * (0.6 + 0.4 * ramp(t, T_TURN, T_TURN + 0.6)))
    # the keyhole where the red link was
    c.drawCircle(px - 20, py - 4, 9, paint(GOLD, 0.8 * a, stroke=2))
    c.drawLine(px - 20, py + 5, px - 20, py + 22, paint(GOLD, 0.8 * a, stroke=2.4))


# ------------------------------------------------------------------ layers
def scene(c, t, p):
    c.drawColor(C(INK))
    z, cx, cy = camera(t)
    dx, dy, dz = drift(te(t), 3, 0.045, 2)
    with cam(c, z * (1 + dz), cx + dx / z, cy + dy / z):
        room(c, t)
        casing(c, t)
        phone_body(c, t)
        door(c, t)
        bolts(c, t)
        report_card(c, t)
        key(c, t)
        finger(c, t)


f.sk(scene, 0, END + 0.05, z=0, opaque=True)


def freeze(canvas, t, p):
    """When time stops: the colour drains to a cold grey."""
    k = ramp(t, T_STOP, T_STOP + 0.35) * (1 - ramp(t, T_RES, T_RES + 0.6))
    if k <= 0.003:
        return
    lum = canvas @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    cold = lum[..., None] * np.array([0.86, 0.93, 1.06], np.float32)
    canvas *= 1 - 0.85 * k
    canvas += cold * (0.85 * k)


f.draw(freeze, T_STOP - 0.05, T_RES + 0.7, z=40)


def overlay(c, t, p):
    """Above the freeze: the gold line, the ripple, the big lines."""
    gx0, gy0 = to_screen(*PILL_AJ, t)
    gx1, gy1 = to_screen(*TIP, t)
    if T_STOP <= t <= T_STOP + 1.2:
        k = ramp(t, T_STOP, T_STOP + 1.2, ENTER)
        c.drawCircle(gx1, gy1, lerp(10, 220, k), paint("#E8EEF8", 0.5 * (1 - k), stroke=1.6))
    if T_GLINE <= t <= T_RES + 0.8:
        a = ramp(t, T_GLINE, T_GLINE + 0.5) * (1 - ramp(t, T_RES, T_RES + 0.8))
        mx, my = (gx0 + gx1) / 2 + 6, (gy0 + gy1) / 2 + 6
        kw = ramp(t, T_GWIDE, T_GWIDE + 1.4, bezier(0.5, 0, 0.2, 1))
        half = lerp(26, 1100, kw)
        c.drawLine(mx - half, my, mx + half, my, paint(shader=lin((mx - half, 0), (mx + half, 0),
                   [(0, GOLD, 0.0), (0.2, GOLD, a), (0.8, GOLD, a), (1, GOLD, 0.0)]), stroke=2.6))
        glow(c, mx, my, 60, GOLD, 0.6 * a)
    # big lines (left, over a scrim)
    l5, l6 = L["l5"], L["l6"]
    if l5.at - 0.5 <= t <= T_RES + 0.6:
        k = ramp(t, l5.at - 0.5, l5.at + 0.2) * (1 - ramp(t, T_RES, T_RES + 0.6))
        c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=lin((0, 0), (1080, 0), [(0, "#000000", 0.82 * k), (0.62, "#000000", 0.55 * k), (1, "#000000", 0.0)])))
        a5 = 1 - ramp(t, l6.at - 0.7, l6.at - 0.2)
        words(c, "المحتال لا يخترق هاتفك دائمًا…", 520, 380, t, ph("l5", 0).at, 58, "tajawal-b", FG, a5, stagger=0.2, fade=0.45)
        words(c, "أحيانًا يحاول اختراق قرارك.", 520, 470, t, ph("l5", 1).at, 58, "tajawal-b", FG, a5, stagger=0.22, fade=0.45)
        a6 = 1 - ramp(t, T_RES, T_RES + 0.5)
        if t >= l6.at - 0.1:
            words(c, "تمهّل.", 520, 300, t, ph("l6", 0).at, 104, "tajawal-b", GOLD, a6, stagger=0.2, fade=0.35)
            words(c, "هذه اللّحظة…", 520, 440, t, ph("l6", 1).at, 58, "tajawal-b", FG, a6, stagger=0.25, fade=0.45)
            words(c, "هي خطّ دفاعك الأوّل.", 520, 520, t, ph("l6", 2).at, 58, "tajawal-b", FG, a6, stagger=0.22, fade=0.45)
    l11 = L["l11"]
    if t >= l11.at - 0.2:
        a = 1 - ramp(t, END - 0.5, END)
        w1 = text_size("وعيك…", "tajawal-b", 66)[0]
        w2 = text_size("مفتاح أمانك.", "tajawal-b", 66)[0]
        xr = 960 + (w1 + w2 + 26) / 2
        words(c, "وعيك…", xr - w1 / 2, 990, t, ph("l11", 0).at, 66, "tajawal-b", FG, a, stagger=0.2, fade=0.45)
        words(c, "مفتاح أمانك.", xr - w1 - 26 - w2 / 2, 990, t, ph("l11", 1).at, 66, "tajawal-b", GOLD, a, stagger=0.25, fade=0.5)


f.sk(overlay, 0, END + 0.05, z=60)

# ------------------------------------------------------------------ storyboard frames
f.scene(1.2, "الظلام", "هاتف قائم في الظلام تحت مخروط ضوء وغبار")
f.scene(T_CASE + 2.0, "باب لا تراه", "إطار باب يُرسم حول الهاتف")
f.scene(T_WAKE + 1.0, "الطرق", "طرقتان، وتستيقظ الشاشة على إشعار")
f.scene(T_FEAR + 1.0, "ما الذي يخيفك", "الرسالة: إيقاف صرف المكافأة، والرابط الأحمر مقبض الباب")
f.scene(T_LOCK0 + 1.4, "الاستعجال", "عدّاد مهلة يتسارع")
f.scene(T_AJAR + 2.6, "الباب ينفتح", "الشاشة باب ينفتح إلى الداخل على ضوء بارد وظل")
f.scene(ph("l5", 1).end - 0.3, "اختراق قرارك", "إصبع يقترب من الرابط الأحمر")
f.scene(T_STOP + 1.2, "تمهّل", "يتوقف الزمن قبل اللمس: الغبار والعدّاد يتجمدان واللون يبرد")
f.scene(T_GWIDE + 1.6, "خط دفاعك الأول", "المسافة بين الإصبع والرابط تصير خطًّا ذهبيًّا يعبر الكادر")
f.scene(T_BOLTS[1] + 0.9, "القفل الأول والثاني", "الإصبع ينسحب والرابط يُشطب والباب يُغلق، وكل عادة آمنة مزلاج")
f.scene(T_BOLTS[3] + 0.6, "أربعة مزاليج", "لا تضغط، تحقّق، لا تشارك، لا تنشر")
f.scene(T_REPORT + 1.0, "الظل خلف الزجاج", "الظل يعود خلف زجاج مصنفر، وبطاقة البلاغ")
f.scene(T_KNOCK2 + 0.3, "يطرق", "الظل يطرق، والمزاليج تلمع ولا تتحرك")
f.scene(L["l11"].speechEnd + 0.5, "وعيك مفتاح أمانك", "مفتاح ذهبي يدور مكان الرابط، والإطار يصير ذهبيًّا")

# ------------------------------------------------------------------ sound (no music)
f.amb(0.0, T_STOP, "room_tone", db=-42, fade=(1.0, 0.0))
f.amb(0.0, T_STOP, "city_far:37", db=-46, fade=(2.0, 0.0))
f.sfx(T_CASE, "whoosh", db=-36)
f.sfx(T_KNOCK, "door_knock", db=-17)
f.sfx(T_WAKE + 0.2, "vibrate:9", db=-29)
f.sfx(T_OPEN + 0.05, "tap", db=-32)
f.amb(T_FEAR - 1.2, T_STOP, "heartbeat_slow", db=-35, fade=(1.5, 0.0))
f.amb(T_COUNT, T_AJAR + 0.4, "clock", db=-33, fade=(0.3, 0.6))
f.sfx(T_LOCK0, "lock_click", db=-30)
f.sfx(T_AJAR, "door_creak", db=-23)
f.amb(T_AJAR + 0.6, T_STOP, "wind_soft", db=-40, fade=(1.0, 0.0))
f.sfx(T_STOP - 0.02, "projector_stop", db=-28)            # everything winds down to nothing
f.silence(T_STOP + 0.35, T_RES)
f.sfx(T_GLINE + 0.1, "glass_ring:25", db=-36)
f.sfx(T_RES - 0.1, "reverse_swell", db=-31)
f.amb(T_RES + 0.2, T_GLASS + 0.5, "room_tone:2", db=-45, fade=(1.0, 1.0))
f.sfx(T_RES + 1.55, "door_creak:12", db=-34)
for i, tb in enumerate(T_BOLTS):
    f.sfx(tb - 0.2, f"lock_close:{62 + i}", db=-22)
f.amb(T_GLASS, T_KEY, "night_wind", db=-44, fade=(1.2, 1.2))
f.amb(T_GLASS + 0.3, T_HOLD_SH + 0.2, "footsteps", db=-31, fade=(0.6, 0.3))
f.sfx(T_REPORT + 0.05, "tap:45", db=-31)
f.sfx(T_KNOCK2, "door_knock:62", db=-16)
f.amb(T_LEAVE + 0.1, T_LEAVE + 2.2, "footsteps:12", db=-37, fade=(0.2, 1.5))
f.sfx(T_TURN, "lock_turn", db=-22)
f.sfx(T_TURN + 0.55, "lock_click:3", db=-26)
f.silence(L["l11"].speechEnd + 0.2, END)

f.finish()
