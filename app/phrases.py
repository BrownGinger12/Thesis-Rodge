"""Phrase board storage: seed data plus the user's own custom phrases."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from . import default_phrases
from .config import HISTORY_FILE, LANGUAGES, PHRASES_FILE, DATA_DIR


class PhraseStore:
    """Loads, edits and saves the phrase board (data/phrases.json)."""

    def __init__(self, path: Path = PHRASES_FILE):
        self.path = path
        self.doc = self._load()

    # ------------------------------------------------------------- loading
    def _load(self) -> dict:
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
            if isinstance(doc, dict) and doc.get("phrases") is not None:
                doc.setdefault("categories", default_phrases.CATEGORIES)
                return doc
        except (OSError, ValueError):
            pass
        doc = default_phrases.build()
        self._write(doc)
        return doc

    def _write(self, doc: dict) -> None:
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(doc, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError as exc:
            print(f"[phrases] could not save: {exc}")

    def save(self) -> None:
        self._write(self.doc)

    # ------------------------------------------------------------- reading
    @property
    def categories(self) -> list[dict]:
        return self.doc.get("categories", [])

    def category_label(self, cat_id: str, lang: str) -> str:
        for cat in self.categories:
            if cat["id"] == cat_id:
                return cat.get(lang) or cat.get("en") or cat_id
        return cat_id

    def phrases(self, cat_id: str | None = None) -> list[dict]:
        items = self.doc.get("phrases", [])
        if cat_id:
            items = [p for p in items if p.get("cat") == cat_id]
        return items

    def get(self, phrase_id: str) -> dict | None:
        for phrase in self.doc.get("phrases", []):
            if phrase.get("id") == phrase_id:
                return phrase
        return None

    def text(self, phrase: dict, lang: str) -> str:
        """Text in the requested language, falling back to any filled language."""
        value = (phrase.get(lang) or "").strip()
        if value:
            return value
        for other in LANGUAGES:
            value = (phrase.get(other) or "").strip()
            if value:
                return value
        return ""

    def all_texts(self, lang: str) -> list[str]:
        """Every non-empty phrase in one language (used to snap STT results)."""
        out = []
        for phrase in self.doc.get("phrases", []):
            value = (phrase.get(lang) or "").strip()
            if value:
                out.append(value)
        return out

    # ------------------------------------------------------------- writing
    def _next_id(self) -> str:
        existing = {p.get("id") for p in self.doc.get("phrases", [])}
        n = 1
        while f"c{n:03d}" in existing:
            n += 1
        return f"c{n:03d}"

    def add(self, cat_id: str, texts: dict) -> dict:
        phrase = {"id": self._next_id(), "cat": cat_id or "custom", "custom": True}
        for lang in LANGUAGES:
            phrase[lang] = (texts.get(lang) or "").strip()
        self.doc.setdefault("phrases", []).append(phrase)
        self.save()
        return phrase

    def update(self, phrase_id: str, cat_id: str, texts: dict) -> dict | None:
        phrase = self.get(phrase_id)
        if not phrase:
            return None
        phrase["cat"] = cat_id or phrase.get("cat", "custom")
        for lang in LANGUAGES:
            phrase[lang] = (texts.get(lang) or "").strip()
        self.save()
        return phrase

    def delete(self, phrase_id: str) -> bool:
        items = self.doc.get("phrases", [])
        for i, phrase in enumerate(items):
            if phrase.get("id") == phrase_id:
                items.pop(i)
                self.save()
                return True
        return False


class History:
    """Rolling list of recently spoken strings, newest first."""

    def __init__(self, path: Path = HISTORY_FILE, limit: int = 30):
        self.path = path
        self.limit = limit
        self.items: list[dict] = []
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                self.items = [d for d in data if isinstance(d, dict)][: self.limit]
        except (OSError, ValueError):
            self.items = []

    def add(self, text: str, lang: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        self.items = [i for i in self.items if i.get("text") != text]
        self.items.insert(0, {"text": text, "lang": lang, "at": time.time()})
        del self.items[self.limit:]
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.items, fh, indent=2, ensure_ascii=False)
        except OSError:
            pass
