# Mori Wallpapers

The wallpapers and account pictures of the Mori desktop: twelve Mori-designed wallpaper concepts in
paired light and dark halves, twelve photographs inherited from the desktop this project started on,
and ten account pictures for the users a new system offers.

## The concept set

`metadata/wallpapers.json` names twelve concepts. Each is one design rendered twice, from the same
SVG with a different tone table, so switching between light and dark mode moves to the picture that
concept also has in that tone rather than to a filter over the one it already had. All of them are
3840x2160 PNGs, all of them use only the palette, and none of them is the bloom: a wallpaper may use
the petal as a motif and may not assemble the mark behind a window.

| Concept | What it is |
|---|---|
| `bloom-drift` | Three petals the frame cuts, each a quarter turn further than the last. |
| `petal-meadow` | A grid of small petals, every one of them a little somewhere else. |
| `fold-horizon` | The petal's fold straightened into four bands and laid down like a horizon. |
| `meridian-rings` | Concentric rings off-centre, opening from one corner of the panel. |
| `strata` | Uneven horizontal strata of the palette, with hairlines between. |
| `bloom-aperture` | Petals receding along a diagonal, each turned and shrunk from the last. |
| `tide` | Two wide smoothsteps crossing. The quietest thing in the set. |
| `lattice` | The petal's two fold radii interlaced into a grid. |
| `night-bloom` | Petals at the four strengths the master's fold is measured at. |
| `quiet-centre` | One low-contrast petal off-centre in an even field. The set's default. |
| `petal-orbit` | Petals marching along one ellipse, each turned to face where it is going. |
| `fold-split` | The petal's fold drawn once, at the size where it divides the frame. |

The set was ten when 1.4 shipped. `petal-orbit` and `fold-split` were added for 1.4.1, and they were
chosen to be *mechanisms* the set did not have rather than variations it had: an orbit is the only
placement rule that comes off a curve, and `fold-split` is the fold at a scale no other concept uses.
Nothing in the ten was redrawn, so an installed 1.4 desktop keeps the pictures it already had.

Everything about them is generated, and the generation is checked in:
```console
$ tools/render-concepts.py                # concepts/*.svg -> sources/*.png and the manifest
$ tools/check-wallpapers.py               # six gates over the shipped set
$ tools/check-wallpapers-selftest.py      # proves each of those six gates can fail
```

[concepts/PROVENANCE.md](concepts/PROVENANCE.md) says where the petal geometry comes from, why PNG,
and what the licence of this set is. Settings and the shell resolve a concept pair through
`mori-core`'s appearance service; nothing here has to know which half is showing.

## License

Two different things are in this repository, under two different licences:

* **The twelve concept wallpapers and their SVG sources** are Mori's own artwork, generated from the
  brand geometry. `LICENSE.concepts`, BSD-3-Clause, the same terms Mori's brand artwork is
  distributed under in `mori-toolkit`.
* **The twelve photographs in `sources/`** remain under the
  [Unsplash License](https://unsplash.com/license), recorded in `LICENSE`.

* **The ten account pictures in `avatars/`** are third-party, credited photographer by photographer
  in `avatars/README.md`.

## Part of Mori OS

Mori OS is a personal Linux distribution for people at home on a Mac. Its desktop
is derived from the [Cutefish](https://github.com/cutefishos) desktop, and this
repository is Mori's copy of
[`cutefishos/wallpapers`](https://github.com/cutefishos/wallpapers).

**The credit gap.** The ten account pictures are credited photographer by photographer in `avatars/README.md`. **The twelve files in `sources/` have no credit record and no EXIF segment to recover one from**, which is an open item for the release: see the licence and asset inventory in `mori-os`. The concept set was made to give the desktop something it can name, not to replace those twelve; they still install.

**Provenance.** No commit was rewritten and no licence header was changed during
the migration, so `git log` and `git blame` in this repository still name the
original authors. The licence terms of each component and the record of what Mori
is built on live in
[`mori-os`](https://github.com/Morii-OS/mori-os) — see
[docs/architecture.md](https://github.com/Morii-OS/mori-os/blob/main/docs/architecture.md)
for how the pieces fit.

**Build.** Mori's continuous integration - the reusable workflows in
[`Morii-OS/.github`](https://github.com/Morii-OS/.github) - configures, builds and
packages this repository on every push and pull request, and a second job validates the
data: it runs `tools/check-wallpapers.py` over the shipped set and
`tools/check-wallpapers-selftest.py` over fixtures built to break each gate on purpose.
Before 1.4 this repository shipped data with no check at all, and the twelve photographs
had arrived at eleven different sizes without anything noticing.

**Status.** Mori CI builds and validates it on every push and pull request. Mori publishes no download yet - no APT repository, no signing key of its own, no ISO to install from - so the way to use it is to build it from source.

**Contributing.** [How to send a change](https://github.com/Morii-OS/.github/blob/main/CONTRIBUTING.md) - [build guide](https://github.com/Morii-OS/mori-os/blob/main/docs/building.md) - [where to ask](https://github.com/Morii-OS/.github/blob/main/SUPPORT.md)
