#!/usr/bin/env python3
"""EP.005, second picture (founder, 2026-12-30: no icons, every idea a real thing in the room). Plates for tools/film.py.

petrov_film.py <cache> <out> [--only shot,shot] [--draft]     (venv nfq3d; first: petrov_officer.py, tools/petrov_art.py)
For each shot Blender (Cycles) renders, in linear light: one picture per light group and layer, the depth of each layer, where the
live tube picture lies on the curved glass (`uv`), and which small lamp is which (`id`). film.py then plays light, focus, camera
and screens over time. The room is an illustration built from written descriptions (S5, S6), not a copy of a photograph."""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nfq3d.human import Human  # noqa: E402
from petrov_props import Kit, coil, crt, keyboard, phone  # noqa: E402
import petrov_more  # noqa: E402
import petrov_skin  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cache"), ap.add_argument("out"), ap.add_argument("--only"), ap.add_argument("--draft", action="store_true")
ap.add_argument("--res", type=float), ap.add_argument("--spp", type=int), ap.add_argument("--probe", action="store_true"), ap.add_argument("--uv", action="store_true", help="only the pass that says where the live tube pictures lie")
a = ap.parse_args()
C, OUT = Path(a.cache), Path(a.out)
TX, MD, ART = C / "tx", C / "models", C / "art"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
K = Kit(TX)
RED, COLD, GREEN = (1.0, .040, .022), (.62, .84, 1.0), (.42, 1.0, .66)
rng = np.random.default_rng(11)

# ------------------------------------------------------------------ the hall: 8.4 m wide, lit panel and maps on the far wall (y = 6)
wall = K.mat("wall", tex="painted_plaster_wall", scale=.45, val=.62, tint=(.80, .88, .84), rough=.75, bump=.5)
oil = K.mat("oil", tex="painted_plaster_wall", scale=.45, val=.42, tint=(.36, .55, .50), rough=.38, bump=.35)       # oil-painted dado
conc = K.mat("conc", tex="concrete_wall_006", scale=.35, val=.8, sat=.25, rough=.8, bump=.6)
flo = K.mat("flo", tex="painted_plaster_wall", scale=.9, val=.22, tint=(.55, .50, .42), rough=.22, bump=.15)
steel = K.mat("steel", tex="green_metal_rust", scale=1.1, sat=.12, val=.85, rough=.5, tint=(.55, .60, .62))
rackm = K.mat("rack", tex="green_metal_rust", scale=.9, sat=.35, val=1.15, rough=.55, tint=(.60, .68, .64))
black = K.mat("black", (.016, .016, .017), .4, dirt=.3)
K.box("floor", (0, 1, -.1), (9, 14, .1), flo, 0)
K.box("back", (0, 6.1, 0), (9, .2, 3.9), wall, 0)
for sx in (-1, 1):
    K.box("side", (sx * 4.3, 1, 1.35), (.2, 14, 2.6), wall, 0)
    K.box("dado", (sx * 4.29, 1, 0), (.2, 14, 1.35), oil, 0)
    for y in (-2, .4, 2.8, 5.2):
        K.box("pil", (sx * 4.12, y, 0), (.22, .34, 3.7), conc, .01)
K.box("dadob", (0, 6.09, 0), (9, .2, .95), oil, 0)
K.box("ceil", (0, 1, 3.7), (9, 14, .2), conc, 0)
for y in (-1.6, .8, 3.2, 5.4):
    K.box("beam", (0, y, 3.38), (9, .30, .32), conc, .012)
for x, r in ((-3.7, .09), (-3.45, .04), (3.6, .06)):
    K.tube("pipe", [(x, -5, 3.2), (x, 6, 3.2)], r, steel)

