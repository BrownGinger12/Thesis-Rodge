#!/usr/bin/env python3
"""Record human voice clips for phrases on the board.

Neither espeak-ng nor Piper ships a Hiligaynon voice, so the most natural
Hiligaynon output comes from recording a native speaker once.  Clips are saved
as data/clips/<lang>/<slug>.wav and the app plays them in preference to any
synthesiser.

    python tools/record_clips.py --lang hil
    python tools/record_clips.py --lang hil --category health
    python tools/record_clips.py --lang tl --missing-only

Controls: press Enter to record a phrase, "s" to skip it, "q" to quit.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import CLIPS_DIR, LANGUAGES, ensure_dirs  # noqa: E402
from app.phrases import PhraseStore  # noqa: E402
from app.tts import slugify  # noqa: E402


def record(seconds: float, device: int | None):
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    with sr.Microphone(device_index=device) as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.3)
        print("   recording... speak now")
        audio = recognizer.listen(source, timeout=seconds, phrase_time_limit=seconds)
    return audio


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=LANGUAGES, default="hil")
    parser.add_argument("--category", help="only phrases in this category")
    parser.add_argument("--missing-only", action="store_true",
                        help="skip phrases that already have a clip")
    parser.add_argument("--seconds", type=float, default=6.0)
    parser.add_argument("--device", type=int, default=None, help="microphone index")
    args = parser.parse_args()

    try:
        import speech_recognition  # noqa: F401
    except ImportError:
        print("Install the recorder first:  pip install SpeechRecognition pyaudio")
        return 1

    ensure_dirs()
    store = PhraseStore()
    out_dir = CLIPS_DIR / args.lang
    out_dir.mkdir(parents=True, exist_ok=True)

    phrases = store.phrases(args.category)
    todo = []
    for phrase in phrases:
        text = (phrase.get(args.lang) or "").strip()
        if not text:
            continue
        target = out_dir / f"{slugify(text)}.wav"
        if args.missing_only and target.exists():
            continue
        todo.append((text, target))

    if not todo:
        print("Nothing to record.")
        return 0

    print(f"{len(todo)} phrase(s) to record in {args.lang}. Saving to {out_dir}")
    print("Enter = record, s = skip, q = quit\n")

    for index, (text, target) in enumerate(todo, start=1):
        marker = " (overwrite)" if target.exists() else ""
        choice = input(f"[{index}/{len(todo)}] {text}{marker} > ").strip().lower()
        if choice == "q":
            break
        if choice == "s":
            continue
        try:
            audio = record(args.seconds, args.device)
        except Exception as exc:
            print(f"   recording failed: {exc}")
            continue
        target.write_bytes(audio.get_wav_data(convert_rate=22050, convert_width=2))
        print(f"   saved {target.name}")

    print("\nDone. The app will now use these recordings automatically.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
