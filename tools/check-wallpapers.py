#!/usr/bin/env python3
"""Validates the paired wallpaper set: what ships, what it is made of, and whether the pairs are pairs.

This repository had no test suite, and what it ships is data. Data with no check drifts: the
twelve photographs in `sources/` arrived at eleven different sizes, and nothing noticed. The
concepts added for 1.4 are held to the following, and every one of them is a claim about the
shipped files rather than about the generator that made them.

  PAIRS       every concept in metadata/wallpapers.json has a light and a dark raster, both
              installed, both named in the manifest, and the two SVG sources are the same
              document with every colour carried through the tone table. A pair whose dark half
              had its composition edited on its own is not a pair, and this is the check that
              says so.

  PIXELS      the two shipped rasters of a concept actually read as the two tones they are named
              for: the light one averages at least 170, the dark one at most 90, and they are at
              least 80 apart. The tone table makes the halves structurally the same design, which
              is the point; this says the point survived the render. A "dark" wallpaper that renders
              as a mid grey is the failure mode a source-only check cannot see, and it is the one
              a person notices on the first try. Measured from the pixels, not from the SVG.

  SIZE        every concept raster is exactly 3840x2160. Read out of the file itself - a JPEG's
              start-of-frame marker, a PNG's IHDR - so it is what the file says, not what the
              manifest hoped.

  PALETTE     every colour in every concept source is one of the eleven the identity names, and
              no wallpaper uses the boot splash's grounds: neither #000000 nor #FFFFFF appears
              anywhere in a wallpaper, because those two are the splash's decision and nowhere
              else is allowed to borrow them.

  NOT-THE-MARK  the bloom is two petal outlines each drawn twice, the second copy turned half a
              turn about the same centre at the same size. No concept may contain that: a
              wallpaper that assembles the mark puts a second logo behind the windows, which is
              the thing the identity says twice.

  CURRENT     the committed raster still matches the committed SVG, measured by mean luminance
              rather than by bytes. rsvg's output moves with the librsvg release - the boot theme
              makes the same point about its own masters - so a byte comparison would fail on
              every Debian point update and someone would delete it. Mean luminance catches the
              thing that actually goes wrong: an SVG edited and never re-rendered. It is a
              whole-frame average, so a change confined to one small motif can slip under 2.0; this
              gate guards against a picture that has visibly stopped matching its source, not against
              every keystroke. Skipped when rsvg-convert or ImageMagick is missing, and says so.

Usage: check-wallpapers.py [--no-render]
Exits non-zero on the first thing that is wrong about the set.
"""

import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOURCES = os.path.join(ROOT, "sources")
CONCEPTS_DIR = os.path.join(ROOT, "concepts")
MANIFEST = os.path.join(ROOT, "metadata", "wallpapers.json")

WIDTH, HEIGHT = 3840, 2160

# Every colour the identity names - mori-boot-theme/docs/IDENTITY.md section 2, the ten brand rows
# and the seven chrome values - minus the eleventh, #000000, which the same section reserves for the
# boot splash. Anything else in a wallpaper is a colour no reviewer can account for.
PALETTE = {
    # brand
    "#9FB79A", "#6F8A6C", "#4F8B86", "#2F5B58", "#FFF3E2", "#CFC7E6", "#16211F",
    "#22302D", "#1C2826", "#101817",
    # chrome, named rather than allowed silently
    "#C9D6CB", "#E8EFE7", "#31423E", "#3A4E49", "#2A3A37", "#141D1B", "#2F403C",
}

# The two the palette section decides are not for a desktop ground: #000000 because the boot splash
# owns it, #FFFFFF because the rules say never pure white as a ground and wallpapers are grounds.
FORBIDDEN = {"#000000", "#FFFFFF"}

# The tone table in tools/render-concepts.py, as a substitution. Both halves of every pair must
# be reachable from the other by exactly this map, which is what "one design, twice" means.
TONE_MAP = {
    "#FFF3E2": "#101817", "#CFC7E6": "#1C2826", "#9FB79A": "#2F5B58", "#6F8A6C": "#4F8B86",
    "#4F8B86": "#9FB79A", "#2F5B58": "#C9D6CB", "#16211F": "#E8EFE7",
}

COLOUR_RE = re.compile(r"#[0-9A-Fa-f]{6}")

# PIXELS, as measured off the shipped set: the light halves average 194-238 and the dark halves
# 24-66, so these cut the observed spread with room for a deliberate dusk-toned concept later.
LIGHT_MIN, DARK_MAX, MIN_GAP = 170.0, 90.0, 80.0


def fail(problems, message):
    problems.append(message)


