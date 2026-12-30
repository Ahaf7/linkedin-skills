"""The permanent OFOUOL library: brand, formats, themes, fonts, filters, motions,
transitions, sound effects, templates and design modules. Everything here is
data in library/*.json, so a new look is a new JSON file, not new code."""
from __future__ import annotations

import importlib
from functools import lru_cache
from pathlib import Path

from .util import LIB, StudioError, read_json


class Library:
    def __init__(self, root: Path = LIB):
        self.root = root
        self.brand = read_json(root / "brand.json")
        self.defaults = read_json(root / "defaults.json")
        self.formats = read_json(root / "formats.json")
        self.fonts = read_json(root / "fonts.json")
        self.filters = read_json(root / "filters.json")
        self.motions = read_json(root / "motions.json")
        self.transitions = read_json(root / "transitions.json")
        self.sfx = read_json(root / "sfx" / "manifest.json")
        local = root / "sfx" / "manifest.local.json"      # licensed sounds of the current video, git-ignored
        if local.exists():
            self.sfx = {**self.sfx, **read_json(local)}
        self.themes = {p.stem: read_json(p) for p in sorted((root / "themes").glob("*.json"))}
        self.templates = {p.stem: read_json(p) for p in sorted((root / "templates").glob("*.json"))}

    # ---- lookups with helpful errors ----
    def _get(self, table: dict, kind: str, name: str):
        if name not in table:
            raise StudioError(f"unknown {kind} '{name}'. Available: {', '.join(sorted(table))}")
        return table[name]

    def theme(self, name):
        return self._get(self.themes, "theme", name)

    def template(self, name):
        return self._get(self.templates, "template", name)

    def format(self, name):
        return self._get(self.formats, "format", name)

    def font_path(self, key: str):
        spec = self._get(self.fonts, "font", key)
        return self.root / "fonts" / spec["file"], spec

    def grade(self, name):
        return self._get(self.filters, "filter/grade", name)

    def motion(self, name):
        return self._get(self.motions, "motion", name)

    def transition(self, name):
        return self._get(self.transitions, "transition", name)

    def sound(self, name):
        return self._get(self.sfx, "sound", name)

    def design_module(self, name):
        try:
            return importlib.import_module(f"ofouol.designs.{name}")
        except ModuleNotFoundError as e:
            avail = sorted(p.stem for p in (Path(__file__).parent / "designs").glob("*.py")
                           if not p.stem.startswith("_"))
            raise StudioError(f"unknown design module '{name}'. Available: {', '.join(avail)}") from e

    def summary(self) -> dict:
        """Compact listing for the CLI, the web UI and the phone brief builder."""
        return {
            "formats": {k: {"label": v.get("label", k), "w": v["w"], "h": v["h"], "layout": v["layout"]}
                        for k, v in self.formats.items()},
            "themes": {k: {"label": v.get("label", k), "mood": v.get("mood", ""), "color": v["text"]["color"],
                           "grade": v.get("grade"), "ar_scale": v["text"].get("ar_scale", 1.0)}
                       for k, v in self.themes.items()},
            "templates": {k: {"label": v.get("label", k), "about": v.get("about", "")} for k, v in self.templates.items()},
            "fonts": {k: {"script": v.get("script"), "label": v.get("label", k)} for k, v in self.fonts.items()},
            "grades": {k: v.get("label", k) for k, v in self.filters.items()},
            "motions": {k: v.get("label", k) for k, v in self.motions.items()},
            "transitions": {k: v.get("label", k) for k, v in self.transitions.items()},
            "sounds": {k: {"role": v.get("role"), "label": v.get("label", k)} for k, v in self.sfx.items()},
            "designs": sorted(p.stem for p in (Path(__file__).parent / "designs").glob("*.py")
                              if not p.stem.startswith("_")),
        }


@lru_cache(maxsize=1)
def get_library() -> Library:
    return Library()