# the panel: five back-lit glass cells in a steel box, hung from the ceiling
PW, PH, PZ, PY = 3.10, .98, 2.02, 5.72
start_px = np.load(ART / "start.npy").astype(np.float32)
start_m = K.image_mat("start", start_px, .22, emit=1.0, base=0, coat=.5)
pan = K.mesh("panel", [(-PW / 2, PY, PZ), (PW / 2, PY, PZ), (PW / 2, PY, PZ + PH), (-PW / 2, PY, PZ + PH)], [(0, 1, 2, 3)], start_m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
K.box("pbox", (0, PY + .13, PZ - .05), (PW + .14, .24, PH + .10), steel, .01)
for z in (PZ - .045, PZ + PH):
    K.box("pf", (0, PY - .012, z), (PW + .12, .05, .045), steel, .004)
for i in range(6):
    K.box("pf", (-PW / 2 + PW / 5 * i, PY - .012, PZ), (.034, .05, PH), steel, .004)
for x in (-1.2, 1.2):
    K.tube("hang", [(x, PY + .1, PZ + PH), (x, PY + .1, 3.7)], .012, steel)
# the two electronic maps, dim green, under the panel
maps_m = K.image_mat("maps", np.load(ART / "maps.npy").astype(np.float32), .12, emit=1.0, base=0, coat=.6)
MW, MH = 3.3, 1.14
K.mesh("maps", [(-MW / 2, 5.93, .82), (MW / 2, 5.93, .82), (MW / 2, 5.93, .82 + MH), (-MW / 2, 5.93, .82 + MH)], [(0, 1, 2, 3)], maps_m, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
K.box("mbox", (0, 6.0, .77), (MW + .12, .10, MH + .10), steel, .008)

lamps = [K.mat(f"lamp{i}", c, .3, emit=c, strength=0) for i, c in enumerate(((.9, .85, .7), (.25, .9, .5), (1, .45, .10)))]
copper = K.mat("copper", (.50, .17, .055), .36, 1, dirt=.4)
wires = [K.mat(f"wire{i}", c, .5, dirt=.3) for i, c in enumerate(((.30, .03, .02), (.04, .09, .16), (.34, .30, .20)))]
ID = []                                                           # lamps that film.py can switch one by one


def rack(x, y, rz=0.0, seed=0, w=.60, h=2.05):
    """A relay and switching cabinet: enamel panels, meters, lamp rows, cable looms."""
    r = np.random.default_rng(seed)
    o = [K.box("rk", (0, .26, 0), (w, .52, h), rackm, .008)]
    z = .16
    while z < h - .20:
        hh = r.choice([.16, .22, .30])
        o.append(K.box("unit", (0, -.006, z), (w * .92, .022, hh - .012), rackm, .004))
        for sx in (-1, 1):
            for q in (.02, hh - .035):
                o.append(K.lathe("screw", [(.005, 0), (.005, .002), (.003, .003)], K.mat("screw", (.5, .5, .48), .35, 1, dirt=.4), 12, (sx * w * .43, -.017, z + q), (math.pi / 2, 0, 0)))
        kind = 3 if seed in (21, 22) and hh > .2 else r.integers(3)
        if kind == 0:                                            # a row of indicator lamps over a row of toggles
            for i in range(8):
                x_ = (i - 3.5) * w * .098
                l = K.lathe("lamp", [(.0085, 0), (.0085, .004), (.007, .008), (.003, .010)], lamps[r.choice(3, p=[.6, .25, .15])], 20, (x_, -.018, z + hh * .66), (math.pi / 2, 0, 0))
                ID.append(l)
                o += [l, K.lathe("bez", [(.0115, 0), (.0115, .003), (.0095, .0045)], K.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35), 20, (x_, -.017, z + hh * .66), (math.pi / 2, 0, 0))]
                t = r.random() < .5
                o.append(K.lathe("tog", [(.0024, 0), (.003, .018), (.0016, .020)], K.mat("chrome"), 12, (x_, -.017, z + hh * .26), (math.pi / 2 + (.4 if t else -.4), 0, 0)))
        elif kind == 1:                                          # two meters and a rotary switch
            for sx in (-1, 0, 1):
                if sx:
                    o.append(K.box("meter", (sx * w * .27, -.018, z + hh * .2), (.105, .022, .085), black, .006))
                    o.append(K.box("face", (sx * w * .27, -.0295, z + hh * .2 + .026), (.088, .002, .050), K.mat("dialface", (.62, .60, .50), .5, dirt=.2), .001))
                    nd = K.box("needle", (sx * w * .27, -.031, z + hh * .2 + .028), (.0012, .0008, .040), black, 0, rot=(0, r.uniform(-.7, .7), 0))
                    o.append(nd)
                else:
                    o.append(K.lathe("rot", [(.020, 0), (.020, .010), (.013, .012), (.011, .028), (.009, .030)], black, 32, (0, -.017, z + hh * .45), (math.pi / 2, 0, 0)))
        elif kind == 3:                                          # an open row of relays: copper coils, armatures, clear covers, numbered lamps
            o.append(K.box("well", (0, -.012, z + hh * .16), (w * .84, .010, hh * .50), black, .002))
            for i in range(9):
                x_ = (i - 4) * w * .090
                o.append(K.lathe("coil", [(.004, 0), (.0135, 0), (.0135, .003), (.0118, .004), (.0118, .036), (.0135, .037), (.0135, .040), (.004, .040)], copper, 28, (x_, -.036, z + hh * .24)))
                o.append(K.box("yoke", (x_, -.021, z + hh * .20), (.034, .006, .062), K.mat("yoke", (.42, .43, .42), .35, 1, dirt=.5), .001))
                o.append(K.box("arm", (x_, -.036, z + hh * .24 + .045), (.030, .036, .0025), K.mat("yoke"), .0006, rot=(r.uniform(-.10, .02), 0, 0)))
                for q in (-1, 0, 1):
                    o.append(K.tube("wire", [(x_ + q * .009, -.022, z + hh * .24 + .055), (x_ + q * .009, -.040, z + hh * .24 + .066), (x_ + q * .009, -.026, z + hh * .24 + .080)], .0013, wires[(i + q) % 3]))
                l = K.lathe("lamp", [(.0085, 0), (.0085, .004), (.007, .008), (.003, .010)], lamps[2 if seed == 21 else 0], 20, (x_, -.018, z + hh * .84), (math.pi / 2, 0, 0))
                ID.append(l)
                o += [l, K.lathe("bez", [(.0115, 0), (.0115, .003), (.0095, .0045)], K.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35), 20, (x_, -.017, z + hh * .84), (math.pi / 2, 0, 0))]
        else:                                                    # perforated cover
            for i in range(11):
                o.append(K.box("slot", ((i - 5) * w * .07, -.0172, z + hh * .25), (.010, .002, hh * .5), black, 0))
        z += hh
    return K.group("E_rack", o, (x, y, 0), rz)


for i, x in enumerate((-3.55, -2.92, -2.29)):
    rack(x, 5.45, 0, i)
    rack(-x, 5.45, 0, 10 + i)
RK = rack(-3.05, .55, math.radians(62), 21, .62)                  # the one we go close to
RK2 = rack(-3.36, -.02, math.radians(62), 22, .62)
loom = K.mat("loom", (.05, .05, .045), .5, dirt=.4)
for i in range(7):
    y = -.6 + i * .012
    K.tube("loom", [(-3.9 + .02 * math.sin(i), -3 + t * 8, 2.62 + .05 * math.sin(t * 9 + i * .4) - i * .018) for t in np.linspace(0, 1, 60)], .010, loom)

