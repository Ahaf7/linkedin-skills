"""16:9 link test, Blender -> Remotion: a candle lights and brings a closed book and a sheet out of the dark.

One dominant action (the flame), then a readable hold. No fact, name or brand asset is in the picture. Units: metres.
"""
import math

import bpy
from mathutils import Euler, Vector

from nfq3d import core



def _mat(name, color, rough=0.7, noise=None, bump=0.0, scale=(1, 1, 1), sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.02, 0.008, 0.003)
    if noise:
        tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = scale
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = noise, 7
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
        r.color_ramp.elements[0].color = (*[c * 0.45 for c in color], 1)
        r.color_ramp.elements[1].color = (*color, 1)
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.002
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _box(sc, name, size, loc, mat, rot=0.0, bevel=0.002):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, rot))
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments = bevel, 3
    o.data.materials.append(mat)
    return o


def _lathe(name, pts, loc, mat, seg=64):
    v = [(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z) for r, z in pts for k in range(seg)]
    f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)
         for i in range(len(pts) - 1) for k in range(seg)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def _flicker(f, IGNITE, FULL):
    on = core.track([(IGNITE, 0.0), (IGNITE + 5, 0.55), (IGNITE + 11, 0.30), (FULL, 1.0)], f)
    return on * (1 + 0.045 * math.sin(f * 0.83) + 0.03 * math.sin(f * 2.17 + 1.3) + 0.02 * math.sin(f * 3.71))


def build(sc, ctx):
    wood = _mat("wood", (0.16, 0.075, 0.032), 0.74, noise=9, bump=0.35, scale=(0.7, 9, 1))
    leather = _mat("leather", (0.13, 0.032, 0.018), 0.52, noise=130, bump=0.5)
    page = _mat("page", (0.62, 0.50, 0.32), 0.9, noise=60, bump=0.1, scale=(1, 1, 30))
    sheet = _mat("sheet", (0.66, 0.54, 0.36), 0.92, noise=14, bump=0.15)
    brass = _mat("brass", (0.55, 0.33, 0.12), 0.32)
    next(n for n in brass.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = 1.0
    wax = _mat("wax", (0.80, 0.66, 0.44), 0.45, sss=0.35)
    wall = _mat("wall", (0.10, 0.075, 0.055), 0.95, noise=5, bump=0.6)
    _box(sc, "desk", (2.6, 1.3, 0.05), (0, 0.1, -0.025), wood)
    _box(sc, "wall", (6, 0.1, 3), (0, 1.35, 1.0), wall, bevel=0)
    # book: pages sit between two covers and stop short of them, so nothing passes through anything
    rot, bx = math.radians(-14), Vector((-0.24, 0.10, 0))
    R = Euler((0, 0, rot)).to_matrix()
    _box(sc, "cover_low", (0.24, 0.32, 0.005), bx + Vector((0, 0, 0.0026)), leather, rot)
    _box(sc, "pages", (0.222, 0.302, 0.045), bx + R @ Vector((-0.004, 0, 0.0279)), page, rot, 0.001)
    _box(sc, "cover_top", (0.24, 0.32, 0.005), bx + Vector((0, 0, 0.0532)), leather, rot)
    _box(sc, "spine", (0.006, 0.32, 0.0556), bx + R @ Vector((-0.1235, 0, 0.0279)), leather, rot, 0.002)
    _box(sc, "sheet", (0.21, 0.29, 0.0008), (0.30, -0.10, 0.0005), sheet, math.radians(9), 0)
    c = Vector((0.06, 0.20, 0))
    _lathe("holder", [(0.0, 0.0005), (0.070, 0.0005), (0.075, 0.012), (0.071, 0.013), (0.064, 0.005), (0.022, 0.006),
                      (0.018, 0.012), (0.018, 0.034), (0.0145, 0.034), (0.0145, 0.0085), (0.0, 0.0085)], c, brass)
    _lathe("candle", [(0.0, 0.009), (0.0135, 0.009), (0.0135, 0.150), (0.0125, 0.154), (0.009, 0.151), (0.0, 0.149)], c, wax)
    _lathe("wick", [(0.0011, 0.149), (0.0010, 0.162), (0.0, 0.1625)], c, _mat("wick", (0.01, 0.008, 0.006)), 10)
    fm = bpy.data.materials.new("flame")
    fm.use_nodes = True
    fm.node_tree.nodes.clear()
    em, out = fm.node_tree.nodes.new("ShaderNodeEmission"), fm.node_tree.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (1.0, 0.50, 0.14, 1)
    fm.node_tree.links.new(em.outputs[0], out.inputs[0])
    prof = [(0.0, 0.0), (0.0034, 0.004), (0.0050, 0.010), (0.0046, 0.017), (0.0028, 0.026), (0.0011, 0.034), (0.0, 0.039)]
    flame = _lathe("flame", prof, c + Vector((0, 0, 0.158)), fm, 24)
    flame.visible_diffuse = flame.visible_shadow = False
    ld = bpy.data.lights.new("candle", "POINT")
    ld.color, ld.shadow_soft_size = (1.0, 0.55, 0.22), 0.012
    lo = core.link(sc, bpy.data.objects.new("candle_light", ld))
    moon = bpy.data.lights.new("moon", "AREA")  # a trace of cold fill, so the dark frame still has shapes
    moon.energy, moon.color, moon.size = 0.5, (0.35, 0.48, 0.75), 1.2
    mo = core.link(sc, bpy.data.objects.new("moon", moon))
    mo.location = (-1.5, -0.3, 1.3)
    mo.rotation_euler = (Vector((0, 0.1, 0)) - mo.location).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("dark")
    w.color = (0, 0, 0)
    sc.world = w
    cam = core.camera(sc, 38)
    cam.data.clip_start = 0.02
    cam.data.dof.use_dof, cam.data.dof.aperture_fstop = True, 4.0
    n, ev = ctx["frames"], ctx["events"]  # events: the same frame numbers Remotion gets from shot.json
    for f in range(n):
        k = _flicker(f, ev["ignite"], ev["settled"])
        em.inputs["Strength"].default_value = 14 * k
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)
        ld.energy = 5.0 * k
        ld.keyframe_insert("energy", frame=f)
        sway = 0.0012 * math.sin(f * 0.31) + 0.0007 * math.sin(f * 0.97)
        lo.location = c + Vector((sway * 2, 0, 0.176))
        lo.keyframe_insert("location", frame=f)
        s = max(0.001, min(1.0, k))
        flame.scale = (0.8 + 0.2 * s if k > 0.01 else 0.001, 0.8 + 0.2 * s if k > 0.01 else 0.001, s)
        flame.rotation_euler = (0, sway * 28, 0)
        flame.keyframe_insert("scale", frame=f)
        flame.keyframe_insert("rotation_euler", frame=f)
        u = core.ease(f / max(1, n - 1))
        pos = Vector((0.10, -1.16, 0.40)).lerp(Vector((0.04, -0.94, 0.33)), u)
        tgt = Vector((0.10, 0.10, 0.115))
        cam.location, cam.rotation_euler = pos, (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.dof.focus_distance = (c + Vector((0, 0, 0.1)) - pos).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
