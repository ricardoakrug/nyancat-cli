# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Gruvbox Nyancat: terminal animation + 8-bit chiptune, for macOS.

Reuses klange/nyancat frame data (frames.py) repainted to a gruvbox dark
palette in 24-bit truecolor. Plays nyan.wav looped via the native `afplay`.
Stdlib only.

    nyan                   # animation + sound
    nyan --no-sound        # mute
    nyan --set-song FILE   # crunch FILE to 8-bit and install as the soundtrack
    Ctrl-C to quit.
"""
import os
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def data_dir() -> str:
    """Per-user data dir for the (third-party, not-bundled) soundtrack."""
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "nyancat")


def song_path() -> str | None:
    """First existing nyan.wav: $NYANCAT_WAV, data dir, cwd, then alongside."""
    candidates = [
        os.environ.get("NYANCAT_WAV"),
        os.path.join(data_dir(), "nyan.wav"),
        os.path.join(os.getcwd(), "nyan.wav"),
        os.path.join(HERE, "nyan.wav"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def set_song(src: str) -> None:
    """Crunch `src` to 8-bit and install it as the soundtrack (macOS afconvert)."""
    if shutil.which("afconvert") is None:
        sys.exit("afconvert not found (macOS only); cannot convert audio.")
    if not os.path.exists(src):
        sys.exit(f"no such file: {src}")
    os.makedirs(data_dir(), exist_ok=True)
    out = os.path.join(data_dir(), "nyan.wav")
    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "UI8@22050", "-c", "1", src, out],
        check=True,
    )
    print(f"installed soundtrack: {out} (8-bit / 22050 Hz mono)")

# Gruvbox dark repaint: frame char -> 24-bit background escape.
# The sky char ',' is intentionally absent -> rendered transparent so the
# terminal's own background shows through.
_HEX = {
    ".": "ebdbb2",  # stars        fg1
    "'": "282828",  # border       bg0
    "@": "a89984",  # poptart body light4
    "$": "d3869b",  # poptart fill purple
    "-": "fb4934",  # poptart edge red
    ">": "fb4934",  # rainbow      red
    "&": "fe8019",  # rainbow      orange
    "+": "fabd2f",  # rainbow      yellow
    "#": "b8bb26",  # rainbow      green
    "=": "8ec07c",  # rainbow      aqua
    ";": "83a598",  # rainbow      blue
    "*": "928374",  # cat face     gray
    "%": "d3869b",  # cheeks       purple
}
RESET = "\033[0m"
DEF_BG = "\033[49m"   # reset background to terminal default (transparent sky)
UPPER, LOWER = "▀", "▄"
PX = 64  # frame is 64x64 pixels

# Emit 24-bit color when the terminal advertises it; else fall back to the
# xterm-256 palette so the colors stay close on Terminal.app and friends.
TRUECOLOR = (os.environ.get("COLORTERM") or "").lower() in ("truecolor", "24bit")


def _ansi256(r: int, g: int, b: int) -> int:
    """Nearest xterm-256 index: 6x6x6 color cube + 24-step grayscale ramp."""
    if r == g == b:
        if r < 8:
            return 16
        if r > 248:
            return 231
        return 232 + round((r - 8) / 247 * 24)
    return 16 + 36 * round(r / 255 * 5) + 6 * round(g / 255 * 5) + round(b / 255 * 5)


def _esc(layer: int, rgb: tuple[int, int, int]) -> str:
    """Build a fg (layer 38) or bg (layer 48) escape, truecolor or 256-color."""
    if TRUECOLOR:
        return f"\033[{layer};2;{rgb[0]};{rgb[1]};{rgb[2]}m"
    return f"\033[{layer};5;{_ansi256(*rgb)}m"


# Precompute per-char fg/bg escapes once. Sky char ',' is absent -> transparent.
_RGB = {ch: tuple(int(hx[i:i + 2], 16) for i in (0, 2, 4)) for ch, hx in _HEX.items()}
FG = {ch: _esc(38, v) for ch, v in _RGB.items()}
BG = {ch: _esc(48, v) for ch, v in _RGB.items()}
YELLOW = _esc(38, (250, 189, 47))

_render_cache: dict[tuple[int, int], str] = {}


def render(rows: list[str], idx: int, scale: int) -> str:
    """One frame via half-block glyphs: two vertical pixels per character.

    `scale` chars per pixel horizontally; using ▀/▄ packs 2 px rows per char
    row, so pixels stay square (a char cell is ~2x taller than wide). Output is
    64*scale wide and 32*scale tall. Sky is transparent (terminal background).
    """
    key = (idx, scale)
    cached = _render_cache.get(key)
    if cached is not None:
        return cached

    out = []
    for k in range(PX * scale // 2):           # char rows
        top = rows[(2 * k) // scale]
        bot = rows[(2 * k + 1) // scale]
        parts = []
        for oc in range(PX):                   # original pixel columns
            tc, bc = top[oc], bot[oc]
            t_on, b_on = tc in FG, bc in FG
            if not t_on and not b_on:
                parts.append(DEF_BG + " " * scale)
            elif not b_on:                      # top pixel only
                parts.append(FG[tc] + DEF_BG + UPPER * scale)
            elif not t_on:                      # bottom pixel only
                parts.append(FG[bc] + DEF_BG + LOWER * scale)
            else:                               # both pixels
                parts.append(FG[tc] + BG[bc] + UPPER * scale)
        out.append("".join(parts) + RESET + "\033[K")
    result = "\n".join(out)
    _render_cache[key] = result
    return result


_stop = threading.Event()
_player: subprocess.Popen | None = None


def _loop_sound(path: str) -> None:
    """Relaunch afplay forever (it has no native loop) until _stop is set."""
    global _player
    while not _stop.is_set():
        try:
            _player = subprocess.Popen(
                ["afplay", path],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            return  # no afplay (not macOS); silently run without sound
        _player.wait()


def start_sound() -> None:
    path = song_path()
    if path is None or shutil.which("afplay") is None:
        return
    threading.Thread(target=_loop_sound, args=(path,), daemon=True).start()


def cleanup() -> None:
    _stop.set()
    if _player and _player.poll() is None:
        _player.terminate()
        try:
            _player.wait(timeout=1)
        except Exception:
            pass
    # Show cursor, reset attrs, leave the alternate screen (restores prior content).
    sys.stdout.write("\033[?25h" + RESET + "\033[?1049l")
    sys.stdout.flush()


def main() -> None:
    if "--set-song" in sys.argv:
        i = sys.argv.index("--set-song")
        if i + 1 >= len(sys.argv):
            sys.exit("usage: nyan --set-song <audio-file>")
        set_song(sys.argv[i + 1])
        return

    try:
        from frames import FRAMES
    except ImportError:
        sys.exit("frames.py missing; run `uv run gen_frames.py` first.")

    if not sys.stdout.isatty():
        sys.exit("nyan: stdout is not a terminal.")

    if "--no-sound" not in sys.argv:
        start_sound()

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: (cleanup(), sys.exit(0)))
    sys.stdout.write("\033[?1049h\033[?25l\033[2J")  # alt screen, hide cursor, clear

    min_rows = PX // 2 + 1   # half-block frame is 32 rows tall, +1 for the counter
    start = time.time()
    i = 0
    prev_dims = None
    try:
        while True:
            cols, rows = shutil.get_terminal_size((80, 24))
            if (cols, rows) != prev_dims:
                sys.stdout.write("\033[2J")   # wipe stale cells when the size changes
                prev_dims = (cols, rows)
            if cols < PX or rows < min_rows:
                note = f"terminal too small: need {PX}x{min_rows}, have {cols}x{rows}"
                sys.stdout.write(f"\033[H{note}\033[K")
                sys.stdout.flush()
                time.sleep(0.2)
                continue
            # scale = chars per pixel. Half-blocks make the frame 64*scale wide
            # and 32*scale tall; bound by both so it fills the terminal yet fits.
            scale = max(1, min(cols // PX, (rows - 1) // (PX // 2)))
            pad = " " * max(0, (cols - PX * scale) // 2)
            body = "\n".join(pad + ln for ln in render(FRAMES[i], i, scale).split("\n"))
            secs = int(time.time() - start)
            counter = f"{pad}{YELLOW}  You have nyaned for {secs} seconds!{RESET}\033[K"
            sys.stdout.write(f"\033[H{body}\n{counter}")
            sys.stdout.flush()
            time.sleep(0.09)
            i = (i + 1) % len(FRAMES)
    finally:
        cleanup()


if __name__ == "__main__":
    main()
