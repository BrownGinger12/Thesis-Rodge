"""Text to speech.

Several back ends are supported so the same code runs on a Raspberry Pi and on
a development desktop.  Priority (highest first):

1. clips    - a human recording for that exact phrase (data/clips/<lang>/*.wav)
2. piper    - neural voice, offline (data/piper/<lang>.onnx)
3. espeak   - espeak-ng, offline, tiny, installed on Raspberry Pi OS
4. pyttsx3  - SAPI5 on Windows / NSSpeech on macOS, handy for development
5. gtts     - Google Translate TTS, needs an internet connection

No engine ships a Hiligaynon voice.  For Hiligaynon we therefore
  a) play a recorded clip when one exists, otherwise
  b) synthesise with the closest available phonology (Tagalog, else Spanish,
     else Indonesian) after applying the pronunciation lexicon in
     data/lexicon.json.
Both steps are documented in the README so results stay reproducible.
"""
from __future__ import annotations

import base64
import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import unicodedata

from .config import (
    CLIPS_DIR,
    ESPEAK_VOICE_CHAIN,
    IS_LINUX,
    IS_MAC,
    IS_WINDOWS,
    LEXICON_FILE,
    PIPER_DIR,
    SAPI_VOICE_CHAIN,
    TEMP_PREFIX,
)

CREATE_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0


def _run(cmd, **kwargs):
    """Run a command quietly, returning the CompletedProcess."""
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=CREATE_NO_WINDOW,
        **kwargs,
    )


