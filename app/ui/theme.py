"""Colours, fonts and sizing for an 800x480 touchscreen."""
from __future__ import annotations

import tkinter.font as tkfont

BG = "#EDF1F7"
SURFACE = "#FFFFFF"
SURFACE_ALT = "#F6F8FC"
BORDER = "#CBD6E4"

RAIL = "#14314F"
RAIL_ACTIVE = "#2E6EB4"
RAIL_TEXT = "#E9EFF7"
RAIL_MUTED = "#9FB5CC"

TEXT = "#15233C"
MUTED = "#5C6E88"
INVERSE = "#FFFFFF"

ACCENT = "#1B6AC9"
ACCENT_DARK = "#124E96"
ACCENT_SOFT = "#D8E7F8"
SUCCESS = "#27753B"
SUCCESS_SOFT = "#DDF0E1"
WARN = "#B45F06"
DANGER = "#B3261E"
DANGER_SOFT = "#FADBD8"

# One colour per phrase category, in the order used by default_phrases.
CATEGORY_COLORS = {
    "quick":     "#1B6AC9",
    "needs":     "#9A4DBF",
    "greetings": "#0F8A7E",
    "feelings":  "#C2561C",
    "health":    "#B3261E",
    "food":      "#2F7A2F",
    "people":    "#2C5AA8",
    "places":    "#7A5A1F",
    "custom":    "#4A5A70",
}

PREFERRED_FAMILIES = (
    "DejaVu Sans",      # Raspberry Pi OS default, wide glyph coverage
    "Noto Sans",
    "Segoe UI",         # Windows development machines
    "Liberation Sans",
    "Helvetica",
    "Arial",
)


class Theme:
    """Font factory that respects the user text-size setting."""

    def __init__(self, scale: float = 1.0):
        self.scale = float(scale or 1.0)
        self.family = self._pick_family()

    @staticmethod
    def _pick_family() -> str:
        try:
            installed = {name.lower() for name in tkfont.families()}
        except Exception:
            return "TkDefaultFont"
        for family in PREFERRED_FAMILIES:
            if family.lower() in installed:
                return family
        return "TkDefaultFont"

    def font(self, size: int, bold: bool = False, italic: bool = False):
        styles = []
        if bold:
            styles.append("bold")
        if italic:
            styles.append("italic")
        points = max(7, int(round(size * self.scale)))
        return (self.family, points, " ".join(styles)) if styles else (self.family, points)

    # Convenience sizes used across the views.
    def h1(self):     return self.font(20, bold=True)
    def h2(self):     return self.font(16, bold=True)
    def body(self):   return self.font(13)
    def body_b(self): return self.font(13, bold=True)
    def small(self):  return self.font(10)
    def key(self):    return self.font(17, bold=True)
    def phrase(self): return self.font(14, bold=True)
    def hint(self):   return self.font(9, italic=True)
