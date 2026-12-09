"""Film 6 (internal name «ما بين صورتين»; never shown on screen). Track 1: intellectual security.

The Kuleshov experiment (one of the first filmmakers' demonstrations) is run on the viewer, then
turned into a warning about extremist editing. Real footage (Mixkit, Mixkit Stock Video Free
License; actors unrelated to the subject) inside programmatic motion graphics: a 35 mm strip and gate
for the past, vertical phone cards for today, and a frame that opens to full 16:9 when the scene is
seen whole. Sound: procedural effects and silence only, no music.

    python3 edit.py --half --stills 3,12,20   |   python3 edit.py --jobs 3   |   python3 edit.py --cover 70
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from mg import *  # noqa: E402,F401,F403
from icons import draw_icon  # noqa: E402
import gfx  # noqa: E402

INK, BASE, GOLD, RED, CREAM, GREY = "#07080A", "#15120E", "#D9B36C", "#C8372D", "#EFE9DD", "#8E8A82"
RED_GRADE = ("hue=s=0.35,eq=contrast=1.22:brightness=-0.08:gamma=0.92,"
             "colorbalance=rs=0.26:rm=0.17:rh=0.06:bs=-0.12:bm=-0.1:gs=-0.05,curves=all='0/0.01 0.5/0.39 1/0.9'")
COLD_RED = ("eq=saturation=0.45:contrast=1.16:brightness=-0.12:gamma=0.9,"
            "colorbalance=bs=0.08:bm=0.05:rs=0.1:rm=0.06,curves=all='0/0.0 0.5/0.36 1/0.86'")
GRAY = "hue=s=0,eq=contrast=1.05:brightness=-0.1,curves=all='0/0.02 0.5/0.36 1/0.8'"

f = Film("film-6", palette=dict(bg=INK, accent=GOLD, card_bg="#08090B", end_bg="#060607"), watermark="white",
         hold=1.4, post=Post(grain=0.03, vignette=0.32, seed=6))
L = f.L
ph = lambda k, i: L[k].ph[i]
END = f.body_end

# ------------------------------------------------------------------ beats (all from the narration)
T_FACE = ph("l1", 1).at - 0.15               # «عرض… وجهًا لا يتحرك»
T_AUD = ph("l1", 2).at - 0.1                 # «فرأى فيه الناس»
T_LEAD = L["l1"].speechEnd + 0.35            # ٣ ٢ ١ + «جرّب بنفسك» (on screen, not spoken)
LEAD_STEP = 0.4
T_EXP = T_LEAD + 3 * LEAD_STEP               # the experiment, silent
T_TRI = L["l2"].at - 0.7                    # projector stops: the same face three times
PAIR = (T_TRI - T_EXP) / 3
T_MERGE = L["l2"].at + 0.25                  # «الوجه نفسه»
T_STRIP = ph("l2", 1).at - 0.2               # «أنت من ملأه»
T_FILL = ph("l2", 2).at                      # «بما رأيته قبله»
T_L3 = L["l3"].at - 0.35
T_SWAP = ph("l3", 1).at + 0.35               # «لكن الترتيب يفعل»
T_L4 = L["l4"].at - 0.3
T_NOW = max(L["l4"].at + 1.0, ph("l4", 0).end - 0.6)    # match cut on «اليوم»: the same audience, today
T_CARD_A = ph("l4", 1).at - 0.2              # «لقطتان حقيقيتان»
T_CARD_B = T_CARD_A + 0.45
T_CUT = ph("l4", 2).at                       # «وبينهما قص صغير»
T_ENEMY = ph("l4", 3).at                     # «يصنع عدوًّا»
T_L5 = L["l5"].at - 0.3
T_STR = ph("l5", 1).at - 0.1                 # «ثم وجه غريب»
T_STOP = L["l6"].at - 0.12                   # «أوقف العرض»
T_REW = L["l7"].at - 0.8
T_OPEN = L["l7"].at - 0.05                   # «واطلب المشهد كاملًا»
T_WHO = T_OPEN + 1.2                         # the whole original take: viewfinder and timecode
T_CUTQ = ph("l7", 1).at - 0.1                # «ما الذي قُصّ منه؟»
T_BOOK = ph("l7", 2).at - 0.3                # «وخذ دينك من علمائه الثقات»
T_REP = ph("l7", 3).at - 0.1                 # «وأخبار وطنك من مصادرها الرسمية»
T_L8 = L["l8"].at - 0.3
T_WIDE = ph("l8", 0).at + 0.35               # «حين ترى الإطار كله»
T_WORK = ph("l8", 2).at - 0.25               # «والخلاف رأيًا»
T_LAND = ph("l8", 3).at - 0.3                # «والوطن أوسع من كل مقطع»
T_DUNE = T_LAND + 1.35
T_L9 = L["l9"].at - 0.7

WIN = (420, 50, 1080, 810)                   # the 4:3 gate on the strip
GX, GY, GW, GH = WIN
GCX, GCY = GX + GW / 2, GY + GH / 2
CARD_W, CARD_H = 405, 720                    # 9:16 phone clip
FACE = ("mixkit:44058", 1.9)                 # the one face, always the same frame
STRANGER = "mixkit:49885"

# ------------------------------------------------------------------ helpers
_SKI = {}


def sk_still(src, t, w, h, grade="none"):
    """A frame of a clip as a Skia image (design size w x h)."""
    key = (src, round(t, 3), w, h, grade)
    if key not in _SKI:
        arr = gfx.still(src, t, w, h, grade)
        u8 = (np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8)
        rgba = np.ascontiguousarray(np.dstack([u8, np.full(u8.shape[:2], 255, np.uint8)]))
        _SKI[key] = (skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kPremul_AlphaType), rgba)
    return _SKI[key][0]


_SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def put_img(c, img, cx, cy, w, h, a=1.0, scale=1.0, r=0.0):
    w2, h2 = w * scale, h * scale
    dst = skia.Rect.MakeXYWH(cx - w2 / 2, cy - h2 / 2, w2, h2)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(a))
    if r:
        c.save()
        c.clipRRect(skia.RRect.MakeRectXY(dst, r, r), skia.ClipOp.kIntersect, True)
    c.drawImageRect(img, dst, _SAMP, p)
    if r:
        c.restore()
    return dst


def shadow(c, cx, cy, w, h, a=1.0, r=22):
    rrect(c, cx - w / 2 + 8, cy - h / 2 + 18, w, h, r, paint("#000000", 0.55 * a, blur=26))


def env2(t, t0, t1, fi=0.35, fo=0.35):
    return env(t, t0, t1, fi, fo)


# ------------------------------------------------------------------ 0. the strip and the gate (the past)
def strip(c, t, p):
    c.drawColor(C(INK))
    c.drawRect(skia.Rect.MakeXYWH(0, 0, 1920, 1080),
               paint(shader=rad(GCX, GCY, 980, [(0, "#2b261e", 0.9), (0.6, "#120f0c", 0.6), (1, "#000000", 0.0)])))
    sx0, sx1 = GX - 128, GX + GW + 128
    wy = 1.4 * math.sin(t * 7.3) + 0.9 * math.sin(t * 13.1)        # gate weave
    c.drawRect(skia.Rect.MakeLTRB(sx0, -10, sx1, 1090), paint(BASE))
    c.drawRect(skia.Rect.MakeLTRB(sx0, -10, sx0 + 2, 1090), paint("#3a3228", 0.8))
    c.drawRect(skia.Rect.MakeLTRB(sx1 - 2, -10, sx1, 1090), paint("#3a3228", 0.8))
    for x in (sx0 + 30, sx1 - 30 - 34):
        y = -60 + (wy % 92)
        while y < 1100:
            rrect(c, x, y, 34, 46, 7, paint("#050506"))
            rrect(c, x, y, 34, 46, 7, paint("#4a4034", 0.55, stroke=1.2))
            y += 92
    # neighbouring frames' edges and the frame line
    rrect(c, GX, GY + wy, GW, GH, 10, paint("#030303"))
    rrect(c, GX, GY + GH + 26 + wy, GW, 400, 10, paint("#0b0a08"))
    for k in range(6):                                              # edge print
        text(c, f"0{k + 6}", sx0 + 64, 160 + k * 160 + wy, 20, "mono", "#6d6253", 0.55)


def strip_alpha(t):
    a1 = env(t, -1, T_TRI + 0.1, 0, 0.5)
    a2 = env(t, T_L4 - 0.1, T_NOW + 0.05, 0.4, 0.0)
    return max(a1, a2)


f.sk(strip, 0, T_TRI + 0.1, z=1, a=strip_alpha)
f.sk(strip, T_L4 - 0.1, T_NOW + 0.05, z=1, a=strip_alpha)
f.post.set(0, T_TRI, grain=0.06, flicker=0.035, vignette=0.4)
f.post.set(T_L4 - 0.1, T_NOW, grain=0.06, flicker=0.035, vignette=0.4)


# hook: a real film leader, then the face that does not move
f.video("mixkit:4421", 0.0, T_FACE, src_in=0.15, grade="silver", rect=WIN, z=5, fade=(0.25, 0.0), extra_vf="vflip")   # the leader is filmed upside down
f.sfx(0.0, "projector_start", db=-7)
f.sfx(max(0.6, T_FACE - 1.05), "leader_beep", db=-16)
f.amb(0.7, T_TRI, "projector", db=-25, fade=(0.8, 0.1))


def face_in_gate(t0, t1, zoom=(1.0, 1.0), flash=False):
    img = gfx.still(FACE[0], FACE[1], GW, GH, "silver")

    def fn(canvas, t, p, t0=t0, t1=t1):
        z = lerp(zoom[0], zoom[1], ease((t - t0) / max(0.01, t1 - t0), "linear"))
        fr = img
        if abs(z - 1) > 1e-3:
            h_, w_ = img.shape[:2]
            M = np.float32([[z, 0, (1 - z) * w_ / 2], [0, z, (1 - z) * h_ / 2]])
            fr = cv2.warpAffine(img, M, (w_, h_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        gfx.put(canvas, fr, GCX, GCY, 1.0)
    return fn


f.draw(face_in_gate(T_FACE, T_AUD, (1.0, 1.035)), T_FACE, T_AUD, z=5)
f.video("mixkit:100283", T_AUD, T_LEAD + 0.05 - T_AUD, src_in=1.0, grade="silver", rect=WIN, z=5, fade=(0.0, 0.25))
f.draw(gfx.dirt(WIN, 3, 0.9), 0.0, T_TRI, z=30)
f.scene(0.9, "الشريط", "شريط سينمائي حقيقي يعدّ تنازليًّا داخل نافذة فيلم 35 مم مرسومة بالكود، وصوت آلة العرض يبدأ.")
f.scene(T_FACE + 0.8, "الوجه", "«قبل قرن… عرض أحد أوائل السينمائيين وجهًا لا يتحرك»: وجه ثابت بالأبيض والأسود.")
f.scene(T_AUD + 0.9, "الجمهور", "«فرأى فيه الناس ما ليس فيه»: جمهور في صالة عرض، بلون الفضة القديم.")


# «جرّب بنفسك»: the challenge is on screen only; the narrator falls silent for the experiment
def try_it(c, t, p):
    a = env2(t, T_LEAD - 0.15, T_EXP + 0.1, 0.3, 0.3)
    text(c, f.script["on_screen"][0], GCX, 935, 66, "amiri-b", GOLD, a, rise=8 * (1 - ramp(t, T_LEAD - 0.15, T_LEAD + 0.4)))


f.sk(try_it, T_LEAD - 0.15, T_EXP + 0.1, z=60)
f.scene(T_LEAD + 0.75, "جرّب بنفسك", "عدّاد تنازلي مرسوم داخل النافذة، وتحته «جرّب بنفسك»: يسكت الراوي وتبدأ التجربة على المشاهد.")


def leader_gate(c, t, p):
    """Academy-style countdown drawn in code, inside the gate: ٣ ٢ ١."""
    k = int((t - T_LEAD) / LEAD_STEP)
    if k > 2:
        return
    q = (t - T_LEAD) / LEAD_STEP - k
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(GX, GY, GW, GH))
    c.drawColor(C("#2a2a29"))
    r = 300
    pth = skia.Path()
    pth.moveTo(GCX, GCY)
    pth.arcTo(skia.Rect.MakeXYWH(GCX - 900, GCY - 900, 1800, 1800), -90, 360 * q, False)
    pth.close()
    c.drawPath(pth, paint("#474644"))
    for rr in (r, r * 0.82):
        c.drawCircle(GCX, GCY, rr, paint("#d8d6d0", 0.9, stroke=4))
    c.drawLine(GX, GCY, GX + GW, GCY, paint("#bdbab3", 0.8, stroke=2))
    c.drawLine(GCX, GY, GCX, GY + GH, paint("#bdbab3", 0.8, stroke=2))
    text(c, "٣٢١"[k], GCX, GCY - 15, 300, "amiri-b", "#ececea", 1.0)
    c.restore()


f.sk(leader_gate, T_LEAD, T_EXP, z=6)
f.sfx(T_EXP - LEAD_STEP, "leader_beep", db=-15)

# the experiment: context, then the same face (no narration; only the question on screen)
PAIRS = [("mixkit:4720", 1.0, "حزين؟", "rain"), ("mixkit:22730", 2.0, "غاضب؟", "fire"),
         ("mixkit:49974", 1.6, "مطمئن؟", "room_tone")]
for i, (src, sin, word, snd) in enumerate(PAIRS):
    a = T_EXP + i * PAIR
    b = a + PAIR * 0.46
    f.video(src, a, b - a, src_in=sin, grade="silver", rect=WIN, z=5, zoom=(1.05, 1.0))
    f.draw(face_in_gate(b, a + PAIR, (1.0, 1.02)), b, a + PAIR, z=5)
    if snd == "rain":
        f.draw(gfx.rain(WIN, 1.1, alpha=0.28), a, b, z=20)

    def q(c, t, p, b=b, e=a + PAIR, word=word):
        k = env2(t, b + 0.12, e, 0.3, 0.12)
        text(c, word, GCX, 935, 66, "amiri-b", CREAM, k, rise=8 * (1 - ramp(t, b + 0.12, b + 0.6)))
    f.sk(q, b, a + PAIR, z=60)
    f.sfx(a, "click", db=-22)
    f.sfx(b, "click:3", db=-22)
    f.amb(a, b + 0.25, snd, db={"rain": -23, "fire": -19}.get(snd, -30), fade=(0.15, 0.25))
    f.scene(b + PAIR * 0.3, ["التجربة ١", "التجربة ٢", "التجربة ٣"][i],
            f"لقطة حقيقية ({['طفل وحيد على مقعد', 'نار', 'رضيع يبتسم'][i]})، ثم الوجه نفسه، وسؤال: «{word}».")


# ------------------------------------------------------------------ l2: the same face, three times
f.sfx(T_TRI - 0.05, "projector_stop", db=-11)
f.amb(T_TRI + 0.4, T_L4, "room_tone", db=-34, fade=(0.6, 0.4))
TRI_X = [1450, 960, 470]                                     # right to left = the order they were shown


def triptych(c, t, p):
    a = env2(t, T_TRI, T_STRIP + 0.6, 0.35, 0.6)
    img = sk_still(FACE[0], FACE[1], 480, 360, "silver")
    k = ramp(t, T_MERGE, min(T_MERGE + 1.3, T_STRIP), CAMERA)
    for j, x in enumerate(TRI_X):
        xx = lerp(x, 960, k)
        aa = a * (1.0 if j == 1 else 1 - 0.85 * k)
        shadow(c, xx, 455, 480, 360, aa, 8)
        put_img(c, img, xx, 455, 480, 360, aa)
        c.drawRect(skia.Rect.MakeXYWH(xx - 240, 275, 480, 360), paint("#d8d2c6", 0.25 * aa, stroke=1.5))
        lab = PAIRS[j][2]
        text(c, lab, xx, 205, 50, "amiri-b", CREAM, aa * (1 - ramp(t, T_MERGE - 0.2, T_MERGE + 0.4)))


f.sk(triptych, T_TRI, T_STRIP + 0.6, z=10)
SEQ = [FACE, (PAIRS[2][0], PAIRS[2][1]), FACE, (PAIRS[1][0], PAIRS[1][1]), FACE, (PAIRS[0][0], PAIRS[0][1])]   # left to right; read from the right


def filmstrip_l2(canvas, t, p):
    a = env2(t, T_STRIP, T_L3 + 0.3, 0.6, 0.5)
    frames = [gfx.still(s, tt + 0.6 if s != FACE[0] else tt, 300, 225, "silver") for s, tt in SEQ]
    off = lerp(-200, 200, ramp(t, T_STRIP, T_L3 + 0.3, CAMERA))
    xs = gfx.filmstrip(canvas, 960, 455, frames, 300, 225, gap=40, a=a, offset=off, base=0.075)
    ky = ramp(t, T_FILL - 0.2, T_FILL + 0.8)
    for i in (1, 3, 5):                                      # the context frames: what you saw before
        x0 = xs[i] + off * 0
        x = gfx.P(x0)
        cv2.rectangle(canvas, (x - gfx.P(6), gfx.P(455 - 112.5 - 6)), (x + gfx.P(306), gfx.P(455 + 112.5 + 6)),
                      (0.85 * a * ky, 0.70 * a * ky, 0.42 * a * ky), max(1, gfx.P(3)), cv2.LINE_AA)


f.draw(filmstrip_l2, T_STRIP, T_L3 + 0.3, z=12)
f.scene(T_TRI + 1.2, "الوجه نفسه", "ثلاث نسخ متطابقة من اللقطة نفسها، تحت كل منها سؤالها، ثم تنزلق فتصير وجهًا واحدًا.")
f.scene(T_FILL + 0.6, "ما قبله", "شريط أفقي يقرأ من اليمين: كل وجه بعد لقطته، وتضيء اللقطات التي «ملأته».")


# ------------------------------------------------------------------ l3: the image does not lie, the order does
f.video("mixkit:2860", T_L3, T_L4 - T_L3 + 0.2, src_in=1.0, grade="silver_dark", rect=(0, 0, 1920, 1080), z=3,
        opacity=0.22, fade=(0.6, 0.4), extra_vf="gblur=sigma=5", zoom=(1.08, 1.0))
f.amb(T_L3, T_L4, "reel", db=-31, fade=(0.6, 0.4))
f.sfx(T_SWAP - 0.05, "snip", db=-12)


def l3(c, t, p):
    a = env2(t, T_L3, T_L4 + 0.1, 0.45, 0.4)
    words(c, ph("l3", 0).text, 960, 175, t, ph("l3", 0).at - 0.05, 88, "amiri-b", CREAM, a)
    words(c, ph("l3", 1).text, 960, 810, t, ph("l3", 1).at - 0.05, 88, "amiri-b", GOLD, a)
    face = sk_still(FACE[0], FACE[1], 440, 330, "silver")
    fire = sk_still("mixkit:22730", 2.6, 440, 330, "silver")
    k = ramp(t, T_SWAP, T_SWAP + 1.1, CAMERA)
    xr, xl = 1215, 705                                        # right shown first (RTL)
    for img, x0, x1, dy in ((fire, xr, xl, -70), (face, xl, xr, 70)):
        x = lerp(x0, x1, k)
        y = 490 + dy * math.sin(math.pi * k)
        shadow(c, x, y, 440, 330, a, 6)
        put_img(c, img, x, y, 440, 330, a)
    # the splice between them
    sa = a * (1 - 0.7 * math.sin(math.pi * k))
    c.drawLine(960, 300, 960, 680, paint(RED, 0.55 * sa, stroke=2))


f.sk(l3, T_L3, T_L4 + 0.1, z=10)
f.scene(T_SWAP + 1.4, "الترتيب", "«الصورة لا تكذب… لكنّ الترتيب يفعل»: لقطتان تتبادلان المكان على وصلة حمراء.")


# ------------------------------------------------------------------ l4: the same trick, today
f.video("mixkit:100283", T_L4, T_NOW - T_L4, src_in=4.2, grade="silver", rect=WIN, z=5, fade=(0.3, 0.0))
f.draw(gfx.dirt(WIN, 5, 0.9), T_L4, T_NOW, z=30)
f.video("mixkit:100300", T_NOW, T_CARD_A + 0.7 - T_NOW, src_in=1.0, grade="screen_cold", z=5, fade=(0.0, 0.6),
        zoom=(1.0, 1.06))
f.video("mixkit:100300", T_CARD_A, T_L5 + 0.4 - T_CARD_A, src_in=1.0 + (T_CARD_A - T_NOW), grade="screen_cold", z=4,
        fade=(0.5, 0.4), opacity=0.55, extra_vf="gblur=sigma=16", zoom=(1.06, 1.1))
f.sfx(T_NOW, "projector_stop", db=-20)
f.sfx(T_NOW + 0.35, "notif", db=-20)
f.sfx(T_NOW + 0.9, "notif:47", db=-24)
f.amb(T_NOW, T_STOP, "hum", db=-36, fade=(0.5, 0.1))
f.scene(T_NOW - 0.5, "جمهور الأمس", "«وهكذا يعمل خطاب التطرف…»: الجمهور القديم في نافذة الشريط.")
f.scene(T_NOW + 0.7, "جمهور اليوم", "قطع مطابق إلى «اليوم»: جمهور حقيقي في صالة، وجوهه مضاءة بشاشات الهواتف، بالألوان الباردة.")

CA, CB = 1180, 740


def cards_l4(c, t, p):
    a = env2(t, T_CARD_A, T_L5 + 0.25, 0.3, 0.3)
    kc = ramp(t, T_CUT + 0.75, T_CUT + 1.35, CAMERA)           # slide together after the cut
    xa, xb = lerp(CA, 960 + CARD_W / 2, kc), lerp(CB, 960 - CARD_W / 2, kc)
    fire = sk_still("mixkit:22730", 3.2, CARD_W, CARD_H, "night_warm")
    man = sk_still(STRANGER, 2.5, CARD_W, CARD_H, "day_soft")
    man_red = sk_still(STRANGER, 2.5, CARD_W, CARD_H, RED_GRADE)
    ke = ramp(t, T_ENEMY, T_ENEMY + 0.9)
    for img, x, t0, lab in ((fire, xa, T_CARD_A, 0), (man, xb, T_CARD_B, 1)):
        k = ramp(t, t0, t0 + 0.7)
        if k <= 0:
            continue
        s = 0.95 + 0.05 * k + 0.02 * ramp(t, t0, t0 + 5, CAMERA)
        shadow(c, x, 455, CARD_W, CARD_H, a * k)
        put_img(c, img, x, 455, CARD_W, CARD_H, a * k, s, r=22)
        if lab == 1 and ke > 0:
            put_img(c, man_red, x, 455, CARD_W, CARD_H, a * k * ke, s, r=22)
        rrect(c, x - CARD_W * s / 2, 455 - CARD_H * s / 2, CARD_W * s, CARD_H * s, 22, paint("#e8e2d6", 0.22 * a * k, stroke=1.5))
        la = a * k * (1 - ke)
        draw_icon(c, "check", x + 62, 866, 30, CREAM, ramp(t, t0 + 0.3, t0 + 0.9), 3.2, la)
        text(c, "حقيقية", x - 14, 866, 34, "tajawal-m", CREAM, la)
    # the cut: scissors run down the gap, leaving a dashed line, then a red splice
    kk = ramp(t, T_CUT, T_CUT + 0.8, bezier(0.4, 0, 0.6, 1))
    if T_CUT <= t < T_CUT + 1.4:
        y = lerp(70, 860, kk)
        dash = skia.Paint(AntiAlias=True)
        dash.setColor4f(C(CREAM, 0.7 * a * (1 - kc)))
        dash.setStyle(skia.Paint.kStroke_Style)
        dash.setStrokeWidth(2.2)
        dash.setPathEffect(skia.DashPathEffect.Make([14, 10], 0))
        c.drawLine(960, 70, 960, y, dash)
        scissors(c, 960, y, a * (1 - kc))
    if kc > 0:
        c.drawLine(960, 455 - CARD_H / 2, 960, 455 + CARD_H / 2, paint(RED, 0.9 * a * kc, stroke=4))
        glow(c, 960, 455, 240 * kc, RED, 0.25 * a * kc)
    if ke > 0:
        rrect(c, xb - CARD_W / 2 - 6, 455 - CARD_H / 2 - 6, CARD_W + 12, CARD_H + 12, 26, paint(RED, 0.5 * a * ke, stroke=3, blur=6))


def scissors(c, x, y, a):
    if a <= 0:
        return
    c.save()
    c.translate(x, y)
    c.rotate(90)
    p_ = paint(CREAM, a, stroke=3)
    c.drawCircle(-26, -12, 10, p_)
    c.drawCircle(-26, 12, 10, p_)
    c.drawLine(-17, -8, 26, 6, p_)
    c.drawLine(-17, 8, 26, -6, p_)
    c.restore()


f.sk(cards_l4, T_CARD_A, T_L5 + 0.25, z=10)
f.sfx(T_CARD_A + 0.1, "paper_slide", db=-24)
f.sfx(T_CARD_B + 0.1, "paper_slide:7", db=-24)
f.sfx(T_CUT + 0.25, "snip", db=-10)
f.sfx(T_CUT + 0.8, "snip:9", db=-14)
f.sfx(T_ENEMY + 0.05, "low_hit", db=-9)
f.scene(T_CARD_B + 0.9, "لقطتان حقيقيتان", "بطاقتا مقطع عموديتان: نار، ووجه رجل هادئ، تحت كل منهما «حقيقية».")
f.scene(T_ENEMY + 0.9, "القص", "مقص يمر بينهما، فتلتصقان بوصلة حمراء، ويحمرّ الوجه: «يصنع عدوًّا».")


# ------------------------------------------------------------------ l5: the viewer
CX6 = 560
CARD6 = (CX6 - CARD_W / 2, 95, CARD_W, CARD_H)
f.video("mixkit:144", T_L5, T_STOP + 0.02 - T_L5, src_in=1.5, grade=COLD_RED, z=3, fade=(0.4, 0.0), zoom=(1.04, 1.1),
        pan=((0.04, 0), (0.06, 0)))
f.video("mixkit:22730", T_L5, T_STR - T_L5 + 0.15, src_in=4.0, grade="night_warm", rect=CARD6, z=6, fade=(0.3, 0.15))
STR_IN = max(0.1, 5.0 - (T_STOP - T_STR) * 0.8)   # so the freeze lands on the pensive face (src ≈ 5 s), not on the hands
f.video(STRANGER, T_STR, T_STOP + 0.02 - T_STR, src_in=STR_IN, grade=RED_GRADE, rect=CARD6, z=6, fade=(0.15, 0.0),
        zoom=(1.0, 1.14), speed=0.8)


def card6_frame(c, t, p):
    a = env2(t, T_L5, T_REW + 0.05, 0.3, 0.0)
    rrect(c, CARD6[0] - 3, CARD6[1] - 3, CARD_W + 6, CARD_H + 6, 6, paint("#e8e2d6", 0.3 * a, stroke=2))
    kr = ramp(t, T_STR, T_STOP, bezier(0.5, 0, 0.8, 1))
    rrect(c, CARD6[0] - 8, CARD6[1] - 8, CARD_W + 16, CARD_H + 16, 10, paint(RED, 0.45 * a * kr, stroke=4, blur=8))


def card6_shadow(c, t, p):
    a = env2(t, T_L5, T_REW + 0.05, 0.3, 0.0)
    shadow(c, CX6, 455, CARD_W, CARD_H, a, 6)


f.sk(card6_shadow, T_L5, T_OPEN + 0.05, z=5)
f.sk(card6_frame, T_L5, T_OPEN + 0.05, z=7)


def red_pulse(canvas, t, p):
    k = ramp(t, T_STR, T_STOP, bezier(0.5, 0, 0.9, 1))
    if k <= 0:
        return
    beat = 0.5 + 0.5 * math.sin((t - T_STR) * 2 * math.pi * 0.92) ** 8
    m = gfx_vignette()
    canvas *= 1 - (0.35 * k * (0.7 + 0.3 * beat)) * m[..., None]
    canvas[..., 0] += 0.06 * k * beat * m


_VIG = {}


def gfx_vignette():
    if "m" not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG["m"] = np.clip((d - 0.45) / 0.9, 0, 1) ** 1.4
    return _VIG["m"]


f.draw(red_pulse, T_STR, T_STOP, z=40)
f.amb(T_L5, T_STR + 0.3, "fire", db=-27, fade=(0.3, 0.4))
f.amb(T_STR, T_STOP, "heartbeat_slow", db=-19, fade=(0.6, 0.05))
f.sfx(T_STOP - 2.2, "riser", db=-26)
f.scene(T_L5 + 0.9, "المشاهِد", "يدا المشاهِد على هاتفه، والمقطع العمودي يعرض نارًا: «مشهد يشعل غضبك».")
f.scene(ph("l5", 2).at + 0.5, "الكراهية", "ثم وجه الغريب بالأحمر يقترب، ونبض قلب: «فتكره إنسانًا… لم تكلمه يومًا».")


# ------------------------------------------------------------------ l6: stop the screening
T_FRZ_SRC = STR_IN + (T_STOP - T_STR) * 0.8


_ZM = {}


def zoomed(img, z):
    key = (id(img), z)
    if key not in _ZM:
        h_, w_ = img.shape[:2]
        M = np.float32([[z, 0, (1 - z) * w_ / 2], [0, z, (1 - z) * h_ / 2]])
        _ZM[key] = cv2.warpAffine(img, M, (w_, h_), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return _ZM[key]


def freeze(canvas, t, p):
    bg = gfx.still("mixkit:144", 1.5 + (T_STOP - T_L5), 1920, 1080, GRAY)
    k = ramp(t, T_STOP, T_STOP + 0.6)
    canvas[:] = bg * (1 - 0.25 * k)
    fr = zoomed(gfx.still(STRANGER, T_FRZ_SRC, CARD_W, CARD_H, RED_GRADE), 1.14)
    gray = zoomed(gfx.still(STRANGER, T_FRZ_SRC, CARD_W, CARD_H, GRAY), 1.14)
    gfx.put(canvas, fr * (1 - k) + gray * k, CX6, 455, 1.0)


f.draw(freeze, T_STOP, T_REW, z=8)


def l6_text(c, t, p):
    a = env2(t, T_STOP, T_REW + 0.1, 0.2, 0.3)
    c.drawRect(skia.Rect.MakeXYWH(0, 0, 1920, 1080), paint("#000000", 0.45 * a))
    words(c, L["l6"].text, 1220, 455, t, L["l6"].at - 0.05, 108, "amiri-b", CREAM, a, stagger=0.22)
    # the pause mark on the frozen card
    k = ramp(t, T_STOP, T_STOP + 0.4)
    c.drawRect(skia.Rect.MakeXYWH(CX6 - 30, 455 - 45, 20, 90), paint(CREAM, 0.85 * a * k))
    c.drawRect(skia.Rect.MakeXYWH(CX6 + 10, 455 - 45, 20, 90), paint(CREAM, 0.85 * a * k))


f.sk(l6_text, T_STOP, T_REW + 0.1, z=60)
f.sfx(T_STOP, "projector_stop", db=-9)
f.sfx(T_STOP + 0.02, "tape", db=-16)
f.silence(L["l6"].speechEnd + 0.15, T_REW - 0.05)
f.scene(L["l6"].at + 0.8, "أوقف العرض", "كل شيء يتجمد ويفقد لونه، وعلامة إيقاف على المقطع، والجملة وحدها ثم صمت.")


# ------------------------------------------------------------------ l7: ask for the whole scene
REW_SPEED = 3.0                              # the rewind runs back from the frozen frame, fast and without the red
f.video(STRANGER, T_REW, T_OPEN + 0.45 - T_REW, src_in=max(0.0, T_FRZ_SRC - (T_OPEN + 0.45 - T_REW) * REW_SPEED),
        speed=REW_SPEED, grade=GRAY, rect=CARD6, z=9, reverse=True, zoom=(1.14, 1.0), fade=(0.0, 0.4))
f.sfx(T_REW, "rewind", db=-13)
f.video(STRANGER, T_OPEN, T_BOOK + 0.5 - T_OPEN, src_in=10.0, grade="dawn_amber", z=9, fade=(0.4, 0.5),
        zoom=(1.0, 1.05))
BG_FRZ = None


def open_frame(canvas, t, p):
    """The card opens to the whole 16:9 frame; outside it the frozen grey room remains until it is gone."""
    k = ramp(t, T_OPEN, T_OPEN + 1.3, CAMERA)
    bg = gfx.still("mixkit:144", 1.5 + (T_STOP - T_L5), 1920, 1080, GRAY) * 0.75
    x0 = lerp(CARD6[0], 0, k)
    y0 = lerp(CARD6[1], 0, k)
    x1 = lerp(CARD6[0] + CARD_W, 1920, k)
    y1 = lerp(CARD6[1] + CARD_H, 1080, k)
    m = np.ones((H, W), np.float32)
    m[gfx.P(y0):gfx.P(y1), gfx.P(x0):gfx.P(x1)] = 0
    canvas += (bg - canvas) * m[..., None]


f.draw(open_frame, T_REW, T_OPEN + 1.35, z=10)


def l7_marks(c, t, p):
    a = env2(t, T_WHO, T_BOOK + 0.3, 0.3, 0.35)
    if a <= 0:
        return
    k = ramp(t, T_WHO, T_WHO + 0.8)
    x0, y0, x1, y1 = 250, 120, 1670, 820
    L_ = 70 * k
    p_ = paint(CREAM, 0.9 * a, stroke=3, cap="square")
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        c.drawLine(x, y, x + sx * L_, y, p_)
        c.drawLine(x, y, x, y + sy * L_, p_)
    blink = 1.0 if int(t * 2) % 2 == 0 else 0.25
    c.drawCircle(x0 + 34, y0 + 40, 9, paint(RED, a * k * blink))
    sec = max(0.0, t - T_OPEN) + 9.4
    tc = f"00:00:{int(sec):02d}:{int((sec % 1) * 30):02d}"
    text(c, tc, x0 + 160, y0 + 40, 26, "mono", CREAM, 0.85 * a * k)
    # what was cut: a timeline with a missing piece that slides back in
    kb = ramp(t, T_CUTQ, T_CUTQ + 0.6)
    if kb > 0:
        bx0, bx1, by = 470, 1450, 868
        gap0, gap1 = bx0 + 0.52 * (bx1 - bx0), bx0 + 0.68 * (bx1 - bx0)
        ab = a * kb
        rrect(c, bx0, by - 7, gap0 - bx0 - 4, 14, 7, paint(CREAM, 0.75 * ab))
        rrect(c, gap1 + 4, by - 7, bx1 - gap1 - 4, 14, 7, paint(CREAM, 0.75 * ab))
        kin = ramp(t, ph("l7", 1).end - 0.1, ph("l7", 1).end + 0.8, CAMERA)
        rrect(c, gap0, by - 7 - 40 * (1 - kin), gap1 - gap0, 14, 7, paint(GOLD if kin > 0.98 else RED, ab * (0.4 + 0.6 * kin)))
        if kin < 0.98:
            rrect(c, gap0, by - 9, gap1 - gap0, 18, 8, paint(RED, 0.8 * ab, stroke=1.6))


f.sk(l7_marks, T_WHO, T_BOOK + 0.3, z=60)
f.video("mixkit:4723", T_BOOK, T_L8 + 0.3 - T_BOOK, src_in=0.4, grade="dawn_amber", z=11, fade=(0.5, 0.4),
        zoom=(1.0, 1.06))
f.sfx(T_BOOK + 0.7, "page_turn", db=-19)
f.amb(T_REW + 0.8, T_L8, "room_tone", db=-33, fade=(0.5, 0.4))


def report(c, t, p):
    a = env2(t, T_REP, T_L8 + 0.2, 0.4, 0.35)
    if a <= 0:
        return
    c.drawRect(skia.Rect.MakeXYWH(0, 0, 1920, 1080), paint("#000000", 0.42 * a))
    k = ramp(t, T_REP, T_REP + 0.9)
    draw_icon(c, "shield", 960, 360, 130, CREAM, k, 4.2, a)
    msg = disp(f.script["report"])
    w_ = text_size(msg, "plex-m", 34)[0]
    ka = a * ramp(t, T_REP + 0.4, T_REP + 1.0)
    rrect(c, 960 - w_ / 2 - 40, 520 - 38, w_ + 80, 76, 38, paint("#0b0c0f", 0.72 * ka))
    rrect(c, 960 - w_ / 2 - 40, 520 - 38, w_ + 80, 76, 38, paint(GOLD, 0.7 * ka, stroke=1.6))
    text(c, msg, 960, 522, 34, "plex-m", CREAM, ka)


f.sk(report, T_REP, T_L8 + 0.2, z=62)
f.sfx(T_REP + 0.4, "click:5", db=-24)
f.scene(T_OPEN + 1.6, "المشهد كاملًا", "رجوع سريع، ثم ينفتح المقطع إلى الإطار كله بالألوان: الرجل يفكر في لعبة ويبتسم.")
f.scene(ph("l7", 1).at + 0.9, "ما قُصّ منه", "إطار كاميرا ومؤقت، وشريط زمني تعود إليه القطعة المقصوصة ذهبية.")
f.scene(T_REP + 1.2, "المصادر الرسمية", "كتاب يُقلَّب بضوء دافئ، ثم درع ووسيلة البلاغ: «كلنا أمن» و990.")


# ------------------------------------------------------------------ l8: the whole frame
f.video("mixkit:4537", T_L8, T_WORK + 0.4 - T_L8, src_in=4.0, grade="dawn_amber", z=13, fade=(0.3, 0.4),
        zoom=(1.06, 1.0))


def widen(canvas, t, p):
    k = ramp(t, T_WIDE, T_WIDE + 1.5, CAMERA)
    w = lerp(CARD_W, 1920, k)
    h = lerp(CARD_H, 1080, k)
    cy = lerp(455, 540, k)
    gfx.black_outside(canvas, (960 - w / 2, cy - h / 2, w, h), 0.94)


f.draw(widen, T_L8, T_WIDE + 1.55, z=14)


def widen_edge(c, t, p):
    k = ramp(t, T_WIDE, T_WIDE + 1.5, CAMERA)
    a = env2(t, T_L8, T_WIDE + 1.55, 0.3, 0.2) * (1 - k)
    w, h = lerp(CARD_W, 1920, k), lerp(CARD_H, 1080, k)
    cy = lerp(455, 540, k)
    rrect(c, 960 - w / 2, cy - h / 2, w, h, 22 * (1 - k), paint(GOLD, 0.6 * a, stroke=2))


f.sk(widen_edge, T_L8, T_WIDE + 1.55, z=15)
f.video("mixkit:4872", T_WORK, T_LAND + 0.4 - T_WORK, src_in=5.5, grade="day_soft", z=16, fade=(0.4, 0.4),
        zoom=(1.0, 1.05))
f.video("mixkit:4285", T_LAND, T_DUNE + 0.5 - T_LAND, src_in=2.5, grade="dawn_amber", z=17, fade=(0.45, 0.5))
f.video("mixkit:4149", T_DUNE, T_L9 + 0.6 - T_DUNE, src_in=0.8, grade="dawn_amber", z=18, fade=(0.5, 0.6),
        zoom=(1.14, 1.0))
f.post.set(T_L8, T_L9, grain=0.022, vignette=0.26)
f.amb(T_L8, T_LAND + 0.4, "birds", db=-31, fade=(0.8, 0.6))
f.amb(T_LAND, END + 0.6, "wind_soft", db=-25, fade=(1.2, 1.5))
f.sfx(T_WIDE - 0.1, "whoosh", db=-24)
f.scene(T_WIDE + 0.7, "الإطار كله", "البطاقة العمودية تتسع إلى الإطار الأفقي كله: صديقان يضحكان: «يصير الغريب جارًا».")
f.scene(T_WORK + 0.9, "الخلاف رأي", "زميلان يتحاوران ويبتسمان: «والخلاف رأيًا».")
f.scene(T_DUNE + 1.0, "الوطن أوسع", "صحراء واسعة وقافلة إبل ثم كثبان ذهبية، والكاميرا تبتعد: «أوسع من كل مقطع».")


# ------------------------------------------------------------------ l9: the space between two images
def l9(c, t, p):
    a = env2(t, T_L9, END + 0.1, 0.6, 0.0)
    c.drawColor(C(INK, a))
    boy = sk_still("mixkit:4720", 1.6, 520, 390, "silver")
    face = sk_still(FACE[0], FACE[1], 520, 390, "silver")
    k1 = ramp(t, ph("l9", 1).at - 0.4, ph("l9", 1).at + 1.6, CAMERA)
    sep = 330 + 26 * k1
    for img, x in ((boy, 960 + sep), (face, 960 - sep)):
        shadow(c, x, 480, 520, 390, a, 6)
        put_img(c, img, x, 480, 520, 390, a * 0.92)
    kg = ramp(t, ph("l9", 0).at + 0.6, ph("l9", 0).end + 0.4)
    hh = 390 * kg
    c.drawRect(skia.Rect.MakeXYWH(960 - 2, 480 - hh / 2, 4, hh), paint(GOLD, 0.9 * a))
    glow(c, 960, 480, (140 + 90 * k1) * kg, GOLD, (0.28 + 0.2 * k1) * a)
    words(c, ph("l9", 0).text, 960, 175, t, ph("l9", 0).at - 0.05, 84, "amiri", CREAM, a)
    words(c, ph("l9", 1).text, 960, 805, t, ph("l9", 1).at - 0.05, 96, "amiri-b", GOLD, a, stagger=0.2)


f.sk(l9, T_L9, END + 0.1, z=30)
f.amb(T_L9, END, "room_tone", db=-35, fade=(0.6, 0.8))
f.sfx(ph("l9", 1).at - 1.5, "reverse_swell", db=-25)
f.scene(ph("l9", 1).at + 1.6, "المسافة", "اللقطتان الأوليان متجاورتان، وبينهما خط ذهبي يتسع: «لا تسلّمها إلا لعقلك».")

f.finish()
