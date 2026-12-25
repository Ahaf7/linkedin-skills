"""One 16:9 shot, one file, one command: Blender picture -> Remotion text -> sound -> mp4.

    PY=/home/user/ahaf-venv/bin/python
    $PY tools/shot.py <slug> --still 6,60,130   # Blender stills only: look, framing, contact, empty space for text
    $PY tools/shot.py <slug> --comp 20,60,110   # finished frames (plate + text) once the plate exists
    $PY tools/shot.py <slug>                    # everything -> projects/<slug>/out/<slug>.mp4, then the checks

projects/<slug>/shot.json holds the frame count and named "events". The Blender scene gets them as ctx["events"]; texts and
sounds name the same events, so moving an action moves its text and its sound with it.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

STUDIO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STUDIO / "tools"))
PY3D = "/home/user/nfq3d-venv/bin/python"
CHROME = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"
SR = 48000


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def remotion(cmd, comp, out, props, *extra):
    c = ["npx", "remotion", cmd, "src/index.ts", comp, out, f"--props={props}", "--gl=swangle", "--log=error", *extra]
    run(c + ([f"--browser-executable={CHROME}"] if Path(CHROME).exists() else []), cwd=STUDIO / "engine")


def sound(S, ev, dst):
    import sfx
    n = round(S["frames"] / S["fps"] * SR)
    buf = np.zeros((n, 2), np.float32)
    for s in S.get("sfx", []):
        at = round(ev(s["at"]) / S["fps"] * SR)
        made = sfx.make(s["name"], dur=(n - at) / SR + 2.5)  # loops come back shorter than asked
        x = np.asarray(made[0] if isinstance(made, tuple) else made, np.float32)
        x = np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x
        x = x[: n - at] / (np.sqrt(np.mean(x ** 2)) + 1e-9) * 10 ** (s["db"] / 20)
        top = 10 ** ((s["db"] + s.get("crest", 14)) / 20)  # crackles and clicks stay near their bed, never a jump
        x = np.tanh(x / top) * top
        k = min(len(x) // 2, round(s.get("fade", 0.05) * SR))
        ramp = np.linspace(0, 1, k, dtype=np.float32)[:, None]
        x[:k] *= ramp
        x[len(x) - k:] *= ramp[::-1]
        buf[at:at + len(x)] += x
    sf.write(dst, np.clip(buf, -0.89, 0.89), SR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--still")
    ap.add_argument("--comp")
    ap.add_argument("--sound-only", action="store_true", help="new sound under the finished picture")
    a = ap.parse_args()
    pdir = STUDIO / "projects" / a.slug
    S = json.loads((pdir / "shot.json").read_text())
    ev = lambda v: S["events"][v] if isinstance(v, str) else v  # noqa: E731
    build, out = pdir / ".build", pdir / "out"
    build.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    pub = STUDIO / "engine/public/projects" / a.slug / "plates"
    pub.mkdir(parents=True, exist_ok=True)
    raw, plate = build / "plate.mp4", pub / "shot.mp4"
    blender = [PY3D, STUDIO / "three-d/wide.py", S.get("scene", ""), "--frames", S["frames"], "--fps", S["fps"], "--pct", S.get("pct", 67),
               "--samples", S.get("samples", 14), "--events", json.dumps(S["events"]), "--out", raw]
    comp = S.get("composition", "Wide")  # any other composition draws its own picture (Three.js): no Blender plate
    if a.still:
        return run(blender + ["--still", a.still])
    props = build / "props.json"
    props.write_text(json.dumps({"plate": f"projects/{a.slug}/plates/shot.mp4", "fps": S["fps"], "frames": S["frames"],
                                 "events": S["events"],
                                 "texts": [{**t, "in": ev(t["in"]), "out": ev(t["out"])} for t in S["texts"]]}, ensure_ascii=False))
    if a.comp:
        for f in a.comp.split(","):
            remotion("still", comp, out / f"comp_{int(f):04d}.png", props, f"--frame={f}")
        return
    pic, wav, mp4 = build / "picture.mp4", build / "sound.wav", out / f"{a.slug}.mp4"
    if not a.sound_only:
        if comp == "Wide":
            run(blender)
            plate.write_bytes(raw.read_bytes())
        if S.get("bake"):  # Blender lights the room once, Three.js films it (three-d/bake.py, cached)
            run([PY3D, STUDIO / "three-d/bake.py", S["bake"], pub])
        remotion("render", comp, pic, props, "--codec=h264", "--crf=16", "--muted", "--color-space=bt709")
    sound(S, ev, wav)
    run(["ffmpeg", "-v", "error", "-y", "-i", pic, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags",
         "+faststart", mp4])
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                                               "stream=codec_type,width,height,r_frame_rate,nb_read_frames", "-of", "json", mp4]))
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    ok = (v["width"], v["height"], int(v["nb_read_frames"])) == (1920, 1080, S["frames"])
    log = subprocess.run(["ffmpeg", "-i", mp4, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    print("QC", "PASS" if ok else "FAIL", v, "peak", re.search(r"max_volume: (.*)", log).group(1))
    print(mp4)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
