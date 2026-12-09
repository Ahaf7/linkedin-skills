"""Film 2 (internal name; never shown on screen). Track 2: drug prevention.

Thermal-receipt typography (brutalist): a printer in the dark prints «the first one is free» and keeps
printing: a sleepless night, a body, a friend, a mother's trust, a dream. Last line: paid by: you, and a
red stamp. Silence. The receipt rewinds into the printer. A new, slower, warmer receipt: prevention.
All drawn in code (Skia); IBM Plex Sans Arabic / Plex Mono; one red stamp; no images, no music.

    python3 edit.py --half --stills 1,5,12   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 42.33
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402

BG, PAPER, PINK, FG, MUT, RED, WARM = "#050505", "#EEEBE3", "#1A1A1A", "#EDEBE6", "#7C7C7C", "#C8312B", "#E9B46A"

f = Film("film-2", palette=dict(bg=BG, accent=RED, card_bg="#070707", end_bg="#060606"),
         watermark="white", hold=1.5, post=Post(grain=0.03, vignette=0.34))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end

Y_SLOT = 846                    # the printer's paper slot: the receipt rises out of it, like a real till
PX, PW = 700, 520               # receipt centre and width
XR, XL = PX + PW / 2 - 40, PX - PW / 2 + 40

T_STAMP = ph("l5", 2).at + 0.06
T_REW0, T_REW1 = L["l5"].speechEnd + 1.15, L["l6"].at + 0.55
T_B = L["l6"].speechEnd + 0.2            # the clean receipt starts printing
T_FILL = L["l8"].speechEnd + 0.35        # paper fills the frame for the last line

# ------------------------------------------------------------------ the two receipts: (t, kind, text, price, h, dur)
A = [(0.5, "head", "إيصال", "رقم العملية 0417", 156, 1.4),
     (1.95, "rule", "", "", 30, 0.35),
     (ph("l1", 1).at, "item", "الأولى", "مجانًا", 74, 0.8),
     (ph("l2", 1).at + 0.4, "dots", "", "", 34, 0.4),
     (ph("l3", 1).at, "dots", "", "", 34, 0.4),
     (ph("l3", 2).at, "dots", "", "", 34, 0.4),
     (L["l4a"].at, "item", "ليلة بلا نوم", 1, 74, 0.9),
     (ph("l4b", 0).at, "item", "جسد يذبل", 2, 74, 0.9),
     (ph("l4b", 1).at, "item", "عقل يتشوّش", 3, 74, 0.9),
     (L["l4c"].at, "item", "صديق يبتعد", 4, 74, 0.9),
     (L["l4d"].at, "item", "ثقة في عين أمّ", 5, 74, 0.9),
     (L["l4e"].at, "item", "حلم مؤجّل", 6, 74, 0.9),
     (ph("l5", 0).at + 1.4, "double", "", "", 44, 0.5),
     (ph("l5", 1).at, "paid", "المدفوع:", "", 70, 0.6),
     (ph("l5", 2).at - 0.5, "you", "أنت", "", 104, 0.3),
     (ph("l5", 2).at - 0.18, "space", "", "", 70, 0.22)]
B = [(T_B, "head2", "وقاية", "", 150, 1.8),
     (ph("l7", 0).at, "ok", "قل «لا» ولا تعتذر", "", 76, 1.1),
     (ph("l7", 1).at + 0.3, "ok", "اختر صحبتك", "", 76, 1.1),
     (ph("l8", 1).at, "ok", "اطلب المساعدة", "", 76, 1.1),
     (ph("l8", 2).at, "ok", "العلاج متاح بسرّيّة", "", 76, 1.1),
     (ph("l8", 3).at + 0.2, "rule", "", "", 30, 0.4),
     (ph("l8", 3).at + 0.7, "num", "1955", "استشارات الإدمان · سرّيّة ومجانية", 168, 1.4),
     (ph("l8", 4).at, "space", "", "", 80, 0.5)]


def stepped(u, n=7):
    """Stepper-motor feed: short jerks, not a glide."""
    u = clamp(u)
    v = u * n
    i = math.floor(v)
    fr = v - i
    return min(1.0, (i + smooth3(min(1.0, fr * 2.6))) / n)


def smooth3(x):
    return x * x * (3 - 2 * x)


def feed(R, t):
    return sum(h * stepped((t - t0) / d) for t0, _, _, _, h, d in R if t > t0)


def rewind(t):
    return ramp(t, T_REW0, T_REW1, bezier(0.6, 0, 0.9, 0.5))


# ------------------------------------------------------------------ drawing
def printer(c, t, warm):
    x0, x1 = PX - 330, PX + 330
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, Y_SLOT - 16, x1 - x0, 400), 26, 26), paint("#000000", 0.6, blur=18))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0, Y_SLOT - 8, x1 - x0, 400), 22, 22),
                paint(shader=lin((0, Y_SLOT), (0, Y_SLOT + 240), [(0, "#202023", 1), (1, "#0c0c0d", 1)])))
    c.drawLine(x0 + 24, Y_SLOT + 46, x1 - 24, Y_SLOT + 46, paint("#2a2a2d", 1, stroke=1.2))
    c.drawRect(skia.Rect.MakeXYWH(PX - PW / 2 - 16, Y_SLOT - 4, PW + 32, 10), paint("#000000", 1))
    on = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 9)) if printing(t) else 0.35
    col = mix_rgb("#47d16c", WARM, warm)
    c.drawCircle(x1 - 46, Y_SLOT + 24, 6, paint(col, on))
    glow(c, x1 - 46, Y_SLOT + 24, 26, col, 0.35 * on)


def printing(t):
    return any(t0 <= t <= t0 + d for R in (A, B) for t0, _, _, _, _, d in R)


def zigzag_top(x0, x1, y, n=26, amp=7):
    p = skia.Path()
    p.moveTo(x0, y)
    w = (x1 - x0) / n
    for i in range(n):
        p.lineTo(x0 + w * (i + 0.5), y - amp)
        p.lineTo(x0 + w * (i + 1), y)
    p.close()
    return p


def receipt(c, R, t, fed, warm=0.0):
    """The paper rises out of the slot: the first line is at the top, the newest at the slot."""
    if fed <= 0.5:
        return
    x0, x1 = PX - PW / 2, PX + PW / 2
    yt = Y_SLOT - fed
    pap = mix_rgb(PAPER, "#f6e6cf", warm)
    c.save()
    c.clipRect(skia.Rect.MakeLTRB(x0 - 40, -400, x1 + 40, Y_SLOT))
    c.drawRect(skia.Rect.MakeLTRB(x0 + 10, yt + 8, x1 + 12, Y_SLOT), paint("#000000", 0.65, blur=14))
    c.drawRect(skia.Rect.MakeLTRB(x0, yt, x1, Y_SLOT + 4), paint(shader=lin((x0, 0), (x1, 0), [
        (0, mix_rgb("#dedbd2", "#f0dcc0", warm), 1), (0.5, pap, 1), (1, mix_rgb("#d9d6cd", "#ead4b5", warm), 1)])))
    c.drawPath(zigzag_top(x0, x1, yt), paint(pap, 1))
    acc = 0.0
    for t0, kind, s, price, h, d in R:
        if t < t0:
            break
        draw_block(c, kind, s, price, yt + acc, h, t, t0)
        acc += h
    # the slot's shadow on the paper
    c.drawRect(skia.Rect.MakeLTRB(x0, Y_SLOT - 46, x1, Y_SLOT), paint(shader=lin((0, Y_SLOT - 46), (0, Y_SLOT), [
        (0, "#000000", 0.0), (1, "#000000", 0.35)])))
    c.restore()
    # the long paper curls back into the dark at the top
    c.drawRect(skia.Rect.MakeLTRB(x0 - 2, -400, x1 + 2, 330), paint(shader=lin((0, 60), (0, 330), [
        (0, BG, 0.97), (0.5, BG, 0.55), (1, BG, 0.0)])))


def draw_block(c, kind, s, price, top, h, t, t0):
    ink = PINK
    if kind in ("head", "head2"):
        text(c, s, PX, top + 52, 46 if kind == "head" else 54, "plex-b", ink, 1)
        if price:
            text(c, price, PX, top + 108, 26, "plex", "#55524c", 1)
        else:
            text(c, "··· ··· ···", PX, top + 108, 26, "mono", "#55524c", 1)
    elif kind == "rule":
        c.drawLine(XL, top + h / 2, XR, top + h / 2, paint(ink, 0.8, stroke=1.6))
    elif kind == "double":
        c.drawLine(XL, top + h / 2 - 5, XR, top + h / 2 - 5, paint(ink, 0.9, stroke=2))
        c.drawLine(XL, top + h / 2 + 5, XR, top + h / 2 + 5, paint(ink, 0.9, stroke=2))
    elif kind == "dots":
        for i in range(int((XR - XL) / 18) + 1):
            c.drawCircle(XL + 18 * i, top + h / 2, 2.2, paint(ink, 0.75))
    elif kind == "item":
        y = top + h / 2
        text(c, s, XR, y, 34, "plex-m", ink, 1, ax=1)
        if isinstance(price, str):
            text(c, price, XL, y, 32, "plex-b", ink, 1, ax=0)
            wl = text_size(s, "plex-m", 34)[0] + text_size(price, "plex-b", 32)[0] + 40
        else:
            bw = 26 + 30 * price
            c.drawRect(skia.Rect.MakeXYWH(XL, y - 10, bw, 20), paint(ink, 0.92))
            wl = text_size(s, "plex-m", 34)[0] + bw + 40
        x_end = XR - text_size(s, "plex-m", 34)[0] - 18
        x_start = x_end - max(0, (XR - XL) - wl)
        n = int(max(0, x_end - x_start) / 12)
        for i in range(n):
            c.drawCircle(x_end - 12 * i, y + 10, 1.6, paint(ink, 0.6))
    elif kind == "paid":
        text(c, s, XR, top + h / 2, 38, "plex-b", ink, 1, ax=1)
    elif kind == "you":
        text(c, s, XR, top + h / 2, 84, "plex-b", ink, 1, ax=1)
    elif kind == "ok":
        y = top + h / 2
        text(c, s, XR, y, 36, "plex-m", ink, 1, ax=1)
        draw_icon(c, "check", XL + 22, y, 40, ink, ramp(t, t0 + 0.3, t0 + 0.9), 4.5)
    elif kind == "num":
        text(c, s, PX, top + 64, 86, "mono-sb", ink, 1)
        text(c, price, PX, top + 128, 28, "plex-m", "#3d3a35", 1)


def stamp(c, t):
    k = ramp(t, T_STAMP - 0.12, T_STAMP, bezier(0.7, 0, 1, 0.6))
    a = (1 - ramp(t, T_REW0 - 0.3, T_REW0 + 0.15))
    if k <= 0 or a <= 0:
        return
    fed = feed(A, t)
    before = 0.0
    for b in A:                                          # the «أنت» block
        if b[1] == "you":
            break
        before += b[4]
    cy = Y_SLOT - fed + before + 52
    sc = lerp(1.9, 1.0, k)
    c.save()
    c.translate(PX - 95, cy + 6)
    c.rotate(-11)
    c.scale(sc, sc)
    rrect(c, -120, -48, 240, 96, 10, paint(RED, 0.88 * k * a, stroke=6))
    rrect(c, -109, -37, 218, 74, 6, paint(RED, 0.5 * k * a, stroke=2))
    text(c, "مدفوع", 0, 4, 52, "plex-b", RED, 0.88 * k * a)
    c.restore()


def side_text(c, t):
    """The big lines, in the dark space to the right of the paper."""
    x = 1440
    blocks = [("l1", "قالوا لك:\nالأولى… علينا.", L["l1"].at, L["l2"].at - 0.4),
              ("l4a", "ليلة بلا نوم…", L["l4a"].at, L["l4b"].at - 0.25),
              ("l4b", "جسد يذبل…\nوعقل يتشوّش…", L["l4b"].at, L["l4c"].at - 0.25),
              ("l4c", "صديق يبتعد…", L["l4c"].at, L["l4d"].at - 0.25),
              ("l4d", "ثقة تنطفئ\nفي عين أمّ…", L["l4d"].at, L["l4e"].at - 0.25),
              ("l4e", "وحلم يؤجَّل\nحتّى يُنسى.", L["l4e"].at, L["l5"].at - 0.3)]
    for k_, s, t0, t1 in blocks:
        if t0 - 0.1 <= t <= t1 + 0.6:
            a = 1 - ramp(t, t1, t1 + 0.5)
            words(c, s, x, 520, t, t0, 84 if k_ != "l1" else 76, "plex-b", FG, a=a, stagger=0.24, fade=0.45, line_gap=1.5)
    # «الأولى… علينا» was a joke; the bill is not
    if L["l2"].at <= t <= L["l3"].at + 0.4:
        a = ramp(t, ph("l2", 1).at, ph("l2", 1).at + 0.6) * (1 - ramp(t, L["l3"].at - 0.2, L["l3"].at + 0.4))
        text(c, "أغلى ما تدفع", x, 520, 72, "plex-b", FG, a)


def last_paper(c, t):
    """The paper fills the frame; one sentence on it."""
    k = ramp(t, T_FILL + 0.55, T_FILL + 1.05)
    if k <= 0:
        return
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(mix_rgb(PAPER, "#f6e6cf", 0.35), k))
    if t > L["l9"].at - 0.2:
        words(c, "ليس كلّ مجّانيّ…\nبلا ثمن.", 960, 520, t, L["l9"].at, 96, "plex-b", PINK, stagger=0.4, fade=0.55, line_gap=1.45)


def scene(c, t, p):
    c.drawColor(C(BG))
    warm = ramp(t, T_B - 0.5, T_B + 1.5)
    # a pool of light under the printer (warmer for the second receipt)
    col = mix_rgb("#9aa3b5", WARM, warm)
    c.drawRect(skia.Rect.MakeWH(1920, 1080), paint(shader=rad(PX, 560, 760, [(0, col, 0.10 + 0.05 * warm), (1, BG, 0.0)])))
    z = 1.08 + 0.06 * ramp(t, L["l4a"].at, L["l5"].speechEnd, bezier(0.4, 0, 0.6, 1)) * (1 - rewind(t))
    kf = ramp(t, T_FILL - 0.1, T_FILL + 1.0, bezier(0.7, 0, 0.9, 0.6))      # push into the paper
    z *= lerp(1.0, 4.2, kf)
    dx, dy, dz = drift(t, 3, 0.05, 5)
    with cam(c, z * (1 + dz), lerp(900, PX, kf) + dx, lerp(540, Y_SLOT - 300, kf) + dy):
        fa = feed(A, t) * (1 - rewind(t))
        if t < T_B + 0.2:
            receipt(c, A, t, fa)
        else:
            receipt(c, B, t, feed(B, t), warm)
        stamp(c, t)
        printer(c, t, warm)
    side_text(c, t)
    last_paper(c, t)


f.sk(scene, 0, END + 0.05, z=0, opaque=True)
f.wm_switches = [(T_FILL + 0.6, "color")]

# ------------------------------------------------------------------ storyboard frames
f.scene(1.4, "الطابعة", "ظلام تام وطابعة حرارية تبدأ: «إيصال»")
f.scene(ph("l1", 2).at + 0.6, "الأولى علينا", "أول سطر: «الأولى ........ مجانًا»")
f.scene(ph("l3", 2).at + 0.5, "سطرًا بعد سطر", "الإيصال يطول بخطوات المحرك القصيرة")
f.scene(L["l4b"].speechEnd - 0.2, "البنود", "كل بند يُطبع بإيقاع الإلقاء، والسعر علامة سوداء تطول")
f.scene(L["l4d"].speechEnd - 0.2, "ثقة في عين أم", "البند الخامس، والنص كبير في المساحة الجانبية")
f.scene(T_STAMP + 0.4, "المدفوع: أنت", "آخر سطر وختم أحمر واحد، ثم صمت تام")
f.scene((T_REW0 + T_REW1) / 2, "الارتداد", "الإيصال كله يرتد إلى الطابعة بتسارع")
f.scene(ph("l6", 1).at + 1.4, "ألّا تفتح الحساب", "لا ورق: الطابعة صامتة")
f.scene(ph("l8", 2).at + 1.2, "وقاية", "إيصال جديد أهدأ وأدفأ: قل لا، اختر صحبتك، اطلب المساعدة")
f.scene(L["l8"].speechEnd - 0.2, "1955", "استشارات الإدمان، سرية ومجانية")
f.scene(L["l9"].speechEnd + 0.5, "ليس كل مجاني بلا ثمن", "الورق يملأ الكادر والجملة الأخيرة وحدها")

# ------------------------------------------------------------------ sound (no music)
f.amb(0.0, END + 0.4, "room_tone", db=-46, fade=(0.5, 1.0))
for R in (A, B):
    for i, (t0, kind, s, price, h, d) in enumerate(R):
        slow = R is B
        f.amb(t0, t0 + d, f"thermal_print:{40 + i + (20 if slow else 0)}", db=-27 if not slow else -31, fade=(0.03, 0.08))
        if kind in ("item", "ok", "you"):
            f.sfx(t0 + d * 0.85, f"print_line:{i}", db=-26)
f.sfx(ph("l1", 1).at + 0.75, "glass_tap:7", db=-30)                 # a till's «ding» for «free»
f.amb(L["l2"].at, L["l5"].at, "heartbeat_slow", db=-37, fade=(1.5, 1.5))
f.sfx(T_STAMP, "stamp", db=-9)
f.sfx(T_STAMP, "low_hit:2", db=-20)
f.silence(T_STAMP + 0.55, T_REW0 - 0.05)
f.sfx(T_REW0, "reverse_swell", db=-22)
f.amb(T_B - 0.4, T_FILL + 0.8, "room_tone:3", db=-41, fade=(1.5, 1.0))
f.sfx(T_FILL - 0.15, "paper_cut", db=-19)
f.sfx(T_FILL + 0.3, "paper_slide", db=-24)
f.silence(L["l9"].speechEnd + 0.25, END)

# ------------------------------------------------------------------ accents (2026-12-09: «اضيفي مؤثرات صوتية أكثر واوضح
# وتشد الانتباه»): a hit on the key words, swooshes on scene changes, pops when things appear, a rise and a deep
# boom at the peak. Hits sit just before the phrase, in the breath, so the crack does not cover a word.
f.sfx(ph("l1", 1).at - 0.05, "pop:82", db=-20)                       # «الأولى…»
f.sfx(ph("l1", 2).at - 0.15, "hit:70", db=-16)                       # «علينا»
f.sfx(ph("l2", 1).at - 0.15, "hit:71", db=-17)                        # «قد يكون أغلى ما تدفع»
f.sfx(ph("l3", 1).at - 0.25, "swipe:84", db=-22)                      # «بل سطرًا…
f.sfx(ph("l3", 2).at - 0.25, "swipe:85", db=-22)                      # …بعد سطر»
for i, k in enumerate(("l4a", "l4b", "l4c", "l4d", "l4e")):
    f.sfx(L[k].at - 0.15, f"hit:{72 + i}", db=-19)                   # each item on the bill
f.sfx(T_STAMP - 1.4, "rise:86", db=-24)                              # into «أنت»
f.sfx(T_STAMP, "boom:79", db=-12)                                    # the stamp: the payer is you
f.sfx(T_REW0 + 0.05, "swoosh:87", db=-20)                            # the bill rewinds
f.sfx(ph("l6", 1).at - 0.15, "hit:77", db=-16)                        # «بل ألّا تفتح الحساب أصلًا»
f.sfx(ph("l7", 0).at - 0.05, "pop:88", db=-21)                       # «قل لا» (-21: at -18 the AAC encode overshot to -0.3 dBTP)
f.sfx(ph("l8", 1).at - 0.05, "pop:89", db=-20)                       # «فاطلب المساعدة»
f.sfx(ph("l8", 2).at - 0.05, "pop:90", db=-20)                       # «فالعلاج متاح بسرّيّة»
f.sfx(ph("l8", 3).at - 0.15, "hit:78", db=-17)                       # «وطلبه شجاعة»
f.sfx(ph("l9", 1).at - 0.15, "boom:91", db=-13)                      # «بلا ثمن»

f.finish()
