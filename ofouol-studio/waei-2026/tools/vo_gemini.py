"""vo_gemini.py: Arabic narration with Gemini 3.8 Flash TTS (Google AI Studio, free tier).

    python3 tools/vo_gemini.py voices                  # Arabic male voices in the Voice Library
    python3 tools/vo_gemini.py design                  # create the designed narrator voices (once)
    python3 tools/vo_gemini.py audition                # the same lines with every candidate, scored
    python3 tools/vo_gemini.py choose                  # best voices x each film's lines -> voice per film
    python3 tools/vo_gemini.py build film-3 [--check]  # full narration -> timelines/film-3.json
    python3 tools/vo_gemini.py selftest                # timing and pitch code on local audio, no API

Key: a free Gemini API key from Google AI Studio (no billing). Either an environment variable
GEMINI_API_KEY, or a network secret in the cloud environment that adds the header x-goog-api-key
for generativelanguage.googleapis.com (then the key never enters this container). Never commit it.

Text comes from scripts/vo_v3.json (the vowelled script); delivery from scripts/voice_direction.json.
Each line is one request, so the voice keeps its intonation across the line; ⏸ / ⏸⏸ become the
documented <short pause> / <long pause> tags. Phrase times (captions and picture cues) are then
measured on the audio: Whisper word times place each phrase boundary, snapped to the real silence.
The timeline keeps the schema of tools/vo.py, so the films' edit.py scripts re-time themselves.
No voice is cloned: prebuilt, Voice Library or designed (described in words) voices only.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vo import (FPS, LINES, SR, STUDIO, ROOT, _TASHKEEL_DROP, display_text, read_mono, resample,  # noqa: E402
                write_mono)

API = "https://generativelanguage.googleapis.com/v1beta"
CACHE = STUDIO / ".cache" / "tts" / "gemini"
DIRECTION = ROOT / "scripts" / "voice_direction.json"
VOICES_DIR = ROOT / "scripts" / "voices"
AUDITION_DIR = ROOT / "deliverables" / "اختبار الأصوات"
CHAIN = ("highpass=f=60,equalizer=f=180:t=q:w=1.0:g=1.0,deesser=i=0.2,"
         "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=160:makeup=2")
MAX_TOTAL = 89.8          # seconds; PROMPT: 60-90 s per film
MIN_GAP = 0.35
MAX_TEMPO = 1.06          # never speed a line up by more than 6 %


class ApiError(RuntimeError):
    pass


class DailyQuota(ApiError):
    pass


# ---------------------------------------------------------------- API
def _headers():
    h = {"Content-Type": "application/json"}
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if k:
        h["x-goog-api-key"] = k
    return h


def call(method, path, body=None, params=None, tries=7):
    import requests
    for i in range(tries):
        r = requests.request(method, API + path, headers=_headers(), json=body, params=params, timeout=300)
        if r.status_code == 429 or r.status_code >= 500:
            txt = r.text
            if r.status_code == 429 and re.search(r"PerDay|per day|daily", txt, re.I):
                raise DailyQuota(f"daily free quota reached: {txt[:300]}")
            m = re.search(r'"retryDelay":\s*"(\d+(?:\.\d+)?)s"', txt)
            delay = float(m.group(1)) + 1 if m else min(90, 6 * 2 ** i)
            print(f"  [{r.status_code}] waiting {delay:.0f} s", flush=True)
            time.sleep(delay)
            continue
        if r.status_code >= 400:
            raise ApiError(f"{r.status_code} {r.text[:600]}")
        return r.json()
    raise ApiError(f"gave up after {tries} tries on {path}")


def _wav_bytes_to_array(b: bytes):
    if b[:4] == b"RIFF":
        with wave.open(io.BytesIO(b), "rb") as w:
            sr, ch = w.getframerate(), w.getnchannels()
            a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        return a.reshape(-1, ch).mean(1), sr
    return np.frombuffer(b, "<i2").astype(np.float32) / 32768, 24000      # audio/l16 default


def tts(text: str, voice: str, style: str, model: str):
    """One request; cached by (model, voice, style, text). Returns (mono float32, sr)."""
    key = json.dumps([model, voice, style, text], ensure_ascii=False)
    h = hashlib.sha1(key.encode()).hexdigest()[:14]
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{h}.wav"
    if p.exists():
        return read_mono(p)
    content = {"type": "text", "text": text}
    if style:
        content["annotations"] = [{"type": "speech_metadata", "style": style}]
    body = {"model": model, "input": [{"type": "user_input", "content": [content]}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": [{"voice": voice}]}}
    js = call("POST", "/interactions", body)
    data = None
    for st in js.get("steps", []):
        for c in st.get("content", []) or []:
            if c.get("type") == "audio" and c.get("data"):
                data = c["data"]
    if data is None and js.get("output_audio", {}).get("data"):
        data = js["output_audio"]["data"]
    if data is None:
        raise ApiError(f"no audio in response: {json.dumps(js)[:400]}")
    x, sr = _wav_bytes_to_array(base64.b64decode(data))
    write_mono(p, x, sr)
    (CACHE / f"{h}.json").write_text(key)
    return x, sr


def list_voices(params):
    out, token = [], None
    while True:
        q = dict(params, page_size=1000)
        if token:
            q["page_token"] = token
        js = call("GET", "/voices", params=q)
        out += js.get("voices", [])
        token = js.get("next_page_token") or js.get("nextPageToken")
        if not token:
            return out


# ---------------------------------------------------------------- text
def engine_text(text: str) -> str:
    """Script line -> transcript for the model (vowels kept, pause marks -> pause tags)."""
    s = text.replace("**", "").replace("«", "").replace("»", "")
    s = s.replace("⏸⏸", " <long pause> ").replace("⏸", " <short pause> ")
    return re.sub(r"\s+", " ", s).strip()


def split_phrases(text: str):
    """[(display, pause_after_marker)] exactly as tools/vo.py splits the line."""
    parts = re.split(r"(⏸⏸|⏸)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = parts[i].strip()
        if ph:
            out.append((display_text(ph), parts[i + 1] if i + 1 < len(parts) else ""))
    return out


_AR_LETTERS = re.compile("[ء-ي]")


def norm_words(s: str):
    s = _TASHKEEL_DROP.sub("", s).replace("ّ", "").replace("ً", "")
    s = re.sub("[^ء-ي ]", " ", s)
    s = re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return s.split()


# ---------------------------------------------------------------- audio analysis
def frame_db(x, sr, win=0.02, hop=0.01):
    n, hp = int(win * sr), int(hop * sr)
    if len(x) < n:
        return np.array([-120.0]), hp
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hp]
    return 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9), hp


def silences(x, sr, min_len=0.12):
    """[(start_s, end_s)] of pauses inside the speech."""
    db, hp = frame_db(x, sr)
    thr = max(-50.0, db.max() - 36.0)
    quiet = db < thr
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * hp / sr >= min_len:
                out.append((i * hp / sr, j * hp / sr))
            i = j
        else:
            i += 1
    return out


def trim(x, sr, pre=0.04, post=0.12):
    db, hp = frame_db(x, sr)
    thr = max(-50.0, db.max() - 40.0)
    v = np.where(db >= thr)[0]
    if not len(v):
        return x
    a = max(0, int(v[0] * hp - pre * sr))
    b = min(len(x), int((v[-1] + 2) * hp + post * sr))
    return x[a:b]


def f0_track(x, sr, fmin=60.0, fmax=320.0):
    """YIN pitch track (Hz, nan where unvoiced) at 10 ms hops."""
    x = resample(x, sr, 16000).astype(np.float64)
    sr = 16000
    n, hop = 640, 160
    tmin, tmax = int(sr / fmax), int(sr / fmin)
    db, _ = frame_db(x.astype(np.float32), sr, win=n / sr, hop=hop / sr)
    gate = db.max() - 35.0
    out = []
    for k, st in enumerate(range(0, len(x) - n - tmax, hop)):
        if k < len(db) and db[k] < gate:
            out.append(np.nan)
            continue
        seg = x[st: st + n + tmax]
        w = seg[:n]
        e0 = np.dot(w, w)
        cs = np.concatenate([[0.0], np.cumsum(seg ** 2)])
        energy = cs[np.arange(tmax + 1) + n] - cs[np.arange(tmax + 1)]
        acf = np.correlate(seg, w, mode="valid")[: tmax + 1]
        d = e0 + energy - 2 * acf
        d[0] = 0
        cm = d[1:] * np.arange(1, tmax + 1) / (np.cumsum(d[1:]) + 1e-12)
        cm = np.concatenate([[1.0], cm])
        cand = np.where(cm[tmin:tmax] < 0.15)[0]
        if not len(cand):
            out.append(np.nan)
            continue
        t = cand[0] + tmin
        while t + 1 < tmax and cm[t + 1] < cm[t]:
            t += 1
        out.append(sr / t)
    return np.array(out)


def prosody(x, sr):
    f0 = f0_track(x, sr)
    v = f0[~np.isnan(f0)]
    if len(v) < 20:
        return {"f0_median": None, "f0_st_sd": None, "voiced": 0.0}
    med = float(np.median(v))
    st = 12 * np.log2(v / med)
    st = st[np.abs(st) < 12]
    return {"f0_median": round(med, 1), "f0_st_sd": round(float(st.std()), 2),
            "voiced": round(len(v) * 0.01, 2)}


_WHISPER = None


def whisper():
    global _WHISPER
    if _WHISPER is None:
        os.environ.setdefault("HF_HOME", str(STUDIO / ".cache" / "hf"))
        os.environ["HF_HUB_DISABLE_XET"] = "1"
        from faster_whisper import WhisperModel
        _WHISPER = WhisperModel(os.environ.get("ASR_MODEL", "medium"), device="cpu", compute_type="int8")
    return _WHISPER


def transcribe(x, sr, words=False):
    out, _ = whisper().transcribe(resample(x, sr, 16000), language="ar", beam_size=5,
                                  word_timestamps=words, vad_filter=False)
    out = list(out)
    text = " ".join(o.text.strip() for o in out)
    ws = [(w.word, w.start, w.end) for o in out for w in (o.words or [])] if words else []
    return text, ws


def word_match(ref: str, hyp: str) -> float:
    import difflib
    return round(difflib.SequenceMatcher(None, norm_words(ref), norm_words(hyp)).ratio(), 3)


# ---------------------------------------------------------------- phrase timing
def phrase_times(x, sr, phrases, words=None):
    """Start/end (s) of each phrase in x. phrases: [display texts]. words: Whisper (word, s, e)."""
    db, hp = frame_db(x, sr)
    thr = max(-50.0, db.max() - 40.0)
    v = np.where(db >= thr)[0]
    on, off = v[0] * hp / sr, (v[-1] + 2) * hp / sr
    if len(phrases) == 1:
        return [(round(on, 3), round(off, 3))]
    sil = [s for s in silences(x, sr) if s[0] > on + 0.05 and s[1] < off - 0.05]
    ref = [norm_words(p) for p in phrases]
    # expected boundary times: Whisper alignment if possible, else letters in proportion
    letters = [len(_AR_LETTERS.findall(_TASHKEEL_DROP.sub("", p))) for p in phrases]
    cum = np.cumsum(letters) / max(1, sum(letters))
    expect = [on + (off - on) * c for c in cum[:-1]]
    if words:
        import difflib
        flat = [w for r in ref for w in r]
        owner = [i for i, r in enumerate(ref) for _ in r]
        hyp = [norm_words(w[0]) for w in words]
        hyp_tok = [h[0] if h else "" for h in hyp]
        sm = difflib.SequenceMatcher(None, flat, hyp_tok, autojunk=False)
        r2h = {}
        for a, b, n in sm.get_matching_blocks():
            for k in range(n):
                r2h[a + k] = b + k
        for i in range(len(phrases) - 1):
            last = max(k for k, o in enumerate(owner) if o == i) if i in owner else None
            first = min(k for k, o in enumerate(owner) if o == i + 1) if (i + 1) in owner else None
            e = next((words[r2h[k]][2] for k in range(last, -1, -1) if k in r2h and owner[k] == i), None) \
                if last is not None else None
            s = next((words[r2h[k]][1] for k in range(first, len(flat)) if k in r2h and owner[k] == i + 1), None) \
                if first is not None else None
            # trust Whisper only when it heard words on both sides (it sometimes drops a phrase)
            if e is not None and s is not None and e - 0.05 <= s <= e + 1.5 and on < e < off:
                expect[i] = (e + s) / 2
    # choose one silence per boundary, in order, nearest to the expected time (longer pauses win ties)
    times, prev_end, used = [], on, -1
    bounds = []
    for i, ex in enumerate(expect):
        best, score = None, 1e9
        for j, (a, b) in enumerate(sil):
            if j <= used or a < prev_end + 0.15:
                continue
            mid = (a + b) / 2
            sc = abs(mid - ex) - 0.5 * min(b - a, 0.8)
            if sc < score and abs(mid - ex) < 1.2:
                best, score = j, sc
        if best is None:
            ex = min(max(ex, prev_end + 0.2), off - 0.2)
            bounds.append((ex, ex))
            prev_end = ex
        else:
            used = best
            bounds.append(sil[best])
            prev_end = sil[best][1]
    starts = [on] + [b[1] for b in bounds]
    ends = [b[0] for b in bounds] + [off]
    return [(round(s, 3), round(e, 3)) for s, e in zip(starts, ends)]


# ---------------------------------------------------------------- direction
def direction():
    return json.loads(DIRECTION.read_text())


def style_for(D, film, line_id, voice):
    F = D["films"][film]
    parts = []
    if not str(voice).startswith("voice_"):      # designed voices carry the persona already
        parts.append(D["persona"])
    parts.append(f"Mood of the film: {F['mood']}.")
    ls = F["lines"].get(line_id)
    if ls:
        parts.append(f"This line: {ls}.")
    return " ".join(parts)


def script():
    return json.loads((ROOT / "scripts" / "vo_v3.json").read_text())


def line_of(film, lid):
    return next(l for l in script()["films"][film]["lines"] if l["id"] == lid)


# ---------------------------------------------------------------- commands
def cmd_voices():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    found = {}
    for lang in ("ar", "ar-SA", "ar-XA", "ar-EG", "ar-AE", "ar-JO", "ar-MSA"):
        try:
            for v in list_voices({"language_code": lang, "gender": "male"}):
                found[v.get("id") or v.get("name")] = v
        except ApiError as e:
            print(f"  {lang}: {str(e)[:120]}")
    prebuilt = list_voices({"type": "prebuilt", "gender": "male"})
    out = {"arabic_male": list(found.values()), "prebuilt_male": prebuilt}
    (VOICES_DIR / "library.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"Arabic male voices: {len(found)} · prebuilt male: {len(prebuilt)}")
    for v in list(found.values())[:40]:
        print(f"  {v.get('id')} | {v.get('display_name')} ({v.get('language_code')}, {v.get('accent')}, "
              f"pitch={v.get('pitch')}): {str(v.get('description'))[:90]}")
    return out


def cmd_design():
    D = direction()
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    p = VOICES_DIR / "designed.json"
    have = json.loads(p.read_text()) if p.exists() else {}
    lang = "ar-SA"
    lib = VOICES_DIR / "library.json"
    if lib.exists():
        codes = [v.get("language_code") for v in json.loads(lib.read_text())["arabic_male"] if v.get("language_code")]
        if codes:
            lang = max(set(codes), key=codes.count)
    for d in D["audition"]["designed"]:
        if d["key"] in have:
            continue
        body = {"store": True, "voice": {"model": D["model"], "type": "prompted", "display_name": d["display_name"],
                                         "gender": "male", "language_code": lang, "prompted": {"input": d["input"]}}}
        js = call("POST", "/voices", body)
        vid = js.get("id") or js.get("name", "").split("/")[-1] or js.get("voice", {}).get("id")
        audio = (js.get("sample_audio") or {}).get("data")
        if audio:
            x, sr = _wav_bytes_to_array(base64.b64decode(audio))
            write_mono(CACHE / f"design_{d['key']}.wav", x, sr)
        have[d["key"]] = {"id": vid, "display_name": d["display_name"], "language_code": lang, "input": d["input"]}
        print(f"  designed {d['key']} -> {vid}")
    p.write_text(json.dumps(have, ensure_ascii=False, indent=1))
    return have


def candidates(D):
    c = [(v, "prebuilt") for v in D["audition"]["prebuilt"]]
    lib = VOICES_DIR / "library.json"
    if lib.exists():
        L = json.loads(lib.read_text())
        ok = {(v.get("display_name") or v.get("id")) for v in L["prebuilt_male"]}
        if ok:
            c = [(v, k) for v, k in c if v in ok]
        ar = [v for v in L["arabic_male"] if (v.get("type") or "prebuilt") == "prebuilt"]
        ar.sort(key=lambda v: (0 if re.search("narrat|documentar|storytell|audiobook", json.dumps(v), re.I) else 1,
                               0 if v.get("pitch") == "low" else 1))
        for v in ar[: D["audition"].get("library_max", 6)]:
            c.append((v.get("id") or v.get("name"), "library"))
    des = VOICES_DIR / "designed.json"
    if des.exists():
        for k, v in json.loads(des.read_text()).items():
            c.append((v["id"], f"designed:{k}"))
    seen, out = set(), []
    for v, k in c:
        if v and v not in seen:
            seen.add(v)
            out.append((v, k))
    return out


def audition_take(D, voice, film, lid):
    ln = line_of(film, lid)
    x, sr = tts(engine_text(ln["text"]), voice, style_for(D, film, lid, voice), D["model"])
    x = trim(x, sr)
    return x, sr, display_text(ln["text"])


def score_take(x, sr, ref):
    hyp, _ = transcribe(x, sr)
    pr = prosody(x, sr)
    sil = silences(x, sr, 0.25)
    dur = len(x) / sr
    speech = dur - sum(b - a for a, b in sil)
    letters = len(_AR_LETTERS.findall(ref))
    return {"dur": round(dur, 2), "rate": round(letters / max(speech, 0.1), 1), "pauses": len(sil),
            "match": word_match(ref, hyp), "asr": hyp, **pr}


def cmd_audition(only=None):
    D = direction()
    cands = candidates(D)
    if only:
        cands = [c for c in cands if c[0] in only]
    AUDITION_DIR.mkdir(parents=True, exist_ok=True)
    rows, pack = [], []
    tick = _tick()
    for n, (voice, kind) in enumerate(cands, 1):
        takes = []
        for film, lid in D["audition"]["lines"]:
            try:
                x, sr, ref = audition_take(D, voice, film, lid)
            except DailyQuota as e:
                print(f"STOP: {e}")
                return _write_audition(rows)
            except ApiError as e:
                print(f"  {voice}: {str(e)[:160]}")
                takes = None
                break
            x48 = resample(x, sr, SR)
            takes.append((score_take(x, sr, ref), x48))
        if not takes:
            continue
        sc = {k: round(float(np.nanmean([t[0][k] for t in takes if t[0][k] is not None])), 2)
              for k in ("dur", "rate", "match", "f0_median", "f0_st_sd")
              if any(t[0][k] is not None for t in takes)}
        sc["pauses"] = sum(t[0]["pauses"] for t in takes)
        rows.append({"n": n, "voice": voice, "kind": kind, **sc,
                     "asr": [t[0]["asr"] for t in takes]})
        seg = [tick]
        for t in takes:
            seg += [t[1], np.zeros(int(0.7 * SR), np.float32)]
        pack.append(np.concatenate(seg))
        print(f"  {n:2d} {voice:24s} match {sc.get('match')}  f0 {sc.get('f0_median')} Hz  "
              f"var {sc.get('f0_st_sd')} st  rate {sc.get('rate')} l/s", flush=True)
    if pack:
        allx = np.concatenate(pack)
        allx = allx * (0.7 / (np.abs(allx).max() + 1e-9))
        wav = CACHE / "audition_pack.wav"
        write_mono(wav, allx)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-ar", "48000", "-b:a", "128k",
                        str(AUDITION_DIR / "مقارنة الأصوات.mp3")], check=True)
    return _write_audition(rows)


def _tick():
    t = np.arange(int(0.08 * SR)) / SR
    s = 0.25 * np.sin(2 * math.pi * 1500 * t) * np.exp(-t * 40)
    return np.concatenate([np.zeros(int(0.4 * SR)), s, np.zeros(int(0.5 * SR))]).astype(np.float32)


def rank(rows):
    """Pronunciation first, then expressiveness (pitch movement), then depth; pace as a gate."""
    out = []
    for r in rows:
        if r.get("f0_median") is None:
            continue
        expr = min(r.get("f0_st_sd", 0), 4.5) / 4.5                 # monotone ~1 st, lively narration 3-4 st
        depth = 1 - min(max((r["f0_median"] - 85) / 60, 0), 1)      # 85 Hz deep ... 145 Hz light
        pace = 1 - min(abs(r.get("rate", 12) - 12.5) / 6, 1)          # Arabic letters per second
        r["score"] = round(100 * (0.5 * r["match"] + 0.25 * expr + 0.15 * depth + 0.10 * pace), 1)
        out.append(r)
    return sorted(out, key=lambda r: -r["score"])


def _write_audition(rows):
    rows = rank(rows)
    (AUDITION_DIR / "نتائج الاختبار.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    return rows


def _avg(takes):
    sc = {k: round(float(np.nanmean([t[k] for t in takes if t[k] is not None])), 2)
          for k in ("dur", "rate", "match", "f0_median", "f0_st_sd") if any(t[k] is not None for t in takes)}
    sc["pauses"] = sum(t["pauses"] for t in takes)
    return sc


def cmd_choose():
    """Stage 2: the best voices of the audition read each film's first and last line; best per film wins."""
    D = direction()
    res = AUDITION_DIR / "نتائج الاختبار.json"
    if not res.exists():
        raise SystemExit("run the audition first")
    top = [r["voice"] for r in json.loads(res.read_text())][: D["audition"].get("per_film_top", 3)]
    data = script()
    per_film = {}
    for film, F in data["films"].items():
        lids = [F["lines"][0]["id"], F["lines"][-1]["id"]]
        rows = []
        for v in top:
            takes = []
            for lid in lids:
                try:
                    x, sr, ref = audition_take(D, v, film, lid)
                except DailyQuota as e:
                    raise SystemExit(f"STOP: {e}")
                takes.append(score_take(x, sr, ref))
            rows.append({"voice": v, **_avg(takes)})
        rows = rank(rows)
        per_film[film] = rows
        D["films"][film]["voice"] = rows[0]["voice"]
        print(f"  {film}: " + " · ".join(f"{r['voice']} {r['score']}" for r in rows), flush=True)
    DIRECTION.write_text(json.dumps(D, ensure_ascii=False, indent=1))
    (AUDITION_DIR / "اختيار كل فيلم.json").write_text(json.dumps(per_film, ensure_ascii=False, indent=1))
    write_report()
    return per_film


