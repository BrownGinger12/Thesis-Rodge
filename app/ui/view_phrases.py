"""Phrase board: tap a tile to speak it."""
from __future__ import annotations

import tkinter as tk

from ..config import LANGUAGES
from ..i18n import t
from . import theme
from .widgets import ConfirmDialog, TapTile, TouchButton, TouchScroll, TouchScrollX

COLUMNS = 3


class PhrasesView(tk.Frame):
    name = "phrases"

    def __init__(self, master, app):
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.th = app.th
        self.category = "quick"
        self.edit_mode = False

        # --- category strip -------------------------------------------------
        strip_wrap = tk.Frame(self, bg=theme.BG)
        strip_wrap.pack(fill="x", padx=8, pady=(6, 0))
        self.strip = TouchScrollX(strip_wrap, bg=theme.BG, height=46, arrows=True)
        self.strip.pack(side="left", fill="both", expand=True)
        self.cat_buttons: dict[str, TouchButton] = {}

        # --- toolbar --------------------------------------------------------
        bar = tk.Frame(self, bg=theme.BG)
        bar.pack(fill="x", padx=8, pady=(4, 2))
        self.hint = tk.Label(bar, text="", bg=theme.BG, fg=theme.MUTED,
                            font=self.th.small(), anchor="w")
        self.hint.pack(side="left", fill="x", expand=True)
        self.btn_edit = TouchButton(bar, text="", font=self.th.small(),
                                    bg=theme.SURFACE, fg=theme.MUTED,
                                    padx=14, pady=6, command=self.toggle_edit)
        self.btn_edit.pack(side="right", padx=(6, 0))
        self.btn_add = TouchButton(bar, text="", font=self.th.small(),
                                   bg=theme.SUCCESS, fg=theme.INVERSE,
                                   padx=14, pady=6, command=self.add_phrase)
        self.btn_add.pack(side="right")

        # --- grid -----------------------------------------------------------
        self.scroll = TouchScroll(self, bg=theme.BG)
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        self.refresh()

    # ------------------------------------------------------------- lifecycle
    def on_show(self):
        self.refresh()

    def on_language_change(self):
        self.refresh()

    # --------------------------------------------------------------- content
    def refresh(self):
        lang = self.app.ui_lang
        self.btn_edit.configure(text=t("edit", lang))
        self.btn_add.configure(text="+ " + t("add_phrase", lang))
        self.btn_edit.set_bg(theme.WARN if self.edit_mode else theme.SURFACE)
        self.btn_edit.configure(fg=theme.INVERSE if self.edit_mode else theme.MUTED)
        self.hint.configure(text=t("edit_mode_on", lang) if self.edit_mode else "")
        self._build_categories()
        self._build_grid()

    def _build_categories(self):
        self.strip.clear()
        self.cat_buttons.clear()
        lang = self.app.ui_lang
        for cat in self.app.store.categories:
            cat_id = cat["id"]
            selected = cat_id == self.category
            color = theme.CATEGORY_COLORS.get(cat_id, theme.ACCENT)
            btn = TouchButton(
                self.strip.inner,
                text=cat.get(lang) or cat.get("en") or cat_id,
                font=self.th.body_b(),
                bg=color if selected else theme.SURFACE,
                fg=theme.INVERSE if selected else color,
                padx=16, pady=8,
                command=lambda c=cat_id: self.select_category(c),
            )
            btn.pack(side="left", padx=(0, 6))
            self.cat_buttons[cat_id] = btn

    def select_category(self, cat_id: str):
        self.category = cat_id
        self._build_categories()
        self._build_grid()
        self.scroll.scroll_to_top()

    def _build_grid(self):
        self.scroll.clear()
        lang = self.app.lang           # the phrases themselves stay in the
        ui = self.app.ui_lang          # spoken language; only chrome is UI
        phrases = self.app.store.phrases(self.category)
        container = self.scroll.inner
        for col in range(COLUMNS):
            container.columnconfigure(col, weight=1, uniform="tiles")

        if not phrases:
            tk.Label(container, text=t("no_phrases", ui), bg=theme.BG,
                     fg=theme.MUTED, font=self.th.body(), pady=40).grid(
                row=0, column=0, columnspan=COLUMNS, sticky="ew")
            return

        color = theme.CATEGORY_COLORS.get(self.category, theme.ACCENT)
        show_others = self.app.settings.get("show_translations", True)
        for index, phrase in enumerate(phrases):
            row, col = divmod(index, COLUMNS)
            # Rows grow to fit the longest phrase in them, never clipping text,
            # while a minimum keeps every tile a comfortable finger target.
            container.rowconfigure(row, minsize=96)
            tile = self._make_tile(container, phrase, lang, color, show_others)
            tile.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)

    def _make_tile(self, parent, phrase, lang, color, show_others):
        primary = self.app.store.text(phrase, lang)
        tile = TapTile(parent, bg=theme.SURFACE, scroller=self.scroll,
                       command=lambda p=phrase: self.activate(p))
        accent = tk.Frame(tile, bg=theme.WARN if self.edit_mode else color, height=4)
        accent.pack(fill="x")
        body = tk.Frame(tile, bg=theme.SURFACE, padx=8, pady=8)
        body.pack(fill="both", expand=True)

        tk.Label(body, text=primary, bg=theme.SURFACE, fg=theme.TEXT,
                 font=self.th.phrase(), wraplength=180, justify="center").pack()

        if show_others:
            others = [self.app.store.text(phrase, other) for other in LANGUAGES
                      if other != lang]
            others = [o for o in others if o and o != primary]
            if others:
                tk.Label(body, text=" / ".join(others[:2]), bg=theme.SURFACE,
                         fg=theme.MUTED, font=self.th.hint(), wraplength=180,
                         justify="center").pack(pady=(3, 0))

        footer = tk.Frame(body, bg=theme.SURFACE)
        footer.pack()
        if self.app.tts.has_clip(primary, lang):
            tk.Label(footer, text="recorded voice", bg=theme.SURFACE,
                     fg=theme.SUCCESS, font=self.th.hint()).pack(side="left")
        if phrase.get("custom"):
            tk.Label(footer, text="  mine", bg=theme.SURFACE, fg=theme.ACCENT,
                     font=self.th.hint()).pack(side="left")

        tile.bind_recursive(tile)
        return tile

    # ---------------------------------------------------------------- action
    def activate(self, phrase):
        if self.edit_mode:
            self.app.show_view("editor", phrase=phrase, back="phrases")
            return
        text = self.app.store.text(phrase, self.app.lang)
        self.app.speak(text)

    def toggle_edit(self):
        self.edit_mode = not self.edit_mode
        self.refresh()

    def add_phrase(self):
        self.app.show_view("editor", phrase=None, back="phrases",
                           category=self.category)

    def delete_phrase(self, phrase):
        lang = self.app.ui_lang
        if ConfirmDialog.ask(self.app, self.th, t("confirm_delete", lang),
                             t("delete", lang), t("cancel", lang), danger=True):
            self.app.store.delete(phrase["id"])
            self.refresh()
