#!/usr/bin/env python3
"""
playascii - play a video file as a live ASCII / pixel-glyph animation in your terminal.

No video file is written: every frame is decoded by ffmpeg, shrunk to the size of
your terminal, converted to glyphs + colour, and painted straight to stdout.

Examples
--------
    python playascii.py clip.mp4
    python playascii.py clip.mp4 --color truecolor --dither 0.8
    python playascii.py clip.mp4 --chars blocks -w 100
    python playascii.py clip.mp4 --mono --fps 15 --loop

Keys: q / Esc = quit, space = pause, r = replay from start (while paused).
"""

from __future__ import annotations

import argparse
import os
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import time

try:
    import numpy as np
except ImportError:  # pragma: no cover
    sys.exit(
        "error: numpy is required.\n"
        "  use the project venv:  .venv/bin/python playascii.py video.mp4\n"
        "  or install it:         pip install numpy"
    )

DEFAULT_RAMP = " .:-=+*#%@"
BLOCK_RAMP = " ░▒▓█"
RAMP_PRESETS = {"default": DEFAULT_RAMP, "blocks": BLOCK_RAMP}

# 8x8 ordered (Bayer) dither matrix, values in [-0.5, 0.5).
_BAYER8 = (
    np.array(
        [
            [0, 32, 8, 40, 2, 34, 10, 42],
            [48, 16, 56, 24, 50, 18, 58, 26],
            [12, 44, 4, 36, 14, 46, 6, 38],
            [60, 28, 52, 20, 62, 30, 54, 22],
            [3, 35, 11, 43, 1, 33, 9, 41],
            [51, 19, 59, 27, 49, 17, 57, 25],
            [15, 47, 7, 39, 13, 45, 5, 37],
            [63, 31, 55, 23, 61, 29, 53, 21],
        ],
        dtype=np.float32,
    )
    + 0.5
) / 64.0 - 0.5

_RESET = "\x1b[0m"
_HOME = "\x1b[H"
_EL = "\x1b[K"
_HIDE_CURSOR = "\x1b[?25l"
_SHOW_CURSOR = "\x1b[?25h"
_ALT_ON = "\x1b[?1049h"
_ALT_OFF = "\x1b[?1049l"
_DIM = "\x1b[2m"

_PFX256 = [f"\x1b[38;5;{i}m" for i in range(256)]


# --------------------------------------------------------------------------- #
# ffmpeg
# --------------------------------------------------------------------------- #

def find_ffmpeg() -> str:
    """Locate an ffmpeg binary: $PLAYASCII_FFMPEG, PATH, then imageio-ffmpeg."""
    env = os.environ.get("PLAYASCII_FFMPEG") or os.environ.get("ASCIIPLAY_FFMPEG")
    if env and os.path.isfile(env):
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # optional dependency

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    sys.exit(
        "error: ffmpeg not found.\n"
        "  install it with your package manager (e.g. `sudo apt install ffmpeg`)\n"
        "  or `pip install imageio-ffmpeg`, or set PLAYASCII_FFMPEG=/path/to/ffmpeg"
    )


def probe(ffmpeg: str, path: str) -> dict:
    """Read width/height/fps/duration from ffmpeg's banner."""
    err = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", path],
        capture_output=True,
        text=True,
        errors="replace",
    ).stderr

    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    duration = (
        int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None
    )

    width = height = None
    for line in err.splitlines():
        if "Stream #" not in line or "Video:" not in line:
            continue
        m = re.search(r"[ ,](\d{2,5})x(\d{2,5})[ ,\[]", line)
        if m:
            width, height = int(m.group(1)), int(m.group(2))
            break
    if not width:
        sys.exit(f"error: no video stream found in {path!r}")

    has_audio = any(
        "Stream #" in line and "Audio:" in line for line in err.splitlines()
    )

    m = re.search(r"([\d.]+)\s*fps", err) or re.search(r"([\d.]+)\s*tbr", err)
    fps = float(m.group(1)) if m else 30.0
    if not 1.0 <= fps <= 240.0:
        fps = 30.0

    # Phone videos are often stored landscape + a rotation matrix.
    m = re.search(r"rotation of\s*(-?[\d.]+)\s*degrees", err)
    if m and round(abs(float(m.group(1)))) % 180 == 90:
        width, height = height, width

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "duration": duration,
        "has_audio": has_audio,
    }


