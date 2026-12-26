# Mori Wallpapers

The wallpapers and account pictures of the Mori desktop: twelve photographs for the desktop and lock screen, and ten account pictures for the users a new system offers.

## License

* [Unsplash License](https://unsplash.com/license)

## Part of Mori OS

Mori OS is a personal Linux distribution for people at home on a Mac. Its desktop
is derived from the [Cutefish](https://github.com/cutefishos) desktop, and this
repository is Mori's copy of
[`cutefishos/wallpapers`](https://github.com/cutefishos/wallpapers).

**The credit gap.** The ten account pictures are credited photographer by photographer in `avatars/README.md`. **The twelve files in `sources/` have no credit record and no EXIF segment to recover one from**, which is an open item for the release: see the licence and asset inventory in `mori-os`.

**Provenance.** No commit was rewritten and no licence header was changed during
the migration, so `git log` and `git blame` in this repository still name the
original authors. The licence terms of each component and the record of what Mori
is built on live in
[`mori-os`](https://github.com/Morii-OS/mori-os) — see
[docs/architecture.md](https://github.com/Morii-OS/mori-os/blob/main/docs/architecture.md)
for how the pieces fit.

**Build.** Mori's continuous integration - the reusable workflows in
[`Morii-OS/.github`](https://github.com/Morii-OS/.github) - configures, builds and
packages this repository on every push and pull request. It runs no test suite,
because this repository has none: what it ships is data, and a validation job for
that data is still to be written.

**Status.** Mori CI builds and validates it on every push and pull request. Mori publishes no download yet - no APT repository, no signing key of its own, no ISO to install from - so the way to use it is to build it from source.

**Contributing.** [How to send a change](https://github.com/Morii-OS/.github/blob/main/CONTRIBUTING.md) - [build guide](https://github.com/Morii-OS/mori-os/blob/main/docs/building.md) - [where to ask](https://github.com/Morii-OS/.github/blob/main/SUPPORT.md)
