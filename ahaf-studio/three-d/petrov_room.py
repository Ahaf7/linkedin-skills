#!/usr/bin/env python3
"""EP.005 control room: every room plate of the reel from ONE Blender scene (bpy, Cycles).

Usage (venv nfq3d): petrov_room.py <models_dir> <out_dir> [--only cam,cam] [--draft]
The approved mix (CLAUDE.md, "Approved look for 3D shots"): for each camera Blender computes the light once, in two groups
(`cold`: ceiling tubes, instruments; `alarm`: the red wall screen and beacon) and two layers (room / foreground), as linear
half floats with the exact geometry; engine/src/library/Baked.tsx projects them, so camera, alarm pulse and cut-off are live.
The room is an illustration, not a reconstruction of Serpukhov-15: no picture of the real hall was available.
Models: Poly Haven (CC0), listed in projects/petrov/assets.md. Desk phone, wall screen, room and figure are our own."""
import argparse
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("models"), ap.add_argument("out"), ap.add_argument("--only"), ap.add_argument("--draft", action="store_true")
a = ap.parse_args()
OUT = Path(a.out)
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
RED, COLD = (1.0, 0.045, 0.03), (0.55, 0.78, 1.0)


def mat(name, color, rough=0.6, metal=0.0, noise=0.0, bump=0.0, scale=6.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    if emit:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*emit, 1), strength
    if noise or bump:
        tc, n = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, 8, 0.62
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if noise:
            r = nt.nodes.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.72
            r.color_ramp.elements[0].color = (*[c * (1 - noise) for c in color], 1)
            r.color_ramp.elements[1].color = (*[min(1, c * (1 + noise)) for c in color], 1)
            nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
            nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.01
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def add(ob):
    sc.collection.objects.link(ob)
    return ob


