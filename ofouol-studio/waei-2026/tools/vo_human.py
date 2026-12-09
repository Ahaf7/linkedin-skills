"""vo_human.py: the trainee's own recorded narration for the films (one phone recording per film).

    $PY tools/vo_human.py build film-1 [--check]     # cut, clean and time the recording; writes the timeline
    $PY tools/vo_human.py build all [--check]

Reads reference/voice/original/<file> (git-ignored: a person's voice in a public repo), mapped per film in
scripts/voice_human.json. Nothing is generated: the words are the trainee's, only cut, spaced and cleaned.

1. Whisper word times (cached) are aligned to the script's words, so every line and every phrase (the parts
   between the pause marks ⏸ / ⏸⏸) gets a start and an end; each cut is then moved into the nearest silence of
   the recording (or its quietest point when the reading runs on).
2. Silences inside a line are kept as read but capped (CAPS): a ⏸ pause, a ⏸⏸ pause and any other pause have a
   ceiling, lowered step by step only when the film would not fit 90 s otherwise. Lines are spaced by the script's
   gaps, as for the synthetic narration (vo_gemini.fit: gaps first, then at most 6 % tempo).
3. The sound is the recording as read: only a high-pass under the voice (rumble, handling) and one gain for the
   whole film, so the reader's own tone and dynamics stay (CHAIN; the trainee preferred it to the EQ'd, de-essed,
   compressed version, 2026-12-09). The matching EQ below is now used only on a copy for finding the cuts
   (CUT_EQ); HUMAN_EQ=0.7 puts it back on the sound.

Writes the same files as tools/vo_audar.py build (timelines/film-N.json, public/vo/raw|clean/film-N.wav, the
line files tools/mg.py mixes from), with vo.engine.engine = "human recording", which the on-screen disclosure
and the delivery notes read.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vo import FPS, LINES, SR, STUDIO, ROOT, display_text, read_mono, resample, write_mono  # noqa: E402
import vo_gemini as G  # noqa: E402

MAP = ROOT / "scripts" / "voice_human.json"
REC = ROOT / "reference" / "voice" / "original"
CACHE = STUDIO / ".cache" / "human"
VERSION = "h6"

# Two 12 dB/oct high-passes at 72 Hz (rumble, handling), nothing else: no EQ, de-esser or compressor on the voice
# (until h5: matching EQ 0.7, deesser=i=0.4:m=0.5:f=0.5, acompressor=threshold=-24dB:ratio=2.6:attack=6:release=130:
# makeup=2.5:knee=4). Octave bands before and after are kept in the timeline.
CHAIN = "highpass=f=72,highpass=f=72"

# Matching EQ: the recordings are dull (1-3 kHz, where clarity lives, 40-50 dB under the 125 Hz peak, against
# about 10 in normal speech). Each recording's long-term spectrum is pulled part of the way (STRENGTH) toward
# TARGET, a smooth long-term spectrum of clear male speech (third octaves, dB; peak near 250 Hz, about -10 dB
# at 2 kHz and -16 dB at 8 kHz, the shape of published long-term average speech spectra), with the correction
# kept within MAX_CUT..MAX_BOOST. A linear-phase FIR (no phase smear), then CHAIN.
TARGET = {63: -22, 79: -14, 99: -6, 125: -2, 157: -1, 198: 0, 250: 0, 315: 0, 397: -1, 500: -2, 630: -3,
          794: -5, 1000: -7, 1260: -8.5, 1587: -9.5, 2000: -10.5, 2520: -11, 3175: -12.5, 4000: -13.5,
          5040: -14.5, 6350: -15, 8000: -16.5, 10079: -18, 12699: -21}
STRENGTH = float(os.environ.get("HUMAN_EQ", "0"))    # on the sound: 0 = the recording as read
CUT_EQ = 0.7     # on the copy the cuts, pauses and phrase times are found on (kept from h5, so the timing holds)
MAX_BOOST, MAX_CUT = 18.0, 15.0

# ceilings (s) for silences inside a line: at a ⏸ mark, at a ⏸⏸ mark, anywhere else; tried in order
CAPS = [{"p1": 0.75, "p2": 1.15, "in": 0.45},
        {"p1": 0.60, "p2": 0.95, "in": 0.38},
        {"p1": 0.48, "p2": 0.80, "in": 0.30},
        {"p1": 0.38, "p2": 0.65, "in": 0.24}]
LEAD, TAIL = 0.05, 0.25          # silence around each line, as in the synthetic lines
PRE, POST = 0.03, 0.08           # kept around each phrase's speech (onsets and word tails)


# ----------------------------------------------------------------- recording and words
def decode(p: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def sha(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:16]


def whisper_words(p: Path, x: np.ndarray):
    """[(word, start, end)] of the whole recording (Whisper, cached per file and model)."""
    model = os.environ.get("ASR_MODEL", "medium")
    c = CACHE / f"{sha(p)}_{model.replace('/', '_')}.json"
    if c.exists():
        return [tuple(w) for w in json.loads(c.read_text())]
    out, _ = G.whisper().transcribe(resample(x, SR, 16000), language="ar", beam_size=5, word_timestamps=True,
                                    vad_filter=False)
    ws = [(w.word, w.start, w.end) for o in out for w in (o.words or [])]
    CACHE.mkdir(parents=True, exist_ok=True)
    c.write_text(json.dumps(ws, ensure_ascii=False))
    return ws


def split_phrases(text: str):
    """[(phrase text, mark after it: '', '⏸' or '⏸⏸')] as the other narration tools split a line."""
    parts = re.split(r"(⏸⏸|⏸)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = parts[i].strip()
        if ph:
            out.append((ph, parts[i + 1] if i + 1 < len(parts) else ""))
    return out


def align(lines, ws):
    """Times of every phrase of every line: {(line, k): [start, end]} from Whisper words.
    Script and Whisper tokens are matched with difflib; unmatched script words take the time of the Whisper
    words they replace (by position) or, when Whisper missed them, of their neighbours."""
    ref, owner = [], []
    for ln in lines:
        for k, (ph, _) in enumerate(split_phrases(ln["text"])):
            for tok in G.norm_words(display_text(ph.replace("**", ""))):
                ref.append(tok)
                owner.append((ln["id"], k))
    hyp, ht = [], []
    for w, s, e in ws:
        toks = G.norm_words(w)
        n = sum(len(t) for t in toks) or 1
        t = s
        for tok in toks:
            d = (e - s) * len(tok) / n
            hyp.append(tok)
            ht.append((t, t + d))
            t += d
    times = [None] * len(ref)
    sm = SequenceMatcher(None, ref, hyp, autojunk=False)
    inserted = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = ht[j1 + k]
        elif op == "replace":
            a, b = ht[j1][0], ht[j2 - 1][1]
            n = i2 - i1
            for k in range(n):
                times[i1 + k] = (a + (b - a) * k / n, a + (b - a) * (k + 1) / n)
        elif op == "insert" and j2 - j1 >= 3:
            inserted.append((round(ht[j1][0], 2), " ".join(hyp[j1:j2])))
    for i in range(len(times)):                      # words Whisper missed: between their neighbours
        if times[i] is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev)
            times[i] = (prev, max(prev, nxt))
    span = {}
    for (key, (s, e)) in zip(owner, times):
        if key in span:
            span[key][1] = e
        else:
            span[key] = [s, e]
    matched = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(ref))
    return span, matched, inserted


# ----------------------------------------------------------------- cuts at silences
def threshold(db):
    return max(-58.0, float(np.percentile(db, 97)) - 40.0)


def activity(x):
    db, hp = G.frame_db(x, SR)
    return db, hp, db >= threshold(db)


def quiet_runs(active, hp, min_len=0.08):
    out, i, n = [], 0, len(active)
    while i < n:
        if not active[i]:
            j = i
            while j < n and not active[j]:
                j += 1
            if (j - i) * hp / SR >= min_len:
                out.append((i * hp / SR, j * hp / SR))
            i = j
        else:
            i += 1
    return out


def cut_between(a_end, b_start, runs, db, hp, win=0.30):
    """(end of A, start of B): the silence between two neighbouring phrases, or the quietest point."""
    lo, hi = min(a_end, b_start) - win, max(a_end, b_start) + win
    best, ov_best = None, 0.0
    for s, e in runs:
        ov = min(e, hi) - max(s, lo)
        if ov > ov_best:
            best, ov_best = (s, e), ov
    if best:
        return best[0], best[1]
    i0, i1 = int(max(0, lo) * SR / hp), int(hi * SR / hp)
    k = i0 + int(np.argmin(db[i0:i1 + 1])) if i1 > i0 else i0
    t = k * hp / SR + 0.01
    return t, t


def merge_runs(runs, min_speech=0.08):
    """Silences split only by a click or a breath shorter than min_speech count as one."""
    out = []
    for s_, e_ in runs:
        if out and s_ - out[-1][1] < min_speech:
            out[-1] = (out[-1][0], e_)
        else:
            out.append((s_, e_))
    return out


def phrase_cuts(lines, span, x):
    """[(line id, k, start, end, silence after (s), joined to the next phrase)] for every phrase.

    Whisper's word times drift by up to a second around pauses (a word placed inside the silence after it),
    so the boundaries are chosen jointly: every boundary between two phrases takes its own silence of the
    recording, in order, or (where the reader ran on) the quietest point. A Viterbi search scores each choice by
    (a) how far the silence is from Whisper's boundary, (b) its length, a little longer is likelier, and (c) how
    well the speech it leaves to each phrase matches that phrase's letters at the reader's own pace.
    A cut keeps PRE/POST of the silence (at most half of it) on each side; joined phrases keep no margins (they
    would repeat a sliver of audio), get no fades and no pause."""
    db, hp, act = activity(x)
    runs = merge_runs(quiet_runs(act, hp))
    cum = np.concatenate([[0], np.cumsum(act)])

    fr0 = lambda t: int(max(0.0, t) * SR / hp)                              # noqa: E731

    def active(a, b):
        ia, ib = int(max(0, a) * SR / hp), int(max(0, b) * SR / hp)
        return (cum[min(ib, len(cum) - 1)] - cum[min(ia, len(cum) - 1)]) * hp / SR

    keys, letters, line_end = [], [], []
    for ln in lines:
        phs = split_phrases(ln["text"])
        for k, (ph, _) in enumerate(phs):
            keys.append((ln["id"], k))
            letters.append(max(1, len("".join(G.norm_words(display_text(ph.replace("**", "")))))))
            line_end.append(k == len(phs) - 1)
    starts = [span[k][0] for k in keys]
    ends = [span[k][1] for k in keys]
    onset, offset = starts[0], ends[-1]
    for s_, e_ in runs:                    # first onset / last offset: the speech island around the first/last word
        if s_ <= onset <= e_ + 0.3:
            onset = min(e_, onset)
        if s_ - 0.3 <= offset <= e_:
            offset = max(s_, offset)
    rate = active(onset, offset) / sum(letters)          # seconds of speech per letter, this reader
    n = len(keys)
    W_T, W_P, W_LEN, JOIN, JOIN_LINE = 1.0, 0.6, 3.0, 0.8, 2.5

    def cands(i):                            # boundary i: between phrase i and i+1
        lo, hi = min(ends[i], starts[i + 1]), max(ends[i], starts[i + 1])
        out = []
        for j, (s_, e_) in enumerate(runs):
            if e_ < lo - 2.0 or s_ > hi + 2.0 or s_ <= onset or e_ >= offset:
                continue
            dist = max(0.0, lo - e_, s_ - hi)
            out.append((s_, e_, W_T * dist - W_P * min(e_ - s_, 1.2) * (1.3 if line_end[i] else 1.0)))
        # Where the reader ran on: a join at a dip of the level INSIDE the speech near Whisper's boundary; the
        # letters prior picks among them. (The quietest point of the window may lie in a silence, at the edge of
        # the speech island: a join there leaves the next phrase no speech and pushes the cut into a later word.
        # The deepest dips inside speech are mostly stop closures inside a word, so depth is not scored.)
        i0, i1 = fr0(lo - 0.6), fr0(hi + 0.6)
        w = max(1, int(0.03 * SR / hp))
        dips = [k for k in range(max(i0, w), min(i1, len(db) - w))
                if act[k] and db[k] <= db[k - w:k + w + 1].min() + 1e-9
                and not any(s_ - 0.03 <= k * hp / SR <= e_ + 0.03 for s_, e_ in runs)]
        for k in sorted(dips, key=lambda k: max(0.0, lo - k * hp / SR, k * hp / SR - hi))[:8]:
            t = k * hp / SR + 0.01
            out.append((t, t, (JOIN_LINE if line_end[i] else JOIN) + W_T * max(0.0, lo - t, t - hi)))
        if not dips:
            t = (i0 + int(np.argmin(db[i0:i1 + 1]))) * hp / SR + 0.01 if i1 > i0 else lo
            out.append((t, t, JOIN_LINE if line_end[i] else JOIN))
        return out

    def len_cost(k, a, b):
        A, E = active(a, b), letters[k] * rate
        if b - a < 0.08 or A < 0.04:
            return float("inf")
        return W_LEN * float(np.log((A + 0.05) / (E + 0.05))) ** 2

    C = [cands(i) for i in range(n - 1)]
    best = [[(c[2] + len_cost(0, onset, c[0]), -1) for c in C[0]]] if n > 1 else []
    for i in range(1, n - 1):
        row = []
        for c in C[i]:
            opt = (float("inf"), -1)
            for jp, cp in enumerate(C[i - 1]):
                if c[0] <= cp[1] or best[i - 1][jp][0] == float("inf"):
                    continue
                v = best[i - 1][jp][0] + c[2] + len_cost(i, cp[1], c[0])
                if v < opt[0]:
                    opt = (v, jp)
            row.append(opt)
        best.append(row)
    chosen = []
    if n > 1:
        last = [best[-1][j][0] + len_cost(n - 1, C[-1][j][1], offset) for j in range(len(C[-1]))]
        j = int(np.argmin(last))
        if last[j] == float("inf"):
            raise SystemExit("no consistent set of cuts found")
        for i in range(n - 2, -1, -1):
            chosen.append(C[i][j])
            j = best[i][j][1]
        chosen.reverse()
    thr = threshold(db)
    fr = lambda t: int(max(0.0, t) * SR / hp)                               # noqa: E731

    def tail_end(a, limit):
        """End of the speech before a silence starting at a: a stop's release (the «ك» of «وعيك» comes 0.2 s
        after its closure) within 0.35 s still belongs to the word, and a weak ending (ه، ف، س) runs on while
        the level stays within 12 dB under the threshold (at most 0.25 s)."""
        i0, i1 = fr(a), fr(min(limit, a + 0.35))
        idx = np.where(act[i0:i1])[0]
        k = i0 + idx[-1] + 2 if len(idx) else i0
        kmax = min(len(db), k + fr(0.25), fr(limit))
        while k < kmax and db[k] > thr - 12:
            k += 1
        return k * hp / SR

    def head_start(b, limit):
        """Start of the speech after a silence ending at b: an onset blip within 0.35 s and a weak start
        (at most 0.15 s back) belong to the word."""
        i0, i1 = fr(max(limit, b - 0.35)), fr(b)
        idx = np.where(act[i0:i1])[0]
        k = i0 + idx[0] if len(idx) else i1
        kmin = max(0, k - fr(0.15), fr(limit))
        while k > kmin and db[k - 1] > thr - 12:
            k -= 1
        return k * hp / SR

    out_s, out_e = [0.0] * n, [0.0] * n
    out_s[0] = max(0.0, head_start(onset, onset - 0.5) - PRE)
    out_e[-1] = min(len(x) / SR, tail_end(offset, offset + 0.6) + POST)
    gap, joined = [0.0] * n, [False] * n
    for i, (a, b, _) in enumerate(chosen):
        if b - a < 1e-6:
            out_e[i] = out_s[i + 1] = a
            joined[i] = True
            continue
        te, hs = tail_end(a, b), head_start(b, a)
        if hs - te < PRE + POST:                     # the speech fills the pause: cut once, in the middle
            m = (te + hs) / 2 if hs > te else te
            out_e[i] = out_s[i + 1] = m
            joined[i] = True
            continue
        out_e[i] = te + POST
        out_s[i + 1] = hs - PRE
        gap[i] = out_s[i + 1] - out_e[i]
    return [(lid, k, out_s[i], out_e[i], gap[i], joined[i]) for i, (lid, k) in enumerate(keys)]


def squeeze(seg, cap, aud=None):
    """Shorten the pauses inside one phrase to at most cap seconds (10 ms crossfades). The pauses are found on seg
    and cut from aud (the same samples of the sound, when the analysis copy differs from it)."""
    db, hp, act = activity(seg)
    runs = [(s, e) for s, e in quiet_runs(act, hp, 0.12) if s > 0.05 and e < len(seg) / SR - 0.05]
    seg = seg if aud is None else aud
    if not runs:
        return seg
    pieces, t, xf = [], 0, int(0.01 * SR)
    for s, e in runs:
        if e - s <= cap:
            continue
        a = int((s + cap / 2) * SR)
        b = int((e - cap / 2) * SR)
        pieces.append(seg[t:a])
        t = b
    pieces.append(seg[t:])
    out = pieces[0]
    for p in pieces[1:]:
        if len(out) > xf and len(p) > xf:
            r = np.linspace(0, 1, xf, dtype=np.float32)
            out = np.concatenate([out[:-xf], out[-xf:] * (1 - r) + p[:xf] * r, p[xf:]])
        else:
            out = np.concatenate([out, p])
    return out


def fade(seg, ms=8, start=True, end=True):
    n = min(len(seg) // 2, int(ms / 1000 * SR))
    if n:
        r = np.linspace(0, 1, n, dtype=np.float32)
        seg = seg.copy()
        if start:
            seg[:n] *= r
        if end:
            seg[-n:] *= r[::-1]
    return seg


def line_audio(ln, cuts, x, cap, xa=None):
    """One line: its phrases as read, pauses kept up to the caps (found on x, taken from the sound xa). Returns raw, meta.
    Phrases joined in the reading stay one piece of audio; the line's own edges always get a short fade."""
    phs = split_phrases(ln["text"])
    mine = [c for c in cuts if c[0] == ln["id"]]
    pieces, times, t = [np.zeros(int(LEAD * SR), np.float32)], [], LEAD
    prev_joined = False
    for i, ((ph, mark), (_, k, s, e, gap, joined)) in enumerate(zip(phs, mine)):
        last = i == len(mine) - 1
        a, b = int(round(s * SR)), int(round(e * SR))
        seg = squeeze(x[a:b], cap["in"], None if xa is None else xa[a:b])
        seg = fade(seg, start=not prev_joined, end=last or not joined)
        pieces.append(seg)
        times.append({"text": display_text(ph), "start": round(t, 3), "end": round(t + len(seg) / SR, 3)})
        t += len(seg) / SR
        if mark and not joined:
            p = min(gap, cap["p2" if mark == "⏸⏸" else "p1"])
            pieces.append(np.zeros(int(p * SR), np.float32))
            t += p
        prev_joined = joined and not last
    pieces.append(np.zeros(int(TAIL * SR), np.float32))
    raw = np.concatenate(pieces)
    return raw, {"phrases": times, "dur": round(len(raw) / SR, 3)}