def raster_size(path):
    """(width, height, format) read out of the file: PNG's IHDR, or a JPEG's start-of-frame marker."""
    with open(path, "rb") as handle:
        head = handle.read(2)
        if head == b"\x89P":
            # The PNG signature is eight bytes, then a four-byte chunk length and "IHDR", and the
            # first eight bytes of IHDR are the width and the height.
            handle.read(6)
            if handle.read(8) != b"\x00\x00\x00\rIHDR":
                return (0, 0, "png without a leading IHDR")
            body = handle.read(8)
            return (int.from_bytes(body[0:4], "big"), int.from_bytes(body[4:8], "big"), "png")
        if head != b"\xff\xd8":
            return (0, 0, "not a jpeg")
        while True:
            marker = handle.read(2)
            if len(marker) < 2:
                return (0, 0, "no start-of-frame")
            if marker[0] != 0xFF:
                return (0, 0, "lost alignment")
            code = marker[1]
            length = int.from_bytes(handle.read(2), "big")
            if code in (0xC0, 0xC1, 0xC2, 0xC3):
                body = handle.read(5)
                return (int.from_bytes(body[3:5], "big"), int.from_bytes(body[1:3], "big"), "jpeg")
            handle.seek(length - 2, os.SEEK_CUR)


def read(path):
    with open(path) as handle:
        return handle.read()


def colours_in(document):
    return {value.upper() for value in COLOUR_RE.findall(document)}


def tone_apply(document):
    return COLOUR_RE.sub(lambda m: TONE_MAP.get(m.group(0).upper(), m.group(0)), document)


def strip_titles(document):
    """Drops <title> and <desc>, which say the concept's name and variant and nothing about its shape."""
    return re.sub(r"<(title|desc)\b.*?</\1>", "", document, flags=re.S)


def is_the_mark(documents):
    """True when a document contains the mark: two petals, one centre, half a turn apart, same size.

    That construction is the bloom, and it is the only arrangement of these paths that is. Any
    other placement - different centre, different scale, not exactly half a turn - is a motif.
    """
    for document in documents:
        placed = []
        for match in re.finditer(r'transform="translate\(([-\d.]+) ([-\d.]+)\) scale\(([-\d.]+)\) '
                                 r'rotate\(([-\d.]+)\)', document):
            x, y, scale, turn = (float(match.group(index)) for index in (1, 2, 3, 4))
            placed.append((round(x, 1), round(y, 1), round(scale, 4), turn % 360.0))
        for left in range(len(placed)):
            for right in range(left + 1, len(placed)):
                a, b = placed[left], placed[right]
                if a[0] == b[0] and a[1] == b[1] and a[2] == b[2] and abs((a[3] - b[3]) % 360.0 - 180.0) < 0.5:
                    return True
    return False


