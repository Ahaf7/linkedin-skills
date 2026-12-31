"""EP.005 props at true size for the 1983 command post (Blender Python). Everything is our own geometry over CC0 Poly Haven textures.
Shapes follow what the sources describe (S5, S6) and common Soviet equipment of the 1970s-80s; labels are generic, nothing is copied."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector


class Kit:
    def __init__(self, tx):
        self.tx, self.m = tx, {}

    def link(self, o):
        bpy.context.scene.collection.objects.link(o)
        return o

    # ------------------------------------------------------------ materials
    def mat(self, name, color=(.5, .5, .5), rough=.5, metal=0.0, tex=None, scale=1.0, tint=None, sat=1.0, val=1.0, bump=.4, dirt=0.0,
            emit=None, strength=0.0, coat=0.0, glass=False, uv=False, trans=0.0):
        if name in self.m:
            return self.m[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt, L = m.node_tree, m.node_tree.links
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*color, 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Transmission Weight"].default_value = trans
        if emit is not None:
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*emit, 1), strength
        tc = nt.nodes.new("ShaderNodeTexCoord")
        col = None
        if tex:
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (scale,) * 3
            L.new(tc.outputs["UV" if uv else "Object"], mp.inputs["Vector"])

            def im(kind, cs):
                import glob
                f = glob.glob(f"{self.tx}/{tex}_{kind}.*")
                if not f:
                    return None
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(f[0], check_existing=True)
                t.image.colorspace_settings.name = cs
                if not uv:
                    t.projection, t.projection_blend = "BOX", .2
                L.new(mp.outputs["Vector"], t.inputs["Vector"])
                return t
            t = im("Diffuse", "sRGB")
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = sat, val
            L.new(t.outputs["Color"], hs.inputs["Color"])
            col = hs.outputs["Color"]
            if tint:
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
                mx.inputs["Factor"].default_value, mx.inputs[7].default_value = 1, (*tint, 1)
                L.new(col, mx.inputs[6])
                col = mx.outputs[2]
            rt = im("Rough", "Non-Color")
            if rt:
                ma = nt.nodes.new("ShaderNodeMath")
                ma.operation, ma.inputs[1].default_value = "MULTIPLY", rough / .6
                L.new(rt.outputs["Color"], ma.inputs[0])
                L.new(ma.outputs[0], b.inputs["Roughness"])
            dt = im("Displacement", "Non-Color")
            if dt:
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, .004 / max(.3, scale)
                L.new(dt.outputs["Color"], bp.inputs["Height"])
                L.new(bp.outputs["Normal"], b.inputs["Normal"])
        if dirt:                                             # handling: grime in broad patches, rubbed smooth elsewhere
            n = nt.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 26, 10, .7
            L.new(tc.outputs["Object"], n.inputs["Vector"])
            rp = nt.nodes.new("ShaderNodeValToRGB")
            rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .38, .66
            rp.color_ramp.elements[0].color = (*(1 - dirt * np.array([.8, .9, 1.0])), 1)
            L.new(n.outputs["Fac"], rp.inputs["Fac"])
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs["Factor"].default_value = 1
            if col is None:
                mx.inputs[6].default_value = (*color, 1)
            else:
                L.new(col, mx.inputs[6])
            L.new(rp.outputs["Color"], mx.inputs[7])
            col = mx.outputs[2]
            if not tex:
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = min(1, rough * 1.5), rough * .75
                L.new(n.outputs["Fac"], mr.inputs["Value"])
                L.new(mr.outputs[0], b.inputs["Roughness"])
                bp = nt.nodes.new("ShaderNodeBump")
                bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .12, .0006
                L.new(n.outputs["Fac"], bp.inputs["Height"])
                L.new(bp.outputs["Normal"], b.inputs["Normal"])
        if col is not None:
            L.new(col, b.inputs["Base Color"])
        self.m[name] = m
        return m

    def aged(self, name, color, rough, dust=.35, wear=1.0, yellow=0.0):
        """Old moulded plastic, handled for years: uneven yellowing, dirt in the corners, dust on what faces up, hairline scratches and finger grease in the gloss."""
        if name in self.m:
            return self.m[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        N, L = nt.nodes.new, nt.links.new
        b = nt.nodes["Principled BSDF"]
        tc = N("ShaderNodeTexCoord").outputs["Object"]

        def noise(scale, det=6, ro=.6, vec=None, dist=0.0):
            n = N("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = scale, det, ro, dist
            L(vec or tc, n.inputs["Vector"])
            return n.outputs["Fac"]

        def ramp(v, lo, hi, a=0.0, z=1.0):
            r = N("ShaderNodeMapRange")
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value, r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = lo, hi, a, z
            L(v, r.inputs["Value"])
            return r.outputs[0]

        def ma(op, x, y):
            q = N("ShaderNodeMath")
            q.operation, q.use_clamp = op, op != "MULTIPLY_ADD"
            for i, v in enumerate((x, y)):
                L(v, q.inputs[i]) if hasattr(v, "is_linked") else setattr(q.inputs[i], "default_value", v)
            return q.outputs[0]

        def mix(f, x, y):
            q = N("ShaderNodeMix")
            q.data_type = "RGBA"
            L(f, q.inputs["Factor"]) if hasattr(f, "is_linked") else setattr(q.inputs["Factor"], "default_value", f)
            for i, v in ((6, x), (7, y)):
                L(v, q.inputs[i]) if hasattr(v, "is_linked") else setattr(q.inputs[i], "default_value", (*v, 1))
            return q.outputs[2]
        c = np.array(color)
        col = mix(ramp(noise(9, 4), .35, .68), tuple(c), tuple(c * (1 - yellow * np.array([.10, .22, .55])) * .86))
        ao = N("ShaderNodeAmbientOcclusion")
        ao.samples, ao.inputs["Distance"].default_value = 6, .012
        grime = ma("MULTIPLY", ramp(ao.outputs["AO"], .92, .45), ramp(noise(140, 8, .7), .25, .60))
        col = mix(grime, col, tuple(c * .16 + np.array([.010, .007, .004])))
        g = N("ShaderNodeNewGeometry")
        sx = N("ShaderNodeSeparateXYZ")
        L(g.outputs["Normal"], sx.inputs[0])
        up = ma("MULTIPLY", ramp(sx.outputs[2], .55, .98), ma("ADD", ramp(noise(55, 8, .75), .42, .72), ramp(noise(1500, 2), .62, .72)))
        dst = ma("MULTIPLY", up, dust)
        col = mix(dst, col, (.21, .20, .18))
        L(col, b.inputs["Base Color"])
        # scratches: noise drawn out along two directions
        sc = None
        for k, ang in enumerate((.35, -1.05, 1.9)):
            mp = N("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = (.3 * k, .2, ang), (28, 1900, 1900)
            L(tc, mp.inputs["Vector"])
            v = ma("MULTIPLY", ramp(noise(1, 2, .5, mp.outputs[0]), .665, .72), ramp(noise(24, 3), .50, .66))
            sc = v if sc is None else ma("MAXIMUM", sc, v)
        grease = ma("MULTIPLY", ramp(noise(620, 2, .5, dist=1.4), .46, .54), ramp(noise(42, 3), .52, .64))
        ro = ma("ADD", ramp(noise(17, 6, .7), .3, .7, rough * .80, rough * 1.35), ma("MULTIPLY", sc, .30 * wear))
        ro = ma("ADD", ma("ADD", ro, ma("MULTIPLY", grease, .10 * wear)), ma("MULTIPLY", dst, .9))
        L(ma("ADD", ro, ma("MULTIPLY", grime, .30)), b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = .42
        h = ma("ADD", ma("MULTIPLY", noise(260, 4), .55), ma("MULTIPLY", sc, -.5))
        bp = N("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .22 * wear, .00035
        L(h, bp.inputs["Height"])
        L(bp.outputs["Normal"], b.inputs["Normal"])
        self.m[name] = m
        return m

    def image_mat(self, name, px, rough=.5, emit=0.0, base=1.0, coat=0.0):
        """Material from a numpy picture (h, w, 3), first row at the bottom, mapped by UV."""
        h, w = px.shape[:2]
        im = bpy.data.images.new(name, w, h, float_buffer=True)
        im.pixels.foreach_set(np.dstack([px, np.ones((h, w))]).astype(np.float32).ravel())
        im.pack()
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b, t = nt.nodes["Principled BSDF"], nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value = rough, coat
        if base:
            nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        else:
            b.inputs["Base Color"].default_value = (.01, .01, .01, 1)
        if emit:
            nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emit
        return m

    # ------------------------------------------------------------ geometry
    def mesh(self, name, V, F, m=None, smooth=False, uv=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.asarray(V, float).tolist(), [], [tuple(int(i) for i in f) for f in F])
        if uv is not None:
            me.uv_layers.new().data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
        if smooth:
            me.shade_smooth()
        o = self.link(bpy.data.objects.new(name, me))
        if m:
            me.materials.append(m)
        return o

    def box(self, name, c, s, m, bev=.003, seg=3, rot=None):
        """Box from its centre-bottom c and size s."""
        w, d, h = s
        V = [(x * w / 2, y * d / 2, z * h) for z in (0, 1) for y in (-1, 1) for x in (-1, 1)]
        o = self.mesh(name, V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)
        o.location = c
        if rot:
            o.rotation_euler = rot
        if bev:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments, b.harden_normals = bev, seg, True
            o.data.shade_smooth()
        return o

    def lathe(self, name, prof, m, n=48, loc=(0, 0, 0), rot=None):
        """Body of revolution round z from (radius, z) pairs."""
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        V = [(r * math.cos(t), r * math.sin(t), z) for r, z in prof for t in a]
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]
        F += [tuple(reversed(range(n))), tuple((len(prof) - 1) * n + i for i in range(n))]
        o = self.mesh(name, V, F, m)
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(35))
        o.location = loc
        if rot:
            o.rotation_euler = rot
        return o

    def tube(self, name, pts, r, m, res=6):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, res
        s = cu.splines.new("POLY")
        s.points.add(len(pts) - 1)
        s.points.foreach_set("co", np.c_[np.asarray(pts, float), np.ones(len(pts))].astype(np.float32).ravel())
        s.use_smooth = True
        cu.materials.append(m)
        return self.link(bpy.data.objects.new(name, cu))

    def group(self, name, obs, loc=(0, 0, 0), rz=0.0, rx=0.0):
        e = self.link(bpy.data.objects.new(name, None))
        for o in obs:
            if o.parent is None:
                o.parent = e
        e.location, e.rotation_euler = loc, (rx, 0, rz)
        return e

    def model(self, d, n, loc, rz=0.0, scale=1.0):
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f"{d}/{n}/{n}.gltf")
        new = [o for o in bpy.data.objects if o not in old]
        e = self.group("E_" + n, new, loc, rz)
        e.scale = (scale,) * 3
        bpy.context.view_layer.update()
        e.location.z += loc[2] - min((o.matrix_world @ Vector(c)).z for o in new if o.type == "MESH" for c in o.bound_box)
        return e


def glass_grid(w, h, sag, n=28):
    """A curved CRT face w x h (x, z), bulging toward -y by `sag`, with rounded corners. -> V, F, uv per loop."""
    V, uv, F = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            a, b = i / n * 2 - 1, j / n * 2 - 1
            k = 1 - .055 * (a * a * b * b)                        # corners pulled in
            sq = (1 - .028 * b * b, 1 - .028 * a * a)
            V.append((a * w / 2 * k * sq[0], -sag * (1 - .5 * a * a - .5 * b * b), b * h / 2 * k * sq[1]))
            uv.append((i / n, j / n))
    for j in range(n):
        for i in range(n):
            q = j * (n + 1) + i
            F.append((q, q + 1, q + n + 2, q + n + 1))
    return V, F, [uv[i] for f in F for i in f]


def crt(k, w=.40, h=.34, d=.42, screen=None, name="crt"):
    """A thick steel-cased display: hammered enamel case, plastic bezel, curved glass, knobs, vents. Front faces -y, base at z = 0.
    `screen`: material of the glass. Returns (empty, glass object)."""
    case = k.mat("case", tex="green_metal_rust", scale=1.6, sat=.28, val=1.25, rough=.62, tint=(.62, .70, .68))
    bez = k.mat("bezel", (.045, .047, .044), .42, dirt=.35)
    knob = k.mat("bakelite", (.018, .017, .016), .30, dirt=.4)
    pale = k.mat("ivoryplastic", (.44, .41, .33), .42, dirt=.35)
    W, H = w * .74, h * .80
    cx, cz = -w * .095, h * .52
    o = [k.box("case", (0, d / 2, 0), (w, d, h), case, .012, 4)]
    # a stepped bezel as a frame of four bars, so that the glass sits inside it
    t = .022
    for x, z, a, b in ((cx, cz + H / 2, W + 2 * t, t), (cx, cz - H / 2 - t, W + 2 * t, t)):
        o.append(k.box("bz", (x, -.006, z), (a, .030, b), bez, .006))
    for sx in (-1, 1):
        o.append(k.box("bz", (cx + sx * (W / 2 + t / 2), -.006, cz - H / 2 - t), (t, .030, H + 2 * t), bez, .006))
    o.append(k.box("bzback", (cx, .004, cz - H / 2), (W, .006, H), bez, 0))
    V, F, uv = glass_grid(W * 1.015, H * 1.015, .020)
    g = k.mesh(name + "_glass", V, F, screen, True, uv)
    g.location = (cx, .001, cz)
    o.append(g)
    x = w * .425
    for i in range(4):
        z = h * (.24 + .16 * i)
        o.append(k.lathe("knob", [(.0135, 0), (.0135, .006), (.0105, .008), (.0098, .019), (.0085, .0205)], knob, 32, (x, 0, z), (math.pi / 2, 0, 0)))
        o.append(k.box("mark", (x, -.0207, z + .002), (.0014, .0008, .0075), pale, 0))
    o.append(k.box("plate", (x, -.0012, h * .10), (.040, .002, .018), pale, .001))
    for i in range(9):
        o.append(k.box("vent", (0, d * (.30 + .06 * i), h - .001), (w * .6, .008, .0022), bez, 0))
    for sx in (-1, 1):
        o.append(k.lathe("screw", [(.004, 0), (.004, .0015), (.003, .0022)], k.mat("screw", (.5, .5, .48), .35, 1, dirt=.4), 12, (sx * w * .47, -.0002, h * .95), (math.pi / 2, 0, 0)))
    return k.group("E_" + name, o), g


def keyboard(k, w=.50, lampm=None, seed=1, rows=5, cols=14, dead=.12):
    """A sloped operator's panel: worn mechanical keys, guarded toggles, small lamps. Front edge at y = 0, base z = 0."""
    rng = np.random.default_rng(seed)
    case = k.mat("case", tex="green_metal_rust", scale=1.6, sat=.28, val=1.25, rough=.62, tint=(.62, .70, .68))
    keys = [k.mat("key_ivory", (.46, .43, .35), .40, dirt=.45), k.mat("key_grey", (.13, .14, .135), .42, dirt=.45), k.mat("key_dark", (.03, .031, .031), .36, dirt=.4)]
    metal = k.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35)
    d, h0, h1 = .24, .030, .100
    V = [(sx * w / 2, y, z) for sx in (-1, 1) for y, z in ((0, 0), (d + .06, 0), (d + .06, h1), (d, h1), (0, h0))]
    c = k.mesh("console", V, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)], case)
    b = c.modifiers.new("b", "BEVEL")
    b.width, b.segments = .006, 4
    tilt = math.atan2(h1 - h0, d)
    o, lamps = [c], []
    px = w / (cols + 1.2)
    for r in range(rows):
        for q in range(cols):
            if rng.random() < dead or q == cols // 3:
                continue
            u = (r + .75) / (rows + .55)
            p = ((q - (cols - 1) / 2) * px, d * u, h0 + (h1 - h0) * u)
            if r == rows - 1:
                if lampm and rng.random() < .55:
                    m = lampm[rng.integers(len(lampm))]
                    lamps.append(k.lathe("lamp", [(.0055, 0), (.0055, .003), (.0045, .0055), (.002, .0068)], m, 20, p, (tilt, 0, 0)))
                    o.append(k.lathe("lampring", [(.0075, 0), (.0075, .002), (.006, .0026)], metal, 20, p, (tilt, 0, 0)))
                else:
                    o.append(k.lathe("tbase", [(.007, 0), (.007, .003), (.004, .005)], metal, 16, p, (tilt, 0, 0)))
                    o.append(k.lathe("tog", [(.0018, 0), (.0024, .016), (.0012, .0175)], metal, 12, p, (tilt + (.38 if rng.random() < .5 else -.38), 0, 0)))
            else:
                m = keys[rng.choice(3, p=[.55, .30, .15])]
                o.append(k.box("key", p, (px * .74, .021, .010 + rng.uniform(-.0008, .0008)), m, .0024, 3, (tilt + rng.normal(0, .012), 0, rng.normal(0, .008))))
    return k.group("E_keys", o + lamps), lamps


