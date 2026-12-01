"""Console report of what is installed. Run: python main.py --check"""
from __future__ import annotations

import platform
import shutil
import sys

from .config import (
    APP_NAME,
    APP_VERSION,
    CLIPS_DIR,
    DATA_DIR,
    LANGUAGES,
    MODELS_DIR,
    PIPER_DIR,
)


def report(settings) -> str:
    from .phrases import PhraseStore
    from .stt import SpeechToText
    from .tts import TextToSpeech

    lines = [
        f"{APP_NAME} {APP_VERSION} diagnostics",
        "=" * 52,
        f"Python      : {sys.version.split()[0]} ({platform.python_implementation()})",
        f"Platform    : {platform.system()} {platform.release()} / {platform.machine()}",
        f"Data folder : {DATA_DIR}",
        "",
    ]

    try:
        import tkinter

        lines.append(f"tkinter     : OK (Tk {tkinter.TkVersion})")
    except Exception as exc:
        lines.append(f"tkinter     : MISSING ({exc}) -> sudo apt install python3-tk")

    store = PhraseStore()
    lines.append(f"Phrases     : {len(store.phrases())} in {len(store.categories)} categories")

    lines += ["", "Text to speech", "-" * 52]
    tts = TextToSpeech(settings)
    for name, ok, note in tts.describe_engines():
        lines.append(f"  [{'x' if ok else ' '}] {name:<8} {note}")
    for lang in LANGUAGES:
        chain = tts.chain_for(lang)
        lines.append(f"      {lang}: {' -> '.join(chain) if chain else 'NO ENGINE'}")

    lines += ["", "Speech to text", "-" * 52]
    stt = SpeechToText(settings, phrase_store=store)
    for name, ok, note in stt.describe_engines():
        lines.append(f"  [{'x' if ok else ' '}] {name:<8} {note}")
    mics = stt.microphones()
    lines.append(f"  microphones: {len(mics)}")
    for index, name in mics[:8]:
        lines.append(f"      {index}: {name}")
    for lang in LANGUAGES:
        chain = stt.chain_for(lang)
        lines.append(f"      {lang}: {' -> '.join(chain) if chain else 'NO ENGINE'}")

    lines += ["", "Network", "-" * 52]
    offline_only = settings.get("offline_only", True)
    lines.append(f"  offline-only mode : {'ON' if offline_only else 'OFF'}")
    speaks = {lang: tts.chain_for(lang) for lang in LANGUAGES}
    hears = {lang: stt.chain_for(lang) for lang in LANGUAGES}
    online_tts = {lang: [n for n in chain if not tts.engines[n].offline]
                  for lang, chain in speaks.items()}
    online_stt = {lang: [n for n in chain if n in stt.ONLINE_ENGINES]
                  for lang, chain in hears.items()}
    needs_net = any(online_tts.values()) or any(online_stt.values())
    missing = [lang for lang, chain in hears.items() if not chain]
    if needs_net:
        lines.append("  VERDICT           : needs the internet")
        for lang in LANGUAGES:
            if online_tts[lang] or online_stt[lang]:
                parts = online_tts[lang] + online_stt[lang]
                lines.append(f"      {lang}: uses {', '.join(parts)}")
    else:
        lines.append("  VERDICT           : runs fully offline"
                     + (" for speech output" if missing else ""))
    if missing:
        lines.append(f"  NO RECOGNISER for : {', '.join(missing)}"
                     "  -> run: python tools/fetch_models.py")

    lines += ["", "Audio tools", "-" * 52]
    for tool in ("espeak-ng", "espeak", "aplay", "paplay", "mpg123", "ffplay",
                 "piper", "flac", "arecord"):
        path = shutil.which(tool)
        lines.append(f"  [{'x' if path else ' '}] {tool:<10} {path or 'not found'}")

    lines += ["", "Optional assets", "-" * 52]
    clips = sum(len(list((CLIPS_DIR / lang).glob("*.*"))) for lang in LANGUAGES)
    lines.append(f"  recorded clips : {clips} file(s) under {CLIPS_DIR}")
    lines.append(f"  piper models   : {len(list(PIPER_DIR.glob('*.onnx')))} in {PIPER_DIR}")
    lines.append(f"  vosk models    : "
                 f"{len([p for p in MODELS_DIR.glob('*') if p.is_dir()])} in {MODELS_DIR}")
    tts.shutdown()
    return "\n".join(lines)
