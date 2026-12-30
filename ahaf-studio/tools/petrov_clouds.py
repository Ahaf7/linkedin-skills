#!/usr/bin/env python3
"""EP.005 s09: the cloud deck near the day-night line, lit by a grazing sun. Procedural numpy, no photo, no licence.

Usage: petrov_clouds.py <out_dir>   -> clouds.png (alpha: space above the limb is empty; the engine draws it behind)"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

rng = np.random.default_rng(83)
N = 3072


def fbm(octs, base, gain, ridge=False):
    out, a = np.zeros((N, N), np.float32), 1.0
    for o in range(octs):
        k = base * 2 ** o
        g = rng.random((k, k)).astype(np.float32)
        yx = np.linspace(0, k, N, endpoint=False)
        v = map_coordinates(g, np.meshgrid(yx, yx, indexing="ij"), order=1 if k > 700 else 3, mode="grid-wrap")
        out += a * (1 - np.abs(2 * v - 1) if ridge else v)
        a *= gain
    return (out - out.min()) / np.ptp(out)


big, mid, fine = fbm(3, 5, .5), fbm(5, 22, .55), fbm(5, 90, .62)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
wx, wy = (mid - .5) * 150, (big - .5) * 240                        # warp: streets and curls instead of blobs
tex = map_coordinates(.52 * mid + .30 * fine + .55 * big, [yy + wx, xx + wy], order=1, mode="grid-wrap")
d = np.clip((tex - np.percentile(tex, 30)) / (np.percentile(tex, 99.7) - np.percentile(tex, 30)), 0, 1) ** 1.15
# sun just above the limb, up in the picture (far side = -y): march toward it through the cloud height
sh, step = np.zeros_like(d), 5
for i in range(1, 22):
    sh += np.clip(np.roll(d, (i * step, int(i * step * .35)), (0, 1)) - d - i * .016, 0, 1)
lit = np.exp(-1.5 * sh)
gy, gx = np.gradient(gaussian_filter(d, 1.6))
rim = np.clip(-(gy * -1 + gx * -.35) * -26, 0, 1)                   # slopes that face the sun
W, H = 1296, 2304                                                   # 20 % over the frame for the 2.5D move
py, px = np.mgrid[0:H, 0:W].astype(np.float32)
u = (px - W / 2) / W
hor = 640 + 210 * (u * 1.25) ** 2                                   # the curved limb
v = (py - hor) / (H - hor)
z = 1 / (np.clip(v, 1e-4, 1) * 1.5 + .055)                          # distance
sy, sx = (N * .9 - z * 330) % N, (N * .5 + u * z * 420) % N
smp = lambda a: map_coordinates(a, [sy, sx], order=1, mode="grid-wrap")  # noqa: E731
D, L, R = smp(d), smp(lit), smp(rim)
term = np.clip(1.08 - v * 1.02, .10, 1) ** 1.25                      # night comes toward the viewer
sea = np.array([.020, .040, .062])
warm, cool = np.array([1.0, .83, .64]), np.array([.10, .16, .24])
light = (L * (.30 + .9 * R))[..., None] * warm * term[..., None] * 1.05 + cool * (.35 + .5 * D[..., None]) * (.4 + .6 * term[..., None])
A = np.clip(D * 1.9, 0, 1)[..., None]
rgb = sea * (.5 + term[..., None]) + 0.0
rgb = rgb * (1 - A) + light * A
haze = np.exp(-np.clip(v, 0, 1) / .055)[..., None]
rgb = rgb * (1 - .55 * haze) + np.array([.52, .60, .66]) * .55 * haze
rgb = np.clip(rgb, 0, 1) ** (1 / 1.75)
al = np.clip((py - hor) / 2.5, 0, 1)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
Image.fromarray((np.dstack([rgb, al]) * 255).astype("uint8")).save(out / "clouds.png")
