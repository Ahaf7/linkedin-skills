"""AHAF narration: Arabic voice-over per scene with Audar-TTS-V1-Flash (open weights, CPU, no account, no cost).

    $PY tools/voice.py setup                         # model + codec into .cache (once per container)
    $PY tools/voice.py audition <slug>               # first two scenes in every narrator voice -> out/audition/
    $PY tools/voice.py build <slug> [--scene s03]    # narration per scene -> projects/<slug>/audio/vo/*.wav + timeline.json
    $PY tools/voice.py check <slug>                  # Whisper reads the final scene audio back, cue by cue, plus the
                                                     # strict ear (letters such as ص ظ ق ج) on every phrase

$PY is the venv made by setup.sh (torch, llama-cpp-python, neucodec, faster-whisper).

Licence: Audar-TTS-V1-Flash weights are under the AudarAI Open License v1.0 (commercial use of outputs allowed,
no attribution required); NeuCodec is Apache-2.0. Voices are the publisher's synthetic narrator profiles (no real
person is cloned); library/voices/audar.json holds the narrator references made in the WAEI project (2026-12-09).

How it keeps cost low: every take is cached by its exact inputs, every scene by its text + voice, so editing one
scene regenerates only that scene. Each phrase (split at the pause marks) gets N takes; Whisper reads every take
back and the best word match wins. Pronunciation fixes live in lexicon/pronunciation.json (engine spelling only).
`check` reads the final scene audio back. (voice.timbre deepening exists but is rejected by the founder: unset.)

Founder (2026-12-21): «تدققين على النطق وتصحيحه ونبرة الصوت نفسها ولكن بشكل وثائقي أهدأ». Project "voice" options:
  "strict": true    a second, diacritic-keeping Whisper (STRICT_REPO, Apache-2.0, a QC ear only) reads every take;
                    the main Whisper corrects mispronounced letters from context (it hears «الزلام» and writes
                    «الظلام»), this one does not. A take whose letters slip (ظ→ز, ص→س, ق→ء, ج→ش...) loses, more takes
                    are made up to MAX_TAKES, and a slip left in every take is printed as PRON for a lexicon fix.
  "calm": true      among the accurate takes, the one with the steadiest, lowest pitch wins (same voice, calmer
                    reading; selection only, no processing).
  "sampling": {..}  overrides SAMPLING (a lower temp reads steadier); part of each take's cache key.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
CACHE = STUDIO / ".cache"
os.environ.setdefault("HF_HOME", str(CACHE / "hf"))
os.environ["HF_HUB_DISABLE_XET"] = "1"

REPO, GGUF = "audarai/Audar-TTS-V1-Flash", "Audar-TTS-V1-Flash-Q8_0.gguf"
MODEL_DIR = CACHE / "tts" / "audar"
TAKES_DIR = MODEL_DIR / "takes"
CODEC_FILE = MODEL_DIR / "neucodec" / "pytorch_model.bin"
CODEC_SHA256 = "30c3ea13ceeb2de693c56e5e33a1b7e00d44c95dcdd08a4ed0d552d0bf59ebdf"
CODEC_MIRROR = "eugenehp/neucodec"           # public copy, accepted only if byte-identical to the official file
VOICES = STUDIO / "library" / "voices" / "audar.json"
LEXICON = STUDIO / "lexicon" / "pronunciation.json"
OUT_SR, SR, TOK_PER_S = 24000, 48000, 50
SAMPLING = {"temp": 0.75, "top_k": 40, "top_p": 0.9, "repeat_penalty": 1.1}
GOOD = float(os.environ.get("AHAF_GOOD", "0.9"))
TAKE_RULES = "sakin-ta-5"  # bump when take selection changes: every scene is re-picked (takes stay cached)
MAX_TAKES = int(os.environ.get("AHAF_MAX_TAKES", "6"))
STRICT_REPO = "moatazlumin/Arabic_ASR_whisper_small_with_diacritics"   # Apache-2.0; QC ear only, never in the output
# letter pairs a narrator can swap (emphatics lost, ق as hamza or k, ج devoiced before ت...); both directions
SLIP_PAIRS = {frozenset(p) for p in ("صس", "ضد", "طت", "طق", "ظز", "ظذ", "ظض", "قك", "قء", "قغ", "حه", "عء", "خه",
                                     "خح", "ذز", "ذد", "ثس", "ثت", "جش", "جز", "غخ",
                                     "خف", "حع", "ثف")}   # EP.004: اختفى→افتفى, المتحدة→المتعدة; EP.005: ثم→فم

_HARAKAT = re.compile("[ؐ-ًؚ-ِْ-ٰٟۖ-ۭ]")


# ------------------------------------------------------------------ text
def display(s: str) -> str:
    """Subtitle form: no harakat except shadda and the fatha tanween (غدًا, founder 2026-12-22); pause marks removed."""
    s = s.replace("⏸⏸", " ").replace("⏸", " ")
    return re.sub(r"\s+", " ", _HARAKAT.sub(lambda m: m.group(0) if m.group(0) == "ً" else "", s)).strip()


def norm_words(s: str):
    s = _HARAKAT.sub("", s).replace("ّ", "")
    s = re.sub("[^ء-ي ]", " ", s)
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return s.split()


def asr_alias(hyp: str) -> str:
    """Whisper spellings of correctly spoken names (lexicon 'asr_alias'), mapped to the script's spelling.
    A key that starts with 're:' is a regular expression (Whisper writes English names in Arabic letters in many
    ways); the script keeps such names in Latin letters, which norm_words drops on both sides."""
    for heard, written in lexicon().get("asr_alias", {}).items():
        hyp = re.sub(heard[3:], written, hyp) if heard.startswith("re:") else hyp.replace(heard, written)
    return hyp


def word_match(ref: str, hyp: str) -> float:
    """Letter-level match with spaces removed: Whisper often splits or joins dialect words ("كل ما" / "كلما")
    and writes a final ت as ة; those are spelling, not pronunciation, differences."""
    a, b = "".join(norm_words(ref)), "".join(norm_words(asr_alias(hyp)))
    return round(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 3)


def atempo(x, tempo):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "a.wav", Path(d) / "b.wav"
        write_mono(a, x)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-af", f"atempo={tempo}", "-ar", str(SR), str(b)],
                       check=True)
        return read_mono(b)[0]


def deepen(x, t):
    """NOT IN USE: the founder heard this as robotic and asked for the previous voice back (2026-12-16, v6); keep
    `voice.timbre` unset. Kept for the record of what was tried.
    Deep documentary timbre (founder, 2026-12-16: «أعمق صوت روائي وثائقي»), applied to the assembled scene so the
    approved takes and their pronunciation fixes stay as they are. PSOLA (Praat "Change gender") moves only the
    voiced periods: ح خ ق and the other unvoiced consonants are kept, where a phase-vocoder shift (rubberband)
    blurred them (تزدحم heard as تزداهم, متأخرة as متأشرة). `t` = project voice.timbre: f0 (new median Hz),
    formant (ratio, < 1 = slightly larger voice), range (intonation range factor), warmth (dB low shelf at 160 Hz),
    comp (gentle 2.5:1 broadcast compression). Duration and cue times are unchanged."""
    if not t:
        return x
    import parselmouth
    from parselmouth.praat import call
    snd = parselmouth.Sound(x.astype(np.float64), sampling_frequency=SR)
    y = call(snd, "Change gender", 75, 400, float(t.get("formant", 1.0)), float(t.get("f0", 0)),
             float(t.get("range", 1.0)), 1.0).values[0].astype(np.float32)
    y = y[: len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))
    af = ([f"lowshelf=f=160:g={float(t['warmth'])}:w=0.7"] if t.get("warmth") else []) + \
        (["acompressor=threshold=0.1:ratio=2.5:attack=8:release=140:makeup=1.6"] if t.get("comp") else [])
    if af:
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.wav", Path(d) / "b.wav"
            write_mono(a, y)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-af", ",".join(af), "-ar", str(SR), str(b)], check=True)
            y = read_mono(b)[0][: len(x)]
    return (y * min(1.0, 0.95 / (float(np.abs(y).max()) + 1e-9))).astype(np.float32)


def _waqf_word(w: str) -> str:
    tail = ""
    while w and w[-1] in ".،؛:؟!»«\"'… ":
        tail, w = w[-1] + tail, w[:-1]
    w = re.sub("([ً-ِْ])ّ", "ّ\\1", w)
    w = w.replace("ًا", "ا").replace("اً", "ا")
    while w and w[-1] in "ًٌٍَُِ":  # an explicit sukun stays: the writer asked for it
        w = w[:-1]
    return w + tail


_NUN = {"ً": "َنْ", "ٌ": "ُنْ", "ٍ": "ِنْ"}


def _tanween_word(w: str):
    """Founder rule (2026-12-22, «غدًا ليس غدا، التنوين مهم جدًا»): a tanween that is written is spoken, at a pause
    too. Audar drops it on a phrase's last word, so it gets the nun spelled out: غَدًا → غَدَنْ, أَمْريكِيَّةٌ → أَمْريكِيَّتُنْ."""
    tail = ""
    while w and w[-1] in ".،؛:؟!»«\"'… ":
        tail, w = w[-1] + tail, w[:-1]
    w = re.sub("([ً-ِْ])ّ", "ّ\\1", w).replace("اً", "ًا")
    m = re.search("(ة?)([ًٌٍ])[اى]?$", w)
    return None if not m else w[:m.start()] + ("ت" if m.group(1) else "") + _NUN[m.group(2)] + tail


