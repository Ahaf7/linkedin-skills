"""Scene reset, render presets, sun and sky, dust haze, per-frame keying helpers."""
import math

import bpy
from mathutils import Euler, Vector

FPS = 30
# Measured on this container (4 CPU cores, no GPU): Cycles CPU is the engine; Eevee needs a GPU or crawls on llvmpipe.
PRESETS = {
    "still": dict(pct=50, samples=16, threshold=0.04),
    "preview": dict(pct=50, samples=12, threshold=0.05),
    "final": dict(pct=100, samples=16, threshold=0.03),  # 16 vs 28 spp: same after OIDN, 27 vs 47 s/frame
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def render_setup(sc, quality="final", frames=1, exposure=0.0):
    q = PRESETS[quality]
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, q["pct"]
    r.fps = FPS
    sc.frame_start, sc.frame_end = 0, frames - 1
    c = sc.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = q["samples"], True, q["threshold"]
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 2, 2
    c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 2, 0, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy = 1.0
    r.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = exposure
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15


def ease(t):
    """Smootherstep: zero velocity and acceleration at both ends (camera and object moves)."""
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6 - 15) + 10)


def track(keys, f, fn=ease):
    """Piecewise eased interpolation of numbers or tuples between (frame, value) keys."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            t = fn((f - f0) / max(1e-6, f1 - f0))
            if isinstance(v0, (tuple, list)):
                return tuple(a + (b - a) * t for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * t
    return keys[-1][1]


def key_every_frame(obj, frames, fn):
    """fn(frame) -> dict of attribute values (location, rotation_euler, ...); keyed on every frame, linear."""
    for f in range(frames):
        for attr, val in fn(f).items():
            setattr(obj, attr, val)
            obj.keyframe_insert(data_path=attr, frame=f)
    if obj.animation_data and obj.animation_data.action:
        for fc in _fcurves(obj.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _fcurves(action):
    if hasattr(action, "fcurves"):
        return action.fcurves
    out = []  # Blender 5: layered actions
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def sun_dir(azimuth_deg, elevation_deg):
    """Unit vector toward the sun; azimuth from north (+Y) clockwise toward east (+X)."""
    a, e = math.radians(azimuth_deg), math.radians(elevation_deg)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def sun_and_sky(sc, azimuth, elevation, strength=3.6, color=(1.0, 0.86, 0.68), angle=2.5, aerosol=4.0, sky_strength=0.9,
                haze=None):
    d = sun_dir(azimuth, elevation)
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy, ld.color, ld.angle = strength, color, math.radians(angle)
    sun = bpy.data.objects.new("sun", ld)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    w = bpy.data.worlds.new("world")
    sc.world = w
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(elevation)
    sky.sun_rotation = math.radians(90 - azimuth)
    sky.aerosol_density = aerosol
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = sky_strength
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    if haze is not None:  # what the camera sees past the terrain is the dust itself (lighting still comes from the sky)
        col, k = haze
        hz = nt.nodes.new("ShaderNodeBackground")
        hz.inputs["Color"].default_value, hz.inputs["Strength"].default_value = (*col, 1.0), k
        lp = nt.nodes.new("ShaderNodeLightPath")
        seen = nt.nodes.new("ShaderNodeMath")  # camera and mirror rays see the dust, not the clear sky
        seen.operation, seen.use_clamp = "ADD", True
        nt.links.new(lp.outputs["Is Camera Ray"], seen.inputs[0])
        nt.links.new(lp.outputs["Is Glossy Ray"], seen.inputs[1])
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(seen.outputs[0], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(hz.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    return sun


def camera(sc, lens=26.0):
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit, cd.sensor_height, cd.lens = "VERTICAL", 24.0, lens
    cd.clip_start, cd.clip_end = 1.0, 12000.0
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def orbit(target, az_deg, el_deg, dist):
    """Camera keyed around a target: azimuth of the camera seen from the target (from north, clockwise), elevation
    above the horizon, distance. Returns location and rotation looking at the target, horizon level."""
    a, e = math.radians(az_deg), math.radians(el_deg)
    t = Vector(target)
    pos = t + dist * Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    return aim(pos, 90.0 - el_deg, -(az_deg + 180.0))


def aim(pos, pitch_deg, yaw_deg=0.0, roll_deg=0.0):
    """Camera rotation: pitch 0 looks straight down with north (+Y) at the frame top; 90 looks north, level."""
    return {"location": Vector(pos), "rotation_euler": Euler((math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg)))}


def link(sc, ob, parent=None):
    sc.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def empty(sc, name, parent=None):
    e = bpy.data.objects.new(name, None)
    return link(sc, e, parent)
