#!/usr/bin/env python3
"""EP.005: the sound of the room, not a library of effects. petrov_sound.py <previews dir> <voice_cut.wav> <out.wav>

Every sound has a cause in the picture and its own distance: near sounds are dry and full, far ones lose their top and gain the hall.
One siren only, through a wall, gone before he says no. Missiles are heard as a real launch far away. No music, no riser. All recordings CC0 (see the episode's assets.md).

The mix is played by hand, not levelled by a machine (founder, 2026-12-31): every phrase has its own fixed gain, the room rises and falls
with the story, and before he lifts the receiver there is more than a second of nothing. At the end one single gain moves the whole
mix to its loudness; no normaliser, no compressor. All event times are in frames of the first timing, petrov_time.py puts them in place."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, resample_poly, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petrov_time as T  # noqa: E402

SR, FPS = 48000, 30
ap = argparse.ArgumentParser()
ap.add_argument("src"), ap.add_argument("voice"), ap.add_argument("out"), ap.add_argument("--gain", type=float, default=2.20)
a = ap.parse_args()
N = int(T.END / FPS * SR)
at = lambda f: int(round(f / FPS * SR))                            # a length in frames
pos = lambda f: at(T.new(f))                                       # a moment of the story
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
    i = max(0, pos(f))
    y = y[:len(mix) - i]
    mix[i:i + len(y)] += y


def bed(n, t0, dur, lo, hi, d):
    """A stretch of a long recording at a given level, padded to the length of the mix."""
    x = level(flt(load(n, t0, dur), lo, hi), d)[:N]
    return np.pad(x, ((0, N - len(x)), (0, 0)))


def shift(x, f):
    y = np.zeros_like(x)
    i = pos(f)
    y[i:] = x[:len(x) - i]
    return y


def curve(points):
    """Level over time from (frame, dB) points."""
    f, d = zip(*points)
    f = [T.new(x) for x in f]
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


# ------------------------------------------------------------------ voice: never stretched; one fixed gain for each phrase (dB)
SAY = [(0, 0), (55, .5), (108, -1), (139, 0), (167, -2.5), (232, -1), (306, 2), (344, -3.5), (390, -3), (438, -2), (494, -2.5), (538, -.5), (625, -4), (683, -2.5), (735, -2), (773, .5), (836, 1.5),
       (918, -4), (992, -3.5), (1048, -6), (1109, -5.5), (1204, -3.5), (1245, -3.5), (1303, -2), (1365, -3.5), (1450, -5.5), (1508, -2.5), (1556, 0), (1605, 1)]
v, r = sf.read(a.voice, always_2d=True)
v = np.repeat((resample_poly(v, SR, r, axis=0) if r != SR else v)[:N, :1].astype(np.float32), 2, 1)
v = np.pad(v, ((0, N - len(v)), (0, 0)))
gv = np.ones(N, np.float32)
for f, d in SAY:
    gv[pos(f):] = db(d)
gv = np.convolve(np.pad(gv, 480, "edge"), np.ones(961) / 961, "valid")[:N, None].astype(np.float32)
env = np.sqrt(np.maximum(0, flt((v.mean(1) ** 2)[:, None], None, 4, 1)[:, 0]))
duck = np.clip(env / (np.percentile(env[:at(1603)], 80) + 1e-9), 0, 1)[:, None]
v = v * gv

# ------------------------------------------------------------------ the room: air, tubes, machines, mains. It breathes with the story: loud, a hole, loud, a hole
air, tubes = level(flt(long("room3", 2), 45, 1800), -41), level(flt(long("fluo", 2), 90, 7000), -46)
racks, hum = level(flt(long("room1", 2, 7), 60, 2600), -43), level(flt(np.tile(load("hum50"), (40, 1))[:N], 40, 900), -48)
Z = -90
mix[:N] += air * curve([(0, 5), (103, 5), (110, -16), (165, -20), (167, 2), (344, 5), (346, -12), (437, -12), (439, -3), (494, -8), (537, -10), (538, 3), (577, 3), (578, 8), (624, 8), (626, -10), (682, -10), (684, 6), (772, 2), (774, 2), (836, 4), (912, 11), (915, -21), (936, -21), (944, -20), (991, -18),
                        (993, -4), (1047, -4), (1049, -9), (1108, -11), (1110, -22), (1203, -22), (1205, -3), (1244, -4), (1248, -30), (1364, -34), (1366, 4), (1407, 4), (1449, 0), (1452, -14), (1509, -12), (1511, -4), (1555, 0), (1589, 3), (1594, Z), (1600, Z)])
mix[:N] += tubes * curve([(0, 3), (56, 3), (100, 1), (110, -24), (165, -26), (167, 0), (233, 2), (344, 3), (346, -8), (437, -8), (439, -2), (536, -12), (538, 0), (624, 2), (626, -10), (683, 0), (735, 4), (772, 2), (836, 3), (912, 10), (915, Z), (944, -34), (991, -26), (993, -6), (1047, -6), (1048, 9), (1090, 7), (1108, 4),
                          (1110, -30), (1203, -30), (1205, -6), (1244, -10), (1248, -50), (1364, -50), (1366, -2), (1450, -6), (1452, -8), (1509, -8), (1555, 0), (1591, 5), (1594, Z), (1600, Z)])
mix[:N] += racks * curve([(0, 2), (56, 2), (57, 7), (100, 6), (110, -20), (165, -24), (203, 10), (233, 12), (234, 4), (344, 10), (346, -30), (437, -30), (439, -4), (494, -14), (537, -18), (538, 2), (578, -6), (625, -30), (682, -24), (683, 10), (772, 9), (774, 2), (836, 2), (912, 12), (915, Z), (992, -30),
                          (993, -2), (1047, -4), (1050, -24), (1203, -40), (1205, 2), (1244, -4), (1248, -24), (1300, -24), (1318, -60), (1364, -60), (1366, -6), (1408, 7), (1449, 5), (1452, -20), (1555, -14), (1594, Z), (1600, Z)])
mix[:N] += hum * curve([(0, -4), (57, 7), (100, 5), (110, -20), (165, -24), (203, 6), (272, 9), (344, 14), (346, -12), (437, -12), (439, 2), (537, -6), (578, 5), (625, -14), (683, -2), (773, 10), (836, 9), (912, 15), (915, Z), (991, -30), (1047, -10), (1048, 5), (1108, 0), (1110, -36), (1203, -36), (1204, 8), (1226, 8), (1240, -6), (1246, 3),
                        (1299, 2), (1318, -50), (1364, -50), (1366, 0), (1408, 10), (1449, 8), (1452, -10), (1509, -6), (1511, 4), (1555, 9), (1591, 15), (1594, Z), (1600, Z)])

# ------------------------------------------------------------------ one siren, beyond the wall; the duty room hears its low part only
s = flt(load("siren", 8.0, 6), 170, 620, 3)
s = np.stack([fftconvolve(s[:, c % s.shape[1]], FAR[:, c])[SR // 2:SR // 2 + N] for c in (0, 1)], 1)
s = level(np.pad(s, ((0, max(0, N - len(s))), (0, 0)))[:at(110)], -19.0)
s = np.pad(s, ((0, N - len(s)), (0, 0))).astype(np.float32)
mix[:N] += s * curve([(0, -7), (7, 0), (57, -1), (58, -4), (98, -5), (107, -14), (112, -60), (310, -90)]) * (1 - .50 * duck)

# ------------------------------------------------------------------ causes in the picture
c = load("contact")
m = np.abs(c).max(1)
hits, i = [], 0
while i < len(m) - SR:                                                # each closing of the real contactor is its own sample
    if m[i] > .10:
        hits.append(c[max(0, i - 60):i + int(.16 * SR)] * np.r_[np.ones(int(.10 * SR)), np.linspace(1, 0, len(c[max(0, i - 60):i + int(.16 * SR)]) - int(.10 * SR))][:, None])
        i += int(.22 * SR)
    i += 1
print(len(hits), "different contactor clicks")
rel = load("relay")
rel1, rel2 = rel[:int(.12 * SR)], rel[int(.14 * SR):]
LONG = {n: load(n) for n in ("steps", "chair", "cloth", "page", "toggle", "switch", "handset")}


def ev(n, t0, dur):
    """One single event out of a long recording: every use takes another take."""
    x = LONG[n][int(max(0, t0 - .03) * SR):int((t0 + dur) * SR)]
    return x * np.minimum(1, np.minimum(np.arange(len(x)) / (.004 * SR), np.arange(len(x))[::-1] / (.05 * SR)))[:, None].astype(np.float32)


def part(x, up, down):
    """A stretch of a running machine: in and out in `up` and `down` frames."""
    k = np.ones(len(x))
    k[:at(up)], k[-at(down):] = np.linspace(0, 1, at(up)), np.linspace(1, 0, at(down))
    return x * k[:, None].astype(np.float32)


TOG, SWI, STEP = (.05, .85, 1.65, 2.35, 3.15), (.40, 1.95, 2.95, 4.60, 6.20, 7.75, 9.25, 11.15), (3.35, 4.10, 4.75, 5.40, 6.10, 6.75, 7.40, 8.00, 8.70)
tog, swi = lambda n: ev("toggle", TOG[n % 5], .26), lambda n: ev("switch", SWI[n % 8], .22)
H = lambda n: hits[n % len(hits)]
foot = lambda n: flt(ev("steps", STEP[n % 9], .40), 90, 3600)
tick = load("clock", 1.15, .30)

for f, g, h in ((9, -7, 3), (12, -12, 7), (14, -15, 5)):              # the panel's lamps catch: its contactor, at the far end
    put(H(h), f, g, .55, .1)
put(part(flt(load("teletype", 1.5, 2.2), 250, 5200)[:at(44)], .6, 5), 58, -18, .30, .45)      # «a missile attack»: a printer in the room starts to write it down
roar = flt(load("launch", 0, 4.6), 38, 1300)                          # the launches themselves, a continent away: weight, not noise
roar = np.stack([fftconvolve(roar[:, c], FAR[:, c]) for c in (0, 1)], 1).astype(np.float32)
roar = np.pad(roar, ((0, max(0, N - len(roar))), (0, 0)))[:N]
r1, r2 = roar * (db(-26) / rms(roar[:at(344)])), (lambda q: q * (db(-29) / rms(q[:at(344)])))(flt(roar, None, 420))
mix[:N] += shift(r2, 57) * curve([(0, -60), (57, -60), (66, 0), (98, 0), (106, -14), (112, -60), (344, -60)]) * (1 - .35 * duck)
mix[:N] += shift(r1, 241) * curve([(0, -60), (241, -60), (246, -2), (271, -3), (272, 0), (306, 0), (310, 0), (332, 2), (344, 8), (346, -40), (362, -80)]) * (1 - .40 * duck)
for f, g in ((112, -24), (127, -19), (161, -16)):                     # nobody speaks: the wall clock does
    put(tick, f, g, .30, .25)
x = flt(load("page", .10, .30), 1500, 9000)[:at(7.5)]                 # «no»: a pencil crosses the word out, one stroke of graphite on paper
put(x * (np.sin(np.pi * np.linspace(0, 1, len(x)) ** .8) ** .7)[:, None].astype(np.float32), 141.2, -12, .04, -.05)
for n, f in enumerate((60, 66, 71, 79, 84, 92, 97)):                  # lines of figures arrive on the display in front of us
    put(flt(rel1 if n % 2 else rel2, 500, 5200), f, -22 - 4 * rng.random(), .15, .1)
put(load("stamp", .44, .75), 166.2, -4.5, .05, -.05)                  # we hear the stamp a frame before we see it
for n, f in enumerate(203 + t for t in (-1.2, 2, 7, 11, 14, 19, 22, 26)):       # the call runs through the cabinet, relay by relay, away from us
    put(H(n * 3 + 1), f, -7 - 1.0 * n - 2 * rng.random(), .08 + .06 * n, -.25 + .07 * n)
put(flt(H(9), None, 2200), 241.5, -9, .25)                            # the flash
for n, f in enumerate(range(250, 308, 5)):                            # one tick for every step of the track; nearer after the cut
    put(flt((rel1, rel2, H(n + 2))[n % 3], 700, 6000 if f >= 272 else 3800), f, (-16 if f >= 272 else -21) - 3 * rng.random(), .10 if f >= 272 else .35, .06 * (-1) ** n)
for n, f in enumerate((308, 312, 318, 324, 330)):                     # «then five»: every new launch closes its own relay, each a little nearer
    put(H(n * 2 + 3), f, -10 + 1.0 * n, .30 - .05 * n, (-.3, .25, -.2, .35, 0)[n])
    put(flt(load("launch", .05, .7), 40, 700) * np.exp(-np.arange(int(.7 * SR)) / SR / .22)[:, None], f, -13 + .8 * n, .35)
# the duty order: everything stops, paper on a desk
put(flt(ev('page', .10, .55), 250, 8000), 346, -11, .04, -.1)
put(flt(ev('cloth', 9.0, .55), 300, 7000), 394, -20, .04, .15)
# no launch button: what his desk really does, a small toggle; then the receiver settling in its cradle
put(tog(0), 455, -9, .06, -.2)
put(flt(rel1, 400, 5000), 473, -15, .10, .15)
put(flt(ev("handset", 5.85, .40), 120, 5000), 501, -10, .05, .05)
# the alarm goes up by itself: the teleprinter in front of us, one line, the return of the carriage, then the word
tp = flt(load("teletype", 1.5, 6), 180, 9000)
put(part(tp[:at(13)], .4, 1), 538, -9, .05, -.1)
put(swi(2), 551, -9, .05, .25), put(H(4), 554.5, -8, .06, -.3)
put(part(tp[at(30):at(30) + at(24)], .4, 3), 555, -7.5, .05, .05)
for n, f in enumerate((580, 584, 589, 594, 600)):                     # and in another room its call arrives
    put(H(n * 2 + 5), f, -11 - 1.4 * n, .45, -.3 + .1 * n)
put(part(flt(load("teletype", 3.6, 1.2), 250, 3800), .6, 8), 583, -19, .45, -.3)
# what will he report? a clock somewhere, paper
for f, g in ((630, -17), (645, -19), (660, -16), (675, -18)):
    put(tick, f, g, .30, .25)
put(flt(ev('page', .30, .30), 400, 7000), 634, -21, .04, .1)
# the crew calls up the racks row by row: a toggle, then the row answers
for n, f in enumerate((3, 8, 13, 19, 25, 31, 37, 43)):
    put((tog, swi)[n % 2](n // 2 + 1), 683 + f, -9 - 2.5 * rng.random(), .22 + .03 * (n % 3), (-.3, .25, .05)[n % 3])
    put(flt(H(n + 8), None, 6000), 683 + f + 2, -13 - 2 * rng.random(), .30, .2)
for n in range(6):                                                    # «no fault»: the whole row holds
    put(flt(H(3 * n + 2), 200, 7000), 735 + 1.6 * n, -11 + .6 * n, .10, -.3 + .1 * n)
put(swi(4), 745, -7, .05)
# only five? five marks on the display
for n, f in enumerate((775, 780, 785, 790, 795)):
    put(flt((rel1, rel2)[n % 2], 600, 5200), f, -9 - n, .10 + .05 * n, (-.3, .3, -.15, .2, 0)[n])
# who starts a nuclear war like this: the weight comes back and grows, the machines with it, until it is cut off
x = flt(np.stack([fftconvolve(load("launch", .6, 3.2)[:, c], FAR[:, c]) for c in (0, 1)], 1), 38, 900).astype(np.float32)[:pos(915) - pos(832)]
mix[pos(832):pos(832) + len(x)] += level(x, -24) * np.interp(np.arange(len(x)) / len(x), (0, .25, .80, .97, 1), (0, .45, 1.6, 2.6, 0))[:, None].astype(np.float32) * (1 - .30 * duck[pos(832):pos(832) + len(x)])
for n, f in enumerate((838, 849, 859, 868, 876, 883, 889, 894, 899, 903, 907, 910)):
    put(flt((H(n + 3), rel1, rel2)[n % 3], 200, 5200), f, -17 + .7 * n, .40 - .02 * n, .3 * (-1) ** n)

# ------------------------------------------------------------------ nothing, for more than a second; then the receiver, before we see it
put(ev("handset", 3.10, .45), 922, -4.0, .04, .05)
put(flt(ev('cloth', 59.6, .30), 300, 7000), 932, -20, .05, .25)
n = pos(1050) - pos(938)
line = level(flt(rng.normal(0, 1, (n, 2)).astype(np.float32), 350, 2900), -37) * (1 + .5 * np.sin(np.arange(n) / SR * 2 * np.pi * 50))[:, None].astype(np.float32)
mix[pos(938):pos(1050)] += line * np.interp(np.arange(n) / SR * FPS, (0, 8, 49, 52, 95, n / SR * FPS), (0, .8, .8, 1.5, 1.5, 0))[:, None].astype(np.float32)
for f, g in ((939, -14), (951, -22)):                                 # the exchange picks up
    put(flt((rel2, rel1)[int(f) % 2], 500, 3200), f, g, .02, .05)
for f, g in ((997, -7), (1001, -13), (1005, -9), (1009, -14), (1013, -10)):      # higher up his line calls: the flap relay, then it holds
    put(flt(H(int(f)), 250, 6500), f, g, .10, .1)
put(tog(3), 1020, -9, .06, -.1)
# he was not sure: only the tubes behind the red word
put(flt(load("fluo2", 0, 1.6), 100, 6500), 1049, -17, .25, -.2)
for f, g in ((1065, -19), (1069, -17)):
    put(flt(rel2, 700, 7000), f, g, .20, -.1)
# about 23 minutes: a real clock, tick and tock in the order they were recorded, on every third jump of the minute hand (founder, 2027-01-01)
rng.random(46)                                                        # the draws of the sound that stood here before: everything after it stays as approved
clock = load("clock", 9.0, 5)
for n, t in enumerate((9.175, 9.450, 9.775, 10.050, 10.370, 10.650, 10.970, 11.255, 11.570)):
    i = int((t - 9.0 - .012) * SR)
    x = flt(clock[i:i + int(.27 * SR)], 160, 11000)
    x *= np.minimum(1, np.minimum(np.arange(len(x)) / 200, np.arange(len(x), 0, -1) / (.12 * SR)))[:, None].astype(np.float32)
    put(x, T.old(T.new(1109) + 6 + 9.96 * n - .36), (-9.5, -11.5)[n % 2], .14, .1)
# nothing came: the tracks are dropped one by one, the panel's contactor lets go
for n in range(5):
    put(flt((rel1, rel2, H(n))[n % 3], 500, 5200), 1210 + 6 * n, -11 - .8 * n, .10, (-.3, -.1, .1, .3, 0)[n])
put(H(3), 1226, -6, .50, .1), put(flt(load("fluo2", 0, .9), 100, 5000), 1227, -24, .5)
# what the satellite saw: no sound of space; a data tick for every point, then nothing but sun
for n, f in enumerate((9, 16, 23, 30, 37)):
    put(flt((rel2, H(n + 11))[n % 2], 700, 6000), 1245 + f, -11 + .4 * n, .06, (.2, -.1, .35, -.3, .1)[n])
put(flt(H(7), 80, 3000), 1301, -13, .12)
# perhaps they would have seen it without him: another room drops the tracks too; a scope turns and finds nothing
for n in range(5):
    put(flt((rel1, H(n + 5))[n % 2], 300, 3600), 1387 + 6 * n, -12 - n, .45, .2 - .1 * n)
put(part(flt(load("teletype", 5.2, .7), 250, 3000), .6, 3), 1367, -16, .5, -.3)
put(swi(5), 1410, -11, .12, -.2), put(flt(rel2, 400, 5000), 1430, -16, .15, .2)
# he did not know
for n, f in enumerate((1454, 1471, 1488)):
    put(foot(n + 5), f, -13 - 2.4 * n, .72 + .07 * n, -.2 - .1 * n)
# in his place: an old wooden chair
put(flt(ev('chair', 4.95, .75), 120, 6500), 1511, -8, .05, 0)
# the question; the set is switched off, a breath of nothing, then the long air of a tunnel and steps that go away in it
put(tick, 1557, -19, .25, .2), put(tick, 1572, -17, .25, .2)
put(load("n881762"), 1591.5, -6, .05)
Q = pos(1597)
n = N - Q
tun = np.stack([fftconvolve(flt(load("room2", 2, n / SR + 1), 70, 1100)[:, c], FAR[:, c])[SR // 2:SR // 2 + n] for c in (0, 1)], 1).astype(np.float32)
mix[Q:N] += level(tun, -28) * np.interp(np.arange(n) / SR * FPS, (0, 10, 40, n / SR * FPS), (0, 1.2, .9, .5))[:, None].astype(np.float32) * (1 - .4 * duck[Q:N])
for k, (t0, f) in enumerate(((3.40, 1621), (3.95, 1636), (3.40, 1651), (3.95, 1666), (3.40, 1682), (3.95, 1698), (3.40, 1715))):
    put(flt(LONG["steps"][int(t0 * SR):int((t0 + .42) * SR)], 90, 4200), f, -13 - 2.2 * k, .55 + .06 * k)

put(swi(5), T.old(T.FOLLOW + 14), -19, .20)                            # the + of the follow mark turns into a check: one small switch, after the last word

# ------------------------------------------------------------------ together
edge = np.ones((N, 1), np.float32)
edge[-at(13):] = np.linspace(1, 0, at(13))[:, None] ** .7
fx = mix[:N] * edge


def measure(x):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=x.astype("<f4").tobytes(), capture_output=True)
    q = p.stderr.decode()
    return [float(re.findall(k, q)[-1]) for k in (r"I:\s+(-?[\d.]+) LUFS", r"LRA:\s+(-?[\d.]+) LU", r"Peak:\s+(-?[\d.]+) dBFS")]


g = db(a.gain)                                                        # one gain for the whole mix, the approved one: a longer ending must not move the story's level
out = (v + fx) * g
o = resample_poly(out, 4, 1, axis=0)
t, lim, q = db(-5), db(-1.7), np.abs(o)
hot = float((q.max(1) > t).mean())                                     # only the tips of the voice's own peaks: a few thousandths of the time
o = np.where(q > t, np.sign(o) * (t + (lim - t) * np.tanh((q - t) / (lim - t))), o)
out = resample_poly(o, 1, 4, axis=0)
sf.write(a.out, out.astype(np.float32), SR, subtype="PCM_24")
sf.write(str(Path(a.out).with_name("room_only.wav")), (fx * g).astype(np.float32), SR, subtype="PCM_24")
MARKS = [("siren", 2, 15), ("first line", 16, 103), ("he said", 111, 135), ("no", 140, 158), ("date", 169, 222), ("track", 236, 298), ("five", 310, 334), ("officer", 346, 434), ("button", 442, 489), ("phone", 499, 528), ("goes up", 540, 618), ("report?", 628, 674), ("crew", 685, 729), ("no fault", 739, 765),
         ("only five", 775, 832), ("who starts", 840, 911), ("SILENCE", 915.5, 921), ("lifts", 932, 982), ("false alarm", 999, 1036), ("not sure", 1054, 1100), ("23 min", 1111, 1186), ("nothing", 1205, 1236), ("satellite", 1247, 1300), ("sun", 1309, 1357), ("perhaps", 1367, 1445), ("not know", 1454, 1502),
         ("his place", 1512, 1550), ("believe?", 1559, 1597), ("slogan 1", 1622, 1665), ("slogan 2", 1674, 1721), ("slogan 3", 1731, 1773)]
seg = lambda x, p, q: 20 * np.log10(rms(x[pos(p):pos(q)]))
I, LRA, TP = measure(out)
print(f"one gain {20 * np.log10(g):.2f} dB; loudness {I:.1f} LUFS, range {LRA:.1f} LU, peak {TP:.1f} dBTP; peaks rounded {hot:.2%} of the time")
for n, p, q in MARKS:
    print(f"  {n:12s} voice {seg(v * g, p, q):6.1f}  room {seg(fx * g, p, q):6.1f}  together {seg(out, p, q):6.1f} dB")
