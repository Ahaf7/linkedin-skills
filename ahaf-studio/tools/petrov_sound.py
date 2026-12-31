#!/usr/bin/env python3
"""EP.005: the sound of the room, not a library of effects. petrov_sound.py <previews dir> <voice.wav> <out.wav> [--to frame]

Every sound has a cause in the picture and its own distance: near sounds are dry and full, far ones lose their top and gain the hall.
One siren only, through a wall, gone before he says no. Missiles are heard as a real launch far away. No music, no riser. All recordings CC0 (see the episode's assets.md)."""
import argparse
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

SR, FPS = 48000, 30
ap = argparse.ArgumentParser()
ap.add_argument("src"), ap.add_argument("voice"), ap.add_argument("out"), ap.add_argument("--to", type=int, default=344), ap.add_argument("--gain", type=float), ap.add_argument("--end", type=int, help="end card: first frame of the slogan scene; the quiet room only")
a = ap.parse_args()
N = int(a.to / FPS * SR)
at = lambda f: int(round(f / FPS * SR))
db = lambda v: 10 ** (v / 20)
rng = np.random.default_rng(5)


def load(n, t0=0.0, dur=None):
    x, r = sf.read(Path(a.src) / f"{n}.mp3", always_2d=True)
    x = x[int(t0 * r):int((t0 + dur) * r) if dur else None]
    x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2]
    return resample_poly(x, SR // 100, r // 100, axis=0).astype(np.float32) if r != SR else x.astype(np.float32)


def flt(x, lo=None, hi=None, o=2):
    if lo:
        x = sosfiltfilt(butter(o, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi:
        x = sosfiltfilt(butter(o, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x.astype(np.float32)


rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
level = lambda x, d: x * (db(d) / rms(x))


def hall(t60, bright, pre=.012, seed=1):
    """Impulse response of a bare concrete room: a few hard early echoes, then a dense tail that darkens as it dies."""
    r, n = np.random.default_rng(seed), int(t60 * 1.2 * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2), np.float32)
    lo, hi = r.normal(0, 1, (n, 2)), r.normal(0, 1, (n, 2))
    y += flt(lo, 90, 900) * (10 ** (-3 * t / t60))[:, None] + bright * flt(hi, 900, 6500) * (10 ** (-3 * t / (t60 * .45)))[:, None]
    y[:int(pre * SR)] = 0
    for k in range(9):
        i = int((pre + .004 + .055 * r.random() ** 1.4) * SR)
        y[i, k % 2] += r.uniform(3, 7) * (1 if r.random() < .5 else -1) * (1 - k / 12)
    return y / np.sqrt((y ** 2).sum(0)).mean()


NEAR, FAR = hall(.55, .8, .006, 2), hall(1.5, .35, .022, 3)
mix = np.zeros((N + SR * 3, 2), np.float32)


def put(x, f, gain, far=0.0, pan=0.0):
    """far 0 = at the camera, 1 = the other end of the hall. The peak of the direct sound is set by gain (dBFS)."""
    x = x / (np.abs(x).max() + 1e-9)
    dry = flt(x, None, 15000 * (1 - .82 * far))
    wet = np.stack([fftconvolve(x[:, c], (FAR if far > .5 else NEAR)[:, c]) for c in (0, 1)], 1)
    wet = flt(wet, 120, 7000 * (1 - .6 * far))
    y = np.zeros_like(wet)
    y[:len(dry)] += dry * (1 - .75 * far)
    y += wet * (.10 + .55 * far) / (np.abs(wet).max() + 1e-9)
    y *= np.array([1 - max(0, pan), 1 + min(0, pan)], np.float32) * db(gain)
    i = max(0, at(f))
    y = y[:len(mix) - i]
    mix[i:i + len(y)] += y


def bed(n, t0, dur, lo, hi, d):
    """A stretch of a long recording at a given level, padded to the length of the mix."""
    x = level(flt(load(n, t0, dur), lo, hi), d)[:N]
    return np.pad(x, ((0, N - len(x)), (0, 0)))


def shift(x, f):
    y = np.zeros_like(x)
    i = at(f)
    y[i:] = x[:len(x) - i]
    return y


def curve(points):
    """Level over time from (frame, dB) points."""
    f, d = zip(*points)
    return db(np.interp(np.arange(N) / SR * FPS, f, d)).astype(np.float32)[:, None]


# ------------------------------------------------------------------ voice, untouched in time
v, r = sf.read(a.voice, always_2d=True)
v = (resample_poly(v, SR, r, axis=0) if r != SR else v)[at(a.end or 0):at(a.end or 0) + N].astype(np.float32)
v = np.repeat(v[:, :1], 2, 1) if v.shape[1] == 1 else v
v = np.pad(v, ((0, N - len(v)), (0, 0)))
env = np.sqrt(np.maximum(0, flt((v.mean(1) ** 2)[:, None], None, 4, 1)[:, 0]))
duck = np.clip(env / (np.percentile(env, 80) + 1e-9), 0, 1)[:, None]

# ------------------------------------------------------------------ the room: air handling, tubes, mains; nearer the machines it grows
air = level(flt(load("room3", 20, N / SR + 1)[:N], 45, 1800), -41)
tubes = level(flt(load("fluo", 2, N / SR + 1)[:N], 90, 7000), -47)
racks = load("room1", 2, 7)                                       # 7 s laid twice with a long cross-fade
k = np.linspace(0, 1, SR * 2)[:, None] ** .5
loop = np.concatenate([racks[:-SR * 2], racks[-SR * 2:] * k[::-1] + racks[:SR * 2] * k, racks[SR * 2:]])[:N]
racks = level(flt(loop, 60, 2600), -46)
hum = level(flt(np.tile(load("hum50"), (4, 1))[:N], 40, 900), -50)
if a.end:
    # the question over a humming set; it is switched off (45), one breath of nothing, then the long air of a tunnel and a man walking in it
    E = N / SR * FPS
    mix[:N] += (air + tubes * .7) * curve([(0, 5), (44, 5), (47, -8), (60, -8), (90, -2), (E, -4)])
    mix[:N] += hum * curve([(0, 10), (30, 14), (44, 15), (46, -40), (E, -60)])
    tick = load("clock", 1.15, .30)
    for f, g in ((-1, -17), (14, -18), (29, -16)):
        put(tick, f, g, .25, .2)
    put(load("n881762"), 45, -9, .05)
    tun = np.stack([fftconvolve(flt(load("room2", 2, N / SR + 1), 70, 1100)[:, c], FAR[:, c])[SR // 2:SR // 2 + N] for c in (0, 1)], 1).astype(np.float32)
    mix[:N] += level(tun, -31) * curve([(0, -60), (50, -60), (64, 2), (90, -3), (E - 20, -4), (E, -14)]) * (1 - .4 * duck)
    st = load("steps")
    for n, (t0, f) in enumerate(((3.40, 57), (3.95, 73), (3.40, 89), (3.95, 105), (3.40, 121), (3.95, 137))):
        put(flt(st[int(t0 * SR):int((t0 + .42) * SR)], 90, 4200), f, -13 - 2.2 * n, .55 + .07 * n)
else:
    mix[:N] += air * curve([(0, 0), (103, 0), (120, -7), (164, -9), (167, -2), (200, -1), (344, -2)])
    mix[:N] += tubes * curve([(0, 0), (56, 0), (57, -3), (107, -3), (120, -9), (164, -10), (167, 2), (202, 2), (203, -3), (344, -5)])
    mix[:N] += racks * curve([(0, -4), (56, -4), (57, 0), (107, 0), (120, -10), (164, -12), (167, -7), (200, -6), (203, 8), (233, 8), (234, 1), (344, 2)])
    mix[:N] += hum * curve([(0, -9), (56, -9), (57, 4), (107, 3), (116, -14), (166, -14), (203, 1), (234, 4), (271, 5), (272, 9), (344, 9)])

    # ------------------------------------------------------------------ one siren, beyond the wall; the duty room hears its low part only
    s = flt(load("siren", 8.0, 6), 170, 620, 3)
    s = np.stack([fftconvolve(s[:, c % s.shape[1]], FAR[:, c])[SR // 2:SR // 2 + N] for c in (0, 1)], 1)
    s = np.pad(s, ((0, max(0, N - len(s))), (0, 0)))
    s = level(s[:at(110)], -21.5)
    s = np.pad(s, ((0, N - len(s)), (0, 0))).astype(np.float32)
    mix[:N] += s * curve([(0, -9), (7, 0), (57, -1), (58, -5), (100, -6), (108, -14), (117, -60), (310, -90)]) * (1 - .55 * duck)

    # ------------------------------------------------------------------ causes in the picture
    c = load("contact")
    m = np.abs(c).max(1)
    hits, i = [], 0
    while i < len(m) - SR:                                            # each closing of the real contactor is its own sample
        if m[i] > .10:
            hits.append(c[max(0, i - 60):i + int(.16 * SR)] * np.r_[np.ones(int(.10 * SR)), np.linspace(1, 0, len(c[max(0, i - 60):i + int(.16 * SR)]) - int(.10 * SR))][:, None])
            i += int(.22 * SR)
        i += 1
    print(len(hits), "different contactor clicks")
    rel = load("relay")
    rel1, rel2 = rel[:int(.12 * SR)], rel[int(.14 * SR):]

    for f, g, h in ((9, -8, 3), (12, -13, 7), (14, -16, 5)):          # the panel's lamps catch: its contactor, at the far end
        put(hits[h % len(hits)], f, g, .55, .1)
    tele = flt(load("teletype", 1.5, 2.2), 250, 5200)                  # «a missile attack»: the printer in the room starts to write it down
    put(tele[:at(44)] * np.r_[np.linspace(0, 1, 900), np.ones(at(44) - 900 - at(5)), np.linspace(1, 0, at(5))][:, None], 58, -22, .30, .45)
    roar = flt(load("launch", 0, 4.6), 38, 1300)                      # the launches themselves, a continent away: weight, not noise
    roar = np.stack([fftconvolve(roar[:, c], FAR[:, c]) for c in (0, 1)], 1).astype(np.float32)
    roar = np.pad(roar, ((0, max(0, N - len(roar))), (0, 0)))[:N]
    r1, r2 = level(roar, -29), level(flt(roar, None, 420), -30)
    mix[:N] += shift(r2, 57) * curve([(0, -60), (57, -60), (66, 0), (98, -1), (108, -12), (117, -60), (344, -60)]) * (1 - .35 * duck)
    mix[:N] += shift(r1, 241) * curve([(0, -60), (241, -60), (246, 1), (271, -2), (272, 3), (306, 1), (308, 0), (344, 3)]) * (1 - .45 * duck)
    tick = load("clock", 1.15, .30)                                   # nobody speaks: the wall clock does
    for f, g in ((112, -21), (127, -17), (161, -15)):
        put(tick, f, g, .30, .25)
    for n, f in enumerate((60, 66, 71, 79, 84, 92, 97)):              # lines of figures arrive on the display in front of us
        put(flt(rel1 if n % 2 else rel2, 500, 5200), f, -24 - 4 * rng.random(), .15, .1)
    put(load("stamp", .44, .75), 166.2, -6.5, .05, -.05)               # we hear the stamp a frame before we see it
    click = [203 + t for t in (-1.2, 2, 7, 11, 14, 19, 22, 26)]
    for n, f in enumerate(click):                                     # the call runs through the cabinet, relay by relay, away from us
        put(hits[(n * 3 + 1) % len(hits)], f, -10 - 1.2 * n - 2 * rng.random(), .08 + .06 * n, -.25 + .07 * n)
    put(flt(hits[9 % len(hits)], None, 2200), 241.5, -11, .25)           # the flash
    for n, f in enumerate(range(250, 308, 5)):                        # one tick for every step of the track; nearer after the cut
        x = (rel1, rel2, hits[(n + 2) % len(hits)])[n % 3]
        put(flt(x, 700, 6000 if f >= 272 else 3800), f, (-19 if f >= 272 else -23) - 3 * rng.random(), .10 if f >= 272 else .35, .06 * (-1) ** n)

    for n, f in enumerate((308, 312, 318, 324, 330)):                 # «then five»: every new launch closes its own relay, each a little nearer
        put(hits[(n * 2 + 3) % len(hits)], f, -13 + 1.1 * n, .30 - .05 * n, (-.3, .25, -.2, .35, 0)[n])
        put(flt(load("launch", .05, .7), 40, 700) * np.exp(-np.arange(int(.7 * SR)) / SR / .22)[:, None], f, -17 + .8 * n, .35)

# ------------------------------------------------------------------ together
fx = mix[:N]
edge = np.ones((N, 1), np.float32)
edge[-at(8):] = np.linspace(1, 0, at(8))[:, None] ** .7


def lufs(x):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=x.astype("<f4").tobytes(), capture_output=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr.decode())[-1])


g = db(a.gain if a.gain is not None else -14.6 - lufs(v))
out = v * g + fx * edge
pk = np.abs(resample_poly(out, 4, 1, axis=0)).max()
if pk > db(-1.6):                                                  # only the voice's own peaks: soft knee, 4x oversampled
    o = resample_poly(out, 4, 1, axis=0)
    t, lim = db(-5), db(-1.7)
    q = np.abs(o)
    o = np.where(q > t, np.sign(o) * (t + (lim - t) * np.tanh((q - t) / (lim - t))), o)
    out = resample_poly(o, 1, 4, axis=0)
sf.write(a.out, out.astype(np.float32), SR, subtype="PCM_24")
sf.write(str(Path(a.out).with_name("room_only.wav")), (fx * edge).astype(np.float32), SR, subtype="PCM_24")
seg = lambda x, p, q: 20 * np.log10(rms(x[at(p):at(q)]))
print(f"voice gain {20 * np.log10(g):.2f} dB")
print(f"loudness {lufs(out):.1f} LUFS, peak {20 * np.log10(np.abs(resample_poly(out, 4, 1, axis=0)).max()):.1f} dBTP")
for n, p, q in () if a.end else (("siren alone", 2, 15), ("first line", 16, 103), ("'he said'", 111, 135), ("'no'", 140, 158), ("after no", 159, 166), ("stamp", 166, 172), ("relays", 203, 233), ("map", 236, 270), ("track", 272, 302), ("five", 308, 340)):
    print(f"  {n:12s} voice {seg(v * g, p, q):6.1f}  room {seg(fx, p, q):6.1f} dB")
