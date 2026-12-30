"""AHAF sound effects: the copied procedural library (sfxgen.py) plus AHAF additions.

Synthesized with numpy (48 kHz stereo, deterministic), plus RECORDED: real CC0 recordings from freesound.org, fetched on first use
into .cache/sfx (never committed). A new one needs its CC0 page checked and a line in the project's assets.md.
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

# ------------------------------------------------------------------ EP.005: an early-warning control room
def _ticks(n, rng, at, lo=1500, hi=6000, decay=0.006, body=220):
    """Mechanical switch clicks at the given times (s): a bright snap over a small dull body."""
    out, t = np.zeros(n, np.float32), _t(_n(0.12))
    for a, amp in at:
        c = band(noise(len(t), "white", rng), lo, hi) * np.exp(-t / decay) + 0.7 * np.sin(2 * np.pi * body * rng.uniform(.85, 1.15) * t) * np.exp(-t / 0.014)
        i = int(a * SR)
        m = min(len(t), n - i)
        if m > 0:
            out[i:i + m] += (c * amp)[:m]
    return out


def alarm(dur=4.0, seed=90):
    """Motor siren howling in a concrete hall. It stops dead at `dur`; only the hall's short tail follows."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    f = 580 - 250 * np.exp(-t / 0.35) - 95 * (0.5 - 0.5 * np.cos(2 * np.pi * t / 2.3))     # spins up fast, then howls up and down
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.002 * smooth(n, 9, rng))) / SR
    x = sum(np.sin(k * ph + k) / k ** 0.9 for k in range(1, 8)) * (0.9 + 0.1 * np.sin(2 * np.pi * 27 * t))
    x = band(np.tanh(x * 0.9).astype(np.float32), 260, 3200) + band(noise(n, "pink", rng), 500, 2500) * 0.05
    x *= np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.008)
    x = np.concatenate([x, np.zeros(_n(0.7), np.float32)])
    dry = stereo(x.astype(np.float32))
    wet = nfqsound.tunnel_verb(dry, rt=0.7, tone=2600)[:len(dry)]
    return normalize(normalize(dry, -6) + normalize(wet, -11), -6), {"peak": 0.0}


def smooth(n, rate, rng):
    return g.smooth_noise(n, rate, rng)


def alarm_far(dur=10.0, seed=91):
    """The same siren behind a steel door: only its low body comes through, so the narration stays clear."""
    a, m = alarm(dur, seed)
    return normalize(np.stack([band(a[:, c], 180, 620) for c in (0, 1)], 1), -8), m


def phone_buzz(dur=0.95, seed=92):
    """A mobile phone vibrating twice on a table: motor hum plus the rattle of the case."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    gate = sum(np.clip((t - a) / 0.02, 0, 1) * np.clip((b - t) / 0.03, 0, 1) for a, b in ((0.0, 0.34), (0.48, 0.86)))
    m = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.5 + np.sin(2 * np.pi * 344 * t) * 0.5
    rattle = band(noise(n, "white", rng), 900, 4200) * np.clip(np.sin(2 * np.pi * 172 * t), 0, 1) ** 3
    x = (band(m.astype(np.float32), 120, 1500) + rattle * 0.55) * gate
    return normalize(stereo(x.astype(np.float32)), -6), {"peak": 0.0}


def handset_lift(dur=0.9, seed=93):
    """Bakelite handset leaving its cradle: scrape, two contacts, the hook springing up."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    x = _ticks(n, rng, [(0.03, 0.8), (0.085, 1.0), (0.2, 0.55), (0.235, 0.35)], 700, 3800, 0.010, 310)
    x += band(noise(n, "pink", rng), 400, 2600) * np.exp(-((t - 0.13) / 0.06) ** 2) * 0.25
    x += np.sin(2 * np.pi * 1460 * t) * np.exp(-np.maximum(t - 0.2, 0) / 0.07) * (t > 0.2) * 0.12     # hook spring
    return normalize(stereo(x.astype(np.float32)), -4), {"peak": 0.085}


