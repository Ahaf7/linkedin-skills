#!/usr/bin/env python3
"""EP.005: flat artwork that goes INTO the 1983 room as printed or back-lit matter (never over the film). petrov_art.py <fonts> <out>
start.png  back-lit red panel, СТАРТ (S5: a large red back-lit screen; S6 and Meduza: the word СТАРТ in big red letters)
sheet.png  duty sheet with typed lines and a rubber-stamped date; a generic form, not a copy of a real document
maps.png   the two dim electronic wall maps (S6)
clock.png  dial of a slave clock; slip.png  the duty order with his rank and name; tele.png  lines for the teleprinter
A third argument makes only some of them: clock,slip,tele"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

F = OUT = Path(".")                                                # set by the command line; film.py only borrows geo()
rng = np.random.default_rng(3)
font = lambda n, s: ImageFont.truetype(str(F / n), s)


def noise(w, h, cell, seed):
    r = np.random.default_rng(seed)
    return np.asarray(Image.fromarray(r.random((max(2, h // cell), max(2, w // cell))).astype(np.float32)).resize((w, h), Image.BICUBIC))


def start(w=3000, h=950):
    """Linear light as 8 bit: five glass cells, tubes behind, letters burning hotter than the field."""
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    f = font("PT_Sans-Narrow-Web-Bold.ttf", 880)
    cw = w / 5
    for i, c in enumerate("СТАРТ"):
        l, t, r, b = d.textbbox((0, 0), c, font=f)
        g = Image.new("L", (r - l, b - t), 0)
        ImageDraw.Draw(g).text((-l, -t), c, fill=255, font=f)
        g = g.resize((int(cw * .72), int(h * .70)), Image.LANCZOS)
        im.paste(g, (int(cw * i + cw * .14), int(h * .15)))
    L = np.asarray(im, np.float32) / 255
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    tubes = .62 + .38 * np.exp(-(((yy / h - .30) / .12) ** 2)) + .34 * np.exp(-(((yy / h - .72) / .12) ** 2))
    tubes *= .86 + .14 * np.cos((xx / cw % 1 - .5) * math.pi)
    tubes *= np.interp(np.arange(w) // cw, range(5), [1.0, .93, 1.03, .88, .97])[None]            # lamps of unequal age
    dirt = np.clip(.72 + .42 * noise(w, h, 90, 1) * noise(w, h, 9, 2) + .10 * noise(w, h, 3, 5), 0, 1.05)
    edge = np.minimum.reduce([xx % cw, cw - xx % cw, yy, h - yy])
    frame = np.clip((edge - 9) / 8, 0, 1)
    field = np.dstack([.34 * tubes, .010 * tubes, .006 * tubes]) + np.dstack([soft * .10, soft * .006, soft * .003])
    ink = np.dstack([1.0 * tubes, .30 * tubes, .17 * tubes])
    v = (field * (1 - L[..., None]) + ink * L[..., None]) * dirt[..., None] * frame[..., None]
    np.save(OUT / "start.npy", v[::-1].astype(np.float16))
    Image.fromarray((np.clip(v, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(OUT / "start.png")


def clock(n=2400):
    """The dial of an electric slave clock of the 1970s, as hung in Soviet institutions: tall narrow numerals, a railway minute track, yellowed enamel. No maker's name."""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    rr = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
    age = noise(n, n, 420, 21)
    p = np.ones((n, n, 3), np.float32) * np.array([.80, .755, .625]) * (.84 + .17 * age + .05 * noise(n, n, 9, 22))[..., None]
    p *= 1 - (np.clip(rr - .55, 0, 1) * (.30 + .75 * noise(n, n, 260, 23)))[..., None] * np.array([.45, .62, .95])          # lamp smoke and age creep in from the rim
    spot = np.clip(noise(n, n, 26, 24) * noise(n, n, 160, 25) - .70, 0, 1) * 1.1
    p *= 1 - spot[..., None] * np.array([.5, .75, 1.0])
    k = Image.new("L", (n, n), 0)
    d, c, R = ImageDraw.Draw(k), n / 2, n / 2
    for q in (.930, .868):
        d.ellipse((c - R * q, c - R * q, c + R * q, c + R * q), outline=225, width=5)
    for i in range(60):
        t = math.radians(i * 6)
        q0, q1, w = (.930, .845, 24) if i % 5 == 0 else (.930, .868, 7)
        d.line([(c + math.sin(t) * R * v, c - math.cos(t) * R * v) for v in (q0, q1)], fill=235, width=w)
    f = font("PT_Sans-Narrow-Web-Regular.ttf", 330)
    for h in range(1, 13):
        t = math.radians(h * 30)
        d.text((c + math.sin(t) * R * .685, c - math.cos(t) * R * .685), str(h), font=f, fill=238, anchor="mm", stroke_width=3)
    d.text((c, c + R * .40), "СДЕЛАНО В СССР", font=font("PT_Sans-Narrow-Web-Regular.ttf", 46), fill=190, anchor="mm")
    k = np.asarray(k.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255 * (.80 + .25 * noise(n, n, 5, 26))
    p = np.clip(p * (1 - np.clip(k, 0, 1)[..., None] * .94), 0, 1)
    np.save(OUT / "clock.npy", p[::-1].astype(np.float16))
    Image.fromarray((p * 255).astype(np.uint8)).save(OUT / "clock.png")


def typed(ink, s, x, y, f, r, pitch=None, v=235):
    """A line as a typewriter strikes it: every letter a little off, a little lighter or darker."""
    pitch = pitch or f.getlength("0") * 1.04
    for i, c in enumerate(s):
        if c == " ":
            continue
        g = Image.new("L", (int(pitch * 2), int(f.size * 1.7)), 0)
        ImageDraw.Draw(g).text((pitch, f.size * .85), c, font=f, fill=int(v * r.uniform(.72, 1)), anchor="mm")
        g = g.rotate(r.normal(0, .7), resample=Image.BICUBIC)
        px, py = int(x + i * pitch - pitch + r.normal(0, 1.6)), int(y - f.size * .85 + r.normal(0, 2.4))
        ink.paste(ImageChops.lighter(ink.crop((px, py, px + g.width, py + g.height)), g), (px, py))


def slip(w=4200, h=2960):
    """The night's duty order: one form, one name. The form is generic; the date, the rank, the post and the name are from the sources (S1, S5, S6)."""
    r = np.random.default_rng(41)
    p = np.ones((h, w, 3), np.float32) * np.array([.79, .735, .615])
    p *= (.88 + .12 * noise(w, h, 420, 42) + .05 * noise(w, h, 6, 43) + .035 * noise(w, h, 2, 44))[..., None]
    fold = np.exp(-((np.mgrid[0:h, 0:w][0] - h * .515 - 5 * noise(w, h, 200, 45)) / 7.0) ** 2)
    p *= (1 - .20 * fold)[..., None]
    form, ink = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(form)
    B, N = (lambda z: font("PT_Sans-Narrow-Web-Bold.ttf", z)), (lambda z: font("PT_Sans-Narrow-Web-Regular.ttf", z))
    d.text((w / 2, 420), "НАРЯД НА ДЕЖУРСТВО", font=B(250), fill=225, anchor="mm")
    M = font("PTM55FT.ttf", 205)
    for y, a, b in ((880, "Дата", "26 сентября 1983 г."), (1330, "Пост", "ДЕЖУРНЫЙ ОФИЦЕР"), (1780, "Звание", "подполковник"), (2230, "Фамилия", "ПЕТРОВ  С. Е.")):
        d.text((330, y), a, font=N(150), fill=205, anchor="ls")
        d.line((960, y + 26, w - 330, y + 26), fill=175, width=6)
        typed(ink, b, 1110, y - 62, M, r)
    d.text((330, 2700), "Подпись", font=N(150), fill=205, anchor="ls")
    d.line((960, 2726, w - 330, 2726), fill=175, width=6)
    F_ = np.asarray(form.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255 * (.75 + .35 * noise(w, h, 4, 46))
    T_ = np.asarray(ink.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255 * np.clip(.55 + .75 * noise(w, h, 7, 47), 0, 1.1)
    p *= 1 - np.clip(F_, 0, 1)[..., None] * np.array([.80, .82, .84])
    p *= 1 - np.clip(T_, 0, 1)[..., None] * np.array([.93, .93, .84])
    np.save(OUT / "slip.npy", (np.clip(p, 0, 1)[::-1] ** 2.2).astype(np.float16))
    np.save(OUT / "slip_h.npy", np.clip(.6 - .45 * np.clip(T_, 0, 1) - .5 * fold + .18 * noise(w, h, 3, 48), 0, 1)[::-1].astype(np.float16))   # letters pressed into the paper
    Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8)).save(OUT / "slip.png")


def tele(rows=15, w=2160, h=76):
    """Lines of a teleprinter, one strip each (coverage 0..255). Groups of figures are texture, not a readable claim; the word is the one on the wall."""
    r, f = np.random.default_rng(61), font("PTM55FT.ttf", 54)
    out = np.zeros((rows, h, w), np.uint8)
    for i in range(rows):
        k = Image.new("L", (w, h + 60), 0)
        s = "=== С Т А Р Т ===" if i in (5, 11) else " ".join("".join(str(x) for x in r.integers(0, 10, 5)) for _ in range((7, 7, 5, 7, 6, 7, 7)[i % 7]))
        typed(k, s, 190 + (430 if "С" in s else 0), h / 2 + 30, f, r, 40, 250)
        a = np.asarray(k.filter(ImageFilter.GaussianBlur(.8)), np.float32)[30:-30] * np.clip(.62 + .6 * noise(w, h, 5, 70 + i), 0, 1)
        out[i] = a.clip(0, 255)
    np.save(OUT / "tele.npy", out)
    Image.fromarray(255 - out.reshape(-1, w)).save(OUT / "tele.png")


def strike(w=3360, h=3200):
    """The printer's sheet from close: groups of figures (texture, not a claim) and the word that is on the wall. film.py crosses it out."""
    r, f = np.random.default_rng(91), font("PTM55FT.ttf", 92)
    p = np.ones((h, w, 3), np.float32) * np.array([.80, .765, .665])
    p *= (.90 + .10 * noise(w, h, 300, 92) + .05 * noise(w, h, 7, 93) + .045 * noise(w, h, 2, 94))[..., None]
    k = Image.new("L", (w, h), 0)
    for i in range(-15, 16):
        y = h / 2 + 104 * i
        if i == 0:
            for _ in range(3):                                        # struck three times over: a heading of the machine
                typed(k, "СТАРТ", w / 2 - 2 * 112, y, font("PTM55FT.ttf", 176), r, 112, 255)
        elif abs(i) > 1:
            typed(k, " ".join("".join(str(x) for x in r.integers(0, 10, 5)) for _ in range(9)), w / 2 - 26.5 * 56, y, f, r, 56, 250)
    T_ = np.asarray(k.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255 * np.clip(.60 + .70 * noise(w, h, 6, 95), 0, 1.1)
    p *= 1 - np.clip(T_, 0, 1)[..., None] * np.array([.93, .93, .86])
    np.save(OUT / "strike.npy", (np.clip(p, 0, 1)[::-1] ** 2.2).astype(np.float16))
    np.save(OUT / "strike_h.npy", np.clip(.6 - .45 * np.clip(T_, 0, 1) + .20 * noise(w, h, 3, 96), 0, 1)[::-1].astype(np.float16))


def sheet(w=2100, h=2970):
    p = np.ones((h, w, 3), np.float32) * np.array([.80, .755, .655])
    p *= (.90 + .10 * noise(w, h, 260, 7) + .05 * noise(w, h, 5, 8) + .03 * noise(w, h, 2, 9))[..., None]
    im = Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8))
    ink = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(ink)
    T, M = font("PT_Sans-Narrow-Web-Bold.ttf", 92), font("PTM55FT.ttf", 44)
    d.text((w / 2, 190), "ЖУРНАЛ ДЕЖУРСТВА", font=T, fill=225, anchor="mm")
    d.text((w / 2, 285), "командный пункт", font=font("PT_Sans-Narrow-Web-Regular.ttf", 56), fill=190, anchor="mm")
    xs = [150, 420, 1480, w - 150]
    y0, y1, n = 980, h - 180, 21
    for x in xs:
        d.line((x, y0, x, y1), fill=170, width=4)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        d.line((150, y, w - 150, y), fill=170 if i > 1 else 220, width=3 if i > 1 else 6)
    for x, t in (((xs[0] + xs[1]) / 2, "Время"), ((xs[1] + xs[2]) / 2, "Содержание"), ((xs[2] + xs[3]) / 2, "Подпись")):
        d.text((x, y0 + 45), t, font=font("PT_Sans-Narrow-Web-Bold.ttf", 52), fill=215, anchor="mm")
    # the rows stay empty: no invented entries
    k = np.asarray(ink.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255 * (.80 + .3 * noise(w, h, 3, 11))
    a = np.asarray(im, np.float32) / 255
    a = a * (1 - np.clip(k, 0, 1)[..., None] * (1 - np.array([.12, .12, .16])))
    # the date stamp: 72 mm wide like the die that makes it; violet ink, uneven pressure, a little askew. Drawn at twice the size
    a = cv2.resize(a.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    s = Image.new("L", (1440, 540), 0)
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, 1428, 528), 24, outline=255, width=17)
    d.text((720, 274), "26 СЕН 1983", font=font("PT_Sans-Narrow-Web-Bold.ttf", 262), fill=255, anchor="mm")
    s = s.rotate(4.0, expand=True, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    sw, sh = s.size
    m = np.asarray(s, np.float32) / 255
    wear = np.clip(1.25 * noise(sw, sh, 90, 21) + .55 * noise(sw, sh, 7, 22) + .36, 0, 1) * np.clip(.60 + .8 * noise(sw, sh, 3, 23), 0, 1)
    m = np.clip(m * wear, 0, .93)
    x, y = 2 * 1016 - sw // 2, 2 * 660 - sh // 2
    a[y:y + sh, x:x + sw] *= 1 - m[..., None] * (1 - np.array([.20, .13, .42]))
    a *= (.97 + .06 * noise(2 * w, 2 * h, 2, 51))[..., None]                       # paper fibre
    w, h = 2 * w, 2 * h
    for cx, cy, r in ((3440, 5120, 300),):                        # ring left by a glass of tea
        yy, xx = np.mgrid[0:h, 0:w]
        q = np.exp(-((np.hypot(xx - cx, yy - cy) - r) / 14) ** 2) * (.4 + .6 * noise(w, h, 80, 31))
        a *= 1 - .22 * q[..., None] * np.array([.5, .8, 1])
    np.save(OUT / "sheet.npy", (np.clip(a, 0, 1)[::-1] ** 2.2).astype(np.float16))
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(OUT / "sheet.png")


def geo():
    """Country outlines (Natural Earth, public domain, via world-atlas) as lon/lat rings."""
    t = json.loads((Path(__file__).resolve().parents[1] / "engine/node_modules/world-atlas/countries-50m.json").read_text())
    s, tr = t["transform"]["scale"], t["transform"]["translate"]
    arcs = []
    for a in t["arcs"]:
        q = np.cumsum(np.array(a, float), 0)
        arcs.append(q * s + tr)
    out = {}
    for g in t["objects"]["countries"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
        rings = []
        for poly in polys:
            for ring in poly:
                pts = [arcs[i] if i >= 0 else arcs[~i][::-1] for i in ring]
                rings.append(np.concatenate([p if k == 0 else p[1:] for k, p in enumerate(pts)]))
        out.setdefault(str(g.get("id")), []).extend(rings)
    return out


SOVIET = ["643", "804", "112", "398", "860", "795", "417", "762", "268", "051", "031", "498", "440", "428", "233"]


def maps(w=2600, h=900):
    G = geo()
    whole = Image.new("L", (w, h), 0)

    def half(x0, ids, lon0, box):
        im = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(im)
        lo0, lo1, la0, la1 = box
        merc = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2))
        k = min(1160 / math.radians(lo1 - lo0), 760 / (merc(la1) - merc(la0)))
        cx, cy = x0 + 640, 450
        def P(q):
            lo = (q[:, 0] - lon0 + 540) % 360 - 180
            la = np.clip(q[:, 1], -80, 83)
            return np.c_[cx + k * np.radians(lo - ((lo0 + lo1) / 2 - lon0)), cy - k * (np.log(np.tan(np.pi / 4 + np.radians(la) / 2)) - (merc(la0) + merc(la1)) / 2)]
        for i in ids:
            for r in G.get(i, []):
                p = P(r)
                if len(p) > 6 and np.ptp(p[:, 0]) < 1300:
                    d.polygon([tuple(x) for x in p], fill=70)
        for i in ids:
            for r in G.get(i, []):
                p = P(r)
                if len(p) > 6 and np.ptp(p[:, 0]) < 1300:
                    d.line([tuple(x) for x in p] + [tuple(p[0])], fill=235, width=4)
        land = np.asarray(im, np.float32)                            # the land is a field of small lamps behind the glass, the borders are engraved lines
        yy, xx = np.mgrid[0:h, 0:w]
        dots = np.clip(1.25 - np.hypot(xx % 10 - 4.5, yy % 10 - 4.5) / 3.4, 0, 1) * (.55 + .45 * np.random.default_rng(x0 + 5).random((h // 10 + 1, w // 10 + 1)).repeat(10, 0).repeat(10, 1)[:h, :w])
        im = Image.fromarray(np.where(land > 200, land, land * 1.9 * dots).clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for q in range(9):
            d.line((x0 + 50 + q * 147, 40, x0 + 50 + q * 147, h - 40), fill=58, width=2)
        for q in range(6):
            d.line((x0 + 50, 40 + q * 164, x0 + 1230, 40 + q * 164), fill=58, width=2)
        d.rectangle((x0 + 50, 40, x0 + 1230, h - 40), outline=150, width=5)
        b = (x0 + 48, 38, x0 + 1233, h - 37)                          # nothing of one map runs into the other
        whole.paste(im.crop(b), b[:2])
    half(0, SOVIET, 100, (18, 192, 34, 78))
    half(1300, ["840"], -97, (-129, -63, 22, 52))
    im = whole
    v = np.asarray(im, np.float32) / 255 * (.7 + .5 * noise(w, h, 70, 41))
    v = v + .35 * np.asarray(im.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    np.save(OUT / "maps.npy", (v[::-1, :, None] * np.array([.30, 1.0, .58])).astype(np.float16))
    Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).save(OUT / "maps.png")


if __name__ == "__main__":
    F, OUT = Path(sys.argv[1]), Path(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    for f in sys.argv[3].split(",") if len(sys.argv) > 3 else ("start", "sheet", "maps", "clock", "slip", "tele", "strike"):
        globals()[f]()
