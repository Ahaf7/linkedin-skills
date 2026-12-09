"""Procedural sound effects for the five films (numpy only, 48 kHz stereo).

No music and no voices: only machines, objects, water, air and rooms. Each function
returns a float32 array [n, 2]. Built on the helpers of ofouol/sfxgen.py.
"""
import numpy as np

from ofouol.sfxgen import SR, band, noise, normalize, stereo, smooth_noise, loopify, _rng, _n  # noqa: F401
from ofouol import sfxgen as G


def _t(n):
    return np.arange(n) / SR


def _decay(n, tau):
    return np.exp(-_t(n) / tau).astype(np.float32)


def _place(out, ev, t):
    i = int(t * SR)
    j = min(len(out), i + len(ev))
    if 0 <= i < len(out):
        out[i:j] += ev[: j - i]


def _sine_partials(n, freqs, taus, amps):
    t = _t(n)
    x = np.zeros(n, np.float32)
    for f, tau, a in zip(freqs, taus, amps):
        x += a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    return x


# ------------------------------------------------------------ clicks and mechanics
def click(seed=1, bright=1.0):
    rng = _rng(seed)
    n = _n(0.06)
    x = band(noise(n, "white", rng), 1800 * bright, 9000) * _decay(n, 0.004)
    x += _sine_partials(n, [1400 * bright, 3100 * bright], [0.008, 0.004], [0.3, 0.15])
    return normalize(stereo(x), -3)


def switch(seed=2):
    rng = _rng(seed)
    n = _n(0.12)
    x = band(noise(n, "white", rng), 900, 7000) * _decay(n, 0.006)
    x += band(noise(n, "brown", rng), 60, 400) * _decay(n, 0.02) * 0.8
    return normalize(stereo(x), -4)


def lock_click(seed=3):
    rng = _rng(seed)
    n = _n(0.35)
    out = np.zeros(n, np.float32)
    for k, (dt, a) in enumerate(((0.0, 0.6), (0.045, 1.0), (0.11, 0.5))):
        m = _n(0.08)
        ev = band(noise(m, "white", rng), 1500, 8000) * _decay(m, 0.006) * a
        ev += _sine_partials(m, [2300 + 300 * k, 4700], [0.012, 0.006], [0.25 * a, 0.1 * a])
        _place(out, ev, dt)
    m = _n(0.25)
    _place(out, band(noise(m, "brown", rng), 50, 300) * _decay(m, 0.04) * 0.9, 0.045)
    return normalize(stereo(out), -3)


def lock_turn(seed=4, back=False):
    """Key turning: ratchet then a clack. back=True is the same turn reversed in time."""
    rng = _rng(seed)
    n = _n(0.55)
    out = np.zeros(n, np.float32)
    for i in range(7):
        m = _n(0.03)
        _place(out, band(noise(m, "white", rng), 2500, 9000) * _decay(m, 0.003) * (0.25 + 0.04 * i), 0.03 + i * 0.035)
    m = _n(0.3)
    _place(out, band(noise(m, "white", rng), 1200, 6000) * _decay(m, 0.01) + band(noise(m, "brown", rng), 50, 260) * _decay(m, 0.05), 0.3)
    if back:
        out = out[::-1].copy()
    return normalize(stereo(out), -3)


def chain(seed=5):
    rng = _rng(seed)
    n = _n(0.9)
    out = np.zeros(n, np.float32)
    for i in range(9):
        m = _n(0.25)
        f = rng.uniform(3200, 6400)
        ev = _sine_partials(m, [f, f * 1.47, f * 2.13], [0.05, 0.03, 0.02], [0.4, 0.25, 0.15])
        ev += band(noise(m, "white", rng), 3000, 10000) * _decay(m, 0.004) * 0.6
        _place(out, ev * rng.uniform(0.4, 1.0), 0.02 + i * rng.uniform(0.03, 0.08))
    return normalize(stereo(out, pan=0.1), -4)


def car_chirp(seed=6):
    n = _n(0.45)
    t = _t(n)
    x = np.zeros(n, np.float32)
    for t0 in (0.0, 0.16):
        m = (t >= t0) & (t < t0 + 0.07)
        x[m] += np.sign(np.sin(2 * np.pi * 2350 * t[m])) * 0.4
    x = band(x, 600, 6000) * (0.6 + 0.4 * np.exp(-t / 0.3))
    return normalize(stereo(x, pan=-0.3), -6)