def write_report():
    """Arabic summary of both stages for the deliverables (numbers only; the ears decide in the end)."""
    D = direction()
    res = AUDITION_DIR / "نتائج الاختبار.json"
    rows = json.loads(res.read_text()) if res.exists() else []
    pf_p = AUDITION_DIR / "اختيار كل فيلم.json"
    per_film = json.loads(pf_p.read_text()) if pf_p.exists() else {}
    names = {}
    des = VOICES_DIR / "designed.json"
    if des.exists():
        names = {v["id"]: f"صوت مصمَّم ({k})" for k, v in json.loads(des.read_text()).items()}
    nm = lambda v: names.get(v, v)
    L = ["# اختبار الأصوات واختيار صوت كل فيلم", "",
         f"النموذج: `{D['model']}` (Google AI Studio، الطبقة المجانية). لماذا هذا الموقع دون غيره: "
         "`../مقارنة مواقع الأصوات وتراخيصها.md`.", "",
         "## المرحلة الأولى: كل الأصوات بالجملتين نفسيهما", "",
         "الجملتان: " + " · ".join(f"{f} {l}" for f, l in D["audition"]["lines"]) +
         ". الملف المسموع `مقارنة الأصوات.mp3` بالترتيب نفسه (نقرة قصيرة قبل كل صوت).", "",
         "| الترتيب | الصوت | النوع | النتيجة | سلامة النطق | حركة النبرة (نصف درجة) | الطبقة (Hz) | الحروف/ث |",
         "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        L.append(f"| {i} | {nm(r['voice'])} | {r.get('kind', '')} | {r['score']} | {r['match']:.2f} | "
                 f"{r.get('f0_st_sd')} | {r.get('f0_median')} | {r.get('rate')} |")
    if per_film:
        L += ["", "## المرحلة الثانية: أفضل الأصوات بأول سطر وآخر سطر من كل فيلم", "",
              "| الفيلم | الصوت المختار | النتيجة | البدائل |", "|---|---|---|---|"]
        for film, rs in per_film.items():
            alt = "، ".join(f"{nm(r['voice'])} ({r['score']})" for r in rs[1:])
            L.append(f"| {film} | {nm(rs[0]['voice'])} | {rs[0]['score']} | {alt} |")
    L += ["", "## كيف حُسبت النتيجة", "",
          "- سلامة النطق (50%): تطابق كلمات ما سمعه Whisper medium مع النص.",
          "- حركة النبرة (25%): الانحراف المعياري لطبقة الصوت بأنصاف الدرجات؛ الصوت الرتيب نحو 1، والسرد الحي 3 إلى 4.",
          "- العمق (15%): الطبقة الوسيطة؛ الأعمق أعلى درجة (85 Hz عميق، 145 Hz خفيف).",
          "- الإيقاع (10%): الحروف في الثانية خارج الوقفات، قريبًا من 12.5.",
          "", "هذه مقاييس آلية. لم يُسمع أي صوت بأذن بشرية في هذه البيئة: الاستماع إلى `مقارنة الأصوات.mp3` "
          "وإلى الأفلام نفسها خطوة لازمة، ويمكن تغيير صوت أي فيلم من `scripts/voice_direction.json` ثم إعادة بنائه."]
    (AUDITION_DIR / "نتائج الاختبار.md").write_text("\n".join(L) + "\n")