def box(name, x, y, z, w, d, h, m, bev=0.004):
    """Box centred on x, y with its base at z."""
    me = bpy.data.meshes.new(name)
    v = [(sx * w / 2, sy * d / 2, sz * h) for sz in (0, 1) for sy in (-1, 1) for sx in (-1, 1)]
    me.from_pydata(v, [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    ob = add(bpy.data.objects.new(name, me))
    ob.location = (x, y, z)
    me.materials.append(m)
    if bev:
        b = ob.modifiers.new("b", "BEVEL")
        b.width, b.segments = bev, 3
    return ob


def loft(name, rings, m, n=40, sub=1):
    """Closed body from elliptical rings: (x, y, z, rx, ry[, power])."""
    v, f = [], []
    for r in rings:
        x, y, z, rx, ry = r[:5]
        p = r[5] if len(r) > 5 else 1.0
        for i in range(n):
            t = 2 * math.pi * i / n
            c, s = math.cos(t), math.sin(t)
            v.append((x + rx * math.copysign(abs(c) ** p, c), y + ry * math.copysign(abs(s) ** p, s), z))
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    f += [tuple(reversed(range(n))), tuple((len(rings) - 1) * n + i for i in range(n))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(m)
    me.shade_smooth()
    ob = add(bpy.data.objects.new(name, me))
    if sub:
        s = ob.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = sub
    return ob


def tube(name, pts, r, m, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", r, 5, 10
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts):
        p.co = (*q, 1)
    s.use_endpoint_u, s.order_u, s.use_cyclic_u = True, 3, cyclic
    cu.materials.append(m)
    return add(bpy.data.objects.new(name, cu))


def model(n, loc, rz=0.0, scale=1.0, drop=()):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{a.models}/{n}/{n}.gltf")
    new = [o for o in bpy.data.objects if o not in old]
    e = add(bpy.data.objects.new("E_" + n, None))
    for o in new:
        if any(d in o.name for d in drop):
            bpy.data.objects.remove(o)
        elif o.parent is None:
            o.parent = e
    e.location, e.rotation_euler, e.scale = loc, (0, 0, rz), (scale,) * 3
    bpy.context.view_layer.update()            # some models have their origin above the base: stand them on `loc`
    e.location.z += loc[2] - min((o.matrix_world @ Vector(c)).z for o in e.children_recursive if o.type == "MESH" for c in o.bound_box)
    return [o for o in e.children_recursive if o.type == "MESH"]


# ------------------------------------------------------------------ room: 8 m wide, the wall screen at y = 5
concrete = mat("concrete", (0.17, 0.19, 0.20), 0.85, noise=0.35, bump=0.35, scale=2.2)
floor = mat("floor", (0.055, 0.065, 0.07), 0.32, noise=0.4, bump=0.08, scale=3)
steel = mat("steel", (0.12, 0.15, 0.155), 0.5, 0.35, noise=0.25, bump=0.05, scale=9)
panel = mat("panel", (0.16, 0.21, 0.20), 0.55, 0.1, noise=0.2, bump=0.05, scale=12)
black = mat("bakelite", (0.012, 0.012, 0.013), 0.28)
cloth = mat("cloth", (0.045, 0.055, 0.045), 0.95, noise=0.3, bump=0.25, scale=60)
skin = mat("skin", (0.20, 0.115, 0.08), 0.6)
hair = mat("hair", (0.018, 0.014, 0.012), 0.75, bump=0.5, scale=90)
box("floor", 0, 1, -0.1, 9, 12, 0.1, floor, 0)
box("wall_back", 0, 5.35, 0, 9, 0.2, 3.6, concrete, 0)
box("wall_l", -4.3, 1, 0, 0.2, 12, 3.6, concrete, 0)
box("wall_r", 4.3, 1, 0, 0.2, 12, 3.6, concrete, 0)
box("ceil", 0, 1, 3.5, 9, 12, 0.2, concrete, 0)
for y in (-1.5, 1.2, 3.9):
    box("beam", 0, y, 3.22, 9, 0.28, 0.3, concrete, 0.01)
for x in (-4.05, 4.05):
    tube("pipe", [(x, -4, 2.9), (x, 5.2, 2.9)], 0.06, steel)
    tube("pipe2", [(x * 0.985, -4, 2.72), (x * 0.985, 5.2, 2.72)], 0.03, steel)

# the wall screen: 3.6 x 2.1 m, frame, glass that glows red in the alarm group
box("frame", 0, 5.2, 0.92, 4.0, 0.14, 2.44, steel, 0.02)
SCREEN = (0, 5.12, 1.10, 3.6, 2.08)            # x, y, z0, w, h: also printed as corners for the engine
glass_m = mat("wallscreen", (0.01, 0.012, 0.014), 0.25, emit=RED, strength=0.0)
box("wallscreen", 0, 5.125, SCREEN[2], SCREEN[3], 0.02, SCREEN[4], glass_m, 0)
lamp_m = mat("indicator", (0.02, 0.02, 0.02), 0.3, emit=(0.55, 0.8, 0.9), strength=2.5)
for side in (-1, 1):                          # instrument racks left and right of the screen
    for k in range(2):
        x = side * (2.65 + k * 0.78)
        box("rack", x, 4.75, 0, 0.72, 0.7, 2.25, panel, 0.012)
        for r in range(6):
            box("unit", x, 4.385, 0.25 + r * 0.32, 0.62, 0.03, 0.27, steel, 0.006)
            for c in range(5):
                if (r * 7 + c * 3 + k + side) % 4 == 0:
                    box("led", x - 0.22 + c * 0.11, 4.366, 0.36 + r * 0.32, 0.018, 0.01, 0.018, lamp_m, 0)
                else:
                    ob = loft("knob", [(0, 0, 0, 0.018, 0.018), (0, 0, 0.022, 0.016, 0.016)], black, 14, 0)
                    ob.location, ob.rotation_euler = (x - 0.22 + c * 0.11, 4.37, 0.37 + r * 0.32), (math.pi / 2, 0, 0)

# desks: what the sources describe (S6 Rodina: lamps, flickering "video control devices", service phones; the officer's own
# monitor shows the Earth's limb, half in sun, half in night, and stays clean). Shapes are ours; no labels.
key_m, key2_m = mat("key", (0.30, 0.31, 0.28), 0.5), mat("key_dark", (0.035, 0.04, 0.04), 0.45)


def console(x, y, rz=0.0, w=0.54, seed=0):
    """A low sloped control panel: rows of keys, a few steady lamps, no text."""
    d, h0, h1 = 0.24, 0.035, 0.125
    me = bpy.data.meshes.new("console")
    v = [(sx * w / 2, sy * d / 2, z) for sx in (-1, 1) for sy, z in ((-1, 0), (1, 0), (1, h1), (0.62, h1), (-1, h0))]
    me.from_pydata(v, [], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)])
    me.materials.append(panel)
    body = add(bpy.data.objects.new("console", me))
    bv = body.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = .005, 3
    y0, y1 = -d / 2, .62 * d / 2
    tilt = math.atan2(h1 - h0, y1 - y0)
    out = [body]
    for r_ in range(4):
        for c in range(12):
            if c in (3, 8):
                continue
            k, u = (r_ * 5 + c * 3 + seed) % 11, (r_ + .75) / 4.5
            lamp = r_ == 3 and k % 3 == 0
            o = box("key", 0, 0, 0, .024, .022, .004 if lamp else .009, lamp_m if lamp else (key2_m if k < 3 else key_m), 0 if lamp else .002)
            o.location = ((c - 5.5) * w / 13.5, y0 + (y1 - y0) * u, h0 + (h1 - h0) * u)
            o.rotation_euler = (tilt, 0, 0)
            o.parent = body
            out.append(o)
    body.location, body.rotation_euler = (x, y, 0.79), (0, 0, rz)
    return out


def limb_image(n=512):
    """What the monitor shows: a dark planet edge, one half lit, black sky, no trails."""
    import numpy as np
    yy, xx = np.mgrid[0:n, 0:n] / n
    r_ = np.hypot(xx - .5, (yy + 1.02) * 1.0)
    disc = np.clip((1.52 - r_) / .006, 0, 1)
    sun = 1 / (1 + np.exp((xx - .52 - .10 * (yy - .3)) / .035))
    rim = np.exp(-((r_ - 1.52) / .014) ** 2)
    v = disc * (.025 + .52 * sun * (.86 + .14 * np.sin(xx * 23 + 3 * np.sin(yy * 13)) * np.sin(yy * 31))) + rim * (.10 + .75 * sun)
    v *= .80 + .20 * (np.arange(n) % 6 < 3)[:, None]                     # scan lines
    v *= np.clip(1.25 - 2.2 * np.maximum(abs(xx - .5), abs(yy - .5)) ** 2, 0, 1)
    px = np.dstack([v * .62, v, v * .86, np.ones_like(v)]).astype(np.float32)
    im = bpy.data.images.new("limb", n, n, float_buffer=True)
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


vku_m = mat("vku_glass", (0.008, 0.012, 0.012), 0.12, emit=(1, 1, 1), strength=0.0)
_nt = vku_m.node_tree
_tex = _nt.nodes.new("ShaderNodeTexImage")
_tex.image = limb_image()
_nt.links.new(_tex.outputs["Color"], _nt.nodes["Principled BSDF"].inputs["Emission Color"])
bezel_m = mat("bezel", (0.03, 0.034, 0.034), 0.5)


def monitor(x, y, rz=0.0, s=1.0):
    """A small steel-cased picture monitor, 30 cm wide, slightly tilted up."""
    w, h, d = .30 * s, .255 * s, .30 * s
    body = box("vku", 0, 0, 0, w, d, h, panel, .012)
    out = [body, box("bezel", -.022 * s, -d / 2 - .004, .030 * s, w * .78, .016, h * .80, bezel_m, .010)]
    me = bpy.data.meshes.new("vku_glass")
    N, v, f, uv = 14, [], [], []
    for j in range(N + 1):
        for i in range(N + 1):
            a_, b_ = i / N * 2 - 1, j / N * 2 - 1
            v.append((-.022 * s + a_ * w * .34, -d / 2 - .012 - .012 * s * (1 - a_ * a_) * (1 - b_ * b_ * .8), .030 * s + h * .40 + b_ * h * .335))
            uv.append((i / N, j / N))
    for j in range(N):
        for i in range(N):
            q = j * (N + 1) + i
            f.append((q, q + 1, q + N + 2, q + N + 1))
    me.from_pydata(v, [], f)
    lay = me.uv_layers.new()
    for lp in me.loops:
        lay.data[lp.index].uv = uv[lp.vertex_index]
    me.materials.append(vku_m)
    me.shade_smooth()
    out.append(add(bpy.data.objects.new("vku_glass", me)))
    for k in range(4):
        o = loft("vku_knob", [(0, 0, 0, .009, .009), (0, 0, .012, .008, .008)], black, 14, 0)
        o.location, o.rotation_euler = (w * .43, -d / 2 - .001, (.05 + k * .045) * s), (math.pi / 2, 0, 0)
        out.append(o)
    e = add(bpy.data.objects.new("E_vku", None))
    for o in out:
        o.parent = e
    e.location, e.rotation_euler = (x, y, .796), (math.radians(-3), 0, rz)
    return out


for x in (-1.35, 1.35):
    model("metal_office_desk", (x, 2.7, 0), math.pi)
    console(x + .22, 2.58, 0, 0.5, int(x * 10))
    monitor(x - .32, 2.68)
model("metal_office_desk", (0, 0, 0), 0)
DESK_L, DESK_R = console(-0.42, 0.14, 0.16, .50, 1), monitor(0.50, 0.20, -0.30)
paper = mat("paper", (0.42, 0.40, 0.35), 0.9, noise=0.06, scale=30)
for sx in (-1, 1):                            # the duty log: an open book, no readable text
    pg = box("log", 0.20 + sx * 0.108, -0.27, 0.792, 0.21, 0.29, 0.012, paper, 0.005)
    pg.rotation_euler = (0, sx * 0.03, 0)
pen = tube("pen", [(0.25, -0.36, 0.812), (0.33, -0.24, 0.812)], 0.004, black)

# desk phone (own model) at its true size: a plain Soviet office set of the 1970s-80s, 21 cm wide, flat wedge body,
# straight handset lying across the back. (The first version was a 26 cm pre-war shape.)
PX, PY, PZ = 0.10, 0.06, 0.79
ivory = mat("phone_ivory", (0.40, 0.37, 0.29), 0.36)
grey = mat("phone_grey", (0.085, 0.09, 0.088), 0.4)
me = bpy.data.meshes.new("phone_body")
prof = [(-.095, 0), (.080, 0), (.085, .050), (.080, .066), (.018, .066), (.010, .070), (-.088, .030), (-.097, .022)]    # y, z from the side
v = [(sx * (.105 - (.007 if z > .03 else 0)), y, z) for sx in (-1, 1) for y, z in prof]
np_ = len(prof)
me.from_pydata(v, [], [tuple(range(np_)), tuple(reversed(range(np_, 2 * np_)))] + [(i, i + np_, (i + 1) % np_ + np_, (i + 1) % np_) for i in range(np_)])
me.materials.append(ivory)
body = add(bpy.data.objects.new("phone_body", me))
bv = body.modifiers.new("b", "BEVEL")
bv.width, bv.segments = .006, 4
dial = loft("phone_dial", [(0, 0, 0, .040, .040), (0, 0, .006, .039, .039), (0, 0, .0066, .016, .016), (0, 0, .009, .015, .015)], grey, 48, 0)
dial.location, dial.rotation_euler = (0, -.042, .0495), (math.atan2(.040, .098), 0, 0)
holes, hole_m = [], mat("hole", (0.36, 0.34, 0.28), 0.6)
for i in range(10):
    t = math.radians(-20 + i * 29)
    h = loft("hole", [(0, 0, 0, .0056, .0056), (0, 0, .0005, .0056, .0056)], hole_m, 16, 0)
    h.data.shade_flat()
    h.parent, h.location = dial, (.0285 * math.cos(t), .0285 * math.sin(t), .0063)
    holes.append(h)
for sx in (-1, 1):
    pr = box("prong", sx * .040, .049, .064, .020, .034, .010, ivory, .003)
    pr.parent = body
HAND = [box("hs_bar", 0, 0, .012, .150, .026, .020, ivory, .008)]
for sx in (-1, 1):
    HAND.append(box("hs_cup", sx * .085, 0, -.010, .050, .046, .036, ivory, .012))
hs = add(bpy.data.objects.new("handset", None))
for o in HAND:
    o.parent = hs
hs.location = (0, .049, .070)
root = add(bpy.data.objects.new("phone", None))
for o in (body, dial, hs):
    o.parent = root
root.location, root.rotation_euler, root.scale = (PX, PY, PZ), (0, 0, math.radians(-14)), (1.0,) * 3
cord_pts = []
for i in range(260):
    t = i / 259
    x, y = PX - .10 - .13 * t, PY + .05 - .11 * math.sin(t * math.pi)
    cord_pts.append((x + .007 * math.cos(i * 0.9), y + .007 * math.sin(i * .9) * .4, PZ + .010 + .007 * math.sin(i * .9)))
tube("cord", cord_pts, .0022, grey)
PHONE = [body, dial, *HAND, *holes, *body.children]

# ------------------------------------------------------------------ the duty officer: from behind only, no face
OX, OY = -0.02, -0.80
fig = [
    loft("torso", [(OX, OY, .50, .175, .13), (OX, OY, .62, .180, .135), (OX, OY + .01, .78, .172, .125), (OX, OY + .02, .92, .185, .125),
                   (OX, OY + .03, 1.03, .205, .118), (OX, OY + .035, 1.10, .205, .104), (OX, OY + .04, 1.145, .172, .088), (OX, OY + .045, 1.180, .120, .078),
                   (OX, OY + .05, 1.19, .085, .066), (OX, OY + .055, 1.215, .066, .062)], cloth, 48, 2),
    loft("collar", [(OX, OY + .055, 1.185, .076, .072), (OX, OY + .06, 1.235, .066, .066), (OX, OY + .06, 1.238, .058, .058)], cloth, 40),
    loft("neck", [(OX, OY + .06, 1.17, .068, .066), (OX, OY + .07, 1.25, .063, .066), (OX, OY + .08, 1.32, .063, .072)], skin, 32),
    loft("head", [(OX, OY + .10, 1.265, .030, .035), (OX, OY + .10, 1.285, .054, .066), (OX, OY + .095, 1.32, .068, .085), (OX, OY + .09, 1.36, .075, .094),
                  (OX, OY + .088, 1.40, .077, .098), (OX, OY + .088, 1.44, .074, .094), (OX, OY + .09, 1.47, .060, .076), (OX, OY + .09, 1.488, .034, .042)], skin, 40, 2),
    loft("hair", [(OX, OY + .066, 1.285, .058, .066), (OX, OY + .068, 1.315, .070, .078), (OX, OY + .070, 1.35, .0785, .089), (OX, OY + .075, 1.40, .0815, .096), (OX, OY + .08, 1.44, .079, .098),
                  (OX, OY + .083, 1.475, .065, .084), (OX, OY + .086, 1.500, .036, .046)], hair, 40, 2),
]
tx = bpy.data.textures.new("strands", "CLOUDS")
tx.noise_scale, tx.noise_depth = 0.022, 3
for n_, st in (("hair", .009), ("torso", .006)):
    d = bpy.data.objects[n_].modifiers.new("d", "DISPLACE")
    d.texture, d.strength, d.mid_level, d.texture_coords = tx, st, 0.5, "LOCAL"
for sx in (-1, 1):
    ear = loft("ear", [(0, 0, -.028, .006, .010), (0, 0, -.01, .010, .017), (0, 0, .012, .011, .020), (0, 0, .028, .006, .012)], skin, 20)
    ear.location, ear.rotation_euler = (OX + sx * .077, OY + .10, 1.372), (0, sx * .16, 0)
    fig.append(ear)
    # upper arm down and forward to the elbow, forearm on the desk
    arm = tube("arm", [(OX + sx * .165, OY + .03, 1.085), (OX + sx * .215, OY + .03, 1.03), (OX + sx * .25, OY + .10, .92), (OX + sx * .265, OY + .20, .845),
                       (OX + sx * .22, OY + .38, .835), (OX + sx * .15, OY + .50, .83)], .054, cloth)
    fig.append(arm)
    bd = box("board", OX + sx * .135, OY + .045, 1.128, .115, .048, .010, mat("board", (0.10, 0.085, 0.03), 0.7), .003)
    bd.rotation_euler = (0, sx * .30, 0)
    fig.append(bd)
chair = [box("chair_back", OX, OY - .20, .62, .40, .035, .30, mat("chair", (0.05, 0.045, 0.04), 0.5), .015), box("chair_seat", OX, OY - .02, .44, .44, .42, .05, black, .02),
         tube("chair_l", [(OX - .15, OY - .22, .0), (OX - .15, OY - .225, .85)], .012, steel), tube("chair_r", [(OX + .15, OY - .22, .0), (OX + .15, OY - .225, .85)], .012, steel)]
FIG = fig + chair

# ------------------------------------------------------------------ lights: two groups
G = {"cold": [], "alarm": []}


def area(g, name, loc, rot, w, h, energy, color):
    l = bpy.data.lights.new(name, "AREA")
    l.shape, l.size, l.size_y, l.energy, l.color = "RECTANGLE", w, h, energy, color
    o = add(bpy.data.objects.new(name, l))
    o.location, o.rotation_euler = loc, rot
    G[g].append(o)
    return o


tube_m = mat("tube", (1, 1, 1), 0.4, emit=COLD, strength=9)
for x, y in ((-2.2, 2.6), (2.2, 2.6), (0, -0.4)):
    box("tube", x, y, 3.13, 1.2, 0.05, 0.03, tube_m, 0)
    area("cold", "T", (x, y, 3.1), (0, 0, 0), 1.2, 0.1, 26 if y > 0 else 16, COLD)
area("cold", "crt", (-0.36, -0.10, 1.02), (math.radians(80), 0, math.radians(-18 + 180)), 0.26, 0.2, 1.6, (0.45, 0.85, 0.95))
area("alarm", "screen", (0, 5.0, 2.14), (math.radians(-90), 0, 0), 3.5, 2.0, 210, RED)
area("alarm", "beacon", (-2.6, -1.2, 3.0), (math.radians(-30), math.radians(-35), 0), 0.25, 0.25, 40, RED)
cam = add(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
sc.camera = cam


def look(pos, at, lens):
    cam.location, cam.data.lens = pos, lens
    cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


import numpy as np  # noqa: E402
r = sc.render
r.engine, r.resolution_x, r.resolution_y = "CYCLES", 1080, 1920
r.resolution_percentage = 34 if a.draft else 88
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.adaptive_threshold = (12 if a.draft else 26), True, 0.04
sc.cycles.max_bounces, sc.cycles.sample_clamp_indirect = 5, 3
r.use_persistent_data = True
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
r.film_transparent = True
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)

# name: position, target, lens, exposure, layers ("bg" hides fg from the camera), objects of the foreground, hidden objects
CAMS = {
    "wide": ((0, -3.7, 1.55), (0, 2.2, 1.55), 30, FIG, []),
    "back": ((0.34, -2.15, 1.45), (0.02, 1.8, 1.50), 38, FIG, []),
    "desk": ((-0.10, -1.25, 1.52), (0.02, 0.5, 0.92), 32, DESK_L + DESK_R + PHONE, FIG),
    "phone": ((0.52, -0.92, 1.42), (0.10, 0.10, 0.86), 46, PHONE, FIG),
    "phone_up": ((0.52, -0.92, 1.42), (0.10, 0.10, 0.86), 46, [o for o in PHONE if o not in HAND], FIG + HAND),
    "scope": ((0.20, -0.66, 1.08), (0.47, 0.10, 0.92), 44, DESK_R, FIG),
    "low": ((0.72, -1.95, 1.06), (-0.22, 3.0, 1.78), 34, FIG, []),
}

import json  # noqa: E402
import shutil  # noqa: E402
GRADE = Path(__file__).resolve().parents[1] / "engine/public/projects/candle-mix2/plates/grade.bin"
if not GRADE.exists():
    sys.exit("grade.bin (Blender's view transform as a table) is missing: run tools/shot.py candle-mix2 once")
shutil.copy(GRADE, OUT / "grade.bin")
allm = [o for o in sc.objects if o.type in ("MESH", "CURVE")]


def linear(path):
    """The rendered EXR as RGB with colours grown past the silhouettes (projection never samples empty pixels)."""
    im = bpy.data.images.load(str(path))
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    px = px.reshape(h, w, 4)
    al = px[..., 3:4]
    rgb, m = np.where(al > .02, px[..., :3] / np.maximum(al, .02), 0), (al[..., 0] > .02).astype(np.float32)
    for _ in range(12):
        s_, c = np.zeros_like(rgb), np.zeros_like(m)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            mm = np.roll(m, (dy, dx), (0, 1))
            s_ += np.roll(rgb, (dy, dx), (0, 1)) * mm[..., None]
            c += mm
        new = (m == 0) & (c > 0)
        rgb[new], m[new] = (s_ / np.maximum(c, 1)[..., None])[new], 1
    return np.dstack([rgb, al])


for name, (pos, at, lens, fg, hide) in CAMS.items():
    if a.only and name not in a.only.split(","):
        continue
    t0 = time.time()
    d = OUT / name
    d.mkdir(exist_ok=True)
    look(pos, at, lens * 0.92)                       # a little wider than the shot: the live camera has room
    bpy.context.view_layer.update()
    x, y, z0, w, h = SCREEN
    dg, tri = bpy.context.evaluated_depsgraph_get(), {"bg": [], "fg": []}
    for o in allm:
        if o in hide:
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        co = np.array([e.matrix_world @ v.co for v in me.vertices], np.float32)
        ix = np.array([t.vertices[:] for t in me.loop_triangles], np.int64)
        if len(ix):
            tri["fg" if o in fg else "bg"].append(co[ix].reshape(-1))
        e.to_mesh_clear()
    for k, v in tri.items():
        np.concatenate(v).astype(np.float32).tofile(d / f"{k}.geo")
    r.image_settings.file_format, r.image_settings.color_mode = "OPEN_EXR", "RGBA"
    r.image_settings.color_depth = "32"
    for g in ("cold", "alarm"):
        for k, ls in G.items():
            for l in ls:
                l.hide_render = k != g
        glass_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.42 if g == "alarm" else 0.0
        for m_, s_ in ((lamp_m, 2.5), (tube_m, 9), (vku_m, 1.1)):
            m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = s_ if g == "cold" else 0
        for layer in ("bg", "fg"):
            for o in allm:
                o.hide_render = o in hide
                o.visible_camera = (o in fg) == (layer == "fg")
            r.filepath = str(d / "tmp.exr")
            bpy.ops.render.render(write_still=True)
            v = linear(d / "tmp.exr")
            v.astype(np.float16).tofile(d / f"{layer}_{g}.bin")
            (d / "tmp.exr").unlink()
    fov = math.degrees(2 * math.atan(18 / cam.data.lens))   # vertical: the 36 mm sensor side is the long side
    k = r.resolution_percentage / 100
    (d / "cam.json").write_text(json.dumps({"size": [int(r.resolution_x * k), int(r.resolution_y * k)], "fov": fov,
        "matrix": [x for col in zip(*cam.matrix_world) for x in col], "pos": pos, "at": at, "lens": lens,
        "wall": [[x + sx * w / 2, y - .02, z0 + sz * h] for sx, sz in ((-1, 1), (1, 1), (1, 0), (-1, 0))]}))
    print(f"{name} {time.time() - t0:.0f} s", flush=True)
