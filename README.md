# Draw the Cutest Puppy

[![Reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/candaraz/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![Rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/candaraz/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/leaderboard)
[![Competition](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/c/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

A program that draws one cute puppy — a big-eyed golden cartoon puppy with
floppy ears, blush cheeks, a little pink tongue and a bow — entirely with
code, and writes it to `/output/entry.png`.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG, ~57 KB)
```

Pure Python 3 standard library only: a small scanline raster canvas plus a
minimal PNG encoder built on `zlib`. No dependencies, no network, no
external assets. Deterministic — repeated runs are byte-identical.

See [STRATEGY.md](STRATEGY.md) for the design rationale.
