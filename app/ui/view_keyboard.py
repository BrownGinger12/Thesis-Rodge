"""Free typing with the on-screen keyboard, then speak or save the text."""
from __future__ import annotations

import tkinter as tk

from ..i18n import t
from . import theme
from .keyboard import OnScreenKeyboard
from .widgets import TouchButton


class KeyboardView(tk.Frame):
    name = "keyboard"

    def __init__(self, master, app):
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.th = app.th

        # --- text area ------------------------------------------------------
        box = tk.Frame(self, bg=theme.SURFACE, highlightthickness=1,
                       highlightbackground=theme.BORDER)
        box.pack(fill="x", padx=8, pady=(6, 4))
        self.text = tk.Text(box, height=2, wrap="word", bd=0,
                            font=self.th.font(16), fg=theme.TEXT,
                            bg=theme.SURFACE, insertbackground=theme.ACCENT,
                            insertwidth=3, padx=10, pady=8,
                            highlightthickness=0, takefocus=0)
        self.text.pack(fill="both", expand=True)
        self.placeholder = tk.Label(box, text="", bg=theme.SURFACE,
                                    fg=theme.MUTED, font=self.th.font(14, italic=True))
        self.placeholder.place(x=14, y=12)

        # --- action row -----------------------------------------------------
        row = tk.Frame(self, bg=theme.BG)
        row.pack(fill="x", padx=8, pady=(0, 4))
        for col, weight in enumerate((3, 1, 1, 2)):
            row.columnconfigure(col, weight=weight, uniform="")

        self.btn_speak = TouchButton(row, text="", font=self.th.h2(),
                                     bg=theme.ACCENT, fg=theme.INVERSE,
                                     pady=10, command=self.speak)
        self.btn_speak.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self.btn_stop = TouchButton(row, text="", font=self.th.body_b(),
                                    bg=theme.SURFACE, fg=theme.DANGER,
                                    pady=10, command=self.app.stop_speaking)
        self.btn_stop.grid(row=0, column=1, sticky="nsew", padx=4)

        self.btn_clear = TouchButton(row, text="", font=self.th.body_b(),
                                     bg=theme.SURFACE, fg=theme.MUTED,
                                     pady=10, command=self.clear)
        self.btn_clear.grid(row=0, column=2, sticky="nsew", padx=4)

        self.btn_save = TouchButton(row, text="", font=self.th.body_b(),
                                    bg=theme.SUCCESS, fg=theme.INVERSE,
                                    pady=10, command=self.save_phrase)
        self.btn_save.grid(row=0, column=3, sticky="nsew", padx=(4, 0))

        # --- keyboard -------------------------------------------------------
        self.keyboard = OnScreenKeyboard(self, self.th, self.text,
                                         on_change=self._update_placeholder)
        self.keyboard.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        self.text.bind("<KeyRelease>", lambda e: self._update_placeholder())
        self.refresh()

    # ------------------------------------------------------------- lifecycle
    def on_show(self):
        self.refresh()

    def on_language_change(self):
        self.refresh()

    def refresh(self):
        lang = self.app.ui_lang
        self.btn_speak.configure(text=t("speak", lang))
        self.btn_stop.configure(text=t("stop", lang))
        self.btn_clear.configure(text=t("clear", lang))
        self.btn_save.configure(text=t("save_as_phrase", lang))
        self.placeholder.configure(text=t("type_here", lang))
        self.keyboard.set_space_label(t("space", lang))
        self._update_placeholder()

    # ---------------------------------------------------------------- helpers
    def get_text(self) -> str:
        return self.text.get("1.0", "end").strip()

    def set_text(self, value: str):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", value or "")
        self._update_placeholder()

    def _update_placeholder(self):
        if self.get_text():
            self.placeholder.place_forget()
        else:
            self.placeholder.place(x=14, y=12)

    # ---------------------------------------------------------------- actions
    def speak(self):
        text = self.get_text()
        if not text:
            self.app.toast.show(t("empty_phrase", self.app.ui_lang), bg=theme.WARN)
            return
        self.app.speak(text)

    def clear(self):
        self.keyboard.clear()

    def save_phrase(self):
        text = self.get_text()
        if not text:
            self.app.toast.show(t("empty_phrase", self.app.ui_lang), bg=theme.WARN)
            return
        self.app.show_view("editor", phrase=None, back="keyboard",
                           category="custom", prefill={self.app.lang: text})