def hum(dur=10.0, seed=7):
    n = _n(dur)
    t = _t(n)
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((100, 0.5), (200, 0.25), (300, 0.12), (50, 0.4)))
    x = x * (0.9 + 0.1 * smooth_noise(n, 0.5, _rng(seed)))
    x += band(noise(n, "pink", _rng(seed)), 200, 2000) * 0.05
    return normalize(stereo(x.astype(np.float32)), -12)


def hum_off(seed=8):
    n = _n(1.4)
    t = _t(n)
    f = 100 * np.exp(-t / 0.6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) * 0.5 + np.sin(2 * ph) * 0.2) * np.exp(-t / 0.35)
    x[:_n(0.02)] += band(noise(_n(0.02), "white", _rng(seed)), 1000, 6000) * 0.5
    return normalize(stereo(x.astype(np.float32)), -6)


def vibrate(dur=2.2, seed=9):
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    gate = ((t % 0.75) < 0.42).astype(np.float32)
    gate = np.convolve(gate, np.ones(240) / 240, "same")
    buzz = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.4 + np.sin(2 * np.pi * 344 * t) * 0.2
    rattle = band(noise(n, "white", rng), 800, 4000) * 0.25 * (np.sin(2 * np.pi * 172 * t) > 0.6)
    x = band((buzz + rattle) * gate, 90, 3000)
    return normalize(stereo(x.astype(np.float32)), -6)


def tone(freq=880, dur=0.5, seed=10):
    """A single soft interface blip (not a melody)."""
    n = _n(dur)
    t = _t(n)
    x = np.sin(2 * np.pi * freq * t) * np.exp(-t / (dur / 4)) * (1 - np.exp(-t / 0.004))
    x += np.sin(2 * np.pi * freq * 2.01 * t) * np.exp(-t / (dur / 8)) * 0.15
    return normalize(stereo(x.astype(np.float32)), -10)


def blip(seed=0):
    return tone(1180 + 60 * (seed % 5), 0.35)


def door_creak(dur=1.8, seed=11):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    t, k = 0.05, 0
    while t < dur - 0.05:
        rate = 38 + 30 * np.sin(t * 2.3) + rng.uniform(-6, 6)
        m = _n(0.02)
        _place(out, _sine_partials(m, [420, 980, 1650], [0.004, 0.003, 0.002], [0.6, 0.35, 0.2]), t)
        t += 1 / max(12, rate)
    env = np.minimum(1, _t(n) / 0.2) * np.minimum(1, (dur - _t(n)) / 0.3)
    out = band(out * env, 150, 4000)
    return normalize(stereo(out), -6)


# ------------------------------------------------------------ cinema (film 1)
def projector(dur=12.0, seed=12):
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    motor = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f, a in ((48, 0.5), (96, 0.3), (144, 0.12)))
    motor = motor * (0.85 + 0.15 * smooth_noise(n, 0.7, rng))
    clatter = np.zeros(n, np.float32)
    m = _n(0.012)
    ev = band(noise(m, "white", rng), 1500, 7000) * _decay(m, 0.002)
    for i in range(int(dur * 24)):
        _place(clatter, ev * rng.uniform(0.5, 1.0), i / 24 + rng.uniform(-0.002, 0.002))
    whir = band(noise(n, "pink", rng), 300, 2500) * 0.12
    x = motor * 0.35 + clatter * 0.6 + whir
    return normalize(loopify(stereo(x.astype(np.float32)), 0.5), -10)


def projector_start(seed=13):
    rng = _rng(seed)
    n = _n(2.5)
    out = np.zeros(n, np.float32)
    m = _n(0.012)
    ev = band(noise(m, "white", rng), 1500, 7000) * _decay(m, 0.002)
    t = 0.05
    while t < 2.4:
        rate = 4 + 20 * min(1, t / 1.6)
        _place(out, ev, t)
        t += 1 / rate
    tt = _t(n)
    f = 10 + 38 * np.minimum(1, tt / 1.6)
    out += np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * np.minimum(1, tt / 0.8)
    return normalize(stereo(out.astype(np.float32)), -8)


def projector_stop(seed=14):
    return projector_start(seed)[::-1].copy()


def snip(seed=15):
    rng = _rng(seed)
    n = _n(0.4)
    out = np.zeros(n, np.float32)
    m = _n(0.18)
    scrape = band(noise(m, "white", rng), 3000, 11000) * np.linspace(0.2, 1, m) * 0.4
    _place(out, scrape, 0.0)
    _place(out, click(seed, 1.3)[:, 0], 0.17)
    return normalize(stereo(out), -3)


