"""Speech to text.

Audio is captured once with SpeechRecognition (which handles microphone
access, ambient noise calibration and end-of-speech detection) and is then
passed to whichever recogniser is available:

  vosk    - offline, small models, good on a Raspberry Pi (data/models/vosk-*)
  whisper - faster-whisper if installed; strong on Tagalog, heavier on a Pi
  google  - Google Web Speech, free endpoint, needs the internet

Hiligaynon has no published acoustic model, so Hiligaynon input is recognised
with the Filipino/Tagalog model and then snapped to the nearest phrase on the
board when the similarity is high enough.  That keeps common Hiligaynon
utterances usable; free-form Hiligaynon dictation is still a known limitation.
"""
from __future__ import annotations

import difflib
import os
import tempfile
import threading

from .config import (
    GOOGLE_STT_CODES,
    MODELS_DIR,
    TEMP_PREFIX,
    VOSK_MODEL_CHAIN,
    WHISPER_CODES,
    WHISPER_ENV,
)


class STTResult:
    def __init__(self, text: str = "", engine: str = "", lang: str = "en",
                 error: str = "", raw: str = ""):
        self.text = text
        self.engine = engine
        self.lang = lang
        self.error = error
        self.raw = raw or text

    @property
    def ok(self) -> bool:
        return bool(self.text) and not self.error


def _import_sr():
    try:
        import speech_recognition as sr

        return sr
    except Exception:
        return None


