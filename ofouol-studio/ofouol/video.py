"""Per-shot segment renderer.

Each shot is rendered as its own small video file (decode -> grade -> motion ->
design modules -> transition -> text blend -> encode). A segment is cached by a
hash of everything that can change its pixels, so editing one caption or one
shot re-renders only the segments it touches."""
from __future__ import annotations

import hashlib
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from .library import get_library
from .util import StudioError, code_sig, file_sig, hex_rgb, log, stable_hash


# ------------------------------------------------------------------ easing / motion
def ease(u, kind):
    u = min(1.0, max(0.0, u))
    if kind == "inout":
        return u * u * (3 - 2 * u)
    if kind == "out":
        return 1 - (1 - u) ** 3
    if kind == "in":
        return u ** 3
    if kind == "sine":
        return math.sin(math.pi * u)
    return u


def motion_spec(cfg, shot):
    lib = get_library()
    name = shot.spec.get("motion", cfg["style"].get("motion", "push_in_slow"))
    m = dict(lib.motion(name)) if isinstance(name, str) else dict(name)
    base = float(shot.spec.get("zoom", 1.0))
    z = [base * v for v in m.get("zoom", [1, 1])]
    return {"zoom": z, "x": m.get("x", [0, 0]), "y": m.get("y", [0, 0]), "ease": m.get("ease", "linear"),
            "frames": m.get("frames"), "M": max(z + [1.0])}


# ------------------------------------------------------------------ source decoding
def source_cmd(shot, cfg, W, H, fps, n, fast: bool, M: float, skip: int = 0):
    s = shot.spec
    src = shot.src
    Cw, Ch = int(math.ceil(W * M / 2) * 2), int(math.ceil(H * M / 2) * 2)
    speed = float(s.get("speed", 1.0))
    need = n / fps * speed + 0.25
    lib = get_library()
    grade = s.get("grade", cfg["style"].get("grade", "neutral"))
    vf = []
    inp = ["-nostdin", "-v", "error"]
    if src["kind"] == "color":
        inp += ["-f", "lavfi", "-i", f"color=c={src['color']}:s={Cw}x{Ch}:r={fps}"]
    elif src["kind"] == "image":
        inp += ["-loop", "1", "-framerate", str(fps), "-i", str(src["path"])]
    else:
        if not Path(src["path"]).exists():
            raise StudioError(f"shot {shot.idx}: missing media {src['path']} (run: studio fetch)")
        tin = float(s.get("in", 0) or 0) + skip / fps * speed
        if tin:
            inp += ["-ss", f"{tin:.3f}"]
        inp += ["-i", str(src["path"])]
    inp += ["-t", f"{need:.3f}"]
    if speed != 1.0:
        vf.append(f"setpts=PTS/{speed}")
    vf.append(f"fps={fps}")
    ox, oy = float(s.get("x", 0)), float(s.get("y", 0))
    flags = "fast_bilinear" if fast else "lanczos"
    vf.append(f"scale=w={Cw}:h={Ch}:force_original_aspect_ratio=increase:flags={flags}")
    vf.append(f"crop={Cw}:{Ch}:(iw-{Cw})*{0.5 + ox / 2:.4f}:(ih-{Ch})*{0.5 + oy / 2:.4f}")
    if s.get("flip"):
        vf.append("hflip")
    if grade:
        vf.append(lib.grade(grade)["vf"])
    gain = float(s.get("gain", 1.0))
    if gain != 1.0:
        vf.append(f"colorchannelmixer=rr={gain}:gg={gain}:bb={gain}")
    vig = float(s.get("vignette", cfg["style"].get("vignette", 0)))
    if vig > 0:
        vf.append(f"vignette=angle={0.25 + 0.9 * vig:.3f}")
    grain = float(s.get("grain", cfg["style"].get("grain", 0)))
    if grain > 0 and not fast:
        vf.append(f"noise=c0s={grain:.1f}:c0f=t")
    vf.append("format=rgb24")
    return ["ffmpeg"] + inp + ["-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], (Cw, Ch)


def source_frames(shot, cfg, W, H, fps, n, fast=False, resample="bilinear", skip=0):
    """Yield exactly n frames (H x W x 3 uint8) with the shot's motion applied,
    starting `skip` frames into the shot (used for single stills)."""
    mo = motion_spec(cfg, shot)
    M = mo["M"]
    cmd, (Cw, Ch) = source_cmd(shot, cfg, W, H, fps, n, fast, M, skip)
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=Cw * Ch * 3 * 2)
    size = Cw * Ch * 3
    res = Image.BILINEAR if (fast or resample == "bilinear") else Image.BICUBIC
    static = abs(M - 1.0) < 1e-6 and not any(mo["x"]) and not any(mo["y"]) and (Cw, Ch) == (W, H)
    last = None
    span = (mo["frames"] or shot.frames) - 1
    try:
        for i in range(n):
            buf = p.stdout.read(size)
            if len(buf) == size:
                last = np.frombuffer(buf, np.uint8).reshape(Ch, Cw, 3)
            elif last is None:
                err = p.stderr.read().decode(errors="replace")[-500:]
                raise StudioError(f"shot {shot.idx}: no frames decoded from {shot.src.get('id')} "
                                  f"(is 'in'={shot.spec.get('in', 0)} past the end of the file?) {err}")
            elif i == n - 1 or len(buf) < size:
                pass  # hold the last frame (source shorter than the shot)
            if static:
                yield last
                continue
            u = ease((i + skip) / span if span > 0 else 1.0, mo["ease"])
            z = mo["zoom"][0] + (mo["zoom"][1] - mo["zoom"][0]) * u
            px = mo["x"][0] + (mo["x"][1] - mo["x"][0]) * u
            py = mo["y"][0] + (mo["y"][1] - mo["y"][0]) * u
            ww, wh = Cw / z, Ch / z
            cx = Cw / 2 + px * (Cw - ww) / 2
            cy = Ch / 2 + py * (Ch - wh) / 2
            a, e = ww / W, wh / H
            im = Image.fromarray(last).transform((W, H), Image.AFFINE,
                                                 (a, 0, cx - ww / 2, 0, e, cy - wh / 2), resample=res)
            yield np.asarray(im)
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


