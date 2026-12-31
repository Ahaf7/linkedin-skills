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
FULL = a.to > 1700                                                 # the whole reel in one mix: the opening, the middle, and the end card from frame 1555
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


def long(n, t0, dur=None, lap=2.0):
    """A room recording laid end to end with long equal-power cross-fades until it covers the mix."""
    x, L = load(n, t0, dur), int(lap * SR)
    if len(x) >= N:
        return x[:N]
    k = np.sqrt(np.linspace(0, 1, L))[:, None].astype(np.float32)
    y = x
    while len(y) < N:
        y = np.concatenate([y[:-L], y[-L:] * k[::-1] + x[:L] * k, x[L:]])
    return y[:N]


def end_card(z):
    """The question over a humming set; it is switched off (45), one breath of nothing, then the long air of a tunnel and a man walking in it."""
    E = N / SR * FPS - z
    at_ = lambda p: [(f + z, d) for f, d in p]
    lead = [(0, -90), (z - 1, -90)] if z else []
    mix[:N] += (air + tubes * .7) * curve(lead + at_([(0, 5), (44, 5), (47, -8), (60, -8), (90, -2), (E, -4)]))
    mix[:N] += hum * curve(lead + at_([(0, 10), (30, 14), (44, 15), (46, -40), (E, -60)]))
    tick = load("clock", 1.15, .30)
    for f, g in ((-1, -17), (14, -18), (29, -16)):
        put(tick, f + z, g, .25, .2)
    put(load("n881762"), 45 + z, -9, .05)
    n = N - at(z)
    tun = np.stack([fftconvolve(flt(load("room2", 2, n / SR + 1), 70, 1100)[:, c], FAR[:, c])[SR // 2:SR // 2 + n] for c in (0, 1)], 1).astype(np.float32)
    mix[at(z):N] += level(tun, -31) * (curve(at_([(0, -60), (50, -60), (64, 2), (90, -3), (E - 20, -4), (E, -14)])) * (1 - .4 * duck))[at(z):N]
    st = load("steps")
    for n, (t0, f) in enumerate(((3.40, 57), (3.95, 73), (3.40, 89), (3.95, 105), (3.40, 121), (3.95, 137))):
        put(flt(st[int(t0 * SR):int((t0 + .42) * SR)], 90, 4200), f + z, -13 - 2.2 * n, .55 + .07 * n)


# ------------------------------------------------------------------ voice, untouched in time
v, r = sf.read(a.voice, always_2d=True)
v = (resample_poly(v, SR, r, axis=0) if r != SR else v)[at(a.end or 0):at(a.end or 0) + N].astype(np.float32)
v = np.repeat(v[:, :1], 2, 1) if v.shape[1] == 1 else v
v = np.pad(v, ((0, N - len(v)), (0, 0)))
env = np.sqrt(np.maximum(0, flt((v.mean(1) ** 2)[:, None], None, 4, 1)[:, 0]))
duck = np.clip(env / (np.percentile(env, 80) + 1e-9), 0, 1)[:, None]

# ------------------------------------------------------------------ the room: air handling, tubes, mains; nearer the machines it grows
air = level(flt(long("room3", 20 if not FULL else 2), 45, 1800), -41)
tubes = level(flt(long("fluo", 2), 90, 7000), -47)
loop = long("room1", 2, 7)
racks = level(flt(loop, 60, 2600), -46)
hum = level(flt(np.tile(load("hum50"), (40, 1))[:N], 40, 900), -50)
if a.end:
    end_card(0)
else:
    # the room follows the camera: open in the hall, dry at the desk, another room at the command post, and almost nothing before he lifts the receiver
    M_AIR = [(345, 4), (438, 1), (538, -3), (577, -3), (578, 5), (624, 5), (625, 1), (683, 3), (773, -1), (836, 3), (890, 1), (912, -20), (926, -24), (940, -14), (992, -9), (1048, 2), (1109, 0), (1168, 1), (1245, -2), (1250, -18), (1364, -24),
             (1366, 4), (1450, 3), (1510, 3), (1553, 5), (1556, -90)]
    M_TUBES = [(345, 0), (494, 1), (538, -6), (578, -6), (625, 1), (683, -2), (890, -3), (912, -24), (926, -30), (945, -14), (992, -8), (1048, -2), (1109, 2), (1168, -2), (1245, -8), (1250, -40), (1364, -40), (1366, -3), (1553, -2), (1556, -90)]
    M_RACKS = [(345, -6), (437, -8), (538, 7), (577, 7), (578, -10), (682, -12), (683, 5), (772, 7), (773, 1), (836, -5), (890, -8), (910, -30), (1048, -20), (1060, -7), (1109, -14), (1204, -2), (1245, -4), (1250, -14), (1300, -14), (1318, -40), (1364, -40), (1366, -12),
               (1407, -12), (1408, 4), (1449, 4), (1450, -6), (1553, -6), (1556, -90)]
    M_HUM = [(346, -6), (438, 2), (494, -4), (538, -2), (578, 3), (625, -6), (683, -4), (773, 9), (835, 9), (836, 3), (890, 0), (910, -30), (926, -40), (992, -16), (1048, -4), (1109, -12), (1203, -10), (1204, 9), (1226, 9), (1240, -2), (1245, 6), (1299, 6), (1318, -30), (1364, -40),
             (1366, 2), (1450, -4), (1510, 2), (1553, 9), (1556, -90)]
    mix[:N] += air * curve([(0, 0), (103, 0), (120, -7), (164, -9), (167, -2), (200, -1), (344, -2)] + (M_AIR if FULL else []))
    mix[:N] += tubes * curve([(0, 0), (56, 0), (57, -3), (107, -3), (120, -9), (164, -10), (167, 2), (202, 2), (203, -3), (344, -5)] + (M_TUBES if FULL else []))
    mix[:N] += racks * curve([(0, -4), (56, -4), (57, 0), (107, 0), (120, -10), (164, -12), (167, -7), (200, -6), (203, 8), (233, 8), (234, 1), (344, 2)] + (M_RACKS if FULL else []))
    mix[:N] += hum * curve([(0, -9), (56, -9), (57, 4), (107, 3), (116, -14), (166, -14), (203, 1), (234, 4), (271, 5), (272, 9), (344, 9)] + (M_HUM if FULL else []))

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
    r1, r2 = roar * (db(-29) / rms(roar[:at(344)])), (lambda q: q * (db(-30) / rms(q[:at(344)])))(flt(roar, None, 420))
    mix[:N] += shift(r2, 57) * curve([(0, -60), (57, -60), (66, 0), (98, -1), (108, -12), (117, -60), (344, -60)]) * (1 - .35 * duck)
    mix[:N] += shift(r1, 241) * curve([(0, -60), (241, -60), (246, 1), (271, -2), (272, 3), (306, 1), (308, 0), (344, 3), (350, -20), (362, -60)]) * (1 - .45 * duck)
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

if FULL:
    LONG = {n: load(n) for n in ("steps", "chair", "cloth", "page", "toggle", "switch", "handset")}

    def ev(n, t0, dur):
        """One single event out of a long recording: every use takes another take."""
        x = LONG[n][int(max(0, t0 - .03) * SR):int((t0 + dur) * SR)]
        return x * np.minimum(1, np.minimum(np.arange(len(x)) / (.004 * SR), np.arange(len(x))[::-1] / (.05 * SR)))[:, None].astype(np.float32)
    TOG, SWI, STEP = (.05, .85, 1.65, 2.35, 3.15), (.40, 1.95, 2.95, 4.60, 6.20, 7.75, 9.25, 11.15), (3.35, 4.10, 4.75, 5.40, 6.10, 6.75, 7.40, 8.00, 8.70)
    tog, swi = lambda n: ev("toggle", TOG[n % 5], .26), lambda n: ev("switch", SWI[n % 8], .22)
    H = lambda n: hits[n % len(hits)]
    foot = lambda n: flt(ev("steps", STEP[n % 9], .40), 90, 3600)
    # the officer on duty: he shifts on his seat; wool against wool
    put(flt(ev('chair', 3.85, .75), 150, 5200), 349, -13, .22, -.1)
    put(flt(ev('cloth', 9.0, .55), 200, 7000), 397, -15, .05, .1)
    # no launch button: what his desk really does, a small toggle; then the receiver settling in its cradle
    put(tog(0), 455, -11, .06, -.2)
    put(flt(rel1, 400, 5000), 473, -16, .10, .15)
    put(flt(ev("handset", 5.85, .40), 120, 5000), 501, -10, .05, .05)
    # the alarm goes up by itself: relay after relay, faster, away from us; then a printer in another room
    for n, f in enumerate((1, 3, 5, 8, 10, 13, 15, 18, 21, 24, 27, 30)):
        put(H(n * 2 + 5), 538 + f, -9 - .45 * n - 2 * rng.random(), .05 + .055 * n, .35 - .06 * n)
    put(H(4), 577.5, -7, .45)
    x = flt(load("teletype", 3.6, 1.5), 250, 3800)
    put(x * np.r_[np.linspace(0, 1, 900), np.ones(len(x) - 900 - at(8)), np.linspace(1, 0, at(8))][:, None], 581, -14, .45, -.3)
    # what will he report? the wall clock, his sleeve
    for f, g in ((630, -14), (645, -16), (660, -13), (675, -15)):
        put(tick, f, g, .30, .25)
    put(flt(ev('cloth', 36.4, .30), 300, 6000), 634, -19, .05, .2)
    # the crew calls up the racks row by row: a toggle, then the row answers
    for n, f in enumerate((3, 8, 13, 19, 25, 31, 37, 43)):
        put((tog, swi)[n % 2](n // 2 + 1), 683 + f, -12 - 2.5 * rng.random(), .22 + .03 * (n % 3), (-.3, .25, .05)[n % 3])
        put(flt(H(n + 8), None, 6000), 683 + f + 2, -16 - 2 * rng.random(), .30, .2)
    for n in range(6):                                                # «no fault»: the whole row holds
        put(flt(H(3 * n + 2), 200, 7000), 735 + 1.6 * n, -13 + .6 * n, .10, -.3 + .1 * n)
    put(swi(4), 745, -8, .05)
    # only five? five marks on the display, then room for hundreds
    for n, f in enumerate((775, 780, 785, 790, 795)):
        put(flt((rel1, rel2)[n % 2], 600, 5200), f, -11 - n, .10 + .05 * n, (-.3, .3, -.15, .2, 0)[n])
    x = flt(np.stack([fftconvolve(load("launch", 1.0, 2.4)[:, c], FAR[:, c]) for c in (0, 1)], 1), 38, 300).astype(np.float32)[:at(100)]
    mix[at(836):at(836) + len(x)] += level(x, -27) * np.interp(np.arange(len(x)) / SR * FPS, (0, 20, 50, 74, 99), (0, 1, 1, .1, 0))[:, None].astype(np.float32)   # who starts a nuclear war: the weight of it, once more, far below
    put(flt(ev('page', .10, .55), 300, 6000), 842, -16, .10, .2)
    for n, f in enumerate((853, 869, 885)):
        put(foot(n), f, -16 - 2 * n, .75, -.35)
    put(tick, 899, -16, .30, .25)
    # one second of nothing; then the receiver, before we see it
    put(ev("handset", 3.10, .45), 922, -5.5, .04, .05)
    put(flt(ev('cloth', 59.6, .30), 300, 7000), 931, -17, .05, .25)
    line = level(flt(rng.normal(0, 1, (at(1050) - at(938), 2)).astype(np.float32), 350, 2900), -37) * (1 + .5 * np.sin(np.arange(at(1050) - at(938)) / SR * 2 * np.pi * 50))[:, None].astype(np.float32)
    ln = np.arange(len(line)) / SR * FPS
    mix[at(938):at(1050)] += line * np.interp(ln, (0, 8, 54, 60, 100, 111), (0, 1, 1, 1.7, 1.7, 0))[:, None].astype(np.float32)
    for f, g in ((939, -14), (951, -20), (987, -20), (996, -13), (1041, -17)):           # the exchange picks up; the line crackles
        put(flt((rel2, rel1)[int(f) % 2], 500, 3200), f, g, .02, .05)
    # he was not sure: the hall again, someone walks at the far end
    for n, f in enumerate((1052, 1069, 1086, 1103)):
        put(foot(n), f, -14 - n, .80, .3 - .15 * n)
    put(flt(ev('chair', 6.0, .45), 150, 4000), 1064, -19, .30, -.1)
    # about 23 minutes: one tick of the works for every minute on the dial
    s3 = lambda x: x * x * (3 - 2 * x)
    u = np.linspace(0, 1, 4000)
    for m in range(24):
        f = 1109 + 9 + 41 * float(np.interp(m / 23, s3(u), u))
        put(tick * (1 if m % 2 else .8), f, -17 - 3 * rng.random() - (4 if 4 < m < 19 else 0), .10, .08)
    put(flt(ev('cloth', 52.9, .8), 200, 6000), 1171, -15, .05, .1)
    put(tick, 1178, -16, .30, .25), put(tick, 1193, -18, .30, .25)
    # nothing came: the tracks are dropped one by one, the panel's contactor lets go
    for n in range(5):
        put(flt((rel1, rel2, H(n))[n % 3], 500, 5200), 1210 + 6 * n, -12 - .8 * n, .10, (-.3, -.1, .1, .3, 0)[n])
    put(H(3), 1226, -7, .50, .1), put(flt(load("fluo2", 0, .9), 100, 5000), 1227, -24, .5)
    # what the satellite saw: no sound of space; a data tick for every point, then nothing but sun
    for n, f in enumerate((9, 16, 23, 30, 37)):
        put(flt((rel2, H(n + 11))[n % 2], 700, 6000), 1245 + f, -11 + .4 * n, .06, (.2, -.1, .35, -.3, .1)[n])
    put(flt(H(7), 80, 3000), 1301, -14, .12)
    # perhaps they would have seen it without him: another room drops the tracks too; others check
    for n in range(5):
        put(flt((rel1, H(n + 5))[n % 2], 300, 3600), 1387 + 6 * n, -13 - n, .45, .2 - .1 * n)
    x = flt(load("teletype", 5.2, .7), 250, 3000)
    put(x * np.minimum(1, np.arange(len(x))[::-1] / (.1 * SR))[:, None], 1367, -17, .5, -.3)
    for n, f in enumerate((1411, 1419, 1428, 1439)):
        put((swi, tog)[n % 2](n + 3), f, -13 - 1.5 * n, .28, (-.2, .3, .1, -.3)[n])
    # he did not know
    for n, f in enumerate((1454, 1471, 1488, 1505)):
        put(foot(n + 5), f, -13 - 2.4 * n, .70 + .07 * n, -.2 - .1 * n)
    # in his place: we sit down
    put(flt(ev('chair', 4.95, .75), 120, 6500), 1511, -10, .05, 0), put(flt(ev('cloth', 9.0, .5), 260, 6000), 1521, -16, .04, -.1)
    end_card(1555)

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
MARKS = [("siren", 2, 15), ("first line", 16, 103), ("officer", 346, 434), ("button", 442, 491), ("phone", 499, 530), ("goes up", 540, 620), ("report?", 628, 675), ("crew", 685, 731), ("no fault", 739, 765), ("only five", 775, 832), ("who starts", 840, 900), ("before", 912, 923),
         ("lifts", 932, 982), ("false alarm", 999, 1036), ("not sure", 1054, 1100), ("23 min", 1111, 1188), ("nothing", 1205, 1236), ("satellite", 1247, 1301), ("sun", 1309, 1357), ("perhaps", 1367, 1446), ("not know", 1454, 1502), ("his place", 1512, 1551), ("believe?", 1559, 1598), ("after", 1601, 1615), ("slogan", 1625, 1760)]
seg = lambda x, p, q: 20 * np.log10(rms(x[at(p):at(q)]))
print(f"voice gain {20 * np.log10(g):.2f} dB")
print(f"loudness {lufs(out):.1f} LUFS, peak {20 * np.log10(np.abs(resample_poly(out, 4, 1, axis=0)).max()):.1f} dBTP")
for n, p, q in () if a.end else MARKS if FULL else (("siren alone", 2, 15), ("first line", 16, 103), ("'he said'", 111, 135), ("'no'", 140, 158), ("after no", 159, 166), ("stamp", 166, 172), ("relays", 203, 233), ("map", 236, 270), ("track", 272, 302), ("five", 308, 340)):
    print(f"  {n:12s} voice {seg(v * g, p, q):6.1f}  room {seg(fx, p, q):6.1f} dB")