def slugify(text: str) -> str:
    """Stable file name for a phrase recording."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text[:60] or "clip"


# --------------------------------------------------------------- audio output
class AudioPlayer:
    """Plays a wav/mp3 file with whatever player the system has."""

    def __init__(self):
        self.proc: subprocess.Popen | None = None

    def _player_for(self, path: str) -> list[str] | None:
        is_mp3 = path.lower().endswith(".mp3")
        candidates: list[list[str]] = []
        if IS_LINUX:
            if is_mp3:
                candidates += [["mpg123", "-q", path], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]]
            else:
                candidates += [["aplay", "-q", path], ["paplay", path]]
        if IS_MAC:
            candidates += [["afplay", path]]
        candidates += [["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path]]
        for cmd in candidates:
            if shutil.which(cmd[0]):
                return cmd
        return None

    def play(self, path: str) -> bool:
        cmd = self._player_for(path)
        if cmd:
            try:
                self.proc = subprocess.Popen(
                    cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                )
                self.proc.wait()
                return True
            except OSError:
                return False
            finally:
                self.proc = None
        if IS_WINDOWS and path.lower().endswith(".wav"):
            try:
                import winsound

                winsound.PlaySound(path, winsound.SND_FILENAME)
                return True
            except Exception:
                return False
        return False

    def stop(self) -> None:
        proc = self.proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass
        if IS_WINDOWS:
            try:
                import winsound

                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass


# ------------------------------------------------------------------- lexicon
class Lexicon:
    """Word level pronunciation respellings, applied before synthesis."""

    DEFAULT = {
        "hil": {
            "gab-i": "gabi",
            "kan-on": "kanon",
            "bus-og": "busog",
            "mag-iingat": "mag iingat",
            "manug-atipan": "manug atipan",
            "gin-": "gin",
            "nga": "nga",
        },
        "tl": {
            "ng": "nang",
            "mga": "manga",
        },
        "en": {},
    }

    def __init__(self):
        self.table = {k: dict(v) for k, v in self.DEFAULT.items()}
        try:
            with open(LEXICON_FILE, "r", encoding="utf-8") as fh:
                user = json.load(fh)
            for lang, mapping in (user or {}).items():
                if isinstance(mapping, dict):
                    self.table.setdefault(lang, {}).update(
                        {str(k): str(v) for k, v in mapping.items()}
                    )
        except (OSError, ValueError):
            self.save()

    def save(self) -> None:
        try:
            LEXICON_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(LEXICON_FILE, "w", encoding="utf-8") as fh:
                json.dump(self.table, fh, indent=2, ensure_ascii=False)
        except OSError:
            pass

    def apply(self, text: str, lang: str) -> str:
        mapping = self.table.get(lang) or {}
        if not mapping:
            return text

        def repl(match: re.Match) -> str:
            word = match.group(0)
            low = word.lower()
            if low in mapping:
                return mapping[low]
            return word

        return re.sub(r"[\w\-]+", repl, text, flags=re.UNICODE)


# ------------------------------------------------------------------- engines
class BaseEngine:
    name = "base"
    offline = True

    def available(self) -> bool:
        return False

    def describe(self) -> str:
        return self.name

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        raise NotImplementedError

    def warmup(self) -> None:
        """Optional: pay any one-off startup cost before the first phrase."""

    def stop(self) -> None:
        pass


class ClipEngine(BaseEngine):
    """Plays a pre-recorded human voice clip if one exists for the phrase."""

    name = "clips"

    def __init__(self):
        self.player = AudioPlayer()

    def _count(self) -> int:
        count = 0
        for lang_dir in CLIPS_DIR.glob("*"):
            if lang_dir.is_dir():
                for ext in ("*.wav", "*.mp3", "*.ogg"):
                    count += len(list(lang_dir.glob(ext)))
        return count

    def available(self) -> bool:
        # Only useful once at least one recording exists.
        return self._count() > 0

    def describe(self) -> str:
        count = self._count()
        if not count:
            return f"no recordings yet (drop wav files in {CLIPS_DIR})"
        return f"recorded clips ({count} files)"

    def clip_for(self, text: str, lang: str):
        base = CLIPS_DIR / lang / slugify(text)
        for ext in (".wav", ".mp3", ".ogg"):
            candidate = base.with_suffix(ext)
            if candidate.exists():
                return candidate
        return None

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        clip = self.clip_for(text, lang)
        if not clip:
            return False
        return self.player.play(str(clip))

    def stop(self) -> None:
        self.player.stop()


class EspeakEngine(BaseEngine):
    """espeak-ng: tiny, offline, pre-installed on Raspberry Pi OS."""

    name = "espeak"

    def __init__(self):
        self.binary = shutil.which("espeak-ng") or shutil.which("espeak")
        self._voices: set[str] | None = None
        self.proc: subprocess.Popen | None = None

    def available(self) -> bool:
        return bool(self.binary)

    def voices(self) -> set[str]:
        if self._voices is None:
            self._voices = set()
            if self.binary:
                try:
                    res = _run([self.binary, "--voices"])
                    for line in res.stdout.decode("utf-8", "replace").splitlines()[1:]:
                        parts = line.split()
                        if len(parts) >= 2:
                            self._voices.add(parts[1].lower())
                except OSError:
                    pass
        return self._voices

    def voice_for(self, lang: str) -> str | None:
        installed = self.voices()
        for candidate in ESPEAK_VOICE_CHAIN.get(lang, [lang]):
            if candidate.lower() in installed:
                return candidate
        return "en-us" if "en-us" in installed else None

    def describe(self) -> str:
        if not self.binary:
            return "espeak-ng (not installed)"
        picks = ", ".join(
            f"{lang}->{self.voice_for(lang) or '?'}" for lang in ("en", "hil", "tl")
        )
        return f"espeak-ng [{picks}]"

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        voice = self.voice_for(lang)
        if not voice:
            return False
        cmd = [
            self.binary,
            "-v", voice,
            "-s", str(int(max(80, min(400, rate)))),
            "-a", str(int(max(0, min(200, volume * 200)))),
            "-p", "45",
            text,
        ]
        try:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
            )
            self.proc.wait()
            return True
        except OSError:
            return False
        finally:
            self.proc = None

    def stop(self) -> None:
        proc = self.proc
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass


class PiperEngine(BaseEngine):
    """Piper neural TTS - better quality, still offline. Models are optional."""

    name = "piper"

    def __init__(self):
        self.binary = shutil.which("piper") or shutil.which("piper-tts")
        self.player = AudioPlayer()

    def model_for(self, lang: str):
        for candidate in (lang, {"hil": "tl", "tl": "tl", "en": "en"}.get(lang, lang)):
            for model in sorted(PIPER_DIR.glob(f"{candidate}*.onnx")):
                return model
        return None

    def available(self) -> bool:
        return bool(self.binary) and any(PIPER_DIR.glob("*.onnx"))

    def describe(self) -> str:
        if not self.binary:
            return "piper (binary not installed)"
        models = [m.name for m in sorted(PIPER_DIR.glob("*.onnx"))]
        return f"piper [{', '.join(models) if models else 'no models in data/piper'}]"

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        model = self.model_for(lang)
        if not model:
            return False
        out = os.path.join(tempfile.gettempdir(), f"{TEMP_PREFIX}_piper.wav")
        # Piper length_scale: >1 is slower. 150 wpm is our neutral reference.
        length_scale = max(0.5, min(2.0, 150.0 / max(60, rate)))
        try:
            proc = subprocess.run(
                [self.binary, "-m", str(model), "-f", out, "--length_scale", f"{length_scale:.2f}"],
                input=text.encode("utf-8"),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
            )
        except OSError:
            return False
        if proc.returncode != 0 or not os.path.exists(out):
            return False
        return self.player.play(out)

    def stop(self) -> None:
        self.player.stop()



#: PowerShell worker that stays alive and speaks one job per stdin line.
#: Started once, so tapping a phrase does not pay process-startup cost.
_SAPI_WORKER = r"""
[Console]::InputEncoding = [Text.Encoding]::UTF8
$v = New-Object -ComObject SAPI.SpVoice
$current = ''
[Console]::Out.WriteLine('READY'); [Console]::Out.Flush()
while ($true) {
    $job = [Console]::In.ReadLine()
    if ($null -eq $job -or $job -eq 'QUIT') { break }
    try {
        $lines = [IO.File]::ReadAllLines($job, [Text.Encoding]::UTF8)
        $v.Rate = [int]$lines[0]
        $v.Volume = [int]$lines[1]
        $want = $lines[2]
        # Enumerating voices costs about a second, so only do it when the
        # language actually changed.
        if ($want -and $want -ne $current) {
            $tok = $v.GetVoices() | Where-Object { $_.GetDescription() -eq $want } |
                   Select-Object -First 1
            if ($tok) { $v.Voice = $tok; $current = $want }
        }
        $text = ($lines[3..($lines.Length - 1)] -join "`n")
        if ($text.Trim()) { $v.Speak($text, 0) | Out-Null }
    } catch { }
    [Console]::Out.WriteLine('DONE'); [Console]::Out.Flush()
}
"""


class SapiEngine(BaseEngine):
    """Windows SAPI driven by a persistent PowerShell helper process.

    Two problems are solved here:

    * pyttsx3 runs SAPI on its own event loop, which does not work from a
      background thread on Windows - say() returns at once and nothing is
      heard.  A separate process has its own main thread and just works.
    * Starting PowerShell per utterance costs about 2.5 seconds, far too slow
      for a communication aid, so one helper is kept alive and fed jobs.

    Stopping is exact: the helper is killed mid-sentence and respawned.
    """

    name = "sapi"

    def __init__(self):
        self.binary = (shutil.which("powershell") or shutil.which("pwsh")) if IS_WINDOWS else None
        self.proc: subprocess.Popen | None = None
        self._voices: list[str] | None = None
        self._lock = threading.Lock()

    def available(self) -> bool:
        return bool(self.binary)

    # ------------------------------------------------------------- voices
    def voices(self) -> list[str]:
        if self._voices is None:
            self._voices = []
            if self.binary:
                try:
                    # SAPI.SpVoice is used rather than System.Speech: the
                    # latter reports names without the language ("Microsoft
                    # Helena Desktop"), so a Spanish voice cannot be told
                    # apart from an English one.
                    res = _run([
                        self.binary, "-NoProfile", "-NonInteractive", "-Command",
                        "(New-Object -ComObject SAPI.SpVoice).GetVoices()"
                        " | ForEach-Object { $_.GetDescription() }",
                    ])
                    self._voices = [line.strip() for line in
                                    res.stdout.decode("utf-8", "replace").splitlines()
                                    if line.strip()]
                except OSError:
                    pass
        return self._voices

    def voice_for(self, lang: str) -> str | None:
        installed = self.voices()
        for needle in SAPI_VOICE_CHAIN.get(lang, ["english"]):
            for voice in installed:
                if needle.lower() in voice.lower():
                    return voice
        return installed[0] if installed else None

    def describe(self) -> str:
        if not self.binary:
            return "Windows SAPI (not available)"
        picks = ", ".join(
            f"{lang}->{(self.voice_for(lang) or '?').replace('Microsoft ', '')}"
            for lang in ("en", "hil", "tl")
        )
        return f"Windows SAPI [{picks}]"

    # ------------------------------------------------------------- helper
    def _ensure_worker(self) -> bool:
        with self._lock:
            if self.proc is not None and self.proc.poll() is None:
                return True
            if not self.binary:
                return False
            encoded = base64.b64encode(_SAPI_WORKER.encode("utf-16-le")).decode("ascii")
            try:
                self.proc = subprocess.Popen(
                    [self.binary, "-NoProfile", "-NonInteractive",
                     "-EncodedCommand", encoded],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW,
                )
            except OSError as exc:
                print(f"[tts] sapi helper failed to start: {exc}")
                self.proc = None
                return False
        ready = self.proc.stdout.readline()
        if not ready:
            self.proc = None
            return False
        return True

    def warmup(self) -> None:
        self._ensure_worker()

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        if not self._ensure_worker():
            return False
        # The job goes through a UTF-8 file, never the command line, so
        # quotes, accents and enye cannot break or inject into the script.
        job = os.path.join(tempfile.gettempdir(), f"{TEMP_PREFIX}_sapi_job.txt")
        sapi_rate = max(-10, min(10, int(round((rate - 200) / 20.0))))
        sapi_volume = max(0, min(100, int(round(volume * 100))))
        try:
            with open(job, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(f"{sapi_rate}\n{sapi_volume}\n{self.voice_for(lang) or ''}\n{text}")
        except OSError:
            return False

        proc = self.proc
        if proc is None or proc.stdin is None:
            return False
        try:
            proc.stdin.write((job + "\n").encode("utf-8"))
            proc.stdin.flush()
        except (OSError, ValueError):
            self.proc = None
            return False
        try:
            reply = proc.stdout.readline()
        except (OSError, ValueError):
            reply = b""
        if not reply:
            # Killed by stop(), or the helper died; it is respawned next time.
            self.proc = None
            return True
        return True

    def stop(self) -> None:
        with self._lock:
            proc, self.proc = self.proc, None
        if proc and proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass


class Pyttsx3Engine(BaseEngine):
    """Local OS voices (SAPI5 / NSSpeechSynthesizer / espeak via driver)."""

    name = "pyttsx3"

    def __init__(self):
        self._engine = None
        self._checked = False
        self._ok = False

    def _probe(self) -> bool:
        if not self._checked:
            self._checked = True
            try:
                import pyttsx3  # noqa: F401

                self._ok = True
            except Exception:
                self._ok = False
        return self._ok

    def available(self) -> bool:
        return self._probe()

    def describe(self) -> str:
        return "pyttsx3 (OS voices)" if self._probe() else "pyttsx3 (not installed)"

    def _get(self):
        """Create the engine lazily, inside the worker thread that uses it."""
        if self._engine is None:
            import pyttsx3

            if IS_WINDOWS:
                try:  # SAPI needs COM initialised on this thread
                    import pythoncom

                    pythoncom.CoInitialize()
                except Exception:
                    pass
            self._engine = pyttsx3.init()
        return self._engine

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        if not self._probe():
            return False
        try:
            engine = self._get()
            engine.setProperty("rate", int(max(80, min(400, rate))))
            engine.setProperty("volume", float(max(0.0, min(1.0, volume))))
            self._select_voice(engine, lang)
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception as exc:
            print(f"[tts] pyttsx3 failed: {exc}")
            self._engine = None
            return False

    def _select_voice(self, engine, lang: str) -> None:
        wanted = {"en": ("english", "en_", "en-"),
                  "tl": ("filipino", "tagalog", "fil", "spanish", "espanol"),
                  "hil": ("filipino", "tagalog", "fil", "spanish", "espanol")}.get(lang, ())
        if not wanted:
            return
        try:
            for voice in engine.getProperty("voices"):
                blob = f"{voice.id} {getattr(voice, 'name', '')}".lower()
                if any(key in blob for key in wanted):
                    engine.setProperty("voice", voice.id)
                    return
        except Exception:
            pass

    def stop(self) -> None:
        try:
            if self._engine is not None:
                self._engine.stop()
        except Exception:
            pass


class GttsEngine(BaseEngine):
    """Google Translate voices. Natural sounding but needs the internet."""

    name = "gtts"
    offline = False

    def __init__(self):
        self.player = AudioPlayer()
        self._checked = False
        self._ok = False

    def _probe(self) -> bool:
        if not self._checked:
            self._checked = True
            try:
                from gtts import gTTS  # noqa: F401

                self._ok = True
            except Exception:
                self._ok = False
        return self._ok

    def available(self) -> bool:
        return self._probe()

    def describe(self) -> str:
        return "gTTS (online)" if self._probe() else "gTTS (not installed)"

    def speak(self, text: str, lang: str, rate: int, volume: float) -> bool:
        if not self._probe():
            return False
        from gtts import gTTS

        code = {"en": "en", "tl": "tl", "hil": "tl"}.get(lang, "en")
        out = os.path.join(tempfile.gettempdir(), f"{TEMP_PREFIX}_gtts.mp3")
        try:
            gTTS(text=text, lang=code, slow=(rate < 130)).save(out)
        except Exception as exc:
            print(f"[tts] gTTS failed: {exc}")
            return False
        return self.player.play(out)

    def stop(self) -> None:
        self.player.stop()


_WARMUP = object()  #: queue sentinel, see TextToSpeech._worker


# ------------------------------------------------------------------ manager
class TextToSpeech:
    """Queued, non-blocking speech so the Tkinter main loop never stalls."""

    ENGINE_ORDER = ("clips", "piper", "espeak", "sapi", "pyttsx3", "gtts")

    def __init__(self, settings, on_state=None):
        self.settings = settings
        self.on_state = on_state  # called with (speaking: bool, text: str)
        self.lexicon = Lexicon()
        self.engines = {
            "clips": ClipEngine(),
            "piper": PiperEngine(),
            "espeak": EspeakEngine(),
            "sapi": SapiEngine(),
            "pyttsx3": Pyttsx3Engine(),
            "gtts": GttsEngine(),
        }
        self._queue: queue.Queue = queue.Queue()
        self._current = None
        self._stop_flag = threading.Event()
        self._thread = threading.Thread(target=self._worker, name="tts", daemon=True)
        self._thread.start()
        self._queue.put(_WARMUP)

    # ------------------------------------------------------------- queries
    def available_engines(self) -> list[str]:
        return [name for name in self.ENGINE_ORDER if self.engines[name].available()]

    def describe_engines(self) -> list[tuple[str, bool, str]]:
        return [
            (name, self.engines[name].available(), self.engines[name].describe())
            for name in self.ENGINE_ORDER
        ]

    def chain_for(self, lang: str, text: str = "") -> list[str]:
        """Engine names to try, in order, for this language."""
        preferred = self.settings.get("tts_engine", "auto")
        if preferred != "auto" and preferred in self.engines:
            chain = [preferred]
            # Still let a human recording win - it is always the best voice.
            if preferred != "clips":
                chain.insert(0, "clips")
        else:
            chain = list(self.ENGINE_ORDER)
        offline_only = self.settings.get("offline_only", True)
        usable = []
        for name in chain:
            engine = self.engines[name]
            if not engine.available():
                continue
            if offline_only and not engine.offline:
                continue
            if name == "clips" and text and not engine.clip_for(text, lang):
                continue
            usable.append(name)
        return usable

    def has_clip(self, text: str, lang: str) -> bool:
        return self.engines["clips"].clip_for(text, lang) is not None

    # ------------------------------------------------------------- commands
    def speak(self, text: str, lang: str) -> None:
        text = (text or "").strip()
        if not text:
            return
        self._queue.put((text, lang))

    def stop(self) -> None:
        """Drop everything queued and silence the current utterance."""
        self._stop_flag.set()
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        for engine in self.engines.values():
            try:
                engine.stop()
            except Exception:
                pass
        # Stopping may have killed a helper process; rebuild it on the worker
        # thread so the next phrase is not delayed by a cold start.
        self._queue.put(_WARMUP)

    def shutdown(self) -> None:
        self.stop()
        self._queue.put(None)

    # --------------------------------------------------------------- worker
    def _worker(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                self._queue.task_done()
                return
            if item is _WARMUP:
                for name in self.chain_for(self.settings.get("language", "en")):
                    try:
                        self.engines[name].warmup()
                    except Exception:
                        pass
                self._queue.task_done()
                continue
            text, lang = item
            self._stop_flag.clear()
            self._notify(True, text)
            try:
                self._speak_now(text, lang)
            except Exception as exc:
                print(f"[tts] error: {exc}")
            finally:
                self._notify(False, text)
                self._queue.task_done()

    def _speak_now(self, text: str, lang: str) -> None:
        rate = int(self.settings.get("tts_rate", 150))
        volume = float(self.settings.get("tts_volume", 1.0))
        for name in self.chain_for(lang, text):
            if self._stop_flag.is_set():
                return
            engine = self.engines[name]
            payload = text if name == "clips" else self.lexicon.apply(text, lang)
            self._current = engine
            try:
                if engine.speak(payload, lang, rate, volume):
                    return
            except Exception as exc:
                print(f"[tts] {name} failed: {exc}")
            finally:
                self._current = None
        print("[tts] no engine could speak; install espeak-ng or pyttsx3")

    def _notify(self, speaking: bool, text: str) -> None:
        if self.on_state:
            try:
                self.on_state(speaking, text)
            except Exception:
                pass
