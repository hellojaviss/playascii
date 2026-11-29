# playascii

Play any video file as a **live ASCII / pixel-glyph animation inside your terminal**.
No video file is produced — ffmpeg decodes the MP4, each frame is shrunk to the size of
your terminal, mapped to glyphs + colour, and painted straight to stdout at the video's
frame rate.

```
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#*=:-#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%+-.:-=::#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%%%#+++++*#%%%%%%%%%%%%%%%%%%%%%%%%%%%#+*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#=::-+++++::#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%%#=+#####*++%%%%%%%%%%%%%%%%%%%%%%%%%%::::-+#%%%%%%%%%%%%%%%%%%%##****+++**=.:=+++++++=.-%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
%%%%%%%%%#=*########*=#%%%%%%%%%%%%%%%%%%%%%%%+.=++=-:-+#%%%%%%%#*+=--::::::---------=++++++++++-.*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#%%%%%##%=*###****###+=%%%%%%%%%%%%%%%%%%%%%%%::++++++=:.=**+=::::-===+++++++++++++++++++++++++++:=%#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
+=+*+++++-+##**+****##++=*%%%%%%%%%%%%%%%%%%%*.-++++++++=-::-==+=-::-==+++++++++++++++++++++++++++++::+#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
###*=+####***++++****####+=####%%%%%%%%%%%%%%+.=++++++++++++++=:.=##*=-::--==+++++++++++++++++++++==-==:-*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
**###**#*****++++********#==**+++*%%%%%%%%%%%=.=+++++++++++=-.:+%%%%%%%%#*+=-::::-------------::::-=+#%%+:-#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
****##***+++++*+++**++++**#######+=#%%%%%%%%*::+++++++++=-.:=#%%%%%%%%%%%%%%%%%##**+++++++++**##%%%%%%%%%%=.+%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
**++*****++++**+++***++++********#*-#%%%%%#-.-++++==-:::-+#%%%%%%%%%%%%%%%%%%*+#%%%%%%%%%%%%%%%%%%%%%%%%%%%*.=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
*++++*****+++**++===++++++***++++*#+=++++-.-+:::::-=+*#%%%%%%%%%%%%%%%%%%%%%%%##%%%%%%%%%%%%%%%%%%%%%%%%%%%%#:-%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
+++++++**+++++++++++-+*++++**+++++*#-*##+.=%%%%%%%%%%%%*+%%%%%%%%%%%%%%%%%%%#==++=-+%%%%%%%%%%%%%%%%%%%%%%%%%#.=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
++++++**++++++++++++==**++++*++++++****+.-%%%%%%%%%%%%%*#%%%%%%%%%%%%%%%%%%#:-%%%%=.-%%%%%%%%%%%%%%%%%%%%%%%%%+.*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
++++++**++++++++++++*+*****++++++++***+::%%%%%%%%%%%%#+===+#%%%%%%%%%%%%%%%*..:----:.#%%%%%%%%%%%%%%%%%%%%%%%%#.=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
*+++++++++++++++++++*******+++++++++++-.*%%%%%%%%%%%=:*%%#:.*%%%%%%%%%%%%%%%=.-+++:.=%%%%%%%%%%%%%%%%%%%%%%%%%%-:%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
+++++++++++++++++++++*****++++++++++*+.-%%%%%%%%%%%%.:+*=::.=%%%%%%%%%%%%%%%%#+===+#%%%%%%########%%%%%%%%%%%%%+.*%%%%%%%%%%%%%%%%%%%%%%%%%%%#
+++++++++++++++++++++==+**++++++++++*-.+%%%%%%%%%%%%=.-=++=.*%%%%%%#%%%%%%%%%%%%%%%%%%%#*-*=:*:+*=##%%%%%%%%%%%#.+%%%%%%%%%%%%%%%%%%%%%%%%%*=+
******+++++++++++++++++-+***+++++++++:.#%%%%%%%%%%%%%*=-:-+#%%%%%%*.-%%%#+%%%%%%%%%%%%##:=*.*--#-+##%%%%%%%%%%%#.+%%%%%%%%%%%%%%%%%%%%%%%%++##
********++++++++++++++++=**++++++++++..%%%%%%%%%%%%%%%%%%%%%%%%=++-...--:+%%%%%%%%%%%%##*#*+#*#####%%%%%%%%%%%%#.+%####%%%%%%%%%%%%%%%%%%+=###
*******++++++++++++++++++++++++++++++..%%%%%%%##*+#+#*#%%%%%%%%#+.:-:+=--%%%%%%%%%%%%%%%#########%%%%%%%%%%%%%%*.=++**+++*%%%%%%%%%%*++++-+***
*******++++++++++++++++++++++++++++++:.#%%%%%*:*:+=-*:*#%%%%%%%%%=-*###-=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%=.******##+=#%%%%%%+=*#####*#*+
+++***++++++++**+++++++++++++++++++++=.+%%%%#+=+-#+*#*#%%%%%%%%%%%*====+%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#.-++++++****=+++++=+###*******+
+*****++++++++++++++++++++++++++++++++::%%%%%%#######%%%%%%%%%%%%%%#===#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%-.+++++++++**#*####*+*#*++++++++
+********++++++++++++++++++++*******++=.=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#*.=++++++*****#*********+++++++++
++*******+++++++++++***+++++********+++-.+%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%+#%#.=++++++*********+++++++*+++===+++
+++*****====++++++++****************++++-.+%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%+#%%=:+=::--.=++******+++++++++++++=++++++
+******+++++==+++++++*************+++++++-.=%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%=.--:-=+++++-:++++++++++++++++++++++++++++
*******+++++++-++++++****+*******++++++++++::*%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%=.=+++=--:-+++:-+++++++++++++++++++====++++
+***++++++++++==+++++************+++++=+++++=::+#%%%%%%%%%%%%%%%%%%%%%%%%%%#####%%%%%%%%%%%%%%%%%#*:-++:--=+==--+=.+++++++++++++++++=-++++++++
++++++++++++++==++++++**********++++++--+++++++:.:#%%%%%%%%%%%%%%%%%%#+=:..::--::--=*%%%%%%%%#+-:--=++++=-::-=++-::++++++++++++++++=-+++++++++
*+++++++******====+++***********++++++++**+++++=.*%%-+%%%%%%%%%%%%#+-::-====--::-===-:=##*=-:-==--=+++++=+++=-:-=-:++++++++++++++++-+++++++***
++++++++*******+++-++*********+++++++*****++++++.+%%=.==-------==-:-++++++++++++=-:-=-:.:-=+++::++-.-:::--:.-=:=+++*+++++++++++==++=+++++++***
+++++++++******++++-++*+++***+++***++******+++++.+%%#..:::::::::-++++++++++++++++++--=+++++++=.*%%%-.*%#=.-:++++++++++++++++++-+****+++++++***
++++++++*******++++-+**************+==+*******=:.+%%%-:+++++++++++++++++++++=--=+++++++++++=-:.=%%%%#%%%-:+++++++++++++++++++++*****+++++++***
++++++++******++++++++***************+=+*****=...+%%%::++++++++++++++++=----=++=-++++++=-:.=#%=.=%%%%%*-.++++++++++++++++++++++*****+++**+++**
+++++++++++***++++++++***************+++****+:.+::++-:=+++++++++===----=++=---==+=++++::==.*%%%#=:---::-.=++****+++++++++++++*************+++*
++++++++++****+++++++********++*****+++++***=.=++=--=+=:++++++-....:==---==+=----=++++::+-.#%%%%%%#*#%%#.:++****+++++++++*+++*****************
++++++**********+++++*********+++++++++*****-.++++++++=.-+=---.......=++=---=+++++++++.-=:-%%%%%%%%%%%%%-.+++*+=---=++++++++++****++++++++*+++
 > hachiware.mp4  00:15.9/01:23.0  142x40  30fps  [r] replay  [q] quit                                                                    
```

