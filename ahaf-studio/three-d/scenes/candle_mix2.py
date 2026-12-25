"""candle_desk for three-d/bake.py, founder's pick: the Three.js wood under Blender's own light, flame and shadows.

The grain is the same seeded noise as engine/src/film/CandleThree.tsx (`grain`, `pores`), so it is the same board.
The candle is baked at both ends of its sway; blending the two moves the shadows with the flame.
"""
import numpy as np

from scenes import candle_desk

SWAY = 0.004  # metres, a little over the largest light shift in candle_desk
BAKE = {"objects": ["cover_low", "pages", "cover_top", "spine", "holder", "candle", "wick"], "hide": ["flame"],
        "groups": {"left": {"lights": ["candle_light"], "shift": {"candle_light": (-SWAY, 0, 0)}},
                   "right": {"lights": ["candle_light"], "shift": {"candle_light": (SWAY, 0, 0)}},
                   "moon": {"lights": ["moon"], "samples": 20}}, "emitter_group": ("left", "right")}


def _imul(a, b):
    return (a.astype(np.uint64) * np.uint64(b & 0xFFFFFFFF) & np.uint64(0xFFFFFFFF)).astype(np.uint32)


def _hash(x, y, s):
    u = lambda v: np.asarray(v).astype(np.int64).astype(np.uint32)  # noqa: E731
    h = _imul(u(x), 374761393) ^ _imul(u(y), 668265263) ^ _imul(u(np.full(1, s)), 1274126177)
    h = _imul(h ^ (h >> np.uint32(13)), 1274126177)  # Math.imul on int32: h >>> 13 is a logical shift, as here
    return (h ^ (h >> np.uint32(16))).astype(np.float64) / 4294967295


def _vnoise(x, y, s):
    i, j = np.floor(x), np.floor(y)
    a, b = x - i, y - j
    u, v = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    p, q = _hash(i, j, s), _hash(i, j + 1, s)
    p, q = p + (_hash(i + 1, j, s) - p) * u, q + (_hash(i + 1, j + 1, s) - q) * u
    return p + (q - p) * v


def _fbm(x, y, s, octaves):
    v, a, n = 0, 0.5, 0
    for k in range(octaves):
        v, n = v + a * _vnoise(x, y, s + k), n + a
        x, y, a = x * 2.03, y * 2.03, a * 0.5
    return v / n


def _image(bpy, name, rgb, linear):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, float_buffer=True, is_data=not linear)
    im.colorspace_settings.name = "Linear Rec.709" if linear else "Non-Color"
    im.pixels.foreach_set(np.dstack([rgb, np.ones((h, w))]).astype(np.float32).ravel())
    im.update()
    return im


def build(sc, ctx):
    import bpy
    candle_desk.build(sc, ctx)
    W, H = 4096, 2048
    u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    X, Y = u * 2.6, v * 1.3
    wob = 0.012 * _fbm(X * 2.2, Y * 3, 5, 3)
    grain = 0.62 * _fbm(X * 3.2, (Y + wob) * 95, 1, 3) + 0.38 * _fbm(X * 5, (Y + wob) * 16, 9, 3)
    pores = 0.55 * grain + 0.45 * _vnoise(u * 90, v * 700, 21)
    t = np.clip((grain - 0.3) / 0.4, 0, 1)
    tone = 0.45 + 0.55 * t * t * (3 - 2 * t)
    m = bpy.data.materials["wood"]
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in nt.nodes if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL")]:
        nt.nodes.remove(n)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = (0.5, 0.5, 0), (1 / 2.6, 1 / 1.3, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    tex = {}
    for name, px, lin in (("map", tone[..., None] * np.array([0.16, 0.075, 0.032]), True),
                          ("rough", np.repeat((0.74 + 0.22 * (1 - grain))[..., None], 3, 2), False),
                          ("pores", np.repeat(pores[..., None], 3, 2), False)):
        tex[name] = nt.nodes.new("ShaderNodeTexImage")
        tex[name].image, tex[name].interpolation = _image(bpy, f"wood_{name}", px, lin), "Cubic"
        nt.links.new(mp.outputs["Vector"], tex[name].inputs["Vector"])
    nt.links.new(tex["map"].outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex["rough"].outputs["Color"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.6, 0.0012
    nt.links.new(tex["pores"].outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
