"""vo_audar.py: Arabic narration with Audar-TTS-V1-Flash, open weights run on this machine's CPU.

    $PY tools/vo_audar.py setup               # model + voice references (once)
    $PY tools/vo_audar.py say "نص" [--voice=narrator_m2]   # one test sentence -> scratch wav
    $PY tools/vo_audar.py audition            # male voices x sample lines, scored -> deliverables/اختبار الأصوات/
    $PY tools/vo_audar.py build film-3 [--check] [--variant=tones]   # variant: scripts/vo_variants.json

$PY is a Python with tools/requirements-audar.txt installed (a venv made with --system-site-packages,
so numpy, scipy and faster-whisper come from the system and the system Python is left untouched).

Why this engine: Gemini TTS (the only qualifying option among the six sites in
deliverables/مقارنة مواقع الأصوات وتراخيصها.md) needs an API key from the user's own Google account;
the user asked us to proceed with the best option we see. Audar-TTS-V1 is an Arabic-first,
expressive speech model (MSA and dialects, 24 kHz). The Flash weights are under the AudarAI Open
License v1.0: commercial and non-commercial use of outputs, no attribution, AudarAI claims no
ownership of outputs (sections 2.3, 2.6, 4.4). Runs offline once downloaded; no account, no payment.

Voices: the publisher's synthetic voice profiles ("interpolated from multiple speakers; they resemble
no real individual; free to use"), male ones only. The model is conditioned on a short clip of the
profile; no real person's voice is cloned. `setup` encodes each profile's MSA sample, then has the
model read a neutral narration sentence in that voice; the best take (Whisper word match, steady
pitch) becomes the profile's narrator reference, so every line starts from a calm narrator and not
from the excited demo read.

Each line is split at its pause marks (⏸ 0.32 s, ⏸⏸ 0.95 s, as tools/vo.py); every phrase is generated
TAKES times and the take with the best Whisper word match (pace outliers penalised) is kept. Pauses
and caption times are therefore exact. Text is the vowelled script in pausal form at each pause.
The timeline keeps the schema of tools/vo.py, so the films' edit.py scripts re-time themselves.

Stricter builds: AUDAR_TAKES (takes to start with), AUDAR_GOOD (a phrase whose best match is below this
gets one more take, up to AUDAR_MAX_TAKES); e.g. AUDAR_GOOD=1.0 AUDAR_MAX_TAKES=8 AUDAR_TAKES=4.
A line's "pick": [seed or null per phrase] pins a take chosen by hand, e.g. after a second Whisper check.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vo import FPS, LINES, PAUSE, SR, STUDIO, ROOT, display_text, read_mono, resample, write_mono  # noqa: E402
import vo_gemini as G  # noqa: E402  (shared: trim, prosody, transcribe, word_match, fit, CHAIN, _ff)

os.environ.setdefault("HF_HOME", str(STUDIO / ".cache" / "hf"))
os.environ["HF_HUB_DISABLE_XET"] = "1"

REPO = "audarai/Audar-TTS-V1-Flash"
GGUF = "Audar-TTS-V1-Flash-Q8_0.gguf"
LICENCE = "AudarAI Open License v1.0"
MODEL_DIR = STUDIO / ".cache" / "tts" / "audar"
TAKES_DIR = MODEL_DIR / "takes"
VOICES = ROOT / "scripts" / "voices" / "audar.json"
# Speech codec (Apache-2.0, Neuphonic). Official file: neuphonic/neucodec pytorch_model.bin.
CODEC_FILE = MODEL_DIR / "neucodec" / "pytorch_model.bin"
CODEC_SHA256 = "30c3ea13ceeb2de693c56e5e33a1b7e00d44c95dcdd08a4ed0d552d0bf59ebdf"
CODEC_MIRROR = "eugenehp/neucodec"
AUDITION_DIR = G.AUDITION_DIR
OUT_SR = 24000
TOK_PER_S = 50                      # NeuCodec: 50 codes per second of audio
SAMPLING = {"temp": 0.75, "top_k": 40, "top_p": 0.9, "repeat_penalty": 1.1}
TAKES = int(os.environ.get("AUDAR_TAKES", "3"))

# The publisher's male profiles (voices/registry.json) and the MSA sentence each sample reads
# (model card, Voice Gallery). The sample is the model's own output in that synthetic voice.
PROFILES = {
    "m1": {"style": "warm, confident", "sample": "samples/demo_male_1_ar.wav",
           "text": "لا يمكنني الانتظار لأخبرك — [excited] لقد أنجزنا المشروع أخيراً بعد كلّ هذا التعب، "
                   "[laughs] وصدّقني، إنه أجمل شعورٍ على الإطلاق!"},
    "m2": {"style": "soft, intimate", "sample": "samples/demo_male_2_ar.wav",
           "text": "تعال، اقترب قليلاً — [whispers] لقد خطّطتُ لمفاجأةٍ رائعة طوال الأسبوع، "
                   "[mischievously] وأنا واثقٌ تماماً أنّها ستُدهشك حقاً!"},
    "m3": {"style": "bright, curious", "sample": "samples/demo_male_3_ar.wav",
           "text": "لحظة، حقاً؟ [curious] هل بنيتَ كلّ هذا بنفسك في يومين فقط؟ "
                   "[excited] هذا مذهلٌ فعلاً — احكِ لي كلّ التفاصيل الآن!"},
}
# Neutral narration (not from the films) read once per profile to make the narrator reference.
NARRATOR_SEED_TEXT = ("في كُلِّ مَدينَةٍ حِكاياتٌ صَغيرَة، لا يَراها أَحَد… "
                      "لَكِنَّها تَصْنَعُ الفَرْقَ كُلَّه.")


# ---------------------------------------------------------------- text
_FINAL = "ٌٍَُِْ"
_TAIL = ".،؛:؟!»«\"'… "


def _waqf(w: str) -> str:
    """Pausal form of one word: drop the final short vowel or tanween (tanween fath on alif -> alif)."""
    tail = ""
    while w and w[-1] in _TAIL:
        tail, w = w[-1] + tail, w[:-1]
    w = re.sub("([ً-ِْ])ّ", "ّ\\1", w)
    w = w.replace("ًا", "ا").replace("اً", "ا")
    if w.endswith("ًى"):
        w = w[:-2] + "ى"
    while w and w[-1] in _FINAL + "ً":
        w = w[:-1]
    return w + tail


def waqf(phrase: str) -> str:
    toks = phrase.split(" ")
    return " ".join(_waqf(t) if i == len(toks) - 1 or (t and t[-1] in "،؛:.؟!…") else t
                    for i, t in enumerate(toks))


# The model's inline expression tags (model card, "Expression tags"). They reach the engine only:
# captions, Whisper checks and the timeline use the text without them.
TAGS = ("laughs", "curious", "excited", "sighs", "exhales", "mischievously", "whispers", "sarcastic")
TAG_RE = re.compile(r"\[(?:" + "|".join(TAGS) + r")\]\s*")


def untag(s: str) -> str:
    return TAG_RE.sub("", s)


def phrases(text: str, form: str = "vowelled"):
    """[{'eng', 'plain', 'display', 'pause', 'stress'}] split at the pause marks, as tools/vo.py does.
    stress: the **stressed** words of the phrase (normalised word lists), for emphasis()."""
    parts = re.split(r"(⏸⏸|⏸)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = parts[i].strip()
        if not ph:
            continue
        pause = PAUSE.get(parts[i + 1], 0.0) if i + 1 < len(parts) else 0.0
        bare = re.sub(r"\s+", " ", ph.replace("**", "").replace("«", "").replace("»", "")).strip()
        plain = display_text(untag(bare))
        stress = [G.norm_words(display_text(w)) for w in re.findall(r"\*\*(.+?)\*\*", untag(ph))]
        out.append({"eng": waqf(bare) if form == "vowelled" else plain, "plain": plain,
                    "display": display_text(untag(ph)), "pause": pause, "stress": [w for w in stress if w]})
    return out


def emphasis(x, sr, stress, db):
    """Lift the stressed words of one take by db (Whisper word times, 40 ms raised-cosine edges).
    Returns (audio, [found word lists]). Words Whisper cannot place are left as they are."""
    if not stress or db <= 0:
        return x, []
    _, ws = G.transcribe(x, sr, words=True)
    hyp = [(G.norm_words(w) or [""])[0] for w, _, _ in ws]
    g = np.zeros(len(x), np.float32)
    found = []
    for target in stress:
        n = len(target)
        for i in range(len(hyp) - n + 1):
            if hyp[i:i + n] == target:
                a, b = int(ws[i][1] * sr), int(ws[i + n - 1][2] * sr)
                r = int(0.04 * sr)
                env = np.ones(b - a + 2 * r, np.float32)
                ramp_ = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, r))
                env[:r], env[-r:] = ramp_, ramp_[::-1]
                lo, hi = max(0, a - r), min(len(x), b + r)
                g[lo:hi] = np.maximum(g[lo:hi], env[lo - (a - r): len(env) - ((b + r) - hi)])
                found.append(target)
                break
    return x * (10 ** (db * g / 20)), found


# ---------------------------------------------------------------- model
_LLM = None
_CODEC = None


def llm():
    global _LLM
    if _LLM is None:
        from llama_cpp import Llama
        _LLM = Llama(model_path=str(MODEL_DIR / GGUF), n_ctx=4096, n_threads=os.cpu_count() or 4,
                     n_batch=512, verbose=False)
        import atexit
        atexit.register(_LLM.close)          # free before interpreter teardown (avoids a noisy traceback)
    return _LLM


def codec():
    global _CODEC
    if _CODEC is None:
        import importlib
        import torch
        torch.set_num_threads(os.cpu_count() or 4)
        try:                                   # torchtune 0.6 (used by neucodec) imports NF4 from its old place
            importlib.import_module("torchao.dtypes.nf4tensor")
        except ImportError:
            sys.modules["torchao.dtypes.nf4tensor"] = importlib.import_module(
                "torchao.quantization.quantize_.workflows.nf4.nf4_tensor")
        from neucodec import NeuCodec
        # NeuCodec.from_pretrained only takes the gated repo; build the model and load the local,
        # hash-checked official weights (see CODEC_SHA256) as plain tensors (weights_only).
        model = NeuCodec(24_000, 480)
        state = torch.load(CODEC_FILE, map_location="cpu", weights_only=True)
        state = {k: v for k, v in state.items() if "fc_post_s" not in k and "SemanticDecoder" not in k}
        model.load_state_dict(state, strict=False)
        _CODEC = model.eval()
    return _CODEC


def fetch_codec():
    """The Apache-2.0 NeuCodec weights, byte-identical to neuphonic/neucodec (whose download is gated
    behind a login), from a public redistribution; refused unless the SHA-256 matches the official file."""
    if CODEC_FILE.exists() and _sha256(CODEC_FILE) == CODEC_SHA256:
        return
    from huggingface_hub import hf_hub_download
    CODEC_FILE.parent.mkdir(parents=True, exist_ok=True)
    p = hf_hub_download(CODEC_MIRROR, "pytorch_model.bin", local_dir=str(CODEC_FILE.parent))
    if _sha256(Path(p)) != CODEC_SHA256:
        Path(p).unlink()
        raise SystemExit("NeuCodec weights do not match the official SHA-256; not used")


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def decode(codes):
    import torch
    with torch.no_grad():
        y = codec().decode_code(torch.tensor(codes)[None, None, :]).cpu().numpy()[0, 0, :]
    return y.astype(np.float32)


def encode(x16):
    import torch
    with torch.no_grad():
        return codec().encode_code(torch.from_numpy(x16.astype(np.float32))[None, None, :]).squeeze().tolist()


def prompt(text, ref_text, ref_codes):
    ref = "".join(f"<|speech_{c}|>" for c in ref_codes)
    return ("user: Convert the text to speech:"
            f"<|REF_TEXT_START|>{ref_text}<|REF_TEXT_END|>"
            f"<|REF_SPEECH_START|>{ref}<|REF_SPEECH_END|>"
            f"<|TARGET_TEXT_START|>{text}<|TARGET_TEXT_END|>"
            "\nassistant:<|TARGET_CODES_START|>")


def voices():
    return json.loads(VOICES.read_text()) if VOICES.exists() else {}


def generate(text, ref_text, ref_codes, seed, plain_len, temp=None):
    """Speech codes for text (cached by everything that changes them)."""
    samp = dict(SAMPLING, temp=temp if temp is not None else SAMPLING["temp"])
    p = _take_path(text, ref_text, ref_codes, seed, temp)
    if p.exists():
        return json.loads(p.read_text())
    L = llm()
    L.set_seed(seed)
    toks = L.tokenize(prompt(text, ref_text, ref_codes).encode("utf-8"), add_bos=False, special=True)
    end = L.tokenize(b"<|TARGET_CODES_END|>", add_bos=False, special=True)[0]
    max_new = int(TOK_PER_S * (plain_len * 0.16 + 2.5))
    ids, t0 = [], time.time()
    for tid in L.generate(toks, reset=True, **samp):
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
    if len(rec["codes"]) < 10:
        return np.zeros(int(0.1 * OUT_SR), np.float32)
    return G.trim(decode(rec["codes"]), OUT_SR)


def _take_path(text, ref_text, ref_codes, seed, temp=None):
    samp = dict(SAMPLING, temp=temp if temp is not None else SAMPLING["temp"])
    key = json.dumps([GGUF, text, ref_text, hashlib.sha1(str(ref_codes).encode()).hexdigest(), seed, samp],
                     ensure_ascii=False)
    return TAKES_DIR / f"{hashlib.sha1(key.encode()).hexdigest()[:16]}.json"


def asr(text, plain, V, seed, temp=None):
    """Whisper check of one cached take, stored in the take record (Whisper runs once per take).
    Kept apart from generation: after CTranslate2 (Whisper) has run, llama.cpp generates ~40 % slower
    in the same process, so builds generate every take first and check them afterwards."""
    p = _take_path(text, V["ref_text"], V["ref_codes"], seed, temp)
    rec = json.loads(p.read_text())
    if "asr" not in rec:
        a = take_audio(rec)
        hyp, _ = G.transcribe(a, OUT_SR)
        rec.update(asr=hyp, match=G.word_match(plain, hyp), dur=round(len(a) / OUT_SR, 2))
        p.write_text(json.dumps(rec))
    return rec


GOOD = float(os.environ.get("AUDAR_GOOD", "0.85"))   # a phrase whose best take matches below this gets more takes
MAX_TAKES = int(os.environ.get("AUDAR_MAX_TAKES", "5"))


def pregen(items, takes=TAKES):
    """Generate takes 1..takes of every (text, plain, V) before any Whisper check (see asr())."""
    for text, plain, V in items:
        for seed in range(1, takes + 1):
            generate(text, V["ref_text"], V["ref_codes"], seed, len(plain))


def best_take(text, plain, vid, takes=TAKES, V=None, seed=None):
    """Best of `takes` takes of one phrase (more, up to MAX_TAKES, while none is clean); (audio@24k, info).
    seed: a take chosen by hand (a line's "pick"), e.g. after a second Whisper check; it is used as it is."""
    V = V or voices()[vid]
    if seed:
        generate(text, V["ref_text"], V["ref_codes"], seed, len(plain))
        r = asr(text, plain, V, seed)
        return take_audio(r), {"chosen": seed, "pinned": True, "takes": [
            {"seed": seed, "score": r["match"], "match": r["match"], "dur": r["dur"], "asr": r["asr"]}]}
    n = takes
    while True:
        recs = [generate(text, V["ref_text"], V["ref_codes"], s, len(plain)) for s in range(1, n + 1)]
        recs = [asr(text, plain, V, s) for s in range(1, n + 1)]
        med = float(np.median([r["dur"] for r in recs]))
        rows = []
        for s, r in enumerate(recs, 1):
            pen = max(0.0, abs(np.log(max(r["dur"], 0.1) / med)) - 0.2) + (0.5 if r["truncated"] else 0.0)
            rows.append({"seed": s, "score": round(r["match"] - pen, 3), "match": r["match"], "dur": r["dur"],
                         "asr": r["asr"]})
        i = int(np.argmax([r["score"] for r in rows]))
        if rows[i]["match"] >= GOOD or n >= MAX_TAKES:
            break
        n += 1
    return take_audio(recs[i]), {"chosen": rows[i]["seed"], "takes": rows}


# ---------------------------------------------------------------- commands
def cmd_setup():
    from huggingface_hub import hf_hub_download
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if not (MODEL_DIR / GGUF).exists():
        hf_hub_download(REPO, GGUF, local_dir=str(MODEL_DIR))
    for f in ("LICENSE", *[P["sample"] for P in PROFILES.values()]):
        if not (MODEL_DIR / f).exists():
            hf_hub_download(REPO, f, local_dir=str(MODEL_DIR))
    fetch_codec()
    V = voices()
    srcs = {}
    for pid, P in PROFILES.items():
        x, sr = read_mono(MODEL_DIR / P["sample"])
        srcs[pid] = {"ref_text": P["text"], "ref_codes": encode(resample(x, sr, 16000))}
    text, plain = waqf(NARRATOR_SEED_TEXT), display_text(NARRATOR_SEED_TEXT)
    for pid in PROFILES:                      # all takes first, then the Whisper checks (see asr())
        for seed in range(1, 5):
            generate(text, srcs[pid]["ref_text"], srcs[pid]["ref_codes"], seed, len(plain), temp=0.6)
    for pid, P in PROFILES.items():
        # narrator reference: the profile reads a neutral sentence; keep the steadiest clean take
        src = srcs[pid]
        rows = []
        for seed in range(1, 5):
            rec = asr(text, plain, src, seed, temp=0.6)
            a = take_audio(rec)
            pr = G.prosody(a, OUT_SR)
            m = rec["match"]
            rows.append((m - 0.02 * abs((pr["f0_st_sd"] or 9) - 3.0), seed, rec, a, m, pr, rec["asr"]))
            print(f"  {pid} seed {seed}: match {m:.2f}  {pr}  {rec['asr']}")
        best = max(rows, key=lambda r: r[0])
        vid = f"narrator_{pid}"
        V[vid] = {"profile": f"demo_male_{pid[1]}", "style": P["style"], "source": f"{REPO}/{P['sample']}",
                  "ref_text": waqf(NARRATOR_SEED_TEXT), "ref_codes": best[2]["codes"],
                  "made_from": {"seed": best[1], "match": best[4], "prosody": best[5], "asr": best[6]}}
        write_mono(MODEL_DIR / f"{vid}.wav", resample(best[3], OUT_SR), SR)
        print(f"{vid}: seed {best[1]}, match {best[4]:.2f}")
    VOICES.parent.mkdir(parents=True, exist_ok=True)
    VOICES.write_text(json.dumps(V, ensure_ascii=False, indent=1))


def line_audio(film, ln, vid, takes=TAKES, emph_db=0.0):
    """One line in voice vid: best take per phrase, designed pauses. Returns raw48, meta, cache key.
    emph_db > 0 lifts the line's **stressed** words (see emphasis())."""
    V = voices()[vid]
    key = json.dumps([GGUF, vid, hashlib.sha1(str(V["ref_codes"]).encode()).hexdigest(), ln["text"], takes,
                      SAMPLING] + ([ln["pick"]] if ln.get("pick") else []) + ([emph_db] if emph_db else []),
                     ensure_ascii=False)
    h = hashlib.sha1(key.encode()).hexdigest()[:12]
    raw_p, meta_p = LINES / f"{h}_raw.wav", LINES / f"{h}.json"
    if raw_p.exists() and meta_p.exists():
        return read_mono(raw_p)[0], json.loads(meta_p.read_text()), h
    pieces, times, picks, t = [], [], [], 0.05
    level = None
    pick = ln.get("pick") or []           # optional take per phrase, pinned by hand (null = choose as usual)
    for i, ph in enumerate(phrases(ln["text"])):
        a, info = best_take(ph["eng"], ph["plain"], vid, takes, V, pick[i] if i < len(pick) else None)
        x = resample(a, OUT_SR)
        if emph_db:
            x, info["stressed"] = emphasis(x, SR, ph["stress"], emph_db)
        rms = float(np.sqrt(np.mean(x ** 2)) + 1e-9)
        level = level or rms
        x = x * min(2.0, max(0.5, level / rms))           # phrases of one line at one level
        pieces.append(x)
        times.append({"text": ph["display"], "start": round(t, 3), "end": round(t + len(x) / SR, 3)})
        picks.append(info)
        t += len(x) / SR
        if ph["pause"]:
            pieces.append(np.zeros(int(ph["pause"] * SR), np.float32))
            t += ph["pause"]
    raw = np.concatenate([np.zeros(int(0.05 * SR), np.float32), *pieces, np.zeros(int(0.25 * SR), np.float32)])
    LINES.mkdir(parents=True, exist_ok=True)
    write_mono(raw_p, raw)
    meta = {"phrases": times, "dur": round(len(raw) / SR, 3), "picks": picks}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False))
    return raw, meta, h


