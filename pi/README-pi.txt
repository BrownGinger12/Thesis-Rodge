Raspberry Pi 7" touchscreen notes
=================================

Display
  The official 7" DSI panel is 800x480 and needs no configuration. If the
  app opens at the wrong size, force the mode in /boot/firmware/config.txt:

      hdmi_group=2
      hdmi_mode=87
      hdmi_cvt=800 480 60 6 0 0 0

  Rotate the screen (Pi OS Bookworm, Wayland):
      Preferences > Screen Configuration, or
      wlr-randr --output DSI-1 --transform 180

  If the touch coordinates are rotated too, add to /boot/firmware/cmdline.txt:
      video=DSI-1:800x480@60,rotate=180

Audio
  Pick the output device:        sudo raspi-config  >  System  >  Audio
  Test the speaker:              speaker-test -t wav -c 2
  Test espeak-ng:                espeak-ng -v en-us "hello"
  List microphones:              arecord -l
  Test the microphone:           arecord -d 5 -f cd test.wav && aplay test.wav

  A USB microphone or a USB sound card with a mic input is required; the Pi
  has no microphone input of its own.

Running
  python3 main.py --kiosk     fullscreen, no cursor, no exit button
  python3 main.py --windowed  windowed, for development
  python3 main.py --check     report which speech engines are installed

  Escape or F11 leaves fullscreen.  Ctrl+Q quits.

Autostart
  ./install_pi.sh offers to install pi/hambal.desktop into
  ~/.config/autostart/.  Edit that file to change the launch flags.