def tape(seed=16):
    rng = _rng(seed)
    n = _n(0.5)
    x = band(noise(n, "white", rng), 1200, 9000) * (rng.random(n) > 0.6) * np.sin(np.pi * _t(n) / 0.5)
    return normalize(stereo(x.astype(np.float32)), -6)


def reel(dur=6.0, seed=17):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    m = _n(0.02)
    ev = band(noise(m, "white", rng), 900, 5000) * _decay(m, 0.004)
    for i in range(int(dur * 9)):
        _place(out, ev * rng.uniform(0.3, 0.6), i / 9)
    out += band(noise(n, "pink", rng), 200, 1500) * 0.15 * (0.8 + 0.2 * smooth_noise(n, 9, rng))
    return normalize(loopify(stereo(out), 0.3), -10)


def rewind(dur=2.5, seed=18, stutter=False):
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    f = 300 + 2400 * (t / dur) ** 1.5
    car = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = band(noise(n, "white", rng), 800, 6000) * (0.5 + 0.5 * car) * 0.6 + car * 0.15
    if stutter:
        g = np.ones(n, np.float32)
        for k in range(4):
            a = int(rng.uniform(0.2, 0.9) * n)
            g[a:a + _n(0.09)] = 0.05
        g = np.convolve(g, np.ones(200) / 200, "same")
        x = x * g
    x = x * np.minimum(1, t / 0.1) * np.minimum(1, (dur - t) / 0.08)
    return normalize(stereo(x.astype(np.float32)), -6)


def leader_beep(seed=19):
    """The 2-pop of a film leader: one short 1 kHz pop."""
    return tone(1000, 0.08)


# ------------------------------------------------------------ water (films 2 and 5)
def underwater(dur=20.0, seed=20):
    rng = _rng(seed)
    n = _n(dur)
    x = band(noise(n, "brown", rng), 20, 320) * (0.8 + 0.2 * smooth_noise(n, 0.2, rng))
    out = np.zeros(n, np.float32)
    for i in range(int(dur * 1.5)):
        b = bubble(int(rng.integers(1e6)))[:, 0] * rng.uniform(0.05, 0.25)
        _place(out, band(b, 100, 1800), rng.uniform(0, dur))
    return normalize(loopify(stereo(x + out), 1.0), -10)


def bubble(seed=21):
    rng = _rng(seed)
    n = _n(0.08)
    t = _t(n)
    f0 = rng.uniform(500, 1400)
    f = f0 * (1 + 2.5 * t / 0.08)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.02)
    return normalize(stereo(x.astype(np.float32)), -6)


def bubbles(dur=2.0, seed=22):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    for i in range(int(dur * 7)):
        _place(out, bubble(int(rng.integers(1e6)))[:, 0] * rng.uniform(0.3, 1.0), rng.uniform(0, dur - 0.1))
    return normalize(stereo(out), -6)


def plop(seed=23):
    rng = _rng(seed)
    n = _n(0.5)
    t = _t(n)
    f = 900 * (1 + 1.8 * np.minimum(1, t / 0.035))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
    x += band(noise(n, "white", rng), 2000, 9000) * np.exp(-t / 0.015) * 0.4
    return normalize(stereo(x.astype(np.float32)), -3)


def drop_ring(seed=24):
    """Amplified drop in a glass: plop plus a long glass resonance."""
    n = _n(3.0)
    x = np.zeros(n, np.float32)
    _place(x, plop(seed)[:, 0], 0)
    x += _sine_partials(n, [1870, 4220, 6930, 9120], [1.1, 0.7, 0.4, 0.25], [0.12, 0.07, 0.04, 0.02])
    return normalize(stereo(x), -3)


def glass_ring(dur=3.5, seed=25):
    n = _n(dur)
    x = _sine_partials(n, [1870, 4220, 6930], [1.2, 0.8, 0.5], [0.3, 0.16, 0.08]) * (1 - np.exp(-_t(n) / 0.003))
    return normalize(stereo(x), -6)


def ink(dur=6.0, seed=26):
    """Soft breath of ink spreading: pink noise swelling."""
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    e = np.sin(np.pi * np.minimum(1, t / dur)) ** 1.5
    x = band(noise(n, "pink", rng), 120, 2400) * e * (0.7 + 0.3 * smooth_noise(n, 0.7, rng))
    return normalize(stereo(x.astype(np.float32), band(noise(n, "pink", rng), 120, 2400) * e), -8)


def reel_tick(dur=2.0, seed=27):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    m = _n(0.015)
    ev = band(noise(m, "white", rng), 2500, 9000) * _decay(m, 0.002)
    t = 0.0
    while t < dur:
        _place(out, ev * rng.uniform(0.5, 1), t)
        t += rng.uniform(0.035, 0.06)
    return normalize(stereo(out), -6)


