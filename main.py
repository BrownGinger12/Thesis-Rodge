#!/usr/bin/env python3
"""Tingog - a trilingual (English / Hiligaynon / Tagalog) communication aid.

Built for a Raspberry Pi with the official 7 inch 800x480 touchscreen, and
runs on any desktop for development.

  python main.py                 fullscreen on the touchscreen
  python main.py --windowed      800x480 window, handy while developing
  python main.py --check         print engine diagnostics and exit
  python main.py --kiosk         fullscreen, no cursor, no exit button
"""
from __future__ import annotations

import argparse
import sys

from app.config import LANGUAGES, Settings, ensure_dirs


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="tingog", description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--windowed", action="store_true",
                       help="run in a window instead of fullscreen")
    group.add_argument("--fullscreen", action="store_true",
                       help="force fullscreen")
    parser.add_argument("--kiosk", action="store_true",
                        help="fullscreen, hidden cursor and no exit button")
    parser.add_argument("--lang", choices=LANGUAGES,
                        help="language to start in")
    parser.add_argument("--check", action="store_true",
                        help="print a report of installed speech engines and exit")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    ensure_dirs()
    settings = Settings.load()

    if args.check:
        from app.diagnostics import report

        print(report(settings))
        return 0

    # Flags apply to this run only and are never written back to settings.
    if args.windowed:
        settings.override("fullscreen", False)
    if args.fullscreen:
        settings.override("fullscreen", True)
    if args.kiosk:
        settings.override("kiosk", True)
        settings.override("fullscreen", True)
        settings.override("hide_cursor", True)
    if args.lang:
        settings.override("language", args.lang)

    try:
        import tkinter  # noqa: F401
    except Exception as exc:
        print(f"tkinter is not available ({exc}).\n"
              f"On Raspberry Pi OS / Debian: sudo apt install -y python3-tk",
              file=sys.stderr)
        return 1

    from app.ui.app_window import AppWindow

    app = AppWindow(settings)
    try:
        app.mainloop()
    except KeyboardInterrupt:
        app.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