def waqf(phrase: str, tanween: bool = False) -> str:
    """Pausal form at the end of the phrase and before punctuation (as read in Arabic narration); with `tanween`,
    a written tanween stays audible there."""
    toks = phrase.split(" ")
    def end(t):
        return (tanween and _tanween_word(t)) or _waqf_word(t)
    return " ".join(end(t) if i == len(toks) - 1 or (t and t[-1] in "،؛:.؟!…") else t for i, t in enumerate(toks))


def lexicon():
    return json.loads(LEXICON.read_text()) if LEXICON.exists() else {}


def _sakin_ta(tok: str, at_pause: bool) -> str:
    """Founder rule (2026-12-16): a ta marbuta written with sukun is sakin, a soft stop on the vowel, never an
    audible h and never t with a case vowel. Measured on Audar (final 10 ms frames, dB + zero crossings):
    "هْ" ends in a breathy h in most takes; at a pause the bare "ة" ends clean in most takes; inside a phrase
    the letter before it with fatha ("تِسْعَ فاصِلَ") is the shortest reading with no extra syllable."""
    if "ةْ" not in tok:
        return tok
    return tok.replace("ةْ", "ة") if at_pause else re.sub("َ?ةْ", "َ", tok)


def engine_text(phrase: str, tanween: bool = False) -> str:
    out = phrase
    for written, spoken in lexicon().get("engine", {}).items():
        out = out.replace(written, spoken)
    toks = waqf(out, tanween).split(" ")
    return " ".join(_sakin_ta(t, i == len(toks) - 1 or bool(t) and t[-1] in "،؛:.؟!…") for i, t in enumerate(toks))


