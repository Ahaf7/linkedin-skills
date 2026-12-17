"""Render a project's 3D plate with Blender (bpy, Cycles CPU) into the engine's public folder.

    PY3D=/home/user/nfq3d-venv/bin/python                      # bash three-d/setup.sh, once per container
    $PY3D three-d/render.py <slug> <scene> --still 0,120,240   # 50% stills: check look and framing first
    $PY3D three-d/render.py <slug> <scene> --quality preview   # 540x960 plate
    $PY3D three-d/render.py <slug> <scene>                     # 1080x1920 plate (resumes, cached by key)

The scene's project.json entry carries "plate3d": {"script": "<three-d/scenes module>"}; its length and cue frames come
from the voice timeline (build the voice first), so picture and narration stay in step. Output:
engine/public/projects/<slug>/plates/<scene>.mp4 (git-ignored) plus timing stats in projects/<slug>/.build/plates/.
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
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))


def ctx_for(slug, sid):
    P = json.loads((STUDIO / "projects" / slug / "project.json").read_text())
    s = next(x for x in P["scenes"] if x["id"] == sid)
    fps = P["format"]["fps"]
    tl = json.loads((STUDIO / "projects" / slug / "audio" / "timeline.json").read_text())
    m = next(x for x in tl["scenes"] if x["id"] == sid)
    lead, hold = float(s.get("lead", 0)), float(s.get("hold", 0))
    frames = round((lead + m["dur"] + hold) * fps)
    cues = [(round((q["start"] + lead) * fps), round((q["end"] + lead) * fps)) for q in m["cues"]]
    return s, {"frames": frames, "cues": cues, "fps": fps, "params": s["plate3d"].get("params", {})}


def key_of(script, ctx, quality):
    h = hashlib.sha1()
    for f in sorted((HERE / "nfq3d").rglob("*.py")) + [HERE / "scenes" / f"{script}.py"]:
        h.update(f.read_bytes())
    h.update(json.dumps([ctx, quality], sort_keys=True).encode())
    return h.hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("scene")
    ap.add_argument("--quality", default="final", choices=["preview", "final"])
    ap.add_argument("--still", help="comma-separated frames, rendered at 50% to .build/plates/stills")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

    import bpy  # noqa: E402  (Blender as a module; heavy import, after argument parsing)
    from nfq3d import core

    s, ctx = ctx_for(a.slug, a.scene)
    script = s["plate3d"]["script"]
    quality = "still" if a.still else a.quality
    t0 = time.time()
    sc = core.reset()
    core.render_setup(sc, quality, ctx["frames"])
    importlib.import_module(f"scenes.{script}").build(sc, ctx)
    build_s = time.time() - t0
    build_dir = STUDIO / "projects" / a.slug / ".build" / "plates"
    build_dir.mkdir(parents=True, exist_ok=True)

    if a.still:
        out = build_dir / "stills"
        out.mkdir(exist_ok=True)
        for f in [int(x) for x in a.still.split(",")]:
            sc.frame_set(f)
            sc.render.filepath = str(out / f"{a.scene}_{f:04d}.png")
            t = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"still {f}: {time.time() - t:.1f}s -> {sc.render.filepath}", flush=True)
        return

    key = key_of(script, ctx, quality)
    pub = STUDIO / "engine" / "public" / "projects" / a.slug / "plates"
    fdir = pub / f"{a.scene}_{quality}"
    fdir.mkdir(parents=True, exist_ok=True)
    kf = fdir / "key"
    if not kf.exists() or kf.read_text() != key:
        for p in fdir.glob("f*.png"):
            p.unlink()
        kf.write_text(key)
    times = []
    for f in range(ctx["frames"]):
        dst = fdir / f"f{f:04d}.png"
        if dst.exists():
            continue
        sc.frame_set(f)
        sc.render.filepath = str(dst)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times.append(time.time() - t)
        print(f"frame {f + 1}/{ctx['frames']}: {times[-1]:.1f}s", flush=True)
    mp4 = pub / (f"{a.scene}.mp4" if quality == "final" else f"{a.scene}_preview.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(ctx["fps"]), "-i", str(fdir / "f%04d.png"),
                    # sRGB PNG -> BT.709 limited range: convert with the 709 matrix the tags announce (not the 601 default)
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-colorspace", "bt709",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(mp4)], check=True)
    stats = {"scene": a.scene, "script": script, "quality": quality, "frames": ctx["frames"], "key": key,
             "build_s": round(build_s, 1), "rendered_now": len(times), "render_s": round(sum(times), 1),
             "per_frame_s": round(sum(times) / max(1, len(times)), 2),
             "objects": len(bpy.data.objects), "containers": int(bpy.data.objects["evergiven"].get("containers", 0))
             if "evergiven" in bpy.data.objects else None}
    if times:  # a re-encode of cached frames keeps the timings of the run that rendered them
        (build_dir / f"{a.scene}_{quality}.stats.json").write_text(json.dumps(stats, indent=1))
    print(f"plate: {mp4}  {stats}")


if __name__ == "__main__":
    main()