# ------------------------------------------------------------------ desks, displays, people
crtm = K.mat("tube_glass", (.006, .009, .009), .07, coat=0)
keyl = lamps
SPILL = []                                                        # soft light of each display, group `crt`


def light(name, g, loc, at, w, h, e, col):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", w, h, e, col
    o = K.link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    G[g].append(o)
    return o


G = {"alarm": [], "cold": [], "crt": []}
DECK = .79
far_glass = []
with bpy.data.libraries.load(str(C / "officer.blend")) as (src, dst):
    dst.objects = [o for o in src.objects if o.startswith("OFF_")]
OFF = [o for o in dst.objects if o]
for o in OFF:
    sc.collection.objects.link(o)
OX, OY, OZ = -.16, -.62, -.315
off_e = K.group("E_officer", OFF, (OX, OY, OZ))


def kids(e):
    return [o for o in e.children_recursive if o.type != "EMPTY"]


def crew(x, y, rz):
    e = K.link(bpy.data.objects.new("E_crew", None))
    for o in OFF:
        if "star" in o.name or "button" in o.name:
            continue
        c = o.copy()
        c.parent = e
        sc.collection.objects.link(c)
        CREW.append(c)
    e.location, e.rotation_euler = (x, y, OZ), (0, 0, rz)
    s = K.model(MD, "metal_stool_01", (x, y - .02, 0), rz + .4)       # something to sit on: its top at the height of the seat
    bpy.context.view_layer.update()
    s.scale = (1.1, 1.1, .455 / max((o.matrix_world @ Vector(c)).z for o in kids(s) if o.type == "MESH" for c in o.bound_box))


CREW = []
for x, y in ((-1.30, 2.35), (1.35, 2.35), (0.05, 3.55)):
    K.model(MD, "metal_office_desk", (x, y, 0), math.pi)
    e, g = crt(K, screen=crtm, name="far")
    e.location, e.rotation_euler = (x - .30, y - .12, DECK), (0, 0, math.radians(rng.uniform(-8, 8)))
    far_glass.append(g)
    k_, _ = keyboard(K, .50, keyl, int(x * 10) + 40)
    k_.location = (x + .26, y - .26, DECK)
    light("spill", "crt", (x - .33, y - .20, DECK + .20), (x - .33, y - 1.2, DECK + .3), .28, .22, .9, GREEN)
    crew(x + .04, y - .68, math.radians(rng.uniform(-7, 7)))

K.model(MD, "metal_office_desk", (0, 0, 0), 0)
desk = [o for o in sc.objects if o.parent and o.parent.name.startswith("E_metal_office_desk") and o.parent.location.y == 0]
E1, glass1 = crt(K, .44, .37, .40, crtm, "duty")
E1.location, E1.rotation_euler = (.42, .02, DECK), (0, 0, math.radians(-24))
KB, _ = keyboard(K, .50, keyl, 7)
KB.location, KB.rotation_euler = (-.44, -.10, DECK), (0, 0, math.radians(10))
PHN, HS, WHEEL = phone(K)
PHN.location, PHN.rotation_euler = (.015, .06, DECK), (0, 0, math.radians(-12))
cord = coil(K, (-.115, .115, DECK + .070), (-.10, .20, DECK + .012), sag=.02, side=(-.085, -.03, 0), turns=64, r=.0046, wire=.0013)
light("spill1", "crt", (.36, -.10, DECK + .22), (.12, -.9, DECK + .25), .30, .24, 1.3, GREEN)
sheet_m = K.image_mat("sheet", np.asarray(np.load(ART / "sheet.npy"), np.float32), .82)
SX, SY = .10, -.30
n = 24
V, F, uv = [], [], []
for j in range(n + 1):
    for i in range(n + 1):
        u, v = i / n, j / n
        V.append(((u - .5) * .21, (v - .5) * .297, .0022 + .0035 * (abs(u - .5) * 2) ** 4 + .006 * max(0, u - .82) * max(0, .2 - v) * 28))
for j in range(n):
    for i in range(n):
        q = j * (n + 1) + i
        F.append((q, q + 1, q + n + 2, q + n + 1))
        uv += [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]
sh = K.mesh("sheet", V, F, sheet_m, True, uv)
stack = [K.box("stack", (0, 0, -.006 - .0011 * i), (.212, .299, .001), K.mat("paper", (.70, .66, .57), .9), 0, rot=(0, 0, rng.normal(0, .012))) for i in range(5)]
SH = K.group("E_sheet", [sh, *stack], (SX, SY, DECK + .012), math.radians(7))
pencil = K.group("E_pencil", [K.lathe("pencil", [(.0036, .0148), (.0037, .0165), (.0037, .170), (.0035, .172)], K.aged("pencil", (.150, .016, .014), .34, .25, 1.6), 6),
                             K.lathe("pen_wood", [(.0009, .0036), (.00355, .0172)], K.mat("pen_wood", (.44, .27, .14), .72, dirt=.35), 24), K.lathe("pen_lead", [(.0003, 0), (.00095, .0038)], K.mat("pen_lead", (.030, .030, .032), .34, .4), 16)], (.235, -.40, DECK + .0045))
pencil.rotation_euler = (math.pi / 2, 0, math.radians(16))

_x, _y, _c, _s = (1016 / 2100 - .5) * .21, (.5 - 660 / 2970) * .297, math.cos(math.radians(7)), math.sin(math.radians(7))
STAMP_AT = Vector((SX + _c * _x - _s * _y, SY + _s * _x + _c * _y, DECK + .0147))


