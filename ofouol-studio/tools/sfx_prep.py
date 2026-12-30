"""Prepare downloaded sound effects for one video.

    python3 tools/sfx_prep.py <project> spec.json

Reads projects/<project>/media/sfx/raw/<name>.mp3, writes trimmed WAV files next to it
and registers them in library/sfx/manifest.local.json (git-ignored: licensed files are
downloaded fresh for every video and never committed).

spec.json: {"prefix": "gh", "foley": ["road", ...], "ambience": {"amb": [5, 64]},
            "transitions": ["swish", "airy"], "title": "whoosh",
            "combine": {"clock": [["thick", 0, null, 1.0], ["clock", 0.4, 4.2, 0.8]]}}
combine: [source, start in the mix (s), length (s) or null, gain]
"""
import json, subprocess, sys, wave
from pathlib import Path

import numpy as np

SR = 48000
ROOT = Path(__file__).resolve().parents[1]


def load(fn):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fn), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(out, np.int16).reshape(-1, 2).astype(np.float32) / 32768


def save(fn, x):
    with wave.open(str(fn), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def fades(x, fi, fo):
    x = x.copy(); n = len(x); a, b = int(fi * SR), int(fo * SR)
    if a: x[:a] *= np.linspace(0, 1, a)[:, None]
    if b: x[n - b:] *= np.linspace(1, 0, b)[:, None]
    return x


def loudest(x, win):
    c = np.concatenate([[0], np.cumsum((x ** 2).mean(1))]); w = int(win * SR)
    return 0 if len(x) <= w else int(np.argmax(c[w:] - c[:-w]))


def main():
    proj, spec = sys.argv[1], json.loads(Path(sys.argv[2]).read_text())
    d = ROOT / "projects" / proj / "media" / "sfx"; raw = d / "raw"; pre = spec["prefix"]
    man_p = ROOT / "library" / "sfx" / "manifest.local.json"
    man = json.loads(man_p.read_text()) if man_p.exists() else {}

    def add(name, x, role, **kw):
        save(d / f"{pre}_{name}.wav", x)
        man[f"{pre}_{name}"] = {"file": f"../../projects/{proj}/media/sfx/{pre}_{name}.wav", "role": role,
                                "loop": role == "ambience", "label": f"{name} ({proj})", **kw}

    for n in spec.get("foley", []):
        x = load(raw / f"{n}.mp3"); i = loudest(x, 4.5); y = x[i:i + int(4.5 * SR)]
        add(n, fades(y, 0.03, min(0.6, len(y) / SR / 3)), "foley")
    for n, parts in (spec.get("combine") or {}).items():
        bits = []
        for src, at, length, gain in parts:
            x = load(raw / f"{src}.mp3")
            x = x[:int(length * SR)] if length else x
            bits.append((int(at * SR), fades(x, 0.002 if at == 0 else 0.15, 0.05 if at == 0 else 0.5) * gain))
        y = np.zeros((max(a + len(x) for a, x in bits), 2), np.float32)
        for a, x in bits:
            y[a:a + len(x)] += x
        add(n, y, "foley")
    for n, (a, b) in (spec.get("ambience") or {}).items():
        add(n, fades(load(raw / f"{n}.mp3")[int(a * SR):int(b * SR)], 0.5, 0.5), "ambience")
    for n in spec.get("transitions", []) + ([spec["title"]] if spec.get("title") else []):
        x = fades(load(raw / f"{n}.mp3"), 0.005, 0.05); e = np.abs(x).mean(1); k = int(0.02 * SR)
        c = np.concatenate([[0], np.cumsum(e)]); pk = (int(np.argmax(c[k:] - c[:-k])) + k // 2) / SR
        if n != spec.get("title") and len(x) / SR > 1.2:      # long swishes bleed over the next words
            a = max(0, int((pk - 0.5) * SR)); x = fades(x[a:a + SR], 0.02, 0.3); pk -= a / SR
        add(n, x, "transition", peak=round(pk, 2)); print(n, round(len(x) / SR, 2), round(pk, 2))
    man_p.write_text(json.dumps(man, ensure_ascii=False, indent=1)); print("sounds", len(man))


if __name__ == "__main__":
    main()