## Requirements

* Linux or macOS (the player uses POSIX termios; Windows is not supported)
* Python 3.9+
* `numpy`
* an `ffmpeg` binary — either on your `PATH` (`sudo apt install ffmpeg`) **or** the
  bundled one from `pip install imageio-ffmpeg`
* optional: an audio player for the soundtrack — `pw-play` (PipeWire), `paplay`
  (PulseAudio) or `aplay` (ALSA). Without one, playback is silent.

Clone the repository and navigate into the project folder:

```bash
git clone https://github.com/hellojaviss/playascii.git
cd playascii
```

Set up a python virtualenv:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the program with the provided sample video or with your own video file:

```bash
.venv/bin/python playascii.py hachiware.mp4
```

## Usage

```bash
# just play it
.venv/bin/python playascii.py hachiware.mp4

# full-colour glyphs with a retro dither texture (closest to the reference reel)
.venv/bin/python playascii.py hachiware.mp4 --color truecolor --dither 0.8 --gamma 0.9

# block characters instead of ASCII
.venv/bin/python playascii.py hachiware.mp4 --chars blocks

# plain text, no colour, 15 fps, looping
.venv/bin/python playascii.py hachiware.mp4 --mono --fps 15 --loop

# soundtrack on, but quieter; or muted
.venv/bin/python playascii.py hachiware.mp4 --volume 0.4
.venv/bin/python playascii.py chachiwarelip.mp4 --no-audio

# a 4-second excerpt, 120 columns wide
.venv/bin/python playascii.py hachiware.mp4 --start 2 --end 6 -w 120

# portrait clip on a landscape terminal: crop to fill the screen
.venv/bin/python playascii.py hachiware.mp4 --fill
```