def turned(p, n=70):
    """A smooth profile through (radius, height) points, as a lathe cuts it."""
    p = np.array(p)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.stack([np.interp(np.linspace(0, s[-1], n), s, p[:, i]) for i in (0, 1)], 1)
    for _ in range(9):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return [tuple(x) for x in q]


# rubber date stamp: a dark wooden grip on a brass frame
wood = K.mat("grip", (.055, .022, .012), .25, dirt=.3, coat=.6)
brass = K.mat("brass", (.30, .22, .11), .48, 1, dirt=.7)
ST = K.group("E_stamp", [K.box("st_rub", (0, 0, 0), (.071, .026, .004), black, .0008), K.box("st_base", (0, 0, .004), (.075, .030, .012), brass, .002),
                         K.lathe("st_grip", turned([(.007, .014), (.007, .022), (.0125, .030), (.0135, .044), (.0095, .056), (.0125, .072), (.0165, .086), (.0155, .098), (.008, .1035), (.0005, .1045)]), wood, 64)])

# ------------------------------------------------------------------ the hand over the handset
H = Human(C / "mh")
HSKIN = petrov_skin.material()


def hand(target, curl, name):
    """Right forearm and hand; the middle knuckle comes to `target`. curl 0..1 closes the fingers."""
    P = {"upperarm01.R": ("aim", (.20, .60, -.70)), "lowerarm01.R": ("aim", (-.42, .88, -.16), 0)}
    P["wrist.R"] = ("aim", (-.36, .90, -.24), 0)
    base = H.pose(P)
    # the palm must face down: turn the forearm so that the line across the knuckles is level
    k2, k5 = H.joint("finger2-1.R"), H.joint("finger5-1.R")
    f = np.array([-.36, .90, -.24]) / np.linalg.norm([-.36, .90, -.24])
    acr = k5 - k2
    acr -= f * (acr @ f)
    want = np.cross(f, (0, 0, 1)) * 1.0 + np.array([0, 0, -.16])
    want -= f * (want @ f)
    ang = math.degrees(math.atan2(np.cross(acr, want) @ f, acr @ want))
    P["lowerarm02.R"] = ("rot", f, ang * .5)
    P["wrist.R"] = ("rot", f, ang * .5)
    H.pose(P)
    ax = H.joint("finger5-1.R") - H.joint("finger2-1.R")
    ax /= np.linalg.norm(ax)
    for i, (m, s) in enumerate(((2, 1.0), (3, 1.08), (4, 1.12), (5, 1.05))):
        for j, q in ((1, 26), (2, 38), (3, 20)):
            P[f"finger{m}-{j}.R"] = ("rot", ax, -q * curl * s - (6 if j == 1 else 4))
    P["finger1-1.R"] = ("rot", f, -18 * curl)
    P["finger1-2.R"] = ("rot", np.array([0, 0, 1.0]), 14 * curl)
    if curl > 1.2:                                                    # a closed hand: the thumb comes round the bar from this side
        P["finger1-2.R"] = ("rot", ax, 34)
        P["finger1-3.R"] = ("rot", ax, 40)
    X = H.pose(P)
    off = np.asarray(target) - H.joint("finger3-1.R")
    X = X + off
    faces = np.array(H.G["body"])
    wr = H.joint("wrist.R") + off
    keep = [f_ for f_ in faces if np.linalg.norm(X[f_].mean(0) - wr) < .36 and X[f_].mean(0)[0] > OX]
    w_ = H.W[:, [H.order.index(b) for b in H.order if ".R" in b and ("arm" in b or "hand" in b or "finger" in b or "wrist" in b or "metacarpal" in b)]].sum(1)
    keep = [f_ for f_ in keep if w_[f_].mean() > .6]
    ids = np.array(sorted({i for f_ in keep for i in f_}))
    mp = {i: k for k, i in enumerate(ids)}
    o = K.mesh(name, X[ids], [[mp[i] for i in f_] for f_ in keep], bpy.data.materials["off_skin"], True)
    el = H.joint("lowerarm01.R") + off
    d = (el - wr) / np.linalg.norm(el - wr)
    # sleeve: a wool tube with folds, a shirt cuff showing under it
    up = np.cross(d, (1, 0, 0))
    up /= np.linalg.norm(up)
    sd = np.cross(d, up)
    r_ = np.random.default_rng(4)
    V, N, M = [], 64, 60
    for i in range(M):
        t = i / (M - 1)
        c = wr + d * (.030 + .30 * t)
        for q in range(N):
            an = 2 * math.pi * q / N
            rr = .040 + .013 * t + .0022 * math.sin(an * 2 + 9 * t) + .0026 * math.sin(26 * t + 3 * math.sin(an + 1) + an) * min(1, 5 * t) + .0012 * math.sin(61 * t + 5 * an)
            sag = -.004 * (1 - t)
            V.append(c + (up * math.sin(an) * .88 + sd * math.cos(an)) * rr + np.array([0, 0, sag]))
    F_ = [(i * N + q, (i + 1) * N + q, (i + 1) * N + (q + 1) % N, i * N + (q + 1) % N) for i in range(M - 1) for q in range(N)]
    sl = K.mesh(name + "_sleeve", V, F_, bpy.data.materials["off_wool"], True)
    so = sl.modifiers.new("s", "SOLIDIFY")
    so.thickness, so.offset = .0035, -1
    V = []
    for i in range(6):
        c = wr + d * (.018 + .008 * i)
        for q in range(N):
            an = 2 * math.pi * q / N
            V.append(c + (up * math.sin(an) * .86 + sd * math.cos(an)) * (.0345 + .0006 * i) + np.array([0, 0, -.002]))
    F_ = [(i * N + q, (i + 1) * N + q, (i + 1) * N + (q + 1) % N, i * N + (q + 1) % N) for i in range(5) for q in range(N)]
    cu = K.mesh(name + "_cuff", V, F_, bpy.data.materials["off_shirt"], True)
    so = cu.modifiers.new("s", "SOLIDIFY")
    so.thickness, so.offset = .0022, -1
    petrov_skin.dress(H, o, off, HSKIN)
    return [o, sl, cu]


