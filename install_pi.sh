#!/usr/bin/env bash
# Set up Tingog on Raspberry Pi OS (Bookworm or newer).
#   chmod +x install_pi.sh && ./install_pi.sh
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=python3

echo "==> Installing system packages"
sudo apt-get update
sudo apt-get install -y \
    python3-tk          `# the GUI toolkit` \
    python3-pip \
    python3-venv \
    espeak-ng           `# offline speech synthesis` \
    alsa-utils          `# aplay / arecord` \
    mpg123              `# mp3 playback for gTTS and recorded clips` \
    flac                `# required by SpeechRecognition for the Google backend` \
    portaudio19-dev     `# build dependency for PyAudio` \
    python3-pyaudio     `# microphone access` \
    fonts-dejavu

echo "==> Installing Python packages"
PIP_FLAGS=""
if $PY -m pip install --help 2>/dev/null | grep -q -- "--break-system-packages"; then
    # Bookworm marks the system Python as externally managed.
    PIP_FLAGS="--break-system-packages"
fi
$PY -m pip install $PIP_FLAGS -r "$HERE/requirements.txt"

echo "==> Offline speech-recognition models"
$PY "$HERE/tools/fetch_models.py" --list
read -r -p "Download the Vosk English model now? 40MB [y/N] " REPLY
if [[ "${REPLY:-}" =~ ^[Yy]$ ]]; then
    $PY "$HERE/tools/fetch_models.py" --only en
fi

echo
echo "Tagalog and Hiligaynon recognition uses faster-whisper."
echo "On a Raspberry Pi the 'base' model is the usual compromise; 'small' is"
echo "more accurate but noticeably slower."
read -r -p "Download a Whisper model now? [tiny/base/small/N] " WSIZE
case "${WSIZE:-n}" in
    tiny|base|small|medium) $PY "$HERE/tools/fetch_models.py" --whisper "$WSIZE" ;;
    *) echo "Skipped. Run later: python3 tools/fetch_models.py --whisper base" ;;
esac

cat <<'NOTE'

==> Optional extras
  Nicer offline voices:
     pip3 install piper-tts --break-system-packages
     # put the .onnx voice files in data/piper/ named en*.onnx, tl*.onnx

  Online Google voices (needs internet, better Tagalog prosody):
     pip3 install gTTS --break-system-packages

NOTE

echo "==> Checking the installation"
$PY "$HERE/main.py" --check || true

read -r -p "Start Tingog automatically when the desktop loads? [y/N] " REPLY
if [[ "${REPLY:-}" =~ ^[Yy]$ ]]; then
    mkdir -p "$HOME/.config/autostart"
    sed "s|__DIR__|$HERE|g" "$HERE/pi/tingog.desktop" \
        > "$HOME/.config/autostart/tingog.desktop"
    echo "Autostart entry written to $HOME/.config/autostart/hambal.desktop"
fi

echo
echo "Done.  Run it with:  python3 $HERE/main.py"
echo "Development window:  python3 $HERE/main.py --windowed"
