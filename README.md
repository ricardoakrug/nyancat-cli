# nyancat-cli 🐱🌈

![nyancat-cli flying in the terminal](nyan.gif)

A terminal Nyancat for macOS: the classic Pop-Tart cat repainted in a
**gruvbox dark** palette and flying over a transparent sky, with an
**8-bit crunched** soundtrack. Pure Python, standard library only,
run with [`uv`](https://docs.astral.sh/uv/).

The animation auto-scales to fill your terminal and uses half-block glyphs
(`▀`/`▄`) so the pixels stay square, looking right from a standard 70/80-column
window up to a full-screen one.

## Install (the `nyan` command)

No clone needed. Install straight from GitHub with
[`uv tool`](https://docs.astral.sh/uv/guides/tools/):

```bash
uv tool install git+https://github.com/ricardoakrug/nyancat-cli
```

This puts a `nyan` command on your PATH:

```bash
nyan                    # animation + song
nyan --no-sound         # mute
nyan --set-song FILE    # install/replace the soundtrack (see below)
```

`Ctrl-C` quits and restores the terminal: cursor, colors, and your previous
screen contents (it runs in the alternate screen buffer).
Upgrade with `uv tool upgrade nyancat-cli`; remove with `uv tool uninstall nyancat-cli`.
If `nyan` isn't found afterwards, run `uv tool update-shell` and restart your shell.

## Run once, without installing

```bash
uvx --from git+https://github.com/ricardoakrug/nyancat-cli nyan
```

Or from a local clone: `uv run nyancat.py` (add `--no-sound` to mute).

## Requirements

- A terminal that renders Unicode half-block characters (iTerm2, Ghostty,
  Kitty, WezTerm, recent Terminal.app). 24-bit color is used when the terminal
  advertises it (`COLORTERM=truecolor`); otherwise it falls back to the
  xterm-256 palette, so colors stay close on Terminal.app.
- macOS `afplay` for sound (built in). If it's missing (for example, non-macOS),
  the animation just runs silently.

## Files

| File            | What                                                       |
|-----------------|------------------------------------------------------------|
| `nyancat.py`    | Runtime: renders frames in gruvbox, loops the song.        |
| `frames.py`     | Generated 12× 64×64 frame data.                            |
| `pyproject.toml`| Package metadata + the `nyan` entry point.                 |
| `nyan.wav`      | 8-bit song, generated locally (not committed; see below).  |
| `gen_frames.py` | One-time frame generator (downloads upstream animation.c). |
| `gen_song.py`   | Crunches a source audio file to 8-bit `nyan.wav`.          |

## Getting the song

The soundtrack is **not bundled** (it's third-party audio; see
[Credits](#credits--licensing)). Grab it yourself in two steps:

1. **Download** the track from Newgrounds:
   <https://www.newgrounds.com/audio/listen/415384>
   On the page, use the **Download** button (or the ⋯ / "More" menu) to save the
   audio file, e.g. `415384_Nyan.mp3`.

2. **Install it** as the 8-bit soundtrack:

   ```bash
   nyan --set-song 415384_Nyan.mp3      # installed command
   # or, without installing:
   uv run gen_song.py 415384_Nyan.mp3
   ```

`--set-song` crunches the file to 8-bit (mono, 22 kHz) and stores it at
`~/.local/share/nyancat/nyan.wav`. Any format `afconvert` reads works (mp3, m4a,
wav, …). The runtime looks for the soundtrack at `$NYANCAT_WAV`, then that data
dir, then `nyan.wav` in the current directory. With none found it runs silently,
or pass `--no-sound` on purpose.

## Regenerating frame data (optional)

`frames.py` is committed, so the animation works offline. Regenerate only if you
want to re-pull the upstream frames:

```bash
uv run gen_frames.py    # re-fetch frame data -> frames.py (needs network)
```

## Gruvbox palette

| Element          | Color(s)                                              |
|------------------|-------------------------------------------------------|
| Sky              | transparent (your terminal background)                |
| Stars            | `#ebdbb2`                                              |
| Pop-Tart         | `#a89984` · `#d3869b` · `#fb4934`                      |
| Cat face / cheeks| `#928374` · `#d3869b`                                  |
| Rainbow          | `#fb4934 #fe8019 #fabd2f #b8bb26 #8ec07c #83a598`      |

The rainbow cycles the gruvbox brights: red → orange → yellow → green → aqua → blue.

## Credits & licensing

- **Animation**: the frame shapes are from Kevin Lange's terminal
  [klange/nyancat](https://github.com/klange/nyancat) (NCSA license).
  `gen_frames.py` downloads its `src/animation.c` and re-extracts the frames;
  only the palette is changed here.
- **Original character**: Nyan Cat was created by Christopher Torres
  ([prguitarman](http://www.prguitarman.com/)), 2011.
- **Song**: the soundtrack is sourced from the
  ["Nyan" track on Newgrounds](https://www.newgrounds.com/audio/listen/415384).
  It is **not redistributed** here. You download it yourself (see
  [Getting the song](#getting-the-song)) and `gen_song.py` crunches it to a
  local `nyan.wav`. Please respect the audio author's terms; the music is not
  covered by this project's license.

The original Nyan Cat song is by **daniwell**, set to the Vocaloid Hatsune Miku.

## License

The code in this repository (the `*.py` scripts and this README) is MIT.
The frame data derives from klange/nyancat (NCSA) and the audio is third-party;
see **Credits & licensing** above.
