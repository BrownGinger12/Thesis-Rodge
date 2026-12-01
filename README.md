# Tingog — Trilingual Communication Aid

A Python/Tkinter speech application for a **Raspberry Pi with a 7-inch (800×480)
touchscreen**. It speaks and listens in **English, Hiligaynon and Tagalog**, and
everything is reachable by finger — no mouse, no physical keyboard.

*Tingog* is Hiligaynon for "voice". The name lives in `APP_NAME` in
`app/config.py`; everything else follows from it.

## What it does

| Feature | Where | Notes |
|---|---|---|
| **Trilingual** | EN / HIL / TL buttons in the header | Switches the language that is **spoken** and shown on the phrase tiles. Menus stay in English by default — Settings → *Interface language* can make them follow instead |
| **Text to speech** | Everywhere | Queued on a worker thread, so the screen never freezes while speaking |
| **Speech to text** | *Listen* tab | One big microphone button; result can be spoken back, edited or saved |
| **On-screen keyboard** | *Keyboard* tab | Full QWERTY sized for fingers, with `ng`, `ñ`, the hyphen and accented vowels |
| **Custom phrases** | *Keyboard* → Save, or *Phrases* → New | Stored per language, in your own categories, in `data/phrases.json` |

96 ready-made phrases ship in 8 categories (quick replies, needs, greetings,
feelings, health, food, people, places) — each one written in all three
languages.

## Quick start

### Raspberry Pi

```bash
git clone <your-repo> tingog && cd tingog
chmod +x install_pi.sh
./install_pi.sh          # apt + pip packages, offline models, autostart
python3 main.py
```

### Windows / macOS (for development)

```bash
pip install -r requirements.txt
python tools/fetch_models.py     # offline recognition models, ~360 MB
python main.py --windowed
```

### Command line

```
python main.py                 fullscreen (the normal way to run it on the Pi)
python main.py --windowed      800×480 window
python main.py --kiosk         fullscreen, cursor hidden, no exit button
python main.py --lang hil      start in Hiligaynon
python main.py --check         report which speech engines are installed
```

`Esc` / `F11` toggle fullscreen, `Ctrl+Q` quits.

**Run `python main.py --check` first.** It prints exactly which engines, voices,
microphones and models were found, and which one each language will use. It is
the fastest way to diagnose a silent or deaf device.

## Running offline

**The app is offline by default and makes no network connection at all.** That
matters for a demo on venue Wi-Fi, and for the privacy section of a thesis:
nothing leaves the device.

| Function | Offline engine used |
|---|---|
| Speech output, all three languages | `espeak-ng` on the Pi, built-in SAPI on Windows, Piper or recorded clips if present |
| Speech input, English | `vosk` with the model in `data/models/vosk-en` |
| Speech input, Tagalog and Hiligaynon | `faster-whisper` |

Speech **output** is offline out of the box. Speech **input** needs weights
downloaded once:

```bash
python tools/fetch_models.py --only en     # Vosk English, 40 MB
python tools/fetch_models.py --whisper     # Whisper, for Tagalog/Hiligaynon
python tools/fetch_models.py --list        # sizes and licences, no download
```

### Why two different engines

| | Engine | Why |
|---|---|---|
| English | Vosk small | 40 MB, fast enough to feel instant on a Pi |
| Tagalog | Whisper | Whisper supports Tagalog directly and is more accurate |
| Hiligaynon | Whisper, asked for Tagalog | No engine has a Hiligaynon model; Tagalog is the closest, and phrase snapping corrects the rest |

Vosk *does* publish a Filipino model (`vosk-model-tl-ph-generic-0.6`, by
feddybear) and the app will use it if you place it in `data/models/vosk-tl`.
It was not used here for three reasons: it is 314 MB, the only host serves it
at about 15 KB/s (roughly six hours), and it is **CC-BY-NC-SA 4.0**, which
requires attribution and forbids commercial use. Whisper downloads in minutes
from a fast CDN and is MIT-licensed. If you do install it, Vosk takes priority
for Tagalog automatically and is much lighter on a Pi — credit feddybear if so.

### Whisper model size

Set in Settings → *Speech input*, or with `TINGOG_WHISPER_MODEL`. Bigger is
more accurate and slower; this matters far more on a Pi than on a desktop.

| Size | Download | Notes |
|---|---|---|
| `tiny` | ~75 MB | fastest; usable on a Pi 4, weakest accuracy |
| `base` | ~145 MB | the usual compromise on a Raspberry Pi |
| `small` | ~480 MB | the default here; best accuracy, slowest |

**Benchmark it on your actual Pi before committing to a size** — CPU speed
there is very different from a desktop, and a communication aid that takes
ten seconds to understand a sentence is not usable in conversation.

