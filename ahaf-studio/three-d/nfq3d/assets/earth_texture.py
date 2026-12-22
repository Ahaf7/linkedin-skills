"""Earth texture for 3D shots, drawn from the SAME Natural Earth land (world-atlas land-50m, public domain) as the 2D
maps, in the muted NFQ palette: one visual world (hybrid directive). Equirectangular, 4096x2048, colour + a land mask.
Run once with the studio venv (needs Pillow): /home/user/ahaf-venv/bin/python three-d/nfq3d/assets/earth_texture.py
Output (git-ignored): ahaf-studio/.cache/three-d/earth_{color,mask}.png"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

STUDIO = Path(__file__).resolve().parents[3]
OUT = STUDIO / ".cache" / "three-d"
W, H = 4096, 2048
OCEAN, LAND = (22, 44, 52), (118, 112, 86)   # deep teal sea and dry olive land, muted like mute() in theme.ts


def decode(topo, name="land"):
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in a:
            x, y = x + dx, y + dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        pts = []
        for i in idx:
            seg = arcs[i] if i >= 0 else arcs[~i][::-1]
            pts.extend(seg if not pts else seg[1:])
        return pts

    obj = topo["objects"][name]
    geoms = obj["geometries"] if obj["type"] == "GeometryCollection" else [obj]
    for g in geoms:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        for poly in polys:
            yield [ring(r) for r in poly]


def px(lon, lat):
    return ((lon + 180) / 360 * W, (90 - lat) / 180 * H)


def main():
    topo = json.loads((STUDIO / "engine" / "node_modules" / "world-atlas" / "land-50m.json").read_text())
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for poly in decode(topo):
        for k, r in enumerate(poly):
            ll = [list(r[0])]
            for lo, la in r[1:]:                       # unwrap across the antimeridian: keep each ring continuous
                while lo - ll[-1][0] > 180:
                    lo -= 360
                while lo - ll[-1][0] < -180:
                    lo += 360
                ll.append([lo, la])
            if abs(ll[-1][0] - ll[0][0]) > 300:        # a ring around a pole (Antarctica): close it along the pole
                pole = -90 if sum(la for _, la in ll) < 0 else 90
                ll += [[ll[-1][0], pole], [ll[0][0], pole]]
            pts = [px(lo, la) for lo, la in ll]
            # rings crossing the antimeridian: draw shifted copies so both sides fill
            for off in (-W, 0, W):
                d.polygon([(x + off, y) for x, y in pts], fill=0 if k else 255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    OUT.mkdir(parents=True, exist_ok=True)
    mask.save(OUT / "earth_mask.png")
    Image.composite(Image.new("RGB", (W, H), LAND), Image.new("RGB", (W, H), OCEAN), mask).save(OUT / "earth_color.png")
    print(OUT)


if __name__ == "__main__":
    main()