def phone(k, up=False):
    """A plain Soviet rotary desk set of the 1970s-80s, 21 cm wide. Origin at its centre, front toward -y. -> (empty, handset empty, wheel)."""
    body = k.aged("phone_ivory", (.40, .355, .255), .36, .42, 1.0, .8)
    dark = k.aged("phone_dark", (.017, .0155, .014), .30, .30, 1.25)
    pale = k.aged("phone_num", (.52, .49, .40), .50, .25, .8, .8)
    metal = k.mat("chrome", (.62, .62, .60), .24, 1, dirt=.35)
    # body: a lofted wedge with soft shoulders, wider at the foot
    ys = np.concatenate([[0, .004, .014, .030, .055], np.linspace(.09, .90, 13), [.945, .972, .988, .997, 1]])     # ends rolled over
    top = lambda y: np.interp(y, [0, .10, .30, .52, .62, .70, .84, 1], [.027, .034, .049, .066, .074, .0775, .0785, .068])
    V, F, n = [], [], 48
    for y in ys:
        yy, z1 = -.105 + .205 * y, top(y)
        e = min(y, 1 - y) / .055
        roll = .008 * (1 - math.sqrt(max(0, 1 - (1 - min(1, e)) ** 2)))
        z1 -= roll * 1.1
        w0, w1 = .108 - .004 * abs(y - .5), .092 - .006 * abs(y - .5)
        for i in range(n):
            t = i / n * 2 * math.pi
            c, s = math.cos(t), math.sin(t)
            p = .34
            sx, sz = math.copysign(abs(c) ** p, c), (math.copysign(abs(s) ** p, s) + 1) / 2
            V.append((sx * (w0 - roll + (w1 - w0) * sz), yy, .004 + roll * .5 + sz * (z1 - .004 - roll * .5)))
    m = len(ys)
    F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m - 1) for i in range(n)]
    F += [tuple(range(n)), tuple(reversed(range((m - 1) * n, m * n)))]
    b = k.mesh("ph_body", V, F, body, True)
    bv = b.modifiers.new("b", "BEVEL")
    bv.width, bv.segments, bv.limit_method, bv.angle_limit = .006, 4, "ANGLE", math.radians(50)
    o = [b]
    tilt = math.atan2(.036, .092)
    dc = (0, -.040, .0535)
    R = Matrix.Rotation(tilt, 4, "X")
    ring = k.lathe("ph_ring", [(.047, -.004), (.047, .004), (.045, .006), (.0425, .0062)], dark, 64, dc, (tilt, 0, 0))
    plate = k.lathe("ph_plate", [(.043, 0), (.043, .0064), (.042, .0066)], pale, 64, dc, (tilt, 0, 0))
    o += [ring, plate]
    # finger wheel: a disc with ten real holes
    na, Rw, rh, rc = 200, .0405, .0068, .0305
    hole = [math.radians(-28 + 29.5 * i) for i in range(10)]
    import mathutils.geometry as mg
    outer = [(Rw * math.cos(2 * math.pi * i / na), Rw * math.sin(2 * math.pi * i / na)) for i in range(na)]
    loops = [outer] + [[(rc * math.cos(a) + rh * math.cos(-2 * math.pi * j / 24), rc * math.sin(a) + rh * math.sin(-2 * math.pi * j / 24)) for j in range(24)] for a in hole]
    tri = mg.tessellate_polygon([[Vector((x, y, 0)) for x, y in lp] for lp in loops])
    P = [(x, y, 0) for lp in loops for x, y in lp]
    wh = k.mesh("ph_wheel", P, tri, dark)
    so = wh.modifiers.new("s", "SOLIDIFY")
    so.thickness, so.offset = .0022, 1
    bw = wh.modifiers.new("b", "BEVEL")
    bw.width, bw.segments, bw.limit_method = .0006, 2, "ANGLE"
    wh.location, wh.rotation_euler = Vector(dc) + R @ Vector((0, 0, .0082)), (tilt, 0, 0)
    hub = k.lathe("ph_hub", [(.0165, 0), (.0165, .0030), (.0150, .0038)], pale, 48, Vector(dc) + R @ Vector((0, 0, .0100)), (tilt, 0, 0))
    o += [wh, hub]
    for i, a in enumerate(hole):                                # digits under the holes
        fc = bpy.data.curves.new("num", "FONT")
        fc.body, fc.size, fc.align_x, fc.align_y = "1234567890"[i], .0088, "CENTER", "CENTER"
        fc.materials.append(k.mat("num_ink", (.018, .018, .020), .6))
        t = k.link(bpy.data.objects.new("num", fc))
        t.location, t.rotation_euler = Vector(dc) + R @ Vector((rc * math.cos(a), rc * math.sin(a), .0076)), (tilt, 0, 0)
        o.append(t)
    st = k.box("ph_stop", Vector(dc) + R @ Vector((.036, -.024, .009)), (.016, .0035, .0022), metal, .0006, 2, (tilt, 0, math.radians(-34)))
    o.append(st)
    o.append(k.box("ph_base", (0, -.0025, .0012), (.2125, .2015, .0052), dark, .0016, 3))                      # the metal floor plate shows as a dark line under the shell
    for sx in (-1, 1):
        for y in (-.082, .078):
            o.append(k.lathe("ph_foot", [(.0085, -.0030), (.0085, .0010), (.0070, .0016)], dark, 24, (sx * .088, y, .0008)))
    for sx in (-1, 1):                                          # cradle: a saddle grown out of the shell, two tapering prongs with a round valley, a plunger
        Y, Z = np.linspace(.0145, .0835, 40), []
        for y in Y:
            q = abs(y - .049) / .0345
            Z.append(.0745 + .0225 * np.clip((q - .36) / .30, 0, 1) ** 1.6 * (1 - np.clip((q - .82) / .18, 0, 1) ** 2.2 * .96) if q > .36 else .0745)
        V, F, M = [], [], 14
        for y, z in zip(Y, Z):
            q = abs(y - .049) / .0345
            w_ = .0135 * (1 - .28 * np.clip((z - .0745) / .0225, 0, 1)) * (1 - .25 * max(0, q - .85) / .15)
            for i in range(M):
                t = i / (M - 1) * math.pi
                V.append((sx * .044 + w_ * math.copysign(abs(math.cos(t)) ** .45, math.cos(t)), y, .066 + (z - .066) * abs(math.sin(t)) ** .45))
        F = [(a * M + i, (a + 1) * M + i, (a + 1) * M + i + 1, a * M + i + 1) for a in range(39) for i in range(M - 1)] + [tuple(range(M)), tuple(reversed(range(39 * M, 40 * M)))]
        hn = k.mesh("ph_horn", V, F, body, True)
        su = hn.modifiers.new("s", "SUBSURF")
        su.levels = su.render_levels = 1
        o.append(hn)
        o.append(k.lathe("ph_plunger", [(.0045, 0), (.0045, .010), (.003, .0115)], metal, 20, (sx * .044, .049, .0725)))
    # handset: a swept bar with round cups
    H = []
    t_ = np.linspace(-1, 1, 41)
    n2, V, F = 24, [], []
    for t in t_:
        x, z = t * .098, .030 - .012 * abs(t) ** 2.4
        rx, rz = .0125 + .006 * abs(t) ** 5, .0105 + .004 * abs(t) ** 6
        for i in range(n2):
            a = i / n2 * 2 * math.pi
            V.append((x, rx * math.cos(a), z + rz * math.sin(a)))
    F = [(a * n2 + i, (a + 1) * n2 + i, (a + 1) * n2 + (i + 1) % n2, a * n2 + (i + 1) % n2) for a in range(40) for i in range(n2)]
    F += [tuple(range(n2)), tuple(reversed(range(40 * n2, 41 * n2)))]
    bar = k.mesh("hs_bar", V, F, dark, True)
    H.append(bar)
    for sx in (-1, 1):
        cup = k.lathe("hs_cup", [(.0200, -.012), (.0265, -.0105), (.0272, -.004), (.0240, .004), (.0190, .016), (.0145, .026)], dark, 48, (sx * .091, 0, .004), (0, sx * math.radians(-9), 0))
        cap = k.lathe("hs_cap", [(.0265, -.0135), (.0275, -.0120), (.0275, -.0085), (.0262, -.0070)], dark, 48, (sx * .091, 0, .004), (0, sx * math.radians(-9), 0))
        H += [cup, cap]
    hs = k.group("E_handset", H, (0, .049, .086))
    e = k.group("E_phone", o)
    hs.parent = e
    return e, hs, wh


def coil(k, a, b, sag=.05, side=(0, 0, 0), turns=46, r=.0052, wire=.0017, m=None):
    """A coiled cord hanging from a to b."""
    a, b, side = Vector(a), Vector(b), Vector(side)
    N = turns * 14
    path = [a.lerp(b, t) + side * math.sin(math.pi * t) - Vector((0, 0, sag)) * math.sin(math.pi * t) for t in np.linspace(0, 1, N)]
    pts, up = [], Vector((0, 0, 1))
    for i, p in enumerate(path):
        d = (path[min(i + 1, N - 1)] - path[max(i - 1, 0)]).normalized()
        u = d.cross(up).normalized()
        v = d.cross(u)
        an = 2 * math.pi * i / 14
        pts.append(p + (u * math.cos(an) + v * math.sin(an)) * r)
    return k.tube("cord", pts, wire, m or k.mat("phone_dark"), 4)
