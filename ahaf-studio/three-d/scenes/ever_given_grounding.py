"""EP.001 test shot (3D directive §12.3): 23 March 2021, a dust storm, Ever Given swings across the canal and blocks it.

Beats follow the approved narration cues of s04 (frames come from the voice timeline):
  c0 «مارس 2021…»            top-down aerial, the ship sails north on the canal axis (as in the 2D version)
  c1 «وسط عاصفة ترابية،»     the haze thickens; wind pushes the bow toward the east bank
  c2 «جنحت … فسدّتها.»        bow into the east bank, stern against the west bank; the camera cranes down and tilts
                              north so the ship reads as a wall across the canal
Documented: about 400 x 59 m, dark green hull, mixed containers, northbound, bow in the east bank and stern at the west
(AP). Compressed in time (the real swing took minutes) and approximate in angle; no satellite image was reachable.
"""
import math

from nfq3d import core, materials as M
from nfq3d.assets import canal, ship


HAZE = (0.50, 0.33, 0.17)  # suspended dust, lit


def build(sc, ctx):
    N, c = ctx["frames"], ctx["cues"]  # cues: [(start_frame, end_frame), ...]
    c1s, c2s, c2e = c[1][0], c[2][0], c[2][1]
    sc.view_settings.exposure = -0.1  # founder 2026-12-18: one step deeper, to sit with the 2D world
    core.sun_and_sky(sc, azimuth=100, elevation=20, strength=3.8, color=(1.0, 0.76, 0.50), angle=3.5, aerosol=6.0,
                     sky_strength=0.32, haze=(HAZE, 0.75))  # 07:40 local: low sun from the ESE through dust
    M.haze_group(color=HAZE, strength=0.75, density=0.0006)
    canal.build(sc, width=200.0)
    root = ship.build(sc, "evergiven")
    wakes = ship.wake(sc, root)

    def ship_at(f):
        yaw = core.track([(c1s, 0.0), (c2s, -9.0), (c2e - 10, -32.0)], f)
        y = core.track([(0, -40.0), (c2s, -2.0), (c2e - 10, 8.0)], f, fn=lambda t: 1 - (1 - t) ** 2)
        x = core.track([(c1s, 0.0), (c2e - 10, 4.0)], f)
        return {"location": (x, y, 0.0), "rotation_euler": (0.0, 0.0, math.radians(yaw))}

    core.key_every_frame(root, N, ship_at)
    for w in wakes:
        core.key_every_frame(w, N, lambda f: {"color": (1, 1, 1, core.track([(c1s, 1.0), (c2s + 10, 0.3), (c2e - 10, 0.0)], f))})
    cam = core.camera(sc, lens=26.0)
    # orbit around the ship: high from the south-west behind it, then down and round to look north along the canal,
    # where the grounded ship reads as a wall across the water (target, azimuth, elevation, distance)
    path = [
        (0, (0.0, 0.0, 0.0, 212.0, 42.0, 820.0)),
        (c1s, (0.0, 20.0, 0.0, 206.0, 40.0, 730.0)),
        (c2s, (2.0, 30.0, 0.0, 194.0, 35.0, 620.0)),
        (c2e, (4.0, 14.0, 6.0, 182.0, 30.0, 590.0)),
        (N - 1, (4.0, 14.0, 6.0, 180.0, 29.0, 570.0)),
    ]

    def cam_at(f):
        v = core.track(path, f)
        return core.orbit(v[:3], v[3], v[4], v[5])

    core.key_every_frame(cam, N, cam_at)
    for f, d in ((0, 0.0005), (c1s, 0.0006), (c2s, 0.0009), (N - 1, 0.0008)):
        M.set_haze(density=d, frame=f)