def cast(seed=28):
    """Line cast: thin swish, then a plop of the bait."""
    n = _n(1.6)
    x = np.zeros((n, 2), np.float32)
    sw = G.swish(0.55, 2500, 11000, seed=seed)[0]
    x[: len(sw)] += sw * 0.8
    p = plop(seed)
    i = _n(1.0)
    x[i:i + len(p)] += p[: n - i] * 0.6
    return normalize(x, -3)


def birds(dur=20.0, seed=29, density=0.8):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros((n, 2), np.float32)
    t = rng.uniform(0, 1)
    while t < dur - 0.5:
        k = int(rng.integers(2, 5))
        base = rng.uniform(2600, 5200)
        pan = rng.uniform(-0.8, 0.8)
        for j in range(k):
            m = _n(rng.uniform(0.04, 0.11))
            tt = _t(m)
            f = base * (1 + rng.uniform(-0.25, 0.35) * tt / tt[-1])
            ch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2 * rng.uniform(0.3, 1)
            _place(out[:, 0], ch * (1 - pan) * 0.5, t + j * rng.uniform(0.08, 0.16))
            _place(out[:, 1], ch * (1 + pan) * 0.5, t + j * rng.uniform(0.08, 0.16))
        t += rng.exponential(1.6 / density)
    out = np.stack([band(out[:, c], 1500, 9000) for c in range(2)], 1)
    return normalize(out, -10)


# ------------------------------------------------------------ cloth and thread (film 3)
def loom_beat(seed=30):
    rng = _rng(seed)
    n = _n(0.5)
    x = _sine_partials(n, [110, 230], [0.06, 0.03], [0.8, 0.3])
    x += band(noise(n, "white", rng), 600, 4000) * _decay(n, 0.008) * 0.5
    return normalize(stereo(x), -3)


def creak(dur=1.2, seed=31):
    """Thread pulled taut: stick-slip pulses rising in rate."""
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    t = 0.02
    while t < dur - 0.02:
        rate = 40 + 120 * (t / dur) + rng.uniform(-8, 8)
        m = _n(0.01)
        _place(out, _sine_partials(m, [1900, 3300], [0.002, 0.0015], [0.6, 0.3]), t)
        t += 1 / rate
    out *= np.minimum(1, _t(n) / 0.15) * np.minimum(1, (dur - _t(n)) / 0.1)
    return normalize(stereo(out), -6)


def thread_hum(dur=4.0, seed=32):
    """A taut string in the wind: faint pitched whistle that wavers."""
    rng = _rng(seed)
    n = _n(dur)
    f = 610 * (1 + 0.01 * smooth_noise(n, 1.5, rng))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * smooth_noise(n, 0.6, rng)) * 0.3
    x += band(noise(n, "pink", rng), 400, 1400) * 0.2
    return normalize(stereo(x.astype(np.float32)), -12)


def flap(dur=4.0, seed=33, violent=1.0):
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    t = 0.0
    while t < dur:
        m = _n(rng.uniform(0.04, 0.12))
        ev = band(noise(m, "pink", rng), 150, 3500) * np.sin(np.pi * _t(m) / (m / SR)) ** 2
        _place(out, ev * rng.uniform(0.3, 1) * violent, t)
        t += rng.uniform(0.06, 0.22) / violent
    return normalize(stereo(out), -6)


def tear(seed=34):
    rng = _rng(seed)
    n = _n(1.0)
    t = _t(n)
    dens = 0.2 + 0.7 * t
    x = band(noise(n, "white", rng), 400, 6000) * (rng.random(n) < dens * 0.3) * np.sin(np.pi * t)
    x = band(x, 300, 7000)
    return normalize(stereo(x.astype(np.float32)), -4)


def send(seed=35):
    """Message sent: a soft rising swish."""
    sw = G.swish(0.3, 1500, 9000, peak=0.7, seed=seed)[0]
    return normalize(sw, -6)


# ------------------------------------------------------------ rooms
def office(dur=20.0, seed=36):
    rng = _rng(seed)
    n = _n(dur)
    base = np.stack([band(noise(n, "pink", rng), 80, 1500) for _ in range(2)], 1) * 0.5
    out = np.zeros(n, np.float32)
    m = _n(0.02)
    ev = band(noise(m, "white", rng), 2000, 8000) * _decay(m, 0.003)
    t = 0.3
    while t < dur - 0.1:
        for k in range(int(rng.integers(3, 9))):
            _place(out, ev * rng.uniform(0.05, 0.15), t + k * rng.uniform(0.08, 0.14))
        t += rng.exponential(2.5)
    return normalize(loopify(base + stereo(out, pan=0.3), 1.0), -14)


