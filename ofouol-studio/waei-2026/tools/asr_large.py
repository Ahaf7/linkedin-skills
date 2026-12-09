"""asr_large.py: second pronunciation judge, Whisper large-v3, on each final line of a film and each phrase cut from it.

    $PY tools/asr_large.py film-N        # writes timelines/film-N.asr-large.json (tools/deliver.py reports it)

Needs the faster-whisper large-v3 weights in ofouol-studio/.cache/hf (huggingface.co/Systran/faster-whisper-large-v3).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from vo import LINES, ROOT, STUDIO, read_mono, resample  # noqa: E402
import vo_gemini as G  # noqa: E402


def main(film):
    from faster_whisper import WhisperModel
    snap = STUDIO / ".cache" / "hf" / "hub" / "models--Systran--faster-whisper-large-v3" / "snapshots"
    M = WhisperModel(str(next(snap.iterdir())), device="cpu", compute_type="int8")

    def tr(x, sr):
        out, _ = M.transcribe(resample(x, sr, 16000), language="ar", beam_size=5, vad_filter=False,
                              condition_on_previous_text=False)
        return " ".join(o.text.strip() for o in out)

    tl = json.loads((ROOT / "timelines" / f"{film}.json").read_text())
    kind = tl["vo"].get("engine", {}).get("kind", "")
    orig = {}
    if kind == "human":       # the same line in the untouched recording, to tell the reading from the processing
        import vo_human as H
        src = H.REC / json.loads(H.MAP.read_text())["films"][film]["file"]
        x0 = H.decode(src)
        xe, _ = H.match_eq(x0)
        span, _, _ = H.align(G.script()["films"][film]["lines"], H.whisper_words(src, x0))
        for lid, k, a, b, *_ in H.phrase_cuts(G.script()["films"][film]["lines"], span, xe / (abs(xe).max() + 1e-9)):
            orig[lid] = [min(orig.get(lid, [a])[0], a), b]
    res = {}
    for s in tl["vo"]["segments"]:
        x, sr = read_mono(LINES / f"{s['cache']}_clean.wav")
        hyp = tr(x, sr)
        m = G.word_match(s["text"], hyp)
        print(f"LINE {s['line']}  {m:.2f}  {hyp}", flush=True)
        if s["line"] in orig:
            a, b = orig[s["line"]]
            oh = tr(x0[max(0, int((a - 0.1) * H.SR)): int((b + 0.1) * H.SR)], H.SR)
            res.setdefault("_original", {})[s["line"]] = {"hyp": oh, "match": G.word_match(s["text"], oh)}
            print(f"   original recording  {res['_original'][s['line']]['match']:.2f}  {oh}", flush=True)
        rows, t0 = [], s["at"]
        k = (s["end"] - s["at"]) / (len(x) / sr)
        for p in s["phrases"]:
            a, b = (p["at"] - t0) / k - 0.12, (p["end"] - t0) / k + 0.18
            h = tr(x[max(0, int(a * sr)): int(b * sr)], sr)
            rows.append({"text": p["text"], "hyp": h, "match": G.word_match(p["text"], h)})
            print(f"   ph {rows[-1]['match']:.2f}  {h}   [{p['text']}]", flush=True)
        res[s["line"]] = {"hyp": hyp, "match": m, "phrases": rows}
    original = res.pop("_original", {})
    doc = (f"Second pronunciation judge: faster-whisper large-v3 (int8, CPU) on each final clean line of {film} and on "
           f"each phrase cut from it ({'the trainee' + chr(39) + 's own recording' if kind == 'human' else 'synthetic narration'}). "
           "The build's own judge is Whisper medium (" + film + ".asr.json).")
    (ROOT / "timelines" / f"{film}.asr-large.json").write_text(
        json.dumps({"_doc": doc, "model": "Systran/faster-whisper-large-v3", "lines": res,
                    **({"original_recording": original} if original else {})}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
