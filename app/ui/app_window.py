"""Main window: navigation rail, header and view switching."""
from __future__ import annotations

import inspect
import queue
import tkinter as tk

from ..config import (
    APP_NAME,
    LANG_LABELS,
    LANG_SHORT,
    LANGUAGES,
    SCREEN_H,
    SCREEN_W,
)
from ..i18n import t
from ..phrases import History, PhraseStore
from ..stt import SpeechToText
from ..tts import TextToSpeech
from . import theme
from .theme import Theme
from .view_editor import EditorView
from .view_keyboard import KeyboardView
from .view_listen import ListenView
from .view_phrases import PhrasesView
from .view_settings import SettingsView
from .widgets import ConfirmDialog, SegmentedControl, Toast, TouchButton

RAIL_W = 116
HEADER_H = 52

NAV_ITEMS = [
    ("phrases", "nav_phrases"),
    ("keyboard", "nav_keyboard"),
    ("listen", "nav_listen"),
    ("settings", "nav_settings"),
]


class AppWindow(tk.Tk):
    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.lang = settings.get("language", "en")
        if self.lang not in LANGUAGES:
            self.lang = "en"

        self.title(f"{APP_NAME} - Trilingual Communication Aid")
        self.geometry(f"{SCREEN_W}x{SCREEN_H}")
        self.minsize(640, 400)
        self.configure(bg=theme.BG)
        self.protocol("WM_DELETE_WINDOW", self.shutdown)

        self.th = Theme(settings.get("font_scale", 1.0))

        # Tcl is not thread safe: worker threads must never touch a widget,
        # not even through after().  They hand work to this queue instead and
        # the main thread runs it from _pump().
        self._events: queue.Queue = queue.Queue()
        self._pump_job = None
        self._closing = False

        # ---- data and engines ---------------------------------------------
        self.store = PhraseStore()
        self.history = History()
        self.tts = TextToSpeech(settings, on_state=self._on_tts_state)
        self.stt = SpeechToText(settings, phrase_store=self.store)

        # ---- layout --------------------------------------------------------
        self.rail = tk.Frame(self, bg=theme.RAIL, width=RAIL_W)
        self.rail.pack(side="left", fill="y")
        self.rail.pack_propagate(False)

        right = tk.Frame(self, bg=theme.BG)
        right.pack(side="left", fill="both", expand=True)

        self.header = tk.Frame(right, bg=theme.BG, height=HEADER_H)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self.body = tk.Frame(right, bg=theme.BG)
        self.body.pack(fill="both", expand=True)

        self.nav_buttons: dict[str, TouchButton] = {}
        self._build_rail()
        self._build_header()

        self.toast = Toast(self, self.th)
        self.views: dict[str, tk.Frame] = {}
        self.current = None
        self._build_views()

        self.bind("<Escape>", lambda e: self.toggle_fullscreen())
        self.bind("<F11>", lambda e: self.toggle_fullscreen())
        self.bind("<Control-q>", lambda e: self.shutdown())

        self.apply_window_mode()
        self.show_view("phrases")
        self._pump()

    # --------------------------------------------------------------- i18n
    @property
    def ui_lang(self) -> str:
        """Language for menus and buttons.

        Independent of the language being spoken: the default keeps the
        interface in English while EN/HIL/TL switches only what comes out of
        the speaker.  Settings can set this to follow the spoken language.
        """
        if self.settings.get("ui_language") == "follow":
            return self.lang
        return "en"

    # ------------------------------------------------------- thread bridge
    def post(self, func, *args):
        """Queue a callable to run on the main thread. Safe from any thread."""
        self._events.put((func, args))

    def _pump(self):
        """Drain the cross-thread queue. Runs on the main thread only."""
        while True:
            try:
                func, args = self._events.get_nowait()
            except queue.Empty:
                break
            try:
                func(*args)
            except tk.TclError:
                # The target widget was rebuilt (text size change) before this
                # worker result arrived. Nothing to update; not an error.
                pass
            except Exception as exc:
                print(f"[ui] queued callback failed: {exc}")
        if not self._closing:
            self._pump_job = self.after(60, self._pump)

    # ----------------------------------------------------------------- build
    def _build_rail(self):
        for child in self.rail.winfo_children():
            child.destroy()
        self.nav_buttons.clear()

        tk.Label(self.rail, text=APP_NAME, bg=theme.RAIL, fg=theme.RAIL_TEXT,
                 font=self.th.font(15, bold=True), pady=10).pack(fill="x")

        for key, label_key in NAV_ITEMS:
            btn = TouchButton(self.rail, text=t(label_key, self.ui_lang),
                              font=self.th.body_b(), bg=theme.RAIL,
                              fg=theme.RAIL_MUTED, pady=14, wraplength=RAIL_W - 12,
                              command=lambda k=key: self.show_view(k))
            btn.pack(fill="x", pady=1)
            self.nav_buttons[key] = btn

        spacer = tk.Frame(self.rail, bg=theme.RAIL)
        spacer.pack(fill="both", expand=True)

        self.btn_stop = TouchButton(self.rail, text=t("stop", self.ui_lang),
                                    font=self.th.body_b(), bg=theme.DANGER,
                                    fg=theme.INVERSE, pady=12,
                                    command=self.stop_speaking)
        self.btn_stop.pack(fill="x", pady=(0, 1))

        if not self.settings.get("kiosk", False):
            TouchButton(self.rail, text=t("nav_exit", self.ui_lang),
                        font=self.th.small(), bg=theme.RAIL, fg=theme.RAIL_MUTED,
                        pady=8, command=self.confirm_quit).pack(fill="x")

    def _build_header(self):
        for child in self.header.winfo_children():
            child.destroy()

        self.title_label = tk.Label(self.header, text="", bg=theme.BG,
                                    fg=theme.TEXT, font=self.th.h1(), anchor="w")
        self.title_label.pack(side="left", padx=12)

        self.lang_control = SegmentedControl(
            self.header,
            [(code, LANG_SHORT[code]) for code in LANGUAGES],
            self.lang,
            self.set_language,
            self.th,
            bg=theme.BG,
            padx=14,
            pady=8,
            font=self.th.body_b(),
        )
        self.lang_control.pack(side="right", padx=10)

        self.speaking_label = tk.Label(self.header, text="", bg=theme.BG,
                                       fg=theme.SUCCESS, font=self.th.small())
        self.speaking_label.pack(side="right", padx=4)

    def _build_views(self):
        for view in self.views.values():
            view.destroy()
        self.views = {}
        for cls in (PhrasesView, KeyboardView, ListenView, SettingsView, EditorView):
            view = cls(self.body, self)
            self.views[view.name] = view

    # ------------------------------------------------------------ navigation
    def show_view(self, name: str, **kwargs):
        view = self.views.get(name)
        if view is None:
            return
        if self.current is not None and self.current is not view:
            self.current.pack_forget()
        self.current = view
        view.pack(fill="both", expand=True)

        on_show = getattr(view, "on_show", None)
        if callable(on_show):
            try:
                if inspect.signature(on_show).parameters:
                    on_show(**kwargs)
                else:
                    on_show()
            except TypeError:
                on_show()

        label_key = dict(NAV_ITEMS).get(name)
        self.title_label.configure(
            text=t(label_key, self.ui_lang) if label_key else t("editor_title", self.ui_lang)
        )
        for key, btn in self.nav_buttons.items():
            selected = key == name
            btn.set_bg(theme.RAIL_ACTIVE if selected else theme.RAIL)
            btn.configure(fg=theme.INVERSE if selected else theme.RAIL_MUTED)

    def refresh_views(self):
        for view in self.views.values():
            refresh = getattr(view, "refresh", None)
            if callable(refresh):
                try:
                    refresh()
                except Exception as exc:
                    print(f"[ui] refresh failed for {view}: {exc}")

    # -------------------------------------------------------------- language
    def set_language(self, code: str):
        if code not in LANGUAGES:
            return
        self.lang = code
        self.settings.set("language", code)
        self.lang_control.set(code)
        self.refresh_all()
        self.toast.show(LANG_LABELS[code], ms=900, bg=theme.ACCENT)

    def refresh_all(self):
        """Relabel the whole interface - after a language or UI-language change."""
        self._build_rail()
        for key, btn in self.nav_buttons.items():
            selected = self.current is not None and key == getattr(self.current, "name", "")
            btn.set_bg(theme.RAIL_ACTIVE if selected else theme.RAIL)
            btn.configure(fg=theme.INVERSE if selected else theme.RAIL_MUTED)
        for view in self.views.values():
            hook = getattr(view, "on_language_change", None)
            if callable(hook):
                try:
                    hook()
                except Exception as exc:
                    print(f"[ui] language refresh failed: {exc}")
        label_key = dict(NAV_ITEMS).get(getattr(self.current, "name", ""))
        self.title_label.configure(
            text=t(label_key, self.ui_lang) if label_key else t("editor_title", self.ui_lang)
        )

    # ----------------------------------------------------------------- speech
    def speak(self, text: str, lang: str | None = None):
        text = (text or "").strip()
        if not text:
            return
        lang = lang or self.lang
        self.history.add(text, lang)
        self.tts.speak(text, lang)

    def stop_speaking(self):
        self.tts.stop()
        self.speaking_label.configure(text="")

    def _on_tts_state(self, speaking: bool, text: str):
        # Called from the TTS worker thread - never touch widgets here.
        self.post(self._set_speaking_label, speaking, text)

    def _set_speaking_label(self, speaking: bool, text: str):
        if speaking:
            preview = text if len(text) <= 24 else text[:24] + "..."
            self.speaking_label.configure(text=f"speaking: {preview}")
        else:
            self.speaking_label.configure(text="")

    # ---------------------------------------------------------------- display
    def apply_window_mode(self):
        fullscreen = bool(self.settings.get("fullscreen", True))
        try:
            self.attributes("-fullscreen", fullscreen)
        except tk.TclError:
            if fullscreen:
                self.state("zoomed")
        self.configure(cursor="none" if self.settings.get("hide_cursor") else "")

    def toggle_fullscreen(self):
        self.settings.set("fullscreen", not bool(self.settings.get("fullscreen", True)))
        self.apply_window_mode()

    def apply_font_scale(self):
        """Rebuild the interface with the new text size."""
        current = getattr(self.current, "name", "phrases")
        # Drop anything a worker queued for the widgets we are about to destroy.
        self.stt.cancel()
        while True:
            try:
                self._events.get_nowait()
            except queue.Empty:
                break
        self.th = Theme(self.settings.get("font_scale", 1.0))
        self.current = None
        self._build_rail()
        self._build_header()
        self.toast.destroy()
        self.toast = Toast(self, self.th)
        self._build_views()
        self.show_view(current if current in self.views else "phrases")

    # --------------------------------------------------------------- closing
    def confirm_quit(self):
        if ConfirmDialog.ask(self, self.th, t("confirm_quit", self.ui_lang),
                             t("yes", self.ui_lang), t("no", self.ui_lang), danger=True):
            self.shutdown()

    def shutdown(self):
        self._closing = True
        if self._pump_job is not None:
            try:
                self.after_cancel(self._pump_job)
            except Exception:
                pass
            self._pump_job = None
        try:
            self.stt.cancel()
            self.tts.shutdown()
        except Exception:
            pass
        self.settings.save()
        try:
            self.destroy()
        except Exception:
            pass
