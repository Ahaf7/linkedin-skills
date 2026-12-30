"""Caption legibility check: the weakest part of every caption line, per shot.

    python3 tools/contrast.py <project> [sheet.jpg]

Each line is cut into 14 blocks and the text is compared with the picture behind it
(WCAG-style ratio) at three moments of the line. Below about 3 a letter or two fades:
lower the shot's "gain", or move the bright spot off the text with "zoom" + "motion" x/y.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ofouol.project import load                                 # noqa: E402
from ofouol.textlayer import build_layers                       # noqa: E402
from ofouol.video import TextBlender, source_frames             # noqa: E402

W, H, BLOCKS = 540, 960, 14


def lum(x):
    x = x.astype(np.float32) / 255
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def shot(args):
    name, k = args
    cfg, tl = load(name, "9x16")
    layers, s = build_layers(cfg, tl, W, H), tl.shots[k]
    worst, mid = [], None
    for u in (0.12, 0.5, 0.88):
        f = min(max(int(s.f0 + (s.f1 - s.f0) * u), s.f0), s.f1 - 1)
        bg = next(iter(source_frames(s, cfg, W, H, tl.fps, 1, False, skip=f - s.f0)))
        out = TextBlender(layers, cfg["style"]["text"], W, H)(bg, f)
        ratios = []
        for L in layers:
            # skip the watermark, and lines that are fading in or out
            if L.kind == "wm" or not (L.f0 + 6 <= f < L.f1 - 6):
                continue
            h, w = L.mask.shape
            m, box = L.mask > 200, (slice(L.y, L.y + h), slice(L.x, L.x + w))
            t, b = lum(out[box]), lum(bg[box])
            for x in np.array_split(np.arange(w), BLOCKS):
                mm = m[:, x]
                if mm.sum() > 12:
                    ratios.append((t[:, x][mm].mean() + 0.05) / (b[:, x][mm].mean() + 0.05))
        worst.append(round(float(min(ratios)), 1) if ratios else None)
        if u == 0.5:
            mid = out
    return k, s.src["id"], s.spec.get("gain", 1), worst, mid


def main():
    name = sys.argv[1]
    _, tl = load(name, "9x16")
    n = len(tl.shots)
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(shot, [(name, k) for k in range(n)]))
    sheet = Image.new("RGB", (400 * 5, 711 * ((n + 4) // 5)))
    for k, sid, gain, worst, mid in res:
        low = [r for r in worst if r is not None and r < 3]
        print(f"{'LOW ' if low else 'ok  '} shot {k:2d} {sid} gain {gain}: {worst}")
        sheet.paste(Image.fromarray(mid).resize((400, 711)), (400 * (k % 5), 711 * (k // 5)))
    if len(sys.argv) > 2:
        sheet.save(sys.argv[2], quality=88)


if __name__ == "__main__":
    main()
