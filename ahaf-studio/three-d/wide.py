"""16:9 plate from a three-d/scenes module, no voice timeline needed (look tests and long-film shots).

Normally called by tools/shot.py, which passes the shot's frame count and events. Frames resume, and are thrown away when
the scene, the 3D library or the settings change (key file).
"""
import argparse
import hashlib
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--pct", type=int, default=67)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--events", default="{}", help="JSON: event name -> frame")
    ap.add_argument("--still")
    ap.add_argument("--out", default="wide.mp4")
    a = ap.parse_args()
    import bpy
    from nfq3d import core
    sc = core.reset()
    core.render_setup(sc, "final", a.frames)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, a.pct, a.fps
    sc.cycles.samples = a.samples
    importlib.import_module(f"scenes.{a.module}").build(sc, {"frames": a.frames, "fps": a.fps, "events": json.loads(a.events)})
    out = Path(a.out).resolve()
    fdir = out.parent / f"{out.stem}_frames"
    fdir.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(json.dumps([a.frames, a.fps, a.pct, a.samples, a.events]).encode())
    for p in sorted((HERE / "nfq3d").rglob("*.py")) + [HERE / "scenes" / f"{a.module}.py", Path(__file__)]:
        h.update(p.read_bytes())
    kf = fdir / "key"
    if not a.still and (not kf.exists() or kf.read_text() != h.hexdigest()):
        for p in fdir.glob("f*.png"):
            p.unlink()
        kf.write_text(h.hexdigest())
    todo = [int(x) for x in a.still.split(",")] if a.still else range(a.frames)
    t0, n = time.time(), 0
    for f in todo:
        dst = fdir / (f"still_{f:04d}.png" if a.still else f"f{f:04d}.png")
        if dst.exists() and not a.still:
            continue
        sc.frame_set(f)
        r.filepath = str(dst)
        bpy.ops.render.render(write_still=True)
        n += 1
    print(f"{n} frames, {(time.time() - t0) / max(1, n):.1f} s/frame", flush=True)
    if not a.still:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", str(fdir / "f%04d.png"), "-vf",
                        "scale=1920:1080:out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p", "-c:v", "libx264",
                        "-preset", "slow", "-crf", "12", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-color_range", "tv", str(out)], check=True)
        print("plate:", out)


if __name__ == "__main__":
    main()