def fit(lines, gaps, budget):
    """Shrink gaps (not below MIN_GAP), then tempo up to MAX_TEMPO, so speech fits in budget s."""
    speech = sum(l for l in lines)
    total = speech + sum(gaps)
    if total <= budget:
        return gaps, 1.0
    over = total - budget
    room = sum(max(0.0, g - MIN_GAP) for g in gaps[1:])
    k = min(1.0, over / room) if room else 0.0
    gaps = [gaps[0]] + [g - k * max(0.0, g - MIN_GAP) for g in gaps[1:]]
    total = speech + sum(gaps)
    if total <= budget:
        return gaps, 1.0
    tempo = min(MAX_TEMPO, speech / max(budget - sum(gaps), 1.0))
    return gaps, tempo


def build(film, check=False, voice=None):
    D = direction()
    data = script()
    F = data["films"][film]
    voice = voice or D["films"][film].get("voice")
    if not voice:
        raise SystemExit(f"{film}: no voice chosen in scripts/voice_direction.json")
    tl_p = ROOT / "timelines" / f"{film}.json"
    old = json.loads(tl_p.read_text()) if tl_p.exists() else {}
    overhead = (old.get("durationSec") or 0) - (old.get("voEnd") or 0) if old.get("durationSec") else 11.0
    start = F.get("start", 2.0)
    budget = MAX_TOTAL - overhead - start
    takes = []
    for ln in F["lines"]:
        x, sr = tts(engine_text(ln["text"]), voice, style_for(D, film, ln["id"], voice), D["model"])
        x = trim(x, sr)
        takes.append((ln, x, sr))
    gaps = [0.0] + [ln.get("gap", 0.8) for ln, _, _ in takes[1:]]
    lens = [len(x) / sr for _, x, sr in takes]
    gaps, tempo = fit(lens, gaps, budget)
    raws, cleans, segs = [], [], []
    t_film, src = start, 0.0
    for i, (ln, x, sr) in enumerate(takes):
        x48 = resample(x, sr, SR)
        if tempo > 1.0:
            x48 = _ff(x48, f"rubberband=tempo={tempo:.4f}")
        phr = split_phrases(ln["text"])
        words = None
        if len(phr) > 1:
            _, words = transcribe(x48, SR, words=True)
        pt = phrase_times(x48, SR, [p[0] for p in phr], words)
        clean = _ff(x48, CHAIN)
        clean = clean[: len(x48)] if len(clean) >= len(x48) else np.pad(clean, (0, len(x48) - len(clean)))
        clean = clean * (0.5 / (np.abs(clean).max() + 1e-9))
        t_film += gaps[i]
        dur = len(x48) / SR
        h = hashlib.sha1(json.dumps([film, ln["id"], voice, tempo, len(x48)]).encode()).hexdigest()[:12]
        LINES.mkdir(parents=True, exist_ok=True)
        write_mono(LINES / f"{h}_clean.wav", clean)            # the mixer (mg.vo_track) reads lines from here
        segs.append({"line": ln["id"], "text": display_text(ln["text"]), "srcStart": round(src, 3),
                     "srcEnd": round(src + dur, 3), "at": round(t_film, 3), "end": round(t_film + dur, 3),
                     "speechEnd": round(t_film + pt[-1][1], 3), "big": bool(ln.get("big")), "cache": h,
                     "phrases": [{"text": p[0], "at": round(t_film + a, 3), "end": round(t_film + b, 3)}
                                 for p, (a, b) in zip(phr, pt)]})
        raws.append(x48)
        cleans.append(clean)
        src += dur
        t_film += dur
    (ROOT / "public" / "vo" / "raw").mkdir(parents=True, exist_ok=True)
    (ROOT / "public" / "vo" / "clean").mkdir(parents=True, exist_ok=True)
    write_mono(ROOT / "public" / "vo" / "raw" / f"{film}.wav", np.concatenate(raws))
    write_mono(ROOT / "public" / "vo" / "clean" / f"{film}.wav", np.concatenate(cleans))
    engine = {"engine": "Gemini 3.8 Flash TTS (Google AI Studio, free tier)", "model": D["model"],
              "voice": voice, "persona": D["persona"], "mood": D["films"][film]["mood"],
              "tempo": round(tempo, 3)}
    tl = {"film": film, "slug": F["slug"], "track": F["track"], "fps": FPS,
          "durationSec": old.get("durationSec"),
          "vo": {"src": f"public/vo/clean/{film}.wav", "engine": engine, "segments": segs},
          "voEnd": segs[-1]["speechEnd"], "cues": old.get("cues", {}), "endCard": old.get("endCard", {})}
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    print(f"{film}: voice {voice}, {len(segs)} lines, speech {segs[0]['at']:.1f}s -> {segs[-1]['speechEnd']:.1f}s"
          f" (projected film {segs[-1]['speechEnd'] + overhead:.1f}s, tempo {tempo:.3f})")
    if check:
        rep = []
        for s, x in zip(segs, cleans):
            hyp, _ = transcribe(x, SR)
            rep.append({"line": s["line"], "ref": s["text"], "asr": hyp, "word_match": word_match(s["text"], hyp)})
            print(f"  ASR {s['line']:4s} {rep[-1]['word_match']:5.2f}  {hyp}")
        (ROOT / "timelines" / f"{film}.asr.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return tl


def _ff(x, af):
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp_in, tmp_out = CACHE / "_ff_in.wav", CACHE / "_ff_out.wav"
    write_mono(tmp_in, x)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp_in), "-af", af, "-ar", str(SR), "-ac", "1",
                    str(tmp_out)], check=True)
    y, _ = read_mono(tmp_out)
    return y