def city_far(dur=20.0, seed=37):
    rng = _rng(seed)
    n = _n(dur)
    x = np.stack([band(noise(n, "brown", rng), 30, 600) for _ in range(2)], 1) * (0.8 + 0.2 * smooth_noise(n, 0.1, rng))[:, None]
    for i in range(int(dur / 6)):
        sw = G.whoosh(2.5, peak=0.5, sub=0.3, seed=int(rng.integers(1e6)))[0] * 0.15
        i0 = int(rng.uniform(0, max(1, dur - 3)) * SR)
        x[i0:i0 + len(sw)] += sw[: n - i0]
    return normalize(loopify(x.astype(np.float32), 1.0), -12)


def low_hit(seed=38):
    return G.impact_soft(1.6, 60, 34, seed=seed)[0]


def pulse(dur=8.0, seed=39, bpm=56):
    return G.heartbeat(dur, bpm, seed=seed)[0]


# ============================================================ 2026 motion-graphics films (PROMPT.md 6.3)
# All non-musical: mechanisms, paper, water, glass taps (inharmonic, short), air and breath.

def thermal_print(dur=2.0, seed=40, rate=38.0):
    """Thermal receipt printer: stepper chirps at `rate` steps/s over a soft motor bed."""
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    t = 0.0
    m = _n(0.012)
    while t < dur:
        ev = band(noise(m, "white", rng), 2500, 9000) * _decay(m, 0.0025) * rng.uniform(0.5, 0.9)
        ev += band(noise(m, "white", rng), 500, 1600) * _decay(m, 0.004) * 0.5
        _place(out, ev, t)
        t += 1.0 / rate * rng.uniform(0.92, 1.08)
    motor = band(noise(n, "pink", rng), 140, 700) * 0.12 * (0.8 + 0.2 * smooth_noise(n, 3.0, rng))
    out += motor
    fi, fo = _n(0.03), _n(0.06)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    return normalize(stereo(out), -8)


def print_line(seed=41):
    """One printed line: 0.55 s burst of the printer."""
    return thermal_print(0.55, seed, rate=46.0)


def paper_cut(seed=42):
    """Receipt torn on the serrated edge."""
    rng = _rng(seed)
    n = _n(0.45)
    t = _t(n)
    x = band(noise(n, "white", rng), 900, 7000) * (rng.random(n) < (0.15 + 0.8 * t / 0.45)) * np.sin(np.pi * t / 0.45)
    return normalize(stereo(band(x, 700, 8000).astype(np.float32)), -5)


def stamp(seed=43):
    """Rubber stamp on paper over a table: low thump + paper slap."""
    rng = _rng(seed)
    n = _n(0.7)
    t = _t(n)
    thump = band(noise(n, "brown", rng), 40, 260) * np.exp(-t / 0.06) * 1.4
    slap = band(noise(n, "white", rng), 800, 6000) * np.exp(-t / 0.012) * 0.7
    return normalize(stereo((thump + slap).astype(np.float32)), -2)


def tap(seed=44):
    """A soft fingertip tap on glass (non-tonal)."""
    rng = _rng(seed)
    n = _n(0.09)
    x = band(noise(n, "white", rng), 1500, 7000) * _decay(n, 0.006) + band(noise(n, "brown", rng), 80, 500) * _decay(n, 0.012) * 0.6
    return normalize(stereo(x.astype(np.float32)), -6)


def notif(seed=45):
    """Message arrives: a tiny haptic tick + filtered pop (no pitch)."""
    rng = _rng(seed)
    n = _n(0.22)
    t = _t(n)
    pop = band(noise(n, "white", rng), 1800 + 300 * (seed % 4), 4200 + 300 * (seed % 3)) * np.exp(-t / 0.02)
    buzz = band(noise(n, "white", rng), 120, 400) * ((t < 0.09) * (np.sin(2 * np.pi * 55 * t) > 0)) * 0.5
    return normalize(stereo((pop + buzz).astype(np.float32)), -6)


