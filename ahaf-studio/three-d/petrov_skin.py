"""EP.005: what a bare hand needs at arm's length: creases over the joints, tendons, veins, nails, blood under thin skin.
All of it is computed from the pose of the MakeHuman hand (CC0); no photograph of anyone is used."""
import math

import bpy
import numpy as np


def fbm(p, f, seed, n=4):
    """Cheap smooth 3-D value noise, -1..1."""
    r, out, a, tot = np.random.default_rng(seed), 0, 1.0, 0
    for _ in range(n):
        d, ph = r.normal(0, 1, (5, 3)), r.uniform(0, 6.28, 5)
        d /= np.linalg.norm(d, axis=1)[:, None]
        q = p @ d.T * f * 6.28 + ph
        q = q + .9 * np.sin(np.roll(q, 1, 1) * 1.3)
        out, tot = out + a * np.sin(q).mean(1) * 1.7, tot + a
        a, f = a * .5, f * 2.03
    return out / tot


def dress(H, o, off, mat, level=3):
    """Subdivide the hand, press real relief into it and colour it per vertex. H: the posed body, off: its shift to the scene."""
    m = o.modifiers.get("s") or o.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = level
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    o.modifiers.clear()
    o.data = me
    n = len(me.vertices)
    P, N = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", P), me.vertices.foreach_get("normal", N)
    P, N = P.reshape(-1, 3).astype(float), N.reshape(-1, 3).astype(float)
    J = lambda b: H.joint(b) + off
    ax = J("finger5-1.R") - J("finger2-1.R")
    ax /= np.linalg.norm(ax)
    h = np.zeros(n)                                                    # relief, metres along the normal
    red, nail, pale = np.zeros(n), np.zeros(n), np.zeros(n)
    wr = J("wrist.R")
    seg = []
    for f in (1, 2, 3, 4, 5):
        j = [J(f"finger{f}-{i}.R") for i in (1, 2, 3)]
        tip = H.joint(f"finger{f}-3.R", "tail") + off
        seg.append((f, j + [tip]))
    best = np.full(n, 1e9)
    who = np.zeros((n, 2), int)
    for a, (f, j) in enumerate(seg):
        for i in range(3):
            d = j[i + 1] - j[i]
            t = np.clip(((P - j[i]) @ d) / (d @ d), 0, 1)
            q = np.linalg.norm(P - j[i] - t[:, None] * d, axis=1)
            b = q < best
            best[b], who[b] = q[b], (a, i)
    unit = lambda v: v / np.linalg.norm(v)
    R0 = lambda b, e="head": getattr(H, e)[b]                          # the back of every bone is found at rest (palms down) and turned with it
    ax0 = R0("finger5-1.R") - R0("finger2-1.R")

    def dorsal(f, i):
        b = f"finger{f}-{i}.R"
        d = unit(R0(b, "tail") - R0(b))
        if f > 1:
            v = np.cross(ax0, d)
            v *= np.sign(v[2])
        else:
            v = np.cross(np.cross(R0("finger1-2.R") - R0("finger1-1.R"), R0("finger1-3.R", "tail") - R0("finger1-3.R")), d)
            v *= -np.sign(v @ (R0("finger2-1.R") - R0("finger1-2.R")))
        return H.M[b][:3, :3] @ unit(v)
    for a, (f, j) in enumerate(seg):
        for i in range(3):
            d = (j[i + 1] - j[i]) / np.linalg.norm(j[i + 1] - j[i])
            back = dorsal(f, i + 1)
            s = (P - j[i]) @ d
            dors = N @ back
            mine = (who[:, 0] == a) & (best < .03)
            near = np.exp(-(s / (.0042 if i else .007)) ** 2) * mine
            wob = fbm(P, 90, 3 + a * 3 + i) * .0012
            if i:                                                      # folds: several over the back of the joint, two deep ones inside it
                h -= near * np.clip(dors, 0, 1) * .00030 * np.clip(np.sin((s + wob) * 2 * math.pi / .0021), -.2, 1) ** 2
                for c in ((-.0016, .0018) if i == 1 else (0,)):
                    h -= np.exp(-((s + wob - c) / .00055) ** 2) * np.clip(-dors + .25, 0, 1) * mine * .00055
            h += near * np.clip(dors, 0, 1) * (.0006 if i else .0010)      # the bone lifts the skin
            red += near * np.clip(dors + .1, 0, 1) * (.55 if i else .7)
        d = (j[3] - j[2]) / np.linalg.norm(j[3] - j[2])
        back = unit(dorsal(f, 3) - d * (dorsal(f, 3) @ d))
        L = np.linalg.norm(j[3] - j[2])
        s, u = (P - j[2]) @ d, (P - j[2]) @ np.cross(d, back)
        mine = who[:, 0] == a
        w = {1: .0066, 2: .0060, 3: .0063, 4: .0060, 5: .0050}[f]
        cx, ln = L * (.70 if f > 1 else .66), L * (.25 if f > 1 else .22)
        e = (np.abs((s - cx) / ln) ** 3.2 + np.abs(u / w) ** 3.2) ** (1 / 3.2)
        on = np.clip((N @ back - .05) / .25, 0, 1) * mine
        k = np.clip((1.0 - e) / .07, 0, 1) * on
        nail = np.maximum(nail, k)
        h += k * .00022 - np.exp(-((e - 1.06) / .07) ** 2) * on * .00042
        pale = np.maximum(pale, np.clip(1 - np.abs(e - .93) / .05, 0, 1) * on * (s > cx) + np.clip(1 - np.hypot((s - (cx - ln * .86)) / (ln * .30), u / (w * .75)), 0, 1) ** .5 * k * .7)
        red += np.clip((s - L * .25) / (L * .7), 0, 1) * mine * .45 * (1 - nail)
    K = [q[1][0] for q in seg]                                          # tendons and veins on the back of the hand
    v = np.cross(ax0, R0("finger3-1.R") - R0("wrist.R"))
    up = H.M["wrist.R"][:3, :3] @ unit(v * np.sign(v[2]))
    dors = np.clip((N @ up) * 1.4, 0, 1)
    vein = np.zeros(n)

    def ridge(p, wid, hi, vn=False):
        nonlocal h, vein
        q = np.full(n, 1e9)
        for x, y in zip(p[:-1], p[1:]):
            d = y - x
            t = np.clip(((P - x) @ d) / (d @ d), 0, 1)
            v = P - x - t[:, None] * d
            v = v - (v @ up)[:, None] * up
            q = np.minimum(q, np.linalg.norm(v, axis=1))
        g = np.exp(-(q / wid) ** 2) * dors
        h += g * hi
        if vn:
            vein = np.maximum(vein, g)
    for i in (1, 2, 3, 4):
        ridge([wr * .72 + K[i] * .28, K[i] * .86 + wr * .14, K[i]], .0026, .00055)
    f_ = lambda i, t, sh: K[i] * t + wr * (1 - t) + ax * sh
    for p in ([f_(4, .98, -.012), f_(3, .74, .004), f_(3, .45, -.003), f_(2, .12, .006), wr], [f_(2, .95, .011), f_(2, .72, .010), f_(3, .45, -.003)], [f_(1, .93, .012), f_(1, .66, .004), f_(2, .34, -.006), f_(1, .02, .004)], [f_(4, .52, .006), f_(3, .30, .008), f_(2, .12, .006)]):
        t = np.linspace(0, 1, 26)
        p = np.array(p)
        q = np.stack([np.interp(t, np.linspace(0, 1, len(p)), p[:, i]) for i in range(3)], 1)
        for _ in range(5):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        ridge(list(q + ax * (.0009 * np.sin(t * 17))[:, None]), .0015, .00055, True)
    h += .00016 * fbm(P, 130, 8) * (1 - nail)
    P2 = P + N * h[:, None]
    me.vertices.foreach_set("co", P2.astype(np.float32).ravel())
    blot = fbm(P, 42, 31, 5)
    base = np.array([.40, .225, .150]) * (1 + .13 * blot + .06 * fbm(P, 210, 32))[:, None]
    red = np.clip(red, 0, 1)[:, None]
    c = base * (1 - red) + base * np.array([1.18, .70, .62]) * red
    c = c * (1 - .42 * vein[:, None] * np.array([.75, .30, .10]))
    spots = np.clip(fbm(P, 260, 33, 2) - .70, 0, 1)[:, None] * 2
    c = c * (1 - np.clip(spots, 0, .35) * np.array([.5, .75, .9]))
    c = c * (1 - nail[:, None]) + np.array([.40, .225, .165]) * nail[:, None]
    c = c * (1 - pale[:, None] * .55) + np.array([.52, .40, .31]) * pale[:, None] * .55
    for nm, v in (("tone", np.c_[c, np.ones(n)]), ("nail", np.c_[np.repeat(nail[:, None], 3, 1), np.ones(n)])):
        at = me.color_attributes.new(nm, "FLOAT_COLOR", "POINT")
        at.data.foreach_set("color", v.astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.clear()
    me.materials.append(mat)
    return o


def material():
    m = bpy.data.materials.new("hand_skin")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    t, nl = N("ShaderNodeVertexColor"), N("ShaderNodeVertexColor")
    t.layer_name, nl.layer_name = "tone", "nail"
    L(t.outputs["Color"], b.inputs["Base Color"])
    tc = N("ShaderNodeTexCoord").outputs["Object"]
    v = N("ShaderNodeTexVoronoi")                                      # the skin's own net of fine lines
    v.feature, v.inputs["Scale"].default_value, v.inputs["Randomness"].default_value = "DISTANCE_TO_EDGE", 1150, 1
    n = N("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 60, 6
    L(tc, v.inputs["Vector"]), L(tc, n.inputs["Vector"])
    cl = N("ShaderNodeMapRange")
    cl.inputs["From Max"].default_value = .22
    L(v.outputs["Distance"], cl.inputs["Value"])
    bp = N("ShaderNodeBump")
    st = N("ShaderNodeMapRange")
    st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = .55, .04
    L(nl.outputs["Color"], st.inputs["Value"]), L(st.outputs[0], bp.inputs["Strength"])
    bp.inputs["Distance"].default_value = .00022
    L(cl.outputs[0], bp.inputs["Height"]), L(bp.outputs["Normal"], b.inputs["Normal"])
    ro = N("ShaderNodeMapRange")
    ro.inputs["From Min"].default_value, ro.inputs["From Max"].default_value, ro.inputs["To Min"].default_value, ro.inputs["To Max"].default_value = .3, .7, .46, .66
    L(n.outputs["Fac"], ro.inputs["Value"])
    mx = N("ShaderNodeMix")
    L(nl.outputs["Color"], mx.inputs["Factor"]), L(ro.outputs[0], mx.inputs["A"])
    mx.inputs["B"].default_value = .30
    L(mx.outputs[0], b.inputs["Roughness"])
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .55, .0042
    b.inputs["Subsurface Radius"].default_value = (1, .30, .14)
    b.inputs["Specular IOR Level"].default_value = .38
    return m
