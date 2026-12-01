"""Add or edit a phrase in all three languages, using the on-screen keyboard."""
from __future__ import annotations

import tkinter as tk

from ..config import LANG_LABELS, LANGUAGES
from ..i18n import t
from . import theme
from .keyboard import OnScreenKeyboard
from .widgets import ConfirmDialog, TouchButton, TouchScrollX


class EditorView(tk.Frame):
    name = "editor"

    def __init__(self, master, app):
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.th = app.th
        self.phrase = None
        self.back = "phrases"
        self.category = "custom"
        self.active_lang = app.lang
        self.values = {lang: "" for lang in LANGUAGES}

        # --- language tabs --------------------------------------------------
        tabs = tk.Frame(self, bg=theme.BG)
        tabs.pack(fill="x", padx=8, pady=(6, 2))
        self.tab_buttons = {}
        for lang in LANGUAGES:
            btn = TouchButton(tabs, text=LANG_LABELS[lang], font=self.th.body_b(),
                              bg=theme.SURFACE, fg=theme.MUTED, padx=14, pady=7,
                              command=lambda l=lang: self.switch_lang(l))
            btn.pack(side="left", padx=(0, 6))
            self.tab_buttons[lang] = btn
        self.btn_speak = TouchButton(tabs, text="", font=self.th.small(),
                                     bg=theme.SURFACE, fg=theme.ACCENT,
                                     padx=12, pady=7, command=self.preview)
        self.btn_speak.pack(side="right")

        # --- text field -----------------------------------------------------
        box = tk.Frame(self, bg=theme.SURFACE, highlightthickness=1,
                       highlightbackground=theme.BORDER)
        box.pack(fill="x", padx=8, pady=(2, 4))
        self.text = tk.Text(box, height=2, wrap="word", bd=0,
                            font=self.th.font(15), bg=theme.SURFACE, fg=theme.TEXT,
                            insertbackground=theme.ACCENT, insertwidth=3,
                            padx=10, pady=6, highlightthickness=0, takefocus=0)
        self.text.pack(fill="both", expand=True)

        # --- category strip -------------------------------------------------
        cat_row = tk.Frame(self, bg=theme.BG)
        cat_row.pack(fill="x", padx=8)
        tk.Label(cat_row, text="", bg=theme.BG, fg=theme.MUTED,
                 font=self.th.small()).pack(side="left")
        self.cat_label = cat_row.winfo_children()[0]
        self.cat_strip = TouchScrollX(cat_row, bg=theme.BG, height=34, arrows=True)
        self.cat_strip.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.cat_buttons = {}

        # --- actions --------------------------------------------------------
        actions = tk.Frame(self, bg=theme.BG)
        actions.pack(fill="x", padx=8, pady=4)
        for col, weight in enumerate((2, 2, 2, 1)):
            actions.columnconfigure(col, weight=weight)
        self.btn_save = TouchButton(actions, text="", font=self.th.body_b(),
                                    bg=theme.SUCCESS, fg=theme.INVERSE, pady=9,
                                    command=self.save)
        self.btn_save.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.btn_cancel = TouchButton(actions, text="", font=self.th.body_b(),
                                      bg=theme.SURFACE, fg=theme.MUTED, pady=9,
                                      command=self.cancel)
        self.btn_cancel.grid(row=0, column=1, sticky="nsew", padx=4)
        self.btn_delete = TouchButton(actions, text="", font=self.th.body_b(),
                                      bg=theme.DANGER_SOFT, fg=theme.DANGER, pady=9,
                                      command=self.delete)
        self.btn_delete.grid(row=0, column=2, sticky="nsew", padx=4)
        self.btn_clear = TouchButton(actions, text="", font=self.th.body_b(),
                                     bg=theme.SURFACE, fg=theme.MUTED, pady=9,
                                     command=lambda: self.keyboard.clear())
        self.btn_clear.grid(row=0, column=3, sticky="nsew", padx=(4, 0))

        # --- keyboard -------------------------------------------------------
        self.keyboard = OnScreenKeyboard(self, self.th, self.text,
                                         on_change=self._stash)
        self.keyboard.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.text.bind("<KeyRelease>", lambda e: self._stash())

    # ------------------------------------------------------------- lifecycle
    def on_show(self, phrase=None, back="phrases", category=None, prefill=None):
        self.phrase = phrase
        self.back = back
        self.values = {lang: "" for lang in LANGUAGES}
        if phrase:
            self.category = phrase.get("cat", "custom")
            for lang in LANGUAGES:
                self.values[lang] = (phrase.get(lang) or "")
        else:
            self.category = category or "custom"
            for lang, value in (prefill or {}).items():
                if lang in self.values:
                    self.values[lang] = value
        self.active_lang = self.app.lang
        self._build_categories()
        self.refresh()
        self._load_field()

    def on_language_change(self):
        self.refresh()

    def refresh(self):
        lang = self.app.ui_lang
        self.btn_save.configure(text=t("save", lang))
        self.btn_cancel.configure(text=t("cancel", lang))
        self.btn_delete.configure(text=t("delete", lang))
        self.btn_clear.configure(text=t("clear", lang))
        self.btn_speak.configure(text=t("speak", lang))
        self.cat_label.configure(text=t("category", lang))
        self.keyboard.set_space_label(t("space", lang))
        editable = bool(self.phrase and self.phrase.get("custom"))
        self.btn_delete.configure(state="normal" if editable else "disabled")
        self._refresh_tabs()
        self._build_categories()

    def _refresh_tabs(self):
        for lang, btn in self.tab_buttons.items():
            filled = bool(self.values.get(lang, "").strip())
            if lang == self.active_lang:
                btn.set_bg(theme.ACCENT)
                btn.configure(fg=theme.INVERSE)
            else:
                btn.set_bg(theme.SUCCESS_SOFT if filled else theme.SURFACE)
                btn.configure(fg=theme.TEXT if filled else theme.MUTED)

    def _build_categories(self):
        self.cat_strip.clear()
        self.cat_buttons.clear()
        lang = self.app.ui_lang
        for cat in self.app.store.categories:
            cat_id = cat["id"]
            selected = cat_id == self.category
            color = theme.CATEGORY_COLORS.get(cat_id, theme.ACCENT)
            btn = TouchButton(self.cat_strip.inner,
                              text=cat.get(lang) or cat.get("en") or cat_id,
                              font=self.th.small(),
                              bg=color if selected else theme.SURFACE,
                              fg=theme.INVERSE if selected else color,
                              padx=12, pady=5,
                              command=lambda c=cat_id: self.set_category(c))
            btn.pack(side="left", padx=(0, 5))
            self.cat_buttons[cat_id] = btn

    def set_category(self, cat_id):
        self.category = cat_id
        self._build_categories()

    # ---------------------------------------------------------------- fields
    def _load_field(self):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", self.values.get(self.active_lang, ""))

    def _stash(self):
        self.values[self.active_lang] = self.text.get("1.0", "end").strip()
        self._refresh_tabs()

    def switch_lang(self, lang):
        self._stash()
        self.active_lang = lang
        self._load_field()
        self._refresh_tabs()

    # --------------------------------------------------------------- actions
    def preview(self):
        self._stash()
        text = self.values.get(self.active_lang, "")
        if text:
            self.app.tts.speak(text, self.active_lang)

    def save(self):
        self._stash()
        if not any(v.strip() for v in self.values.values()):
            self.app.toast.show(t("empty_phrase", self.app.ui_lang), bg=theme.WARN)
            return
        if self.phrase:
            self.app.store.update(self.phrase["id"], self.category, self.values)
        else:
            self.app.store.add(self.category, self.values)
        self.app.toast.show(t("saved", self.app.ui_lang), bg=theme.SUCCESS)
        self._leave()

    def delete(self):
        if not (self.phrase and self.phrase.get("custom")):
            return
        lang = self.app.ui_lang
        if ConfirmDialog.ask(self.app, self.th, t("confirm_delete", lang),
                             t("delete", lang), t("cancel", lang), danger=True):
            self.app.store.delete(self.phrase["id"])
            self._leave()

    def cancel(self):
        self._leave()

    def _leave(self):
        target = self.back if self.back in self.app.views else "phrases"
        self.app.show_view(target)
