"""EP.004 (projects/gps) s02, the episode's ONE 3D shot (founder's brief: «لقطة 3D الوحيدة لقمر فوق الأرض»):
«فوق رأسك، تحمل أقمار جي بي إس ساعاتٍ ذرّية.» A GPS satellite in its orbit over the Earth's limb, the camera pulling
back from its gold body to reveal the planet below, the Arabian Peninsula turned toward us.

Likeness: a generic GPS satellite of the current generation (box bus in gold insulation foil, a nadir panel with a ring
of helical L-band antennas, two solar wings), not a copy of any manufacturer's artwork (docs/visual-references.md).
Scale: real angular size of the Earth from GPS orbit (about 20,200 km up: radius ~14 degrees), not real distances.
The Earth uses the SAME Natural Earth land as the 2D maps (nfq3d/assets/earth_texture.py), muted: one visual world.
The clock's pulse and every word are drawn by the engine over the plate."""
import math

import bmesh
import bpy
from mathutils import Vector

from nfq3d import core, materials as M

STUDIO_CACHE = __import__("pathlib").Path(__file__).resolve().parents[2] / ".cache" / "three-d"
R_E, D_E, PITCH_E = 1250.0, 5200.0, 22.0      # Earth radius and distance (scaled: real angular size), direction below the satellite
EARTH_C = Vector((0.0, D_E * math.cos(math.radians(PITCH_E)), -D_E * math.sin(math.radians(PITCH_E))))


def _mesh(sc, name, build, mat=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    core.link(sc, ob, parent)
    ob.location, ob.rotation_euler = loc, rot
    if mat:
        ob.data.materials.append(mat)
    return ob


def box(sx, sy, sz):
    return lambda bm: bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bmesh.ops.create_cube(bm, size=1.0)["verts"])


def cyl(r, h, seg=24):
    return lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h)


def sphere(r, seg=96, rings=48, uv=False):
    def make(bm):
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
        if not uv:
            return
        lay = bm.loops.layers.uv.new("UVMap")       # equirectangular: u = (lon + 180) / 360, v = (lat + 90) / 180
        for fc in bm.faces:
            ll = [(math.atan2(lp.vert.co.y, lp.vert.co.x), math.asin(max(-1.0, min(1.0, lp.vert.co.z / r)))) for lp in fc.loops]
            body = [lo for lo, la in ll if abs(la) < math.pi / 2 - 1e-4]
            wrap = max(body) - min(body) > math.pi
            mid = sum((lo + 2 * math.pi if wrap and lo < 0 else lo) for lo in body) / len(body)
            for lp, (lo, la) in zip(fc.loops, ll):
                if abs(la) >= math.pi / 2 - 1e-4:
                    lo = mid                                   # a pole takes its face's longitude
                elif wrap and lo < 0:
                    lo += 2 * math.pi
                lp[lay].uv = ((lo + math.pi) / (2 * math.pi), (la + math.pi / 2) / math.pi)
    return make


# ------------------------------------------------------------------ materials
def gold_foil():
    m, nt = M._mat("gold_foil")
    crinkle = M.noise(nt, M.coords(nt), 24.0, detail=6.0, rough=0.65)
    col = M.mix_rgb(nt, M.maprange(nt, crinkle, 0.42, 0.58), (0.30, 0.17, 0.04), (0.86, 0.62, 0.24))
    return M.finish(m, nt, M.principled(nt, col, rough=0.34, metal=0.78, normal=M.bump(nt, crinkle, 0.4, 0.02)), haze=False)


def panel(name, color, rough=0.45, metal=0.0):
    m, nt = M._mat(name)
    return M.finish(m, nt, M.principled(nt, color, rough=rough, metal=metal), haze=False)


def solar():
    m, nt = M._mat("solar")
    b = nt.nodes.new("ShaderNodeTexBrick")
    nt.links.new(M.coords(nt, "UV") if False else M.coords(nt), b.inputs["Vector"])
    b.inputs["Scale"].default_value, b.inputs["Mortar Size"].default_value = 3.2, 0.012
    b.offset = 0.0
    b.inputs["Color1"].default_value = (0.020, 0.040, 0.095, 1)
    b.inputs["Color2"].default_value = (0.028, 0.052, 0.115, 1)
    b.inputs["Mortar"].default_value = (0.42, 0.44, 0.46, 1)
    return M.finish(m, nt, M.principled(nt, b.outputs["Color"], rough=0.22, metal=0.25, spec=0.7), haze=False)


