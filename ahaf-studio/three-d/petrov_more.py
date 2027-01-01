"""EP.005, repair round (founder, 2026-12-31): things of 1983 that take the place of the repeated telephone and back shots.
Each stands in a small set of its own, away from the hall. Own geometry over CC0 textures; generic types, no maker's marks.
slip (the duty order), tele (a teleprinter), board (a line switchboard), radar (a round scope), clock (an electric slave clock), chair."""
import math

import bpy
import numpy as np
from mathutils import Vector

SX, TX_, BX, RX, CX = 50.0, 60.0, 70.0, 80.0, 40.0


def pressed(K, name, px, hpx, rough=.86):
    """Paper from a picture, with a height picture pressed into it."""
    m = K.image_mat(name, px, rough)
    nt = m.node_tree
    h, w = hpx.shape
    im = bpy.data.images.new(name + "_h", w, h, float_buffer=True, is_data=True)
    im.pixels.foreach_set(np.dstack([hpx] * 3 + [np.ones((h, w))]).astype(np.float32).ravel())
    im.pack()
    t, b = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeBump")
    t.image = im
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = .55, .00018
    nt.links.new(t.outputs["Color"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def sheet(K, name, w, h, m, n=40, z=lambda u, v: 0.0):
    V = [((i / n - .5) * w, (j / n - .5) * h, z(i / n, j / n)) for j in range(n + 1) for i in range(n + 1)]
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    return K.mesh(name, V, F, m, True, [((q % (n + 1)) / n, (q // (n + 1)) / n) for f in F for q in f])


def slip(K, ART, light, RED, COLD):
    """A5 duty order on a steel desk top under a lamp, a paper clip and the edge of a folder."""
    top = K.mat("desk_top", tex="green_metal_rust", scale=1.4, sat=.10, val=.55, rough=.5, tint=(.60, .66, .62))
    K.box("sl_top", (SX, 0, -.04), (1.4, 1.2, .04), top, .004)
    fold = K.aged("folder", (.115, .060, .030), .62, .30)
    K.box("sl_fold", (SX + .006, .004, 0), (.236, .172, .0035), fold, .0012, rot=(0, 0, math.radians(2.2)))
    under = [K.box("sl_under", (SX + .0015 * i, .001 * i, .0036 + .0002 * i), (.210, .148, .0002), K.mat("paper", (.70, .66, .57), .9), 0, rot=(0, 0, math.radians(-.8 + .9 * i))) for i in range(4)]
    m = pressed(K, "slip", np.load(ART / "slip.npy").astype(np.float32), np.load(ART / "slip_h.npy").astype(np.float32))
    p = sheet(K, "sl_paper", .210, .148, m, z=lambda u, v: .0008 + .0016 * math.exp(-((v - .485) / .05) ** 2) + .0040 * max(0, u - .80) ** 2 * 12 * (1 - v) + .0012 * math.sin(u * 3.1) * math.sin(v * 2.2))
    p.location = (SX, 0, .0046)
    wire = K.mat("clipwire", (.46, .46, .44), .30, 1, dirt=.5)
    c = [(0, 0), (0, .020), (.0034, .0235), (.0068, .020), (.0068, -.004), (.0043, -.0068), (.0016, -.004), (.0016, .016)]
    q = np.array(c)
    t = np.linspace(0, len(q) - 1, 90)
    q = np.stack([np.interp(t, range(len(q)), q[:, i]) for i in (0, 1)], 1)
    for _ in range(4):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    K.tube("sl_clip", [(SX - .078 + x, .054 + y, .0068) for x, y in q], .00055, wire, 4)
    light("sl_lamp", "cold", (SX - .34, .30, .17), (SX + .02, -.01, 0), .10, .06, 1.25, (1, .90, .76))
    light("sl_fill", "cold", (SX + .3, -.5, .8), (SX, 0, 0), .5, .3, 1.0, COLD)
    light("sl_red", "alarm", (SX + .30, .34, .12), (SX, -.02, 0), .10, .10, 2.6, RED)
    return []


NX, NTIP, NAX = 90.0, (-.0172, -.0022, .0006), (.640, -.215, .738)      # the sheet's place; where the pencil's point touches first; the way the pencil leans (film.py knows the same numbers)


def strike(K, ART, light, RED, COLD):
    """The printer's sheet on the desk and a pencil held over it, the hand outside the picture. -> the pencil (its own layer)"""
    K.box("no_top", (NX, 0, -.04), (1.0, 1.0, .0395), K.mat("desk_top"), .004)
    m = pressed(K, "strike", np.load(ART / "strike.npy").astype(np.float32), np.load(ART / "strike_h.npy").astype(np.float32))
    sheet(K, "no_paper", .210, .200, m).location = (NX, 0, 0)
    pen = [K.lathe("no_pencil", [(.0036, .0148), (.0037, .0165), (.0037, .170), (.0035, .172)], K.aged("pencil", (.150, .016, .014), .34, .25, 1.6), 6),
           K.lathe("no_wood", [(.0009, .0036), (.00355, .0172)], K.mat("pen_wood"), 32), K.lathe("no_lead", [(.0003, 0), (.00095, .0038)], K.mat("pen_lead"), 20)]
    e = K.group("E_no_pen", pen, (NX + NTIP[0], NTIP[1], NTIP[2]))
    e.rotation_euler = Vector(NAX).to_track_quat("Z", "Y").to_euler()
    for o in pen:
        o.visible_shadow = False                                      # it moves in film.py, which draws its shadow too
    light("no_lamp", "cold", (NX - .16, .17, .20), (NX, 0, 0), .05, .05, .62, (1, .90, .76))
    o = bpy.data.objects["no_lamp"]                                   # a hooded lamp: a pool of light round the word, the rest of the sheet falls into the dark
    o.data.spread = math.radians(34)
    light("no_fill", "cold", (NX + .2, -.45, .7), (NX, 0, 0), .4, .3, .55, COLD)
    light("no_red", "alarm", (NX + .24, .20, .10), (NX, 0, 0), .10, .10, 1.9, RED)
    return pen


def tele(K, ART, light, RED, COLD):
    """A page teleprinter: enamelled hood, paper off a roll over a rubber platen, a small print unit that runs along the line. -> (paper, moving print unit)"""
    hood = K.aged("tele_hood", (.150, .165, .150), .46, .42, 1.0)
    dark = K.aged("tele_dark", (.020, .020, .019), .44, .5)
    steel = K.mat("tele_steel", (.40, .40, .39), .34, 1, dirt=.6)
    rub = K.mat("rubber", (.022, .021, .020), .68, dirt=.4)
    z0, W = .16, .30
    K.box("te_desk", (TX_, 0, -.04), (1.6, 1.4, .04), K.mat("desk_top"), .004)
    K.box("te_base", (TX_, .01, 0), (W + .12, .40, .115), hood, .014, 5)
    for sx in (-1, 1):
        K.box("te_cheek", (TX_ + sx * (W / 2 + .035), .035, .10), (.050, .30, .115), hood, .014, 5)
        K.lathe("te_knob", [(.020, 0), (.020, .016), (.017, .020), (.006, .021)], dark, 40, (TX_ + sx * (W / 2 + .061), .030, z0), (0, sx * math.pi / 2, 0))
        for y in (-.09, .14):
            K.lathe("screw", [(.0045, 0), (.0045, .0016), (.0032, .0024)], K.mat("screw", (.5, .5, .48), .35, 1, dirt=.4), 14, (TX_ + sx * (W / 2 + .035), y, .2145))
    K.lathe("te_platen", [(.022, -W / 2), (.0225, -W / 2 + .002), (.0225, W / 2 - .002), (.022, W / 2)], rub, 64, (TX_, .030, z0), (0, math.pi / 2, 0))
    K.box("te_bar", (TX_, .0, z0 - .034), (W, .012, .010), steel, .001)                         # rail of the print unit
    K.tube("te_rail", [(TX_ - W / 2, -.020, z0 - .012), (TX_ + W / 2, -.020, z0 - .012)], .0035, steel)
    K.box("te_well", (TX_, -.055, .108), (W, .085, .008), dark, .001)
    K.box("te_back", (TX_, .150, .10), (W + .02, .10, .100), hood, .010, 4)
    r = np.random.default_rng(3)
    for i in range(24):                                                                          # code bars and levers in the well
        K.box("te_lev", (TX_ - W / 2 + .010 + i * (W - .02) / 23, -.052, .114), (.0022, .060 + .012 * r.random(), .004 + .006 * r.random()), steel, .0004, rot=(r.uniform(-.05, .05), 0, 0))
    # the paper: up from behind the platen, round its front, then leaning back
    R = .0236
    pth = [(.030 + R * math.cos(t), z0 + R * math.sin(t)) for t in np.linspace(math.radians(262), math.radians(128), 24)]
    y, z = pth[-1]
    for k in range(1, 46):
        s = k * .0045
        pth.append((y + .62 * s * .55 + .55 * s ** 2, z + s * .94 - .5 * s ** 2))
    pth = np.array(pth)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(pth, axis=0).T))]
    PW, nx = .215, 24
    V = [(TX_ + (i / nx - .5) * PW, p[0], p[1] + .0012 * math.sin(i / nx * 9 + p[1] * 40) * min(1, max(0, (q - .08) / .06))) for p, q in zip(pth, L) for i in range(nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(len(pth) - 1) for i in range(nx)]
    pap = K.mesh("te_paper", V, F, K.mat("tele_paper", (.60, .56, .47), .88, dirt=.10), True, [((q % (nx + 1)) / nx, L[q // (nx + 1)] / L[-1]) for f in F for q in f])
    so = pap.modifiers.new("s", "SOLIDIFY")
    so.thickness = .0001
    # print unit in the middle; film.py slides it along
    U = [K.box("te_unit", (0, 0, 0), (.030, .030, .026), dark, .003), K.box("te_uplate", (0, -.0155, .004), (.022, .002, .015), steel, .0006),
         K.lathe("te_wheel", [(.0085, 0), (.0110, .001), (.0110, .009), (.0085, .010), (.003, .012)], steel, 48, (0, .010, .026)),
         K.lathe("te_ribL", [(.0092, 0), (.0092, .003), (.004, .004)], dark, 40, (-.013, -.004, .026)), K.lathe("te_ribR", [(.0092, 0), (.0092, .003), (.004, .004)], dark, 40, (.013, -.004, .026)),
         K.box("te_guide", (0, .017, .012), (.012, .002, .016), steel, .0004)]
    for o in U:
        o.visible_shadow = False                                     # it moves in film.py; a shadow in the plate would stay behind
    K.group("E_unit", U, (TX_, -.0145, z0 - .030))
    light("te_lamp", "cold", (TX_ - .26, -.17, .285), (TX_ + .02, .02, .165), .10, .05, .62, (1, .87, .68))
    light("te_fill", "cold", (TX_ + .5, -.6, .5), (TX_, 0, .15), .5, .5, .55, COLD)
    light("te_red", "alarm", (TX_ + .34, .42, .42), (TX_, .03, .18), .16, .20, 4.5, RED)
    return pap, U, L[-1]


def board(K, ID, lampm, light, RED, COLD):
    """A line switchboard at a higher post: a lamp, a key and a number for every line. One of the lines is his."""
    en = K.aged("board_en", (.118, .128, .118), .50, .40)
    dark = K.aged("tele_dark", (.020, .020, .019), .44, .5)
    met, pale = K.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35), K.aged("tag", (.50, .47, .38), .55, .30)
    K.box("bo_panel", (BX, .06, .80), (1.10, .12, .90), en, .008)
    K.box("bo_shelf", (BX, -.16, .74), (1.10, .40, .05), K.mat("desk_top"), .006)
    first = len(ID)
    for r in range(6):
        z = 1.62 - r * .118
        K.box("bo_strip", (BX, -.0015, z - .046), (1.04, .004, .100), dark, .0015)
        for c in range(12):
            x = BX + (c - 5.5) * .082
            l = K.lathe("bo_lamp", [(.0105, 0), (.0105, .005), (.0092, .0105), (.0060, .0142), (.0015, .0155)], lampm[2] if (r, c) == (2, 6) else lampm[0], 32, (x, -.0035, z + .022), (math.pi / 2, 0, 0))
            ID.append(l)
            K.lathe("bo_bez", [(.0145, 0), (.0145, .0035), (.0118, .0055)], met, 32, (x, -.0035, z + .022), (math.pi / 2, 0, 0))
            K.box("bo_tag", (x, -.0045, z - .012), (.034, .002, .012), pale, .0006)
            fc = bpy.data.curves.new("num", "FONT")
            fc.body, fc.size, fc.align_x, fc.align_y = str(101 + r * 12 + c), .0100, "CENTER", "CENTER"
            fc.materials.append(K.mat("num_ink", (.018, .018, .020), .6))
            t = K.link(bpy.data.objects.new("num", fc))
            t.location, t.rotation_euler = (x, -.0066, z - .006), (math.pi / 2, 0, 0)
            K.lathe("bo_kb", [(.0085, 0), (.0085, .003), (.005, .006)], met, 24, (x, -.0035, z - .030), (math.pi / 2, 0, 0))
            K.lathe("bo_key", [(.0026, 0), (.0034, .016), (.0052, .022), (.0048, .030), (.002, .032)], dark, 20, (x, -.0060, z - .030), (math.pi / 2 + (.42 if (r, c) == (2, 6) else -.34), 0, 0))
    light("bo_tube", "cold", (BX - .5, -.9, 2.3), (BX, 0, 1.3), .9, .10, 7, COLD)
    light("bo_red", "alarm", (BX + .8, -.5, 1.5), (BX, 0, 1.35), .2, .2, 3.5, RED)
    return first + 2 * 12 + 6


def radar(K, screen, light, RED, COLD, GREEN):
    """A round scope in a sloped console: another set of eyes, on the ground. -> glass"""
    en = K.aged("board_en", (.118, .128, .118), .50, .40)
    dark = K.aged("tele_dark", (.020, .020, .019), .44, .5)
    met, pale = K.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35), K.aged("tag", (.50, .47, .38), .55, .30)
    o = [K.box("ra_panel", (0, .10, -.42), (.92, .20, .84), en, .012, 4)]
    R = .165
    o.append(K.lathe("ra_ring", [(R + .034, 0), (R + .034, .012), (R + .028, .020), (R + .008, .024), (R + .002, .016), (R, .004)], dark, 128, (0, 0, 0), (math.pi / 2, 0, 0)))
    for i in range(8):
        t = (i + .5) * math.pi / 4
        o.append(K.lathe("screw", [(.0050, 0), (.0050, .002), (.0035, .003)], K.mat("screw", (.5, .5, .48), .35, 1, dirt=.4), 14, ((R + .021) * math.cos(t), -.0205, (R + .021) * math.sin(t)), (math.pi / 2, 0, 0)))
    n, V, uv, F = 48, [(0, -.018, 0)], [(.5, .5)], []
    for j in range(1, 13):
        for i in range(n):
            r, t = j / 12, 2 * math.pi * i / n
            V.append((r * (R + .001) * math.cos(t), -.018 * (1 - r * r), r * (R + .001) * math.sin(t)))
            uv.append((.5 + .5 * r * math.cos(t), .5 + .5 * r * math.sin(t)))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + (j - 1) * n + i, 1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j - 1) * n + (i + 1) % n) for j in range(1, 12) for i in range(n)]
    g = K.mesh("ra_glass", V, F, screen, True, [uv[q] for f in F for q in f])
    o.append(g)
    for i, x in enumerate((-.30, -.18, -.06, .06, .18, .30)):
        o.append(K.lathe("ra_knob", [(.024, 0), (.024, .006), (.018, .009), (.0165, .028), (.014, .031)], dark, 48, (x, 0, -.285), (math.pi / 2, 0, 0)))
        o.append(K.box("ra_mark", (x + .006 * (i % 3 - 1), -.0315, -.276), (.0022, .001, .010), pale, 0, rot=(0, .5 * (i % 3 - 1), 0)))
        o.append(K.box("ra_tag", (x, -.001, -.245), (.050, .002, .012), pale, .0006))
    K.group("E_radar", o, (RX, 0, 1.15), 0, math.radians(-16))
    K.box("ra_wall", (RX, 1.6, 0), (6, .1, 3.2), K.mat("wall"), 0)
    light("ra_tube", "cold", (RX - .7, -.7, 2.4), (RX, 0, 1.1), .9, .10, 6, COLD)
    light("ra_side", "cold", (RX + .62, -.10, 1.38), (RX, 0, 1.10), .05, .22, .7, (1, .84, .62))
    light("ra_glow", "crt", (RX, -.10, 1.17), (RX, -1, 1.15), .30, .30, .5, GREEN)
    return g


def clock(K, ART, light, RED, COLD):
    """An electric slave clock on the wall: deep painted steel case, rolled rim, domed glass, a cable in clips. The hands are laid in by film.py. -> glass"""
    case = K.aged("clock_case", (.200, .195, .165), .42, .50, 1.1, .5)
    K.box("c_wall", (CX, .1, 0), (4, .2, 3.4), K.mat("wall"), 0)
    K.box("c_dado", (CX, .09, 0), (4, .2, 1.35), K.mat("oil"), 0)
    m = K.image_mat("clock", np.asarray(np.load(ART / "clock.npy"), np.float32), .62)
    R, Z, n = .150, 2.05, 128
    V = [(CX, -.050, Z)] + [(CX + R * math.cos(2 * math.pi * i / n), -.050, Z + R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    K.mesh("c_face", V, F, m, False, [(.5 + (V[q][0] - CX) / (2 * R), .5 + (V[q][2] - Z) / (2 * R)) for f in F for q in f])
    K.lathe("c_case", [(R - .003, .049), (R - .003, .064), (R + .001, .0705), (R + .007, .0725), (R + .013, .0700), (R + .0160, .0640), (R + .0160, .0560), (R + .0130, .0530), (R + .0125, .0500), (R + .0130, .006), (R + .0165, .003), (R + .0165, 0)], case, 160, (CX, 0, Z), (math.pi / 2, 0, 0))
    g = bpy.data.materials.new("clock_glass")
    g.use_nodes = True
    nt = g.node_tree
    nt.nodes.clear()
    o, mx, tr, gl, fr = (nt.nodes.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel"))
    gl.inputs["Color"].default_value = (.34, .34, .34, 1)
    gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value = .06, 1.5
    nt.links.new(fr.outputs[0], mx.inputs[0]), nt.links.new(tr.outputs[0], mx.inputs[1]), nt.links.new(gl.outputs[0], mx.inputs[2]), nt.links.new(mx.outputs[0], o.inputs[0])
    V, F, M = [(CX, -.082, Z)], [], 14
    for j in range(1, M + 1):
        for i in range(n):
            r, t = j / M, 2 * math.pi * i / n
            V.append((CX + r * (R - .002) * math.cos(t), -.066 - .016 * (1 - r * r), Z + r * (R - .002) * math.sin(t)))
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + (j - 1) * n + i, 1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j - 1) * n + (i + 1) % n) for j in range(1, M) for i in range(n)]
    glass = K.mesh("c_glass", V, F, g, True)
    glass.visible_shadow = False                                     # thin glass: it reflects, it does not hold the light back
    K.tube("c_wire", [(CX + .03, -.010, Z + R + .010), (CX + .030, -.010, 2.40), (CX + .034, -.010, 3.4)], .0042, K.mat("loom"))
    for z in (2.32, 2.62):
        K.box("c_clip", (CX + .031, -.010, z), (.022, .012, .010), case, .002)
    light("c_tube", "cold", (CX - .75, -1.05, 3.05), (CX, 0, Z), 1.25, .10, 12, COLD)
    light("c_red", "alarm", (CX + 1.1, -.75, 1.75), (CX, 0, Z), .5, .4, 11, RED)
    return glass


def chair(K, x, y, rz):
    """A plain bent-wood office chair of the time, pushed back from the desk."""
    w = K.aged("chair_wood", (.105, .046, .018), .40, .35, 1.4)
    o = [K.box("ch_seat", (0, 0, .440), (.42, .40, .022), w, .010, 4)]
    for sx in (-1, 1):
        o.append(K.tube("ch_leg", [(sx * .170, .165, .44), (sx * .185, .185, .0)], .0145, w))
        o.append(K.tube("ch_post", [(sx * .185, -.215, 0), (sx * .178, -.180, .30), (sx * .176, -.178, .46), (sx * .172, -.205, .66), (sx * .166, -.245, .86)], .0145, w))
    for z, h, d in ((.72, .115, -.224), (.585, .040, -.200)):
        V, F, n = [], [], 16
        for i in range(n + 1):
            t = i / n * 2 - 1
            yy = d - .035 * (1 - t * t)
            V += [(t * .172, yy - .006, z), (t * .172, yy + .006, z), (t * .172, yy + .006 - .012, z + h), (t * .172, yy - .006 - .012, z + h)]
        F = [(i * 4 + q, (i + 1) * 4 + q, (i + 1) * 4 + (q + 1) % 4, i * 4 + (q + 1) % 4) for i in range(n) for q in range(4)] + [(3, 2, 1, 0), tuple(n * 4 + q for q in range(4))]
        s = K.mesh("ch_slat", V, F, w)
        b = s.modifiers.new("b", "BEVEL")
        b.width, b.segments = .004, 3
        s.data.shade_smooth()
        o.append(s)
    return K.group("E_chair", o, (x, y, 0), rz)
