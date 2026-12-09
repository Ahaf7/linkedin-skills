"""revoice_all.py: finish the voice replacement end to end. Resumable: every step skips what is done.

    AUDAR_PY=/path/to/venv/bin/python python3 tools/revoice_all.py      # Audar (default): setup, audition, all films
    python3 tools/revoice_all.py film-3                                # one film only (after the audition)
    python3 tools/revoice_all.py --engine=gemini                       # Gemini instead (needs the API key)

AUDAR_PY is a Python with tools/requirements-audar.txt (see tools/vo_audar.py); rendering stays on python3.
Per film: narration (vo_audar.py / vo_gemini.py build --check), full render (edit.py --jobs 3), cover frame at the
same story moment as before, deliverables (tools/deliver.py, must print PASS), light copy (~6 Mb/s).
The scenes are not changed: the edit scripts read line and phrase times from the new timeline.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import vo_gemini as G  # noqa: E402

FILMS = ["film-1", "film-2", "film-3", "film-4", "film-5"]
COVER = {"film-1": 40.0, "film-2": 42.8, "film-3": 22.6, "film-4": 39.5, "film-5": 36.4}   # Piper-era times
PREV = ROOT / "timelines" / "_previous"
ENGINE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--engine=")), "audar")
AUDAR_PY = os.environ.get("AUDAR_PY", "python3")


def run(cmd, log=None):
    print("  $", " ".join(map(str, cmd)), flush=True)
    if log:
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        with open(log, "w") as fh:
            r = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
    else:
        r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode:
        raise SystemExit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}" + (f" · log {log}" if log else ""))


def key_ok():
    try:
        G.call("GET", "/voices", params={"page_size": 1}, tries=2)
        return True
    except G.ApiError as e:
        print(f"Gemini API not usable yet: {str(e)[:200]}")
        print("Add a free Google AI Studio key to the cloud environment (network secret header x-goog-api-key for "
              "generativelanguage.googleapis.com, or variable GEMINI_API_KEY), then start a new session.")
        return False


def map_time(t, old, new):
    """The same story moment in the new timeline: same line, same fraction of it (or same offset in a gap)."""
    so, sn = old["vo"]["segments"], {s["line"]: s for s in new["vo"]["segments"]}
    for s in so:
        if s["at"] <= t <= s["end"] and s["line"] in sn:
            n = sn[s["line"]]
            return n["at"] + (t - s["at"]) / max(s["end"] - s["at"], 1e-6) * (n["end"] - n["at"])
    prev = [s for s in so if s["end"] <= t and s["line"] in sn]
    if prev:
        p = max(prev, key=lambda s: s["end"])
        return sn[p["line"]]["end"] + (t - p["end"])
    return t


def film(f):
    tl_p = ROOT / "timelines" / f"{f}.json"
    PREV.mkdir(parents=True, exist_ok=True)
    prev_p = PREV / f"{f}.json"
    if not prev_p.exists():
        shutil.copy(tl_p, prev_p)
    old = json.loads(prev_p.read_text())
    cur = json.loads(tl_p.read_text())
    if ENGINE not in json.dumps(cur["vo"].get("engine", {})).lower() or "--rebuild" in sys.argv:
        if ENGINE == "audar":
            run([AUDAR_PY, "tools/vo_audar.py", "build", f, "--check"], log=ROOT / "films" / f / "out" / "vo.log")
        else:
            G.build(f, check=True)
    new = json.loads(tl_p.read_text())
    out = ROOT / "films" / f / "out"
    mp4 = out / f"{f}.mp4"
    if not mp4.exists() or mp4.stat().st_mtime < tl_p.stat().st_mtime - 5 or "--render" in sys.argv:
        run(["python3", f"films/{f}/edit.py", "--jobs", "3"], log=out / "render.log")
    t_cover = round(map_time(COVER[f], old, new), 2)
    run(["python3", f"films/{f}/edit.py", "--cover", str(t_cover)], log=out / "cover.log")
    r = subprocess.run(["python3", "tools/deliver.py", f], cwd=ROOT, capture_output=True, text=True)
    print(r.stdout[-600:], r.stderr[-600:])
    if "PASS" not in r.stdout:
        raise SystemExit(f"{f}: deliver.py did not PASS")
    D = ROOT / "deliverables" / f
    run(["ffmpeg", "-y", "-v", "error", "-i", str(D / f"{f}.mp4"), "-c:v", "libx264", "-preset", "slow",
         "-b:v", "6M", "-maxrate", "7M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-c:a", "copy", "-movflags", "+faststart", str(D / f"{f}-light.mp4")])
    return t_cover


def main():
    only = [a for a in sys.argv[1:] if a.startswith("film-")]
    if ENGINE == "audar":
        if not (ROOT / "scripts" / "voices" / "audar.json").exists():
            run([AUDAR_PY, "tools/vo_audar.py", "setup"])
        D = G.direction()
        if not only and any(not D["films"][f].get("audar_voice") for f in FILMS):
            run([AUDAR_PY, "tools/vo_audar.py", "audition"])
    elif not key_ok():
        sys.exit(2)
    if not only and ENGINE == "gemini":
        if not (G.VOICES_DIR / "library.json").exists():
            G.cmd_voices()
        if not (G.VOICES_DIR / "designed.json").exists():
            try:
                G.cmd_design()
            except G.ApiError as e:
                print(f"voice design skipped: {str(e)[:200]}")
        if not (G.AUDITION_DIR / "نتائج الاختبار.json").exists():
            G.cmd_audition()
            G.write_report()
        D = G.direction()
        if any(not D["films"][f].get("voice") for f in FILMS):
            G.cmd_choose()
    for f in only or FILMS:
        print(f"== {f}", flush=True)
        film(f)


if __name__ == "__main__":
    main()
