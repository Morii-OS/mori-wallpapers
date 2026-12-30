# Where the 1.4 concept wallpapers come from

Twenty PNGs in `sources/`, twenty SVGs here, one generator in `tools/render-concepts.py`, and one
manifest in `metadata/wallpapers.json`. Nothing in this set was downloaded, and nothing in it is a
photograph.

## What the shapes are

The two path strings in `motif.json` are the petal outlines of
[`mori-toolkit/data/brand/mori-bloom.svg`](https://github.com/Morii-OS/mori-toolkit/blob/main/data/brand/mori-bloom.svg),
copied character for character, and the radii beside them are that repository's `geometry.json`
values. **No petal in this set was drawn by hand.** If the brand master's fold changes, `motif.json`
changes with it and the wallpapers regenerate; nobody gets to fix a wallpaper by moving a control
point.

`motif.json` is a copy of a measurement rather than a link to it on purpose: the wallpapers are
installed by a different package from the toolkit, and a desktop ground that fails to render because
another repository moved is a worse outcome than a geometry that has to be updated by a commit
anyone can read. `tools/check-wallpapers.py` is what keeps the copy honest in the ways a check can -
palette, size, pairing, and the rule below.

## The rule that shapes the whole set

**A wallpaper is never the mark.** The bloom is four petals around a gutter, and it is the picture
the desktop is named after. Setting it behind a window puts a second logo in the same view as the
real one, which the identity forbids twice over - once for the boot splash and once for anything
else that wants to be the subject of a screen.

So the set uses the *petal*, one fold at a time, as a motif: cut by the frame, scattered small,
straightened into a horizon, receding along a diagonal. `tools/check-wallpapers.py` has a gate named
for this - two paths with the same centre, the same scale and half a turn apart is the flower, and a
concept that contains it fails the build.

## Colour

Only the palette. `#FFF3E2`, `#CFC7E6`, `#9FB79A`, `#6F8A6C`, `#4F8B86`, `#2F5B58`, `#16211F`,
`#1C2826`, `#101817`, `#C9D6CB`, `#E8EFE7`, as `mori-boot-theme/docs/IDENTITY.md` section 2 names
them. No pure black and no pure white: the boot splash owns `#000000` and the identity forbids a
pure-white ground, and a wallpaper is a ground. No highlight colour: that is the user's choice in
Settings and baking it into artwork would make the desktop disagree with itself.

Light and dark are one design, twice. Each concept is written once and rendered with both tone
tables; the composition is identical and only the colours move. `check-wallpapers.py` compares the
two SVGs byte for byte after applying the tone map, so a dark half edited on its own cannot ship,
and it then measures the shipped rasters - the light half averages 194-238, the dark half 24-66 -
because "dark mode" is a claim about pixels, not about a filename.

## Format

PNG, at 3840x2160, which is what the identity names for wallpapers. These are flat graphics -
gradients and hard edges - which is exactly what JPEG rings on, and the whole set costs 6.8 MB as PNG
against 4.0 MB as JPEG. That is not a difference worth a visible artefact on a large panel. The
twelve photographs above it stay JPEG because they arrived that way.

## Regenerating

```console
$ tools/render-concepts.py                 # writes concepts/*.svg and sources/*.png and the manifest
$ tools/check-wallpapers.py                # six gates over what it just wrote
$ tools/check-wallpapers-selftest.py       # proves each of those six gates can fail
```

Both scripts are deterministic: the scattered placements come from a fixed integer sequence, so a
re-run reproduces the committed files byte for byte on the same librsvg.

## Licence

`LICENSE.concepts`, BSD-3-Clause, matching how Mori's own brand artwork is distributed in
`mori-toolkit`. The twelve third-party photographs in `sources/` remain under the Unsplash licence
recorded in `LICENSE`, and their credit gap is a separate open item named in the repository README.
