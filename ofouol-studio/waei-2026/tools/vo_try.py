"""A/B a voice line before it goes into the script: synthesise each variant N times and score it by ASR.

    python3 tools/vo_try.py 1.05 "النَّزاهَةُ… ⏸ أَلّا تَنْكَسِر." "النَّزاهَةُ أَلّا **تَنْكَسِر**." [--takes 2]

Prints the engine text (after pausal form and espeak normalisation), the ASR text and the word match
for every take. Nothing is cached or written: it only helps choose the wording and pause marks.
"""
import os
import sys
import difflib
import re
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vo  # noqa: E402

os.environ.setdefault("HF_HOME", str(vo.STUDIO / ".cache" / "hf"))
os.environ["HF_HUB_DISABLE_XET"] = "1"


def render(text, speed, say=None):
    pieces = []
    for eng, disp, pause, stressed in vo.phrases(text, say):
        x, sr = vo.synth(eng, speed + (0.07 if stressed else 0.0))
        pieces.append(vo.resample(vo.trim(x, sr), sr, 16000))
        if pause:
            pieces.append(np.zeros(int(pause * 16000), np.float32))
    pieces.append(np.zeros(4000, np.float32))
    return np.concatenate([np.zeros(800, np.float32)] + pieces)


def score(ref, hyp):
    norm = lambda z: re.sub("[أإآ]", "ا", re.sub("[^ء-ي ]", "", vo._TASHKEEL_DROP.sub("", z).replace("ّ", "").replace("ً", ""))).replace("ة", "ه").replace("ى", "ي").split()
    return difflib.SequenceMatcher(None, norm(ref), norm(hyp)).ratio()


if __name__ == "__main__":
    args = sys.argv[1:]
    takes = 1
    if "--takes" in args:
        i = args.index("--takes")
        takes = int(args[i + 1])
        del args[i:i + 2]
    speed, variants = float(args[0]), args[1:]
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("ASR_MODEL", "medium"), device="cpu", compute_type="int8")
    for v in variants:
        print("•", " | ".join(p[0] for p in vo.phrases(v)))
        for k in range(takes):
            x = render(v, speed)
            out, _ = m.transcribe(x, language="ar", beam_size=5)
            hyp = " ".join(o.text.strip() for o in out)
            print(f"   {score(vo.display_text(v), hyp):.2f}  {hyp}")