**The guarantee is enforced, not just documented.** Settings → *Speech input* →
*Offline only* is on by default, and while it is on the app refuses to use any
engine that would send audio or text off the device — it will report that it
cannot hear you rather than quietly falling back to Google. Turn it off only
if you deliberately want the online engines.

Confirm the state of any given machine with:

```
python main.py --check
```

which ends with a plain verdict — `runs fully offline`, or `needs the
internet` naming exactly which language uses which online service.

## How the three languages are handled

This is the honest part, and it matters for a thesis write-up.

English and Tagalog are supported by off-the-shelf engines. **Hiligaynon is
not** — no mainstream TTS voice or speech-recognition model exists for it. The
app deals with that explicitly rather than pretending otherwise:

| | English | Tagalog | Hiligaynon |
|---|---|---|---|
| **Speech output** | espeak-ng `en-us`, Piper, or OS voice | espeak-ng `tl`/`fil`, else Spanish phonology; gTTS `tl` is the most natural | recorded clips first; otherwise synthesised with the nearest available phonology (Tagalog → Spanish → Indonesian) plus a pronunciation lexicon |
| **Speech input** | Vosk / Whisper / Google `en-US` | Vosk / Whisper `tl` / Google `fil-PH` | recognised with the Filipino model, then snapped to the closest phrase on the board |

Three mechanisms make Hiligaynon usable:

1. **Recorded clips.** Drop a `.wav` of a native speaker into
   `data/clips/hil/` and the app plays it instead of any synthesiser. This gives
   genuinely correct Hiligaynon output. Record them with the included helper:

   ```bash
   python tools/record_clips.py --lang hil --missing-only
   ```

   Clips are matched by a slug of the phrase text (`Ginagutom ako` →
   `ginagutom-ako.wav`), so you can also record them any way you like and just
   name the files accordingly. Tiles that have a recording are labelled
   *recorded voice* on the board.

2. **Pronunciation lexicon.** `data/lexicon.json` rewrites words before
   synthesis, mainly for the glottal-stop hyphen Hiligaynon uses (`gab-i` →
   `gabi`, `kan-on` → `kanon`). Edit it freely; it is created on first run.

3. **Phrase snapping.** After recognition, the result is compared against every
   phrase on the board for that language and replaced by the exact phrase when
   it is clearly a near miss (`ginagutom aku` → `Ginagutom ako`). Two tests
   must both pass: the whole string scores at least 0.72 similarity, **and** no
   single word is badly wrong — with equal word counts every word must score
   at least 0.55, otherwise the whole string must reach 0.85. The second test
   matters because a high overall score can hide one completely wrong word
   (`testing thank you` scores 0.76 against *Enough, thank you*), and for a
   communication aid saying the wrong phrase is worse than saying a garbled
   one. Anything below the thresholds is left exactly as recognised. The
   *Listen* screen shows the raw text in brackets whenever it corrected
   something, and the behaviour can be switched off in Settings.

## Speech engines

The app probes what is installed at startup and picks the best available
option per language; nothing is hard-coded to one back end.

**Output** (highest priority first)

| Engine | Offline | Install |
|---|---|---|
| `clips` — human recordings | yes | drop files in `data/clips/<lang>/` |
| `piper` — neural voices | yes | `pip install piper-tts`, models in `data/piper/*.onnx` |
| `espeak` — espeak-ng | yes | `sudo apt install espeak-ng` *(the Pi default)* |
| `sapi` — Windows SAPI | yes | built in on Windows *(the Windows default)* |
| `pyttsx3` — OS voices | yes | `pip install pyttsx3` *(fallback)* |
| `gtts` — Google Translate | **no** | `pip install gTTS` |

**Input**

| Engine | Offline | Install |
|---|---|---|
| `vosk` | yes | `pip install vosk`, then `python tools/fetch_models.py` *(the default)* |
| `whisper` | yes | `pip install faster-whisper`, then `python tools/fetch_models.py --whisper` *(the default for Tagalog and Hiligaynon)* |
| `google` | **no** | included with `SpeechRecognition`; needs `flac` on Linux. Blocked while *Offline only* is on |

Settings → *Speech output* / *Speech input* lets you pin a specific engine
instead of automatic selection, and lists what was detected.

For a demo that must work without Wi-Fi, this is already the default:
**espeak-ng + Vosk**. For the most natural Tagalog, install **gTTS**, turn
*Offline only* off, and accept the internet dependency.

## Using the app

**Phrases** — tap a category chip, tap a tile, it speaks. Tiles show the other
two languages underneath in small text (switchable in Settings), which doubles
as a translation reference. *New phrase* opens the editor; *Edit* turns the
board into edit mode where tapping a tile opens it for changes.

**Keyboard** — type anything and tap *Speak*. *Save as phrase* carries the text
into the editor so it joins the board permanently. Double-tap `⇧` for caps lock,
`?123` reaches digits, punctuation and accented vowels.

