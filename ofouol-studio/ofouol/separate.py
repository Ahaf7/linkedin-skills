"""Remove a music bed from speech (MDX-Net Kim_Vocal_2, the model the earlier videos used).

Some podcasts (Jocko, دوباميكافين) play music under the voice. The identity allows no
music, so the voice is separated first. Use it on a voice clip:

    {"id": "v1", "src": "media/ep.mp3", "in": "06:56", "out": "07:26", "separate": true}

or by hand:  studio separate media/ep.mp3 --from 06:56 --to 07:26

Only the clip's window (plus a margin) is processed, and the result is cached by
file, window, model and code, so it runs once. The report gives the level left in
the pauses between words (`residual_db`, relative to the speech): above about -35 dB
music can still be heard there.

Needs `pip install onnxruntime` and the model (fetched once from Hugging Face,
seanghay/uvr_models, about 64 MB; set OFOUOL_MDX_MODEL to use a local copy)."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import numpy as np

from .util import CACHE, StudioError, code_sig, file_sig, log, stable_hash, write_json

MODEL_NAME = "Kim_Vocal_2.onnx"
MODEL_URL = "https://huggingface.co/seanghay/uvr_models/resolve/main/Kim_Vocal_2.onnx"
SR = 44100                       # the model's rate
N_FFT, HOP, DIM_F, DIM_T = 7680, 1024, 3072, 256
COMPENSATE = 1.009               # UVR's level compensation for this model
CHUNK = HOP * (DIM_T - 1)        # samples per model call (~5.9 s)
TRIM = N_FFT // 2
WIN = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(N_FFT) / N_FFT)).astype(np.float32)   # periodic Hann


def model_path() -> Path:
    p = Path(os.environ.get("OFOUOL_MDX_MODEL") or CACHE / "models" / MODEL_NAME)
    if not p.exists():
        from .fetch import download
        log(f"  fetching the separation model ({MODEL_NAME}) ...")
        if not download(MODEL_URL, p):
            raise StudioError(f"no separation model: put {MODEL_NAME} at {p} or set OFOUOL_MDX_MODEL "
                              f"(this environment may block huggingface.co)")
    return p


def _session(path: Path):
    try:
        import onnxruntime as ort
    except ImportError as e:
        raise StudioError("vocal separation needs: pip install onnxruntime") from e
    so = ort.SessionOptions()
    so.intra_op_num_threads = max(1, (os.cpu_count() or 2))
    return ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])


# ------------------------------------------------------------------ STFT as torch.stft(center=True) does it
def _stft(x: np.ndarray) -> np.ndarray:
    """x: [2, CHUNK] -> [1, 4, DIM_F, DIM_T] (L re, L im, R re, R im)."""
    xp = np.pad(x, ((0, 0), (TRIM, TRIM)), mode="reflect")
    idx = np.arange(DIM_T)[:, None] * HOP + np.arange(N_FFT)[None, :]
    spec = np.fft.rfft(xp[:, idx] * WIN, axis=-1)                  # [2, T, F]
    spec = spec.transpose(0, 2, 1)[:, :DIM_F]                       # [2, DIM_F, T]
    out = np.stack([spec.real, spec.imag], 1).reshape(1, 4, DIM_F, DIM_T)
    return out.astype(np.float32)


def _istft(s: np.ndarray) -> np.ndarray:
    """[1, 4, DIM_F, DIM_T] -> [2, CHUNK]."""
    s = s.reshape(2, 2, DIM_F, DIM_T)
    spec = np.zeros((2, N_FFT // 2 + 1, DIM_T), np.complex64)
    spec[:, :DIM_F] = s[:, 0] + 1j * s[:, 1]
    frames = np.fft.irfft(spec.transpose(0, 2, 1), n=N_FFT, axis=-1) * WIN   # [2, T, N_FFT]
    n = N_FFT + HOP * (DIM_T - 1)
    y = np.zeros((2, n), np.float64)
    norm = np.zeros(n, np.float64)
    for t in range(DIM_T):
        y[:, t * HOP:t * HOP + N_FFT] += frames[:, t]
        norm[t * HOP:t * HOP + N_FFT] += WIN ** 2
    y /= np.maximum(norm, 1e-8)
    return y[:, TRIM:TRIM + CHUNK].astype(np.float32)


def demix(mix: np.ndarray, sess, denoise=True) -> np.ndarray:
    """mix: [2, n] at 44.1 kHz -> vocals [2, n]."""
    n = mix.shape[1]
    gen = CHUNK - 2 * TRIM
    pad = gen - n % gen
    mp = np.concatenate([np.zeros((2, TRIM), np.float32), mix, np.zeros((2, pad + TRIM), np.float32)], 1)
    name = sess.get_inputs()[0].name
    out = []
    for i in range(0, n + pad, gen):
        spec = _stft(mp[:, i:i + CHUNK])
        pred = sess.run(None, {name: spec})[0]
        if denoise:                                   # UVR's trick: average f(x) and -f(-x)
            pred = 0.5 * pred - 0.5 * sess.run(None, {name: -spec})[0]
        out.append(_istft(pred)[:, TRIM:CHUNK - TRIM])
    return np.concatenate(out, 1)[:, :n] * COMPENSATE


# ------------------------------------------------------------------ cached entry point
def _read44(path, start, dur) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(0.0, start):.4f}", "-t", f"{dur:.4f}", "-i", str(path),
           "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise StudioError(f"cannot read audio {path}: {r.stderr.decode(errors='replace')[-300:]}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T.copy()


def residual_db(v: np.ndarray, win=0.05) -> float:
    """Level of the quietest stretches (pauses) relative to the speech, in dB."""
    m = v.mean(0)
    k = int(SR * win)
    r = np.sqrt(np.mean(m[: len(m) // k * k].reshape(-1, k) ** 2, 1) + 1e-12)
    if len(r) < 10:
        return -120.0
    q = np.sort(r)
    return float(20 * np.log10(q[: max(1, len(q) // 10)].mean() / (q[len(q) // 2:].mean() + 1e-12)))


def vocals(path, start: float, dur: float, margin: float = 1.0) -> tuple[Path, float]:
    """Separated voice for [start, start+dur] of `path`. Returns (wav, offset of `start` inside it)."""
    s0 = max(0.0, start - margin)
    d = dur + (start - s0) + margin
    mp = model_path()
    key = stable_hash(file_sig(path), round(s0, 3), round(d, 3), file_sig(mp), code_sig("separate.py"))
    out = CACHE / "separated" / f"{Path(path).stem}_{key}.wav"
    if not out.exists():
        log(f"  separating voice from music: {Path(path).name} {s0:.1f}-{s0 + d:.1f}s ...")
        mix = _read44(path, s0, d)
        v = demix(mix, _session(mp))
        out.parent.mkdir(parents=True, exist_ok=True)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                              "-c:a", "pcm_s24le", str(out)], stdin=subprocess.PIPE)
        p.communicate(np.ascontiguousarray(v.T, np.float32).tobytes())
        rep = {"source": str(path), "from": s0, "dur": d, "residual_db": round(residual_db(v), 1)}
        write_json(out.with_suffix(".json"), rep)
        log(f"  residual in the pauses: {rep['residual_db']} dB (music still audible above about -35 dB)")
    return out, start - s0
