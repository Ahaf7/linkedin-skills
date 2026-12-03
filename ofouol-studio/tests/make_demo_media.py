"""Generate synthetic media for the _demo project (no network needed):
a speech-like voice track and four kinds of footage (dark, bright, textured,
split bright/dark still, plus an "uploaded" clip for lip-sync) to exercise motion, transitions and adaptive text."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ofouol import sfxgen  # noqa: E402
from ofouol.audio import write_wav  # noqa: E402

M = ROOT / "projects" / "_demo" / "media"
M.mkdir(parents=True, exist_ok=True)
SR = sfxgen.SR
rng = np.random.default_rng(3)


def speechish(dur, f0=118):
    """Voiced syllables with formants, 4-5 per second, short pauses: speech-like for testing."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    pitch = f0 * (1 + 0.08 * np.sin(2 * np.pi * 0.7 * t)) * (1 + 0.03 * rng.standard_normal(n).cumsum() / np.sqrt(n))
    ph = 2 * np.pi * np.cumsum(pitch) / SR
    src = sum(np.sin(k * ph) / k for k in range(1, 30))
    x = sfxgen.peak_shape(src.astype(np.float32), [650, 1150, 2600], q=5, gain=6)
    env = np.zeros(n, np.float32)
    s = 0.15
    while s < dur - 0.3:
        L = rng.uniform(0.12, 0.26)
        a, b = int(s * SR), int(min(dur, s + L) * SR)
        env[a:b] = np.sin(np.linspace(0, np.pi, b - a)) ** 0.7 * rng.uniform(0.6, 1.0)
        s += L + (rng.uniform(0.25, 0.45) if rng.random() < 0.15 else rng.uniform(0.02, 0.06))
    x = x * env + sfxgen.band(sfxgen.noise(n, "white", rng), 2500, 7000) * env * 0.05
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.5
    return np.stack([x, x], 1).astype(np.float32)


# one "episode" file with three passages separated by silence (like cutting from a podcast)
parts = [np.zeros((SR, 2), np.float32)]
for d in (4.2, 3.6, 4.8):
    parts += [speechish(d), np.zeros((int(1.5 * SR), 2), np.float32)]
write_wav(M / "episode.wav", np.concatenate(parts), "pcm_s16le")


def lavfi(name, src, dur=8):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-t", str(dur), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", str(M / name)], check=True)


lavfi("dark.mp4", "gradients=s=1080x1920:c0=0x0b1118:c1=0x1d2c3c:c2=0x101a10:speed=0.015:r=30")
lavfi("bright.mp4", "gradients=s=1080x1920:c0=0xe8eef4:c1=0xf6e7c8:c2=0xb8cde0:speed=0.02:r=30")
lavfi("texture.mp4", "mandelbrot=s=1280x720:r=30,eq=brightness=-0.1")
im = Image.new("RGB", (1600, 2400), (18, 20, 26))
d = ImageDraw.Draw(im)
d.rectangle([800, 0, 1600, 2400], fill=(236, 230, 214))      # right half bright: letters must switch per pixel
for i in range(0, 2400, 60):
    d.line([(0, i), (1600, i + 300)], fill=(60, 64, 70), width=3)
im.save(M / "split.jpg", quality=92)
# an "uploaded" recording: footage + the episode audio from 5.0 s on (studio sync must find 5.000)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", str(M / "texture.mp4"),
                "-ss", "5", "-i", str(M / "episode.wav"), "-t", "11", "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-c:a", "aac", str(M / "upload.mp4")],
               check=True)
print("demo media in", M)
