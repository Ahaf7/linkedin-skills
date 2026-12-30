"""A posed human body for figures seen from behind or as a hand (never a face shown as a real person).

Mesh, macro targets, rig and weights: MakeHuman base assets, CC0 1.0 (github.com/makehumancommunity/makehuman), fetched to
<dir> by fetch(). Metres, Blender axes, facing +y, feet near z = 0. Pose = aim a bone along a direction, then twist it."""
import json
import math
import subprocess
from pathlib import Path

import numpy as np

URL = "https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/"
FILES = {"base.obj": "3dobjs/base.obj", "default.mhskel": "rigs/default.mhskel", "default_weights.mhw": "rigs/default_weights.mhw",
         "caucasian-male-young.target": "targets/macrodetails/caucasian-male-young.target",
         "caucasian-male-old.target": "targets/macrodetails/caucasian-male-old.target"}


def fetch(d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    for n, p in FILES.items():
        if not (d / n).exists():
            subprocess.run(["curl", "-fsSL", "-m", "120", "-o", str(d / n), URL + p], check=True)
    return d


def rot(axis, t):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def between(a, b):
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    c = np.cross(a, b)
    return np.eye(3) if np.linalg.norm(c) < 1e-6 else rot(c, math.atan2(np.linalg.norm(c), a @ b))


class Human:
    def __init__(self, d, old=0.5):
        d = fetch(d)
        V, G, UV = [], {}, []
        self.fuv = {}
        g = None
        for l in open(d / "base.obj"):
            s = l.split()
            if not s:
                continue
            if s[0] == "v":
                V.append([float(x) for x in s[1:4]])
            elif s[0] == "vt":
                UV.append([float(x) for x in s[1:3]])
            elif s[0] == "g":
                g = s[1]
            elif s[0] == "f":
                q = [p.split("/") for p in s[1:]]
                G.setdefault(g, []).append([int(p[0]) - 1 for p in q])
                self.fuv.setdefault(g, []).append([int(p[1]) - 1 for p in q])
        V = np.array(V)
        for n, k in (("young", 1 - old), ("old", old)):
            for l in open(d / f"caucasian-male-{n}.target"):
                s = l.split()
                if len(s) == 4 and s[0] != "#":
                    V[int(s[0])] += k * np.array([float(x) for x in s[1:]])
        self.V = np.stack([-V[:, 0], V[:, 2], V[:, 1]], 1) * 0.1           # facing +y, z up
        self.V[:, 2] -= self.V[sorted({i for f in G["body"] for i in f}), 2].min()
        self.G, self.UV = G, np.array(UV)
        sk = json.loads((d / "default.mhskel").read_text())
        J = {k: self.V[v].mean(0) for k, v in sk["joints"].items()}
        self.parent = {k: b["parent"] for k, b in sk["bones"].items()}
        self.head = {k: J[b["head"]] for k, b in sk["bones"].items()}
        self.tail = {k: J[b["tail"]] for k, b in sk["bones"].items()}
        W = json.loads((d / "default_weights.mhw").read_text())["weights"]
        self.order = []

        def visit(b):
            if b in self.order:
                return
            if self.parent[b]:
                visit(self.parent[b])
            self.order.append(b)
        for b in self.parent:
            visit(b)
        self.W = np.zeros((len(V), len(self.order)), np.float32)
        for k, b in enumerate(self.order):
            for i, w in W.get(b, []):
                self.W[i, k] = w
        self.W /= np.maximum(self.W.sum(1, keepdims=True), 1e-6)

    def pose(self, p, k=1.0):
        """p: {bone: ("aim", direction[, twist degrees]) | ("rot", axis, degrees)}. k scales the whole pose (0 = rest)."""
        M = {}
        for b in self.order:
            P = M[self.parent[b]] if self.parent[b] else np.eye(4)
            A = np.eye(4)
            if b in p:
                h = self.head[b]
                cur = P[:3, :3] @ (self.tail[b] - h)
                q = p[b]
                if q[0] == "aim":
                    R = between(cur, q[1])
                    R = rot(np.asarray(q[1], float), math.radians(q[2]) if len(q) > 2 else 0) @ R
                else:
                    R = rot(q[1], math.radians(q[2]))
                if k < 1:                                # partial pose: scale the rotation angle
                    t = math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1))
                    if t > 1e-5:
                        ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
                        R = rot(ax, t * k)
                hw = P[:3, :3] @ h + P[:3, 3]
                A[:3, :3], A[:3, 3] = R, hw - R @ hw
            M[b] = A @ P
        T = np.stack([M[b] for b in self.order])
        S = np.tensordot(self.W, T, (1, 0))
        out = np.einsum("nij,nj->ni", S[:, :3, :3], self.V) + S[:, :3, 3]
        self.M = M
        return out

    def joint(self, b, end="head"):
        h = getattr(self, end)[b]
        return self.M[b][:3, :3] @ h + self.M[b][:3, 3]