class SpeechToText:
    ENGINE_ORDER = ("vosk", "whisper", "google")
    #: Engines that send audio off the device.
    ONLINE_ENGINES = frozenset({"google"})

    def __init__(self, settings, phrase_store=None):
        self.settings = settings
        self.phrase_store = phrase_store
        self.sr = _import_sr()
        self._recognizer = None
        self._vosk_models: dict[str, object] = {}
        self._whisper_model = None
        self._cancel = threading.Event()
        self._busy = threading.Lock()
        self._mic_cache: list[tuple[int, str]] | None = None

    # -------------------------------------------------------------- probing
    @property
    def input_available(self) -> bool:
        return bool(self.microphones())

    def microphones(self, refresh: bool = False) -> list[tuple[int, str]]:
        """Input devices, cached.

        Listing devices re-initialises PortAudio.  Doing that from the UI
        thread while the recorder thread holds an open stream crashes the
        process, so the list is read once and never re-read while recording.
        """
        if self.sr is None:
            return []
        if self._mic_cache is not None and not refresh:
            return self._mic_cache
        if self._busy.locked():
            return self._mic_cache or []
        try:
            self._mic_cache = list(enumerate(self.sr.Microphone.list_microphone_names()))
        except Exception:
            self._mic_cache = []
        return self._mic_cache

    def vosk_model_path(self, lang: str):
        for name in VOSK_MODEL_CHAIN.get(lang, []):
            path = MODELS_DIR / name
            if path.is_dir():
                return path
        return None

    def _has_vosk(self) -> bool:
        try:
            import vosk  # noqa: F401
        except Exception:
            return False
        return any(self.vosk_model_path(lang) for lang in ("en", "tl", "hil"))

    def _has_whisper(self) -> bool:
        try:
            import faster_whisper  # noqa: F401

            return True
        except Exception:
            pass
        try:
            import whisper  # noqa: F401

            return True
        except Exception:
            return False

    def available_engines(self) -> list[str]:
        out = []
        if self._has_vosk():
            out.append("vosk")
        if self._has_whisper():
            # Installed but un-downloaded weights are no use offline.
            if self.whisper_cached() or not self.settings.get("offline_only", True):
                out.append("whisper")
        if self.sr is not None:
            out.append("google")
        return out

    def describe_engines(self) -> list[tuple[str, bool, str]]:
        rows = []
        models = [
            f"{lang}:{(self.vosk_model_path(lang) or 'none')}"
            if self.vosk_model_path(lang) is None
            else f"{lang}:{self.vosk_model_path(lang).name}"
            for lang in ("en", "tl")
        ]
        try:
            import vosk  # noqa: F401

            vosk_note = f"vosk offline [{', '.join(models)}]"
            vosk_ok = self._has_vosk()
        except Exception:
            vosk_note = "vosk (not installed)"
            vosk_ok = False
        rows.append(("vosk", vosk_ok, vosk_note))
        if self._has_whisper():
            name = self.whisper_model_name()
            cached = self.whisper_cached(name)
            whisper_note = (f"faster-whisper offline [model '{name}'"
                            f"{'' if cached else ' NOT downloaded'}]")
            whisper_ok = cached or not self.settings.get("offline_only", True)
        else:
            whisper_note, whisper_ok = "whisper (not installed)", False
        rows.append(("whisper", whisper_ok, whisper_note))
        rows.append((
            "google",
            self.sr is not None,
            "Google Web Speech (online)" if self.sr is not None
            else "SpeechRecognition (not installed)",
        ))
        return rows

    def chain_for(self, lang: str) -> list[str]:
        preferred = self.settings.get("stt_engine", "auto")
        available = self.available_engines()
        if self.settings.get("offline_only", True):
            # An explicit guarantee: never fall back to a service that would
            # upload the user's voice, even if the local engine finds nothing.
            available = [n for n in available if n not in self.ONLINE_ENGINES]
        if preferred != "auto" and preferred in available:
            return [preferred]
        order = []
        if "vosk" in available and self.vosk_model_path(lang):
            order.append("vosk")
        if "whisper" in available:
            order.append("whisper")
        if "google" in available:
            order.append("google")
        for name in available:
            # Vosk is only listed for a language it actually has a model for;
            # otherwise it would be a fallback that returns confident nonsense.
            if name == "vosk" and not self.vosk_model_path(lang):
                continue
            if name not in order:
                order.append(name)
        return order

    # ------------------------------------------------------------ recording
    def cancel(self) -> None:
        self._cancel.set()

    def reset_models(self) -> None:
        """Drop loaded models so a changed setting takes effect next time."""
        self._whisper_model = None
        self._vosk_models.clear()

    def listen_async(self, lang: str, on_status, on_result) -> bool:
        """Record and recognise on a worker thread.

        on_status(message_key) and on_result(STTResult) are invoked from that
        thread, so the UI must marshal them onto the main thread itself
        (AppWindow.post) before touching any widget.
        """
        if self._busy.locked():
            return False
        self._cancel.clear()
        thread = threading.Thread(
            target=self._listen_worker,
            args=(lang, on_status, on_result),
            name="stt",
            daemon=True,
        )
        thread.start()
        return True

    def _listen_worker(self, lang, on_status, on_result) -> None:
        with self._busy:
            if self.sr is None:
                on_result(STTResult(
                    error="SpeechRecognition is not installed. "
                          "Run: pip install SpeechRecognition pyaudio"))
                return
            sr = self.sr
            try:
                if self._recognizer is None:
                    self._recognizer = sr.Recognizer()
                    self._recognizer.dynamic_energy_threshold = True
                recognizer = self._recognizer
                index = self.settings.get("mic_index")
                mic = sr.Microphone(device_index=index if isinstance(index, int) else None)
            except Exception as exc:
                on_result(STTResult(error=f"Microphone not available: {exc}"))
                return

            try:
                with mic as source:
                    on_status("calibrating")
                    recognizer.adjust_for_ambient_noise(source, duration=0.4)
                    if self._cancel.is_set():
                        on_result(STTResult(error=""))
                        return
                    on_status("listening")
                    audio = recognizer.listen(
                        source,
                        timeout=float(self.settings.get("stt_timeout", 7.0)),
                        phrase_time_limit=float(self.settings.get("stt_phrase_limit", 12.0)),
                    )
            except Exception as exc:
                name = type(exc).__name__
                if name == "WaitTimeoutError":
                    on_result(STTResult(error="timeout"))
                else:
                    on_result(STTResult(error=f"Recording failed: {exc}"))
                return

            if self._cancel.is_set():
                on_result(STTResult(error=""))
                return

            on_status("processing")
            on_result(self.recognize(audio, lang))

    # ---------------------------------------------------------- recognition
    def recognize(self, audio, lang: str) -> STTResult:
        last_error = ""
        for name in self.chain_for(lang):
            if self._cancel.is_set():
                return STTResult(error="")
            try:
                text = getattr(self, f"_recognize_{name}")(audio, lang)
            except Exception as exc:
                # UnknownValueError and friends carry no message of their own.
                detail = str(exc) or type(exc).__name__
                if type(exc).__name__ == "UnknownValueError":
                    detail = "speech not understood"
                elif type(exc).__name__ == "RequestError":
                    detail = "no internet connection for online recognition"
                last_error = f"{name}: {detail}"
                continue
            if text:
                snapped = self._snap(text, lang)
                return STTResult(text=snapped, raw=text, engine=name, lang=lang)
            last_error = last_error or "no speech recognised"
        return STTResult(error=last_error or "no speech recognised", lang=lang)

    def _recognize_vosk(self, audio, lang: str) -> str:
        import json as _json

        from vosk import KaldiRecognizer, Model, SetLogLevel

        # Only ever use a model built for this language. Running Tagalog
        # through the English model does not fail - it returns fluent-looking
        # English nonsense, which a communication aid would then say out loud.
        path = self.vosk_model_path(lang)
        if path is None:
            return ""
        key = str(path)
        if key not in self._vosk_models:
            SetLogLevel(-1)
            self._vosk_models[key] = Model(key)
        raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
        rec = KaldiRecognizer(self._vosk_models[key], 16000)
        rec.AcceptWaveform(raw)
        return (_json.loads(rec.FinalResult()) or {}).get("text", "").strip()

    def whisper_model_name(self) -> str:
        """Model size: the env var wins, then the setting, then a default."""
        return (os.environ.get(WHISPER_ENV)
                or self.settings.get("whisper_model")
                or "small")

    def whisper_cached(self, name: str | None = None) -> bool:
        """True when the model is already on disk, so no download is needed."""
        name = name or self.whisper_model_name()
        if os.path.isdir(name):          # a local model directory
            return True
        try:
            from huggingface_hub.constants import HF_HUB_CACHE
        except Exception:
            HF_HUB_CACHE = os.path.join(
                os.path.expanduser("~"), ".cache", "huggingface", "hub")
        repo = f"models--Systran--faster-whisper-{name}"
        return os.path.isdir(os.path.join(HF_HUB_CACHE, repo))

    def _recognize_whisper(self, audio, lang: str) -> str:
        code = WHISPER_CODES.get(lang, "en")
        name = self.whisper_model_name()
        # Whisper fetches its weights from Hugging Face on first use. In
        # offline-only mode that would quietly break the promise that nothing
        # leaves the device, so refuse rather than download.
        offline = bool(self.settings.get("offline_only", True))
        if offline and not self.whisper_cached(name):
            raise RuntimeError(
                f"whisper model '{name}' is not downloaded - "
                f"run: python tools/fetch_models.py --whisper")

        try:
            from faster_whisper import WhisperModel
            import numpy as np

            if self._whisper_model is None:
                self._whisper_model = WhisperModel(
                    name, device="cpu", compute_type="int8",
                    local_files_only=offline,
                )
            # Hand Whisper the samples directly instead of a file path. Given
            # a path it decodes with PyAV, whose API has drifted away from
            # what faster-whisper calls (av.open(metadata_errors=...) is gone
            # in PyAV 19). We already hold 16 kHz PCM, so skip that entirely:
            # fewer moving parts, no temp file, and no version coupling.
            raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            segments, _info = self._whisper_model.transcribe(
                samples, language=code, beam_size=1)
            return " ".join(seg.text.strip() for seg in segments).strip()
        except ImportError:
            import whisper

            path = os.path.join(tempfile.gettempdir(), f"{TEMP_PREFIX}_stt.wav")
            with open(path, "wb") as fh:
                fh.write(audio.get_wav_data(convert_rate=16000, convert_width=2))
            if self._whisper_model is None:
                self._whisper_model = whisper.load_model(name)
            result = self._whisper_model.transcribe(path, language=code)
            return (result.get("text") or "").strip()

    def _recognize_google(self, audio, lang: str) -> str:
        code = GOOGLE_STT_CODES.get(lang, "en-US")
        if self._recognizer is None:
            self._recognizer = self.sr.Recognizer()
        return self._recognizer.recognize_google(audio, language=code).strip()

    # ------------------------------------------------------------- snapping
    #: Overall similarity needed before a result is considered a near miss.
    SNAP_RATIO = 0.72
    #: With the same number of words, every word must be at least this close.
    SNAP_WORD_RATIO = 0.55
    #: With a different number of words, demand a much stronger overall match.
    SNAP_STRICT_RATIO = 0.85

    @staticmethod
    def _strip(word: str) -> str:
        return "".join(ch for ch in word.lower() if ch.isalnum())

    @classmethod
    def _words_agree(cls, heard: str, candidate: str) -> bool:
        """Guard against snapping onto a phrase that means something else.

        A high overall ratio can hide one completely wrong word - "testing
        thank you" scores 0.76 against "Enough, thank you".  Saying the wrong
        phrase out loud is worse than saying a garbled one, so when the word
        counts match, every word has to line up; otherwise the whole string
        must match very closely.
        """
        heard_words = [cls._strip(w) for w in heard.split() if cls._strip(w)]
        cand_words = [cls._strip(w) for w in candidate.split() if cls._strip(w)]
        if not heard_words or not cand_words:
            return False
        if len(heard_words) != len(cand_words):
            return difflib.SequenceMatcher(
                None, heard.lower(), candidate.lower()).ratio() >= cls.SNAP_STRICT_RATIO
        return all(
            difflib.SequenceMatcher(None, a, b).ratio() >= cls.SNAP_WORD_RATIO
            for a, b in zip(heard_words, cand_words)
        )

    def _snap(self, text: str, lang: str) -> str:
        """Pull a near-miss recognition onto a phrase the user actually has.

        Applied only when the whole string is a close match AND no single word
        is badly wrong, so ordinary dictation is left untouched.
        """
        if not self.settings.get("snap_to_phrases", True) or self.phrase_store is None:
            return text
        candidates = self.phrase_store.all_texts(lang)
        if not candidates:
            return text
        best, score = None, 0.0
        probe = text.lower()
        for candidate in candidates:
            ratio = difflib.SequenceMatcher(None, probe, candidate.lower()).ratio()
            if ratio > score:
                best, score = candidate, ratio
        if best and score >= self.SNAP_RATIO and self._words_agree(probe, best):
            return best
        return text
