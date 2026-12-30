#!/usr/bin/env python3
"""EP.005: the duty officer from behind (no face is ever shown). -> <out>/officer.blend, objects named OFF_*.

petrov_officer.py <cache_dir> <textures_dir> [--test png]. Body: MakeHuman CC0 (nfq3d/human.py). The tunic is simulated cloth over
the body while it moves into the seated pose, so the folds are physical. Shoulder boards: two stripes, two stars (lieutenant
colonel, S1); cloth colour and board trim are our approximation."""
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

CACHE, TX = Path(sys.argv[1]), Path(sys.argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
T0 = time.time()
rng = np.random.default_rng(5)


def add(o):
    sc.collection.objects.link(o)
    return o


def mesh(name, V, F, uv=None, smooth=True):
    m = bpy.data.meshes.new(name)
    m.from_pydata(np.asarray(V).tolist(), [], [list(map(int, f)) for f in F])
    if uv is not None:
        l = m.uv_layers.new()
        l.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    if smooth:
        m.shade_smooth()
    return add(bpy.data.objects.new(name, m))


# seated, forearms on the desk, head up toward the wall screen
POSE = {
    "spine03": ("rot", (1, 0, 0), -7), "spine01": ("rot", (1, 0, 0), -4), "neck01": ("rot", (1, 0, 0), -6), "head": ("rot", (1, 0, 0), 11),
    "clavicle.R": ("rot", (0, 1, 0), 5), "clavicle.L": ("rot", (0, 1, 0), -4),
    "upperarm01.R": ("aim", (.26, .42, -.87)), "lowerarm01.R": ("aim", (-.30, .93, -.10)),
    "upperarm01.L": ("aim", (-.30, .34, -.89)), "lowerarm01.L": ("aim", (.38, .92, -.06)),
    "upperleg01.R": ("aim", (.16, .98, -.10)), "lowerleg01.R": ("aim", (0, .05, -1)), "upperleg01.L": ("aim", (-.16, .98, -.10)), "lowerleg01.L": ("aim", (0, .05, -1)),
}
h = Human(CACHE / "mh")
N, STEPS = 22, 6
keys = [h.pose(POSE, k / STEPS) for k in range(STEPS)] + [h.pose(POSE)]
keys = [k - np.array([0, h_[1], h_[2]]) for k, h_ in ((k, k[[i for f in h.G["helper-tights"][:0] for i in f] or [0]].mean(0) * 0) for k in keys)]
used = np.array(sorted({i for f in h.G["body"] for i in f}))
back = -np.ones(len(h.V), int)
back[used] = np.arange(len(used))
bf = [[back[i] for i in f] for f in h.G["body"]]
body = mesh("OFF_body", keys[0][used], bf)
body.shape_key_add(name="b")
for s in range(1, STEPS + 1):
    kb = body.shape_key_add(name=f"k{s}")
    kb.data.foreach_set("co", keys[s][used].astype(np.float32).ravel())
    for q in range(STEPS + 1):
        kb.value = 1.0 if q == s else 0.0
        kb.keyframe_insert("value", frame=1 + q * N / STEPS)
col = body.modifiers.new("c", "COLLISION")
body.collision.thickness_outer, body.collision.cloth_friction = 0.004, 12

# the tunic: MakeHuman's own suit surface from hip to collar, let out, then dressed on by simulation
tf = np.array(h.G["helper-tights"])
z = h.V[:, 2]
keep = [f for f in tf if z[f].mean() > .80 and z[f].mean() < 1.60 or (z[f].mean() > .80 and abs(h.V[f, 0]).mean() > .15)]
ids = np.array(sorted({i for f in keep for i in f}))
mp = -np.ones(len(h.V), int)
mp[ids] = np.arange(len(ids))
tun = mesh("OFF_tunic", h.V[ids], [[mp[i] for i in f] for f in keep])
nrm = np.empty(len(ids) * 3, np.float32)
tun.data.vertices.foreach_get("normal", nrm)
nrm = nrm.reshape(-1, 3)
arm = np.clip((abs(h.V[ids, 0]) - .17) / .06, 0, 1)
low = np.clip((1.25 - h.V[ids, 2]) / .25, 0, 1) * (1 - arm)
off = .010 + .016 * arm + .022 * low
co = h.V[ids] + nrm * off[:, None]
co[:, 2] += .004
tun.data.vertices.foreach_set("co", co.astype(np.float32).ravel())
sub = tun.modifiers.new("s", "SUBSURF")
sub.levels = sub.render_levels = 2
bpy.context.view_layer.objects.active = tun
tun.select_set(True)
bpy.ops.object.modifier_apply(modifier="s")
vz = np.array([v.co[:] for v in tun.data.vertices])
g = tun.vertex_groups.new(name="pin")
top = np.where((vz[:, 2] > 1.462) & (abs(vz[:, 0]) < .12))[0]
g.add(top.tolist(), 0.0, "REPLACE")
cl = tun.modifiers.new("cloth", "CLOTH")
st = cl.settings
st.quality, st.mass, st.air_damping = 6, .42, 2.0
st.tension_stiffness, st.compression_stiffness = 30, 14
st.shear_stiffness, st.bending_stiffness = 7, .35
st.tension_damping = st.compression_damping = 12
cl.collision_settings.collision_quality, cl.collision_settings.distance_min = 2, .004
cl.collision_settings.use_self_collision, cl.collision_settings.self_distance_min = False, .004
end = N + 16
sc.frame_end = cl.point_cache.frame_end = end
for f in range(1, end + 1):
    sc.frame_set(f)
    if f % 6 == 0:
        print("sim frame", f, round(time.time() - T0), "s", flush=True)
dg = bpy.context.evaluated_depsgraph_get()
e = tun.evaluated_get(dg)
sim = np.array([v.co[:] for v in e.data.vertices])
tun.modifiers.clear()
tun.data.vertices.foreach_set("co", sim.astype(np.float32).ravel())
import bmesh  # noqa: E402
bm = bmesh.new()
bm.from_mesh(tun.data)
h.pose(POSE)
nk = h.joint("neck01")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > nk[2] - .030 and math.hypot((v.co.x - nk[0]) / .080, (v.co.y - nk[1]) / .078) < 1], context="VERTS")   # under the collar
bm.to_mesh(tun.data)
bm.free()
P = keys[-1]
body.animation_data_clear()
body.data.shape_keys.animation_data_clear() if body.data.shape_keys else None
body.shape_key_clear()
body.data.vertices.foreach_set("co", P[used].astype(np.float32).ravel())
body.modifiers.clear()
print("sim", sim.min(0).round(2), sim.max(0).round(2), flush=True)
sd = tun.modifiers.new("solid", "SOLIDIFY")
sd.thickness, sd.offset = .0025, 1
s2 = tun.modifiers.new("s", "SUBSURF")
s2.levels = s2.render_levels = 1