def ends_in_ta(eng: str) -> bool:
    """The phrase ends on a ta marbuta (pause): its takes are also scored on a clean, breath-free ending."""
    w = eng.rstrip(".،؛:؟!»«\"'… ")
    return w.endswith("ة")


def breath_tail(x, sr=OUT_SR) -> int:
    """Frames (10 ms) of breathy noise after the last voiced frame: an audible h at the end of the phrase."""
    n, h = int(0.02 * sr), int(0.01 * sr)
    if len(x) < n * 4:
        return 0
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h]
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    zcr = (np.abs(np.diff(np.sign(fr), axis=1)) > 0).mean(1)
    top = db.max()
    loud = np.where(db > top - 35)[0]
    voiced = np.where((db > top - 30) & (zcr < 0.08))[0]
    if not len(loud) or not len(voiced):
        return 0
    lv, last = voiced[-1], loud[-1]
    return int(((db[lv + 1:last + 1] > top - 35) & (zcr[lv + 1:last + 1] > 0.12)).sum())


def phrases(text: str, pause: dict, tanween: bool = False):
    parts = re.split(r"(⏸⏸|⏸)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = parts[i].strip()
        if ph:
            gap = pause.get(parts[i + 1], 0.0) if i + 1 < len(parts) else 0.0
            out.append({"eng": engine_text(ph, tanween), "plain": display(ph), "pause": gap})
    return out


# ------------------------------------------------------------------ audio io
def read_mono(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return (x.reshape(-1, w.getnchannels()).mean(1) if w.getnchannels() > 1 else x), w.getframerate()


def write_mono(p, x, sr=SR):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def resample(x, a, b=SR):
    if a == b:
        return x.astype(np.float32)
    from scipy.signal import resample_poly
    g = np.gcd(a, b)
    return resample_poly(x, b // g, a // g).astype(np.float32)


def frame_db(x, sr, win=0.02, hop=0.01):
    n, hp = int(win * sr), int(hop * sr)
    if len(x) < n:
        return np.array([-120.0]), hp
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hp]
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9), hp


def trim(x, sr, pre=0.03, post=0.10):
    db, hp = frame_db(x, sr)
    v = np.where(db >= max(-50.0, db.max() - 40.0))[0]
    if not len(v):
        return x
    return x[max(0, int(v[0] * hp - pre * sr)): min(len(x), int((v[-1] + 2) * hp + post * sr))]


# ------------------------------------------------------------------ models
_LLM = _CODEC = _ASR = None


def llm():
    global _LLM
    if _LLM is None:
        from llama_cpp import Llama
        _LLM = Llama(model_path=str(MODEL_DIR / GGUF), n_ctx=4096, n_threads=os.cpu_count() or 4,
                     n_batch=512, verbose=False)
    return _LLM


def codec():
    global _CODEC
    if _CODEC is None:
        import importlib
        import torch
        torch.set_num_threads(os.cpu_count() or 4)
        try:
            importlib.import_module("torchao.dtypes.nf4tensor")
        except ImportError:
            sys.modules["torchao.dtypes.nf4tensor"] = importlib.import_module(
                "torchao.quantization.quantize_.workflows.nf4.nf4_tensor")
        from neucodec import NeuCodec
        m = NeuCodec(24_000, 480)
        st = torch.load(CODEC_FILE, map_location="cpu", weights_only=True)
        m.load_state_dict({k: v for k, v in st.items() if "fc_post_s" not in k and "SemanticDecoder" not in k},
                          strict=False)
        _CODEC = m.eval()
    return _CODEC


def asr_model():
    global _ASR
    if _ASR is None:
        from faster_whisper import WhisperModel
        _ASR = WhisperModel(os.environ.get("ASR_MODEL", "medium"), device="cpu", compute_type="int8")
    return _ASR


def transcribe(x, sr):
    segs, _ = asr_model().transcribe(resample(x, sr, 16000), language="ar", beam_size=5, vad_filter=False)
    return " ".join(s.text.strip() for s in segs)


_STRICT = None


def strict_model():
    global _STRICT
    if _STRICT is None:
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        from transformers.utils import logging as tlog
        tlog.set_verbosity_error()
        _STRICT = (WhisperProcessor.from_pretrained(STRICT_REPO),
                   WhisperForConditionalGeneration.from_pretrained(STRICT_REPO).eval())
    return _STRICT


def strict_read(x, sr):
    """The strict ear: a Whisper fine-tuned on recited Arabic with full diacritics. It writes the letters it hears
    (it is weak on long vowels, so only consonants are judged, by letter_slips)."""
    import torch
    proc, model = strict_model()
    pad = np.zeros(2400, np.float32)
    f = proc(np.concatenate([pad, resample(x, sr, 16000), pad]), sampling_rate=16000, return_tensors="pt").input_features
    with torch.no_grad():
        ids = model.generate(f, max_new_tokens=160, language="ar", task="transcribe", num_beams=3)
    return proc.batch_decode(ids, skip_special_tokens=True)[0].strip()


def _skel_word(w):
    if len(w) > 2:                                       # ta marbuta: t inside a phrase, h or a bare vowel at a
        w = re.sub("ه$", "", re.sub("ة$", "ت", w))       # pause; a real final ت or ط stays (المتوسط→المتوست, EP.004)
    w = re.sub("^(وال|فال|بال|ال)", "", w)               # the article: sun-letter assimilation is no error
    w = re.sub("^[وف](?=..)", "", w)
    return re.sub("[اويى]", "", w)                       # long vowels: the strict ear is weak on them


def _skel(s):
    words = re.sub("[^ء-ي ]", " ", _HARAKAT.sub("", s).replace("ّ", "")).split()
    return words, [_skel_word(re.sub("[أإآؤئ]", "ء", w)) for w in words]


PADS = (0.0, 0.1, 0.2)   # EP.004: one strict read is not stable; the same take read with 0.1 s more silence can flip


def strict_reads(x, sr):
    """The strict ear three times, with 0 / 0.1 / 0.2 s of silence around the take: a slip in ANY reading counts."""
    return [strict_read(np.concatenate([np.zeros(int(p * sr), np.float32), x, np.zeros(int(p * sr), np.float32)]), sr)
            for p in PADS]


def slips_any(ref, reads):
    return sorted({s for r in reads for s in letter_slips(ref, r)})


def letter_slips(ref, heard):
    """Consonant swaps between the script and the strict ear, e.g. ['الظلام: ظ→ز']."""
    words, a = _skel(ref)
    _, b = _skel(heard)
    A, B = "".join(a), "".join(b)                        # no spaces: the ear often joins words (لو اختفى → لوفتفى)
    at = [i for i, w in enumerate(a) for _ in w]
    out = []
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if t != "replace":
            continue
        for k, (x, y) in enumerate(zip(A[i1:i2], B[j1:j2])):
            if frozenset(x + y) in SLIP_PAIRS:
                out.append(f"{words[at[i1 + k]]}: {x}→{y}")
    return out


def pitch_stats(x, sr):
    """Mean pitch (Hz) and its spread (semitones) of a take: the calm choice prefers the steadier, lower reading."""
    import parselmouth
    f0 = parselmouth.Sound(x.astype(np.float64), sr).to_pitch(time_step=0.01, pitch_floor=60, pitch_ceiling=300)
    v = f0.selected_array["frequency"]
    v = v[v > 0]
    if len(v) < 5:
        return {"mean": 0.0, "st_sd": 0.0}
    st = 12 * np.log2(v / 100.0)
    return {"mean": round(float(np.median(v)), 1), "st_sd": round(float(np.std(st)), 2)}


def calm_cost(f0):
    return f0["st_sd"] + 12 * np.log2(max(f0["mean"], 60) / 100.0) / 4


def decode(codes):
    import torch
    with torch.no_grad():
        return codec().decode_code(torch.tensor(codes)[None, None, :]).cpu().numpy()[0, 0, :].astype(np.float32)


def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ takes
def _take_path(text, V, seed, S=None):
    key = json.dumps([GGUF, text, V["ref_text"], hashlib.sha1(str(V["ref_codes"]).encode()).hexdigest(), seed,
                      S or SAMPLING], ensure_ascii=False)
    return TAKES_DIR / f"{hashlib.sha1(key.encode()).hexdigest()[:16]}.json"


def generate(text, V, seed, n_chars, S=None):
    p = _take_path(text, V, seed, S)
    if p.exists():
        return json.loads(p.read_text())
    L = llm()
    L.set_seed(seed)
    ref = "".join(f"<|speech_{c}|>" for c in V["ref_codes"])
    prompt = ("user: Convert the text to speech:"
              f"<|REF_TEXT_START|>{V['ref_text']}<|REF_TEXT_END|>"
              f"<|REF_SPEECH_START|>{ref}<|REF_SPEECH_END|>"
              f"<|TARGET_TEXT_START|>{text}<|TARGET_TEXT_END|>\nassistant:<|TARGET_CODES_START|>")
    toks = L.tokenize(prompt.encode("utf-8"), add_bos=False, special=True)
    end = L.tokenize(b"<|TARGET_CODES_END|>", add_bos=False, special=True)[0]
    max_new = int(TOK_PER_S * (n_chars * 0.16 + 2.5))
    ids, t0 = [], time.time()
    for tid in L.generate(toks, reset=True, **(S or SAMPLING)):
        if tid == end or len(ids) >= max_new:
            break
        ids.append(tid)
    out = L.detokenize(ids, special=True).decode("utf-8", "ignore")
    rec = {"codes": [int(c) for c in re.findall(r"<\|speech_(\d+)\|>", out)],
           "truncated": len(ids) >= max_new, "secs": round(time.time() - t0, 2)}
    TAKES_DIR.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec))
    return rec


