"""AHAF sound effects: the copied procedural library (sfxgen.py) plus AHAF additions.

Everything is synthesized with numpy (48 kHz stereo, deterministic): no downloads, no licences to track.
Each generator returns (audio[n, 2] float32, meta). Add a sound once here and reuse it in every video."""
from __future__ import annotations

import numpy as np

import sfxgen as g
from sfxgen import SR, _n, _rng, band, env_curve, noise, normalize, stereo


def _t(n):
    return np.arange(n, dtype=np.float32) / SR


def horn(dur=2.2, f0=98.0, seed=40):
    """Distant ship horn: two detuned low tones, slow attack, soft release."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    x = sum(a * np.sign(np.sin(2 * np.pi * f0 * k * t + ph)) for k, a, ph in ((1, 1.0, 0), (1.5, 0.5, 1), (2, 0.35, 2)))
    x = band(x.astype(np.float32), 60, 900) + band(noise(n, "pink", rng), 80, 500) * 0.05
    e = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.6)
    return normalize(stereo(x * e), -4), {"peak": 0.25}


def stamp(dur=0.5, seed=41):
    """Rubber stamp hitting paper on a desk."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    thud = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.05)
    slap = band(noise(n, "white", rng), 600, 5000) * np.exp(-t / 0.012)
    return normalize(stereo(thud + slap * 0.8), -2), {"peak": 0.0}


def pop(dur=0.18, seed=42):
    """Soft UI pop for icons and labels."""
    n = _n(dur)
    t = _t(n)
    f = 900 * np.exp(-t / 0.05) + 380
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045)
    return normalize(stereo(x.astype(np.float32)), -6), {"peak": 0.0}


