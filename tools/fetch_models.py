#!/usr/bin/env python3
"""Download the offline speech-recognition models into data/models/.

With these installed the app needs no internet at all: recognition runs
locally through Vosk, and speech output already runs locally through
espeak-ng (Pi) or SAPI (Windows).

    python tools/fetch_models.py              # English + Filipino
    python tools/fetch_models.py --only en    # English only (40 MB)
    python tools/fetch_models.py --list

Licences differ per model and are printed before downloading. The Filipino
model is CC-BY-NC-SA 4.0: free for academic work, but it requires attribution
and forbids commercial use. Credit it in your thesis.
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import MODELS_DIR, ensure_dirs  # noqa: E402

BASE = "https://alphacephei.com/vosk/models/"

MODELS = {
    "en": {
        "dir": "vosk-en",
        "archive": "vosk-model-small-en-us-0.15",
        "size": "40 MB",
        "licence": "Apache 2.0",
        "note": "Lightweight English (US) model, designed for Android and RPi.",
    },
    "tl": {
        "dir": "vosk-tl",
        "archive": "vosk-model-tl-ph-generic-0.6",
        "size": "320 MB",
        "licence": "CC-BY-NC-SA 4.0 - attribution required, non-commercial",
        "note": ("Filipino (Tagalog) model by feddybear. Also used for "
                 "Hiligaynon, which has no model of its own."),
    },
}


def describe() -> str:
    lines = ["Available models:"]
    for key, spec in MODELS.items():
        installed = (MODELS_DIR / spec["dir"] / "am").exists()
        lines.append(f"  {key:3} {spec['archive']:34} {spec['size']:>7}  "
                     f"[{'installed' if installed else 'not installed'}]")
        lines.append(f"      licence: {spec['licence']}")
        lines.append(f"      {spec['note']}")
    lines.append(f"\nInstalled into: {MODELS_DIR}")
    return "\n".join(lines)


def fetch(key: str, force: bool = False) -> bool:
    spec = MODELS[key]
    dest = MODELS_DIR / spec["dir"]
    if dest.is_dir() and (dest / "am").exists() and not force:
        print(f"{key}: already installed at {dest}")
        return True

    url = f"{BASE}{spec['archive']}.zip"
    zip_path = MODELS_DIR / f"{spec['dir']}.zip"
    print(f"{key}: downloading {spec['size']} from {url}")
    print(f"    licence: {spec['licence']}")
    started = time.time()
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, open(zip_path, "wb") as fh:
            shutil.copyfileobj(resp, fh, 1 << 20)
    except Exception as exc:
        print(f"{key}: download failed: {exc}")
        zip_path.unlink(missing_ok=True)
        return False
    megabytes = zip_path.stat().st_size / (1 << 20)
    print(f"{key}: downloaded {megabytes:.1f} MB in {time.time() - started:.0f}s")

    staging = MODELS_DIR / f"_stage_{spec['dir']}"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(staging)      # extractall sanitises member paths
    except zipfile.BadZipFile:
        print(f"{key}: the downloaded file is not a valid zip")
        shutil.rmtree(staging, ignore_errors=True)
        zip_path.unlink(missing_ok=True)
        return False

    extracted = staging / spec["archive"]
    if not extracted.is_dir():
        children = [p for p in staging.iterdir() if p.is_dir()]
        extracted = children[0] if children else None
    if extracted is None:
        print(f"{key}: unexpected archive layout")
        shutil.rmtree(staging, ignore_errors=True)
        return False

    if dest.exists():
        shutil.rmtree(dest)
    shutil.move(str(extracted), str(dest))
    shutil.rmtree(staging, ignore_errors=True)
    zip_path.unlink(missing_ok=True)
    print(f"{key}: installed at {dest}")
    return True


def fetch_whisper(size: str | None = None) -> bool:
    """Pre-download the faster-whisper weights.

    Whisper normally fetches these from Hugging Face the first time it runs.
    Doing it here means the device never needs the network later - which the
    app enforces: in offline-only mode it refuses to download mid-sentence.
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("whisper: faster-whisper is not installed "
              "(pip install faster-whisper)")
        return False

    from app.config import Settings

    size = size or Settings.load().get("whisper_model") or "small"
    print(f"whisper: downloading model '{size}' from Hugging Face "
          f"(this is cached in ~/.cache/huggingface)")
    started = time.time()
    try:
        WhisperModel(size, device="cpu", compute_type="int8")
    except Exception as exc:
        print(f"whisper: download failed: {exc}")
        return False
    print(f"whisper: model '{size}' ready in {time.time() - started:.0f}s")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=sorted(MODELS), action="append",
                        help="download just this Vosk model (repeatable)")
    parser.add_argument("--force", action="store_true",
                        help="re-download even if already installed")
    parser.add_argument("--list", action="store_true",
                        help="show the models and exit")
    parser.add_argument("--whisper", nargs="?", const="", metavar="SIZE",
                        help="download the faster-whisper weights instead "
                             "(tiny|base|small|medium; default from settings)")
    args = parser.parse_args()

    ensure_dirs()
    if args.list:
        print(describe())
        return 0

    if args.whisper is not None:
        ok = fetch_whisper(args.whisper or None)
        print("\nDone. Check it with:  python main.py --check" if ok
              else "\nDownload failed.")
        return 0 if ok else 1

    wanted = args.only or list(MODELS)
    ok = all(fetch(key, args.force) for key in wanted)
    print("\nDone. Check it with:  python main.py --check" if ok
          else "\nSome downloads failed.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
