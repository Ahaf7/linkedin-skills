"""candle_desk for three-d/bake.py: same objects and lights, finer wood; Three.js draws the flame."""
from scenes import candle_desk

BAKE = {"objects": ["cover_low", "pages", "cover_top", "spine", "holder", "candle", "wick"], "hide": ["flame"],
        "groups": {"candle": ["candle_light"], "moon": ["moon"]}, "emitter_group": "candle"}


def build(sc, ctx):
    import bpy
    candle_desk.build(sc, ctx)
    nodes = bpy.data.materials["wood"].node_tree.nodes
    next(n for n in nodes if n.type == "MAPPING").inputs["Scale"].default_value = (0.8, 15, 1)
    nz = next(n for n in nodes if n.type == "TEX_NOISE")
    nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 10, 0.62
    leaf = bpy.data.materials["page"].node_tree.nodes
    next(n for n in leaf if n.type == "MAPPING").inputs["Scale"].default_value = (0.4, 0.4, 22)
