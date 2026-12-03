"""Cinematic bars that slide in at the start (and optionally out at the end)."""
import numpy as np


def setup(ctx):
    p = ctx["params"]
    W, H = ctx["W"], ctx["H"]
    ratio = float(p.get("ratio", 2.39))
    if W >= H:
        bar = max(0, int((H - W / ratio) / 2))
    else:
        bar = int(H * float(p.get("bar", 0.085)))     # on vertical video: thin top/bottom bands
    return {"bar": bar, "H": H, "in": int(float(p.get("in", 0.8)) * ctx["fps"]),
            "out": int(float(p.get("out", 0)) * ctx["fps"]), "total": ctx["frames_total"],
            "color": np.array(p.get("color", [0, 0, 0]), np.uint8)}


def frame(img, f, s):
    k = 1.0
    if s["in"] and f < s["in"]:
        u = f / s["in"]
        k = u * u * (3 - 2 * u)
    if s["out"] and f > s["total"] - s["out"]:
        k = min(k, (s["total"] - f) / s["out"])
    b = int(s["bar"] * k)
    if b <= 0:
        return img
    img = img.copy()
    img[:b] = s["color"]
    img[s["H"] - b:] = s["color"]
    return img
