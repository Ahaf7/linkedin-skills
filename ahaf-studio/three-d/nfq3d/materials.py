"""Physically based procedural materials (no downloaded textures) and the NFQ dust/aerial haze.

Every material ends in the shared haze group, so one set of values (colour, density) gives the whole frame its
atmosphere: cheap aerial perspective instead of volumetrics, which cost too much on a CPU.
"""
import bpy

HAZE = "NFQ_Haze"


def _mat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


def _sock(node, name, kind=None, out=False):
    socks = node.outputs if out else node.inputs
    for s in socks:
        if s.name == name and (kind is None or s.type == kind) and s.enabled:
            return s
    for s in socks:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(f"{node.bl_idname}: no socket {name} {kind}")


def mix_rgb(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    _set(nt, _sock(n, "Factor", "VALUE"), fac)
    _set(nt, _sock(n, "A", "RGBA"), a)
    _set(nt, _sock(n, "B", "RGBA"), b)
    return _sock(n, "Result", "RGBA", out=True)


def _set(nt, sock, v):
    if hasattr(v, "is_output") or (hasattr(v, "node") and hasattr(v, "links")):
        nt.links.new(v, sock)
    elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
        sock.default_value = (*v, 1.0)
    else:
        sock.default_value = v


def math_node(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    _set(nt, n.inputs[0], a)
    if b is not None:
        _set(nt, n.inputs[1], b)
    return n.outputs[0]


def maprange(nt, v, a, b, c=0.0, d=1.0, smooth=True):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHERSTEP" if smooth else "LINEAR"
    _set(nt, n.inputs["Value"], v)
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, b
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = c, d
    return n.outputs["Result"]


def noise(nt, vec, scale, detail=4.0, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise")
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    return n.outputs["Fac"]


def coords(nt, kind="Object"):
    return nt.nodes.new("ShaderNodeTexCoord").outputs[kind]


def xyz(nt, vec):
    n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, n.inputs[0])
    return n.outputs


def bump(nt, height, strength=0.3, distance=0.1):
    n = nt.nodes.new("ShaderNodeBump")
    n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
    nt.links.new(height, n.inputs["Height"])
    return n.outputs["Normal"]


def principled(nt, color, rough=0.6, metal=0.0, normal=None, spec=0.5):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set(nt, p.inputs["Base Color"], color)
    _set(nt, p.inputs["Roughness"], rough)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    if normal is not None:
        nt.links.new(normal, p.inputs["Normal"])
    return p.outputs[0]


def hazed(nt, shader):
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = haze_group()
    nt.links.new(shader, g.inputs[0])
    return g.outputs[0]


def finish(m, nt, shader, haze=True):
    """Route the surface through the shared haze (unless already applied) and into the output."""
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(hazed(nt, shader) if haze else shader, o.inputs["Surface"])
    return m


def haze_group(color=(0.62, 0.46, 0.28), strength=0.55, density=0.0006, cap=0.88):
    """Aerial/dust haze: mix toward a lit dust colour by camera distance, 1 - exp(-d * density), capped."""
    ng = bpy.data.node_groups.get(HAZE)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(HAZE, "ShaderNodeTree")
    ng.interface.new_socket(name="Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    gi, go = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    cam = ng.nodes.new("ShaderNodeCameraData")
    dens = ng.nodes.new("ShaderNodeValue")
    dens.name = dens.label = "density"
    dens.outputs[0].default_value = density
    k = math_node(ng, "MULTIPLY", cam.outputs["View Distance"], dens.outputs[0])
    e = math_node(ng, "EXPONENT", math_node(ng, "MULTIPLY", k, -1.0))
    fog = math_node(ng, "MULTIPLY", math_node(ng, "SUBTRACT", 1.0, e), cap, clamp=True)
    em = ng.nodes.new("ShaderNodeEmission")
    em.name = "haze_emission"
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    mix = ng.nodes.new("ShaderNodeMixShader")
    ng.links.new(fog, mix.inputs[0])
    ng.links.new(gi.outputs[0], mix.inputs[1])
    ng.links.new(em.outputs[0], mix.inputs[2])
    ng.links.new(mix.outputs[0], go.inputs[0])
    return ng


def set_haze(density=None, color=None, strength=None, frame=None):
    """Change (and optionally keyframe) the shared haze: thicken it as a storm rises."""
    ng = haze_group()
    if density is not None:
        v = ng.nodes["density"].outputs[0]
        v.default_value = density
        if frame is not None:
            v.keyframe_insert("default_value", frame=frame)
    em = ng.nodes["haze_emission"]
    if color is not None:
        em.inputs["Color"].default_value = (*color, 1.0)
        if frame is not None:
            em.inputs["Color"].keyframe_insert("default_value", frame=frame)
    if strength is not None:
        em.inputs["Strength"].default_value = strength
        if frame is not None:
            em.inputs["Strength"].keyframe_insert("default_value", frame=frame)


# ------------------------------------------------------------------ library materials
SAND_TONE = (0.64, 0.57, 0.48)  # per-channel albedo scale: darker and warmer, closer to the 2D map sand


def sand(name="sand", wet_below=1.8):
    """Desert sand with large tonal patches, dune ripples and a darker wet band near the water line (object z)."""
    m, nt = _mat(name)
    co = coords(nt)
    z = xyz(nt, co)[2]
    patches = noise(nt, co, 0.004, 3.0)
    fine = noise(nt, co, 0.09, 6.0)
    # founder (2026-12-18): the 3D sand read pale next to the 2D map; one step darker and warmer (SAND_TONE)
    t = lambda c: tuple(v * k for v, k in zip(c, SAND_TONE))
    base = mix_rgb(nt, patches, t((0.40, 0.27, 0.15)), t((0.58, 0.42, 0.25)))
    base = mix_rgb(nt, maprange(nt, fine, 0.35, 0.75, 0.0, 0.3), base, t((0.66, 0.52, 0.34)))
    mid = noise(nt, co, 0.012, 3.0)  # tens-of-metres tone changes, readable from the air
    base = mix_rgb(nt, maprange(nt, mid, 0.4, 0.65, 0.0, 0.45), base, t((0.34, 0.22, 0.12)))
    streak = noise(nt, co, 0.0012, 2.0)  # long wind-laid bands of darker sand
    base = mix_rgb(nt, maprange(nt, streak, 0.45, 0.7, 0.0, 0.35), base, t((0.30, 0.20, 0.11)))
    wet = maprange(nt, z, wet_below, 0.2, 0.0, 1.0)  # 1 at the water line, 0 above wet_below
    col = mix_rgb(nt, wet, base, (0.20, 0.14, 0.08))
    rip = nt.nodes.new("ShaderNodeTexWave")
    rip.wave_type, rip.bands_direction = "BANDS", "Y"
    rip.inputs["Scale"].default_value, rip.inputs["Distortion"].default_value = 0.06, 6.0
    nt.links.new(co, rip.inputs["Vector"])
    h = math_node(nt, "ADD", math_node(nt, "MULTIPLY", rip.outputs["Fac"], 0.4), fine)
    rough = maprange(nt, wet, 0.0, 1.0, 0.95, 0.55, smooth=False)
    return finish(m, nt, principled(nt, col, rough, normal=bump(nt, h, 0.25, 0.6), spec=0.3))


def water(name="water", color=(0.030, 0.105, 0.100), chop=1.0):
    """Murky canal water: dark blue-green, glossy, wind chop from two noise scales."""
    m, nt = _mat(name)
    co = coords(nt)
    swell = noise(nt, co, 0.012, 3.0)
    chopn = noise(nt, co, 0.11, 6.0, 0.6)
    h = math_node(nt, "ADD", math_node(nt, "MULTIPLY", swell, 1.6), chopn)
    return finish(m, nt, principled(nt, color, 0.07, normal=bump(nt, h, 0.18 * chop, 0.8), spec=0.55))


def paint(name, color, rough=0.45, grime=0.25, below=None, below_z=0.2):
    """Ship paint with soft grime; optional antifouling colour below an object-space z (the water line)."""
    m, nt = _mat(name)
    co = coords(nt)
    g = noise(nt, co, 0.05, 5.0)
    col = mix_rgb(nt, maprange(nt, g, 0.45, 0.8, 0.0, grime), color, (0.08, 0.07, 0.06))
    if below is not None:
        z = xyz(nt, co)[2]
        col = mix_rgb(nt, maprange(nt, z, below_z + 0.15, below_z - 0.15, 0.0, 1.0, smooth=False), col, below)
    return finish(m, nt, principled(nt, col, rough, normal=bump(nt, g, 0.05, 0.2)))


def glass(name="glass"):
    m, nt = _mat(name)
    return finish(m, nt, principled(nt, (0.015, 0.025, 0.03), 0.08, spec=0.8))


def mute(c, keep=0.62, dark=0.70):
    """Pull a colour toward its own grey (keep = share of chroma kept) and a little darker: the NFQ world is
    muted, so carrier colours never read as toys (founder 2026-12-18: «ألوان الحاويات زاهية شوي»)."""
    y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return tuple((y + (v - y) * keep) * dark for v in c)


CONTAINER_COLOURS = [mute(c) for c in [  # mixed carrier colours, no logos (founder's trademark rule)
    (0.42, 0.06, 0.04), (0.10, 0.16, 0.34), (0.60, 0.60, 0.58), (0.05, 0.22, 0.12), (0.72, 0.30, 0.06),
    (0.30, 0.16, 0.08), (0.80, 0.78, 0.72), (0.04, 0.30, 0.38), (0.55, 0.09, 0.05), (0.20, 0.20, 0.22),
    (0.06, 0.18, 0.10), (0.62, 0.48, 0.22),
]]


def container(name="container"):
    """Corrugated steel box; colour per instance from the palette (Object Info Random), light dirt."""
    m, nt = _mat(name)
    info = nt.nodes.new("ShaderNodeObjectInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    n = len(CONTAINER_COLOURS)
    for i, c in enumerate(CONTAINER_COLOURS):
        e = els[i] if i < len(els) else els.new(i / n)
        e.position, e.color = i / n, (*c, 1.0)
    nt.links.new(info.outputs["Random"], ramp.inputs["Fac"])
    co = coords(nt)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "Y"  # ribs across the long sides
    wave.inputs["Scale"].default_value = 14.0
    nt.links.new(co, wave.inputs["Vector"])
    dirt = noise(nt, co, 0.6, 4.0)
    col = mix_rgb(nt, maprange(nt, dirt, 0.5, 0.85, 0.0, 0.3), ramp.outputs["Color"], (0.12, 0.10, 0.08))
    return finish(m, nt, principled(nt, col, 0.55, normal=bump(nt, wave.outputs["Fac"], 0.25, 0.05)))


def foam(name="foam"):
    """White water for wakes, on a UV strip (v: 0 old water .. 1 fresh, u across): noise-masked streaks, soft edges,
    faded by the object's alpha (obj.color[3], keyframable). Haze goes on the white only, never on the clear part."""
    m, nt = _mat(name)
    co = coords(nt)
    uv = xyz(nt, coords(nt, "UV"))
    info = nt.nodes.new("ShaderNodeObjectInfo")
    st = nt.nodes.new("ShaderNodeVectorMath")  # stretch the noise along the strip: streaks, not puffs
    st.operation = "MULTIPLY"
    nt.links.new(co, st.inputs[0])
    st.inputs[1].default_value = (1.0, 0.22, 1.0)
    mask = maprange(nt, noise(nt, st.outputs[0], 0.05, 8.0, 0.7), 0.5, 0.68)
    edge = math_node(nt, "MULTIPLY", maprange(nt, uv[0], 0.0, 0.35), maprange(nt, uv[0], 1.0, 0.65))
    a = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", mask, edge), maprange(nt, uv[1], 0.0, 0.8))
    a = math_node(nt, "MULTIPLY", a, info.outputs["Alpha"], clamp=True)
    white = hazed(nt, principled(nt, (0.80, 0.80, 0.76), 0.6))
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a, mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(white, mix.inputs[2])
    return finish(m, nt, mix.outputs[0], haze=False)