def take_audio(rec):
    return trim(decode(rec["codes"]), OUT_SR) if len(rec["codes"]) >= 10 else np.zeros(2400, np.float32)


def checked(text, plain, V, seed, S=None, opts=None):
    opts = opts or {}
    p = _take_path(text, V, seed, S)
    rec = json.loads(p.read_text())
    need = ("asr" not in rec) or (opts.get("strict") and "strict3" not in rec) or (opts.get("calm") and "f0" not in rec)
    if need:
        a = take_audio(rec)
        if "asr" not in rec:
            rec.update(asr=transcribe(a, OUT_SR), dur=round(len(a) / OUT_SR, 2))
        if opts.get("strict") and "strict3" not in rec:
            rec["strict3"] = strict_reads(a, OUT_SR)
            rec["strict"] = rec["strict3"][0]
        if opts.get("calm") and "f0" not in rec:
            rec["f0"] = pitch_stats(a, OUT_SR)
        p.write_text(json.dumps(rec, ensure_ascii=False))
    rec["match"] = word_match(plain, rec["asr"])      # re-scored every time: a new asr_alias needs no new ASR pass
    rec["slips"] = slips_any(plain, rec["strict3"]) if opts.get("strict") else []
    return rec


def best_take(ph, V, takes, pin=None, S=None, opts=None):
    opts = opts or {}
    if pin:
        generate(ph["eng"], V, pin, len(ph["plain"]), S)
        r = checked(ph["eng"], ph["plain"], V, pin, S, opts)
        return take_audio(r), {"seed": pin, "match": r["match"], "asr": r["asr"], "pinned": True,
                               **({"slips": r["slips"], "strict": r["strict"]} if opts.get("strict") else {})}
    n, ta = takes, ends_in_ta(ph["eng"])
    while True:
        for s in range(1, n + 1):                      # all takes first: llama.cpp slows down after Whisper ran
            generate(ph["eng"], V, s, len(ph["plain"]), S)
        recs = [checked(ph["eng"], ph["plain"], V, s, S, opts) for s in range(1, n + 1)]
        med = float(np.median([r["dur"] for r in recs]))
        breath = [breath_tail(take_audio(r)) if ta else 0 for r in recs]
        score = [r["match"] - max(0.0, abs(np.log(max(r["dur"], .1) / med)) - .2) - (.5 if r["truncated"] else 0)
                 - .04 * min(b, 8) - .12 * len(r["slips"]) for r, b in zip(recs, breath)]
        i = int(np.argmax(score))
        if opts.get("calm"):                           # same voice, calmer reading: steadiest, lowest pitch among
            near = [j for j in range(n) if score[j] >= score[i] - .03 and len(recs[j]["slips"]) <= len(recs[i]["slips"])
                    and breath[j] <= max(2, breath[i])]  # the takes as accurate as the best one
            i = min(near, key=lambda j: calm_cost(recs[j]["f0"]))
        done = recs[i]["match"] >= GOOD and breath[i] <= 2 and not recs[i]["slips"]
        if done or n >= MAX_TAKES:
            info = {"seed": i + 1, "match": recs[i]["match"], "asr": recs[i]["asr"], "takes": n}
            if ta:
                info["breath"] = breath[i]
            if opts.get("strict"):
                info.update(strict=recs[i]["strict"], slips=recs[i]["slips"])
            if opts.get("calm"):
                info["f0"] = recs[i]["f0"]
            return take_audio(recs[i]), info
        n += 1