### Keys

| key | action |
| --- | --- |
| `q` / `Esc` | quit |
| `space` | pause / resume (pauses the audio too) |
| `r` | replay from the start — while paused, or at the end-of-clip prompt |

### Options

| option | default | meaning |
| --- | --- | --- |
| `-w, --width` | terminal width | max columns; rows are derived from the video's aspect ratio |
| `--fps` | source fps, capped at 30 | playback rate |
| `--chars` | `" .:-=+*#%@"` | glyph ramp, darkest → brightest. Preset names work too: `default`, `blocks` (= `" ░▒▓█"`) |
| `--color` | `256` | `256` (xterm palette), `truecolor`, or `mono` |
| `--mono` | — | shorthand for `--color mono` |
| `--gamma` | `1.0` | `<1` brightens, `>1` darkens |
| `--dither` | `0.0` | ordered (Bayer) dithering strength, 0–1; try `0.7` |
| `--invert` | off | flip the ramp (for light-background terminals) |
| `--cell-aspect` | `0.5` | character width ÷ height; `0.5` suits most monospace fonts |
| `--start` / `--end` | — | playback window in seconds |
| `--fill` | off | crop the video to fill the whole terminal instead of fitting inside it |
| `--no-audio` | off | mute the video's audio track |
| `--volume` | `1.0` | audio volume, `0`–`2` |
| `--loop` | off | loop forever |
| `--exit-on-end` | off | exit as soon as the clip ends instead of offering replay / quit |
| `--no-status` | — | hide the bottom status bar |
| `--no-altscreen` | — | draw in the normal screen buffer instead of the alternate one |

## Tips

* **Everything looks dark / washed out** → adjust `--gamma 0.7` (dark video) or
  `--gamma 1.3` (bright video).
* **Image looks stretched** → your font is not 1:2. Try `--cell-aspect 0.45` or `0.55`.
* **Colours look wrong** → your terminal may not support 256 colours; try
  `--color truecolor` or `--mono`.
* **`ffmpeg not found`** → install ffmpeg, or `pip install imageio-ffmpeg`, or point
  `PLAYASCII_FFMPEG=/path/to/ffmpeg` at a binary.
* **No sound** → check `pw-play`/`paplay`/`aplay` exists and your audio server runs.
  `PLAYASCII_AUDIO_SINK="mpv --no-video -"` overrides the player (anything that accepts
  raw s16le stereo PCM on stdin), and `--no-audio` silences the warning.
* Recording the output: `script -q -c ".venv/bin/python playascii.py clip.mp4" out.txt`
  captures the ANSI stream, which can then be replayed with `cat out.txt`.