VARIANTS = ROOT / "scripts" / "vo_variants.json"


def variant_lines(film, variant):
    """A variant of a film's narration (scripts/vo_variants.json): its own voice, sampling temperature,
    stress lift and engine text per line (expression tags, punctuation, **stress**). The words must stay
    those of the main script, so captions and timing logic do not change."""
    F = G.script()["films"][film]
    Vr = json.loads(VARIANTS.read_text())["films"][film][variant]
    out = []
    for ln in F["lines"]:
        txt = Vr.get("lines", {}).get(ln["id"], ln["text"])
        a, b = G.norm_words(display_text(untag(txt))), G.norm_words(display_text(ln["text"]))
        if a != b:
            raise SystemExit(f"{film} {variant} {ln['id']}: the words differ from the main script\n  {a}\n  {b}")
        if len(phrases(txt)) != len(phrases(ln["text"])):
            raise SystemExit(f"{film} {variant} {ln['id']}: the pause marks differ from the main script")
        out.append({k: v for k, v in ln.items() if k not in ("pick", "pick_note")} |
                   {"text": txt, "display": ln["text"], "pick": Vr.get("pick", {}).get(ln["id"])})
    return Vr, out


def build(film, check=False, voice=None, variant=None):
    D = G.direction()
    F = dict(G.script()["films"][film])
    sfx = f".{variant}" if variant else ""
    emph = 0.0
    if variant:
        Vr, F["lines"] = variant_lines(film, variant)
        voice = voice or Vr["voice"]
        emph = float(Vr.get("stress_db", 0.0))
        if Vr.get("temp"):
            SAMPLING["temp"] = float(Vr["temp"])
    vid = voice or D["films"][film].get("audar_voice")
    if not vid:
        raise SystemExit(f"{film}: no audar_voice in scripts/voice_direction.json")
    tl_p = ROOT / "timelines" / f"{film}{sfx}.json"
    old = json.loads(tl_p.read_text()) if tl_p.exists() else {}
    if variant and not old.get("durationSec"):       # first build of a variant: the main film's closing length
        old = json.loads((ROOT / "timelines" / f"{film}.json").read_text())
    overhead = (old.get("durationSec") or 0) - (old.get("voEnd") or 0) if old.get("durationSec") else 11.0
    start = F.get("start", 2.0)
    budget = G.MAX_TOTAL - overhead - start
    Vv = voices()[vid]
    pregen([(ph["eng"], ph["plain"], Vv) for ln in F["lines"] for ph in phrases(ln["text"])])
    lines = [(ln, *line_audio(film, ln, vid, TAKES, emph)) for ln in F["lines"]]
    gaps = [0.0] + [ln.get("gap", 1.0) for ln, *_ in lines[1:]]
    lens = [m["phrases"][-1]["end"] if i == len(lines) - 1 else m["dur"] for i, (_, _, m, _) in enumerate(lines)]
    gaps, tempo = G.fit(lens, gaps, budget)
    if sum(lens) / tempo + sum(gaps) > budget + 0.05:
        raise SystemExit(f"{film}: narration {sum(lens) + sum(gaps):.1f}s does not fit {budget:.1f}s "
                         f"even at tempo {G.MAX_TEMPO}; shorten the text")
    raws, cleans, segs = [], [], []
    t_film, src = start, 0.0
    for i, (ln, raw, meta, h) in enumerate(lines):
        x = raw if tempo <= 1.0 else G._ff(raw, f"rubberband=tempo={tempo:.4f}")
        k = len(x) / len(raw)
        clean = G._ff(x, G.CHAIN)
        clean = clean[: len(x)] if len(clean) >= len(x) else np.pad(clean, (0, len(x) - len(clean)))
        clean = clean * (0.5 / (np.abs(clean).max() + 1e-9))
        ch = hashlib.sha1(f"{h}|{tempo:.4f}|{G.CHAIN}".encode()).hexdigest()[:12]
        write_mono(LINES / f"{ch}_clean.wav", clean)          # the mixer (mg.vo_track) reads lines from here
        t_film += gaps[i]
        dur = len(x) / SR
        ph = [{"text": p["text"], "at": round(t_film + p["start"] * k, 3), "end": round(t_film + p["end"] * k, 3)}
              for p in meta["phrases"]]
        segs.append({"line": ln["id"], "text": display_text(untag(ln.get("display", ln["text"]))),
                     "srcStart": round(src, 3),
                     "srcEnd": round(src + dur, 3), "at": round(t_film, 3), "end": round(t_film + dur, 3),
                     "speechEnd": ph[-1]["end"], "big": bool(ln.get("big")), "cache": ch, "phrases": ph})
        raws.append(x)
        cleans.append(clean)
        src += dur
        t_film += dur
    (ROOT / "public" / "vo" / "raw").mkdir(parents=True, exist_ok=True)
    (ROOT / "public" / "vo" / "clean").mkdir(parents=True, exist_ok=True)
    write_mono(ROOT / "public" / "vo" / "raw" / f"{film}{sfx}.wav", np.concatenate(raws))
    write_mono(ROOT / "public" / "vo" / "clean" / f"{film}{sfx}.wav", np.concatenate(cleans))
    V = voices()[vid]
    engine = {"engine": "Audar-TTS-V1-Flash (AudarAI, open weights, run locally)", "model": GGUF,
              "licence": LICENCE, "voice": vid, "profile": V["profile"], "style": V["style"],
              "takes_per_phrase": TAKES, "sampling": SAMPLING, "tempo": round(tempo, 3)}
    if variant:
        engine.update(variant=variant, stress_db=emph, expression_tags=True)
    tl = {"film": film, "slug": F["slug"], "track": F["track"], "fps": FPS,
          "durationSec": old.get("durationSec"),
          "vo": {"src": f"public/vo/clean/{film}{sfx}.wav", "engine": engine, "segments": segs},
          "voEnd": segs[-1]["speechEnd"], "cues": old.get("cues", {}), "endCard": old.get("endCard", {})}
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{film}{sfx}: voice {vid}, {len(segs)} lines, speech {segs[0]['at']:.1f}s -> {segs[-1]['speechEnd']:.1f}s"
          f" (projected film {segs[-1]['speechEnd'] + overhead:.1f}s, tempo {tempo:.3f})")
    if check:
        rep = []
        for s, x in zip(segs, cleans):
            hyp, _ = G.transcribe(x, SR)
            rep.append({"line": s["line"], "ref": s["text"], "asr": hyp, "word_match": G.word_match(s["text"], hyp)})
            print(f"  ASR {s['line']:4s} {rep[-1]['word_match']:5.2f}  {hyp}")
        (ROOT / "timelines" / f"{film}{sfx}.asr.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return tl


def cmd_audition(takes=2):
    """Every narrator voice reads each film's first and last line (best of `takes` per phrase).
    Ranked per film with vo_gemini.rank (pronunciation 50 %, pitch movement 25 %, depth 15 %, pace 10 %);
    the winner of each film goes to voice_direction.json films.<film>.audar_voice."""
    D = G.direction()
    S = G.script()
    V = voices()
    vids = sorted(V)
    AUDITION_DIR.mkdir(parents=True, exist_ok=True)
    per_film, reel = {}, []
    pregen([(ph["eng"], ph["plain"], V[vid]) for F in S["films"].values() for ln in (F["lines"][0], F["lines"][-1])
            for vid in vids for ph in phrases(ln["text"])], takes)
    for film, F in S["films"].items():
        rows = []
        for vid in vids:
            takes_ = []
            for k, ln in enumerate((F["lines"][0], F["lines"][-1])):
                raw, meta, _ = line_audio(film, ln, vid, takes)
                x = G.trim(raw, SR)
                takes_.append(G.score_take(x, SR, display_text(ln["text"])))
                if k == 0:
                    reel += [G._tick(), x]
            rows.append({"voice": vid, **G._avg(takes_)})
            print(f"  {film} {vid}: {rows[-1]}", flush=True)
        rows = G.rank(rows)
        per_film[film] = rows
        D["films"][film]["audar_voice"] = rows[0]["voice"]
        print(f"{film}: " + " · ".join(f"{r['voice']} {r['score']}" for r in rows), flush=True)
    G.DIRECTION.write_text(json.dumps(D, ensure_ascii=False, indent=1))
    (AUDITION_DIR / "نتائج الاختبار.json").write_text(json.dumps(per_film, ensure_ascii=False, indent=1))
    wav = MODEL_DIR / "audition.wav"
    write_mono(wav, np.concatenate(reel))
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "128k",
                    str(AUDITION_DIR / "مقارنة الأصوات.mp3")], check=True)
    write_report(per_film, V)
    return per_film


