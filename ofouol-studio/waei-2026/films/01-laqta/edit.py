"""Film 1 «اللقطة الثالثة» (الأمن الفكري): the edit, as code.

Run from anywhere:  python3 edit.py [--half] [--stills]
Picture: Mixkit clips under the Mixkit Stock Video Free License (see LICENSES.md) and
graphics drawn in code. Sound: procedural effects only, no music.
SEG holds where each VO segment sits; once the trainee's recording is aligned these
numbers are replaced by the real ones and every block follows.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from cine import Comp, Post, END_CARD, end_card, ease, env, ARGS  # noqa: E402
import gfx  # noqa: E402
from gfx import P  # noqa: E402

SEG = {1: (1.9, 4.3), 2: (5.6, 13.6), 3: (13.6, 21.4), 4: (21.4, 30.4), 5: (30.4, 40.4),
       6: (40.4, 49.4), 7: (49.4, 65.6), 8: (65.6, 71.2)}
BODY = SEG[8][1]
DUR = BODY + END_CARD
WIN = (240, 0, 1440, 1080)          # 4:3 window of the experiment
FACE, FACE_IN = "mixkit:44058", 0.5  # the one face, always the same frames
INK = (236, 233, 226)

post = Post(grain=0.06, vignette=0.38, flicker=0.035, seed=11)
c = Comp("01-laqta", DUR, post=post, title="اللقطة الثالثة")

# ------------------------------------------------------------ 1. hook: leader, then the face
c.draw(gfx.leader(0.0), 0.0, 1.95, z=5)
c.sfx(0.0, "projector_start", db=-6)
c.sfx(1.75, "leader_beep", db=-14)
s, e = SEG[1]
c.video(FACE, s, e - s, src_in=FACE_IN, grade="silver", rect=WIN, zoom=(1.0, 1.06))
c.amb(0.6, 14.2, "projector", db=-22, fade=(1.0, 0.05))
c.mark(s, "انظر إلى هذا الوجه")

# title on black
c.text("اللقطة الثالثة", e + 0.15, SEG[2][0] - 0.05, y=520, size=112, font="Amiri-Bold", color=INK,
       fade=(0.45, 0.35), rise=0, wipe=0.8, z=60)
c.text("الأمن الفكري", e + 0.45, SEG[2][0] - 0.05, y=640, size=30, font="Tajawal-Medium",
       color=(150, 150, 150), fade=(0.4, 0.3), rise=0, z=60)

# ------------------------------------------------------------ 2. the experiment (Kuleshov triad)
s, e = SEG[2]
L = (e - s) / 3
pairs = [("mixkit:4720", 1.0, "حزين؟", "rain"), ("mixkit:22730", 2.0, "غاضب؟", "fire"),
         ("mixkit:49957", 3.0, "مطمئن؟", "room_tone")]
for i, (src, sin, word, snd) in enumerate(pairs):
    a = s + i * L
    b = a + L * 0.45
    c.video(src, a, b - a, src_in=sin, grade="silver", rect=WIN, zoom=(1.04, 1.0))
    c.video(FACE, b, a + L - b, src_in=FACE_IN, grade="silver", rect=WIN, zoom=(1.0, 1.02))
    if i == 0:
        c.draw(gfx.rain(WIN, 1.1, alpha=0.3), a, b, z=20)
    c.text(word, b + 0.15, a + L - 0.05, x=120, y=540, size=58, font="Amiri-Bold", color=INK,
           fade=(0.35, 0.2), rise=10, z=60)
    if snd == "rain":
        c.amb(a, a + L, "rain", db=-24, fade=(0.2, 0.6))
    elif snd == "fire":
        c.amb(a, a + L, "fire", db=-20, fade=(0.1, 0.5))
    else:
        c.amb(a, a + L, "room_tone", db=-30, fade=(0.2, 0.3))
    c.sfx(a, "click", db=-26)
c.draw(gfx.dirt(WIN, 3), 1.9, SEG[3][0], z=30)
c.mark(s, "حزين؟ غاضب؟ مطمئن؟")

# ------------------------------------------------------------ 3. the same face, three times
s, e = SEG[3]
c.sfx(s + 0.55, "projector_stop", db=-12)           # the machine stops: half a second of silence
panels = [(330, 540), (960, 540), (1590, 540)]
pw, ph = 560, 420


def triptych(canvas, t, p, s=s, e=e):
    k = ease((t - (s + 3.4)) / 1.6)                 # slide together
    for j, (x, y) in enumerate(panels):
        cx = x + (960 - x) * k
        a = 1.0 if j == 1 else 1.0 - k
        fr = gfx.still(FACE, FACE_IN + 1.0, pw, ph, "silver")
        gfx.put(canvas, fr, cx, y, a * env(t, s, e, 0.4, 0))
        x0, y0 = gfx.P(cx - pw / 2), gfx.P(y - ph / 2)
        if a > 0.05:
            import cv2
            cv2.rectangle(canvas, (x0, y0), (x0 + gfx.P(pw), y0 + gfx.P(ph)), (0.6 * a,) * 3, max(1, gfx.P(2)), cv2.LINE_AA)


c.draw(triptych, s, s + 5.1, z=15)
for j, word in enumerate(["حزين؟", "غاضب؟", "مطمئن؟"]):
    c.text(word, s + 0.6 + 0.25 * j, s + 3.3, x=panels[j][0], y=800, size=40, font="Amiri-Regular",
           color=(170, 170, 170), fade=(0.3, 0.3), rise=6, z=60)
c.text("الوجه نفسه", s + 1.4, s + 3.3, x=960, y=200, size=54, font="Amiri-Bold", color=INK, fade=(0.4, 0.3), z=60)
c.video(FACE, s + 4.9, e - (s + 4.9), src_in=FACE_IN, grade="silver", rect=WIN, zoom=(1.0, 1.12), fade=(0.25, 0))
c.text("أنت الذي تغيرت", e - 2.2, e, x=960, y=930, size=60, font="Amiri-Bold", color=INK, fade=(0.5, 0.3), z=60)
c.amb(s + 1.1, e, "room_tone", db=-34, fade=(0.8, 0.3))
c.mark(s, "إنه الوجه نفسه")

# ------------------------------------------------------------ 4. between two images
s, e = SEG[4]
c.video("mixkit:2860", s, 3.6, src_in=1.0, grade="silver", zoom=(1.0, 1.12), fade=(0.4, 0.3))
c.amb(s, s + 3.6, "reel", db=-18, fade=(0.3, 0.4))
c.text("قبل أكثر من قرن", s + 0.4, s + 3.4, y=975, size=46, font="Amiri-Regular", color=INK, fade=(0.5, 0.4), z=60)
A = gfx.still(FACE, FACE_IN + 1.0, 420, 315, "silver")
B = gfx.still("mixkit:22730", 3.0, 420, 315, "silver")
t_cut = s + 4.6


def between(canvas, t, p, s=s, e=e):
    k = ease((t - (s + 5.4)) / 1.2)
    a = env(t, s + 3.4, e, 0.5, 0.3)
    xs = gfx.filmstrip(canvas, 960, 470, [A, None, B], 420, 315, gap=36 - 0 * k, a=a)
    # the empty frame between the two images collapses: meaning is born in the cut
    if t > s + 6.4:
        q = ease((t - (s + 6.4)) / 0.8)
        gfx.glow(canvas, 960, 470, 90 + 60 * q, 0.55 * q * a)


c.draw(between, s + 3.4, e, z=15)
c.text("المعنى لا يسكن الصورة", s + 4.0, e, y=740, size=48, font="Amiri-Regular", color=(190, 190, 190),
       fade=(0.5, 0.3), z=60)
c.text("بل يسكن ما بين صورتين", s + 6.3, e, y=830, size=62, font="Amiri-Bold", color=INK, fade=(0.5, 0.3), z=60)
c.sfx(t_cut, "snip", db=-10)
c.sfx(s + 6.2, "tape", db=-14)
c.amb(s + 3.4, e, "projector", db=-28, fade=(0.8, 0.6))
c.mark(s, "قبل أكثر من قرن")

# ------------------------------------------------------------ 5. how extremism is edited
s, e = SEG[5]
c.video("mixkit:10455", s, 3.1, src_in=2.0, grade="silver_dark", zoom=(1.05, 1.15), fade=(0.2, 0))
c.video("mixkit:221", s + 3.1, 2.5, src_in=4.0, grade="silver_dark", zoom=(1.0, 1.06))
c.text("وهكذا يصنع التطرف", s + 0.5, s + 3.0, y=900, size=56, font="Amiri-Bold", color=INK, fade=(0.4, 0.3), z=60)
C1 = gfx.still("mixkit:4401", 6.0, 520, 390, "silver")
C2 = gfx.still("mixkit:22730", 5.0, 520, 390, "silver")
t0 = s + 5.6


def two_truths(canvas, t, p, s=s, e=e, t0=t0):
    k = ease((t - (t0 + 0.6)) / 1.6)
    a = env(t, t0, e, 0.35, 0.3)
    canvas *= (1 - 0.85 * a)
    off = 330 * (1 - k)
    gfx.put(canvas, C1, 960 + 265 + off, 480, a)       # RTL reading: first truth on the right
    gfx.put(canvas, C2, 960 - 265 - off, 480, a)
    if k > 0.98:
        q = ease((t - (t0 + 2.2)) / 0.5)
        gfx.glow(canvas, 960, 480, 70, 0.9 * q * a, (1.0, 0.95, 0.85))


c.draw(two_truths, t0, e, z=15)
c.text("حقيقة", t0 + 0.3, t0 + 2.0, x=1225, y=730, size=40, font="Amiri-Regular", color=(180, 180, 180), fade=(0.3, 0.3), z=60)
c.text("حقيقة", t0 + 0.5, t0 + 2.0, x=695, y=730, size=40, font="Amiri-Regular", color=(180, 180, 180), fade=(0.3, 0.3), z=60)
c.text("وكذبة تصنعها أنت", t0 + 2.3, e, y=800, size=64, font="Amiri-Bold", color=INK, fade=(0.4, 0.3), z=60)
c.amb(s, e, "pulse", db=-20, fade=(1.0, 0.4))
c.amb(s, s + 5.6, "hum", db=-34, fade=(0.5, 0.4))
c.sfx(t0 + 2.2, "low_hit", db=-12)
c.mark(s, "وهكذا يصنع التطرف")

# ------------------------------------------------------------ 6. the three tools
s, e = SEG[6]
cut_fr = gfx.still("mixkit:8757", 4.0, 520, 390, "silver")


def severed(canvas, t, p, s=s, e=e):
    a = env(t, s, s + 2.2, 0.1, 0.15)
    k = ease((t - (s + 0.5)) / 0.9)
    gfx.filmstrip(canvas, 960 + 420 * k, 480, [None, cut_fr, None], 520, 390, a=a * (1 - 0.6 * k))
    import cv2
    for xx in (960 - 290, 960 + 290):
        if t > s + 0.35:
            cv2.line(canvas, (P(xx), P(200)), (P(xx), P(760)), (0.9,) * 3, max(1, P(3)), cv2.LINE_AA)


c.draw(severed, s, s + 2.2, z=15)
c.sfx(s + 0.3, "snip", db=-8)
c.sfx(s + 0.55, "snip:7", db=-10)
c.text("مقطع مبتور", s + 0.4, s + 2.1, y=860, size=56, font="Amiri-Bold", color=INK, fade=(0.2, 0.15), z=60)
c.video("mixkit:25581", s + 2.2, 2.1, src_in=3.0, grade="silver_dark", zoom=(1.08, 1.16))
c.text("صوت بلا وجه", s + 2.4, s + 4.2, y=900, size=56, font="Amiri-Bold", color=INK, fade=(0.15, 0.15), z=60)
c.sfx(s + 2.2, "click:4", db=-14)
c.video("mixkit:4401", s + 4.3, 2.0, src_in=8.0, speed=1.6, grade="silver_dark", zoom=(1.1, 1.2))
c.text("نداء يستعجل قلبك", s + 4.4, s + 6.2, y=900, size=56, font="Amiri-Bold", color=INK, fade=(0.15, 0.15), z=60)
c.amb(s + 4.3, s + 6.3, "stadium_far", db=-26, fade=(0.1, 0.1))
c.video("mixkit:151", s + 6.3, 1.7, src_in=2.0, grade="silver_dark", zoom=(1.0, 1.05), fade=(0, 0.4))
c.text("قبل أن يستأذن عقلك", s + 6.4, s + 8.2, y=900, size=56, font="Amiri-Bold", color=INK, fade=(0.15, 0.3), z=60)
c.sfx(s + 8.0, "low_hit:3", db=-10)
c.mark(s, "مقطع مبتور")

# ------------------------------------------------------------ 7. rewind, then the habits
s, e = SEG[7]
c.video("mixkit:2860", s, 1.9, src_in=4.0, speed=2.5, reverse=True, grade="silver", zoom=(1.12, 1.0))
c.sfx(s, "rewind", db=-10)
c.video("mixkit:10455", s + 1.9, 2.4, src_in=8.0, grade="silver", zoom=(1.0, 1.04), fade=(0, 0.3))
c.video("mixkit:49885", s + 4.3, 4.2, src_in=1.0, grade="silver", zoom=(1.0, 1.05), fade=(0.3, 0.3))
qs = ["من صوره؟", "ومتى؟", "وماذا حذف منه؟"]
for j, q in enumerate(qs):
    c.text(q, s + 2.2 + 1.0 * j, s + 8.3, x=1500 - 360 * j, y=190, size=50, font="Amiri-Bold", color=INK,
           fade=(0.35, 0.3), rise=10, z=60)
c.text("أعده إلى أصله", s + 0.3, s + 1.8, y=975, size=70, font="Amiri-Bold", color=INK, fade=(0.2, 0.2), z=60)
c.video("mixkit:50128", s + 8.5, 3.6, src_in=1.0, grade="silver", zoom=(1.0, 1.06), fade=(0.4, 0.3))
c.video("mixkit:4723", s + 12.1, e - (s + 12.1), src_in=0.5, grade="silver", zoom=(1.04, 1.0), fade=(0.3, 0.3))
c.text("قبل أن تصدق أو تشارك", s + 9.2, e - 0.2, y=150, size=46, font="Tajawal-Bold", color=INK, fade=(0.4, 0.3), z=60)
c.text("المقطع كاملا  ·  المصدر الأصلي  ·  العلماء الثقات والجهات الرسمية", s + 10.0, e - 0.2, y=930, size=38,
       font="Tajawal-Medium", color=INK, fade=(0.5, 0.3), z=60, words=True, stagger=0.25)
c.amb(s + 1.9, e, "birds", db=-28, fade=(1.5, 0.8))
c.amb(s + 1.9, e, "wind_soft", db=-34, fade=(1.5, 0.8))
c.sfx(s + 9.0, "page_turn", db=-18)
c.mark(s, "فإذا رأيت ما يشعل غضبك")

# ------------------------------------------------------------ 8. colour returns
s, e = SEG[8]
c.video(FACE, s, e - s, src_in=0.2, speed=0.6, grade="day_soft", zoom=(1.0, 1.07), fade=(0.6, 0))
post.set(s, DUR, flicker=0.0, grain=0.03, vignette=0.3)
c.text("عقلك...", s + 0.9, e, y=820, size=64, font="Amiri-Bold", color=INK, fade=(0.5, 0.3), z=60)
c.text("لا تدع أحدا يرتب صوره عنك", s + 2.3, e, y=920, size=68, font="Amiri-Bold", color=INK, fade=(0.6, 0.3), wipe=1.0, z=60)
c.text("وعي يحمي العقول", s + 3.6, e, y=110, size=34, font="Tajawal-Medium", color=(220, 216, 208), fade=(0.6, 0.3), z=60)
c.amb(s, e, "room_tone", db=-30, fade=(0.5, 0.4))
c.sfx(e - 0.35, "switch", db=-14)
c.mark(s, "عقلك ليس غرفة مونتاج")

# readable text over footage
for a, b, y, hh in [(SEG[4][0], SEG[4][0] + 3.6, 975, 260), (SEG[7][0], SEG[7][0] + 1.9, 975, 260), (SEG[5][0], SEG[5][0] + 5.6, 900, 300),
                    (SEG[6][0] + 2.2, SEG[6][1], 890, 300), (SEG[7][0] + 1.9, SEG[7][1], 170, 300),
                    (SEG[7][0] + 8.5, SEG[7][1], 930, 280), (SEG[8][0], SEG[8][1], 880, 380)]:
    c.draw(gfx.scrim(y, hh, 0.62, a, b), a, b, z=40)

end_card(c, BODY)

if __name__ == "__main__":
    if "--stills" in ARGS:
        c.render(stills=[0.8, 2.6, 4.9, 6.2, 7.5, 9.0, 11.0, 12.6, 15.0, 17.8, 20.0, 23.0, 26.5, 28.5,
                         31.5, 34.0, 36.5, 39.0, 41.0, 43.0, 45.5, 47.5, 50.5, 53.0, 56.0, 59.0,
                         62.0, 66.5, 69.0, 71.6, 73.0, 75.0])
    else:
        c.render()