# ------------------------------------------------------------------ transitions
def _whip(fr, a, sign, axis):
    if a <= 0.01:
        return fr
    H, W = fr.shape[:2]
    L = (W if axis == "x" else H)
    shift = sign * a * 0.30 * L
    blur = a * 0.22 * L
    K = 8
    acc = np.zeros(fr.shape, np.uint16)
    ax = 1 if axis == "x" else 0
    for o in np.linspace(shift - blur / 2, shift + blur / 2, K):
        acc += np.roll(fr, int(o), axis=ax)
    return (acc // K).astype(np.uint8)


def _blur(fr, a):
    if a <= 0.01:
        return fr
    H, W = fr.shape[:2]
    k = 1 + 14 * a
    im = Image.fromarray(fr)
    small = im.resize((max(2, int(W / k)), max(2, int(H / k))), Image.BILINEAR)
    return np.asarray(small.resize((W, H), Image.BILINEAR))


def _zoom(fr, z):
    if abs(z - 1) < 1e-3:
        return fr
    H, W = fr.shape[:2]
    ww, wh = W / z, H / z
    im = Image.fromarray(fr).transform((W, H), Image.AFFINE,
                                       (ww / W, 0, (W - ww) / 2, 0, wh / H, (H - wh) / 2), resample=Image.BILINEAR)
    return np.asarray(im)


def apply_transition(fr, i, n, tin: dict | None, tout: dict | None):
    """tin = transition into this shot (head frames), tout = into the next (tail)."""
    if tin and tin["type"] != "cut":
        k = int(tin.get("in", 0))
        if i < k:
            a = (1 - i / k) ** 2
            fr = _fx(fr, tin, a, head=True)
    if tout and tout["type"] != "cut":
        k = int(tout.get("out", 0))
        j = n - 1 - i
        if j < k:
            a = ((k - j) / k) ** 2
            fr = _fx(fr, tout, a, head=False)
    return fr


def _fx(fr, t, a, head):
    typ = t["type"]
    if typ == "whip":
        return _whip(fr, a, 1 if head else -1, t.get("axis", "x"))
    if typ == "flash":
        c = np.array(hex_rgb(t.get("color", "#FFFFFF"))) * 255
        w = a * (0.9 if head else 0.85)
        return (fr * (1 - w) + c * w).astype(np.uint8)
    if typ == "dip":
        return (fr * (1 - a)).astype(np.uint8)
    if typ == "blur":
        return _blur(fr, a)
    if typ == "zoom":
        return _blur(_zoom(fr, 1 + 0.25 * a), a * 0.5)
    return fr


# ------------------------------------------------------------------ text blending
def _smoothstep(lo, hi, x):
    t = np.clip((x - lo) / max(hi - lo, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


class TextBlender:
    """Letters adapt per pixel: ice/colour Difference over dark footage, deep
    dark letters over bright footage. No plate, glow or shadow behind text."""

    def __init__(self, layers, style_text, W, H):
        self.layers = layers
        self.mode = style_text.get("blend", "adaptive")
        self.C = np.array(hex_rgb(style_text["color"]), np.float32)
        self.D = np.array(hex_rgb(style_text.get("dark", "#000000")), np.float32)
        self.lo, self.hi = style_text.get("adapt", [0.40, 0.64])
        grad = style_text.get("color_grad")          # metallic look: colour stops from the top of a line to its foot
        self.G = np.array([hex_rgb(c) for c in grad], np.float32) if grad else None
        self.ta = float(style_text.get("text_alpha", 1.0))
        self.W, self.H = W, H

    def __call__(self, fr, f):
        act = [(L, L.alpha_at(f)) for L in self.layers]
        act = [(L, a) for L, a in act if a > 0.003]
        if not act:
            return fr
        y0 = max(0, min(L.y for L, _ in act))
        y1 = min(self.H, max(L.y + L.mask.shape[0] for L, _ in act))
        x0 = max(0, min(L.x for L, _ in act))
        x1 = min(self.W, max(L.x + L.mask.shape[1] for L, _ in act))
        alpha = np.zeros((y1 - y0, x1 - x0), np.float32)
        C = self.C if self.G is None else np.broadcast_to(self.C, (y1 - y0, 1, 3)).copy()
        for L, a in act:
            h, w = L.mask.shape
            ys, xs = L.y - y0, L.x - x0
            sub = alpha[ys:ys + h, xs:xs + w]
            np.maximum(sub, L.mask[: sub.shape[0], : sub.shape[1]] * (a * self.ta / 255.0), out=sub)
            if self.G is not None:                   # layers are stacked vertically, so a colour per row is enough
                u = np.linspace(0, len(self.G) - 1, max(2, h))[: sub.shape[0]]
                i = np.minimum(u.astype(int), len(self.G) - 2)
                v = (u - i)[:, None]
                C[ys:ys + sub.shape[0], 0] = self.G[i] * (1 - v) + self.G[i + 1] * v
        bg = fr[y0:y1, x0:x1].astype(np.float32) / 255.0
        if self.mode == "normal":
            txt = np.broadcast_to(C, bg.shape)
        else:
            diff = np.abs(bg - C)
            if self.mode == "difference":
                txt = diff
            else:
                lum = bg @ np.array([0.2126, 0.7152, 0.0722], np.float32)
                h, w = lum.shape
                k = max(4, int(min(self.W, self.H) / 90))
                small = Image.fromarray(lum, "F").resize((max(1, w // k), max(1, h // k)), Image.BOX)
                lum_b = np.asarray(small.resize((w, h), Image.BILINEAR))
                wgt = _smoothstep(self.lo, self.hi, lum_b)[..., None]
                txt = diff * (1 - wgt) + self.D * wgt
        a3 = alpha[..., None]
        out = fr.copy()
        out[y0:y1, x0:x1] = np.clip((bg * (1 - a3) + txt * a3) * 255 + 0.5, 0, 255).astype(np.uint8)
        return out


# ------------------------------------------------------------------ segment job
def layer_sig(L):
    return [L.kind, L.f0, L.f1, L.x, L.y, L.fade_in, L.fade_out, round(L.opacity, 3),
            hashlib.md5(L.mask.tobytes()).hexdigest()[:10], L.mask.shape]


def segment_key(job) -> str:
    cfg, shot = job["cfg"], job["shot"]
    st = cfg["style"]
    src_sig = file_sig(shot.src["path"]) if "path" in shot.src else shot.src
    return stable_hash(code_sig("video.py", "textlayer.py", "designs"), job["W"], job["H"], job["fps"], job["q"], shot.spec, src_sig,
                       shot.f0, shot.f1, job["tin"], job["tout"], st.get("grade"), st.get("grain"),
                       st.get("vignette"), st.get("motion"), st["text"].get("color"), st["text"].get("dark"),
                       st["text"].get("blend"), st["text"].get("adapt"), st["text"].get("color_grad"),
                       st["text"].get("text_alpha"), [layer_sig(L) for L in job["layers"]],
                       job.get("designs"), get_library().filters.get(shot.spec.get("grade", st.get("grade"))))


def render_segment(job) -> str:
    """Render one shot segment. Runs in a worker process."""
    cfg, shot, W, H, fps, q = job["cfg"], job["shot"], job["W"], job["H"], job["fps"], job["q"]
    out = Path(job["out"])
    if out.exists() and out.stat().st_size > 0:
        return str(out)
    tmp = out.with_suffix(".part.mp4")
    n = shot.frames
    fast = q.get("scale", 1.0) < 1.0
    blender = TextBlender(job["layers"], cfg["style"]["text"], W, H)
    designs = []
    for d in job.get("designs") or []:
        mod = get_library().design_module(d["module"])
        ctx = {"W": W, "H": H, "fps": fps, "cfg": cfg, "params": d.get("params", {}), "shot": shot,
               "frames_total": job["frames_total"]}
        designs.append((d.get("z", "under"), mod, mod.setup(ctx) if hasattr(mod, "setup") else ctx))
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
         "-i", "-", "-c:v", "libx264", "-preset", q["preset"], "-crf", str(q["crf"]), "-pix_fmt", "yuv420p",
         "-profile:v", "high", "-g", str(fps * 2), "-bf", "2", "-threads", str(job.get("threads", 2)),
         "-video_track_timescale", str(fps * 512), "-movflags", "+faststart", str(tmp)],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i, fr in enumerate(source_frames(shot, cfg, W, H, fps, n, fast, q.get("resample", "bilinear"))):
            f = shot.f0 + i
            for z, mod, st in designs:
                if z == "under":
                    fr = mod.frame(fr, f, st)
            fr = apply_transition(fr, i, n, job["tin"], job["tout"])
            fr = blender(fr, f)
            for z, mod, st in designs:
                if z == "over":
                    fr = mod.frame(fr, f, st)
            enc.stdin.write(np.ascontiguousarray(fr, np.uint8).tobytes())
        enc.stdin.close()
        if enc.wait() != 0:
            raise StudioError(f"encoder failed for shot {shot.idx}: {enc.stderr.read().decode()[-400:]}")
    except BaseException:
        enc.kill()
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(out)
    return str(out)


def render_still(cfg, tl, layers, f: int, W, H, designs=None) -> Image.Image:
    """One frame, for a cheap look at a design choice (no video encode)."""
    shot = next(s for s in tl.shots if s.f0 <= f < s.f1)
    lib = get_library()
    tin = lib.transition(shot.transition) if shot.idx > 0 else None
    i = f - shot.f0
    fr = next(iter(source_frames(shot, cfg, W, H, tl.fps, 1, fast=False, skip=i)))
    ctxs = []
    for d in designs or []:
        mod = lib.design_module(d["module"])
        ctx = {"W": W, "H": H, "fps": tl.fps, "cfg": cfg, "params": d.get("params", {}), "shot": shot,
               "frames_total": tl.frames}
        ctxs.append((d.get("z", "under"), mod, mod.setup(ctx) if hasattr(mod, "setup") else ctx))
    for z, mod, st in ctxs:
        if z == "under":
            fr = mod.frame(fr, f, st)
    fr = apply_transition(fr, i, shot.frames, tin, None)
    fr = TextBlender(layers, cfg["style"]["text"], W, H)(fr, f)
    for z, mod, st in ctxs:
        if z == "over":
            fr = mod.frame(fr, f, st)
    return Image.fromarray(fr)
