# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Crunch a source audio file down to the 8-bit nyan.wav the runtime plays.

Uses macOS-native `afconvert` to produce true 8-bit unsigned PCM (mono, 22kHz)
for the chiptune feel. Run once to (re)generate the asset:

    uv run gen_song.py /path/to/song.mp3
"""
import shutil
import subprocess
import sys

OUT = "nyan.wav"


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: uv run gen_song.py <source-audio-file>")
    src = sys.argv[1]
    if shutil.which("afconvert") is None:
        sys.exit("afconvert not found (macOS only).")

    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "UI8@22050", "-c", "1", src, OUT],
        check=True,
    )
    print(f"wrote {OUT} (8-bit / 22050 Hz mono) from {src}")


if __name__ == "__main__":
    main()