def frame_stream(
    ffmpeg: str,
    path: str,
    cols: int,
    rows: int,
    fps: float,
    start: float = 0.0,
    end: float | None = None,
    fill: bool = False,
):
    """Yield (rows, cols, 3) uint8 RGB frames, already scaled to the cell grid."""
    cmd = [ffmpeg, "-v", "error", "-nostdin"]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if end is not None and end > start:
        cmd += ["-t", f"{end - start:.3f}"]
    if fill:
        vf = (
            f"fps={fps:g},"
            f"scale={cols}:{rows}:force_original_aspect_ratio=increase:flags=area,"
            f"crop={cols}:{rows}"
        )
    else:
        vf = f"fps={fps:g},scale={cols}:{rows}:flags=area"
    cmd += [
        "-vf", vf,
        "-pix_fmt", "rgb24",
        "-f", "rawvideo",
        "-an",
        "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    nbytes = cols * rows * 3
    try:
        assert proc.stdout is not None
        while True:
            buf = proc.stdout.read(nbytes)
            if len(buf) < nbytes:
                break
            yield np.frombuffer(buf, dtype=np.uint8).reshape(rows, cols, 3)
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()


# --------------------------------------------------------------------------- #
# image -> glyphs
# --------------------------------------------------------------------------- #

def quantize_256(rgb: np.ndarray) -> np.ndarray:
    """Map RGB to the xterm-256 palette (6x6x6 cube or grey ramp, whichever fits)."""
    levels = np.array([0, 95, 135, 175, 215, 255], dtype=np.int32)
    q = rgb.astype(np.int32)
    idx = np.abs(q[..., None] - levels).argmin(axis=-1)  # (h, w, 3)
    cube = (idx[..., 0] * 36 + idx[..., 1] * 6 + idx[..., 2] + 16).astype(np.uint8)
    cube_rgb = levels[idx]

    lum = (q[..., 0] * 299 + q[..., 1] * 587 + q[..., 2] * 114) // 1000
    grey_i = np.clip((lum - 8 + 5) // 10, 0, 23)
    grey_rgb = 8 + grey_i * 10

    err_cube = ((q - cube_rgb) ** 2).sum(-1)
    err_grey = ((q - grey_rgb[..., None]) ** 2).sum(-1)
    return np.where(err_grey < err_cube, grey_i + 232, cube).astype(np.uint8)


class Renderer:
    def __init__(self, ramp: str, color: str, gamma: float, dither: float, invert: bool):
        if len(ramp) < 2:
            sys.exit("error: --chars needs at least 2 characters")
        self.ramp = ramp
        self.color = color
        self.gamma = gamma
        self.dither = max(0.0, dither)
        self.invert = invert
        self.lut = np.array(list(ramp), dtype="<U1")
        self.weights = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        self._cache: dict[int, str] = {}

    def _bayer(self, rows: int, cols: int) -> np.ndarray:
        ty = int(np.ceil(rows / 8))
        tx = int(np.ceil(cols / 8))
        return np.tile(_BAYER8, (ty, tx))[:rows, :cols]

    def glyphs(self, rgb: np.ndarray) -> np.ndarray:
        lum = rgb.astype(np.float32) @ self.weights
        if self.gamma != 1.0:
            lum = 255.0 * np.power(np.clip(lum, 0.0, 255.0) / 255.0, self.gamma)
        if self.dither > 0.0:
            n = len(self.ramp) - 1
            lum = lum + self._bayer(*lum.shape) * self.dither * (255.0 / n)
        idx = np.clip((lum * (len(self.ramp) - 1) / 255.0).astype(np.int16), 0, len(self.ramp) - 1)
        if self.invert:
            idx = (len(self.ramp) - 1) - idx
        return self.lut[idx]

    def lines(self, rgb: np.ndarray) -> list[str]:
        rows, cols = rgb.shape[:2]
        chars = self.glyphs(rgb).tolist()

        if self.color == "mono":
            return ["".join(row) for row in chars]

        if self.color == "256":
            pal = quantize_256(rgb).tolist()
            out = []
            for y in range(rows):
                row, prow = chars[y], pal[y]
                buf: list[str] = []
                last = -1
                for x in range(cols):
                    c = prow[x]
                    if c != last:
                        buf.append(_PFX256[c])
                        last = c
                    buf.append(row[x])
                out.append("".join(buf))
            return out

        # truecolor: 6 bits per channel so identical colours share a cache entry
        rgb6 = (rgb >> 2).tolist()
        cache = self._cache
        out = []
        for y in range(rows):
            row = chars[y]
            buf = []
            last = -1
            for x in range(cols):
                r, g, b = rgb6[y][x]
                key = (r << 12) | (g << 6) | b
                if key != last:
                    pfx = cache.get(key)
                    if pfx is None:
                        pfx = f"\x1b[38;2;{r << 2};{g << 2};{b << 2}m"
                        if len(cache) < 8192:
                            cache[key] = pfx
                    buf.append(pfx)
                    last = key
                buf.append(row[x])
            out.append("".join(buf))
        return out


AUDIO_RATE = 48000


def audio_sink_cmd() -> list[str] | None:
    """Return a command that plays raw s16le stereo PCM from stdin, if one exists."""
    override = (
        os.environ.get("PLAYASCII_AUDIO_SINK")
        or os.environ.get("ASCIIPLAY_AUDIO_SINK")  # old name, kept as fallback
    )
    if override:
        return shlex.split(override)
    if shutil.which("pw-play"):
        return ["pw-play", "--raw", "--format=s16", "--rate", str(AUDIO_RATE),
                "--channels", "2", "-"]
    if shutil.which("paplay"):
        return ["paplay", "--raw", "--format=s16le", "--rate", str(AUDIO_RATE),
                "--channels", "2"]
    if shutil.which("aplay"):
        return ["aplay", "-q", "-f", "S16_LE", "-r", str(AUDIO_RATE), "-c", "2",
                "-t", "raw", "-"]
    return None


class AudioTrack:
    """Streams the file's audio to a system player, kept in step with playback."""

    def __init__(self, ffmpeg: str, path: str, start: float, end: float | None,
                 volume: float, enabled: bool = True):
        self.ffmpeg = ffmpeg
        self.path = path
        self.start_at = start
        self.end = end
        self.volume = volume
        self.sink_cmd = audio_sink_cmd() if enabled else None
        self.proc: subprocess.Popen | None = None
        self.sink: subprocess.Popen | None = None
        self.paused = False
        self.failed = False

    def start(self) -> None:
        if self.sink_cmd is None or self.sink is not None:
            return
        cmd = [self.ffmpeg, "-v", "error", "-nostdin"]
        if self.start_at > 0:
            cmd += ["-ss", f"{self.start_at:.3f}"]
        cmd += ["-i", self.path]
        if self.end is not None and self.end > self.start_at:
            cmd += ["-t", f"{self.end - self.start_at:.3f}"]
        if self.volume != 1.0:
            cmd += ["-af", f"volume={max(0.0, min(2.0, self.volume)):.2f}"]
        cmd += ["-vn", "-ac", "2", "-ar", str(AUDIO_RATE), "-f", "s16le", "-"]
        try:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            )
            self.sink = subprocess.Popen(
                self.sink_cmd,
                stdin=self.proc.stdout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.proc.stdout.close()  # the sink owns the pipe now
        except OSError:
            self.sink_cmd = None

    def pause(self) -> None:
        if self.sink is not None and not self.paused:
            try:
                os.kill(self.sink.pid, signal.SIGSTOP)
                self.paused = True
            except OSError:
                pass

    def resume(self) -> None:
        if self.sink is not None and self.paused:
            try:
                os.kill(self.sink.pid, signal.SIGCONT)
                self.paused = False
            except OSError:
                pass

    def reset(self, start: float) -> None:
        """Stop and rewind to *start*; playback resumes on the next start()."""
        self.close()
        self.start_at = start

    def close(self) -> None:
        self.resume()
        # A sink we stop ourselves exits with a non-zero code, so only a sink
        # that had already died on its own counts as a failure.
        died_early = self.sink is not None and self.sink.poll() is not None
        for p in (self.sink, self.proc):
            if p is not None and p.poll() is None:
                p.terminate()
        for p in (self.sink, self.proc):
            if p is not None:
                try:
                    p.wait(timeout=0.3)
                except subprocess.TimeoutExpired:
                    p.kill()
        if died_early and self.sink is not None and self.sink.returncode not in (
            0, -signal.SIGPIPE,
        ):
            self.failed = True
        self.sink = self.proc = None


# --------------------------------------------------------------------------- #
# terminal
# --------------------------------------------------------------------------- #

class Terminal:
    """cbreak input + alt screen, restored on exit."""

    def __init__(self, enabled: bool):
        self.enabled = enabled
        self._saved = None

    def __enter__(self):
        if not self.enabled:
            return self
        try:
            import termios
            import tty

            self._fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(self._fd)
            tty.setcbreak(self._fd)
            sys.stdout.write(_ALT_ON + _HIDE_CURSOR)
            sys.stdout.flush()
        except Exception:
            self.enabled = False
        return self

    def __exit__(self, *exc):
        if not self.enabled:
            return
        try:
            import termios

            sys.stdout.write(_RESET + _SHOW_CURSOR + _ALT_OFF)
            sys.stdout.flush()
            if self._saved is not None:
                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
        except Exception:
            pass

    def key(self) -> str | None:
        """Read one key, unbuffered via os.read so select() stays accurate.
        Multi-byte escape sequences (arrows, F-keys, and the codes some
        terminals send on scroll) are consumed and ignored; only a lone Esc is
        returned, as "\\x1b"."""
        if not self.enabled:
            return None
        try:
            while True:
                r, _, _ = select.select([self._fd], [], [], 0)
                if not r:
                    return None
                b = os.read(self._fd, 1)
                if not b:
                    return None
                c = b.decode("utf-8", "replace")
                if c != "\x1b":
                    return c
                # ESC may start a sequence; give the rest of it a moment.
                r, _, _ = select.select([self._fd], [], [], 0.02)
                if not r:
                    return "\x1b"  # lone escape -> quit
                prefix = os.read(self._fd, 1).decode("latin-1")
                if prefix in ("[", "O"):  # CSI / SS3: swallow to final byte
                    while True:
                        r, _, _ = select.select([self._fd], [], [], 0.02)
                        if not r:
                            break
                        last = os.read(self._fd, 1).decode("latin-1")
                        if "\x40" <= last <= "~":
                            break
                # stray byte after ESC: ignore it and keep polling
        except Exception:
            pass
        return None


def human_time(seconds: float | None) -> str:
    if seconds is None:
        return "--:--"
    m, s = divmod(max(0.0, seconds), 60)
    return f"{int(m):02d}:{s:04.1f}"


def fit_grid(
    cols: int, max_rows: int, vw: int, vh: int, cell_aspect: float, fill: bool = False
) -> tuple[int, int]:
    """Pick a (cols, rows) grid whose cells reproduce the video's aspect ratio."""
    cols = max(8, cols)
    max_rows = max(3, max_rows)
    if fill:
        return cols, max_rows
    rows = max(2, round(cols * (vh / vw) * cell_aspect))
    if rows > max_rows:
        cols = max(8, int(max_rows * (vw / vh) / cell_aspect))
        rows = max(2, round(cols * (vh / vw) * cell_aspect))
    return cols, min(rows, max_rows)


class _Quit(Exception):
    pass


class Player:
    def __init__(self, args, ffmpeg: str, info: dict, fps: float, tty_out: bool, term):
        self.args = args
        self._term = term
        self.ffmpeg = ffmpeg
        self.vw, self.vh = info["width"], info["height"]
        self.duration = info["duration"]
        self.fps = fps
        self.status_on = args.status and tty_out
        ramp = RAMP_PRESETS.get(args.chars, args.chars)  # preset name or literal string
        self.renderer = Renderer(ramp, args.color, args.gamma, args.dither, args.invert)
        self.name = os.path.basename(args.video)
        self.start = max(0.0, args.start or 0.0)
        self.end = args.end if args.end is not None else self.duration
        self.grid = self._grid_for(shutil.get_terminal_size((100, 30)))

        self.audio = AudioTrack(
            ffmpeg,
            args.video,
            self.start,
            self.end,
            args.volume,
            enabled=info.get("has_audio", False) and not args.no_audio,
        )
        self.paused = False
        self.pos = self.start          # where the next ffmpeg stream starts
        self.elapsed = 0.0
        self.shown = 0                 # frames actually painted
        self.seen = 0                  # frames pulled from the stream
        self.restart = False
        self.last_lines: list[str] = []

    # -- layout ---------------------------------------------------------- #
    def _grid_for(self, size) -> tuple[int, int]:
        cols = min(self.args.width or size.columns, size.columns)
        return fit_grid(
            cols,
            size.lines - (1 if self.status_on else 0),
            self.vw,
            self.vh,
            self.args.cell_aspect,
            self.args.fill,
        )

    def _draw(self, lines: list[str], elapsed: float, paused: bool,
              finished: bool = False) -> None:
        size = shutil.get_terminal_size((self.grid[0], self.grid[1]))
        out = list(lines)
        if self.status_on:
            icon = "||" if paused else ">"
            total = (self.end - self.start) if self.end is not None else self.duration
            if finished:
                label = f" {icon} {self.name}  finished — [r] replay  [q] quit "
            elif paused:
                label = (
                    f" {icon} {self.name}  {human_time(elapsed)}/{human_time(total)}"
                    f"  {self.grid[0]}x{self.grid[1]}  {self.fps:.0f}fps"
                    f"  [r] replay  [q] quit "
                )
            else:
                label = (
                    f" {icon} {self.name}  {human_time(elapsed)}/{human_time(total)}"
                    f"  {self.grid[0]}x{self.grid[1]}  {self.fps:.0f}fps"
                    f"  [q] quit  [space] pause "
                )
            out.append(f"{_DIM}{label[: size.columns].ljust(size.columns)}{_RESET}")
        sys.stdout.write(_HOME + "\n".join(line + _EL for line in out) + _RESET)
        sys.stdout.flush()

    # -- playback -------------------------------------------------------- #
    def run(self) -> None:
        try:
            self._run()
        finally:
            self.audio.close()

    def _run(self) -> None:
        while True:
            cols, rows = self.grid
            stream = frame_stream(
                self.ffmpeg,
                self.args.video,
                cols,
                rows,
                self.fps,
                self.pos,
                self.end,
                self.args.fill,
            )
            self.restart = False
            self.seen = 0
            try:
                self._play(stream)
            finally:
                stream.close()

            if self.restart:
                continue
            if self.seen == 0:
                break
            if not self.args.loop and not self._replay_or_quit():
                break
            self.pos = self.start
            self.elapsed = 0.0
            self.audio.reset(self.start)

    def _replay_or_quit(self) -> bool:
        """Hold the screen when the clip ends; return True to replay it."""
        if not (self.status_on and not self.args.exit_on_end):
            return False
        self._draw(self.last_lines, self.elapsed, False, finished=True)
        while True:
            k = self._term.key()
            if k is None:
                time.sleep(0.05)
                continue
            if k in ("r", "R", " ", "\r", "\n"):
                return True
            if k in ("q", "Q", "\x1b"):
                return False

    def _play(self, stream) -> None:
        cols, rows = self.grid
        t0 = time.perf_counter()
        index = 0
        t_last_status = 0.0

        while True:
            # ---- keys ---------------------------------------------------
            while True:
                k = self._term.key()
                if k is None:
                    break
                if k in ("q", "Q", "\x1b"):
                    raise _Quit
                if k == " ":
                    self.paused = not self.paused
                    self.audio.pause() if self.paused else self.audio.resume()
                    t0 = time.perf_counter() - index / self.fps
                    if self.last_lines:
                        self._draw(self.last_lines, self.elapsed, self.paused)
                elif k in ("r", "R") and self.paused:
                    # Replay from the beginning while paused (audio rewinds too).
                    self.pos = self.start
                    self.elapsed = 0.0
                    self.audio.reset(self.start)
                    self.paused = False
                    self.restart = True
                    return

            if self.paused:
                now = time.perf_counter()
                if now - t_last_status > 0.2 and self.last_lines:
                    self._draw(self.last_lines, self.elapsed, True)
                    t_last_status = now
                time.sleep(0.02)
                continue

            # ---- next frame (paused playback never consumes frames) ------
            try:
                frame = next(stream)
            except StopIteration:
                return
            index += 1
            self.seen += 1

            now = time.perf_counter()
            target = t0 + index / self.fps
            if now > target + 1.5 / self.fps:  # late: drop this frame, stay in sync
                continue

            # ---- terminal resized? --------------------------------------
            new_grid = self._grid_for(shutil.get_terminal_size((cols, rows)))
            if new_grid != self.grid:
                self.grid = new_grid
                self.pos = self.start + index / self.fps
                self.restart = True
                return

            # ---- paint --------------------------------------------------
            lines = self.renderer.lines(frame)
            self.last_lines = lines
            self.shown += 1
            self.elapsed = index / self.fps
            self._draw(lines, self.elapsed, False)
            if index == 1:
                self.audio.start()

            if self.args.frames and self.shown >= self.args.frames:
                raise _Quit

            delay = target + 1.0 / self.fps - time.perf_counter()
            if delay > 0:
                time.sleep(delay)


def run(args) -> None:
    ffmpeg = find_ffmpeg()
    info = probe(ffmpeg, args.video)
    fps = args.fps or min(info["fps"], 30.0)
    fps = max(1.0, min(fps, 120.0))

    start = args.start or 0.0
    if args.end is not None and args.end <= start:
        sys.exit("error: --end must be after --start")

    tty_out = sys.stdout.isatty()

    with Terminal(tty_out and not args.no_altscreen) as term:
        player = Player(args, ffmpeg, info, fps, tty_out, term)
        try:
            player.run()
        except (_Quit, KeyboardInterrupt):
            pass
        except BrokenPipeError:
            pass
        finally:
            sys.stdout.write(_RESET + _SHOW_CURSOR)
            sys.stdout.flush()

        if player.audio.failed:
            print(
                "note: audio could not be played (no working audio sink?). "
                "Use --no-audio to silence this.",
                file=sys.stderr,
            )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="playascii",
        description="Play a video as a live ASCII / pixel-glyph animation in the terminal.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "ramps (--chars):\n"
            f"  default   {DEFAULT_RAMP!r}\n"
            f"  blocks    {BLOCK_RAMP!r}\n"
            "  or pass any string of your own, e.g. --chars \" ░▒▓█\"\n\n"
            "keys:  q/Esc quit   space pause   r replay from start (while paused)\n"
            "       arrow / F-keys are ignored (some terminals send them on scroll)\n"
            "end of clip:  r/Enter replay   q/Esc quit\n"
        ),
    )
    p.add_argument("video", help="input video file (anything ffmpeg can read)")
    p.add_argument("-w", "--width", type=int, default=None, help="max columns (default: terminal width)")
    p.add_argument("--fps", type=float, default=None, help="playback fps (default: source fps, capped at 30)")
    p.add_argument("--chars", default=DEFAULT_RAMP, help="glyph ramp, dark to bright (or a preset name: default, blocks)")
    p.add_argument("--color", choices=("256", "truecolor", "mono"), default="256", help="colour mode (default: 256)")
    p.add_argument("--mono", action="store_const", const="mono", dest="color", help="same as --color mono")
    p.add_argument("--gamma", type=float, default=1.0, help="brightness curve (e.g. 0.7 brightens)")
    p.add_argument("--dither", type=float, default=0.0, help="ordered dithering strength 0..1 (try 0.7)")
    p.add_argument("--invert", action="store_true", help="invert glyph ramp (for light terminals)")
    p.add_argument("--cell-aspect", type=float, default=0.5, help="cell width/height ratio (default 0.5)")
    p.add_argument("--start", type=float, default=0.0, help="start time in seconds")
    p.add_argument("--end", type=float, default=None, help="stop time in seconds")
    p.add_argument("--loop", action="store_true", help="loop the video")
    p.add_argument("--fill", action="store_true", help="crop to fill the terminal instead of fitting inside it")
    p.add_argument("--no-audio", action="store_true", help="mute the video's audio track")
    p.add_argument("--volume", type=float, default=1.0, help="audio volume 0..2 (default 1.0)")
    p.add_argument("--exit-on-end", action="store_true", help="exit as soon as the clip ends (default: offer replay or quit)")
    p.add_argument("--no-status", dest="status", action="store_false", help="hide the bottom status bar")
    p.add_argument("--no-altscreen", action="store_true", help="draw in the normal screen buffer")
    p.add_argument("--frames", type=int, default=None, help=argparse.SUPPRESS)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not os.path.isfile(args.video):
        sys.exit(f"error: no such file: {args.video}")
    run(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