def clank(dur=1.2, seed=43):
    """Steel box set down on steel: inharmonic ring plus a dull hit."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    ring = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
               ((310, 1.0, 0.35), (742, 0.6, 0.22), (1265, 0.4, 0.14), (2031, 0.25, 0.08)))
    hit = band(noise(n, "brown", rng), 40, 400) * np.exp(-t / 0.08)
    return normalize(stereo((ring * 0.5 + hit).astype(np.float32)), -3), {"peak": 0.0}


def buzz(dur=0.45, seed=44):
    """Low 'wrong' buzzer, kept soft."""
    n = _n(dur)
    t = _t(n)
    x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.6 + np.sign(np.sin(2 * np.pi * 116 * t)) * 0.4
    x = band(x.astype(np.float32), 80, 1800) * np.minimum(1, t / 0.01) * np.minimum(1, (dur - t) / 0.06)
    return normalize(stereo(x), -6), {"peak": 0.0}


def tick(dur=0.2, seed=45):
    """Counter tick."""
    a, _ = g.clock(0.3, 60, seed)
    return a[: _n(dur)], {"peak": 0.02}


def drop(dur=1.0, seed=46):
    """Value falling: a short descending swish into a soft low hit."""
    n = _n(dur)
    sw, _ = g.swish(0.35, 900, 6000, 0.3, (0.4, -0.4), seed)
    hit, _ = g.impact_soft(dur - 0.25, 90, 45, seed + 1)
    out = np.zeros((n, 2), np.float32)
    out[: len(sw)] += sw * 0.7
    i = _n(0.25)
    out[i:i + len(hit)] += hit[: n - i] * 0.8
    return normalize(out, -2), {"peak": 0.25}


def slide(dur=0.5, seed=47):
    """Object sliding in from the side."""
    return g.swish(dur, 500, 4000, 0.55, (-0.7, 0.2), seed)


def pen(dur=1.4, seed=48):
    """Pen scratching on paper: short bursts of filtered noise."""
    n, rng = _n(dur), _rng(seed)
    out = np.zeros(n, np.float32)
    tt = 0.05
    while tt < dur - 0.2:
        m = _n(rng.uniform(0.08, 0.2))
        burst = band(noise(m, "white", rng), 2500, 9000) * env_curve(m, 0, 0.3, power=1.5)
        i = int(tt * SR)
        out[i:i + m] += burst[: n - i]
        tt += rng.uniform(0.1, 0.25)
    return normalize(stereo(out), -8), {"peak": 0.05}


def crowd(dur=12.0, seed=49):
    """Busy old harbour: murmur of workers (formant-shaped noise, no words), creaks, distant knocks."""
    n, rng = _n(dur), _rng(seed)
    base = g.peak_shape(band(noise(n, "pink", rng), 180, 2600), (500, 1100, 2300), q=4, gain=2.5)
    mod = g.smooth_noise(n, 3.0, rng) * 0.6 + 0.4
    knocks = g.scatter(n, 0.9, rng, lambda r: (np.sin(2 * np.pi * r.uniform(140, 260) * _t(_n(0.15)))
                                                * np.exp(-_t(_n(0.15)) / 0.03)).astype(np.float32))
    x = base * mod * 0.6
    out = stereo(x, g.peak_shape(band(noise(n, "pink", rng), 180, 2600), (520, 1150, 2250), q=4, gain=2.5) * mod * 0.6)
    out = out + knocks * 0.5
    return normalize(g.loopify(out, 1.5), -8), {"peak": 0.0, "loop": True}


def sting(dur=2.4, seed=50):
    """Outro sting: soft low boom with an airy swell (no melody)."""
    n, rng = _n(dur), _rng(seed)
    boom, _ = g.impact_soft(dur, 64, 38, seed)
    t = _t(n)
    air = band(noise(n, "pink", rng), 1500, 9000) * np.exp(-t / 0.9) * np.minimum(1, t / 0.05) * 0.25
    return normalize(boom[:n] + stereo(air), -3), {"peak": 0.0}


def _bell(f0, dur, rng, ratio=3.5, index=2.6, decay=1.1):
    """FM bell: carrier f0, inharmonic modulator, bright attack that mellows."""
    n = _n(dur)
    t = _t(n)
    mod = np.sin(2 * np.pi * f0 * ratio * t) * index * np.exp(-t / 0.28)
    x = np.sin(2 * np.pi * f0 * t + mod) * 0.7 + np.sin(2 * np.pi * f0 * t) * 0.3
    return (x * np.exp(-t / decay) * np.minimum(1, t / 0.004)).astype(np.float32)


def ahaf_signature(dur=3.4, seed=60):
    """AHAF sonic logo (channel identity, reuse in every outro): a soft low boom, a warm D drone and four bell
    notes rising through a Hijaz tetrachord (D, Eb, F#, then D an octave up) into an airy shimmer. Original,
    synthesized here; no samples."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    out = np.zeros((n, 2), np.float32)
    boom, _ = g.impact_soft(1.6, 58, 34, seed)
    out[: len(boom)] += boom[:n] * 0.55
    drone = (np.sin(2 * np.pi * 73.42 * t) + 0.5 * np.sin(2 * np.pi * 110.0 * t) + 0.25 * np.sin(2 * np.pi * 146.83 * t))
    drone *= np.minimum(1, t / 0.5) * np.exp(-np.maximum(0, t - 0.6) / 1.4) * 0.18
    out += stereo(drone.astype(np.float32))
    notes = [(293.66, 0.12, -0.25, 0.9), (311.13, 0.34, 0.2, 0.9), (369.99, 0.56, -0.15, 1.0), (587.33, 0.86, 0.1, 1.9)]
    for f0, at, pan, dec in notes:
        b = _bell(f0, min(dur - at, 2.6), rng, decay=dec)
        i = int(at * SR)
        out[i:i + len(b)] += stereo(b * 0.32, pan=pan)[: n - i]
    air = band(noise(n, "pink", rng), 2500, 10000) * env_curve(n, 0.3, 0.55) * 0.12
    out += stereo(air.astype(np.float32))
    ir_n = int(1.1 * SR)                              # small hall: exponentially decaying noise, FFT convolution
    ir = (rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / (0.32 * SR))).astype(np.float32) * 0.02
    m = n + ir_n
    k = 1 << (m - 1).bit_length()
    wet = np.stack([np.fft.irfft(np.fft.rfft(out[:, c], k) * np.fft.rfft(ir, k), k)[:n] for c in (0, 1)], 1)
    out = out + wet.astype(np.float32) * 0.6
    fade = int(0.3 * SR)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return normalize(out, -3), {"peak": 0.0}


SOUNDS = dict(g.GENERATORS)
SOUNDS.update(horn=horn, stamp=stamp, pop=pop, clank=clank, buzz=buzz, tick=tick, drop=drop, slide=slide, pen=pen,
              crowd=crowd, sting=sting, ahaf_signature=ahaf_signature)


def make(name: str, dur: float | None = None):
    fn = SOUNDS[name]
    a, meta = fn(dur) if dur else fn()
    return a.astype(np.float32), meta