def earth():
    m, nt = M._mat("earth")
    co, uv = M.coords(nt), M.coords(nt, "UV")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(STUDIO_CACHE / "earth_color.png"))
    tex.interpolation = "Cubic"
    nt.links.new(uv, tex.inputs["Vector"])
    msk = nt.nodes.new("ShaderNodeTexImage")
    msk.image = bpy.data.images.load(str(STUDIO_CACHE / "earth_mask.png"))
    msk.image.colorspace_settings.name = "Non-Color"
    nt.links.new(uv, msk.inputs["Vector"])
    grain = M.noise(nt, co, 0.006, detail=8.0, rough=0.6)            # relief on land, in the muted palette
    land_tone = M.mix_rgb(nt, M.maprange(nt, grain, 0.3, 0.7), (0.11, 0.090, 0.050), (0.21, 0.165, 0.090))
    col = M.mix_rgb(nt, msk.outputs["Color"], tex.outputs["Color"], land_tone)
    rough = M.maprange(nt, msk.outputs["Color"], 0.0, 1.0, 0.62, 0.9, smooth=False)   # the sea: a faint sheen, no hot spot
    return M.finish(m, nt, M.principled(nt, col, rough=rough, spec=0.2, normal=M.bump(nt, grain, 0.25, 2.0)), haze=False)


def atmosphere():
    m, nt = M._mat("atmosphere")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    rim = M.math_node(nt, "POWER", lw.outputs["Facing"], 3.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.42, 0.66, 0.78, 1)        # muted cyan, close to the 2D sea glow
    em.inputs["Strength"].default_value = 2.2
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rim, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return M.finish(m, nt, mix.outputs[0], haze=False)


def starfield(sc):
    w = bpy.data.worlds.new("space")
    sc.world = w
    nt = w.node_tree
    co = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 170.0
    nt.links.new(co, v.inputs["Vector"])
    star = M.maprange(nt, v.outputs["Distance"], 0.0, 0.09, 1.0, 0.0)
    bright = M.math_node(nt, "MULTIPLY", star, M.maprange(nt, v.outputs["Color"], 0.6, 1.0, 0.0, 1.0))
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.85, 0.82, 0.74, 1)
    nt.links.new(M.math_node(nt, "MULTIPLY", bright, 3.0), bg.inputs["Strength"])
    lp = nt.nodes.new("ShaderNodeLightPath")                         # stars for the camera only: no fill light
    mix = nt.nodes.new("ShaderNodeMixShader")
    dark = nt.nodes.new("ShaderNodeBackground")
    dark.inputs["Color"].default_value, dark.inputs["Strength"].default_value = (0.02, 0.025, 0.03, 1), 0.25
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(dark.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])


# ------------------------------------------------------------------ the satellite
WING_TILT = 36.0   # the wings turn on their yoke to face the sun (local x is the wing axis)
SAT_TILT = 20.0    # the nadir panel leans toward the Earth, ahead and below


