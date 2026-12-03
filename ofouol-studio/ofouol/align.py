"""Speech-to-text helpers (optional: needs `pip install faster-whisper` and a
network that reaches huggingface.co for the model, as the "Video editing"
environment does).

- transcribe(): word timestamps for a stretch of a source file, cached on disk,
  so the same episode is never transcribed twice.
- align_project(): fills each cue's 'at' (source times) by matching its Arabic
  text against the words, then the render never needs Whisper again."""
from __future__ import annotations

import difflib
import re
from pathlib import Path

from .project import load_raw, resolve, build_timeline
from .util import CACHE, StudioError, file_sig, log, read_json, stable_hash, write_json, parse_time

_NORM = [(re.compile("[آأإٱ]"), "ا"), (re.compile("ى"), "ي"),
         (re.compile("ة"), "ه"), (re.compile("[ً-ْـ]"), ""),
         (re.compile(r"[^\w\s]"), " ")]


def norm(s: str) -> str:
    s = s.lower()
    for rx, rep in _NORM:
        s = rx.sub(rep, s)
    return " ".join(s.split())


def transcribe(path, start=0.0, end=None, lang=None, model="small") -> list[dict]:
    key = stable_hash(file_sig(path), start, end, lang, model)
    cache = CACHE / "transcripts" / f"{key}.json"
    if cache.exists():
        return read_json(cache)
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise StudioError("faster-whisper is not installed: pip install faster-whisper "
                          "(and run in the environment that reaches huggingface.co)") from e
    from . import audio
    import numpy as np
    x = audio.read_audio(path, start, (end - start) if end else None).mean(1)
    # whisper wants 16 kHz mono
    idx = np.arange(0, len(x), audio.SR / 16000)
    x16 = np.interp(idx, np.arange(len(x)), x).astype(np.float32)
    log(f"transcribing {Path(path).name} {start:.1f}-{end or 0:.1f}s with whisper-{model} ...")
    wm = WhisperModel(model, device="cpu", compute_type="int8")
    segs, info = wm.transcribe(x16, language=lang, word_timestamps=True, vad_filter=False, beam_size=5)
    words = []
    for sg in segs:
        for w in sg.words or []:
            words.append({"w": w.word.strip(), "s": round(start + w.start, 3), "e": round(start + w.end, 3),
                          "p": round(w.probability, 3)})
    write_json(cache, words)
    return words


def match(cue_text: str, words: list[dict], pointer: int, window=60):
    toks = norm(cue_text).split()
    if not toks:
        return None
    best = (0.0, None)
    n = len(toks)
    for j in range(pointer, min(len(words), pointer + window)):
        for m in (n - 1, n, n + 1):
            if m <= 0 or j + m > len(words):
                continue
            cand = norm(" ".join(w["w"] for w in words[j:j + m]))
            r = difflib.SequenceMatcher(None, " ".join(toks), cand).ratio()
            if r > best[0]:
                best = (r, (j, j + m))
    return best if best[1] else None


def align_project(name, model="small", force=False, min_ratio=0.55) -> list[str]:
    raw, pdir = load_raw(name)
    cfg = resolve(raw, pdir)
    tl = build_timeline(cfg)
    notes = []
    if not tl.clips:
        raise StudioError("project has no voice clips to align against")
    voice_of, last = [], tl.clips[0].id
    for q in raw.get("cues", []):                 # same inheritance rule as the timeline
        last = q.get("voice", last)
        voice_of.append(last)
    for c in tl.clips:
        words = transcribe(c.src["path"], c.tin, c.tout, c.lang if c.lang != "auto" else None, model)
        ptr = 0
        for i, q in enumerate(raw.get("cues", [])):
            if voice_of[i] != c.id or (("at" in q or "t" in q) and not force):
                continue
            # match what is actually said: 'src_text' when the speech is in another language
            text = q.get("src_text") or (q.get("ar") if c.lang == "ar" else (q.get("en") or q.get("ar")))
            m = match(text or "", words, ptr)
            if not m or m[0] < min_ratio:
                notes.append(f"cue {i}: no confident match ({m[0] if m else 0:.2f}), left un-timed")
                continue
            a, b = m[1]
            q["at"] = [words[a]["s"], words[b - 1]["e"]]
            q["voice"] = c.id
            ptr = b
            notes.append(f"cue {i}: {words[a]['s']:.2f}-{words[b - 1]['e']:.2f} (match {m[0]:.2f})")
    write_json(pdir / "project.json", raw)
    return notes
