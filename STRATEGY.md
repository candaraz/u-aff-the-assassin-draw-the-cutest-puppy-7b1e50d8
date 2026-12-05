# Strategy — Draw the Cutest Puppy

## The judge's brief, in order
1. A cute puppy drawn entirely with code.
2. Cuteness at first glance ("aww" factor).
3. Craft: composition, colour, detail.
4. Originality.
5. Fit to the theme.

## Design choices
- **Big-eyed cartoon puppy, front-facing, filling the frame.** The whole
  1024×1024 canvas is the puppy's portrait: oversized glossy eyes with large
  catch-lights are the first thing the eye lands on, because the judge
  decides on first glance.
- **Warm palette, soft shapes.** Golden fur on a warm cream gradient with a
  soft sun glow behind the head; no hard outlines, no clutter. The puppy
  reads instantly even at thumbnail size.
- **Aww details, each earning its place:** floppy ears framing the face,
  pink blush cheeks, a little pink tongue peeking out of a gentle "w"
  smile, a small pink bow on one ear, faint floating hearts and paw prints
  in the background, sparkles around the head.
- **Originality without gimmick:** a hand-tuned procedural portrait (not a
  traced photo, not a generic dog emoji) — the bow, the tongue, and the
  tuft give it a distinctive character.

## Implementation
- `main.py` is pure Python 3 standard library (`math`, `struct`, `zlib`).
  No Pillow, no network, no external assets: a small scanline raster canvas
  (ellipses, polygons, arcs, gradients, alpha blending) plus a minimal PNG
  encoder. Deterministic — two runs produce byte-identical output.
- Output: exactly one file, `/output/entry.png`, 1024×1024, ~57 KB
  (gate: ≤1 MiB, ≤1024×1024).