bpy.context.view_layer.update()
hs_top = HS.matrix_world @ Vector((.0, 0, .042))
HAND = hand(np.array(hs_top) + np.array([.004, -.004, .062]), .46, "hand")
_dg = bpy.context.evaluated_depsgraph_get()
_bv = [(BVHTree.FromObject(o, _dg), o.matrix_world.copy()) for o in [*kids(HS), *kids(PHN)] if o.type == "MESH"]


def clearance(dz):
    """Smallest distance (m) from the hand to the telephone if the hand is lifted by dz; negative = inside it."""
    m = 1.0
    for v in HAND[0].data.vertices:
        w = v.co + Vector((0, 0, dz))
        for b, M in _bv:
            q, n_, _, d = b.find_nearest(M.inverted() @ w, .03)
            if q is not None:
                m = min(m, d if (M.inverted() @ w - q).dot(n_) >= 0 else -d)
    return m


LIFT = .030                                                          # fingertips 12 mm above the handset (measured with --probe)
if a.probe:
    for z in np.arange(0, .034, .004):
        z = float(z)
        print(f"probe {z * 1000:.0f} mm:", " ".join(f"{o.name}={min((b.find_nearest(M.inverted() @ (v.co + Vector((0, 0, z))), .05)[3] or 9) for v in HAND[0].data.vertices) * 1000:.1f}" for (b, M), o in zip(_bv, [o for o in [*kids(HS), *kids(PHN)] if o.type == 'MESH']) if o in kids(HS)), flush=True)
    sys.exit()
for o in HAND:
    o.location.z += LIFT

# the same hand closed round the handset, lifted 11 cm off the cradle; the coiled cord follows it. film.py plays the way up
LUP, LROT = Vector((.012, -.030, .110)), (math.radians(-7), math.radians(5), 0)
HS2 = []
bpy.context.view_layer.update()
_e = K.link(bpy.data.objects.new("E_lift", None))
_e.matrix_world = HS.matrix_world.copy()
for o in kids(HS):
    c = o.copy()
    c.parent, c.matrix_parent_inverse, c.matrix_basis = _e, o.matrix_parent_inverse.copy(), o.matrix_basis.copy()
    sc.collection.objects.link(c)
    HS2.append(c)
_e.location += LUP
_e.rotation_euler.x += LROT[0]
_e.rotation_euler.y += LROT[1]
bpy.context.view_layer.update()
_b = _e.matrix_world @ Vector((.012, 0, .030))                      # middle of the bar
HAND2 = hand(np.array(_b) + np.array([-.016, -.030, .034]), 1.36, "grip")
_m = _e.matrix_world @ Vector((-.095, 0, .012))
CORD2 = coil(K, _m, (-.10, .20, DECK + .012), sag=.055, side=(-.045, -.02, 0), turns=74, r=.0046, wire=.0013)

# ------------------------------------------------------------------ two places of their own, away from the hall
WX = 30.0                                                           # a higher command post: a wall map behind glass, people who weigh the report. Generic: no source describes this room
K.box("w_floor", (WX, 0, -.1), (8, 10, .1), flo, 0)
K.box("w_back", (WX, 3.1, 0), (8, .2, 3.6), wall, 0)
K.box("w_dado", (WX, 3.09, 0), (8, .2, .80), oil, 0)
K.box("w_ceil", (WX, 0, 3.3), (8, 10, .2), conc, 0)
for sx in (-1, 1):
    K.box("w_side", (WX + sx * 3.1, 0, 0), (.2, 10, 3.6), wall, 0)
    K.box("w_pil", (WX + sx * 2.1, 2.93, 0), (.26, .16, 3.4), conc, .01)
