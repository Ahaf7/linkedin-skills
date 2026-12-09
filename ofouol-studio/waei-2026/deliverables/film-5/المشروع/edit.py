"""Film 5 «الحلقة الأضعف» (internal name; never shown on screen). Track 5: integrity.

Documentary data noir: #0A0A0F, gold and ice blue, IBM Plex Mono numbers, Cairo headings.
One metaphor that grows: the cold chain → one signature → the chain breaks → you are the next link.
Everything is drawn in code (Skia). Run:  python3 edit.py --half --stills 1,5,12   |   python3 edit.py --jobs 3
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

BG, GOLD, ICE, RED, FG, MUT = "#0A0A0F", "#D9B36C", "#9ED8F0", "#E0524A", "#EDEBE6", "#7D828E"
PAPER, INK, STEEL = "#E9E5DB", "#1E3A6E", "#8E96A3"

f = Film("film-5", palette=dict(bg=BG, accent=GOLD, card_bg="#0B0B10", end_bg="#0A0A0F"),
         watermark="white", hold=1.3, post=Post(grain=0.022, vignette=0.3))
L = f.L
f.no_caption |= {"l8", "l9"}          # their words are on screen as type/cards

T_B = L["l2"].at - 0.4                      # box → chain
T_C = L["l3"].at - 0.6                      # chain → form
T_E = L["l5"].at - 0.25                     # form → the sold signature
T_F = L["l6"].at - 0.2                      # consequences
T_G = L["l7"].at - 0.3                      # metal chain
T_SNAP = L["l7"].speechEnd + 0.18
T_H = L["l8"].at - 0.25                     # you
T_I = L["l9"].at - 0.25                     # practice
T_J = L["l10"].at - 0.3                     # the intact ring
END = f.body_end
ph = lambda k, i: L[k].ph[i]


def win(t, a, b, fi=0.5, fo=0.5):
    return env(t, a, b, fi, fo)


def layer(c, a):
    c.saveLayerAlpha(None, int(255 * clamp(a)))


# ------------------------------------------------------------------ background
def background(c, t):
    c.drawColor(C(BG))
    g = paint(ICE, 0.035, stroke=1)
    for x in range(0, 1921, 80):
        c.drawLine(x, 0, x, 1080, g)
    for y in range(0, 1081, 80):
        c.drawLine(0, y, 1920, y, g)
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 470, 900, [(0, "#1a1a24", 0.55), (1, BG, 0.0)])))


# ------------------------------------------------------------------ A: the box
def box(c, cx, cy, s, warn, a=1.0):
    w, h, d = 280 * s, 400 * s, 90 * s
    x0, y0 = cx - w / 2, cy - h / 2
    side = path([(x0, y0), (x0 - d, y0 - d * 0.55), (x0 - d, y0 + h - d * 0.55), (x0, y0 + h)], True)
    top = path([(x0, y0), (x0 + w, y0), (x0 + w - d, y0 - d * 0.55), (x0 - d, y0 - d * 0.55)], True)
    c.drawPath(side, paint("#c9c5bb", a))
    c.drawPath(top, paint("#f6f3ec", a))
    c.drawRect(skia.Rect.MakeXYWH(x0, y0, w, h), paint(shader=lin((x0, y0), (x0 + w, y0 + h),
                                                              [(0, "#f1eee6", a), (1, "#d8d3c8", a)])))
    c.drawRect(skia.Rect.MakeXYWH(x0, y0 + 40 * s, w, 70 * s), paint(ICE if warn < 0.5 else RED, a * 0.9))
    draw_icon(c, "pharmacy", cx, y0 + 175 * s, 70 * s, "#2b2f38", 1, 4, a)
    text(c, "دواء حساس للحرارة", cx, y0 + 270 * s, 30 * s, "plex-sb", "#2b2f38", a)
    # cold-chain indicator sticker
    ix, iy, r = cx, y0 + h - 55 * s, 26 * s
    col = mix_rgb(ICE, RED, warn)
    c.drawCircle(ix, iy, r, paint(col, a))
    draw_icon(c, "snow" if warn < 0.5 else "cross", ix, iy, 34 * s, "#0b0c10", 1, 3.2, a)
    if warn > 0:
        glow(c, ix, iy, r * 4.5, RED, 0.45 * warn * a * (0.75 + 0.25 * math.sin(t_now[0] * 7)))


t_now = [0.0]


def scene_box(c, t):
    k_out = ramp(t, T_B, T_B + 1.2, CAMERA)
    light_on = 1.0 if t < 1.0 else max(0.0, 1 - (t - 1.0) / 0.25)
    if 0.25 < t < 1.25:
        light_on *= 0.75 + 0.25 * (math.sin(t * 61) > -0.4)
    light_on *= ramp(t, 0.0, 0.35)
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(960, 300, 700, [(0, ICE, 0.22 * light_on), (1, ICE, 0)])))
    warm = ramp(t, 1.6, 3.0)
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(1250, 380, 900, [(0, GOLD, 0.10 * warm), (1, GOLD, 0)])))
    warn = ramp(t, ph("l1", 1).at + 1.4, ph("l1", 1).at + 2.2)
    z = lerp(1.0, 1.05, ramp(t, 0, T_B, CAMERA))
    s = lerp(1.25 * z, 0.30, k_out)
    cx = lerp(960, 300, k_out)
    cy = lerp(520, 500, k_out)
    box(c, cx, cy, s, warn, 1 - ramp(t, T_B + 0.7, T_B + 1.2))
    a_lab = win(t, 0.6, T_C, 0.8, 0.6)
    text(c, "سيناريو توعوي افتراضي", 96, 84, 30, "plex", MUT, a_lab, ax=0)
    a_w = win(t, ph("l1", 1).at + 2.0, T_B + 0.2, 0.5, 0.4)
    text(c, "تجاوز شروط التخزين المقرّرة", 960, 860, 34, "plex-m", RED, a_w)


# ------------------------------------------------------------------ B: the route
ST = [("pharmacy", "الصيدلية"), ("clipboard", "الاستلام"), ("truck", "الشاحنة المبرّدة"),
      ("warehouse", "المستودع"), ("port", "الميناء"), ("factory", "المصنع")]
SX = [1620 - i * 264 for i in range(6)]          # RTL: the eye starts at the pharmacy, on the right
SY = 500


def scene_route(c, t):
    k_draw = ramp(t, T_B + 0.4, T_B + 2.6, CAMERA)
    t_ph, t_rc, t_tr = ph("l2", 1).at, ph("l2", 2).at, ph("l2", 3).at
    # follow the inspection: open wide on the pharmacy side, drift with the scanner, then push into the
    # receiving desk for the form scene
    k_fol = ramp(t, t_ph - 0.6, t_tr + 1.2, CAMERA)
    fx = lerp(1180, 1040, k_fol)
    zoom = lerp(1.14, 1.9, ramp(t, T_C - 0.2, T_C + 1.0, CAMERA)) * lerp(1.0, 1.04, ramp(t, T_B, T_C, CAMERA))
    with cam(c, zoom, lerp(fx, SX[1], ramp(t, T_C - 0.2, T_C + 1.0, CAMERA)), SY + 20):
        x_end = lerp(SX[0], SX[-1], k_draw)
        c.drawLine(SX[0], SY, x_end, SY, paint(ICE, 0.55, stroke=2.5))
        # scanner
        if t > t_ph - 0.4:
            xs = SX[0] if t < t_rc - 0.25 else (lerp(SX[0], SX[1], ramp(t, t_rc - 0.3, t_rc)) if t < t_tr - 0.3
                                                else lerp(SX[1], SX[2], ramp(t, t_tr - 0.3, t_tr + 0.1)))
            a_sc = win(t, t_ph - 0.4, T_C + 0.2, 0.3, 0.4)
            c.drawRect(skia.Rect.MakeXYWH(xs - 3, SY - 190, 6, 380), paint(shader=lin((0, SY - 190), (0, SY + 190), [
                (0, ICE, 0), (0.5, ICE, 0.8 * a_sc), (1, ICE, 0)])))
            glow(c, xs, SY, 140, ICE, 0.25 * a_sc)
        for i, (ic, name) in enumerate(ST):
            reach = clamp((SX[i] - x_end + 40) / 80)
            if reach <= 0:
                continue
            bad = i == 2 and t > t_tr
            done = (i == 0 and t > t_ph) or (i == 1 and t > t_rc)
            col = RED if bad else (ICE if done or i < 3 else STEEL)
            dim = 0.45 if (t > t_tr + 0.4 and i > 2) else 1.0
            c.drawCircle(SX[i], SY, 58, paint(BG, 1))
            c.drawCircle(SX[i], SY, 58, paint(col, 0.9 * reach * dim, stroke=2.5))
            draw_icon(c, ic, SX[i], SY, 62, col, reach, 3.2, dim)
            text(c, name, SX[i], SY + 110, 30, "plex-m", FG, reach * dim)
            if done:
                k = ramp(t, t_ph if i == 0 else t_rc, (t_ph if i == 0 else t_rc) + 0.35)
                c.drawCircle(SX[i], SY - 98, 22, paint(ICE, 0.95 * k))
                draw_icon(c, "check", SX[i], SY - 98, 30, BG, k, 5)
            if bad:
                k = ramp(t, t_tr, t_tr + 0.35)
                c.drawCircle(SX[i], SY - 98, 22, paint(RED, 0.95 * k))
                draw_icon(c, "cross", SX[i], SY - 98, 28, BG, k, 5)
                pr = (t - t_tr) % 1.2 / 1.2
                c.drawCircle(SX[i], SY, 58 + 70 * pr, paint(RED, 0.6 * (1 - pr) * k, stroke=2))
                # outage counter and temperature trace
                kk = ramp(t, t_tr + 0.3, L["l2"].speechEnd - 0.2, bezier(0.3, 0, 0.6, 1))
                hrs = 6 * kk
                text(c, "انقطاع التبريد", SX[i], SY - 300, 32, "plex-m", RED, k)
                text(c, f"{int(hrs):02d}:{int((hrs % 1) * 60):02d}", SX[i], SY - 240, 56, "mono-sb", RED, k)
                gx0, gw, gy = SX[i] - 150, 300, SY - 170
                pts = []
                for j in range(61):
                    u = j / 60
                    v = 0.0 if u < 0.25 else (1.0 if u < 0.75 else 0.0)
                    v = 0.5 * (math.tanh((u - 0.25) * 40) - math.tanh((u - 0.75) * 40)) if True else v
                    pts.append((gx0 + gw * u, gy - 34 * v))
                c.drawPath(partial(path(pts), kk), paint(RED, 0.9 * k, stroke=2.5))


# ------------------------------------------------------------------ C/D: the receiving form
FX, FY, FW, FH = 760, 130, 720, 790
ROWS = [("درجة الحرارة أثناء النقل", "مطابق"), ("سجل جهاز التبريد", "مراجَع"), ("حالة الشحنة", "سليمة")]


def sig_path(x, y, s=1.0):
    pts = []
    for j in range(140):
        u = j / 139
        xx = x + (220 - 300 * u) * s
        yy = y + (-26 * math.sin(u * 19) * (1 - u * 0.5) - 18 * math.sin(u * 7 + 1) + 30 * u) * s
        pts.append((xx, yy))
    pts += [(x - 95 * s, y + 30 * s), (x + 150 * s, y + 12 * s)]
    p = skia.Path()
    p.moveTo(*pts[0])
    for i in range(1, len(pts) - 1, 2):
        p.quadTo(*pts[i], *pts[i + 1])
    return p


def scene_form(c, t):
    t_log, t_put, t_unread, t_sign = ph("l3", 0).at, ph("l3", 1).at, ph("l3", 2).at, ph("l3", 3).at
    t_env = L["l4"].at
    z = lerp(1.08, 1.0, ramp(t, T_C, T_C + 1.4, CAMERA))
    with cam(c, z, 960, 540):
        # paper
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(FX + 14, FY + 18, FW, FH), 10, 10), paint("#000000", 0.55, blur=18))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(FX, FY, FW, FH), 10, 10), paint(PAPER))
        xr = FX + FW - 56
        text(c, "نموذج استلام شحنة", xr, FY + 80, 42, "plex-b", "#1c1f26", 1, ax=1)
        text(c, "شحنة رقم 0417", xr, FY + 132, 30, "plex", "#5d6270", 1, ax=1)
        c.drawLine(FX + 50, FY + 172, FX + FW - 50, FY + 172, paint("#b9b4a8", 1, stroke=1.5))
        ticks = [t_unread + 0.25 + 0.28 * i for i in range(3)]
        for i, (lab, val) in enumerate(ROWS):
            yy = FY + 250 + i * 110
            text(c, lab, xr, yy, 32, "plex-m", "#1c1f26", 1, ax=1)
            bx = FX + 70
            c.drawRect(skia.Rect.MakeXYWH(bx, yy - 22, 44, 44), paint("#2b2f38", 1, stroke=2))
            k = ramp(t, ticks[i], ticks[i] + 0.2, bezier(0.2, 0, 0.8, 1))
            red = ramp(t, T_F + 0.25 + 0.2 * i, T_F + 0.6 + 0.2 * i)
            draw_icon(c, "check", bx + 22, yy, 58, mix_rgb(INK, RED, red), k, 5.5)
            text(c, val, bx + 70, yy, 30, "plex", "#2b2f38", ramp(t, ticks[i] + 0.05, ticks[i] + 0.3), ax=0)
        sy = FY + FH - 120
        c.drawLine(FX + 60, sy + 40, FX + FW - 60, sy + 40, paint("#2b2f38", 1, stroke=1.5))
        text(c, "توقيع موظف الاستلام", xr, sy + 80, 28, "plex", "#5d6270", 1, ax=1)
        ks = ramp(t, t_sign - 0.05, t_sign + 0.5, bezier(0.3, 0, 0.7, 1))
        c.drawPath(partial(sig_path(FX + 330, sy, 1.0), ks), paint(INK, 1, stroke=3.2))
        # the device log
        if t < t_unread + 1.0:
            k_in = ramp(t, t_log - 0.2, t_log + 0.6)
            k_put = ramp(t, t_put, t_put + 0.9, CAMERA)
            k_off = ramp(t, t_unread - 0.1, t_unread + 0.7, bezier(0.5, 0, 0.9, 0.4))
            lx = lerp(lerp(100, 210, k_in), FX - 120, k_put) - 900 * k_off
            ly = lerp(250, 300, k_put) + 160 * k_off
            c.save()
            c.translate(lx + 230, ly + 220)
            c.rotate(lerp(0, -4, k_put) - 12 * k_off)
            c.translate(-230, -220)
            a_ = k_in * (1 - k_off * 0.6)
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(10, 16, 460, 440), 8, 8), paint("#000000", 0.5 * a_, blur=16))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(0, 0, 460, 440), 8, 8), paint("#121520", a_))
            text(c, "سجل جهاز التبريد", 430, 50, 32, "plex-m", ICE, a_, ax=1)
            gx, gy, gw, gh = 40, 140, 380, 200
            c.drawLine(gx, gy + gh, gx + gw, gy + gh, paint(MUT, a_, stroke=1.5))
            for j, lab in enumerate(("00:00", "12:00", "24:00")):
                text(c, lab, gx + gw * j / 2, gy + gh + 34, 24, "mono", MUT, a_)
            kd = ramp(t, t_log, t_log + 1.8, bezier(0.3, 0, 0.6, 1))
            pts = []
            for j in range(121):
                u = j / 120
                v = 0.5 * (math.tanh((u - 0.42) * 50) - math.tanh((u - 0.67) * 50))
                pts.append((gx + gw * u, gy + gh * 0.72 - gh * 0.6 * v + 4 * math.sin(u * 40)))
            c.drawPath(partial(path(pts), kd), paint(ICE, a_, stroke=2.5))
            if kd > 0.6:
                text(c, "06:00 ساعات خارج النطاق", gx + gw * 0.545, gy - 18, 24, "plex", RED, a_ * ramp(kd, 0.6, 0.9))
                c.drawRect(skia.Rect.MakeXYWH(gx + gw * 0.42, gy, gw * 0.25, gh), paint(RED, 0.12 * a_))
            c.restore()
        # D: the envelope
        ke = ramp(t, t_env - 0.1, t_env + 0.9, CAMERA)
        if ke > 0:
            ex, ey = lerp(2150, FX + 250, ke), sy - 40          # clear of the caption band
            c.save()
            c.translate(ex, ey)
            c.rotate(lerp(-14, -6, ke))
            glow(c, 0, 0, 300, GOLD, 0.22 * ke)
            rrect(c, -150, -90, 300, 180, 8, paint(shader=lin((-150, -90), (150, 90), [(0, "#e8c983", 1), (1, "#a67f3c", 1)])))
            c.drawPath(path([(-150, -88), (0, 10), (150, -88)]), paint("#7d5f2b", 0.8, stroke=3))
            c.restore()


# ------------------------------------------------------------------ E: the sold signature
def scene_sold(c, t):
    t1, t2 = ph("l5", 0).at, ph("l5", 1).at
    k_gold = ramp(t, t2, t2 + 0.7)
    k_in = ramp(t, t2 + 0.9, t2 + 2.0, CAMERA)
    words(c, "لم يسرق ريالًا واحدًا…", 960, 250, t, t1, 84, "amiri-b", FG, stagger=0.2)
    words(c, "لكنّه باع توقيعه.", 960, 380, t, t2, 96, "amiri-b", mix_rgb(FG, GOLD, k_gold), stagger=0.22)
    ex, ey = 960, 760
    glow(c, ex, ey - 20, 420, GOLD, 0.16 + 0.2 * k_gold)
    rrect(c, ex - 190, ey - 110, 380, 220, 10, paint(shader=lin((ex - 190, ey - 110), (ex + 190, ey + 110),
                                                                 [(0, "#e8c983", 1), (1, "#9b7536", 1)])))
    c.drawPath(path([(ex - 190, ey - 108), (ex, ey + 12), (ex + 190, ey - 108)]), paint("#6f5425", 0.9, stroke=3.5))
    s = lerp(1.25, 0.45, k_in)
    sx, sy = lerp(960 + 40, ex + 20, k_in), lerp(600, ey - 40, k_in)
    col = mix_rgb(INK, GOLD, k_gold)
    c.drawPath(sig_path(sx - 30 * s, sy, s), paint(col, 1 - 0.85 * ramp(t, t2 + 1.7, t2 + 2.2), stroke=4 * s + 1))


# ------------------------------------------------------------------ F: consequences
CN = [("truck", "الشحنة", 1180), ("person", "المريض", 780), ("coins", "الموارد العامة", 380)]


def scene_cost(c, t):
    t1 = ph("l6", 1).at
    ex, ey = 1600, 540
    rrect(c, ex - 120, ey - 70, 240, 140, 8, paint(shader=lin((ex - 120, ey - 70), (ex + 120, ey + 70),
                                                              [(0, "#e8c983", 1), (1, "#9b7536", 1)])))
    c.drawPath(path([(ex - 120, ey - 68), (ex, ey + 8), (ex + 120, ey - 68)]), paint("#6f5425", 0.9, stroke=3))
    text(c, "توقيع", ex, ey + 120, 30, "plex", MUT, 1)
    prev = ex - 130
    for i, (ic, lab, x) in enumerate(CN):
        ts = t1 + 0.55 * i
        k = ramp(t, ts - 0.4, ts + 0.3, CAMERA)
        if k <= 0:
            continue
        c.drawLine(prev, ey, lerp(prev, x + 80, k), ey, paint(RED, 0.8, stroke=2.5))
        kk = ramp(t, ts, ts + 0.5)
        c.drawCircle(x, ey, 70, paint(BG, 1))
        c.drawCircle(x, ey, 70, paint(RED, 0.9 * kk, stroke=2.5))
        draw_icon(c, ic, x, ey, 72, RED, kk, 3.4)
        text(c, lab, x, ey + 125, 32, "plex-m", FG, kk)
        glow(c, x, ey, 220, RED, 0.12 * kk)
        prev = x - 80


# ------------------------------------------------------------------ G: the metal chain
NL = 13
LX = [120 + i * 140 for i in range(NL)]
HOT = 6


def link(c, x, y, i, heat, cracks, a=1.0, rot=0.0):
    face = i % 2 == 0
    c.save()
    c.translate(x, y)
    if rot:
        c.rotate(rot)
    col0 = mix_rgb("#c9d0da", "#ff8a4c", heat)
    col1 = mix_rgb("#4a515c", "#b3261e", heat)
    if face:
        sh = lin((0, -48), (0, 48), [(0, col0, a), (0.5, mix_rgb(col0, col1, 0.5), a), (1, col1, a)])
        p = paint(stroke=16, shader=sh, a=a)
        rrect(c, -88, -46, 176, 92, 46, p)
        if heat > 0:
            glow(c, 0, 0, 190, "#ff6a3d", 0.35 * heat * a)
        if cracks > 0:
            cr = path([(-20, -54), (-8, -40), (-16, -30), (-4, -20)])
            cr2 = path([(16, 54), (6, 42), (14, 32), (2, 22)])
            pc = paint("#1a0a08", a, stroke=3)
            c.drawPath(partial(cr, cracks), pc)
            c.drawPath(partial(cr2, cracks), pc)
    else:
        sh = lin((0, -12), (0, 12), [(0, col0, a), (1, col1, a)])
        rrect(c, -86, -11, 172, 22, 11, paint(shader=sh, a=a))
    c.restore()


def scene_chain(c, t):
    t_rule, t_weak = ph("l7", 1).at, ph("l7", 2).at
    heat = ramp(t, t_rule + 0.3, t_weak + 0.8)
    cracks = ramp(t, t_weak + 0.2, T_SNAP - 0.05)
    shake = 2.2 * heat * math.sin(t * 53) if t < T_SNAP else 0.0
    z = lerp(1.0, 1.12, ramp(t, T_G, T_SNAP, CAMERA))
    with cam(c, z, 960, 540):
        c.drawRect(skia.Rect.MakeXYWH(0, 380, 1920, 320), paint(shader=rad(960, 540, 900, [(0, ICE, 0.08), (1, ICE, 0)])))
        if t < T_SNAP:
            for i, x in enumerate(LX):
                if i % 2 == 1:
                    link(c, x, 540 + shake * (1 if i % 3 else -1), i, heat if i == HOT else 0, 0)
            for i, x in enumerate(LX):
                if i % 2 == 0:
                    link(c, x, 540 + shake, i, heat if i == HOT else 0, cracks if i == HOT else 0)
            text(c, "قوة السلسلة = قوة أضعف حلقاتها", 960, 250, 54, "cairo", FG, win(t, t_rule, T_SNAP + 0.1, 0.5, 0.15))
        else:
            tau = t - T_SNAP
            slow = tau * 0.35 if tau < 0.6 else 0.21 + (tau - 0.6)
            ang = 24 * (1 - math.exp(-slow * 2.2)) + 5 * math.exp(-slow * 1.2) * math.sin(slow * 6)
            for side, rng_, pivot, sgn in (("L", range(0, HOT), (LX[0] - 140, 540), 1), ("R", range(HOT + 1, NL), (LX[-1] + 140, 540), -1)):
                c.save()
                c.translate(*pivot)
                c.rotate(sgn * ang)
                c.translate(-pivot[0], -pivot[1])
                for i in rng_:
                    if i % 2 == 1:
                        link(c, LX[i], 540, i, 0, 0)
                for i in rng_:
                    if i % 2 == 0:
                        link(c, LX[i], 540, i, 0, 0)
                c.restore()
            fall = 900 * slow * slow
            for dx, rot in ((-46, -1), (46, 1)):
                c.save()
                c.translate(LX[HOT] + dx + 60 * slow * (1 if dx > 0 else -1), 540 + fall)
                c.rotate(rot * 140 * slow)
                c.clipRect(skia.Rect.MakeXYWH(-100 if dx < 0 else 0, -60, 100, 120))
                c.translate(-dx, 0)
                link(c, 0, 0, HOT, 1 - ramp(tau, 0, 1.5), 1, 1.0)
                c.restore()
            flash = math.exp(-tau / 0.08)
            glow(c, LX[HOT], 540, 420, "#ffd2a8", 0.7 * flash)


# ------------------------------------------------------------------ H: you are the next link
HN = [("warehouse", "مستودع", 1500, 470), ("port", "منفذ", 1120, 640), ("hospital", "مستشفى", 760, 470), ("office", "مكتب", 400, 640)]


def scene_you(c, t):
    t_q1, t_q2 = ph("l8", 1).at, ph("l8", 3).at
    t_strike = ph("l8", 1).end + 0.1
    for i, (ic, lab, x, y) in enumerate(HN):
        k = ramp(t, T_H + 0.2 + 0.25 * i, T_H + 0.9 + 0.25 * i)
        if i:
            px, py = HN[i - 1][2], HN[i - 1][3]
            c.drawLine(px, py, x, y, paint(MUT, 0.35 * k, stroke=2))
        c.drawCircle(x, y, 62, paint(BG, 1))
        c.drawCircle(x, y, 62, paint(MUT, 0.8 * k, stroke=2))
        draw_icon(c, ic, x, y, 62, MUT, k, 3)
        text(c, lab, x, y + 112, 30, "plex-m", FG, 0.85 * k)
    # the gold dot travels the chain
    u = ramp(t, T_H + 0.8, t_q2 + 1.6, CAMERA) * 3
    i0 = min(2, int(u))
    fr = u - i0
    dx = lerp(HN[i0][2], HN[i0 + 1][2], fr)
    dy = lerp(HN[i0][3], HN[i0 + 1][3], fr)
    ka = ramp(t, T_H + 0.5, T_H + 1.1)
    glow(c, dx, dy, 120, GOLD, 0.5 * ka)
    c.drawCircle(dx, dy, 14, paint(GOLD, ka))
    text(c, "أنت", dx, dy - 52, 34, "cairo", GOLD, ka)
    if t > t_q2:
        for j in range(3):
            pr = ((t - t_q2) * 0.7 + j / 3) % 1
            c.drawCircle(dx, dy, 20 + 260 * pr, paint(GOLD, 0.5 * (1 - pr) * ramp(t, t_q2, t_q2 + 0.4), stroke=2))
    a0 = win(t, L["l8"].at, t_q1 - 0.1, 0.4, 0.3)
    words(c, "وغدًا ستكون أنت حلقة", 960, 200, t, L["l8"].at, 68, "amiri-b", FG, a=a0)
    a1 = win(t, t_q1, t_q2 - 0.05, 0.4, 0.35)
    text(c, "هل يراني أحد؟", 960, 200, 76, "cairo", MUT, a1)
    ks = ramp(t, t_strike, t_strike + 0.35)
    if ks > 0 and a1 > 0:
        w_, _ = text_size("هل يراني أحد؟", "cairo", 76)
        c.drawLine(960 + w_ / 2 + 10, 205, 960 + w_ / 2 + 10 - (w_ + 20) * ks, 205, paint(RED, a1, stroke=5))
    text(c, "ماذا سيحدث بعدي؟", 960, 200, 88, "cairo-xb", GOLD, ramp(t, t_q2, t_q2 + 0.5), rise=10 * (1 - ramp(t, t_q2, t_q2 + 0.5)))


# ------------------------------------------------------------------ I: practice
CARDS = [("doc_eye", "لا توقّع إلّا على ما تراه", 1500), ("no_envelope", "لا تقبل هديّة تشتري قرارك", 1140),
         ("shield", "أبلغ عبر القنوات الرسميّة", 780), ("coins", "المال العامّ أمانة الجميع", 420)]


def scene_practice(c, t):
    text(c, "كن شفّافًا", 960, 210, 80, "cairo-xb", GOLD, ramp(t, ph("l9", 0).at, ph("l9", 0).at + 0.5))
    for i, (ic, lab, x) in enumerate(CARDS):
        ts = ph("l9", i + 1).at if i < 3 else ph("l9", 4).at
        k = ramp(t, ts - 0.1, ts + 0.6)
        if k <= 0:
            continue
        y = 520 + 20 * (1 - k)
        rrect(c, x - 160, y - 150, 320, 300, 18, paint("#12131a", k))
        rrect(c, x - 160, y - 150, 320, 300, 18, paint(GOLD, 0.55 * k, stroke=1.6))
        draw_icon(c, ic, x, y - 45, 110, GOLD, ramp(t, ts, ts + 1.0), 3.2)
        lab2 = lab.replace(" على", "\nعلى").replace(" تشتري", "\nتشتري").replace(" القنوات", "\nالقنوات").replace(" أمانة", "\nأمانة")
        text(c, lab2, x, y + 85, 30, "plex-m", FG, k, line_gap=1.45)
    kr = ramp(t, ph("l9", 3).at + 0.3, ph("l9", 3).at + 0.9)
    if kr > 0:
        msg = f.script["report"]
        w_, _ = text_size(msg, "plex-m", 32)
        rrect(c, 960 - w_ / 2 - 36, 820 - 34, w_ + 72, 68, 34, paint("#12131a", kr))
        rrect(c, 960 - w_ / 2 - 36, 820 - 34, w_ + 72, 68, 34, paint(GOLD, 0.8 * kr, stroke=1.6))
        text(c, msg, 960, 822, 32, "plex-m", FG, kr)


# ------------------------------------------------------------------ J: the ring that does not break
def scene_ring(c, t):
    k = ramp(t, T_J, T_J + 1.2)
    cx, cy, r = 960, 430, 120
    glow(c, cx, cy, 420, GOLD, 0.22 * k)
    c.save()
    c.translate(cx, cy)
    c.scale(1.0, 0.92)
    sh = skia.GradientShader.MakeSweep(0, 0, [C("#f3dc9f", k), C("#9a7432", k), C("#e9c57a", k), C("#7d5c26", k), C("#f3dc9f", k)])
    p = paint(stroke=30, shader=sh, a=k)
    c.rotate(t * 8)
    c.drawCircle(0, 0, r, p)
    c.drawArc(skia.Rect.MakeXYWH(-r, -r, 2 * r, 2 * r), -120, 50, False, paint("#fff4d6", 0.5 * k, stroke=6))
    c.restore()
    words(c, "النّزاهة… ألّا تنكسر.", 960, 760, t, ph("l10", 0).at, 100, "amiri-b", FG, stagger=0.35, fade=0.6)
    k2 = ramp(t, L["l10"].speechEnd + 0.25, L["l10"].speechEnd + 0.9)
    text(c, "للإبلاغ عن الفساد: نزاهة · 980", 960, 880, 34, "plex-m", GOLD, k2)


# ------------------------------------------------------------------ master
def master(c, t, p):
    t_now[0] = t
    background(c, t)
    scenes = [(scene_box, 0, T_B + 1.3, 0.0, 0.0), (scene_route, T_B + 0.3, T_C + 1.0, 0.4, 0.6),
              (scene_form, T_C + 0.6, T_E + 0.2, 0.6, 0.45), (scene_sold, T_E, T_F + 0.2, 0.45, 0.4),
              (scene_cost, T_F, T_G + 0.2, 0.4, 0.5), (scene_chain, T_G, T_H + 0.1, 0.6, 0.35),
              (scene_you, T_H, T_I + 0.2, 0.6, 0.45), (scene_practice, T_I, T_J + 0.2, 0.5, 0.5),
              (scene_ring, T_J, END + 0.5, 0.6, 0.0)]
    for fn, a, b, fi, fo in scenes:
        if a <= t <= b:
            al = env(t, a, b, fi, fo) if (fi or fo) else 1.0
            if al >= 0.999:
                fn(c, t)
            else:
                layer(c, al)
                fn(c, t)
                c.restore()
    if T_SNAP - 0.05 < t < T_H:          # the silence after the break: almost black
        k = ramp(t, T_SNAP + 0.9, T_H - 0.1) * (1 - ramp(t, T_H - 0.35, T_H))
        c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(BG, 0.55 * k))


f.sk(master, 0, END + 0.05, z=0, opaque=True)

# ------------------------------------------------------------------ storyboard frames (deliverables)
f.scene(0.6, "العلبة", "دواء حساس للحرارة في ضوء جليدي، والطنين يعمل: «سيناريو توعوي افتراضي»")
f.scene(ph("l1", 1).at + 0.8, "التحذير", "الضوء الجليدي ينطفئ والملصق يحمرّ: تجاوز شروط التخزين المقرّرة")
f.scene(ph("l2", 2).at + 0.4, "خط السير", "ست محطات من الصيدلية رجوعًا إلى المصنع، والماسح يعلّم ✓ ✓")
f.scene(ph("l2", 3).at + 1.6, "الخلل", "✗ أحمر عند الشاحنة المبرّدة، وعدّاد الانقطاع يصل إلى 06:00")
f.scene(ph("l3", 2).at + 0.6, "النموذج", "سجل الجهاز يُزاح دون قراءة، وعلامات ✓ سريعة على نموذج الاستلام")
f.scene(L["l4"].at + 0.8, "الهدية", "ظرف ذهبي ينزلق بجانب التوقيع")
f.scene(ph("l5", 1).at + 0.6, "باع توقيعه", "«لم يسرق ريالًا واحدًا… لكنّه باع توقيعه.» والتوقيع يدخل الظرف")
f.scene(ph("l6", 1).at + 1.0, "الثمن", "خطوط حمراء من التوقيع إلى الشحنة والمريض والموارد العامة")
f.scene(ph("l7", 2).at + 0.5, "السلسلة", "سلسلة معدنية تهتز، والحلقة الوسطى تحمرّ وتتشقق")
f.scene(T_SNAP + 0.5, "الانكسار", "الحلقة تنكسر بتباطؤ لحظي وتسقط الأجزاء، ثم صمت تام")
f.scene(ph("l8", 1).at + 0.6, "أنت حلقة", "أربع محطات ونقطة ذهبية «أنت»، و«هل يراني أحد؟» تُشطب")
f.scene(ph("l8", 3).end + 0.3, "السؤال الصحيح", "«ماذا سيحدث بعدي؟» بالذهبي")
f.scene(L["l9"].speechEnd - 0.5, "كن شفّافًا", "ثلاث بطاقات للسلوك الصحيح وشريط البلاغ الرسمي (980 · نزاهة)")
f.scene(L["l10"].speechEnd + 1.0, "الحلقة السليمة", "حلقة ذهبية واحدة تدور: «النّزاهة… ألّا تنكسر.»")

# ------------------------------------------------------------------ sound map (no music)
f.amb(0.0, 1.3, "fridge_hum", db=-24, fade=(0.3, 0.2))
f.sfx(1.0, "fridge_die", db=-15)
f.amb(1.8, T_SNAP, "room_tone", db=-40, fade=(1.5, 0.3))
f.sfx(ph("l1", 1).at + 1.4, "low_hit", db=-28)      # under «ما مرّ به»: kept low (2026-12-09)
f.sfx(T_B + 0.4, "whoosh", db=-30)
f.sfx(ph("l2", 1).at, "scan_tick", db=-18)
f.sfx(ph("l2", 2).at, "scan_tick:2", db=-18)
f.sfx(ph("l2", 3).at + 0.05, "buzzer", db=-28)
f.sfx(ph("l2", 3).at, "low_hit:3", db=-22)
for i in range(6):
    f.sfx(ph("l3", 0).at + 0.3 * i, f"scan_tick:{10 + i}", db=-30)
f.sfx(ph("l3", 1).at + 0.1, "paper_slide", db=-26)      # under «ووضع السّجلّ…»: kept low (2026-12-09)
f.sfx(ph("l3", 2).at, "paper_slide:3", db=-22)
for i in range(3):
    f.sfx(ph("l3", 2).at + 0.25 + 0.28 * i, f"pen_tick:{i}", db=-18)
f.sfx(ph("l3", 3).at - 0.05, "signature:2", db=-15)
f.sfx(L["l4"].at, "paper_slide:7", db=-18)
f.sfx(ph("l5", 1).at, "low_hit:5", db=-20)
f.amb(T_F, T_G + 0.5, "heartbeat_slow", db=-34, fade=(1.0, 1.0))
for i in range(3):
    f.sfx(ph("l6", 1).at + 0.55 * i, "low_hit:%d" % (8 + i), db=-28)
f.sfx(ph("l7", 1).at, "metal_strain", db=-22)
f.sfx(ph("l7", 2).at, "metal_strain:4", db=-19)
f.sfx(T_SNAP, "metal_snap", db=-8)
f.silence(T_SNAP + 1.0, T_H - 0.05)
f.cue("drop", T_SNAP)
f.amb(T_H, T_I + 1.0, "wind_soft", db=-38, fade=(1.0, 1.0))
f.sfx(ph("l8", 1).end + 0.1, "pen_tick:7", db=-18)
f.sfx(ph("l8", 3).at, "impact_soft", db=-26)
f.amb(T_I, END + 0.3, "room_tone", db=-40, fade=(1.0, 1.0))
for i in range(4):
    ts = ph("l9", i + 1).at if i < 3 else ph("l9", 4).at
    f.sfx(ts, f"tap:{i}", db=-24)
f.sfx(T_J + 0.2, "breath_out", db=-30)
f.amb(T_J, END + 0.5, "wind_soft", db=-40, fade=(1.5, 1.5))
f.amb(f.end_at, f.dur, "room_tone", db=-44, fade=(0.8, 1.0))

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(ph("l1", 1).at - 0.15, "hit:70", db=-17)                        # «لكن لا أحد يعرف ما مرّ به»
f.sfx(T_B, "swoosh:81", db=-20)                                      # box → chain
f.sfx(ph("l2", 1).at - 0.03, "pop:88", db=-21)                       # the pharmacy
f.sfx(ph("l2", 2).at - 0.03, "pop:89", db=-21)                       # receiving
f.sfx(ph("l2", 3).at - 0.15, "hit:71", db=-16)                       # the truck that lost its cooling
f.sfx(T_C, "swoosh:82", db=-21)                                      # chain → form
f.sfx(ph("l3", 2).at - 0.15, "hit:72", db=-17)                       # «فلم يقرأه»
f.sfx(ph("l3", 3).at - 0.15, "hit:73", db=-14)                       # «وقّع»
f.sfx(L["l4"].at - 0.03, "pop:83", db=-19)                           # «مقابل هديّة بسيطة»
f.sfx(T_E, "swipe:84", db=-21)                                       # the sold signature
f.sfx(ph("l5", 1).at - 0.15, "hit:74", db=-14)                       # «لكنّه باع توقيعه»
f.sfx(T_F, "swoosh:85", db=-22)                                      # consequences
f.sfx(T_SNAP - 1.4, "rise:86", db=-27)                               # the chain strains...
f.sfx(T_SNAP, "boom:75", db=-10)                                     # ...and snaps
f.sfx(L["l8"].at - 0.15, "hit:76", db=-16)                           # «وغدًا ستكون أنت حلقة»
f.sfx(ph("l8", 2).at - 0.03, "pop:87", db=-20)                       # «بل اسأل»
f.sfx(ph("l8", 3).at - 0.15, "hit:77", db=-15)                       # «ماذا سيحدث بعدي؟»
for i in range(4):
    ts = ph("l9", i + 1).at if i < 3 else ph("l9", 4).at
    f.sfx(ts - 0.02, f"pop:{90 + i}", db=-20)                        # the four practices
f.sfx(T_J - 1.4, "rise:94", db=-27)                                  # the intact ring
f.sfx(L["l10"].at - 0.15, "boom:95", db=-13)                         # «النّزاهة ألّا تنكسر»

if __name__ == "__main__":
    f.finish()
