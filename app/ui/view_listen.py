"""Speech to text: record from the microphone and show what was heard."""
from __future__ import annotations

import tkinter as tk

from ..i18n import t
from . import theme
from .widgets import TouchButton


class ListenView(tk.Frame):
    name = "listen"

    def __init__(self, master, app):
        super().__init__(master, bg=theme.BG)
        self.app = app
        self.th = app.th
        self.listening = False
        self._pulse_job = None
        self._pulse_on = False

        wrap = tk.Frame(self, bg=theme.BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=6)

        # --- microphone button ---------------------------------------------
        self.btn_mic = TouchButton(wrap, text="", font=self.th.font(20, bold=True),
                                   bg=theme.ACCENT, fg=theme.INVERSE,
                                   pady=18, command=self.toggle_listen)
        self.btn_mic.pack(fill="x")

        self.status = tk.Label(wrap, text="", bg=theme.BG, fg=theme.MUTED,
                               font=self.th.body())
        self.status.pack(pady=(6, 4))

        # --- transcript -----------------------------------------------------
        self.caption = tk.Label(wrap, text="", bg=theme.BG, fg=theme.MUTED,
                                font=self.th.small(), anchor="w")
        self.caption.pack(fill="x")
        box = tk.Frame(wrap, bg=theme.SURFACE, highlightthickness=1,
                       highlightbackground=theme.BORDER)
        box.pack(fill="both", expand=True, pady=(2, 6))
        self.transcript = tk.Text(box, wrap="word", bd=0, height=4,
                                  font=self.th.font(15), bg=theme.SURFACE,
                                  fg=theme.TEXT, padx=10, pady=8,
                                  highlightthickness=0, takefocus=0)
        self.transcript.pack(fill="both", expand=True)
        self.transcript.configure(state="disabled")

        self.engine_note = tk.Label(wrap, text="", bg=theme.BG, fg=theme.MUTED,
                                    font=self.th.hint(), anchor="w")
        self.engine_note.pack(fill="x", pady=(0, 4))

        # --- actions --------------------------------------------------------
        row = tk.Frame(wrap, bg=theme.BG)
        row.pack(fill="x")
        for col in range(3):
            row.columnconfigure(col, weight=1, uniform="acts")
        self.btn_speak = TouchButton(row, text="", font=self.th.body_b(),
                                     bg=theme.SUCCESS, fg=theme.INVERSE,
                                     pady=10, command=self.speak_back)
        self.btn_speak.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.btn_edit = TouchButton(row, text="", font=self.th.body_b(),
                                    bg=theme.SURFACE, fg=theme.TEXT,
                                    pady=10, command=self.edit_text)
        self.btn_edit.grid(row=0, column=1, sticky="nsew", padx=4)
        self.btn_save = TouchButton(row, text="", font=self.th.body_b(),
                                    bg=theme.SURFACE, fg=theme.ACCENT,
                                    pady=10, command=self.save_phrase)
        self.btn_save.grid(row=0, column=2, sticky="nsew", padx=(4, 0))

        self.refresh()

    # ------------------------------------------------------------- lifecycle
    def on_show(self):
        self.refresh()

    def on_language_change(self):
        self.refresh()

    def refresh(self):
        lang = self.app.ui_lang        # labels
        spoken = self.app.lang         # language being recognised
        self.btn_mic.configure(text=t("listening", lang) if self.listening
                               else t("tap_to_talk", lang))
        self.caption.configure(text=t("transcript", lang))
        self.btn_speak.configure(text=t("speak", lang))
        self.btn_edit.configure(text=t("send_to_kb", lang))
        self.btn_save.configure(text=t("save_as_phrase", lang))
        stt = self.app.stt
        engines = stt.available_engines()
        chain = stt.chain_for(spoken)
        if chain:
            note = f"Recogniser: {chain[0]} (offline)" if chain[0] not in stt.ONLINE_ENGINES \
                else f"Recogniser: {chain[0]} - sends audio over the internet"
            if spoken == "hil":
                note += "  |  Hiligaynon uses the Filipino model + phrase matching"
            self.engine_note.configure(text=note, fg=theme.MUTED)
        elif not engines:
            self.engine_note.configure(
                text="No recogniser installed - run:  pip install vosk",
                fg=theme.DANGER)
        else:
            # Engines exist but offline-only mode excluded all of them: the
            # local models have not been downloaded yet.
            self.engine_note.configure(
                text="Offline only is on, but no offline model is installed - "
                     "run:  python tools/fetch_models.py",
                fg=theme.DANGER)
        if not self.app.stt.input_available:
            self.status.configure(text=t("no_mic", lang), fg=theme.DANGER)

    # --------------------------------------------------------------- actions
    def toggle_listen(self):
        if self.listening:
            self.app.stt.cancel()
            self._finish()
            return
        lang = self.app.ui_lang    # labels
        spoken = self.app.lang     # language to recognise
        if not self.app.stt.chain_for(spoken):
            # Either nothing is installed, or offline-only ruled everything
            # out; the note under the transcript says which.
            self.app.toast.show("No recogniser available", bg=theme.DANGER)
            return
        if not self.app.stt.input_available:
            self.app.toast.show(t("no_mic", lang), bg=theme.DANGER)
            return
        self.app.stop_speaking()  # never record our own voice
        self.listening = True
        self.btn_mic.set_bg(theme.DANGER)
        self.btn_mic.configure(text=t("listening", lang))
        self.status.configure(text=t("listening", lang), fg=theme.ACCENT)
        self._pulse()
        # The recogniser runs on a worker thread; app.post() hands its results
        # back to the main thread, which is the only one allowed to touch Tk.
        started = self.app.stt.listen_async(
            spoken,
            on_status=lambda key: self.app.post(self._on_status, key),
            on_result=lambda res: self.app.post(self._on_result, res),
        )
        if not started:
            self._finish()

    def _pulse(self):
        if not self.listening:
            return
        self._pulse_on = not self._pulse_on
        self.btn_mic.set_bg(theme.DANGER if self._pulse_on else "#D9534F")
        self._pulse_job = self.after(450, self._pulse)

    def _on_status(self, key: str):
        lang = self.app.ui_lang
        labels = {
            "calibrating": "...",
            "listening": t("listening", lang),
            "processing": t("processing", lang),
        }
        self.status.configure(text=labels.get(key, key), fg=theme.ACCENT)

    def _on_result(self, result):
        lang = self.app.ui_lang
        self._finish()
        if result.error == "timeout":
            self.status.configure(text=t("say_again", lang), fg=theme.WARN)
            return
        if result.error:
            self.status.configure(text=result.error, fg=theme.DANGER)
            return
        if not result.text:
            self.status.configure(text=t("say_again", lang), fg=theme.WARN)
            return
        self._set_transcript(result.text)
        note = f"{result.engine}"
        if result.raw and result.raw != result.text:
            note += f'  (heard: "{result.raw}")'
        self.status.configure(text=note, fg=theme.SUCCESS)

    def _finish(self):
        self.listening = False
        if self._pulse_job:
            self.after_cancel(self._pulse_job)
            self._pulse_job = None
        self.btn_mic.set_bg(theme.ACCENT)
        self.btn_mic.configure(text=t("tap_to_talk", self.app.ui_lang))

    def _set_transcript(self, text: str):
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.insert("1.0", text)
        self.transcript.configure(state="disabled")

    def get_transcript(self) -> str:
        return self.transcript.get("1.0", "end").strip()

    def speak_back(self):
        text = self.get_transcript()
        if text:
            self.app.speak(text)

    def edit_text(self):
        text = self.get_transcript()
        if not text:
            return
        self.app.show_view("keyboard")
        self.app.views["keyboard"].set_text(text)

    def save_phrase(self):
        text = self.get_transcript()
        if not text:
            return
        self.app.show_view("editor", phrase=None, back="listen",
                           category="custom", prefill={self.app.lang: text})