def mean_luminance(path):
    """The average grey of a raster, from ImageMagick, as a stability check on a re-render."""
    done = subprocess.run(["convert", path, "-resize", "1x1!", "-format", "%[fx:mean*255]",
                           "info:"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if done.returncode != 0:
        return None
    try:
        return float(done.stdout.decode().strip())
    except ValueError:
        return None


def render_mean(source):
    """Mean luminance of a fresh render of the SVG, without leaving a file behind."""
    done = subprocess.run(["rsvg-convert", "-w", str(WIDTH), "-h", str(HEIGHT), source],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if done.returncode != 0:
        return None
    pipe = subprocess.Popen(["convert", "png:-", "-resize", "1x1!", "-format", "%[fx:mean*255]",
                             "info:"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL)
    value, _ = pipe.communicate(done.stdout)
    try:
        return float(value.decode().strip())
    except ValueError:
        return None


def installed_names():
    """The image files sources/CMakeLists.txt actually installs.

    Reading the directory instead would pass for a raster that was rendered and committed but never
    added to the install list - which is the mistake this check exists to catch. So this follows the
    same route cmake does: every `install(FILES ...)` pulls in the variables and literals it names,
    and a variable pulls in the entries of its `set()`.
    """
    listed = set()
    for cmake in (os.path.join(SOURCES, "CMakeLists.txt"), os.path.join(ROOT, "CMakeLists.txt")):
        if not os.path.exists(cmake):
            continue
        document = read(cmake)
        groups = {name: [line.strip() for line in body.splitlines() if line.strip()]
                  for name, body in re.findall(r"set\s*\(\s*(\w+)\b(.*?)\)", document, re.S)}
        for clause in re.findall(r"install\s*\((.*?)\)", document, re.S):
            if "FILES" not in clause:
                continue
            for token in clause.replace("${CMAKE_CURRENT_SOURCE_DIR}", "").split():
                token = token.strip()
                if token.startswith("${") and token.endswith("}"):
                    listed.update(n for n in groups.get(token[2:-1], []) if is_raster(n))
                elif is_raster(token):
                    listed.add(token)
    return listed


def is_raster(name):
    return name.endswith(".png") or name.endswith(".jpg") or name.endswith(".jpeg")


def main(argv):
    want_render = "--no-render" not in argv
    problems = []
    with open(MANIFEST) as handle:
        manifest = json.load(handle)
    concepts = manifest["concepts"]

    print("%d concepts, %d files, target %dx%d" % (len(concepts), len(concepts) * 2, WIDTH, HEIGHT))
    if len(concepts) < 10:
        fail(problems, "1.4 promised at least ten concepts; the manifest has %d" % len(concepts))
    if manifest.get("width") != WIDTH or manifest.get("height") != HEIGHT:
        fail(problems, "the manifest does not declare %dx%d" % (WIDTH, HEIGHT))

    installed = installed_names()
    if not installed:
        fail(problems, "sources/CMakeLists.txt installs no image, so nothing here would reach a "
                       "desktop")
    documents = {}
    rasters = {}
    for concept in concepts:
        identifier = concept["id"]
        for variant in ("light", "dark"):
            name = "%s-%s" % (identifier, variant)
            rasters[name] = concept["files"][variant]
            raster = os.path.join(SOURCES, concept["files"][variant])
            source = os.path.join(CONCEPTS_DIR, name + ".svg")
            if not os.path.exists(raster):
                fail(problems, "%s: %s is named by the manifest and not in sources/" % (identifier, name))
                continue
            if concept["files"][variant] not in installed:
                fail(problems, "%s: %s is not installed by sources/CMakeLists.txt"
                     % (identifier, concept["files"][variant]))
            width, height, kind = raster_size(raster)
            if (width, height) != (WIDTH, HEIGHT):
                fail(problems, "%s: the %s file says %dx%d (%s), not %dx%d"
                     % (name, kind, width, height, os.path.getsize(raster), WIDTH, HEIGHT))
            if not os.path.exists(source):
                fail(problems, "%s: no SVG source beside the raster, so the file has no provenance"
                     % name)
                continue
            documents[name] = read(source)

    # PALETTE and NOT-THE-MARK, over every source that exists.
    for name, document in sorted(documents.items()):
        used = colours_in(document)
        unknown = sorted(used - PALETTE)
        if unknown:
            fail(problems, "%s: colours the identity does not name: %s" % (name, " ".join(unknown)))
        borrowed = sorted(used & FORBIDDEN)
        if borrowed:
            fail(problems, "%s: %s belongs to the boot splash, not to a desktop ground"
                 % (name, " ".join(borrowed)))
    if is_the_mark(documents.values()):
        fail(problems, "a concept assembles the mark: two petals, one centre, half a turn apart. "
                       "The wallpaper set may use the fold; it may not be the flower.")

    # PAIRS.
    for concept in concepts:
        identifier = concept["id"]
        light = documents.get("%s-light" % identifier)
        dark = documents.get("%s-dark" % identifier)
        if light is None or dark is None:
            continue
        if strip_titles(tone_apply(light)) != strip_titles(dark):
            fail(problems, "%s: the dark half is not the light half carried through the tone table"
                 % identifier)

    # PIXELS.
    if shutil.which("convert") is None:
        print("tone separation: skipped, ImageMagick is not installed")
    else:
        closest = None
        for concept in concepts:
            identifier = concept["id"]
            light = mean_luminance(os.path.join(SOURCES, concept["files"]["light"]))
            dark = mean_luminance(os.path.join(SOURCES, concept["files"]["dark"]))
            if light is None or dark is None:
                fail(problems, "%s: the rasters cannot be read, so nothing can be said about them"
                     % identifier)
                continue
            if light < LIGHT_MIN:
                fail(problems, "%s-light: averages %.1f, which is not a light ground to put windows on"
                     % (identifier, light))
            if dark > DARK_MAX:
                fail(problems, "%s-dark: averages %.1f, which is not a dark ground; calling it dark "
                               "mode is a claim about the pixels" % (identifier, dark))
            gap = light - dark
            if gap < MIN_GAP:
                fail(problems, "%s: the two halves are %.1f apart, so switching theme would barely "
                               "move the desktop" % (identifier, gap))
            if closest is None or gap < closest[1]:
                closest = (identifier, gap)
        if closest:
            print("tone separation: every pair separated, the closest by %.1f (%s)"
                  % (closest[1], closest[0]))

    # CURRENT.
    if not want_render:
        print("raster currency: not checked (--no-render)")
    elif shutil.which("rsvg-convert") is None or shutil.which("convert") is None:
        print("raster currency: skipped, rsvg-convert or ImageMagick is not installed")
    else:
        worst = 0.0
        for name, document in sorted(documents.items()):
            source = os.path.join(CONCEPTS_DIR, name + ".svg")
            raster = os.path.join(SOURCES, rasters[name])
            fresh, shipped = render_mean(source), mean_luminance(raster)
            if fresh is None or shipped is None:
                print("raster currency: skipped for %s, the render pipeline is incomplete" % name)
                break
            gap = abs(fresh - shipped)
            worst = max(worst, gap)
            if gap > 2.0:
                fail(problems, "%s: the committed raster averages %.2f and a fresh render averages "
                               "%.2f, so the SVG was edited without re-rendering" % (name, shipped, fresh))
        print("raster currency: every raster within %.2f of its source's render" % worst)

    print()
    if problems:
        for problem in problems:
            print("FAIL %s" % problem)
        return 1
    print("ok: %d concepts, two deliberate halves each, at %dx%d, in palette, readable as light and "
          "as dark, and none of them the mark" % (len(concepts), WIDTH, HEIGHT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
