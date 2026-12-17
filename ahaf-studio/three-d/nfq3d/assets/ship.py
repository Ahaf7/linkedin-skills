"""Parametric ultra-large container ship (ULCV): lofted hull, container stacks as instances, deckhouse, casing.

Local space: origin at midship on the water line, bow toward +Y, starboard +X, metres. Defaults are the documented
Ever Given figures (Boskalis: length about 400 m, beam about 59 m). The deckhouse forward of midship and the casing aft
are the common twin-island layout of the largest box ships: NOT verified for Ever Given against a photo (see
docs/visual-references.md); pass other `bridge_u` / `casing_u` once a reference is checked.
"""
import math

import bpy

from . import box, cylinder, mesh_object
from .. import materials as M

FEU = (2.44, 12.19, 2.59)  # 40 ft container: width, length, height (m)


def _sm(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def build(sc, name="ship", L=400.0, B=59.0, freeboard=17.0, draft=15.0, bridge_u=0.66, casing_u=0.22,
          hull_rgb=(0.0, 0.095, 0.045), seed=3, root=None):
    half = B / 2
    rng = __import__("random").Random(seed)
    root = root or bpy.data.objects.new(name, None)
    if root.name not in sc.collection.objects:
        sc.collection.objects.link(root)

    def hw_deck(u):
        if u < 0.14:
            return half * (0.80 + 0.20 * _sm(0.0, 0.14, u))
        if u > 0.70:
            t = (u - 0.70) / 0.30
            return half * max(0.0, 1 - t ** 2.3) ** 0.5
        return half

    def hw_wl(u):
        if u < 0.18:
            return half * (0.42 + 0.58 * _sm(0.02, 0.18, u))
        if u > 0.66:
            t = (u - 0.66) / 0.34
            return half * max(0.0, 1 - t ** 1.7) ** 0.85
        return half

    def deck_z(u):
        return freeboard + 3.5 * _sm(0.90, 1.0, u)

    # ---- hull: stations from stern (u=0) to stem (u=1), denser at the ends
    n = 150
    us = [(1 - math.cos(math.pi * i / (n - 1))) / 2 for i in range(n)]
    ring = []
    for u in us:
        y = u * L - L / 2
        d, w, zd = hw_deck(u), hw_wl(u), deck_z(u)
        k = -draft * (1 - 0.6 * _sm(0.94, 1.0, u)) * (1 - 0.45 * (1 - _sm(0.0, 0.08, u)))
        prof = [(d, zd), (w, 0.0), (0.98 * w, k * 0.53), (0.9 * w, k * 0.87), (0.72 * w, k * 0.98), (0.0, k)]
        pts = prof + [(-x, z) for x, z in reversed(prof[:-1])]
        ring.append([(x, y, z) for x, z in pts])
    m = len(ring[0])  # 11 points per station
    verts = [p for r in ring for p in r]
    faces, fmat = [], []
    for i in range(n - 1):
        a, b = i * m, (i + 1) * m
        for j in range(m - 1):
            faces.append((a + j, a + j + 1, b + j + 1, b + j))
            fmat.append(0)
        faces.append((a + m - 1, a, b, b + m - 1))  # deck strip, port edge to starboard edge
        fmat.append(1)
    faces.append(tuple(range(m)))  # transom
    fmat.append(0)
    hull = M.paint(f"{name}_hull", hull_rgb, 0.42, 0.3, below=(0.32, 0.05, 0.035), below_z=0.0)
    deck = M.paint(f"{name}_deck", (0.16, 0.17, 0.16), 0.75, 0.4)
    mesh_object(sc, f"{name}_hull", verts, faces, mats=[hull, deck], face_mats=fmat, parent=root)

    white = M.paint(f"{name}_white", (0.74, 0.75, 0.72), 0.5, 0.2)
    grey = M.paint(f"{name}_grey", (0.33, 0.35, 0.35), 0.6, 0.3)
    glass = M.glass(f"{name}_glass")
    green = M.paint(f"{name}_funnel", hull_rgb, 0.45, 0.2)

    # ---- deckhouse (bridge) and engine casing with funnel
    yb = bridge_u * L - L / 2
    top = freeboard + 36.0
    box(sc, f"{name}_house", -0.31 * B, 0.31 * B, yb - 7.5, yb + 7.5, freeboard, top, white, root)
    box(sc, f"{name}_wings", -half - 1.2, half + 1.2, yb + 1.0, yb + 7.5, top - 4.0, top, white, root)
    box(sc, f"{name}_windows", -half - 1.25, half + 1.25, yb + 7.4, yb + 7.7, top - 3.2, top - 0.9, glass, root)
    box(sc, f"{name}_win_side", -0.31 * B - 0.1, 0.31 * B + 0.1, yb - 7.0, yb + 7.0, top - 9.0, top - 7.6, glass, root)
    for k in range(9):  # one window band per accommodation deck, front and sides
        z = freeboard + 4.0 + k * 3.4
        box(sc, f"{name}_deck{k}", -0.31 * B - 0.08, 0.31 * B + 0.08, yb - 6.5, yb + 7.58, z, z + 1.1, glass, root)
    cylinder(sc, f"{name}_mast", 0.0, yb, top, top + 11.0, 0.5, grey, root)
    yc = casing_u * L - L / 2
    box(sc, f"{name}_casing", -0.2 * B, 0.2 * B, yc - 8.0, yc + 8.0, freeboard, freeboard + 21.0, white, root)
    box(sc, f"{name}_funnel", -6.5, 6.5, yc - 5.0, yc + 3.0, freeboard + 21.0, freeboard + 31.0, green, root)
    box(sc, f"{name}_funnel_top", -6.6, 6.6, yc - 5.1, yc + 3.1, freeboard + 30.0, freeboard + 31.2,
        M.paint(f"{name}_soot", (0.03, 0.03, 0.03), 0.8, 0.0), root)

    # ---- bow: breakwater, winches, foremast
    ybw = 0.925 * L - L / 2
    wbw = hw_deck(0.925) - 1.0
    box(sc, f"{name}_breakwater", -wbw, wbw, ybw - 0.6, ybw + 0.6, deck_z(0.925), deck_z(0.925) + 5.0, white, root)
    for sx in (-1, 1):
        cylinder(sc, f"{name}_winch{sx}", sx * 7.0, ybw + 9.0, deck_z(0.95), deck_z(0.95) + 2.2, 1.6, grey, root)
    cylinder(sc, f"{name}_foremast", 0.0, 0.975 * L - L / 2, deck_z(0.975), deck_z(0.975) + 12.0, 0.45, white, root)

    # ---- container bays: 40 ft stacks, lashing bridges between pairs, kept clear of the house and the casing
    blocked = [(yb - 9.5, yb + 9.5), (yc - 10.0, yc + 10.0)]
    y, pts, bays = -L / 2 + 0.06 * L, [], []
    y_end = ybw - 1.5
    while y + FEU[1] <= y_end:
        if any(y < b1 and y + FEU[1] > b0 for b0, b1 in blocked):
            y = next(b1 for b0, b1 in blocked if y < b1 and y + FEU[1] > b0) + 0.5
            continue
        bays.append(y + FEU[1] / 2)
        y += FEU[1] + (2.4 if len(bays) % 2 == 0 else 0.45)
    lash = M.paint(f"{name}_lash", (0.38, 0.40, 0.40), 0.6, 0.3)
    for i, cy in enumerate(bays):
        u0, u1 = (cy - FEU[1] / 2 + L / 2) / L, (cy + FEU[1] / 2 + L / 2) / L
        avail = 2 * min(hw_deck(u0), hw_deck(u1)) - 1.6
        rows = max(0, min(23, int(avail // (FEU[0] + 0.08))))
        zd = deck_z(u1)
        if cy > yb:  # forward of the bridge: stacks step down toward the bow (bridge visibility line)
            tiers = int(round(8 - 4 * (cy - yb) / max(1.0, ybw - yb)))
        elif cy < yc:
            tiers = 6
        else:
            tiers = 8
        tiers += rng.choice((0, 0, 0, 1, -1))
        for r in range(rows):
            x = (r - (rows - 1) / 2) * (FEU[0] + 0.08)
            t = tiers - (rng.choice((1, 2, 3)) if rng.random() < 0.14 else 0)
            for k in range(max(1, t)):
                pts.append((x, cy, zd + 0.4 + FEU[2] * (k + 0.5) + 0.02 * k))
        if i % 2 == 1 and i + 1 < len(bays) and bays[i + 1] - cy < FEU[1] + 3.5:
            gy = cy + FEU[1] / 2 + 1.2
            hw = rows * (FEU[0] + 0.08) / 2
            box(sc, f"{name}_lash{i}", -hw, hw, gy - 0.35, gy + 0.35, zd, zd + 2 * FEU[2], lash, root)
    inst = mesh_object(sc, f"{name}_stacks", pts, [], parent=root)
    inst.instance_type = "VERTS"
    cmat = M.container()
    w2, l2, h2 = FEU[0] / 2 - 0.02, FEU[1] / 2 - 0.05, FEU[2] / 2 - 0.01
    unit = box(sc, f"{name}_feu", -w2, w2, -l2, l2, -h2, h2, cmat, inst)
    unit.location = (0, 0, 0)
    root["containers"] = len(pts)
    root["bays"] = len(bays)
    return root


def wake(sc, root, L=400.0, B=59.0, length=260.0):
    """Stern wake and bow waves as foam strips parented to the ship; fade them with obj.color alpha."""
    uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
    w0, w1 = B * 0.42, B * 1.5
    stern = mesh_object(sc, "wake_stern", [(-w0, 0, 0), (w0, 0, 0), (w1, -length, 0), (-w1, -length, 0)], [(0, 1, 2, 3)],
                        M.foam("foam"), root, uvs=uvs)
    stern.location = (0, -L / 2 + 2, 0.15)
    out = [stern]
    for sx in (-1, 1):
        lb = length * 0.5
        q = [(sx * 2, 0, 0), (sx * 12, 0, 0), (sx * 40, -lb, 0), (sx * 8, -lb, 0)]
        bw = mesh_object(sc, f"wake_bow{sx}", q, [(0, 1, 2, 3)], M.foam(f"foam_bow{sx}"), root, uvs=uvs)
        bw.location = (sx * 8.0, L / 2 - 30, 0.15)
        out.append(bw)
    return out
