"""On-screen touch keyboard.

Built for a 7 inch 800x480 panel, so there is no reliance on a physical
keyboard, hovering or right-clicking.  Includes the characters Filipino and
Hiligaynon writing actually needs: the digraph "ng", the hyphen used in
glottal stops (gab-i, kan-on) and the accented vowels plus enye.
"""
from __future__ import annotations

import time
import tkinter as tk

from . import theme
from .widgets import TouchButton

SHIFT = "@shift"
BACK = "@back"
SPACE = "@space"
SYMBOLS = "@symbols"
LETTERS = "@letters"
CLEAR = "@clear"

# Each row is a list of (key, span); spans add up to 20 columns.
LETTER_ROWS = [
    [(c, 2) for c in "qwertyuiop"],
    [(c, 2) for c in "asdfghjkl"] + [("ñ", 2)],
    [(SHIFT, 3)] + [(c, 2) for c in "zxcvbnm"] + [(BACK, 3)],
    [(SYMBOLS, 3), ("ng", 2), (SPACE, 9), (",", 2), (".", 2), ("?", 2)],
]

SYMBOL_ROWS = [
    [(c, 2) for c in "1234567890"],
    [(c, 2) for c in ["!", "?", ".", ",", "-", "'", '"', ":", ";", "/"]],
    [(c, 2) for c in ["(", ")", "@", "#", "$", "%", "&", "+", "=", "*"]],
    [(LETTERS, 3)] + [(c, 2) for c in ["á", "é", "í", "ó", "ú"]]
    + [(SPACE, 4), (BACK, 3)],
]

LABELS = {
    SHIFT: "⇧",
    BACK: "⌫",
    SYMBOLS: "?123",
    LETTERS: "ABC",
    CLEAR: "clear",
}


class OnScreenKeyboard(tk.Frame):
    """Taps are written into `target`, a tk.Text widget."""

    def __init__(self, master, th, target: tk.Text, on_change=None,
                 space_label="space", bg=theme.BG, key_height=1):
        super().__init__(master, bg=bg)
        self.th = th
        self.target = target
        self.on_change = on_change
        self.space_label = space_label
        self.key_height = key_height
        self.layout = "letters"
        self.shift = False
        self.caps_lock = False
        self._last_shift_tap = 0.0
        self._buttons: list[tuple[TouchButton, str]] = []
        self._rows_frame = tk.Frame(self, bg=bg)
        self._rows_frame.pack(fill="both", expand=True)
        self._build()

    # ------------------------------------------------------------- building
    def _build(self):
        for child in self._rows_frame.winfo_children():
            child.destroy()
        self._buttons.clear()
        rows = LETTER_ROWS if self.layout == "letters" else SYMBOL_ROWS
        for r, row in enumerate(rows):
            frame = tk.Frame(self._rows_frame, bg=self["bg"])
            frame.pack(fill="both", expand=True, pady=2)
            for col in range(20):
                frame.columnconfigure(col, weight=1, uniform="keys")
            frame.rowconfigure(0, weight=1)
            column = 0
            for key, span in row:
                btn = self._make_key(frame, key)
                btn.grid(row=0, column=column, columnspan=span,
                         sticky="nsew", padx=2)
                self._buttons.append((btn, key))
                column += span
        self._refresh_labels()

    def _make_key(self, parent, key: str) -> TouchButton:
        bg, fg = theme.SURFACE, theme.TEXT
        font = self.th.key()
        if key in (SHIFT, BACK, SYMBOLS, LETTERS):
            bg, fg = "#DCE4EF", theme.TEXT
            font = self.th.body_b()
        elif key == SPACE:
            bg = theme.SURFACE
        return TouchButton(
            parent,
            text=self._label_for(key),
            font=font,
            bg=bg,
            fg=fg,
            padx=2,
            pady=2,
            command=lambda k=key: self._press(k),
        )

    def _label_for(self, key: str) -> str:
        if key == SPACE:
            return self.space_label
        if key == SHIFT:
            return "⇪" if self.caps_lock else LABELS[SHIFT]
        if key in LABELS:
            return LABELS[key]
        if len(key) <= 2 and (self.shift or self.caps_lock):
            return key.upper()
        return key

    def _refresh_labels(self):
        for btn, key in self._buttons:
            btn.configure(text=self._label_for(key))
            if key == SHIFT:
                if self.caps_lock:
                    btn.set_bg(theme.ACCENT)
                    btn.configure(fg=theme.INVERSE)
                elif self.shift:
                    btn.set_bg(theme.ACCENT_SOFT)
                    btn.configure(fg=theme.ACCENT_DARK)
                else:
                    btn.set_bg("#DCE4EF")
                    btn.configure(fg=theme.TEXT)

    # ------------------------------------------------------------- pressing
    def _press(self, key: str):
        if key == SHIFT:
            now = time.time()
            if now - self._last_shift_tap < 0.5:
                self.caps_lock = not self.caps_lock
                self.shift = False
            else:
                if self.caps_lock:
                    self.caps_lock = False
                    self.shift = False
                else:
                    self.shift = not self.shift
            self._last_shift_tap = now
            self._refresh_labels()
            return
        if key == SYMBOLS:
            self.layout = "symbols"
            self._build()
            return
        if key == LETTERS:
            self.layout = "letters"
            self._build()
            return
        if key == BACK:
            self.backspace()
            return
        if key == CLEAR:
            self.clear()
            return
        text = " " if key == SPACE else key
        if key != SPACE and (self.shift or self.caps_lock):
            text = text.upper()
        self.insert(text)
        if self.shift and not self.caps_lock:
            self.shift = False
            self._refresh_labels()

    # -------------------------------------------------------- text handling
    def insert(self, text: str):
        if self.target is None:
            return
        try:
            self.target.insert("insert", text)
            self.target.see("insert")
        except tk.TclError:
            return
        self._changed()

    def backspace(self):
        if self.target is None:
            return
        try:
            if self.target.tag_ranges("sel"):
                self.target.delete("sel.first", "sel.last")
            else:
                self.target.delete("insert-1c", "insert")
            self.target.see("insert")
        except tk.TclError:
            return
        self._changed()

    def clear(self):
        if self.target is None:
            return
        self.target.delete("1.0", "end")
        self._changed()

    def set_target(self, target: tk.Text):
        self.target = target

    def set_space_label(self, label: str):
        self.space_label = label
        self._refresh_labels()

    def _changed(self):
        if self.on_change:
            try:
                self.on_change()
            except Exception:
                pass
