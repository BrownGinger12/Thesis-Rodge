"""Paths, constants and persisted settings."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP_ID = "tingog"
APP_NAME = "Tingog"
APP_TAGLINE = "Trilingual Communication Aid"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CLIPS_DIR = DATA_DIR / "clips"
MODELS_DIR = DATA_DIR / "models"
PIPER_DIR = DATA_DIR / "piper"
SETTINGS_FILE = DATA_DIR / "settings.json"
PHRASES_FILE = DATA_DIR / "phrases.json"
LEXICON_FILE = DATA_DIR / "lexicon.json"
HISTORY_FILE = DATA_DIR / "history.json"

LANGUAGES = ("en", "hil", "tl")
LANG_LABELS = {"en": "English", "hil": "Hiligaynon", "tl": "Tagalog"}
LANG_SHORT = {"en": "EN", "hil": "HIL", "tl": "TL"}

# Official Raspberry Pi 7" touchscreen resolution.
SCREEN_W = 800
SCREEN_H = 480

IS_WINDOWS = os.name == "nt"
IS_LINUX = sys.platform.startswith("linux")
IS_MAC = sys.platform == "darwin"

# ---------------------------------------------------------------- engine maps
# espeak-ng has no Hiligaynon voice. Spanish/Indonesian phonology is a close
# enough match for Visayan vowel+syllable structure to stay intelligible, so we
# probe the installed voices at runtime and take the first one that exists.
ESPEAK_VOICE_CHAIN = {
    "en": ["en-us", "en-gb", "en"],
    "tl": ["tl", "fil", "es-la", "es", "id", "ms"],
    "hil": ["hil", "ceb", "tl", "fil", "es-la", "es", "id", "ms"],
}

#: Prefix for this app's scratch files, so they are easy to spot in TEMP.
TEMP_PREFIX = APP_ID

#: Environment variable that overrides the Whisper model size.
WHISPER_ENV = "TINGOG_WHISPER_MODEL"

# Windows SAPI voice preferences per language.  Windows ships no Filipino
# voice, so Tagalog and Hiligaynon fall back to a Spanish voice: its vowels
# and syllable timing are far closer than an English voice.
SAPI_VOICE_CHAIN = {
    "en": ["english"],
    "tl": ["filipino", "tagalog", "spanish", "espa", "english"],
    "hil": ["filipino", "tagalog", "spanish", "espa", "english"],
}

# Google Web Speech language tags (online recognition).
GOOGLE_STT_CODES = {"en": "en-US", "tl": "fil-PH", "hil": "fil-PH"}

# Whisper / faster-whisper language codes.
WHISPER_CODES = {"en": "en", "tl": "tl", "hil": "tl"}

# Vosk model folder names looked up under data/models/.
VOSK_MODEL_CHAIN = {
    "en": ["vosk-en", "vosk-model-small-en-us-0.15", "vosk-model-en-us-0.22"],
    "tl": ["vosk-tl", "vosk-model-tl-ph-generic-0.6"],
    "hil": ["vosk-hil", "vosk-tl", "vosk-model-tl-ph-generic-0.6"],
}

DEFAULT_SETTINGS = {
    "language": "en",          # the language that gets SPOKEN
    "ui_language": "en",       # "en" keeps menus English; "follow" tracks `language`
    "fullscreen": True,
    "hide_cursor": False,
    "show_icons": True,
    "show_translations": True,
    "font_scale": 1.0,
    "tts_engine": "auto",      # auto | clips | espeak | piper | pyttsx3 | gtts
    "tts_rate": 150,           # words per minute
    "tts_volume": 1.0,         # 0.0 - 1.0
    "stt_engine": "auto",      # auto | vosk | whisper | google
    "stt_timeout": 7.0,        # seconds to wait for speech to start
    "stt_phrase_limit": 12.0,  # max seconds of recorded speech
    "mic_index": None,
    "snap_to_phrases": True,   # correct recognition against the phrase board
    "offline_only": True,      # refuse engines that need the internet
    "whisper_model": "small",  # tiny|base|small|medium - size vs speed
    "kiosk": False,
}


def ensure_dirs() -> None:
    """Create the writable data folders the app expects."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    PIPER_DIR.mkdir(parents=True, exist_ok=True)
    for lang in LANGUAGES:
        (CLIPS_DIR / lang).mkdir(parents=True, exist_ok=True)


class Settings:
    """Small JSON-backed settings store with attribute-ish access."""

    def __init__(self, data: dict | None = None):
        self.data = dict(DEFAULT_SETTINGS)
        if data:
            self.data.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
        # Values forced by a command-line flag for this run only. They apply
        # immediately but are never written back, so `--windowed` once does
        # not silently turn fullscreen off for good.
        self._overrides: dict = {}

    @classmethod
    def load(cls) -> "Settings":
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
                return cls(json.load(fh))
        except (OSError, ValueError):
            return cls()

    def override(self, key: str, value) -> None:
        """Force a value for this run without ever persisting it."""
        if key not in DEFAULT_SETTINGS:
            return
        self._overrides.setdefault(key, self.data.get(key))
        self.data[key] = value

    def save(self) -> None:
        payload = dict(self.data)
        # Write what the user chose, not what a command-line flag forced.
        for key, original in self._overrides.items():
            payload[key] = original
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = SETTINGS_FILE.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            os.replace(tmp, SETTINGS_FILE)
        except OSError as exc:  # read-only SD card, etc.
            print(f"[settings] could not save: {exc}", file=sys.stderr)

    def get(self, key, default=None):
        return self.data.get(key, DEFAULT_SETTINGS.get(key, default))

    def set(self, key, value, save: bool = True):
        # An explicit choice in Settings beats a flag and does persist.
        self._overrides.pop(key, None)
        self.data[key] = value
        if save:
            self.save()

    def __getitem__(self, key):
        return self.get(key)

    def __setitem__(self, key, value):
        self.set(key, value)
