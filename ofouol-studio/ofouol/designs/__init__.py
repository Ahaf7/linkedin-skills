"""Design modules: small per-video looks added on top of the engine.

A module is a .py file here with two functions:

    def setup(ctx) -> state        # ctx: W, H, fps, cfg, params, shot, frames_total
    def frame(img, f, state) -> img  # img: H x W x 3 uint8 numpy array, f: global frame index

Use it from project.json:
    "design": [{"module": "letterbox", "z": "under", "params": {"ratio": 2.39}}]
z = "under" draws before the captions (they stay readable on top),
z = "over"  draws after them. A new video look = a new module of a few dozen
lines; the rest of the pipeline (cache, sound, captions, QC) stays the same.
"""