def satellite(sc):
    root = core.empty(sc, "gps_sat")
    gold, white, grey = gold_foil(), panel("radiator", (0.78, 0.77, 0.73), 0.35), panel("truss", (0.30, 0.30, 0.31), 0.4, 0.8)
    cells = solar()
    _mesh(sc, "bus", box(1.9, 2.2, 2.4), gold, root)
    for s in (-1, 1):                                            # radiator panels on the faces that carry the wings
        _mesh(sc, f"rad{s}", box(0.04, 1.7, 1.7), white, root, loc=(s * 0.97, 0, 0.1))
    _mesh(sc, "nadir", box(1.7, 2.0, 0.08), white, root, loc=(0, 0, -1.24))
    for i in range(12):                                          # the L-band array: a ring of helical antennas
        a = 2 * math.pi * i / 12
        r = 0.62 if i % 2 else 0.38
        _mesh(sc, f"helix{i}", cyl(0.07, 0.55, 16), white, root, loc=(r * math.cos(a), r * math.sin(a), -1.55))
    _mesh(sc, "helix_c", cyl(0.08, 0.6, 16), white, root, loc=(0, 0, -1.57))
    _mesh(sc, "dish", cyl(0.32, 0.06, 32), white, root, loc=(0.55, -0.75, -1.32))
    for s in (-1, 1):                                            # two solar wings on yokes, along x
        _mesh(sc, f"yoke{s}", cyl(0.04, 1.2, 10), grey, root, loc=(s * 1.55, 0, 0.0), rot=(0, math.pi / 2, 0))
        wing = core.empty(sc, f"wing{s}", root)
        wing.location, wing.rotation_euler = (s * 2.1, 0, 0), (math.radians(WING_TILT), 0, 0)
        for k in range(2):
            _mesh(sc, f"panel{s}{k}", box(2.6, 2.3, 0.05), cells, wing, loc=(s * (1.4 + k * 2.68), 0, 0))
            _mesh(sc, f"frame{s}{k}", box(2.66, 2.36, 0.03), grey, wing, loc=(s * (1.4 + k * 2.68), 0, -0.03))
    return root


def earth_rotation(lon, lat, spin_deg):
    """Rotation that turns the point (lon, lat) toward the camera's upper view of the Earth (just short of the far limb),
    north pointing away from the camera, plus a slow spin about the Earth's own axis."""
    from mathutils import Matrix
    L, P = math.radians(lon + spin_deg), math.radians(lat)
    r = Vector((math.cos(P) * math.cos(L), math.cos(P) * math.sin(L), math.sin(P)))
    north = Vector((-math.sin(P) * math.cos(L), -math.sin(P) * math.sin(L), math.cos(P)))
    loc = Matrix((r, north, north.cross(r))).transposed()
    u0 = (-EARTH_C).normalized()                                     # Earth centre -> camera
    n = (Matrix.Rotation(math.radians(-35.0), 3, "X") @ u0).normalized()  # 35 deg up the disc: mid-band, short of the limb
    t = (Matrix.Rotation(math.radians(-90.0), 3, "X") @ n).normalized()
    world = Matrix((n, t, t.cross(n))).transposed()
    return (world @ loc.transposed()).to_euler()


def build(sc, ctx):
    N = ctx["frames"]
    sc.view_settings.exposure = -0.2
    starfield(sc)
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy, ld.color, ld.angle = 4.2, (1.0, 0.93, 0.82), math.radians(0.6)
    sun = bpy.data.objects.new("sun", ld)
    sc.collection.objects.link(sun)
    d = core.sun_dir(215, 50)                                    # high, behind the camera and to the left
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    e = _mesh(sc, "earth", sphere(R_E, 192, 96, uv=True), earth(), loc=EARTH_C, smooth=True)
    _mesh(sc, "atmo", sphere(R_E * 1.022, 160, 80), atmosphere(), loc=EARTH_C, smooth=True)
    sat = satellite(sc)
    p = ctx.get("params", {})
    lon0, lat0 = p.get("lon", 45.0), p.get("lat", 24.0)          # the Arabian Peninsula turned toward the camera

    core.key_every_frame(e, N, lambda f: {"rotation_euler": earth_rotation(lon0, lat0, core.track([(0, 1.5), (N - 1, -1.5)], f))})
    core.key_every_frame(sat, N, lambda f: {"rotation_euler": (math.radians(SAT_TILT), 0.0,
                                                               math.radians(core.track([(0, 14.0), (N - 1, 4.0)], f)))})
    cam = core.camera(sc, lens=p.get("lens", 45.0))
    cam.data.clip_start, cam.data.clip_end = 0.5, 20000.0

    def cam_at(f):
        t = core.track([(0, 0.0), (N - 1, 1.0)], f)
        dist, el, az = 20.0 + 30.0 * t, 5.0 + 3.0 * t, 184.0 - 6.0 * t      # pull back and drift: the Earth opens below
        target = (0.0, 0.0, -dist * math.tan(math.radians(4.5)))     # the satellite sits in the upper third
        return core.orbit(target, az, el, dist)

    core.key_every_frame(cam, N, cam_at)