def notif_storm(dur=4.0, seed=46, start_rate=2.0, end_rate=40.0):
    """Notifications multiplying exponentially (send → 3 → 9 → 27 ...)."""
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros((n, 2), np.float32)
    t = 0.0
    k = 0
    while t < dur:
        ev = notif(seed + k)
        pan = rng.uniform(-0.9, 0.9)
        g = rng.uniform(0.35, 0.9)
        i = int(t * SR)
        j = min(n, i + len(ev))
        out[i:j, 0] += ev[: j - i, 0] * g * (1 - max(0, pan))
        out[i:j, 1] += ev[: j - i, 1] * g * (1 + min(0, pan))
        r = start_rate * (end_rate / start_rate) ** (t / dur)
        t += rng.exponential(1.0 / r)
        k += 1
    out += stereo(band(noise(n, "pink", rng), 200, 3000)) * 0.08 * (_t(n) / dur)[:, None] ** 2
    return normalize(out, -4)


def fridge_die(seed=47):
    """A pharmacy fridge compressor clunks and winds down to nothing."""
    rng = _rng(seed)
    n = _n(3.2)
    t = _t(n)
    f = 50 * np.exp(-t / 1.1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    rumble = band(noise(n, "brown", rng), 30, 220) * np.exp(-t / 0.9) * 0.6
    x = (np.sin(ph) * 0.35 + np.sin(2.02 * ph) * 0.15) * np.exp(-t / 0.8) + rumble
    clunk = band(noise(_n(0.15), "brown", rng), 50, 600) * _decay(_n(0.15), 0.03)
    _place(x, clunk * 1.2, 0.0)
    return normalize(stereo(x.astype(np.float32)), -6)


def fridge_hum(dur=10.0, seed=48):
    """Steady cold-room hum: mostly filtered noise with a faint mains rumble."""
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    x = band(noise(n, "pink", rng), 60, 900) * 0.6 + np.sin(2 * np.pi * 50 * t) * 0.12 + np.sin(2 * np.pi * 100 * t) * 0.05
    x *= 0.9 + 0.1 * smooth_noise(n, 0.3, rng)
    return normalize(stereo(x.astype(np.float32)), -14)


def buzzer(dur=1.6, seed=49):
    """Temperature alarm: rough gated buzz (noise based, not a melody)."""
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    gate = ((t % 0.4) < 0.22).astype(np.float32)
    gate = np.convolve(gate, np.ones(200) / 200, "same")
    rough = band(noise(n, "white", rng), 700, 2600) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 60 * t)))
    return normalize(stereo((rough * gate).astype(np.float32)), -8)


def pen_tick(seed=50):
    """Quick careless check mark with a ball pen."""
    rng = _rng(seed)
    n = _n(0.25)
    t = _t(n)
    e = np.where(t < 0.06, t / 0.06, np.exp(-(t - 0.06) / 0.05))
    x = band(noise(n, "white", rng), 1800, 8000) * e * (0.6 + 0.4 * rng.random(n))
    return normalize(stereo(x.astype(np.float32)), -8)


def signature(dur=1.3, seed=51):
    """A signature: a continuous scratch with loops and lifts."""
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    speed = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 3.1 * t + 0.6 * np.sin(2 * np.pi * 1.3 * t)))
    lift = (smooth_noise(n, 5.0, rng) > -0.6).astype(np.float32)
    lift = np.convolve(lift, np.ones(300) / 300, "same")
    x = band(noise(n, "white", rng), 1500, 9000) * speed * lift
    x *= np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.08)
    return normalize(stereo(x.astype(np.float32)), -7)


def paper_slide(seed=52):
    """An envelope slid across a desk."""
    rng = _rng(seed)
    n = _n(0.8)
    t = _t(n)
    e = np.sin(np.pi * np.clip(t / 0.75, 0, 1)) ** 1.5
    x = band(noise(n, "pink", rng), 300, 5000) * e
    return normalize(stereo(x.astype(np.float32)), -8)


def metal_strain(dur=1.6, seed=53):
    """A metal chain under load: low inharmonic stick-slip groans."""
    rng = _rng(seed)
    n = _n(dur)
    out = np.zeros(n, np.float32)
    t = 0.02
    while t < dur - 0.02:
        rate = 18 + 40 * (t / dur) + rng.uniform(-4, 4)
        m = _n(0.03)
        _place(out, _sine_partials(m, [310, 733, 1290], [0.012, 0.008, 0.005], [0.5, 0.3, 0.2]) * rng.uniform(0.5, 1), t)
        t += 1 / rate
    out *= np.minimum(1, _t(n) / 0.3) * np.minimum(1, (dur - _t(n)) / 0.15)
    out += band(noise(n, "brown", rng), 40, 200) * 0.15
    return normalize(stereo(out), -6)


