"""AHAF sound effects: the copied procedural library (sfxgen.py) plus AHAF additions.

Everything is synthesized with numpy (48 kHz stereo, deterministic): no downloads, no licences to track.
Each generator returns (audio[n, 2] float32, meta). Add a sound once here and reuse it in every video."""
from __future__ import annotations

import numpy as np

import nfqsound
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


def ding(dur=1.4, seed=64):
    """Notification bell for the subscribe tap: two soft FM strikes a fifth apart, quickly damped (no melody)."""
    n, rng = _n(dur), _rng(seed)
    x = np.zeros(n, np.float32)
    for f0, t0, k in ((1174.7, 0.0, 1.0), (1568.0, 0.11, 0.8)):
        b = _bell(f0, dur - t0, rng, ratio=2.76, index=1.8, decay=0.45) * k
        i = int(t0 * SR)
        x[i:i + len(b)] += b[: n - i]
    return normalize(stereo(x), -6), {"peak": 0.0}


def ship_engine(dur=12.0, seed=61):
    """Big two-stroke diesel heard through the hull: a slow low throb (about 1.6 firings a second at 30-40 Hz)
    with a soft mechanical hum. Loopable bed, felt more than heard."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    fire = 0.55 + 0.45 * np.sin(2 * np.pi * 1.6 * t) ** 8
    low = band(noise(n, "brown", rng), 25, 140) * fire
    hum = (np.sin(2 * np.pi * 47 * t) + 0.4 * np.sin(2 * np.pi * 94 * t)) * 0.25
    mech = band(noise(n, "pink", rng), 300, 1200) * 0.08 * fire
    x = low + hum + mech
    return normalize(stereo(x.astype(np.float32), band(noise(n, "brown", rng), 25, 140) * fire + hum + mech), -3), \
        {"peak": 0.0, "loop": True}


def excavator(dur=6.0, seed=62):
    """Excavator or dredger at work: diesel chug, a rising hydraulic whine on each dig, a gravel scrape at the end
    of the stroke. Original synthesis; no samples."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    chug = band(noise(n, "brown", rng), 40, 260) * (0.6 + 0.4 * np.sin(2 * np.pi * 9.5 * t) ** 2)
    cyc = (t % 2.4) / 2.4                               # one dig every 2.4 s
    whine_f = 420 + 260 * np.clip(cyc / 0.5, 0, 1)
    whine = np.sin(2 * np.pi * np.cumsum(whine_f) / SR) * np.clip(np.sin(np.pi * np.clip(cyc / 0.55, 0, 1)), 0, 1) * 0.12
    scrape = band(noise(n, "pink", rng), 800, 5000) * np.clip(np.sin(np.pi * np.clip((cyc - 0.6) / 0.25, 0, 1)), 0, 1) * 0.35
    x = chug + whine + scrape
    e = np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.4)
    return normalize(stereo((x * e).astype(np.float32), pan=0.2), -3), {"peak": 0.0, "loop": True}


def pulse(dur=10.0, bpm=56, seed=63):
    """Soft cinematic pulse: rounded low thuds at a slow heartbeat tempo, no click, no tension cliché."""
    n, rng = _n(dur), _rng(seed)
    out = np.zeros(n, np.float32)
    k = _n(0.6)
    tt = _t(k)
    hit = (np.sin(2 * np.pi * np.cumsum(48 + 22 * np.exp(-tt / 0.05)) / SR) * np.exp(-tt / 0.16)).astype(np.float32)
    per = 60 / bpm
    t0 = 0.1
    while t0 < dur:
        i = int(t0 * SR)
        m = min(k, n - i)
        out[i:i + m] += hit[:m]
        t0 += per
    return normalize(stereo(out), -3), {"peak": 0.1, "loop": True}


def nav_ping(dur=1.6, seed=60):
    """Navigation-app guidance tone: soft E5-A5 sine pings that stop dead on the last one (EP.004: the dot freezes).
    No release on the last note: the cut IS the effect."""
    n = _n(dur)
    t = _t(n)
    out = np.zeros(n, np.float32)
    for at, f0 in ((0.0, 659.3), (0.42, 880.0), (0.84, 659.3), (1.26, 880.0)):
        i = int(at * SR)
        m = n - i
        tt = t[:m]
        out[i:] += (np.sin(2 * np.pi * f0 * tt) + 0.25 * np.sin(4 * np.pi * f0 * tt)) * np.exp(-tt / 0.18) * np.minimum(1, tt / 0.004)
    return normalize(stereo(out), -6), {"peak": 0.0}


def signal(dur=0.5, seed=61):
    """A satellite time signal arriving: a short airy blip with a faint high sine (data, not a beep)."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    x = band(noise(n, "white", rng), 2500, 9000) * np.exp(-t / 0.05) * 0.6 + np.sin(2 * np.pi * 1760 * t) * np.exp(-t / 0.07) * 0.35
    return normalize(stereo(x.astype(np.float32), pan=0.2), -8), {"peak": 0.0}


SOUNDS = dict(g.GENERATORS)
SOUNDS.update(horn=horn, stamp=stamp, pop=pop, clank=clank, buzz=buzz, tick=tick, drop=drop, slide=slide, pen=pen,
              crowd=crowd, sting=sting, ship_engine=ship_engine, excavator=excavator, pulse=pulse, ding=ding,
              nav_ping=nav_ping, signal=signal)
SOUNDS.update(nfqsound.SOUNDS)   # NFQ sonic logo and outro soundtrack (tools/nfqsound.py)


def make(name: str, dur: float | None = None):
    fn = SOUNDS[name]
    a, meta = fn(dur) if dur else fn()
    return a.astype(np.float32), meta
