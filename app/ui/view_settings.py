"""Settings: display, speech output, speech input and diagnostics."""
from __future__ import annotations

import tkinter as tk

from ..config import APP_NAME, APP_TAGLINE, APP_VERSION, LANG_LABELS, LANGUAGES
from ..i18n import t
from . import theme
from .widgets import ConfirmDialog, TouchButton, TouchScroll

TEST_SENTENCES = {
    "en": "Hello, this is a test of the voice.",
    "hil": "Kamusta, testingan lang ini sang tingog.",
    "tl": "Kumusta, test lang ito ng tinig.",
}


class SettingsView(tk.Frame):
    name = "settings"

    def __init__(self, master, app):
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.th = app.th
        self.scroll = TouchScroll(self, bg=theme.BG)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=6)
        self.build()

    # ------------------------------------------------------------- lifecycle
    def on_show(self):
        self.build()

    def on_language_change(self):
        self.build()

    # ---------------------------------------------------------------- layout
    def build(self):
        self.scroll.clear()
        lang = self.app.ui_lang        # labels
        spoken = self.app.lang         # which language gets spoken
        settings = self.app.settings
        body = self.scroll.inner

        # ---------------- speaking language ----------------
        section = self._section(body, t("language", lang))
        row = self._row(section)
        for code in LANGUAGES:
            selected = code == spoken
            TouchButton(row, text=LANG_LABELS[code], font=self.th.body_b(),
                        bg=theme.ACCENT if selected else theme.SURFACE_ALT,
                        fg=theme.INVERSE if selected else theme.TEXT,
                        padx=16, pady=10,
                        command=lambda c=code: self.app.set_language(c)
                        ).pack(side="left", padx=(0, 6))

        # ---------------- display ----------------
        section = self._section(body, t("set_display", lang))
        self._choices(section, t("ui_language", lang), "ui_language",
                      [("en", t("ui_lang_en", lang)),
                       ("follow", t("ui_lang_follow", lang))],
                      on_change=self.app.refresh_all)
        self._toggle(section, t("set_fullscreen", lang), "fullscreen",
                     on_change=self.app.apply_window_mode)
        self._toggle(section, t("set_cursor", lang), "hide_cursor",
                     on_change=self.app.apply_window_mode)
        self._toggle(section, t("set_translations", lang), "show_translations")
        self._stepper(section, t("set_font", lang), "font_scale", 0.1, 0.8, 1.6,
                      fmt=lambda v: f"{v:.1f}x", on_change=self.app.apply_font_scale)

        # ---------------- speech output ----------------
        section = self._section(body, t("set_speech", lang))
        options = [("auto", t("auto", lang))]
        options += [(name, name) for name in self.app.tts.available_engines()]
        self._choices(section, t("set_engine", lang), "tts_engine", options)
        self._stepper(section, t("set_rate", lang), "tts_rate", 10, 80, 300,
                      fmt=lambda v: f"{int(v)} wpm")
        self._stepper(section, t("set_volume", lang), "tts_volume", 0.1, 0.1, 1.0,
                      fmt=lambda v: f"{int(round(v * 100))}%")
        row = self._row(section)
        TouchButton(row, text=t("test", lang), font=self.th.body_b(),
                    bg=theme.ACCENT, fg=theme.INVERSE, padx=22, pady=10,
                    command=self.test_voice).pack(side="left")
        TouchButton(row, text=t("stop", lang), font=self.th.body_b(),
                    bg=theme.SURFACE_ALT, fg=theme.DANGER, padx=22, pady=10,
                    command=self.app.stop_speaking).pack(side="left", padx=6)
        self._engine_table(section, self.app.tts.describe_engines())

        # ---------------- speech input ----------------
        section = self._section(body, t("set_recognition", lang))
        options = [("auto", t("auto", lang))]
        options += [(name, name) for name in self.app.stt.available_engines()]
        self._choices(section, t("set_engine", lang), "stt_engine", options)
        if "whisper" in self.app.stt.available_engines():
            self._choices(section, t("whisper_size", lang), "whisper_model",
                          [(n, n) for n in ("tiny", "base", "small", "medium")],
                          on_change=self.app.stt.reset_models)
        self._mic_picker(section, t("set_mic", lang))
        self._toggle(section, t("set_snap", lang), "snap_to_phrases")
        self._toggle(section, t("offline_only", lang), "offline_only",
                     on_change=self.app.refresh_all)
        self._stepper(section, "Listen timeout", "stt_timeout", 1.0, 3.0, 20.0,
                      fmt=lambda v: f"{int(v)} s")
        self._engine_table(section, self.app.stt.describe_engines())

        # ---------------- about ----------------
        section = self._section(body, t("about", lang))
        tk.Label(section,
                 text=f"{APP_NAME} {APP_VERSION} - {APP_TAGLINE}\n"
                      f"Languages: English, Hiligaynon, Tagalog\n"
                      f"Phrases saved: {len(self.app.store.phrases())}",
                 bg=theme.SURFACE, fg=theme.MUTED, font=self.th.small(),
                 justify="left", anchor="w").pack(fill="x", padx=12, pady=(2, 8))
        row = self._row(section)
        TouchButton(row, text=t("quit", lang), font=self.th.body_b(),
                    bg=theme.DANGER, fg=theme.INVERSE, padx=22, pady=10,
                    command=self.quit_app).pack(side="left")

    # --------------------------------------------------------------- helpers
    def _section(self, parent, title: str) -> tk.Frame:
        tk.Label(parent, text=title.upper(), bg=theme.BG, fg=theme.MUTED,
                 font=self.th.small(), anchor="w").pack(fill="x", pady=(10, 3))
        frame = tk.Frame(parent, bg=theme.SURFACE, highlightthickness=1,
                         highlightbackground=theme.BORDER)
        frame.pack(fill="x")
        return frame

    def _row(self, parent) -> tk.Frame:
        row = tk.Frame(parent, bg=theme.SURFACE, padx=10, pady=8)
        row.pack(fill="x")
        return row

    def _label(self, parent, text: str) -> tk.Label:
        label = tk.Label(parent, text=text, bg=theme.SURFACE, fg=theme.TEXT,
                         font=self.th.body(), anchor="w", justify="left",
                         wraplength=330)
        label.pack(side="left", fill="x", expand=True)
        return label

    def _toggle(self, parent, text: str, key: str, on_change=None):
        row = self._row(parent)
        self._label(row, text)
        value = bool(self.app.settings.get(key))
        btn = TouchButton(row, text="ON" if value else "OFF",
                          font=self.th.body_b(),
                          bg=theme.SUCCESS if value else theme.SURFACE_ALT,
                          fg=theme.INVERSE if value else theme.MUTED,
                          padx=20, pady=8)

        def flip():
            new = not bool(self.app.settings.get(key))
            self.app.settings.set(key, new)
            btn.configure(text="ON" if new else "OFF",
                          fg=theme.INVERSE if new else theme.MUTED)
            btn.set_bg(theme.SUCCESS if new else theme.SURFACE_ALT)
            if on_change:
                on_change()
            if key == "show_translations":
                self.app.refresh_views()

        btn.configure(command=flip)
        btn.pack(side="right")

    def _stepper(self, parent, text: str, key: str, step, low, high,
                 fmt=str, on_change=None):
        row = self._row(parent)
        self._label(row, text)
        value_label = tk.Label(row, text=fmt(self.app.settings.get(key)),
                               bg=theme.SURFACE, fg=theme.ACCENT_DARK,
                               font=self.th.body_b(), width=8)

        def bump(direction):
            current = float(self.app.settings.get(key))
            new = max(low, min(high, round(current + direction * step, 3)))
            if isinstance(self.app.settings.get(key), int) and float(step).is_integer():
                new = int(new)
            self.app.settings.set(key, new)
            value_label.configure(text=fmt(new))
            if on_change:
                on_change()

        TouchButton(row, text="+", font=self.th.h2(), bg=theme.SURFACE_ALT,
                    fg=theme.TEXT, padx=18, pady=4,
                    command=lambda: bump(1)).pack(side="right")
        value_label.pack(side="right", padx=6)
        TouchButton(row, text="-", font=self.th.h2(), bg=theme.SURFACE_ALT,
                    fg=theme.TEXT, padx=18, pady=4,
                    command=lambda: bump(-1)).pack(side="right")

    def _choices(self, parent, text: str, key: str, options, on_change=None):
        row = self._row(parent)
        self._label(row, text)
        holder = tk.Frame(row, bg=theme.SURFACE)
        holder.pack(side="right")
        current = self.app.settings.get(key)
        buttons = {}

        def choose(value):
            self.app.settings.set(key, value)
            if on_change:
                self.app.after_idle(on_change)
            for val, btn in buttons.items():
                selected = val == value
                btn.set_bg(theme.ACCENT if selected else theme.SURFACE_ALT)
                btn.configure(fg=theme.INVERSE if selected else theme.MUTED)

        for value, label in options:
            selected = value == current
            btn = TouchButton(holder, text=label, font=self.th.small(),
                              bg=theme.ACCENT if selected else theme.SURFACE_ALT,
                              fg=theme.INVERSE if selected else theme.MUTED,
                              padx=12, pady=8,
                              command=lambda v=value: choose(v))
            btn.pack(side="left", padx=(4, 0))
            buttons[value] = btn

    def _mic_picker(self, parent, text: str):
        row = self._row(parent)
        self._label(row, text)
        mics = self.app.stt.microphones()
        current = self.app.settings.get("mic_index")

        def name_for(index):
            if index is None:
                return t("auto", self.app.ui_lang)
            for i, mic_name in mics:
                if i == index:
                    return f"{i}: {mic_name[:22]}"
            return str(index)

        label = tk.Label(row, text=name_for(current), bg=theme.SURFACE,
                         fg=theme.ACCENT_DARK, font=self.th.small(),
                         width=26, anchor="e")

        def cycle():
            options = [None] + [i for i, _ in mics]
            value = self.app.settings.get("mic_index")
            try:
                position = options.index(value)
            except ValueError:
                position = 0
            new = options[(position + 1) % len(options)]
            self.app.settings.set("mic_index", new)
            label.configure(text=name_for(new))

        TouchButton(row, text="change", font=self.th.small(), bg=theme.SURFACE_ALT,
                    fg=theme.TEXT, padx=14, pady=8,
                    command=cycle).pack(side="right")
        label.pack(side="right", padx=6)

    def _engine_table(self, parent, rows):
        frame = tk.Frame(parent, bg=theme.SURFACE_ALT, padx=10, pady=6)
        frame.pack(fill="x")
        for name, ok, note in rows:
            line = tk.Frame(frame, bg=theme.SURFACE_ALT)
            line.pack(fill="x")
            tk.Label(line, text="OK " if ok else "-- ", bg=theme.SURFACE_ALT,
                     fg=theme.SUCCESS if ok else theme.MUTED,
                     font=self.th.small(), width=4, anchor="w").pack(side="left")
            tk.Label(line, text=f"{name}: {note}", bg=theme.SURFACE_ALT,
                     fg=theme.TEXT if ok else theme.MUTED, font=self.th.small(),
                     anchor="w", justify="left", wraplength=560).pack(
                side="left", fill="x", expand=True)

    # --------------------------------------------------------------- actions
    def test_voice(self):
        lang = self.app.lang
        self.app.speak(TEST_SENTENCES.get(lang, TEST_SENTENCES["en"]))

    def quit_app(self):
        lang = self.app.ui_lang
        if ConfirmDialog.ask(self.app, self.th, t("confirm_quit", lang),
                             t("yes", lang), t("no", lang), danger=True):
            self.app.shutdown()