# ------------------------------------------------------------------ scenes
def scene_audio(sc, cfg, out_dir):
    V = json.loads(VOICES.read_text())[sc.get("voice", cfg["voice"])]
    pause = sc.get("pause") or cfg.get("pause", {"⏸": 0.26, "⏸⏸": 0.7})   # a scene may tighten its own pauses (outro)
    pins = sc.get("pick") or []
    tempo, tail = float(cfg.get("tempo", 1.0)), float(cfg.get("tail", 0.3))
    timbre = cfg.get("timbre") or {}
    S = {**SAMPLING, **cfg["sampling"]} if cfg.get("sampling") else None
    opts = {k: True for k in ("strict", "calm") if cfg.get(k)}
    tan = bool(sc.get("tanween", cfg.get("tanween")))  # "tanween": false keeps approved takes (the slogan) on their text
    if tan:
        opts["tanween"] = True
    extra = {**opts, **({"sampling": S} if S else {}), "rules": "strict-calm-1"} if (opts or S) else None
    key = json.dumps([GGUF, sc.get("voice", cfg["voice"]), sc["narration"], cfg.get("takes", 3), pause, pins,
                      lexicon(), SAMPLING, GOOD, tempo, tail, TAKE_RULES] + ([timbre] if timbre else [])
                     + ([extra] if extra else []), ensure_ascii=False)
    h = hashlib.sha1(key.encode()).hexdigest()[:12]
    wav, meta_p = out_dir / f"{sc['id']}.wav", out_dir / f"{sc['id']}.json"
    if wav.exists() and meta_p.exists() and json.loads(meta_p.read_text()).get("hash") == h:
        return json.loads(meta_p.read_text())
    pieces, cues, picks, t, level = [np.zeros(int(.08 * SR), np.float32)], [], [], .08, None
    for i, ph in enumerate(phrases(sc["narration"], pause, tan)):
        a, info = best_take(ph, V, cfg.get("takes", 3), pins[i] if i < len(pins) else None, S, opts)
        x = resample(a, OUT_SR)
        rms = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
        level = level or rms
        x = x * min(2.0, max(.5, level / rms))
        cues.append({"text": ph["plain"], "start": round(t, 3), "end": round(t + len(x) / SR, 3)})
        picks.append(info)
        pieces.append(x)
        t += len(x) / SR
        if ph["pause"]:
            pieces.append(np.zeros(int(ph["pause"] * SR), np.float32))
            t += ph["pause"]
    pieces.append(np.zeros(int(tail * tempo * SR), np.float32))
    raw = np.concatenate(pieces)
    if abs(tempo - 1.0) > 1e-3:                         # pitch-preserving speed-up; cue times scale with it
        raw = atempo(raw, tempo)
        cues = [{**c, "start": round(c["start"] / tempo, 3), "end": round(c["end"] / tempo, 3)} for c in cues]
    raw = deepen(raw, timbre)
    write_mono(wav, raw)
    meta = {"id": sc["id"], "hash": h, "dur": round(len(raw) / SR, 3), "cues": cues, "picks": picks}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    return meta