def write_report(per_film, V):
    names = {vid: f"{vid} ({v['style']})" for vid, v in V.items()}
    L = ["# اختبار الأصوات واختيار صوت كل فيلم", "",
         "المحرك: Audar-TTS-V1-Flash (أوزان مفتوحة من AudarAI، رخصة AudarAI Open License v1.0)، يعمل في البيئة "
         "السحابية نفسها دون حساب ولا دفع. لماذا هذا المحرك: `../مقارنة مواقع الأصوات وتراخيصها.md`.", "",
         "الأصوات المرشحة هي الأصوات الرجالية الاصطناعية الثلاثة التي ينشرها صاحب النموذج للاستخدام الحر "
         "(مولّدة بمزج عدة متحدثين ولا تشبه شخصًا حقيقيًا). كل صوت قرأ أول سطر وآخر سطر من كل فيلم، "
         "وكل عبارة وُلّدت مرتين واختيرت الأفضل نطقًا.", "",
         "الملف المسموع `مقارنة الأصوات.mp3`: أول سطر من كل فيلم بالأصوات الثلاثة بالترتيب "
         + "، ".join(sorted(V)) + " (نقرة قصيرة قبل كل صوت)، فيلمًا بعد فيلم.", "",
         "| الفيلم | الصوت المختار | النتيجة | سلامة النطق | حركة النبرة | الطبقة (Hz) | الحروف/ث | البدائل |",
         "|---|---|---|---|---|---|---|---|"]
    for film, rs in per_film.items():
        r = rs[0]
        alt = "، ".join(f"{names[x['voice']]}: {x['score']}" for x in rs[1:])
        L.append(f"| {film} | {names[r['voice']]} | {r['score']} | {r['match']:.2f} | {r.get('f0_st_sd')} | "
                 f"{r.get('f0_median')} | {r.get('rate')} | {alt} |")
    L += ["", "## كيف حُسبت النتيجة", "",
          "- سلامة النطق (50%): تطابق كلمات ما سمعه Whisper medium مع النص.",
          "- حركة النبرة (25%): الانحراف المعياري لطبقة الصوت بأنصاف الدرجات؛ الصوت الرتيب نحو 1، والسرد الحي 3 إلى 4.",
          "- العمق (15%): الطبقة الوسيطة؛ الأعمق أعلى درجة (85 Hz عميق، 145 Hz خفيف).",
          "- الإيقاع (10%): الحروف في الثانية خارج الوقفات، قريبًا من 12.5.",
          "", "هذه مقاييس آلية. لم يُسمع أي صوت بأذن بشرية في هذه البيئة: الاستماع إلى `مقارنة الأصوات.mp3` "
          "وإلى الأفلام نفسها خطوة لازمة، ويمكن تغيير صوت أي فيلم من `scripts/voice_direction.json` "
          "(الحقل audar_voice) ثم إعادة بنائه."]
    (AUDITION_DIR / "نتائج الاختبار.md").write_text("\n".join(L) + "\n")


def cmd_say(text, vid):
    a, info = best_take(waqf(text), display_text(text), vid)
    out = MODEL_DIR / "say.wav"
    write_mono(out, resample(a, OUT_SR), SR)
    print(out, json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], True) for a in sys.argv[1:] if a.startswith("--"))
    cmd = args[0] if args else ""
    if cmd == "setup":
        cmd_setup()
    elif cmd == "audition":
        cmd_audition()
    elif cmd == "say":
        cmd_say(args[1], opts.get("voice", "narrator_m2"))
    elif cmd == "build":
        build(args[1], check=bool(opts.get("check")), voice=opts.get("voice"), variant=opts.get("variant"))
    else:
        print(__doc__)