def cmd_selftest():
    """Check phrase timing and pitch code on the existing local narration (no API)."""
    from vo import LINES
    data = script()
    errs = []
    for film in ("film-3", "film-2", "film-5"):
        tl = json.loads((ROOT / "timelines" / f"{film}.json").read_text())
        for s in tl["vo"]["segments"]:
            p = LINES / f"{s['cache']}_clean.wav"
            if not p.exists() or len(s["phrases"]) < 2:
                continue
            x, sr = read_mono(p)
            ln = next(l for l in data["films"][film]["lines"] if l["id"] == s["line"])
            phr = [q[0] for q in split_phrases(ln["text"])]
            _, words = transcribe(x, sr, words=True)
            got = phrase_times(x, sr, phr, words)
            want = [(q["at"] - s["at"], q["end"] - s["at"]) for q in s["phrases"]]
            e = max(max(abs(a - c), abs(b - d)) for (a, b), (c, d) in zip(got, want))
            errs.append(e)
            pr = prosody(x, sr)
            print(f"  {film} {s['line']}: max phrase-edge error {e:.3f} s · f0 {pr['f0_median']} Hz "
                  f"· pitch movement {pr['f0_st_sd']} st")
    print(f"selftest: {len(errs)} lines, worst edge error {max(errs):.3f} s")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "voices":
        cmd_voices()
    elif a[0] == "design":
        cmd_design()
    elif a[0] == "audition":
        cmd_audition(a[1:] or None)
        write_report()
    elif a[0] == "choose":
        cmd_choose()
    elif a[0] == "build":
        v = next((x.split("=", 1)[1] for x in a if x.startswith("--voice=")), None)
        build(a[1], check="--check" in a, voice=v)
    elif a[0] == "selftest":
        cmd_selftest()