# ---------------------------------------------------------------- materials
def mat(name, rough=.6, metal=0.0, color=(.2, .2, .2)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    return m, m.node_tree, b


def boxtex(nt, file, scale, space="Object", cs="sRGB"):
    tc, mpn, t = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexImage")
    mpn.inputs["Scale"].default_value = (scale,) * 3
    t.image = bpy.data.images.load(str(file), check_existing=True)
    t.image.colorspace_settings.name = cs
    t.projection, t.projection_blend = "BOX", .25
    nt.links.new(tc.outputs[space], mpn.inputs["Vector"])
    nt.links.new(mpn.outputs["Vector"], t.inputs["Vector"])
    return t


wool, nt, b = mat("off_wool", .92)
t = boxtex(nt, TX / "poly_wool_herringbone_Diffuse.jpg", 3.2)
mx = nt.nodes.new("ShaderNodeMix")
mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
mx.inputs["Factor"].default_value = 1
mx.inputs[7].default_value = (.30, .33, .20, 1)                       # service khaki
nt.links.new(t.outputs["Color"], mx.inputs[6])
nt.links.new(mx.outputs[2], b.inputs["Base Color"])
d = boxtex(nt, TX / "poly_wool_herringbone_Displacement.jpg", 3.2, cs="Non-Color")
bp = nt.nodes.new("ShaderNodeBump")
bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .5, .0012
nt.links.new(d.outputs["Color"], bp.inputs["Height"])
nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
b.inputs["Sheen Weight"].default_value, b.inputs["Sheen Roughness"].default_value = .25, .5
tun.data.materials.append(wool)

skin, nt, b = mat("off_skin", .48, color=(.46, .27, .19))
n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 28, 6
n2.inputs["Scale"].default_value = 900
tc = nt.nodes.new("ShaderNodeTexCoord")
rp = nt.nodes.new("ShaderNodeValToRGB")
rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .3, .75
rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.36, .185, .125, 1), (.52, .33, .235, 1)
for x in (n1, n2):
    nt.links.new(tc.outputs["Object"], x.inputs["Vector"])