mW, mH, mZ = 3.0, 2.4, 1.86
mV = [(WX + (i / 12 - .5) * mW, 2.90, mZ + (j / 12 - .5) * mH) for j in range(13) for i in range(13)]
mF = [(j * 13 + i, j * 13 + i + 1, j * 13 + i + 14, j * 13 + i + 13) for j in range(12) for i in range(12)]
MAPG = K.mesh("w_map", mV, mF, crtm, True, [((q % 13) / 12, (q // 13) / 12) for f_ in mF for q in f_])
K.box("w_frame", (WX, 2.99, mZ - mH / 2 - .06), (mW + .14, .12, mH + .12), steel, .01)
for sx in (-1, 0, 1):
    K.box("w_bar", (WX + sx * mW / 2, 2.885, mZ - mH / 2 - .05), (.045, .035, mH + .10), steel, .004)
for z in (mZ - mH / 2 - .045, mZ + mH / 2):
    K.box("w_bar", (WX, 2.885, z), (mW + .10, .035, .045), steel, .004)
CMD0 = len(CREW)
for x, y in ((-.66, .45), (.74, .75)):
    K.model(MD, "metal_office_desk", (WX + x, y + .55, 0), math.pi)
    crew(WX + x + .03, y - .12, math.radians(6 if x < 0 else -8))
    p_, h_, _ = phone(K)
    p_.location, p_.rotation_euler = (WX + x + (.36 if x < 0 else -.42), y + .42, DECK), (0, 0, math.radians(-10))
    K.box("w_pap", (WX + x - .16, y + .36, DECK), (.21, .297, .004), K.mat("paper"), 0, rot=(0, 0, .2))

# the repair round: other things of that night in place of the repeated telephone and back shots (petrov_more.py)
CX, CZ = petrov_more.CX, 2.05
CGL = petrov_more.clock(K, ART, light, RED, COLD)
petrov_more.slip(K, ART, light, RED, COLD)
NOX, NOPEN = petrov_more.NX, petrov_more.strike(K, ART, light, RED, COLD)
TPAP, TUNIT, TLEN = petrov_more.tele(K, ART, light, RED, COLD)
BLINE = petrov_more.board(K, ID, lamps, light, RED, COLD)
RGL = petrov_more.radar(K, crtm, light, RED, COLD, GREEN)
CHAIR = petrov_more.chair(K, .15, -.84, math.radians(-22))
print(f"tele paper {TLEN:.4f} m, his line is lamp {BLINE + 1}", flush=True)

# ------------------------------------------------------------------ lights
light("w_glow", "crt", (WX, 2.75, mZ), (WX, 0, 1.0), mW, mH, 9, GREEN)
light("w_tube", "cold", (WX + .4, -1.4, 3.2), (WX, .6, .6), 1.25, .10, 20, COLD)
light("w_red", "alarm", (WX - 2.6, -.4, 2.5), (WX, 1.0, 1.0), .22, .22, 16, RED)
light("seat", "cold", (-.95, -1.45, 2.05), (.15, -.84, .70), .30, .20, 17.0, COLD)            # falls on his empty chair; off in every other shot
light("panel", "alarm", (0, PY - .06, PZ + PH / 2), (0, 0, 1.0), PW, PH, 205, RED)
TUBES = ((-1.9, 4.3), (1.9, 4.3), (-1.7, .2), (1.9, 1.6), (1.1, -3.3))          # the last one stands behind the camera
for x, y in TUBES:
    light("tube", "cold", (x, y, 3.32), (x, y, 0), 1.25, .10, 15 if y > 1 else 8 if y > 0 else 26, COLD)
light("bench", "cold", (-2.35, .75, 2.05), (-3.02, .5, 1.15), .30, .10, 2.6, (1, .80, .58))       # a work lamp clipped to the cabinet row
tube_m = K.mat("tube_on", (1, 1, 1), .4, emit=COLD, strength=0)
for x, y in TUBES:
    K.box("fix", (x, y, 3.355), (1.34, .16, .05), steel, .006)
    K.lathe("tb", [(.013, -.6), (.013, .6)], tube_m, 16, (x, y, 3.338), (0, math.pi / 2, 0))

sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
r = sc.render
r.engine, r.film_transparent, r.use_persistent_data = "CYCLES", True, True
RES = a.res or (.40 if a.draft else 1.16)
r.resolution_x, r.resolution_y, r.resolution_percentage = int(1080 * RES) // 2 * 2, int(1920 * RES) // 2 * 2, 100
SPP = a.spp or (20 if a.draft else 24)
sc.cycles.adaptive_threshold, sc.cycles.max_bounces, sc.cycles.sample_clamp_indirect = .05, 6, 2.5
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "OPEN_EXR", "RGBA", "32"
cam = K.link(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
cam.data.clip_start = .02
sc.camera = cam


OFFS, E1S, KBS, PHS, HSS, SHS, STS = OFF, kids(E1), kids(KB), [o for o in kids(PHN) if o not in kids(HS)] + [cord], kids(HS), kids(SH), kids(ST)
CMD = [*HAND2, *HS2, CORD2, *kids(CHAIR)]                                        # props of single shots: hidden everywhere else
ALLP = [o for o in sc.objects if o.type in ("MESH", "CURVE", "CURVES", "FONT")]                    # lettering too: without its own depth it is blurred away
# shot: camera, target, lens; layers from far to near; hidden objects; live tubes; groups; numbered lamps
SLX, TLX, BDX, RDX = petrov_more.SX, petrov_more.TX_, petrov_more.BX, petrov_more.RX
SHOTS = {
    "wide": dict(cam=(.10, -2.30, 1.40), at=(-.02, 3.0, 1.62), lens=33.5, layers=[("bg", None), ("fg", OFFS)], hide=HAND + STS, uv=[glass1, *far_glass], groups=("alarm", "cold", "crt")),
    "crt": dict(cam=(.03, -1.02, .955), at=(.06, .60, 1.135), lens=35.5, layers=[("bg", None), ("fg", E1S + desk)], hide=HAND + STS + OFFS + PHS + HSS + SHS, tube_at=((.06, .03), -5), uv=[glass1], groups=("alarm", "cold", "crt")),
    "shoulder": dict(cam=(.36, -1.24, 1.30), at=(-.085, -.45, 1.165), lens=56, layers=[("bg", None), ("fg", OFFS)], hide=HAND + STS, uv=far_glass, groups=("alarm", "cold")),
    "log": dict(cam=(.155, -.505, .985), at=(.094, -.205, .800), lens=60, layers=[("bg", None)], hide=HAND + OFFS, uv=[], groups=("alarm", "cold"), stamp=8),
    "relay": dict(cam=(-2.66, -.12, 1.30), at=(-3.09, .53, 1.19), lens=42, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[], groups=("alarm", "cold"), ids=True),
    "map": dict(cam=(-.03, -.63, 1.12), at=(.395, .00, .985), lens=51, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[glass1], groups=("alarm", "cold", "crt")),
    # the rest of the story
    "duty": dict(cam=(-.50, -1.98, 1.44), at=(-.14, .60, 1.36), lens=41, layers=[("bg", None), ("fg", OFFS)], hide=HAND + STS, uv=[glass1, *far_glass], groups=("alarm", "cold", "crt")),
    "keys": dict(cam=(-.70, -.36, 1.03), at=(-.42, .06, .845), lens=52, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=far_glass, groups=("alarm", "cold", "crt")),
    "phone2": dict(cam=(-.17, -.50, .945), at=(.055, .09, .868), lens=50, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[glass1, *far_glass], groups=("alarm", "cold", "crt")),
    "command": dict(cam=(WX + .10, -2.75, 1.52), at=(WX, 2.0, 1.52), lens=36, layers=[("bg", None)], hide=HAND + STS, uv=[MAPG], groups=("alarm", "cold", "crt")),
    "crew": dict(cam=(-.62, .78, 1.33), at=(-1.42, 2.35, 1.02), lens=43, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=far_glass, groups=("alarm", "cold", "crt"), ids=True),
    "lift": dict(cam=(-.30, -.50, 1.06), at=(.04, .10, .955), lens=43, layers=[("bg", None), ("cd", [CORD2]), ("fg", HAND2 + HS2)], hide=HAND + STS + OFFS + HSS + [cord], show=[*HAND2, *HS2, CORD2], uv=[glass1, *far_glass], groups=("alarm", "cold", "crt")),
    "clock": dict(cam=(CX - .012, -1.25, CZ - .075), at=(CX - .012, 0, CZ - .075), lens=60, layers=[("bg", None), ("fg", [CGL])], hide=[], uv=[], groups=("alarm", "cold")),
    "clockm": dict(cam=(CX + .150, -.50, CZ - .200), at=(CX + .040, -.05, CZ - .062), lens=60, layers=[("bg", None), ("fg", [CGL])], hide=[], uv=[], groups=("alarm", "cold")),
    "slip": dict(cam=(SLX - .060, -.215, .190), at=(SLX - .004, .012, .004), lens=46, layers=[("bg", None)], hide=[], uv=[], groups=("alarm", "cold")),
    "name": dict(cam=(SLX + .050, -.205, .125), at=(SLX - .011, -.016, .004), lens=44, layers=[("bg", None)], hide=[], uv=[], groups=("alarm", "cold")),
    "tele": dict(cam=(TLX - .13, -.30, .345), at=(TLX + .004, .030, .188), lens=60, layers=[("bg", None), ("fg", TUNIT)], hide=[], uv=[TPAP], groups=("alarm", "cold")),
    "board": dict(cam=(BDX - .06, -.52, 1.30), at=(BDX + .052, 0, 1.372), lens=58, layers=[("bg", None)], hide=[], uv=[], groups=("alarm", "cold"), ids=True),
    "radar": dict(cam=(RDX - .16, -.86, 1.42), at=(RDX, 0, 1.115), lens=56, layers=[("bg", None)], hide=[], uv=[RGL], groups=("alarm", "cold", "crt")),
    "blank": dict(cam=(-.075, -.520, .905), at=(.092, -.335, .802), lens=66, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[], groups=("alarm", "cold"), pen=((.040, -.372, DECK + .0186), 128)),
    "sign": dict(cam=(-1.86, 4.72, 1.72), at=(-.55, 5.72, 2.44), lens=33, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[], groups=("alarm", "cold")),
    "walls": dict(cam=(-2.02, 4.66, 1.30), at=(-.42, 5.93, 1.43), lens=37, layers=[("bg", None)], hide=HAND + STS + OFFS + CREW, uv=[], groups=("alarm", "cold")),
    "glass": dict(cam=(.170, -.360, .900), at=(.368, .00, 1.000), lens=37, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[glass1], groups=("alarm", "cold", "crt")),
    # he said no: the word from the printer's sheet, and a pencil that crosses it out
    "no": dict(cam=(NOX + .002, -.092, .128), at=(NOX + .002, .0035, 0), lens=56, layers=[("bg", None), ("fg", NOPEN)], hide=[], uv=[], groups=("alarm", "cold")),
    "chair": dict(cam=(.46, -2.34, 1.52), at=(.09, -.10, .87), lens=31, layers=[("bg", None)], hide=HAND + STS + OFFS + PHS + HSS, show=kids(CHAIR), uv=[glass1, *far_glass], groups=("alarm", "cold", "crt")),
    "macro": dict(cam=(.238, -.335, 1.02), at=(.376, .00, 1.005), lens=60, layers=[("bg", None)], hide=HAND + STS + OFFS, uv=[glass1], groups=("alarm", "cold", "crt")),
}


def shot(ob):
    s = SHOTS[ob]
    cam.location, cam.data.lens = s["cam"], s["lens"]
    cam.data.sensor_fit, cam.data.sensor_height = "VERTICAL", 36
    cam.rotation_euler = (Vector(s["at"]) - Vector(s["cam"])).to_track_quat("-Z", "Y").to_euler()


def emission(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, e = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    build(nt, e)
    return m


def _z(nt, e):
    c = nt.nodes.new("ShaderNodeCameraData")
    nt.links.new(c.outputs["View Z Depth"], e.inputs["Color"])


def _uv(nt, e):
    u = nt.nodes.new("ShaderNodeUVMap")
    s, j = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(u.outputs[0], s.inputs[0])
    nt.links.new(s.outputs[0], j.inputs[0])
    nt.links.new(s.outputs[1], j.inputs[1])
    j.inputs[2].default_value = 1
    nt.links.new(j.outputs[0], e.inputs["Color"])


def _id(nt, e):
    o = nt.nodes.new("ShaderNodeObjectInfo")
    s, j = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeCombineColor")
    s.operation, s.inputs[1].default_value = "DIVIDE", 1000
    nt.links.new(o.outputs["Object Index"], s.inputs[0])
    nt.links.new(s.outputs[0], j.inputs[0])
    j.inputs[2].default_value = 1
    nt.links.new(j.outputs[0], e.inputs["Color"])


depth_m, uv_m, id_m, hold_m = emission("z", _z), emission("uv", _uv), emission("id", _id), emission("hold", lambda nt, e: setattr(e.inputs["Strength"], "default_value", 0))


def go(path, spp, dn):
    sc.cycles.samples, sc.cycles.use_denoising = spp, dn
    sc.cycles.use_adaptive_sampling = dn
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(path))
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    path.unlink()
    return px.reshape(h, w, 4)[::-1]


def power(g):
    for k_, ls in G.items():
        for l in ls:
            l.hide_render = k_ != g or (l.name.startswith("seat") and name != "chair")
    E = lambda m, s: setattr(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", s)
    E(start_m, 7.0 if g == "alarm" else 0), E(maps_m, .55 if g == "cold" else 0), E(tube_m, 7 if g == "cold" else 0)
    for l in lamps:
        E(l, 0 if g != "cold" else 1.6)


def swap(mat_of):
    """Put a pass material on every object; returns the undo."""
    old = []
    for o in ALLP:
        if not o.data.materials:
            continue
        for sl in o.material_slots:
            old.append((o, sl.slot_index if hasattr(sl, "slot_index") else 0, sl.link, sl.material))
        for i, sl in enumerate(o.material_slots):
            sl.link = "OBJECT"
            sl.material = mat_of(o)
    return old


def undo(old):
    for o, i, link, m in old:
        o.material_slots[i].material = None
        o.material_slots[i].link = link


OUT.mkdir(parents=True, exist_ok=True)
np.save(OUT / "tele.npy", np.load(ART / "tele.npy"))                    # the lines film.py types on the teleprinter's paper
for i, o in enumerate(ID):
    o.pass_index = i + 1
for name, s in SHOTS.items():
    if a.only and name not in a.only.split(","):
        continue
    t0, d = time.time(), OUT / name
    d.mkdir(parents=True, exist_ok=True)
    shot(name)
    (x_, y_), rz_ = s.get("tube_at", ((.42, .02), -24))
    E1.location, E1.rotation_euler = (x_, y_, DECK), (0, 0, math.radians(rz_))
    (pl_, pr_) = s.get("pen", ((.235, -.40, DECK + .0045), 16))
    pencil.location, pencil.rotation_euler = pl_, (math.pi / 2, 0, math.radians(pr_))
    near = [o for n_, l in s["layers"] if l for o in l]

    def layer(l, hide=()):
        for o in ALLP:
            o.hide_render = o in s["hide"] or o in hide or (o in CMD and o not in s.get("show", []))
            o.visible_camera = (o in l) if l else (o not in near)
    frames = range(s.get("stamp", 0) + 1) if s.get("stamp") else [None]
    for fr in frames:
        tag = "" if fr is None or fr == s.get("stamp") else f"_f{fr}"
        if s.get("stamp"):                                    # the stamp lifts off the fresh date, then leaves the frame
            if fr == s["stamp"]:
                hid = STS
            else:
                hid = []
                k_ = fr / (s["stamp"] - 1)
                ST.location = STAMP_AT + Vector((.05 * k_ ** 2.2, -.16 * k_ ** 2.4, .15 * k_ ** 1.7))
                ST.rotation_euler = (-.5 * k_ ** 1.5, .25 * k_ ** 2, math.radians(11))
        else:
            hid = []
        for ln, l in s["layers"]:
            layer(l, hid)
            for g in () if a.uv else s["groups"]:
                power(g)
                np.save(d / f"{ln}_{g}{tag}.npy", go(d / "t.exr", SPP if not tag else max(16, SPP // 2), True).astype(np.float16))
            if tag:
                continue
            if a.uv and fr is None:
                power("alarm")
            old = swap(lambda o: depth_m)
            np.save(d / f"{ln}_z.npy", go(d / "t.exr", 4, False).astype(np.float32)[..., [0, 3]].astype(np.float16))
            undo(old)
            glasses = [g_ for g_ in s["uv"] if (g_ in (l or []) or not l and g_ not in near)]
            if glasses:
                old = swap(lambda o: uv_m if o in glasses else hold_m)
                np.save(d / f"{ln}_uv.npy", go(d / "t.exr", 16, False)[..., :3].astype(np.float32))
                undo(old)
            if s.get("ids"):
                idset = set(ID)
                old = swap(lambda o: id_m if o in idset else hold_m)
                np.save(d / f"{ln}_id.npy", go(d / "t.exr", 1, False)[..., :3].astype(np.float32))
                undo(old)
        if fr is not None:
            print("  stamp", fr, round(time.time() - t0), "s", flush=True)
    (d / "cam.json").write_text(json.dumps({"size": [r.resolution_x, r.resolution_y], "lens": s["lens"], "cam": s["cam"], "at": s["at"], "stamp": s.get("stamp", 0)}))
    print(f"{name} {time.time() - t0:.0f} s", flush=True)
