"""EP.005: the last cut (founder, 2026-12-31: 50-55 s with a closing of 3 s at most, and a silence that breathes before he decides).

The voice was recorded once and is never stretched. Frames of that first timing ("old") become frames of the reel ("new"): gaps
between phrases lose a few frames, always at the tail of a shot, and the silence before he lifts the receiver gains INS frames.
Picture, sound, voice and captions all go through new()/old(), so they cannot drift apart. petrov_time.py makes voice, props and srt."""
import json
import sys
from pathlib import Path

CUT = [(164, 3), (231, 3), (305, 3), (340, 4), (435, 3), (491, 3), (533, 5), (621, 4), (678, 5), (731, 4), (771, 2), (987, 5), (1044, 4), (1105, 4), (1200, 4), (1241, 4), (1361, 4),
       (1446, 4), (1505, 5), (1553, 2), (1600, 19)]                  # (first old frame that goes, how many)
HOLD, INS = 916, 28                                                 # old frame at which time stands still, and for how many frames
LAST = 1778                                                         # the whole slogan has been spoken (old frame)
SLOGAN = ((1622, "لكلِّ قصةٍ رواية،"), (1674, "وهنا ستجدُ رواياتٍ"), (1731, "شكّلتْ عالمَنا الحالي."))   # the official slogan, complete (founder, 2027-01-01)


def new(f):
    """Old frame -> frame of the reel."""
    y = f + (INS if f > HOLD else 0)
    for a, n in CUT:
        y -= min(max(f - a, 0), n)
    return y


def old(g):
    """Frame of the reel -> old frame (inside the held silence: the frame that is held)."""
    lo, hi = 0.0, 1800.0
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if new(m) <= g else (lo, m)
    return round(lo, 3)


ASK = new(1560)                                                     # the last question begins
FOLLOW = int(round(new(1762)))                                       # the follow mark draws itself as the last word is spoken; 13 frames later its + turns into a check
END = FOLLOW + 50                                                   # the check has stood for about a second: the reel is over


def main():
    import numpy as np
    import soundfile as sf
    root = Path(__file__).resolve().parents[1]
    pr = root / "projects/petrov"
    v, r = sf.read(pr / "out/voice.wav", always_2d=True)
    out, w = np.zeros((int(END / 30 * r), v.shape[1])), int(.004 * r)
    marks = sorted([a for a, _ in CUT] + [HOLD])
    seg, p = [], 0
    for a in marks:                                                  # pieces of the untouched recording, laid down at their new places
        seg.append((p, a))
        p = a + dict(CUT).get(a, 0)
    seg.append((p, LAST))
    for a, b in seg:
        i, j, k = int(a / 30 * r), int(b / 30 * r), int(round(new(a + 1e-6 if a else 0) / 30 * r))
        x = v[i:j].copy()
        e = np.minimum(1, np.minimum(np.arange(1, len(x) + 1), np.arange(len(x), 0, -1)) / w)[:, None]
        x = (x * e)[:len(out) - k]
        out[k:k + len(x)] += x
    sf.write(pr / "out/voice_cut.wav", out, r, subtype="PCM_24")
    d = json.loads((pr / "film_reel_old.json").read_text())
    q = lambda f: int(round(new(f)))
    for l in d["lines"] + d["words"]:
        l.update({k: q(l[k]) for k in ("from", "to", "end") if k in l})
    base = q(1555)
    d["endLines"][-1]["end"] = 45                                   # the question leaves as the channel image takes the picture
    d.update(endFrom=base, frames=END, lead=48, cues=[q(1621) - base - 43] + [q(f) - base - 50 for f, _ in SLOGAN[1:]] + [FOLLOW - base - 48], video="projects/petrov/film/reel.mp4", audio="projects/petrov/film/reel.wav")
    (pr / "film_reel.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    strip = lambda s: s.replace("*", "")
    ts = lambda f: "%02d:%02d:%02d,%03d" % (f / 30 // 3600, f / 30 // 60 % 60, f / 30 % 60, round(f / 30 * 1000) % 1000)
    L = [(l["from"], l["end"], strip(l["t"])) for l in d["lines"]] + [(base + l["from"], base + l["end"], strip(l["t"])) for l in d["endLines"]] + [(max(q(f), base + d["endLines"][-1]["end"]), q(SLOGAN[i + 1][0]) if i < 2 else END - 1, t) for i, (f, t) in enumerate(SLOGAN)]
    (pr / "out/petrov.ar.srt").write_text("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(L, 1)))
    print(f"{END} frames, {END / 30:.2f} s; closing from {ASK} ({(END - ASK) / 30:.2f} s); picture cut {base}, {q(1619)}; silence {new(911):.0f}-{new(922):.0f}")


if __name__ == "__main__":
    sys.exit(main())