def build(slug, only=None):
    pdir = STUDIO / "projects" / slug
    P = json.loads((pdir / "project.json").read_text())
    out_dir = pdir / "audio" / "vo"
    metas = []
    for sc in P["scenes"]:
        if only and sc["id"] not in only:
            p = out_dir / f"{sc['id']}.json"
            if p.exists():
                metas.append(json.loads(p.read_text()))
            continue
        m = scene_audio(sc, P["voice"], out_dir)
        low = [c for c, k in zip(m["cues"], m["picks"]) if k["match"] < GOOD]
        print(f"{sc['id']}: {m['dur']:.2f}s  min match {min(k['match'] for k in m['picks']):.2f}"
              + (f"  CHECK: {[c['text'] for c in low]}" if low else ""))
        for c, k in zip(m["cues"], m["picks"]):
            if k.get("slips"):                         # a letter slip left in every take: fix in the lexicon
                print(f"  PRON {sc['id']} {', '.join(k['slips'])}  (after {k.get('takes', 'pinned')} takes; strict ear: {k.get('strict', '')})")
        metas.append(m)
    total = sum(m["dur"] for m in metas)
    (pdir / "audio" / "timeline.json").write_text(json.dumps(
        {"voice": P["voice"], "engine": f"{REPO} ({GGUF})", "scenes": metas, "total": round(total, 2)},
        ensure_ascii=False, indent=1))
    print(f"total narration {total:.1f}s")


