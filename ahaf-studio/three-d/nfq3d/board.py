"""Small textures drawn with numpy inside Blender's Python (no Pillow there)."""
import numpy as np


def board_image(bpy, w=1024, h=384):
    """A Soviet field-officer shoulder board: khaki galloon weave, edge piping, two stripes along it."""
    yy, xx = np.mgrid[0:h, 0:w]
    v = yy / h
    weave = .82 + .18 * np.sin((xx + yy) * .55) * np.sin((xx - yy) * .55)
    c = np.array([.20, .21, .10])[None, None] * weave[..., None]
    for s in (.30, .70):
        k = abs(v - s) < .032
        c[k] = np.array([.23, .025, .03]) * weave[k][:, None]
    k = (v < .045) | (v > .955) | (xx > w * .985)
    c[k] = (.26, .03, .035)
    im = bpy.data.images.new("board", w, h, float_buffer=True)
    im.pixels.foreach_set(np.dstack([c, np.ones((h, w))]).astype(np.float32).ravel())
    im.pack()
    return im
