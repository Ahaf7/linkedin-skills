"""Plumbing test for ofouol/separate.py without the real model: an identity ONNX
model must give back its input (STFT, chunking and inverse are exact up to the
band above 17.6 kHz that MDX ignores). Skips if onnx/onnxruntime are missing."""
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import onnx
    from onnx import TensorProto, helper
    import onnxruntime  # noqa: F401
except ImportError:
    print("separate: skipped (pip install onnx onnxruntime to run it)")
    sys.exit(0)

tmp = Path(tempfile.mkdtemp())
shape = ["batch", 4, 3072, 256]
g = helper.make_graph([helper.make_node("Identity", ["input"], ["output"])], "id",
                      [helper.make_tensor_value_info("input", TensorProto.FLOAT, shape)],
                      [helper.make_tensor_value_info("output", TensorProto.FLOAT, shape)])
m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 13)])
m.ir_version = 8
onnx.save(m, tmp / "identity.onnx")
os.environ["OFOUOL_MDX_MODEL"] = str(tmp / "identity.onnx")
os.environ["OFOUOL_CACHE"] = str(tmp / "cache")

from ofouol import separate as S  # noqa: E402
from ofouol.audio import read_audio  # noqa: E402

src = ROOT / "projects" / "_demo" / "media" / "episode.wav"
mix = S._read44(src, 0, 12)
v = S.demix(mix, S._session(S.model_path())) / S.COMPENSATE
snr = 10 * np.log10((mix ** 2).sum() / ((v - mix) ** 2).sum())
wav, off = S.vocals(src, 0.95, 4.3)
a, b = read_audio(wav, off, 4.3) / S.COMPENSATE, read_audio(src, 0.95, 4.3)
n = min(len(a), len(b))
snr2 = 10 * np.log10((b[:n] ** 2).sum() / ((a[:n] - b[:n]) ** 2).sum())
print(f"separate: reconstruction {snr:.1f} dB, cached clip alignment {snr2:.1f} dB")
assert snr > 50 and snr2 > 50, "separation plumbing is broken"