def check(slug):
    """Read the FINAL scene audio back (after timbre) cue by cue: flags any phrase Whisper no longer hears well, and
    (strict ear) any letter slip such as ظ→ز or ص→س that the main Whisper corrects from context."""
    pdir = STUDIO / "projects" / slug
    low, slips, n = [], [], 0
    for meta_p in sorted((pdir / "audio" / "vo").glob("s*.json")):
        m = json.loads(meta_p.read_text())
        x, sr = read_mono(meta_p.with_suffix(".wav"))
        for c in m["cues"]:
            seg = x[max(0, int((c["start"] - .15) * sr)):int((c["end"] + .15) * sr)]  # margin: edges cut words
            hyp = transcribe(seg, sr)
            cuts = [x[max(0, int((c["start"] - e) * sr)):int((c["end"] + e) * sr)] for e in (.05, .15, .25)]
            score = word_match(c["text"], hyp)
            n += 1
            if score < GOOD:
                low.append((m["id"], c["text"], hyp, round(score, 2)))
            votes = {}
            for g in cuts:                                 # any of 3 cuts counts; the count shows how firm it is
                for s in set(letter_slips(c["text"], strict_read(g, sr))):
                    votes[s] = votes.get(s, 0) + 1
            if votes:
                slips.append((m["id"], ", ".join(f"{k} ({n}/3)" for k, n in sorted(votes.items()))))
    for r in low:
        print("CHECK", *r)
    for r in slips:
        print("PRON", *r)
    print(f"check: {n - len(low)}/{n} phrases read back at >= {GOOD}; {n - len(slips)}/{n} with no letter slip")


