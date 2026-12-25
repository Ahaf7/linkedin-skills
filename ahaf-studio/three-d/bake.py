"""Blender light, live camera: render a scene's light once and hand it to Three.js with the exact geometry.

    python three-d/bake.py <scene> <out_dir> [--width 2400] [--samples 48]

The scene module lists BAKE = {"objects": [names in front], "hide": [things Three.js draws live], "groups": {name: [lights]}}.
A group may also be {"lights": [...], "shift": {light: (dx, dy, dz)}, "samples": n}: bake a lamp at two ends of its sway and blend
them to move its shadows. `grade.bin` is Blender's own view transform as a 3D table, so the colours match a Blender render.
Per light group two linear stills (RGBA half floats) are made from one projector camera: `bg_*` (room, front objects hidden from the camera but
still casting shadows) and `ob_*` (front objects alone). Three.js projects them on the same meshes, so the camera can move and
each light can change with no new Blender frame. Limits: shadows are fixed, and the camera must stay near the projector.
"""
import argparse
import hashlib
import importlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=2400)
    ap.add_argument("--samples", type=int, default=48)
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(f"{a.width},{a.samples}".encode())
    for p in sorted((HERE / "nfq3d").rglob("*.py")) + sorted((HERE / "scenes").glob("candle_*.py")) + [Path(__file__)]:
        h.update(p.read_bytes())
    key = out / "bake.key"
    if key.exists() and key.read_text() == h.hexdigest():
        return print("bake: cached")
    import bpy
    import numpy as np
    from mathutils import Vector
    from nfq3d import core
    t0 = time.time()
    sc = core.reset()
    core.render_setup(sc, "final", 1)
    mod = importlib.import_module(f"scenes.{a.module}")
    mod.build(sc, {"frames": 1, "fps": 24, "events": {"ignite": -90, "settled": -60}})
    B = mod.BAKE
    sc.frame_set(0)
    cam = sc.camera
    cam.data.dof.use_dof = False  # focus belongs to the moving camera, not to the baked light
    cam.data.lens *= 0.92  # a little wider than the shot, so its edges never leave the picture
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, round(a.width * 9 / 16), 100
    r.film_transparent = True
    r.image_settings.file_format, r.image_settings.color_depth, r.image_settings.exr_codec = "OPEN_EXR", "32", "ZIP"
    sc.cycles.samples, sc.cycles.adaptive_threshold = a.samples, 0.02
    front, hide = set(B["objects"]), set(B["hide"])
    meshes = [o for o in sc.objects if o.type == "MESH" and o.name not in hide]
    for n in hide:
        sc.objects[n].visible_camera = False
    lights = {o.name: o for o in sc.objects if o.type == "LIGHT"}
    # geometry, world space, modifiers applied
    dg, geo = bpy.context.evaluated_depsgraph_get(), {"bg": [], "ob": []}
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        v = [e.matrix_world @ x.co for x in me.vertices]
        geo["ob" if o.name in front else "bg"] += [round(c, 6) for t in me.loop_triangles for i in t.vertices for c in v[i]]
        e.to_mesh_clear()
    tmp = out / "tmp.exr"
    for o in lights.values():  # still lamps: a keyed value would come back at render time and undo a shift
        o.animation_data_clear()
    home = {n: o.location.copy() for n, o in lights.items()}
    emit = B["emitter_group"] if isinstance(B["emitter_group"], tuple) else (B["emitter_group"],)
    for g, spec in B["groups"].items():
        spec = spec if isinstance(spec, dict) else {"lights": spec}
        names, sc.cycles.samples = spec["lights"], min(a.samples, spec.get("samples", a.samples))
        for n, o in lights.items():
            o.hide_render = n not in names
            o.location = home[n] + Vector(spec.get("shift", {}).get(n, (0, 0, 0)))
        for n in hide:
            sc.objects[n].hide_render = g not in emit
        for layer in ("bg", "ob"):
            for o in meshes:
                o.visible_camera = (o.name in front) == (layer == "ob")
            r.filepath = str(tmp)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(tmp))
            w, hh = im.size
            px = np.empty(w * hh * 4, np.float32)
            im.pixels.foreach_get(px)
            bpy.data.images.remove(im)
            px = px.reshape(hh, w, 4)
            al = px[..., 3:4]
            rgb, m = np.where(al > 0.02, px[..., :3] / np.maximum(al, 0.02), 0), (al[..., 0] > 0.02).astype(np.float32)
            for _ in range(10):  # grow colours past each edge, so a silhouette never samples empty pixels
                s, c = np.zeros_like(rgb), np.zeros_like(m)
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    mm = np.roll(m, (dy, dx), (0, 1))
                    s += np.roll(rgb, (dy, dx), (0, 1)) * mm[..., None]
                    c += mm
                new = (m == 0) & (c > 0)
                rgb[new], m[new] = (s / np.maximum(c, 1)[..., None])[new], 1
            # raw half floats, bottom row first: Blender's own image saver would re-encode the linear values for a screen
            np.dstack([rgb, np.ones_like(m)]).astype(np.float16).tofile(out / f"{layer}_{g}.bin")
            print(layer, g, f"{time.time() - t0:.0f} s", flush=True)
    tmp.unlink()
    # the view transform as a table: log2 input from 2^-14 to 2^6 on each axis, display values out
    N = 48
    ax = 2.0 ** np.linspace(-14, 6, N)
    lut = np.ones((N, N * N, 4), np.float32)  # row = g, column = b * N + r
    lut[..., 0], lut[..., 1], lut[..., 2] = np.tile(ax, N)[None], ax[:, None], np.repeat(ax, N)[None]
    im = bpy.data.images.new("lut", N * N, N, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    im.pixels.foreach_set(lut.ravel())
    im.update()
    r.film_transparent = False
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGB", "16"
    im.save_render(str(out / "lut.png"), scene=sc)
    im = bpy.data.images.load(str(out / "lut.png"))
    im.colorspace_settings.name = "Non-Color"
    px = np.empty(N * N * N * 4, np.float32)
    im.pixels.foreach_get(px)
    px.reshape(N, N, N, 4).transpose(1, 0, 2, 3).astype(np.float16).tofile(out / "grade.bin")  # [b][g][r]
    (out / "lut.png").unlink()
    fov = math.degrees(2 * math.atan(12 / cam.data.lens))
    (out / "geo.json").write_text(json.dumps({**geo, "size": [r.resolution_x, r.resolution_y], "fov": fov, "matrix": [x for col in zip(*cam.matrix_world) for x in col]}))
    key.write_text(h.hexdigest())
    print(f"bake: {time.time() - t0:.0f} s, {len(geo['bg']) // 9 + len(geo['ob']) // 9} triangles")


if __name__ == "__main__":
    main()
