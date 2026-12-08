"""vo.py: free synthetic Arabic voice-over for the five films (local Piper engine).

    python3 tools/vo.py film-5            # synthesise (cached per line), clean, time, write timeline
    python3 tools/vo.py film-5 --check    # also transcribe every line back with Whisper (small)

Reads scripts/vo_v3.json. Each line is split at its pause marks (⏸ 0.32 s, ⏸⏸ 0.95 s); every
phrase is synthesised on its own so pauses and caption timings are exact. Output:
  public/vo/raw/film-N.wav      the raw engine output, lines back to back
  public/vo/clean/film-N.wav    the same after the voice chain (pitch -1 st, EQ, de-ess, compressor)
  timelines/film-N.json         line and phrase times (source of truth for picture and sound)
No voice is cloned: the model is a published stock voice (rhasspy/piper-voices, ar_JO-kareem-medium).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT.parent
TTS = STUDIO / ".cache" / "tts"
LINES = TTS / "lines"
MODEL = TTS / "ar_JO-kareem-medium.onnx"
SR = 48000
FPS = 30
PAUSE = {"⏸": 0.32, "⏸⏸": 0.95}
CHAIN = ("rubberband=pitch={pitch}:formant=preserved,highpass=f=70,"
         "equalizer=f=140:t=q:w=0.9:g=2.5,equalizer=f=330:t=q:w=1.0:g=-2.5,"
         "equalizer=f=3000:t=q:w=1.2:g=2.0,equalizer=f=7500:t=q:w=1.5:g=1.0,deesser=i=0.3,"
         "acompressor=threshold=-21dB:ratio=3:attack=6:release=140:makeup=3")
VERSION = "v6"

_TASHKEEL_DROP = re.compile("[ؐ-ٌؚ-ِْ-ٰٟۖ-ۭ]")


def display_text(s: str) -> str:
    """On-screen form (PROMPT 5.2): no harakat; keep only shadda (U+0651) and tanween fath (U+064B)."""
    s = s.replace("**", "").replace("⏸⏸", " ").replace("⏸", " ")
    s = _TASHKEEL_DROP.sub("", s)
    return "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")).strip()


def phrases(text: str, say=None):
    """[(phrase_text_for_engine, phrase_display, pause_after_s, stressed)]

    say: optional {written: spoken} respellings applied to the engine text only (the screen keeps
    the written form), e.g. {"فَالاعْتِدالُ": "فَلِعْتِدالُ"} so espeak does not voice the wasl alif."""
    parts = re.split(r"(⏸⏸|⏸)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = parts[i].strip()
        if not ph:
            continue
        pause = PAUSE.get(parts[i + 1], 0.0) if i + 1 < len(parts) else 0.0
        stressed = "**" in ph
        eng = ph.replace("**", "").replace("«", "").replace("»", "")
        eng = re.sub(r"…\s*$", "", eng).replace("…", "،").strip()
        eng = pausal(eng)
        for a_, b_ in (say or {}).items():          # keys as they stand after the pausal form
            eng = eng.replace(a_, b_)
        out.append((engine_text(eng), display_text(ph), pause, stressed))
    return out


_PUNCT = ".،؛:؟!»«\"' "
_FINAL_VOWELS = "\u064C\u064D\u064E\u064F\u0650\u0652"


def _pausal_word(w):
    """Waqf: drop the final short vowel / tanween before a pause (tanween fath on alif → long a) and
    voice a final ة as a soft h. No sukun is written on other final letters: espeak-ng then keeps a
    light release vowel on some (لَك → 'laka'), which an A/B with Whisper medium on 7 lines × 2 takes
    preferred (6.02 vs 5.05 word match) over a clipped final consonant."""
    tail = ""
    while w and w[-1] in _PUNCT:
        tail, w = w[-1] + tail, w[:-1]
    w = re.sub("([\u064B-\u0650\u0652])\u0651", "\u0651\\1", w)
    w = w.replace("\u064Bا", "ا").replace("ا\u064B", "ا")
    if w.endswith("\u064Bى"):
        w = w[:-2] + "ى"
    while w and (w[-1] in _FINAL_VOWELS or w[-1] == "\u064B"):
        w = w[:-1]
    if w.endswith("ة"):
        w = w[:-1] + "ه\u0652"
    return w + tail


_AR = "\u0621-\u064A"
_HARAKA = "\u064B-\u0652"


def engine_text(s):
    """Normalise hand vowelling for espeak-ng (Piper's phonemiser).

    1. Shadda must precede its vowel: Unicode canonical order puts the vowel first (fatha ccc 30 <
       shadda ccc 33) and espeak then drops the vowel (السِّلْسِلَة → 'asssls…', النَّزاهة → 'annnz…').
    2. A bare long ي after an unvowelled consonant gets its kasra, so تَوْقيع reads tawqīʕ and not
       tawqiʕ (a damma before و would make espeak voice the silent alif of قالوا, so و is left alone).
    3. A bare و/ي before alif inside a word is a consonant: الدَّواء = ad-dawāʔ, not ad-dauʔ.
    """
    s = re.sub("([\u064B-\u0650\u0652])\u0651", "\u0651\\1", s)
    s = re.sub(f"([{_AR}])(?=ي(?![{_HARAKA}]))", lambda m: m.group(1) if m.group(1) in "اويىءةأإآ" else m.group(1) + "\u0650", s)
    s = re.sub(f"([وي])(?=ا[{_AR}])", "\\1\u064E", s)
    return s


def pausal(phrase):
    """Pausal form at every pause and at commas/full stops inside the phrase."""
    toks = phrase.split(" ")
    for i, tk in enumerate(toks):
        if i == len(toks) - 1 or (tk and tk[-1] in "،؛:.؟!"):
            toks[i] = _pausal_word(tk)
    return " ".join(toks)


_VOICE = None


def voice():
    global _VOICE
    if _VOICE is None:
        import warnings
        warnings.filterwarnings("ignore")
        from piper import PiperVoice
        _VOICE = PiperVoice.load(str(MODEL))
        try:
            _VOICE.use_tashkeel = False          # the scripts are fully vowelled by hand
        except Exception:
            pass
    return _VOICE


def synth(text: str, speed: float, noise=0.6, noise_w=0.75) -> np.ndarray:
    from piper import SynthesisConfig
    cfg = SynthesisConfig(length_scale=speed, noise_scale=noise, noise_w_scale=noise_w, normalize_audio=True)
    chunks = list(voice().synthesize(text, syn_config=cfg))
    x = np.concatenate([c.audio_float_array for c in chunks]).astype(np.float32)
    sr = chunks[0].sample_rate
    return x, sr


def trim(x, sr, thr_db=-42, pre=0.03, post=0.07):
    env = np.abs(x)
    k = max(1, int(0.01 * sr))
    env = np.convolve(env, np.ones(k) / k, "same")
    on = np.where(env > 10 ** (thr_db / 20))[0]
    if not len(on):
        return x
    a, b = max(0, on[0] - int(pre * sr)), min(len(x), on[-1] + int(post * sr))
    y = x[a:b].copy()
    f = min(len(y) // 4, int(0.012 * sr))
    if f > 1:
        y[:f] *= np.linspace(0, 1, f)
        y[-f:] *= np.linspace(1, 0, f)
    return y


def resample(x, sr_in, sr_out=SR):
    from scipy.signal import resample_poly
    from math import gcd
    g = gcd(sr_in, sr_out)
    return resample_poly(x, sr_out // g, sr_in // g).astype(np.float32)


def write_mono(path, x, sr=SR):
    x = np.clip(np.asarray(x, np.float32), -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def read_mono(path):
    with wave.open(str(path), "rb") as w:
        n, ch, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        a = np.frombuffer(w.readframes(n), "<i2").astype(np.float32) / 32768
    a = a.reshape(-1, ch).mean(1)
    return a, sr


def line_audio(film: str, ln: dict, pitch_st: float):
    """Synthesise one line phrase by phrase (cached). Returns raw48, clean48, phrase times."""
    key = json.dumps([VERSION, ln["text"], ln.get("speed", 1.15), pitch_st, ln.get("say")], ensure_ascii=False)
    h = hashlib.sha1(key.encode()).hexdigest()[:12]
    LINES.mkdir(parents=True, exist_ok=True)
    raw_p, clean_p, meta_p = LINES / f"{h}_raw.wav", LINES / f"{h}_clean.wav", LINES / f"{h}.json"
    if raw_p.exists() and clean_p.exists() and meta_p.exists():
        raw, _ = read_mono(raw_p)
        clean, _ = read_mono(clean_p)
        return raw, clean, json.loads(meta_p.read_text()), h
    speed = ln.get("speed", 1.15)
    pieces, times, t = [], [], 0.0
    for eng, disp, pause, stressed in phrases(ln["text"], ln.get("say")):
        x, sr = synth(eng, speed + (0.07 if stressed else 0.0))
        x = resample(trim(x, sr), sr)
        pieces.append(x)
        times.append({"text": disp, "start": round(t, 3), "end": round(t + len(x) / SR, 3)})
        t += len(x) / SR
        if pause:
            pieces.append(np.zeros(int(pause * SR), np.float32))
            t += pause
    raw = np.concatenate(pieces)
    raw = np.concatenate([np.zeros(int(0.05 * SR), np.float32), raw, np.zeros(int(0.25 * SR), np.float32)])
    for p in times:
        p["start"] = round(p["start"] + 0.05, 3)
        p["end"] = round(p["end"] + 0.05, 3)
    write_mono(raw_p, raw)
    pitch = 2 ** (pitch_st / 12)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_p), "-af", CHAIN.format(pitch=f"{pitch:.4f}"),
                    "-ar", str(SR), "-ac", "1", str(clean_p)], check=True)
    clean, _ = read_mono(clean_p)
    clean = clean[: len(raw)] if len(clean) >= len(raw) else np.pad(clean, (0, len(raw) - len(clean)))
    peak = np.abs(clean).max() + 1e-9
    clean = clean * (0.5 / peak)
    write_mono(clean_p, clean)
    meta = {"phrases": times, "dur": round(len(raw) / SR, 3)}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False))
    return raw, clean, meta, h


def build(film: str, check=False):
    data = json.loads((ROOT / "scripts" / "vo_v3.json").read_text())
    F = data["films"][film]
    pitch_st = data["voice"].get("pitch_semitones", 0.0)
    raws, cleans, segs = [], [], []
    t_film = F.get("start", 2.0)
    src = 0.0
    for i, ln in enumerate(F["lines"]):
        raw, clean, meta, h = line_audio(film, ln, pitch_st)
        if i:
            t_film += ln.get("gap", 1.0)
        dur = meta["dur"]
        segs.append({"line": ln["id"], "text": display_text(ln["text"]), "srcStart": round(src, 3),
                     "srcEnd": round(src + dur, 3), "at": round(t_film, 3), "end": round(t_film + dur, 3),
                     "speechEnd": round(t_film + meta["phrases"][-1]["end"], 3),
                     "big": bool(ln.get("big")), "cache": h,
                     "phrases": [{"text": p["text"], "at": round(t_film + p["start"], 3), "end": round(t_film + p["end"], 3)}
                                 for p in meta["phrases"]]})
        raws.append(raw)
        cleans.append(clean)
        src += dur
        t_film += dur
    (ROOT / "public" / "vo" / "raw").mkdir(parents=True, exist_ok=True)
    (ROOT / "public" / "vo" / "clean").mkdir(parents=True, exist_ok=True)
    write_mono(ROOT / "public" / "vo" / "raw" / f"{film}.wav", np.concatenate(raws))
    write_mono(ROOT / "public" / "vo" / "clean" / f"{film}.wav", np.concatenate(cleans))
    tl_p = ROOT / "timelines" / f"{film}.json"
    tl_p.parent.mkdir(exist_ok=True)
    old = json.loads(tl_p.read_text()) if tl_p.exists() else {}
    tl = {"film": film, "slug": F["slug"], "track": F["track"], "fps": FPS,
          "durationSec": old.get("durationSec"),
          "vo": {"src": f"public/vo/clean/{film}.wav", "engine": data["voice"], "segments": segs},
          "voEnd": segs[-1]["speechEnd"], "cues": old.get("cues", {}), "endCard": old.get("endCard", {})}
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{film}: {len(segs)} lines, speech {segs[0]['at']:.1f}s → {segs[-1]['speechEnd']:.1f}s")
    for s in segs:
        print(f"  {s['line']:4s} {s['at']:6.2f}–{s['end']:6.2f}  {s['text'][:60]}")
    if check:
        asr_check(film, segs)
    return tl


def asr_check(film, segs):
    import os
    os.environ.setdefault("HF_HOME", str(STUDIO / ".cache" / "hf"))
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("ASR_MODEL", "medium"), device="cpu", compute_type="int8")
    rep = []
    for s in segs:
        x, sr = read_mono(LINES / f"{s['cache']}_clean.wav")
        x16 = resample(x, sr, 16000)
        out, _ = m.transcribe(x16, language="ar", beam_size=5)
        hyp = " ".join(o.text.strip() for o in out)
        ref = re.sub("[^ء-ي ]", "", _TASHKEEL_DROP.sub("", s["text"]).replace("ّ", "").replace("ً", ""))
        h2 = re.sub("[^ء-ي ]", "", hyp)
        norm = lambda z: re.sub("[أإآ]", "ا", z).replace("ة", "ه").replace("ى", "ي").split()
        r, hw = norm(ref), norm(h2)
        import difflib
        sm = difflib.SequenceMatcher(None, r, hw)
        acc = sm.ratio()
        rep.append({"line": s["line"], "ref": s["text"], "asr": hyp, "word_match": round(acc, 3)})
        print(f"  ASR {s['line']:4s} {acc:5.2f}  {hyp}")
    (ROOT / "timelines" / f"{film}.asr.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    build(sys.argv[1], check="--check" in sys.argv)