def relay(dur=0.6, seed=94):
    """A heavy relay dropping: the hall's power switching."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    x = _ticks(n, rng, [(0.0, 1.0), (0.028, 0.5)], 500, 3000, 0.012, 130) + np.sin(2 * np.pi * 62 * t) * np.exp(-t / 0.09) * 0.8
    return normalize(stereo(x.astype(np.float32)), -3), {"peak": 0.0}


def console(dur=1.6, seed=95):
    """Buttons and toggles pressed one after another on an instrument desk."""
    rng = _rng(seed)
    at = [(a, rng.uniform(0.5, 1.0)) for a in (0.0, 0.17, 0.42, 0.55, 0.86, 1.02, 1.3)]
    return normalize(stereo(_ticks(_n(dur), rng, at)), -5), {"peak": 0.0}


def teletype(dur=0.9, seed=96):
    """Line printer striking a short line."""
    rng = _rng(seed)
    return normalize(stereo(_ticks(_n(dur), rng, [(i * 0.066, rng.uniform(0.6, 1)) for i in range(12)], 1100, 5200, 0.008, 180)), -5), {"peak": 0.0}


def hall_hum(dur=12.0, seed=97):
    """Transformers and cooling fans of a computer hall (50 Hz mains)."""
    n, rng = _n(dur), _rng(seed)
    t = _t(n)
    x = sum(a * np.sin(2 * np.pi * f * t + f) for f, a in ((50, 0.5), (100, 1.0), (150, 0.35), (200, 0.4), (300, 0.12)))
    x = x * 0.25 + band(noise(n, "pink", rng), 120, 900) * 0.9
    return normalize(stereo(x.astype(np.float32), np.roll(x, 400).astype(np.float32)), -8), {"peak": 0.0}


SOUNDS = dict(g.GENERATORS)
SOUNDS.update(horn=horn, stamp=stamp, pop=pop, clank=clank, buzz=buzz, tick=tick, drop=drop, slide=slide, pen=pen,
              crowd=crowd, sting=sting, ship_engine=ship_engine, excavator=excavator, pulse=pulse, ding=ding,
              nav_ping=nav_ping, signal=signal)
SOUNDS.update(alarm=alarm, alarm_far=alarm_far, phone_buzz=phone_buzz, handset_lift=handset_lift, relay=relay, console=console,
              teletype=teletype, hall_hum=hall_hum)   # EP.005
SOUNDS.update(nfqsound.SOUNDS)   # NFQ sonic logo and outro soundtrack (tools/nfqsound.py)


# name: (freesound preview path, start s, length s, high-pass, low-pass, fade-out s). All CC0, pages read 2026-12-30.
RECORDED = {
    "r_page": ("511/511402_8938826", 0.76, 0.46, 200, 9000, 0.08),            # KikeVilaplana, magazine page
    "r_switch": ("877/877181_1501590", 2.92, 0.20, 150, 8000, 0.08),           # adamdavidsmith, metal toggle switch
    "r_switch2": ("877/877181_1501590", 4.58, 0.28, 150, 8000, 0.08),
    "r_toggle": ("700/700985_7943867", 0.06, 0.24, 120, 7000, 0.08),           # CC0 DustyWind, button switch
    "r_knock": ("384/384701_1067129", 0.02, 0.42, 60, 4500, 0.15),             # bassmosphere, relay-driven knocker
    "r_stamp": ("470/470710_9906084", 0.48, 0.45, 60, 6500, 0.15),             # I.fekry, rubber stamp
    "r_chair": ("568/568378_12775992", 3.86, 0.62, 120, 5000, 0.12),           # LuizPSC, office chair
    "r_handset": ("616/616840_97550", 8.52, 0.52, 120, 7000, 0.10),            # TRP, rotary phone handset picked up
    "r_teletype": ("675/675940_2524442", 3.0, 1.5, 150, 5000, 0.12),           # craigsmith, teletype
    "r_geiger": ("616/616517_13566779", 4.0, 1.5, 300, 7000, 0.20),            # JustLaz, Geiger counter
    "r_launch": ("854/854476_71257", 0.6, 1.3, 50, 1500, 0.7),                 # qubodup / US Army public domain, rocket launch
    "r_sonar": ("736/736851_13504080", 0.0, 2.0, 150, 2200, 1.2),              # xkeril, metal hit like a radar echo
    "r_clock": ("733/733928_15803939", 4.9, 5.0, 100, 6000, 0.05),             # JJTaynos, chess clock
    "r_buzzer": ("763/763483_5365416", 4.60, 0.46, 180, 3400, 0.03),           # tt_runscript, buzzer of a 1960s office phone
}


def recorded(name, dur=None):
    import subprocess
    from pathlib import Path
    path, a, n, hp, lp, fade = RECORDED[name]
    f = Path(__file__).resolve().parents[1] / ".cache" / "sfx" / (path.split("/")[1] + ".mp3")
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-fsS", "-m", "60", "-o", str(f), f"https://cdn.freesound.org/previews/{path}-hq.mp3"], check=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(n), "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    if dur and _n(dur) > len(x):                       # hold a steady sound longer: its own body crossfaded with itself
        c, out = _n(0.06), x
        up = np.linspace(0, 1, c, dtype=np.float32)[:, None]
        while len(out) < _n(dur):
            out = np.concatenate([out[:-c], out[-c:] * np.sqrt(1 - up) + x[:c] * np.sqrt(up), x[c:]])
        x = out
    if dur:
        x = x[:_n(dur)]
    x = np.stack([band(x[:, k], hp, lp) for k in (0, 1)], 1)
    i, o = _n(0.003), min(_n(fade), len(x))
    x[:i] *= np.linspace(0, 1, i)[:, None]
    x[-o:] *= np.linspace(1, 0, o)[:, None]
    return normalize(x.astype(np.float32), -4), {"peak": 0.0}


def buzzer(dur=1.25):
    """The hall's alarm (EP.005): one press of a real electromechanical buzzer, cut dead, with a short concrete tail. Use it once."""
    x, m = recorded("r_buzzer", dur)
    x = np.concatenate([x, np.zeros((_n(0.5), 2), np.float32)])
    return normalize(normalize(x, -6) + normalize(nfqsound.tunnel_verb(x, rt=0.5, tone=2200)[:len(x)], -15), -6), m


SOUNDS["buzzer"] = buzzer
for _k in RECORDED:
    SOUNDS[_k] = lambda dur=None, k=_k: recorded(k, dur)


def make(name: str, dur: float | None = None):
    fn = SOUNDS[name]
    a, meta = fn(dur) if dur else fn()
    return a.astype(np.float32), meta