def metal_snap(seed=54):
    """A link snapping: crack, short inharmonic ring, pieces hitting the floor."""
    rng = _rng(seed)
    n = _n(2.2)
    x = np.zeros(n, np.float32)
    m = _n(0.05)
    _place(x, band(noise(m, "white", rng), 1200, 12000) * _decay(m, 0.006) * 1.4, 0.0)
    _place(x, _sine_partials(_n(0.9), [1473, 2911, 4380, 5960], [0.22, 0.15, 0.1, 0.06], [0.25, 0.18, 0.1, 0.06]), 0.0)
    _place(x, band(noise(_n(0.3), "brown", rng), 40, 300) * _decay(_n(0.3), 0.06), 0.0)
    for k, dt in enumerate((0.42, 0.61, 0.74, 0.86, 0.95)):
        m = _n(0.12)
        ev = _sine_partials(m, [2100 + 400 * k, 5300 - 300 * k], [0.03, 0.02], [0.2, 0.1]) * (0.8 - 0.12 * k)
        ev += band(noise(m, "white", rng), 1500, 9000) * _decay(m, 0.004) * 0.4
        _place(x, ev, dt)
    return normalize(stereo(x), -2)


def reverse_swell(dur=1.6, seed=55):
    """Reversed air swell (sucks back into silence)."""
    rng = _rng(seed)
    n = _n(dur)
    t = _t(n)
    x = band(noise(n, "pink", rng), 150, 5000) * np.exp(-(dur - t) / (dur / 3.5))
    x *= np.minimum(1, (dur - t) / 0.04)
    return normalize(stereo(x.astype(np.float32)), -6)


def glass_tap(seed=56):
    """A dry glass tap: very short inharmonic ring (no sustained pitch)."""
    rng = _rng(seed)
    n = _n(0.5)
    base = 2210 + 170 * (seed % 5)
    x = _sine_partials(n, [base, base * 2.32, base * 4.25], [0.07, 0.04, 0.02], [0.35, 0.2, 0.1])
    x += band(noise(n, "white", rng), 3000, 11000) * _decay(n, 0.003) * 0.5
    return normalize(stereo(x), -8)


def drip(seed=57):
    """One drop into still water, close and soft."""
    rng = _rng(seed)
    n = _n(0.7)
    t = _t(n)
    f = 1100 * (1 + 1.4 * np.minimum(1, t / 0.03))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.035) * 0.8
    x += band(noise(n, "white", rng), 1500, 8000) * np.exp(-t / 0.01) * 0.35
    x += band(noise(n, "brown", rng), 50, 300) * np.exp(-t / 0.08) * 0.5
    return normalize(stereo(x.astype(np.float32)), -3)


def water_room(dur=10.0, seed=58):
    """Faint still-water room: soft filtered noise with tiny movements."""
    rng = _rng(seed)
    n = _n(dur)
    x = band(noise(n, "pink", rng), 120, 1600) * (0.7 + 0.3 * smooth_noise(n, 0.4, rng))
    y = band(noise(n, "pink", rng), 120, 1600) * (0.7 + 0.3 * smooth_noise(n, 0.4, rng))
    return normalize(np.stack([x, y], 1).astype(np.float32), -18)


def scan_tick(seed=59):
    """Scanner passing a station: a dry electronic tick (noise)."""
    rng = _rng(seed)
    n = _n(0.08)
    x = band(noise(n, "white", rng), 3000, 9000) * _decay(n, 0.004)
    return normalize(stereo(x.astype(np.float32)), -9)


def night_air(dur=10.0, seed=60):
    """Night city far away: low wind and distant traffic wash."""
    rng = _rng(seed)
    n = _n(dur)
    x = band(noise(n, "brown", rng), 40, 400) * (0.8 + 0.2 * smooth_noise(n, 0.2, rng))
    y = band(noise(n, "brown", rng), 40, 400) * (0.8 + 0.2 * smooth_noise(n, 0.2, rng))
    return normalize(np.stack([x, y], 1).astype(np.float32), -16)


def door_knock(seed=61):
    """Two knocks on a wooden door, close."""
    rng = _rng(seed)
    n = _n(0.9)
    x = np.zeros(n, np.float32)
    for dt, a in ((0.0, 1.0), (0.21, 0.85)):
        m = _n(0.18)
        ev = band(noise(m, "brown", rng), 70, 600) * _decay(m, 0.03) + band(noise(m, "white", rng), 600, 3000) * _decay(m, 0.008) * 0.4
        _place(x, ev * a, dt)
    return normalize(stereo(x), -3)