nt.links.new(n1.outputs["Fac"], rp.inputs["Fac"])
nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
bp = nt.nodes.new("ShaderNodeBump")
bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .35, .0006
nt.links.new(n2.outputs["Distance"], bp.inputs["Height"])
nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .25, .006
b.inputs["Subsurface Radius"].default_value = (1, .35, .2)
body.data.materials.append(skin)
s3 = body.modifiers.new("s", "SUBSURF")
s3.levels = s3.render_levels = 1

# ---------------------------------------------------------------- hair: short back and sides, about 45 000 strands
HV, HF = P[used], np.array(bf)
head = h.M["head"]
inv = np.linalg.inv(head)
L = (np.c_[HV, np.ones(len(HV))] @ inv.T)[:, :3]                     # the head in its rest axes
c = L[HF].mean(1)
hz0, hc = h.head["head"], np.array([0, h.head["head"][1] + .035, h.V[used, 2].max() - .115])
r_ = c - hc
line = np.interp(c[:, 1] - hc[1], [-.12, -.06, .0, .03, .06, .10], [-.050, -.035, .012, .030, .052, .062])   # hairline height by depth
on = (c[:, 2] > hz0[2] - .01) & (r_[:, 2] > line) & (abs(c[:, 0]) < .083)
ear = (abs(c[:, 0]) > .066) & (r_[:, 1] > -.045) & (r_[:, 1] < .03) & (r_[:, 2] < .022)
sf = HF[on & ~ear]
A, B_, C_, D = (L[sf[:, i]] for i in range(4))
area = np.linalg.norm(np.cross(C_ - A, D - B_), axis=1)
NS = 46000
fi = rng.choice(len(sf), NS, p=area / area.sum())
u, v = rng.random((2, NS, 1))
p0 = (1 - v) * ((1 - u) * A[fi] + u * B_[fi]) + v * ((1 - u) * D[fi] + u * C_[fi])
nn = np.cross(C_[fi] - A[fi], D[fi] - B_[fi])
nn /= np.linalg.norm(nn, axis=1, keepdims=True)
nn *= np.sign((nn * (p0 - hc)).sum(1, keepdims=True))
hi = np.clip((p0[:, 2] - hc[2] + .02) / .09, 0, 1)[:, None]
ln = (.0025 + .013 * hi ** 1.6) * rng.uniform(.75, 1.15, (NS, 1))
comb = np.stack([np.sign(p0[:, 0]) * .25 * (1 - hi[:, 0]), -.35 - .6 * hi[:, 0], -.9 + .5 * hi[:, 0]], 1)
comb -= nn * (comb * nn).sum(1, keepdims=True)
comb /= np.linalg.norm(comb, axis=1, keepdims=True) + 1e-6
jit = rng.normal(0, .22, (NS, 3))
pts = np.stack([p0 - nn * .001, p0 + (nn * .38 + (comb + jit) * .35) * ln * .5, p0 + (nn * .34 + (comb + jit) * .95) * ln, p0 + (nn * .22 + (comb + jit) * 1.5) * ln * 1.15], 1)
pts = (np.concatenate([pts, np.ones((NS, 4, 1))], 2) @ head.T)[..., :3]
hc_ = bpy.data.hair_curves.new("OFF_hair")
hc_.add_curves([4] * NS)
hc_.points.foreach_set("position", pts.astype(np.float32).ravel())
ra = hc_.attributes.new("radius", "FLOAT", "POINT") if "radius" not in hc_.attributes else hc_.attributes["radius"]
ra.data.foreach_set("value", np.tile(np.array([4.5e-5, 4.5e-5, 4e-5, 1.5e-5], np.float32), NS))
hm = bpy.data.materials.new("off_hair")
hm.use_nodes = True
nt = hm.node_tree
bs = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
bs.parametrization = "MELANIN"
bs.inputs["Melanin"].default_value, bs.inputs["Melanin Redness"].default_value = .97, .15
bs.inputs["Roughness"].default_value, bs.inputs["Random Color"].default_value = .35, .5
nt.links.new(bs.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
hc_.materials.append(hm)
trs, _, _ = mat("off_trousers", .9, color=(.035, .040, .028))
lg = [f for f in tf if z[f].mean() < 1.02]
li = np.array(sorted({i for f in lg for i in f}))
lm = {i: k for k, i in enumerate(li)}
leg = mesh("OFF_legs", P[li], [[lm[i] for i in f] for f in lg])
leg.data.materials.append(trs)
ds = leg.modifiers.new("d", "DISPLACE")
ds.strength, ds.mid_level = .010, 0
hair = add(bpy.data.objects.new("OFF_hair", hc_))

# ---------------------------------------------------------------- collar, shirt collar, shoulder boards fitted on the simulated cloth
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
te = tun.evaluated_get(dg)
bvh = BVHTree.FromObject(tun, dg)
nb = h.joint("neck01")


def ring(rz, rx, ry, tilt, n=72, cy=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([nb[0] + rx * np.cos(a), nb[1] + cy + ry * np.sin(a), nb[2] + rz - tilt * np.sin(a)], 1)


def bands(name, rings, m, thick=.0022):
    n = len(rings[0])
    V = np.concatenate(rings)
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    o = mesh(name, V, F)
    o.data.materials.append(m)
    s = o.modifiers.new("so", "SOLIDIFY")
    s.thickness = thick
    q = o.modifiers.new("s", "SUBSURF")
    q.levels = q.render_levels = 2
    return o


shirt, _, _ = mat("off_shirt", .85, color=(.36, .37, .27))
bands("OFF_shirt", [ring(-.020, .070, .073, .018), ring(.024, .062, .068, .018), ring(.0275, .0628, .0688, .018), ring(.006, .069, .075, .018)], shirt)
bands("OFF_collar", [ring(-.045, .094, .092, .020), ring(-.010, .072, .076, .020), ring(.012, .0665, .0725, .019), ring(.0155, .069, .075, .019), ring(-.004, .080, .086, .020), ring(-.034, .1010, .1015, .022)], wool, .003)

from nfq3d.board import board_image  # noqa: E402
field, nt, b = mat("off_board", .72)
ti = nt.nodes.new("ShaderNodeTexImage")
ti.image = board_image(bpy)
nt.links.new(ti.outputs["Color"], b.inputs["Base Color"])
gold, _, _ = mat("off_gold", .32, 1.0, (.78, .56, .22))
for side in (-1, 1):
    a0 = np.array([side * .078, nb[1] + .004]), h.joint("upperarm01." + ("R" if side > 0 else "L"))
    a0, a1 = a0[0], np.array([a0[1][0] + side * .010, a0[1][1] + .006])
    NU, NW = 28, 10
    w = .049
    dirn = (a1 - a0) / np.linalg.norm(a1 - a0)
    perp = np.array([-dirn[1], dirn[0]])
    V, UVs = [], []
    zs = np.empty((NU + 1, NW + 1))
    for i in range(NU + 1):
        for j in range(NW + 1):
            q = a0 + (a1 - a0) * i / NU + perp * (j / NW - .5) * w
            hit = bvh.ray_cast(Vector((q[0], q[1], nb[2] + .3)), Vector((0, 0, -1)))
            zs[i, j] = hit[0].z if hit[0] else np.nan
    zl = np.nanmax(zs, 1)
    cf = np.polyfit(np.arange(NU + 1), zl, 2)                         # a stiff board: smooth along, almost flat across
    zf = np.polyval(cf, np.arange(NU + 1)) + max(0, np.nanmax(zl - np.polyval(cf, np.arange(NU + 1)))) * .6 + .0025
    for i in range(NU + 1):
        for j in range(NW + 1):
            taper = 1 if i < NU - 3 or True else 1
            q = a0 + (a1 - a0) * i / NU + perp * (j / NW - .5) * w * taper
            V.append((q[0], q[1], zf[i] - .0022 * (2 * j / NW - 1) ** 2))
            UVs.append((i / NU, j / NW))
    F = [(i * (NW + 1) + j, (i + 1) * (NW + 1) + j, (i + 1) * (NW + 1) + j + 1, i * (NW + 1) + j + 1) for i in range(NU) for j in range(NW)]
    if side < 0:
        F = [f[::-1] for f in F]
    o = mesh(f"OFF_board{side}", V, F, [UVs[i] for f in F for i in f])
    o.data.materials.append(field)
    s = o.modifiers.new("so", "SOLIDIFY")
    s.thickness, s.offset = .004, 1
    bv = o.modifiers.new("b", "BEVEL")
    bv.width, bv.segments = .001, 2
    Va = np.array(V).reshape(NU + 1, NW + 1, 3)

    def on_board(u_, v_):
        i, j = u_ * NU, v_ * NW
        i0, j0 = min(int(i), NU - 1), min(int(j), NW - 1)
        q = Va[i0, j0] + (Va[i0 + 1, j0] - Va[i0, j0]) * (i - i0) + (Va[i0, j0 + 1] - Va[i0, j0]) * (j - j0)
        ex = Va[i0 + 1, j0] - Va[i0, j0]
        ex /= np.linalg.norm(ex)
        ey = Va[i0, j0 + 1] - Va[i0, j0]
        ey /= np.linalg.norm(ey)
        ez = np.cross(ex, ey)
        ez *= np.sign(ez[2])
        return q + ez * .0042, ex, ey, ez
    for v_ in (.30, .70):                                            # two stars side by side on the stripes
        q, ex, ey, ez = on_board(.80, v_)
        R = .0085
        sv = [q + ez * .0014]
        for k in range(10):
            t_ = math.pi * k / 5
            rr = R if k % 2 == 0 else R * .42
            sv.append(q + (ex * math.cos(t_) + ey * math.sin(t_)) * rr)
        o2 = mesh("OFF_star", sv, [(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)], smooth=False)
        o2.data.materials.append(gold)
    q, ex, ey, ez = on_board(.09, .5)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0065, segments=24, ring_count=12, location=q.tolist())
    o3 = bpy.context.object
    o3.name, o3.scale = "OFF_button", (1, 1, .45)
    o3.data.materials.append(gold)
    o3.data.shade_smooth()

bpy.ops.wm.save_as_mainfile(filepath=str(CACHE / "officer.blend"), compress=True)
print("saved", flush=True)
if "--test" in sys.argv:
    sc.world = bpy.data.worlds.new("w")
    cam = add(bpy.data.objects.new("cam", bpy.data.cameras.new("cam")))
    sc.camera = cam
    for i, (e_, s_, p_, c_) in enumerate(((60, 1.2, (-1.4, 1.6, 2.2), (1, .1, .06)), (22, .8, (1.6, -1.6, 2.4), (.6, .8, 1)))):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size, l.color = e_ * 2.5, s_, c_ if "--red" in sys.argv else (1, 1, 1)
        o = add(bpy.data.objects.new("l", l))
        o.location = p_
        o.rotation_euler = (Vector((0, 0, 1.3)) - Vector(p_)).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 24, True
    sc.render.resolution_x, sc.render.resolution_y = 700, 900
    for k, (p_, at_, ln_) in enumerate((((.35, -1.5, 1.75), (0, 0, 1.38), 50), ((.45, -.55, 1.72), (.10, .02, 1.46), 60))):
        cam.location, cam.data.lens = p_, ln_
        cam.rotation_euler = (Vector(at_) - Vector(p_)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = sys.argv[sys.argv.index("--test") + 1] + f"{k}.png"
        bpy.ops.render.render(write_still=True)
