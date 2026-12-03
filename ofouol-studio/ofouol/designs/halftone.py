"""Halftone dots in one colour over a dark ground (the sports / legends look).
params: color "#0D27E6", cell (px at 1080 wide), shots: [indexes] to limit it."""
import numpy as np
from PIL import Image


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def setup(ctx):
    p = ctx["params"]
    W, H = ctx["W"], ctx["H"]
    cell = max(4, int(float(p.get("cell", 12)) * W / 1080))
    yy, xx = np.mgrid[0:H, 0:W]
    cy = (yy % cell) - cell / 2 + 0.5
    cx = (xx % cell) - cell / 2 + 0.5
    dist = np.sqrt(cx ** 2 + cy ** 2) / (cell / 2)
    shots = p.get("shots")
    return {"cell": cell, "dist": dist.astype(np.float32), "W": W, "H": H,
            "color": _rgb(p.get("color", "#0D27E6")), "ground": _rgb(p.get("ground", "#050814")),
            "on": shots is None or ctx["shot"].idx in shots, "gamma": float(p.get("gamma", 0.9))}


def frame(img, f, s):
    if not s["on"]:
        return img
    W, H, c = s["W"], s["H"], s["cell"]
    lum = np.asarray(Image.fromarray(img).convert("L").resize((max(1, W // c), max(1, H // c)), Image.BOX),
                     np.float32) / 255.0
    lum = np.repeat(np.repeat(lum, c, 0), c, 1)[:H, :W]
    if lum.shape != (H, W):
        lum = np.pad(lum, ((0, H - lum.shape[0]), (0, W - lum.shape[1])), mode="edge")
    radius = np.sqrt(np.clip(lum, 0, 1)) ** s["gamma"]
    m = np.clip((radius - s["dist"]) * c / 2 + 0.5, 0, 1)[..., None]
    out = s["ground"] * (1 - m) + s["color"] * m
    return out.astype(np.uint8)