def lock_close(seed=62):
    """A heavy lock bolt sliding shut."""
    rng = _rng(seed)
    n = _n(0.6)
    t = _t(n)
    slide = band(noise(n, "white", rng), 800, 5000) * np.clip(t / 0.15, 0, 1) * (t < 0.2) * 0.5
    x = slide.astype(np.float32)
    m = _n(0.3)
    _place(x, band(noise(m, "brown", rng), 60, 900) * _decay(m, 0.04) * 1.2, 0.2)
    _place(x, band(noise(_n(0.05), "white", rng), 2000, 9000) * _decay(_n(0.05), 0.004), 0.2)
    return normalize(stereo(x), -3)


# ============================================================ accents (2026-12-09: «مؤثرات أكثر وأوضح وتشد الانتباه»)
# Short, bright at the front (phone speakers), still no tones that hold a pitch and no music. Each starts at once, so
# a cue time is the moment of the hit (a rise ends at its cue time + its length: place it at t - 1.4).

def hit(seed=70):
    """Accent for a key word or a reveal: a crack, a knock, a short falling low body and a little room."""
    rng = _rng(seed)
    n = _n(1.0)
    t = _t(n)
    crack = band(noise(n, "white", rng), 2500, 12000) * np.exp(-t / 0.004)
    knock = band(noise(n, "white", rng), 250, 2200) * np.exp(-t / 0.028) * 0.8
    f = 46 + 74 * np.exp(-t / 0.05)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2) * 0.9
    tail = band(noise(n, "pink", rng), 150, 3500) * np.exp(-t / 0.3) * 0.1
    x = (crack + knock + body + tail).astype(np.float32)
    side = band(noise(n, "white", rng), 2500, 12000) * np.exp(-t / 0.006) * 0.35
    return normalize(stereo(x + side, x - side), -1)


def boom(seed=71):
    """The biggest accent (one or two per film): a hit with a long, deep fall and a rumbling tail."""
    rng = _rng(seed)
    n = _n(2.4)
    t = _t(n)
    crack = band(noise(n, "white", rng), 2000, 11000) * np.exp(-t / 0.006)
    thud = band(noise(n, "white", rng), 120, 1500) * np.exp(-t / 0.05)
    f = 32 + 60 * np.exp(-t / 0.12)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.65)
    rumble = band(noise(n, "brown", rng), 25, 220) * np.exp(-t / 0.9) * 0.6
    air = band(noise(n, "pink", rng), 400, 6000) * np.exp(-t / 0.5) * 0.08
    x = (crack + thud + body + rumble + air).astype(np.float32)
    side = band(noise(n, "pink", rng), 400, 6000) * np.exp(-t / 0.5) * 0.06
    return normalize(stereo(x + side, x - side), -1)


def rise(seed=72):
    """A 1.4 s noise rise into a hit (place it at the hit time - 1.4); ends in a 20 ms cut, no pitch."""
    return G.riser(1.4, seed=seed)[0]


def swoosh(seed=73):
    """A fast pass across the frame for a scene change (0.65 s, peak at 0.4 s: place it 0.4 s before the cut)."""
    return G.whoosh(0.65, peak=0.62, sub=0.35, seed=seed)[0]


def swipe(seed=74):
    """A short bright swipe for something that slides in (0.3 s)."""
    return G.swish(0.3, 1500, 11000, 0.5, (-0.8, 0.8), seed=seed)[0]


def pop(seed=75):
    """Something appears (an icon, a word, a card): a short bright snap over a small thump, no pitch."""
    rng = _rng(seed)
    n = _n(0.16)
    t = _t(n)
    snap = band(noise(n, "white", rng), 1200, 7500) * np.exp(-t / 0.009)
    thump = band(noise(n, "brown", rng), 70, 400) * np.exp(-t / 0.025) * 0.9
    return normalize(stereo((snap + thump).astype(np.float32)), -2)


def glitch(seed=76):
    """A digital stutter (a scam, a hack, a broken signal): bursts of band noise, held and chopped, 0.4 s."""
    rng = _rng(seed)
    n = _n(0.42)
    x = np.zeros(n, np.float32)
    i = 0
    while i < n - _n(0.02):
        d = _n(rng.uniform(0.012, 0.045))
        lo = rng.uniform(300, 2500)
        b = band(noise(d, "white", rng), lo, lo * rng.uniform(2.5, 6))
        hold = int(rng.integers(4, 40))                     # sample-and-hold: the "digital" grit
        b = np.repeat(b[::hold], hold)[:d]
        x[i:i + len(b)] += b * rng.uniform(0.5, 1.0)
        i += d + _n(rng.uniform(0.004, 0.03))
    return normalize(stereo(x, np.roll(x, _n(0.004))), -2)