# ----------------------------------------------------------------- matching EQ
def third_octaves(x):
    """Centres (Hz) and long-term levels (dB) of the speech frames of x in third-octave bands."""
    n = 8192
    _, hp, act = activity(x)
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hp][: len(act)]
    fr = fr[act[: len(fr)]]
    p = (np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2).mean(0)
    f = np.fft.rfftfreq(n, 1 / SR)
    cs = np.array(sorted(TARGET), float)
    return cs, np.array([10 * np.log10(p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-20) for c in cs])


def match_eq(x, strength=None):
    """x through the matching FIR. Returns (y, correction dB per third octave)."""
    strength = STRENGTH if strength is None else strength
    cs, R = third_octaves(x)
    T = np.array([TARGET[int(c)] for c in cs], float)
    D = (T - T.max()) - (R - R.max())
    D = np.convolve(np.pad(D, 1, mode="edge"), np.ones(3) / 3, mode="valid")      # smooth over neighbours
    D = strength * (D - np.median(D))
    D = np.clip(D, -MAX_CUT, MAX_BOOST)
    N = 4096
    fb = np.fft.rfftfreq(N, 1 / SR)
    lf = np.log2(np.clip(fb, cs[0], None))
    Db = np.interp(lf, np.log2(cs), D)
    Db = np.where(fb > 14000, Db[np.searchsorted(fb, 14000)] * np.clip((18000 - fb) / 4000, 0, 1), Db)
    h = np.fft.irfft(10 ** (Db / 20), n=N)
    h = np.roll(h, N // 2) * np.hanning(N)
    from scipy.signal import fftconvolve
    y = fftconvolve(x, h)[N // 2: N // 2 + len(x)].astype(np.float32)
    return y, {int(c): round(float(d), 1) for c, d in zip(cs, D)}


# ----------------------------------------------------------------- measures for the log
def bands(x):
    """Long-term level (dB) of the speech in octave bands, relative to the 500-1000 Hz band."""
    n = 4096
    _, hp, act = activity(x)
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hp][: len(act)]
    fr = fr[act[: len(fr)]]
    if not len(fr):
        return {}
    p = (np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2).mean(0)
    f = np.fft.rfftfreq(n, 1 / SR)
    edges = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    lv = {f"{a}": 10 * np.log10(p[(f >= a) & (f < b)].sum() + 1e-20) for a, b in zip(edges, edges[1:])}
    ref = lv["500"]
    return {k: round(v - ref, 1) for k, v in lv.items()}


# ----------------------------------------------------------------- build
def build(film, check=False):
    M = json.loads(MAP.read_text())["films"][film]
    src = REC / M["file"]
    F = G.script()["films"][film]
    x0 = decode(src)
    x, _ = match_eq(x0, CUT_EQ)                          # analysis copy: cuts, pauses, phrase times
    x = x / (np.abs(x).max() + 1e-9) * 0.5
    xa, eq = match_eq(x0) if STRENGTH > 0 else (x0, {})  # the sound
    xa = xa / (np.abs(xa).max() + 1e-9) * 0.5
    ws = whisper_words(src, x0)
    span, matched, inserted = align(F["lines"], ws)
    if inserted:
        print(f"  {film}: Whisper heard extra words (a repeated take?): {inserted}")
    cuts = phrase_cuts(F["lines"], span, x)
    tl_p = ROOT / "timelines" / f"{film}.json"
    old = json.loads(tl_p.read_text())
    # time after the speech (hold, sources card, end card): fixed per film; kept, because before the next
    # render durationSec still belongs to the previous narration
    overhead = old.get("overhead") or old["durationSec"] - old["voEnd"]
    start = F.get("start", 2.0)
    budget = G.MAX_TOTAL - overhead - start
    for level, cap in enumerate(CAPS):
        lines = [(ln, *line_audio(ln, cuts, x, cap, xa)) for ln in F["lines"]]
        gaps = [0.0] + [ln.get("gap", 1.0) for ln, *_ in lines[1:]]
        lens = [m["phrases"][-1]["end"] if i == len(lines) - 1 else m["dur"] for i, (_, _, m) in enumerate(lines)]
        gaps2, tempo = G.fit(lens, list(gaps), budget)
        fits = sum(lens) / tempo + sum(gaps2) <= budget + 0.05
        if fits and (tempo <= 1.0 or level == len(CAPS) - 1):
            break
    if not fits:
        raise SystemExit(f"{film}: the reading ({sum(lens):.1f} s with pauses capped) does not fit {budget:.1f} s")
    gaps = gaps2
    print(f"  {film}: words matched {matched:.2f}, pause caps level {level} {cap}, tempo {tempo:.3f}")
    raws, procs = [], []
    for ln, raw, meta in lines:
        xx = raw if tempo <= 1.0 else G._ff(raw, f"rubberband=tempo={tempo:.4f}")
        y = G._ff(xx, CHAIN)
        y = y[: len(xx)] if len(y) >= len(xx) else np.pad(y, (0, len(xx) - len(y)))
        raws.append(xx)
        procs.append(y)
    gain = 0.5 / (max(np.abs(y).max() for y in procs) + 1e-9)       # one gain for the whole film
    cleans = [y * gain for y in procs]
    segs, t_film, src_t = [], start, 0.0
    for i, ((ln, raw, meta), xx, clean) in enumerate(zip(lines, raws, cleans)):
        k = len(xx) / len(raw)
        mine = json.dumps([c[2:] for c in cuts if c[0] == ln["id"]])       # the cuts too: a new cut is new audio
        ch = hashlib.sha1(f"{VERSION}|{sha(src)}|{ln['id']}|{json.dumps(cap)}|{tempo:.4f}|{CHAIN}|{STRENGTH}|{CUT_EQ}|{json.dumps(eq)}|{mine}"
                          .encode()).hexdigest()[:12]
        write_mono(LINES / f"{ch}_clean.wav", clean)
        t_film += gaps[i]
        dur = len(xx) / SR
        ph = [{"text": p["text"], "at": round(t_film + p["start"] * k, 3), "end": round(t_film + p["end"] * k, 3)}
              for p in meta["phrases"]]
        segs.append({"line": ln["id"], "text": display_text(ln["text"]), "srcStart": round(src_t, 3),
                     "srcEnd": round(src_t + dur, 3), "at": round(t_film, 3), "end": round(t_film + dur, 3),
                     "speechEnd": ph[-1]["end"], "big": bool(ln.get("big")), "cache": ch, "phrases": ph})
        src_t += dur
        t_film += dur
    (ROOT / "public" / "vo" / "raw").mkdir(parents=True, exist_ok=True)
    (ROOT / "public" / "vo" / "clean").mkdir(parents=True, exist_ok=True)
    write_mono(ROOT / "public" / "vo" / "raw" / f"{film}.wav", np.concatenate(raws))
    write_mono(ROOT / "public" / "vo" / "clean" / f"{film}.wav", np.concatenate(cleans))
    before, after = bands(x0), bands(np.concatenate(cleans))
    engine = {"engine": "human recording: the trainee's own voice (no speech generation)", "kind": "human",
              "source": f"reference/voice/original/{M['file']}", "sha1_16": sha(src), "chain": CHAIN,
              "eq_strength": STRENGTH, "eq_db": eq, "cut_eq_strength": CUT_EQ, "pause_caps": cap, "tempo": round(tempo, 3), "words_matched": round(matched, 3),
              "octave_bands_before": before, "octave_bands_after": after, "version": VERSION}
    tl = {"film": film, "slug": F["slug"], "track": F["track"], "fps": FPS, "durationSec": old.get("durationSec"),
          "vo": {"src": f"public/vo/clean/{film}.wav", "engine": engine, "segments": segs},
          "voEnd": segs[-1]["speechEnd"], "overhead": round(overhead, 3),
          "cues": old.get("cues", {}), "endCard": old.get("endCard", {})}
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{film}: human voice, {len(segs)} lines, speech {segs[0]['at']:.1f}s -> {segs[-1]['speechEnd']:.1f}s "
          f"(projected film {segs[-1]['speechEnd'] + overhead:.1f}s)")
    print(f"  bands before {before}\n  bands after  {after}")
    if check:
        rep = []
        for s, y in zip(segs, cleans):
            hyp, _ = G.transcribe(y, SR)
            rep.append({"line": s["line"], "ref": s["text"], "asr": hyp, "word_match": G.word_match(s["text"], hyp)})
            print(f"  ASR {s['line']:4s} {rep[-1]['word_match']:5.2f}  {hyp}")
        (ROOT / "timelines" / f"{film}.asr.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return tl


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) == 2 and args[0] == "build":
        films = sorted(json.loads(MAP.read_text())["films"]) if args[1] == "all" else [args[1]]
        for f in films:
            build(f, check="--check" in sys.argv)
    else:
        print(__doc__)