def audition(slug):
    P = json.loads((STUDIO / "projects" / slug / "project.json").read_text())
    out = STUDIO / "projects" / slug / "out" / "audition"
    rows = []
    for vid in json.loads(VOICES.read_text()):
        cfg = dict(P["voice"], voice=vid, takes=2)
        parts = []
        scores = []
        for sc in P["scenes"][:2]:
            m = scene_audio(dict(sc, voice=vid), cfg, out / vid)
            parts.append(read_mono(out / vid / f"{sc['id']}.wav")[0])
            scores += [k["match"] for k in m["picks"]]
        write_mono(out / f"{vid}.wav", np.concatenate(parts))
        rows.append((vid, round(float(np.mean(scores)), 3)))
        print(vid, rows[-1][1])
    (out / "audition.json").write_text(json.dumps(rows))


def setup():
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")   # the Xet CAS host is not reachable here; plain LFS is
    from huggingface_hub import hf_hub_download, snapshot_download
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for f in (GGUF, "LICENSE"):
        if not (MODEL_DIR / f).exists():
            hf_hub_download(REPO, f, local_dir=str(MODEL_DIR))
    if not (CODEC_FILE.exists() and _sha256(CODEC_FILE) == CODEC_SHA256):
        CODEC_FILE.parent.mkdir(parents=True, exist_ok=True)
        p = hf_hub_download(CODEC_MIRROR, "pytorch_model.bin", local_dir=str(CODEC_FILE.parent))
        if _sha256(p) != CODEC_SHA256:
            Path(p).unlink()
            raise SystemExit("NeuCodec weights do not match the official SHA-256; refused")
    snapshot_download(STRICT_REPO, allow_patterns=["*.json", "*.txt", "model.safetensors"])  # the strict ear
    print("audar ready:", MODEL_DIR)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "setup":
        setup()
    elif a[0] == "audition":
        audition(a[1])
    elif a[0] == "check":
        check(a[1])
    elif a[0] == "build":
        only = [a[i + 1] for i, x in enumerate(a) if x == "--scene"]
        build(a[1], only or None)
    else:
        raise SystemExit(__doc__)
