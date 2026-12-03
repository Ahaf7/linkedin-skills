"""Old-film texture: soft flicker, a few dust specks and rare vertical scratches."""
import numpy as np


def setup(ctx):
    p = ctx["params"]
    return {"W": ctx["W"], "H": ctx["H"], "amount": float(p.get("amount", 1.0)),
            "flicker": float(p.get("flicker", 0.035)), "seed": int(p.get("seed", 7))}


def frame(img, f, s):
    rng = np.random.default_rng(s["seed"] * 100003 + f)
    out = img.astype(np.int16)
    fl = 1 + rng.uniform(-s["flicker"], s["flicker"])
    out = out * fl
    W, H = s["W"], s["H"]
    for _ in range(int(rng.poisson(3 * s["amount"]))):
        x, y = rng.integers(0, W), rng.integers(0, H)
        r = int(rng.integers(1, max(2, W // 400)))
        v = rng.choice([-60, 70])
        out[max(0, y - r):y + r, max(0, x - r):x + r] += v
    if rng.random() < 0.08 * s["amount"]:
        x = rng.integers(0, W)
        out[:, x:x + max(1, W // 900)] += 45
    return np.clip(out, 0, 255).astype(np.uint8)
