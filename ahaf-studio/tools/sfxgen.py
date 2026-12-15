"""(Copied from ofouol-studio/ofouol/sfxgen.py, same repository; AHAF additions live in tools/sfx.py.)
Procedural sound library (numpy only, 48 kHz stereo, deterministic).

No music, by identity rule: only air, nature, body and object sounds. Every
generator returns (audio[n, 2] float32, meta) where meta['peak'] is the moment
(seconds) that should land on a cut, and meta['loop'] says the clip loops."""
from __future__ import annotations

import numpy as np

SR = 48000


# ------------------------------------------------------------------ helpers
def _rng(seed):
    return np.random.default_rng(seed)


def _n(dur):
    return max(1, int(round(dur * SR)))


def noise(n, color="white", rng=None):
    rng = rng or _rng(0)
    w = rng.standard_normal(n)
    if color == "white":
        return w.astype(np.float32)
    X = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1] if n > 1 else 1.0
    X /= np.sqrt(f) if color == "pink" else f
    x = np.fft.irfft(X, n)
    return (x / (np.std(x) + 1e-12)).astype(np.float32)


def band(x, lo=None, hi=None, order=2):
    """Zero-phase Butterworth-shaped band filter in the frequency domain."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        with np.errstate(divide="ignore"):
            g /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * g, n).astype(np.float32)


def peak_shape(x, freqs, q=6.0, gain=3.0):
    """Add resonant bumps (formants) at the given frequencies."""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    for fc in freqs:
        bw = fc / q
        g += gain * np.exp(-0.5 * ((f - fc) / bw) ** 2)
    return np.fft.irfft(X * g, n).astype(np.float32)


def env_curve(n, attack, peak_at=None, release=None, power=2.0):
    """Rise to 1 at `peak_at` (fraction), fall to 0 at the end."""
    t = np.linspace(0, 1, n, dtype=np.float32)
    p = peak_at if peak_at is not None else attack
    up = np.clip(t / max(p, 1e-6), 0, 1)
    down = np.clip((1 - t) / max(1 - p, 1e-6), 0, 1)
    e = np.where(t <= p, np.sin(up * np.pi / 2) ** power, down ** power)
    return e.astype(np.float32)


def lfo(n, rates, rng, depth=1.0):
    t = np.arange(n, dtype=np.float32) / SR
    m = np.zeros(n, np.float32)
    for r in rates:
        m += np.sin(2 * np.pi * r * t + rng.uniform(0, 2 * np.pi))
    m /= max(1, len(rates))
    return 1 - depth * 0.5 * (1 - m)        # 1-depth .. 1


def smooth_noise(n, rate, rng):
    """Slow random modulator (0..1) with about `rate` changes per second."""
    k = max(2, int(n / SR * rate) + 2)
    pts = rng.uniform(0, 1, k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    return x.astype(np.float32)


def stereo(a, b=None, pan=None):
    b = a if b is None else b
    if pan is None:
        return np.stack([a, b], 1).astype(np.float32)
    pan = np.broadcast_to(np.asarray(pan, np.float32), a.shape)
    th = (pan + 1) * np.pi / 4
    return np.stack([a * np.cos(th), b * np.sin(th)], 1).astype(np.float32) * np.sqrt(2)


def normalize(x, peak_db=-1.0):
    p = np.max(np.abs(x)) + 1e-12
    return (x * (10 ** (peak_db / 20) / p)).astype(np.float32)


def loopify(x, xfade=1.0):
    """Crossfade the tail into the head so the clip loops without a seam."""
    k = min(_n(xfade), len(x) // 3)
    if k < 2:
        return x
    head, tail = x[:k].copy(), x[-k:]
    w = np.sin(np.linspace(0, np.pi / 2, k))[:, None] if x.ndim == 2 else np.sin(np.linspace(0, np.pi / 2, k))
    out = x[: len(x) - k].copy()
    out[:k] = head * w + tail * np.sqrt(1 - w ** 2)
    return out


def scatter(n, rate, rng, make, pan_spread=0.8, jitter=True):
    """Drop short events (from make(rng) -> mono array) at Poisson times."""
    out = np.zeros((n, 2), np.float32)
    t = 0.0
    while True:
        t += rng.exponential(1 / rate) if jitter else 1 / rate
        i = int(t * SR)
        if i >= n:
            break
        ev = make(rng)
        j = min(n, i + len(ev))
        p = rng.uniform(-pan_spread, pan_spread)
        th = (p + 1) * np.pi / 4
        out[i:j, 0] += ev[: j - i] * np.cos(th)
        out[i:j, 1] += ev[: j - i] * np.sin(th)
    return out


# ------------------------------------------------------------------ transitions
def swish(dur=0.32, lo=1200, hi=9000, peak=0.38, pan=(-0.6, 0.6), seed=1):
    n, rng = _n(dur), _rng(seed)
    e = env_curve(n, 0, peak, power=2.2)
    dark = band(noise(n, "white", rng), lo * 0.5, hi * 0.45)
    bright = band(noise(n, "white", rng), lo, hi)
    x = (dark * (1 - e) + bright * e) * e
    p = np.linspace(pan[0], pan[1], n)
    return normalize(stereo(x, x, p), -3), {"peak": dur * peak}


def whip(dur=0.24, seed=2):
    return swish(dur, 2000, 12000, 0.45, (-0.9, 0.9), seed)


def whoosh(dur=1.1, peak=0.62, sub=0.45, seed=3):
    n, rng = _n(dur), _rng(seed)
    e = env_curve(n, 0, peak, power=1.6)
    p1, p2 = noise(n, "pink", rng), noise(n, "pink", rng)
    dark, bright = band(p1, 80, 900), band(p2, 400, 7500)
    x = (dark * (1 - e) * 0.8 + bright * e) * e
    s = band(noise(n, "brown", rng), 30, 160) * e ** 2 * sub
    pan = np.linspace(-0.45, 0.45, n)
    return normalize(stereo(x + s, band(p2[::-1].copy(), 400, 7500) * e * e + s, pan), -2), {"peak": dur * peak}


def impact_soft(dur=1.4, f0=72, f1=40, seed=4):
    n, rng = _n(dur), _rng(seed)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.08)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.32)
    click = band(noise(n, "white", rng), 2000, 9000) * np.exp(-t / 0.012) * 0.35
    tail = band(noise(n, "brown", rng), 30, 320) * np.exp(-t / 0.7) * 0.5
    x = body + click + tail
    return normalize(stereo(x), -2), {"peak": 0.0}


def riser(dur=3.0, seed=5):
    n, rng = _n(dur), _rng(seed)
    t = np.linspace(0, 1, n, dtype=np.float32)
    e = t ** 2.2
    x = band(noise(n, "pink", rng), 300, 1200) * (1 - t) + band(noise(n, "white", rng), 1500, 11000) * t
    x *= e
    x[-_n(0.02):] *= np.linspace(1, 0, _n(0.02))
    return normalize(stereo(x, x[::-1].copy() * 0.2 + x * 0.8), -3), {"peak": dur}


# ------------------------------------------------------------------ body / attention
def heartbeat(dur=8.0, bpm=60, seed=6):
    n, rng = _n(dur), _rng(seed)
    out = np.zeros(n, np.float32)
    period = 60 / bpm

    def thump(amp, f0):
        m = _n(0.22)
        t = np.arange(m) / SR
        f = 38 + (f0 - 38) * np.exp(-t / 0.05)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
        s += band(noise(m, "brown", rng), 20, 180) * np.exp(-t / 0.05) * 0.4
        return s * amp

    t = 0.05
    while t < dur:
        for off, amp, f0 in ((0.0, 1.0, 62), (0.28 * period ** 0.5 / 1.0, 0.72, 55)):
            i = int((t + off) * SR)
            ev = thump(amp * rng.uniform(0.92, 1.05), f0)
            j = min(n, i + len(ev))
            if i < n:
                out[i:j] += ev[: j - i]
        t += period
    return normalize(stereo(out), -3), {"peak": 0.05, "loop": True}


def heartbeat_slow(dur=9.2, seed=7):
    return heartbeat(dur, 52, seed)


def clock(dur=8.0, bpm=60, seed=8):
    n, rng = _n(dur), _rng(seed)
    out = np.zeros(n, np.float32)
    period, k = 60 / bpm, 0
    t = 0.02
    while t < dur:
        m = _n(0.05)
        tt = np.arange(m) / SR
        base = (1.0 if k % 2 == 0 else 0.86)
        ev = sum(a * np.sin(2 * np.pi * f * base * tt) * np.exp(-tt / d)
                 for f, a, d in ((2900, 1.0, 0.006), (4400, 0.6, 0.004), (6100, 0.35, 0.003)))
        ev = ev + band(noise(m, "white", rng), 3000, 12000) * np.exp(-tt / 0.002) * 0.4
        i = int(t * SR)
        j = min(n, i + m)
        out[i:j] += ev[: j - i] * rng.uniform(0.9, 1.0)
        t += period
        k += 1
    return normalize(stereo(out), -6), {"peak": 0.02, "loop": True}


def breath_in(dur=1.6, seed=9):
    n, rng = _n(dur), _rng(seed)
    x = peak_shape(band(noise(n, "pink", rng), 300, 3200), [1100, 2400], q=4, gain=2.0)
    e = env_curve(n, 0, 0.82, power=1.4)
    return normalize(stereo(x * e), -6), {"peak": dur * 0.82}


def breath_out(dur=1.8, seed=10):
    n, rng = _n(dur), _rng(seed)
    x = peak_shape(band(noise(n, "pink", rng), 200, 2200), [700, 1500], q=4, gain=2.0)
    e = env_curve(n, 0, 0.15, power=1.2)
    return normalize(stereo(x * e), -6), {"peak": dur * 0.15}


def footsteps(dur=8.0, bpm=104, seed=11, run=False):
    n, rng = _n(dur), _rng(seed)
    out = np.zeros((n, 2), np.float32)
    period, k, t = 60 / bpm, 0, 0.05
    while t < dur:
        m = _n(0.12)
        tt = np.arange(m) / SR
        heel = band(noise(m, "white", rng), 60, 700) * np.exp(-tt / (0.018 if run else 0.025))
        sc = np.zeros(m, np.float32)
        d = _n(0.02)
        sc[d:] = band(noise(m - d, "white", rng), 900, 4500) * np.exp(-tt[: m - d] / 0.03) * 0.35
        ev = (heel + sc) * rng.uniform(0.75, 1.0)
        pan = 0.15 if k % 2 else -0.15
        i = int((t + rng.uniform(-0.01, 0.01)) * SR)
        j = min(n, i + m)
        if 0 <= i < n:
            out[i:j] += stereo(ev[: j - i], pan=pan)
        t += period
        k += 1
    return normalize(out, -3), {"peak": 0.05, "loop": True}


def running(dur=6.0, seed=12):
    return footsteps(dur, 168, seed, run=True)


def page_turn(dur=1.1, seed=13):
    n, rng = _n(dur), _rng(seed)
    grains = np.repeat(rng.uniform(0, 1, n // 160 + 1) ** 3, 160)[:n]
    x = band(noise(n, "white", rng), 1500, 7500) * grains * env_curve(n, 0, 0.35, power=1.2)
    return normalize(stereo(x, x, np.linspace(-0.3, 0.3, n)), -4), {"peak": dur * 0.35}


# ------------------------------------------------------------------ nature / ambience (loops)
def wind(dur=24.0, lp=900, gust=(0.05, 0.11, 0.023), seed=14):
    n, rng = _n(dur), _rng(seed)
    chans = []
    for c in range(2):
        base = band(noise(n, "pink", rng), 40, lp) * 0.7 + band(noise(n, "brown", rng), 20, 300) * 0.5
        g = lfo(n, gust, rng, 0.85)
        air = band(noise(n, "pink", rng), 300, lp * 2.6) * (g ** 3) * 0.55
        chans.append((base * (0.35 + 0.65 * g) + air))
    x = np.stack(chans, 1)
    return normalize(loopify(x, 2.0), -6), {"peak": 0.0, "loop": True}


def wind_soft(dur=24.0, seed=15):
    return wind(dur, 750, seed=seed)


def night_wind(dur=24.0, seed=16):
    return wind(dur, 420, (0.03, 0.07, 0.017), seed)


def wind_gust(dur=2.6, seed=17):
    n, rng = _n(dur), _rng(seed)
    e = env_curve(n, 0, 0.45, power=1.5)
    x = band(noise(n, "pink", rng), 120, 1800) * e
    y = band(noise(n, "pink", rng), 120, 1800) * e
    return normalize(stereo(x, y, np.linspace(-0.5, 0.5, n)), -3), {"peak": dur * 0.45}


def rain(dur=20.0, seed=18):
    n, rng = _n(dur), _rng(seed)
    bed = np.stack([band(noise(n, "pink", rng), 500, 9000) for _ in range(2)], 1) * 0.35

    def drop(r):
        m = _n(r.uniform(0.002, 0.007))
        return band(noise(m, "white", r), 2000, 12000) * np.exp(-np.arange(m) / (m / 3)) * r.lognormal(-0.5, 0.6)

    x = bed + scatter(n, 90, rng, drop, 1.0) * 0.5
    return normalize(loopify(x, 1.5), -6), {"peak": 0.0, "loop": True}


def sea(dur=26.0, lp=4200, seed=19):
    n, rng = _n(dur), _rng(seed)
    out = np.zeros((n, 2), np.float32)
    bed = band(noise(n, "brown", rng), 25, 450) * 0.35
    out += stereo(bed, band(noise(n, "brown", rng), 25, 450) * 0.35)
    t = rng.uniform(0, 2)
    while t < dur:
        period = rng.uniform(6.5, 9.5)
        m = _n(period * 1.15)
        e = env_curve(m, 0, 0.32, power=1.8)
        dark = band(noise(m, "pink", rng), 60, 600)
        bright = band(noise(m, "pink", rng), 300, lp)
        w = dark * (1 - e) + bright * e
        w2 = band(noise(m, "pink", rng), 300, lp) * e + dark * (1 - e)
        i = int(t * SR)
        j = min(n, i + m)
        out[i:j] += stereo(w[: j - i] * e[: j - i], w2[: j - i] * e[: j - i]) * rng.uniform(0.7, 1.0)
        t += period * rng.uniform(0.75, 0.95)
    return normalize(loopify(out, 2.5), -6), {"peak": 0.0, "loop": True}


def sea_far(dur=26.0, seed=20):
    a, m = sea(dur, 1400, seed)
    return a, m


def stream(dur=20.0, seed=21, lo=600, hi=2400, rate=140):
    n, rng = _n(dur), _rng(seed)
    am = band(noise(n, "white", rng), None, 14)
    am = 0.55 + 0.45 * np.tanh(am / (np.std(am) + 1e-9))
    bed = np.stack([band(noise(n, "pink", rng), 350, 3800) * am for _ in range(2)], 1) * 0.45

    def bubble(r):
        m = _n(r.uniform(0.008, 0.028))
        t = np.arange(m) / SR
        f0 = r.uniform(lo, hi)
        f = f0 * (1 + 0.35 * t / t[-1])
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (t[-1] / 3)) * r.lognormal(-0.8, 0.5)

    x = bed + scatter(n, rate, rng, bubble, 0.9) * 0.6
    return normalize(loopify(x, 1.5), -6), {"peak": 0.0, "loop": True}


def pour(dur=4.0, seed=22):
    a, m = stream(dur, seed, 380, 900, 260)
    e = env_curve(len(a), 0, 0.15, power=0.6)[:, None]
    return normalize(a * e, -4), {"peak": 0.2}


def fire(dur=20.0, seed=23):
    n, rng = _n(dur), _rng(seed)
    rumble = band(noise(n, "brown", rng), 25, 260) * (0.6 + 0.4 * smooth_noise(n, 1.5, rng))
    hiss = band(noise(n, "pink", rng), 2000, 8000) * 0.06
    out = stereo(rumble + hiss, band(noise(n, "brown", rng), 25, 260) * 0.6 + hiss)

    def crackle(r):
        k = r.integers(1, 6)
        m = _n(0.06)
        ev = np.zeros(m, np.float32)
        for _ in range(k):
            i = r.integers(0, m - _n(0.004))
            L = _n(r.uniform(0.0006, 0.0025))
            ev[i:i + L] += band(noise(L, "white", r), 1500, 11000) * r.lognormal(0, 0.7)
        return ev

    def pop(r):
        m = _n(r.uniform(0.012, 0.03))
        t = np.arange(m) / SR
        return band(noise(m, "white", r), 400, 1800) * np.exp(-t / 0.006) * r.uniform(1.0, 2.2)

    out += scatter(n, 7, rng, crackle, 0.6) * 0.8
    out += scatter(n, 0.6, rng, pop, 0.5) * 0.7
    return normalize(loopify(out, 1.5), -6), {"peak": 0.0, "loop": True}


def crickets(dur=20.0, seed=24, count=3):
    n, rng = _n(dur), _rng(seed)
    out = stereo(band(noise(n, "pink", rng), 80, 2500) * 0.02)
    for c in range(count):
        fc = rng.uniform(4300, 4900)
        pan = rng.uniform(-0.8, 0.8)
        dist = rng.uniform(0.35, 1.0)
        t = rng.uniform(0, 1)
        sig = np.zeros(n, np.float32)
        while t < dur:
            for p in range(rng.integers(2, 5)):
                m = _n(0.018)
                tt = np.arange(m) / SR
                pulse = np.sin(2 * np.pi * fc * tt) * np.sin(np.pi * tt / tt[-1]) ** 2
                i = int((t + p * 0.034) * SR)
                j = min(n, i + m)
                if i < n:
                    sig[i:j] += pulse[: j - i]
            t += rng.uniform(0.8, 1.35)
        out += stereo(sig * dist * 0.5, pan=pan)
    return normalize(loopify(out, 1.0), -8), {"peak": 0.0, "loop": True}


def room_tone(dur=20.0, seed=25):
    n, rng = _n(dur), _rng(seed)
    x = np.stack([band(noise(n, "pink", rng), 60, 3200) for _ in range(2)], 1)
    return normalize(loopify(x, 1.0), -14), {"peak": 0.0, "loop": True}


def stadium_far(dur=24.0, seed=26):
    n, rng = _n(dur), _rng(seed)
    chans = []
    for c in range(2):
        x = np.zeros(n, np.float32)
        for k in range(6):
            layer = peak_shape(band(noise(n, "pink", rng), 180, 2600), [650 + 80 * k, 1150 + 60 * k], q=3, gain=1.5)
            x += layer * (0.5 + 0.5 * smooth_noise(n, 0.4, rng))
        chans.append(band(x, 120, 3000))
    out = np.stack(chans, 1) * (0.6 + 0.4 * smooth_noise(n, 0.12, rng))[:, None]
    return normalize(loopify(out, 2.0), -6), {"peak": 0.0, "loop": True}


def thunder_far(dur=7.0, seed=27):
    n, rng = _n(dur), _rng(seed)
    t = np.arange(n) / SR
    e = (1 - np.exp(-t / 0.15)) * np.exp(-t / 2.2) * (0.6 + 0.4 * smooth_noise(n, 3, rng))
    x = band(noise(n, "brown", rng), 20, 220) * e
    return normalize(stereo(x, band(noise(n, "brown", rng), 20, 220) * e), -3), {"peak": 0.3}


GENERATORS = {k: v for k, v in globals().items()
              if callable(v) and not k.startswith("_") and k not in {
                  "noise", "band", "peak_shape", "env_curve", "lfo", "smooth_noise", "stereo",
                  "normalize", "loopify", "scatter", "annotations"}}
