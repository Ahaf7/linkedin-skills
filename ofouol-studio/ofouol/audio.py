"""Sound: voice clips cut on word boundaries with short fades, a continuous
ambience bed (no music, ever), a sound on every cut, a fitting effect for every
shot, then a two-pass loudness normalisation to -14 LUFS / -2 dBTP."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

from . import sfxgen
from .library import get_library
from .util import CACHE, LIB, ENGINE_VERSION, StudioError, code_sig, log, run, stable_hash

SR = sfxgen.SR


# ------------------------------------------------------------------ I/O
def read_audio(path, start: float = 0.0, dur: float | None = None, af: str | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start:
        cmd += ["-ss", f"{start:.4f}"]
    if dur:
        cmd += ["-t", f"{dur:.4f}"]
    cmd += ["-i", str(path), "-vn"]
    if af:
        cmd += ["-af", af]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise StudioError(f"cannot read audio {path}: {r.stderr.decode(errors='replace')[-400:]}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def write_wav(path, x: np.ndarray, codec="pcm_s24le"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                          "-c:a", codec, str(path)], stdin=subprocess.PIPE)
    p.communicate(np.ascontiguousarray(x, np.float32).tobytes())
    if p.returncode != 0:
        raise StudioError(f"cannot write {path}")


# ------------------------------------------------------------------ levels
def win_rms(x: np.ndarray, win=0.05) -> np.ndarray:
    m = x.mean(1) if x.ndim == 2 else x
    k = max(1, int(win * SR))
    n = len(m) // k
    if n == 0:
        return np.array([np.sqrt(np.mean(m ** 2) + 1e-12)])
    return np.sqrt((m[: n * k].reshape(n, k) ** 2).mean(1) + 1e-12)


def gated_rms(x, gate_db=-45.0) -> float:
    r = win_rms(x)
    g = r[r > 10 ** (gate_db / 20)]
    return float(np.sqrt(np.mean(g ** 2))) if len(g) else float(np.sqrt(np.mean(r ** 2)))


def db(v):
    return 20 * np.log10(max(float(v), 1e-12))


def fade(x, fin_ms, fout_ms):
    a, b = int(fin_ms / 1000 * SR), int(fout_ms / 1000 * SR)
    if a > 1:
        x[:a] *= np.linspace(0, 1, a, dtype=np.float32)[:, None]
    if b > 1:
        x[-b:] *= np.linspace(1, 0, b, dtype=np.float32)[:, None]
    return x


def place(buf, x, start: int, gain=1.0):
    if start < 0:
        x, start = x[-start:], 0
    end = min(len(buf), start + len(x))
    if end > start:
        buf[start:end] += x[: end - start] * gain


def tile(x, n):
    if len(x) >= n:
        return x[:n].copy()
    reps = n // len(x) + 1
    return np.concatenate([x] * reps)[:n].copy()


def smooth(v, sec):
    k = max(1, int(sec * SR))
    c = np.cumsum(np.concatenate([[0.0], v]))
    out = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k // 2, out[0]), out, np.full(len(v) - len(out) - k // 2, out[-1])])[: len(v)]


# ------------------------------------------------------------------ sound library
def sound(name: str):
    """(audio, meta) for a library sound, generated once and cached."""
    lib = get_library()
    spec = lib.sound(name)
    key = stable_hash(name, spec, code_sig("sfxgen.py"))
    npy = CACHE / "sfx" / f"{name}-{key}.npy"
    meta_p = npy.with_suffix(".json")
    if npy.exists() and meta_p.exists():
        return np.load(npy), json.loads(meta_p.read_text())
    if "file" in spec:
        a = read_audio(LIB / "sfx" / spec["file"])
        meta = {"peak": spec.get("peak", 0.0), "loop": spec.get("loop", False)}
    else:
        gen = sfxgen.GENERATORS.get(spec["gen"])
        if not gen:
            raise StudioError(f"sound '{name}': unknown generator '{spec['gen']}'")
        a, meta = gen(**spec.get("params", {}))
        meta.setdefault("loop", spec.get("loop", False))
    meta["loop"] = spec.get("loop", meta.get("loop", False))
    npy.parent.mkdir(parents=True, exist_ok=True)
    np.save(npy, a.astype(np.float32))
    meta_p.write_text(json.dumps(meta))
    return a, meta


# ------------------------------------------------------------------ mix
def voice_filter(cfg, clip):
    au = cfg["audio"]
    chain = []
    if clip.spec.get("declip"):      # clipped (distorted) source audio: rebuild the flattened peaks first
        chain.append("adeclip")
    if au.get("highpass_hz"):
        chain.append(f"highpass=f={au['highpass_hz']}")
    if au.get("voice_comp", True):   # gentle levelling so speech sits evenly under -14 LUFS
        chain.append("acompressor=threshold=0.08:ratio=2.5:attack=6:release=160:knee=4")
    if clip.spec.get("af"):
        chain.append(clip.spec["af"])
    return ",".join(chain) or None


def mix_key(cfg, tl):
    from .util import file_sig
    lib = get_library()
    names = set(cfg["audio"].get("ambience") or cfg["style"].get("ambience") or [])
    for s in tl.shots:
        names |= {(e if isinstance(e, str) else e["name"]) for e in s.spec.get("sfx", [])}
        tr = lib.transition(s.transition)
        names.add(s.spec.get("transition_sfx", tr.get("sfx")) or "")
    for pool in (cfg["audio"].get("transition_sounds") or {}).values():
        names |= set(pool)
    return stable_hash(code_sig("audio.py", "sfxgen.py", "separate.py"), cfg["audio"], cfg["style"].get("ambience"), tl.frames, tl.fps,
                       [(c.spec, c.start, file_sig(c.src["path"])) for c in tl.clips],
                       [(s.f0, s.f1, s.transition, s.section, s.spec.get("sfx"), s.spec.get("transition_sfx"), s.spec.get("_title"))
                        for s in tl.shots], sorted(n for n in names if n),
                       {n: lib.sfx.get(n) for n in names if n}, cfg.get("audio_extra"))


def build_mix(cfg, tl, out_wav: Path, voice_wav: Path | None = None) -> dict:
    lib = get_library()
    au = cfg["audio"]
    n = int(round(tl.duration * SR))
    ref = 10 ** (au["voice_rms_db"] / 20)          # speech RMS target
    vpk = ref * 4.0                                  # typical speech peak (~+12 dB crest)
    voice = np.zeros((n, 2), np.float32)
    report = {"clips": []}

    for c in tl.clips:
        if not Path(c.src["path"]).exists():
            raise StudioError(f"voice source missing: {c.src['path']} (run: studio fetch)")
        if c.spec.get("separate"):   # music bed under the speech: use the separated voice
            from .separate import vocals
            wav, off = vocals(c.src["path"], c.tin, c.dur)
            x = read_audio(wav, off, c.dur, voice_filter(cfg, c))
        else:
            x = read_audio(c.src["path"], c.tin, c.dur, voice_filter(cfg, c))
        if len(x) == 0:
            raise StudioError(f"voice clip {c.id} is empty: check in/out times")
        x = fade(x, c.spec.get("fade_in_ms", au["fade_in_ms"]), c.spec.get("fade_out_ms", au["fade_out_ms"]))
        g = ref / max(gated_rms(x), 1e-6) * 10 ** (float(c.spec.get("gain_db", 0)) / 20)
        place(voice, x, int(round(c.start * SR)), g)
        report["clips"].append({"id": c.id, "start": round(c.start, 3), "dur": round(c.dur, 3),
                                "gain_db": round(db(g), 1)})

    # voice activity -> ambience opens up where nobody speaks (never a silent stretch)
    env = smooth(np.abs(voice).mean(1), 0.08)
    act = np.clip(smooth((env > ref * 0.12).astype(np.float32), 0.35) * 1.6, 0, 1)[:, None]

    amb = np.zeros((n, 2), np.float32)
    names = au.get("ambience") or cfg["style"].get("ambience") or ["room_tone"]
    for i, name in enumerate(names):
        a, meta = sound(name)
        a = tile(a, n)
        lvl = (au["ambience_db"] - 3 * i)
        open_lvl = (au["ambience_open_db"] - 3 * i)
        g_voice = ref * 10 ** (lvl / 20) / max(gated_rms(a), 1e-6)
        g_open = ref * 10 ** (open_lvl / 20) / max(gated_rms(a), 1e-6)
        amb += a * (g_open + (g_voice - g_open) * act)
    amb = fade(amb, 400, 350)

    fx = np.zeros((n, 2), np.float32)
    events = []
    tmap = au.get("transition_sounds") or {}      # {transition, "title" or "default": [sound, ...]} rotated per use
    rot: dict = {}
    for s in tl.shots:
        t0, t1 = s.f0 / tl.fps, s.f1 / tl.fps
        if s.idx > 0:                                # sound on every cut
            tr = lib.transition(s.transition)
            name = s.spec.get("transition_sfx")
            is_title = bool(s.spec.get("_title") and tmap.get("title"))
            if not name:
                kind = "title" if is_title else s.transition
                pool = tmap.get(kind) or tmap.get("default")
                if pool:
                    name = pool[rot.get(kind, 0) % len(pool)]
                    rot[kind] = rot.get(kind, 0) + 1
                else:
                    name = tr.get("sfx")
            if name:
                a, meta = sound(name)
                lvl = au["transition_db"] + float(tr.get("sfx_db", 0))
                if s.section or tr.get("section"):
                    lvl = au["section_db"] + float(tr.get("sfx_db", 0))
                if is_title:
                    lvl = au["section_db"]
                elif act[min(n - 1, int(t0 * SR)), 0] > 0.3:      # softer while someone is talking
                    lvl += float(au.get("cut_talk_db", 0))
                g = vpk * 10 ** (lvl / 20) / (np.max(np.abs(a)) + 1e-9)
                place(fx, a, int(round((t0 - meta.get("peak", 0)) * SR)), g)
                events.append({"t": round(t0, 2), "sound": name, "db": lvl})
        for e in s.spec.get("sfx", []):              # a fitting sound for every shot
            e = {"name": e} if isinstance(e, str) else dict(e)
            a, meta = sound(e["name"])
            spec = lib.sound(e["name"])
            at = t0 + float(e.get("at", 0))
            lvl = float(e.get("db", au["foley_db"]))
            loop = e.get("loop", meta.get("loop", False))
            if loop:
                length = int(round((min(t1 + float(e.get("tail", 0.25)), tl.duration) - at) * SR))
                if length <= 0:
                    continue
                a = fade(tile(a, length), 120, 180)
                g = ref * 10 ** (lvl / 20) / max(gated_rms(a), 1e-6)
            else:
                g = vpk * 10 ** (lvl / 20) / (np.max(np.abs(a)) + 1e-9)
                at -= meta.get("peak", 0) if e.get("align_peak") else 0
            place(fx, a, int(round(at * SR)), g)
            events.append({"t": round(at, 2), "sound": e["name"], "db": lvl, "role": spec.get("role")})
    for e in cfg.get("audio_extra", []):            # free placement: {"sound": "impact_soft", "t": 12.3, "db": -10}
        a, meta = sound(e["sound"])
        g = vpk * 10 ** (float(e.get("db", -12)) / 20) / (np.max(np.abs(a)) + 1e-9)
        place(fx, a, int(round((float(e["t"]) - meta.get("peak", 0)) * SR)), g)

    mix = voice + amb + fx
    raw = Path(out_wav).with_suffix(".raw.wav")
    write_wav(raw, mix, "pcm_f32le")
    loudnorm(raw, out_wav, au["lufs"], au["true_peak"])
    raw.unlink(missing_ok=True)
    if voice_wav:
        write_wav(voice_wav, voice, "pcm_s16le")
    report["events"] = events
    report["ambience"] = names
    return report


def loudnorm(src, dst, lufs=-14.0, tp=-2.0, lra=11.0):
    """Reach the target loudness with a true-peak-safe limiter: measure, apply
    gain, limit at 4x oversampling, measure again and correct once."""
    lim = 10 ** ((tp - 0.4) / 20)

    def apply(gain_db, out):
        run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-i", src, "-af",
             f"volume={gain_db:.3f}dB,aresample=192000,alimiter=limit={lim:.5f}:attack=0.8:release=60:level=disabled,"
             f"aresample={SR}", "-c:a", "pcm_s24le", out])

    i0 = measure_loudness(src)["lufs"]
    if i0 is None:
        raise StudioError("loudness measurement failed (silent mix?)")
    g = lufs - i0
    apply(g, dst)
    m = measure_loudness(dst)
    for _ in range(5):          # the limiter eats part of each gain step: overshoot the correction
        if m["lufs"] is None or abs(m["lufs"] - lufs) <= 0.25:
            break
        g += (lufs - m["lufs"]) * 1.6
        apply(g, dst)
        m = measure_loudness(dst)
    log(f"  loudness {m['lufs']} LUFS, true peak {m['true_peak']} dBTP")
    return m


def measure_loudness(path) -> dict:
    r = run(["ffmpeg", "-v", "info", "-nostdin", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture=True)
    txt = r.stderr.decode("utf-8", "replace")
    tail = txt[txt.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    return {"lufs": float(i.group(1)) if i else None,
            "true_peak": float(p.group(1)) if p and p.group(1) != "-inf" else None}