**Listen** — tap the big button, speak, and the transcript appears. From there
you can speak it back (useful for interpreting between two people), send it to
the keyboard for editing, or save it as a phrase.

**Settings** — spoken language, interface language, fullscreen, cursor, text size (0.8× – 1.6×, applied
immediately), speaking speed and volume, engine choice, microphone selection,
and a diagnostic list of everything detected.

## Notes on the Windows speech path

`pyttsx3` drives SAPI with its own event loop, which does not work when
called from a worker thread: `say()` returns immediately and nothing is
heard, with no error raised. Because the app must keep the UI responsive
while speaking, it speaks from a thread, so a dedicated `sapi` engine is used
on Windows instead. It keeps one PowerShell helper process alive and feeds it
one job per phrase, which avoids paying ~2.5 s of process startup per tap and
makes the Stop button exact — the helper is killed mid-sentence and respawned.

Windows ships no Filipino voice, so Tagalog and Hiligaynon select a Spanish
voice when one is installed: its vowels and syllable timing are much closer to
Filipino languages than an English voice is. `--check` prints the voice chosen
for each language.

## Project layout

```
main.py                    entry point and command-line flags
install_pi.sh              Raspberry Pi setup
requirements.txt
app/
  config.py                paths, constants, settings persistence
  i18n.py                  interface strings in all three languages
  default_phrases.py       the 96 seed phrases
  phrases.py               phrase board storage and history
  tts.py                   speech output: engines, lexicon, audio playback
  stt.py                   speech input: capture, recognisers, phrase snapping
  diagnostics.py           the --check report
  ui/
    app_window.py          main window, navigation rail, view switching
    theme.py               colours and fonts for 800×480
    widgets.py             touch button, drag-scroll areas, tiles, toast, dialog
    keyboard.py            on-screen keyboard
    view_phrases.py        phrase board
    view_keyboard.py       typing screen
    view_listen.py         speech-to-text screen
    view_editor.py         add/edit a phrase in three languages
    view_settings.py       settings and diagnostics
tools/record_clips.py      record human voice clips for phrases
pi/                        .desktop autostart entry and hardware notes
data/                      created on first run (settings, phrases, clips, models)
```

`data/` holds everything the user changes. Deleting `data/phrases.json`
restores the original 96 phrases; deleting `data/settings.json` restores
defaults.

## Touchscreen design choices

- Every control is at least ~44 px tall; phrase tiles are ~96 px.
- No hover, right-click or double-click is required anywhere (double-tap on
  `⇧` is an optional shortcut, not the only way to capitalise).
- Lists scroll by dragging a finger across them, and a drag that starts on a
  tile scrolls instead of firing the tile.
- Speech runs on a background thread, so a long sentence never freezes the UI.
- A red **Stop** button is permanently in the navigation rail.
- Status messages appear at the top, never over the keyboard.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `tkinter is not available` | `sudo apt install python3-tk` |
| No sound at all | `python main.py --check`; install `espeak-ng`; check `raspi-config` audio output; test with `speaker-test -t wav -c 2` |
| Sound on HDMI instead of the speaker | `sudo raspi-config` → System → Audio |
| `No microphone found` | `arecord -l` to confirm the USB mic is seen; pick it in Settings → Microphone |
| Google recognition fails on Linux | `sudo apt install flac` |
| *No recogniser installed* on the Listen screen | the offline weights are missing: `python tools/fetch_models.py --only en` and `--whisper`. `--check` names which languages have none |
| Tagalog recognition is very slow on the Pi | use a smaller Whisper model: Settings → *Whisper model size* → `base` or `tiny` |
| I want to use Google recognition | Settings → Speech input → turn *Offline only* off |
| Recognition always times out | raise *Listen timeout* in Settings, and move the mic closer — the Pi calibrates for background noise for 0.4 s before each recording |
| Tagalog sounds wrong | your espeak-ng build may have no `tl` voice and is falling back to Spanish; `--check` shows the voice chosen. Install gTTS for better Tagalog |
| Text too small on the panel | Settings → Text size |
| Menus switch language when I only wanted the speech to | Settings → *Interface language* → *Always English* (the default) |
| No sound on Windows | the `sapi` engine should be listed by `--check`. pyttsx3 alone is not enough: its event loop does not work from a background thread, so it reports success while staying silent |

## Limitations

- Free-form Hiligaynon **dictation** is not solved here, and cannot be with
  current off-the-shelf models. Hiligaynon input is reliable for phrases that
  are on the board and unreliable for anything else.
- Synthesised Hiligaynon has a Tagalog or Spanish accent. Recorded clips are
  the only way to get it right, which is why the recorder tool is included.
- Vosk is less accurate than Whisper or Google, which is the price of running
  offline. If accuracy matters more than privacy for a particular experiment,
  turn *Offline only* off and compare — `--check` will then show which online
  service each language falls back to.
