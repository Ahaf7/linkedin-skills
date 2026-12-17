"""A dug ship canal through desert: water surface, underwater slope, sand banks, low dunes beyond.

Approximate engineering profile only (no claim about a specific kilometre): water surface width `width`, depth
`depth`, banks rising to `bank_h` over `bank_w`. Canal axis along +Y (north), east bank at +X.
"""
import math

import numpy as np

from . import mesh_object
from .. import materials as M


def _profile(ax, half, depth, bank_w, bank_h):
    def sm(a, b, x):
        t = np.clip((x - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)
    under = -depth + depth * sm(half * 0.5, half, ax)
    bank = bank_h * sm(half, half + bank_w, ax)
    return np.where(ax <= half, under, bank)


def _dunes(X, Y, seed=7):
    rng = np.random.default_rng(seed)
    z = np.zeros_like(X)
    for amp, wl in ((3.2, 420), (1.8, 210), (0.8, 90)):
        for _ in range(3):
            a = rng.uniform(0, math.pi)
            ph = rng.uniform(0, 2 * math.pi)
            z += amp / 3 * np.sin((X * math.cos(a) + Y * math.sin(a)) * 2 * math.pi / wl + ph)
    return z


def build(sc, width=200.0, depth=24.0, bank_w=32.0, bank_h=6.0, length=9000.0, span=3500.0, seed=7):
    half = width / 2
    near = half + bank_w + 40
    xs = np.unique(np.concatenate([
        np.linspace(-span, -near, 60), np.linspace(-near, near, int(2 * near / 2.0)), np.linspace(near, span, 60)]))
    ys = np.unique(np.concatenate([np.linspace(-length / 2, -900, 60), np.linspace(-900, 1600, 420),
                                 np.linspace(1600, length / 2, 90)]))
    X, Y = np.meshgrid(xs, ys)
    ax = np.abs(X)
    Z = _profile(ax, half, depth, bank_w, bank_h)
    away = np.clip((ax - (half + bank_w)) / 60.0, 0, 1)
    Z = Z + away * (_dunes(X, Y, seed) + 0.002 * (ax - half - bank_w).clip(0))  # dunes and a gentle rise inland
    nx, ny = len(xs), len(ys)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    ground = mesh_object(sc, "canal_ground", verts, faces, M.sand(), smooth=True)
    w = half + bank_w * 0.6
    water = mesh_object(sc, "canal_water", [(-w, -length / 2, 0), (w, -length / 2, 0), (w, length / 2, 0), (-w, length / 2, 0)],
                        [(0, 1, 2, 3)], M.water())
    return ground, water
