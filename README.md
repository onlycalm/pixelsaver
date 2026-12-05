# pixelsaver

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Vim](https://img.shields.io/badge/Vim-8.2%2B-019733.svg)](https://www.vim.org/)

**English** | [简体中文](README.zh-CN.md)

> A pixel screensaver that runs inside Vim: when you go idle, colorful pixel animations take over the whole editor.

Author: [calm](https://github.com/onlycalm) ·
Repository: [onlycalm/pixelsaver](https://github.com/onlycalm/pixelsaver)

## Demo

| Coral reef `reef` | Fire `fire` |
| --- | --- |
| ![reef](screenshots/reef.png) | ![fire](screenshots/fire.png) |

## Features

- **Two built-in animations**: a colorful pixel coral reef `reef` and Doom Fire `fire`,
  both drawn entirely in code with no image assets
- **Pixel-by-pixel rendering**: uses the `▀` half-block character with text properties,
  so each terminal cell shows two pixels stacked vertically; an 80×24 terminal becomes
  a 160×48 pixel canvas
- **True fullscreen**: opens the canvas in a dedicated tab and repaints the command-line
  area with `echoraw()`, leaving no blank strip at the bottom
- **Wake on any key**: a 1×1 invisible popup captures and swallows input, so the
  original buffer is never disturbed
- **Lossless session**: restores the original buffer, cursor, splits, and any options
  that were changed temporarily
- **Pluggable external animations**: play terminal animations such as asciiquarium,
  cbonsai, and staticfx in a fullscreen `:terminal` (optional, not bundled)
- **Zero runtime dependencies**: built-in animations only use the Python standard
  library and require Vim with `+python3`

## Requirements

- Vim 8.2+ compiled with `+python3`, `+popupwin`, `+textprop`, `+timers`
  (the distro's `vim-nox` / `vim-gtk3` / Homebrew `vim` usually qualify; `vim-tiny`
  does not)
- Python 3.8+ embedded in Vim (not a separate system Python)
- UTF-8 environment; the terminal font must be able to display `▀` (U+2580)
- External animations additionally need `+terminal`, `+job`, and the external program
- Tested in Linux terminals and GVim; Windows and Neovim are not supported

If `+python3` is missing, the plugin quietly disables itself and normal editing is
unaffected. Run `:PixelsaverDoctor` to inspect the current environment.

## Installation

With [vim-plug](https://github.com/junegunn/vim-plug):

```vim
Plug 'onlycalm/pixelsaver'
```

dein.vim and Vim's native package system work as well; no build step or extra
dependencies are needed.

## Usage

No configuration is required: after 5 minutes idle the screensaver starts automatically;
press any key or click the mouse to return.

| Command | Description |
| --- | --- |
| `:PixelsaverPreview [name]` | Preview immediately; picks a random animation when no name is given |
| `:PixelsaverStop` | Stop the screensaver |
| `:PixelsaverList` | List all available animations |
| `:PixelsaverDoctor` | Print environment diagnostics |

`:PixelsaverPreview` completes animation names, e.g. `:PixelsaverPreview reef`.

## Configuration

The following is a reference configuration: auto-start after 5 minutes idle, with all
built-in pixel animations `reef` and `fire` plus three external animations
`asciiquarium`, `cbonsai`, and `staticfx` as candidates.

```vim
" Enable auto-start; set to 0 to allow manual preview only
let g:pixelsaver_enable = 1
" Enter the screensaver after 5 minutes idle
let g:pixelsaver_idle_ms = 5 * 60 * 1000
" Frame rate
let g:pixelsaver_fps = 15
" Candidate animations for auto-start (built-in pixel animations + external ones)
let g:pixelsaver_animations = ['reef', 'fire', 'asciiquarium', 'cbonsai', 'staticfx']
" Rotation interval between animations inside the screensaver; 0 disables rotation
let g:pixelsaver_cycle_ms = 45000
" Force auto-start to use only these animations (built-in and external can be mixed);
" an empty list means use the candidate list
let g:pixelsaver_auto_animations = []
" External animations: name -> command argument list; missing programs are skipped
let g:pixelsaver_external_animations = {
      \ 'asciiquarium': ['asciiquarium'],
      \ 'cbonsai': ['cbonsai', '-S'],
      \ 'staticfx': ['staticfx', 'play', '--auto', '20',
      \              '--no-save', '--256'],
      \ }
```

Disable auto-start and keep manual preview only:

```vim
let g:pixelsaver_enable = 0
```

On auto-start, only animations from `g:pixelsaver_animations` are selected (both
built-in and external; missing external programs are skipped automatically). Built-in
animations rotate according to `g:pixelsaver_cycle_ms`; when
`g:pixelsaver_auto_animations` is set, only that list is used.
`:PixelsaverPreview <name>` plays the specified animation directly.

## External animations

Besides the built-in animations, you can plug external terminal animations into Vim's
fullscreen `:terminal`. Three common programs are registered by default; missing ones
are skipped automatically:

```vim
let g:pixelsaver_external_animations = {
      \ 'asciiquarium': ['asciiquarium'],
      \ 'cbonsai': ['cbonsai', '-S'],
      \ 'staticfx': ['staticfx', 'play', '--auto', '20',
      \              '--no-save', '--256'],
      \ }
```

An external animation only participates in auto-start if it is listed in
`g:pixelsaver_animations`; the reference configuration above includes all three.
Manual preview is unaffected.

| asciiquarium | cbonsai | staticfx |
| --- | --- | --- |
| ![asciiquarium](screenshots/asciiquarium.png) | ![cbonsai](screenshots/cbonsai.png) | ![staticfx](screenshots/staticfx.png) |

*The images above show the external animations running inside Vim; staticfx uses the
binary_rain effect with the toxic theme (Matrix-style digital rain).*

Install each one according to its own project:

- [asciiquarium](https://pypi.org/project/asciiquarium/):
  `python3 -m pip install --user asciiquarium`
- [cbonsai](https://gitlab.com/jallbrit/cbonsai): clone the repo and run `make install`
- [staticfx](https://pypi.org/project/staticfx/):
  `python3 -m pip install --user staticfx`

StaticFX shows a welcome page on first run. Run `staticfx play` once in a terminal and
press any key to skip it before it can be played directly inside Vim.

After installation, preview with `:PixelsaverPreview asciiquarium`. External animations
exit on any key; they are distributed under their own licenses, and this project only
starts and stops them.

To let auto-start play only asciiquarium:

```vim
let g:pixelsaver_auto_animations = ['asciiquarium']
```

To disable all external animations:

```vim
let g:pixelsaver_external_animations = {}
```

## Adding a built-in animation

Create a new module under `python/pixelsaver/animations/`; no registration is needed:

```python
# python/pixelsaver/animations/myanim.py
NAME = "myanim"
LABEL = "My Animation"
PALETTE = [(232, "0c0f1a"), (255, "e8f0ff")]  # index 0 is the background

class Animation:
    def __init__(self, width, height, rng):
        pass

    def render(self, canvas, tick, t):
        canvas.plot(10, 10, 1)
```

- `tick` is the frame number and `t` is the simulated time in seconds
- The engine clears the canvas every frame, so an animation must draw everything it owns
- The canvas provides `plot / get / line / hline / vline / rect / fill_rect / sprite`
- Palette entries are `(cterm256, RRGGBB)`; index 0 is the background color and
  produces no attributes
- Tests automatically scan all animations for a smoke check

## How it works

```
CursorHold + 1s polling           idle detection (Vimscript)
        │
        ▼
tabnew + scratch buffer           fullscreen canvas
        │
        ▼
canvas → RLE → prop_add + redraw  Python computes, Vim writes text properties
        │
        ▼
popup filter                      swallow any key/click and restore the session
```

- **Idle detection**: `CursorHold` fires once per idle period; the plugin polls and
  compares durations without changing the user's `updatetime`
- **Pixel rendering**: each cell displays `▀`, with the foreground color as the upper
  pixel and the background color as the lower pixel; background cells are skipped
  entirely, so sparse animations produce almost no properties
- **Large-screen optimization**: `fire` only updates rows near the top of the flame
  each frame and uses `prop_add_list()` to batch same-colored runs, avoiding per-pixel
  and per-property call overhead in big windows
- **First-frame warm-up**: `fire` pre-heats the flame at startup so the first frame is
  already a full fire instead of growing upward row by row
- **External animations**: run the external program in a fullscreen terminal;
  `pty_runner.py` forwards output, and the tab closes on any key

## Development and testing

```sh
make test          # Python unit tests + Vim headless integration tests
make demo          # open the demo Vim and run :PixelsaverPreview reef
make screenshots   # regenerate built-in animation screenshots (requires Pillow)
```

Integration tests cover plugin availability, start/stop, reef/fire rendering, tab and
option restoration, and input trap shutdown. CI runs `make test` on Ubuntu + vim-nox.

## Acknowledgements

- [itchyny/screensaver.vim](https://github.com/itchyny/screensaver.vim)
  established the basic shape of a Vim screensaver
- [asciiquarium](https://github.com/cognitivegears/asciiquarium_redux)
  serves as the integration example for external animations

## License

Released under the [MIT](LICENSE) license, Copyright © 2026 calm.
External animations are separately installed third-party programs, distributed under
their own licenses and not included in this repository.
