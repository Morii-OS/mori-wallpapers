#!/usr/bin/env python3
"""Renders the paired wallpaper concepts at 3840x2160 from the bloom's own petal geometry.

Read this before changing anything in here, because the rules are the point:

* **A wallpaper is never the mark.** The Mori Bloom is four petals around a gutter, and it is
  the thing the desktop is named after. Putting it behind a window would put a second logo in
  the same view as the real one, which the identity forbids. So this script takes the *petal*
  - one fold, the same path data, unmodified - and treats it as a design motif. Ten concepts,
  none of which is the flower.
* **The geometry is not invented here.** The two path strings in `concepts/motif.json` are the
  petal outlines of `mori-toolkit/data/brand/mori-bloom.svg`, and the radii come from that
  repository's `geometry.json`. If the master's fold changes, this file changes with it and the
  wallpapers change with it; nothing in here redraws a petal by hand.
* **Light and dark are one design, twice.** Each concept is written once and handed both tone
  tables. The tables differ in structure, not in luck: a light concept puts its weight down and
  its ground up, a dark concept does the reverse, and both stay inside the palette so that the
  same drawing reads as the same wallpaper when the desktop changes its mind. `tools/
  check-wallpapers.py` measures that the two variants of a concept agree in structure.
* **Only the palette's colours.** `#FFF3E2`, `#CFC7E6`, `#9FB79A`, `#6F8A6C`, `#4F8B86`,
  `#2F5B58`, `#16211F`, `#1C2826`, `#101817`, `#C9D6CB`, `#E8EFE7`. No pure black and no pure
  white: those are the boot splash's ground, not the desktop's. The accent is deliberately
  absent - it is the user's highlight colour and must not be baked into artwork.
* **Deterministic.** No random numbers: every "scattered" placement comes from a fixed integer
  sequence, so re-running this produces the same files, and CI can prove it.

Usage:
    tools/render-concepts.py [--only=CONCEPT] [--format=jpg|png] [--out=DIRECTORY]

Needs rsvg-convert (librsvg2-bin) and, for JPEG, ImageMagick's convert. The SVG sources are
written to concepts/ whether or not the rasters are.
"""

import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONCEPTS_DIR = os.path.join(ROOT, "concepts")
METADATA = os.path.join(ROOT, "metadata", "wallpapers.json")

WIDTH, HEIGHT = 3840, 2160
VIEWBOX = "0 0 %d %d" % (WIDTH, HEIGHT)

# The two tone tables. Same eight colours, assigned opposite ways: what is a shape in the light
# ground is a ground in the dark one.
TONES = {
    "light": {
        "ground": "#FFF3E2",
        "deep": "#CFC7E6",
        "mid": "#9FB79A",
        "hard": "#6F8A6C",
        "cool": "#4F8B86",
        "coolDeep": "#2F5B58",
        "ink": "#16211F",
        "hair": "#6F8A6C",
    },
    "dark": {
        "ground": "#101817",
        "deep": "#1C2826",
        "mid": "#2F5B58",
        "hard": "#4F8B86",
        "cool": "#9FB79A",
        "coolDeep": "#C9D6CB",
        "ink": "#E8EFE7",
        "hair": "#4F8B86",
    },
}

# Placed petals are drawn at a fraction of full strength: a wallpaper sits behind windows, and a
# petal at opacity 1 would be a poster. The range is the one the identity measured for the bloom's
# own fold (B petals 0.83-0.97, A petals 0.15-0.32), reused rather than invented.
PETAL_ALPHA = (0.15, 0.32, 0.55, 0.83)


def motif():
    with open(os.path.join(CONCEPTS_DIR, "motif.json")) as handle:
        return json.load(handle)


def esc(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;")


def svg(body, title):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%s">\n'
            '<title>%s</title>\n%s\n</svg>\n' % (WIDTH, HEIGHT, VIEWBOX, esc(title), body))


def rect(fill, opacity=1.0, x=0, y=0, w=WIDTH, h=HEIGHT):
    return ('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" opacity="%g"/>'
            % (x, y, w, h, fill, opacity))


def linear_gradient(gid, stops, x1, y1, x2, y2):
    body = ['<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%g" y1="%g" x2="%g" y2="%g">'
            % (gid, x1, y1, x2, y2)]
    for offset, colour, opacity in stops:
        body.append('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>'
                    % (offset, colour, opacity))
    body.append("</linearGradient>")
    return "".join(body)


def petal(shape, x, y, scale, rotate, fill, opacity):
    """One petal of the master, moved. The path data is never edited: everything here is a transform."""
    return ('<path d="%s" transform="translate(%g %g) scale(%g) rotate(%g) translate(-500 -500)" '
            'fill="%s" opacity="%g"/>' % (shape, x, y, scale, rotate, fill, opacity))


def sequence(step, spread):
    """A fixed integer sequence, so 'scattered' means the same thing on every machine.

    Endless on purpose: a concept that took a count would have to know in advance how many numbers
    it would want, and getting that wrong is a StopIteration at render time rather than a bug
    anyone reads about first.
    """
    value = step
    while True:
        value = (value * 1103515245 + 12345) & 0x7FFFFFFF
        yield (value % spread) / float(spread)


# --------------------------------------------------------------------------------------
# The twelve concepts. Each takes the tone table and returns the SVG body.

def bloom_drift(T):
    """Three petals the frame cuts, each a quarter turn further than the last.

    The largest scale the petal takes: at this size its fold is the picture, and the gradient
    across it is the reason the geometry record exists.
    """
    shapes = motif()["petals"]
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "drift", [(0.0, T["deep"], 1.0), (1.0, T["ground"], 1.0)], 0, HEIGHT, WIDTH, 0))
    body.append(rect("url(#drift)", 1.0))
    for index, (x, y, scale, turn) in enumerate((
            (760, 640, 2.6, 0), (2680, 1520, 2.0, 90), (1720, 300, 1.5, 200))):
        body.append(petal(shapes[index % 2], x, y, scale, turn,
                          (T["hard"], T["cool"], T["mid"])[index], PETAL_ALPHA[index + 1]))
    return "\n".join(body)


def petal_meadow(T):
    """A field of small petals on a grid, every one of them a little somewhere else.

    The grid is what makes it calm; the offsets are what stop it being a tablecloth.
    """
    shapes = motif()["petals"]
    body = [rect(T["ground"])]
    columns, rows = 5, 3
    step_x, step_y = WIDTH / float(columns), HEIGHT / float(rows)
    jitter = sequence(7, 100000)
    for row in range(rows):
        for column in range(columns):
            dx = next(jitter) * step_x * 0.10
            dy = next(jitter) * step_y * 0.10
            centre_x = column * step_x + step_x / 2.0 + dx
            centre_y = row * step_y + step_y / 2.0 + dy
            turn = (column * 40 + row * 65) % 360
            scale = 0.42 + 0.10 * ((column + row) % 3)
            body.append(petal(shapes[(column + row) % 2], centre_x, centre_y, scale, turn,
                              T["mid"] if (column + row) % 2 else T["cool"],
                              PETAL_ALPHA[(column + row) % 4]))
    return "\n".join(body)


def fold_horizon(T):
    """The petal's own fold, straightened into four bands and laid down like a horizon.

    Every band edge is a radius from the geometry record, so the curve is the mark's curve even
    though nothing here is a flower.
    """
    radius = motif()["geometry"]["sideRadius"] * 4.2
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "sky", [(0.0, T["deep"], 0.9), (1.0, T["ground"], 0.0)], 0, 0, 0, HEIGHT))
    body.append(rect("url(#sky)"))
    for index, base in enumerate((1180, 1420, 1700, 1980)):
        fill = (T["hard"], T["mid"], T["cool"], T["coolDeep"])[index]
        body.append('<path d="M0,%d C%d,%d %d,%d %d,%d L%d,%d L0,%d Z" fill="%s" opacity="%g"/>'
                    % (base, WIDTH * 0.28, base - radius * 0.42, WIDTH * 0.72, base - radius * 0.18,
                       WIDTH, base - radius * 0.3, WIDTH, HEIGHT, HEIGHT, fill,
                       PETAL_ALPHA[index]))
    return "\n".join(body)


def meridian_rings(T):
    """Concentric rings off-centre, thin, the way a fold opens outward from one corner."""
    body = [rect(T["ground"])]
    centre_x, centre_y = WIDTH * 0.72, HEIGHT * 0.24
    for index in range(26):
        radius = 190 + index * 210
        colour = (T["mid"], T["cool"], T["hard"])[index % 3]
        body.append('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="%g" '
                    'opacity="%g"/>' % (centre_x, centre_y, radius, colour,
                                        2 + (index % 4) * 6, PETAL_ALPHA[index % 4] * 0.7))
    body.append(petal(motif()["petals"][1], centre_x, centre_y, 0.9, 15, T["coolDeep"], 0.55))
    return "\n".join(body)


def strata(T):
    """Uneven horizontal strata with hairlines between: the palette, stacked.

    Nothing curved. This is the concept for a desk where the windows do the drawing.
    """
    heights = (300, 210, 460, 180, 520, 260, 380, 250, 440, 200)
    body = [rect(T["ground"])]
    y = 0
    for index, height in enumerate(heights):
        fill = (T["deep"], T["mid"], T["hard"], T["cool"], T["coolDeep"])[index % 5]
        body.append(rect(fill, PETAL_ALPHA[index % 4], 0, y, WIDTH, height))
        body.append('<rect x="0" y="%g" width="%d" height="3" fill="%s" opacity="0.83"/>'
                    % (y, WIDTH, T["hair"]))
        y += height
    return "\n".join(body)


def bloom_aperture(T):
    """Petals receding along a diagonal, each one turned and shrunk from the last.

    This concept is the reason the "never the mark" rule is written down. The first version shared
    one centre and turned each petal by 27 degrees, which is exactly how the bloom is assembled:
    the nested petals closed into a flower, and the wallpaper became a second logo behind the
    windows. Turning about a moving point instead of a shared one keeps the mechanism - the same
    path, the same four-fold step - without the rosette.
    """
    shape = motif()["petals"][0]
    body = [rect(T["ground"])]
    for index in range(14):
        centre_x = WIDTH * (0.26 + 0.045 * index)
        centre_y = HEIGHT * (0.80 - 0.042 * index)
        scale = 2.30 - index * 0.145
        turn = index * 27.0
        fill = (T["mid"], T["cool"], T["hard"], T["coolDeep"])[index % 4]
        body.append(petal(shape, centre_x, centre_y, scale, turn, fill,
                          0.15 + 0.05 * (index % 4)))
    return "\n".join(body)


def tide(T):
    """Two wide smoothsteps crossing, the only concept whose shapes are not petals.

    Included because a wallpaper set needs one that is almost nothing: the desktop's own
    translucency does most of the work on any busy picture.
    """
    body = [rect(T["ground"])]
    body.append('<defs>%s%s</defs>' % (
        linear_gradient("tide-a", [(0.0, T["deep"], 0.0), (0.5, T["mid"], 0.55),
                                   (1.0, T["deep"], 0.0)], 0, 0, WIDTH, HEIGHT),
        linear_gradient("tide-b", [(0.0, T["cool"], 0.0), (0.45, T["cool"], 0.4),
                                   (1.0, T["ground"], 0.0)], 0, HEIGHT, WIDTH, 0)))
    body.append(rect("url(#tide-a)"))
    body.append(rect("url(#tide-b)"))
    return "\n".join(body)


def lattice(T):
    """The petal's two fold radii, interlaced: a grid made of the mark's own corner language."""
    # The radius is the mark's own, grown until the quarter-turn each line ends in is a third of
    # the grid pitch wide. At the master's scale the arcs were a detail on graph paper; the whole
    # point of the concept is the weave, not the grid.
    radius = motif()["geometry"]["sideRadius"] * 3.2
    body = [rect(T["ground"])]
    step = 300
    for index, x in enumerate(range(-step, WIDTH + step, step)):
        colour = (T["mid"], T["cool"], T["hard"])[index % 3]
        body.append('<path d="M%d,0 L%d,%d A%g,%g 0 0 1 %d,%d" fill="none" stroke="%s" '
                    'stroke-width="12" opacity="%g"/>'
                    % (x, x, HEIGHT - radius, radius, radius, x + radius, HEIGHT, colour,
                       PETAL_ALPHA[index % 4]))
    for index, y in enumerate(range(-step, HEIGHT + step, step)):
        colour = (T["hard"], T["mid"], T["coolDeep"])[index % 3]
        body.append('<path d="M0,%d L%d,%d A%g,%g 0 0 0 %d,%d" fill="none" stroke="%s" '
                    'stroke-width="12" opacity="%g"/>'
                    % (y, WIDTH - radius, y, radius, radius, WIDTH, y + radius, colour,
                       PETAL_ALPHA[(index + 2) % 4]))
    return "\n".join(body)


def night_bloom(T):
    """Petals at four strengths, placed by a rule rather than scattered by chance.

    The four strengths are the fold's measured alphas, which is what makes the field look lit
    from inside rather than sprinkled.
    """
    shapes = motif()["petals"]
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "field", [(0.0, T["deep"], 1.0), (0.55, T["ground"], 1.0), (1.0, T["deep"], 1.0)],
        0, 0, 0, HEIGHT))
    body.append(rect("url(#field)"))
    placements = sequence(104729, 1000000)
    for index in range(46):
        centre_x = next(placements) * WIDTH
        centre_y = next(placements) * HEIGHT
        scale = 0.1 + next(placements) * 0.55
        turn = next(placements) * 360.0
        alpha = PETAL_ALPHA[index % 4]
        body.append(petal(shapes[index % 2], centre_x, centre_y, scale, turn,
                          (T["mid"], T["cool"], T["hard"], T["coolDeep"])[index % 4], alpha))
    return "\n".join(body)


def quiet_centre(T):
    """A large even field with one low-contrast petal off-centre and nothing else.

    The default of the set: it has to look right behind a dock, a menu bar and eleven windows,
    which is the one test a wallpaper actually has to pass.
    """
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "quiet", [(0.0, T["deep"], 0.75), (1.0, T["ground"], 0.0)], WIDTH, 0, 0, HEIGHT))
    body.append(rect("url(#quiet)"))
    body.append(petal(motif()["petals"][0], WIDTH * 0.30, HEIGHT * 0.62, 2.2, 18,
                      T["hard"], 0.15))
    body.append('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-width="5" '
                'opacity="0.32"/>' % (WIDTH * 0.30, HEIGHT * 0.62, 620, T["hair"]))
    return "\n".join(body)


def petal_orbit(T):
    """Petals marching along one ellipse, each turned to face where it is going.

    Every other concept places its petals on a grid (petal-meadow, lattice), by a scatter
    (night-bloom), along a diagonal (bloom-aperture) or at one point (bloom-drift, quiet-centre).
    This is the one whose placements come from a curve, and the curve is drawn as a hairline so the
    rule that placed them is visible rather than implied. The turn follows the tangent, so the
    petals read as travelling rather than as fallen.

    It is also the set's test of the "never the mark" rule. Petals arranged around a centre are what
    a bloom looks like, so three things keep this from becoming one: the petals sit on an *ellipse*
    and not a circle, they are each turned by the tangent instead of by a step about the shared
    centre, and the two petal outlines alternate, which a mark never does.
    """
    shapes = motif()["petals"]
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "orbit", [(0.0, T["deep"], 0.85), (1.0, T["ground"], 0.0)],
        WIDTH * 0.5, HEIGHT * 0.5, 0, 0))
    body.append(rect("url(#orbit)"))

    centre_x, centre_y = WIDTH * 0.50, HEIGHT * 0.50
    radius_x, radius_y = WIDTH * 0.33, HEIGHT * 0.29
    body.append('<ellipse cx="%g" cy="%g" rx="%g" ry="%g" fill="none" stroke="%s" '
                'stroke-width="4" opacity="0.32"/>' % (centre_x, centre_y, radius_x, radius_y,
                                                        T["hair"]))
    steps = 16
    for index in range(steps):
        angle = 2.0 * math.pi * index / steps
        centre_petal_x = centre_x + radius_x * math.cos(angle)
        centre_petal_y = centre_y + radius_y * math.sin(angle)
        # Two cycles round the frame, so the sizes alternate the way a travelling sequence does
        # rather than growing once and jumping back at the seam.
        scale = 0.26 + 0.16 * (0.5 + 0.5 * math.sin(2.0 * angle))
        turn = math.degrees(angle) + 90.0
        fill = (T["mid"], T["cool"], T["hard"], T["coolDeep"])[index % 4]
        body.append(petal(shapes[index % 2], centre_petal_x, centre_petal_y, scale, turn, fill,
                          PETAL_ALPHA[index % 4]))
    # The ellipse's other focus, empty: the frame says where the orbit is looking from.
    offset = math.sqrt(max(radius_x * radius_x - radius_y * radius_y, 0.0))
    body.append('<circle cx="%g" cy="%g" r="%g" fill="%s" opacity="0.22"/>'
                % (centre_x - offset, centre_y, 26, T["cool"]))
    return "\n".join(body)


def fold_split(T):
    """One fold across the whole frame: the ground above it, weight below.

    fold-horizon lays the petal's fold down four times, small enough to be a horizon. This is the
    same curve once, grown until it divides the picture, with a second copy lower down at a lower
    strength so the division has a shelf rather than an edge. Nothing is placed on top of it: the
    concept exists to show the fold at a size where it is the whole design, and the only mark on the
    frame is the fold's own hairline.
    """
    radius = motif()["geometry"]["sideRadius"] * 9.0
    body = [rect(T["ground"])]
    body.append('<defs>%s</defs>' % linear_gradient(
        "fold-sky", [(0.0, T["deep"], 0.55), (1.0, T["ground"], 0.0)], 0, 0, 0, HEIGHT * 0.6))
    body.append(rect("url(#fold-sky)"))

    def fold(base, fill, opacity):
        return ('<path d="M0,%g C%g,%g %g,%g %d,%g L%d,%d L0,%d Z" fill="%s" opacity="%g"/>'
                % (base, WIDTH * 0.26, base - radius * 0.38, WIDTH * 0.68, base + radius * 0.20,
                   WIDTH, base - radius * 0.06, WIDTH, HEIGHT, HEIGHT, fill, opacity))

    body.append(fold(HEIGHT * 0.62, T["deep"], 0.90))
    body.append(fold(HEIGHT * 0.80, T["mid"], 0.55))
    # The fold's own edge, on top of both: this concept is the line, so the line is drawn.
    body.append('<path d="M0,%g C%g,%g %g,%g %d,%g" fill="none" stroke="%s" stroke-width="6" '
                'opacity="0.83"/>'
                % (HEIGHT * 0.62, WIDTH * 0.26, HEIGHT * 0.62 - radius * 0.38,
                   WIDTH * 0.68, HEIGHT * 0.62 + radius * 0.20, WIDTH,
                   HEIGHT * 0.62 - radius * 0.06, T["hair"]))
    return "\n".join(body)


CONCEPTS = (
    ("bloom-drift", "Bloom Drift", bloom_drift,
     "Three petals the frame cuts, each a quarter turn further than the last."),
    ("petal-meadow", "Petal Meadow", petal_meadow,
     "A grid of small petals, every one of them a little somewhere else."),
    ("fold-horizon", "Fold Horizon", fold_horizon,
     "The petal's fold straightened into four bands and laid down like a horizon."),
    ("meridian-rings", "Meridian Rings", meridian_rings,
     "Concentric rings off-centre, opening from one corner of the panel."),
    ("strata", "Strata", strata,
     "Uneven horizontal strata of the palette, with hairlines between."),
    ("bloom-aperture", "Bloom Aperture", bloom_aperture,
     "Petals receding along a diagonal, each turned and shrunk from the last."),
    ("tide", "Tide", tide,
     "Two wide smoothsteps crossing. The quietest thing in the set."),
    ("lattice", "Lattice", lattice,
     "The petal's two fold radii interlaced into a grid."),
    ("night-bloom", "Night Bloom", night_bloom,
     "Petals at the four strengths the master's fold is measured at."),
    ("quiet-centre", "Quiet Centre", quiet_centre,
     "One low-contrast petal off-centre in an even field. The set's default."),
    ("petal-orbit", "Petal Orbit", petal_orbit,
     "Petals marching along one ellipse, each turned to face where it is going."),
    ("fold-split", "Fold Split", fold_split,
     "The petal's fold drawn once, at the size where it divides the frame."),
)


def render(source, path, fmt):
    """Rasterises the committed SVG, not a copy of it, so the file in concepts/ is the provenance.

    The two steps are one pipe: rsvg-convert has no JPEG writer, and asking it for PNG then
    converting the PNG would leave a PNG behind on the way to a JPEG we then have to delete.
    """
    if fmt == "png":
        subprocess.run(["rsvg-convert", "-w", str(WIDTH), "-h", str(HEIGHT),
                        "-o", path, source], check=True)
        return
    reader = subprocess.Popen(["rsvg-convert", "-w", str(WIDTH), "-h", str(HEIGHT), source],
                              stdout=subprocess.PIPE)
    writer = subprocess.Popen(["convert", "-quality", "90", "-", path],
                              stdin=reader.stdout, stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE)
    reader.stdout.close()
    failed = writer.communicate()[1]
    if writer.returncode != 0:
        raise SystemExit("convert failed for %s: %s" % (path, failed.decode().strip()))
    reader.wait()


def main(argv):
    only = None
    # PNG, which is what the identity asks of a wallpaper (mori-boot-theme/docs/IDENTITY.md
    # section 3) and what these flat graphics want anyway: gradients and hard edges are exactly what
    # JPEG rings on. The whole set is 6.8 MB as PNG against 4.0 MB as JPEG, which is not a
    # difference worth a visible artefact on a 4K panel.
    fmt = "png"
    out = os.path.join(ROOT, "sources")
    for arg in argv:
        if arg.startswith("--only="):
            only = arg.split("=", 1)[1].split(",")
        elif arg.startswith("--format="):
            fmt = arg.split("=", 1)[1]
        elif arg.startswith("--out="):
            out = arg.split("=", 1)[1]
    if not os.path.exists(os.path.join(CONCEPTS_DIR, "motif.json")):
        raise SystemExit("concepts/motif.json is missing: the wallpapers have no geometry to draw")
    os.makedirs(out, exist_ok=True)

    entries = []
    for concept_id, title, draw, note in CONCEPTS:
        if only and concept_id not in only:
            continue
        record = {"id": concept_id, "title": title, "note": note, "files": {}}
        for variant, tones in TONES.items():
            name = "%s-%s" % (concept_id, variant)
            document = svg(draw(tones), "%s - %s" % (title, variant))
            source = os.path.join(CONCEPTS_DIR, name + ".svg")
            with open(source, "w") as handle:
                handle.write(document)
            render(source, os.path.join(out, name + "." + fmt), fmt)
            record["files"][variant] = "%s.%s" % (name, fmt)
        entries.append(record)
        print("rendered %s (%s)" % (concept_id, fmt))

    with open(METADATA, "w") as handle:
        json.dump({"version": 1, "width": WIDTH, "height": HEIGHT, "concepts": entries},
                  handle, indent=1)
        handle.write("\n")
    print("wrote %s with %d concepts" % (os.path.relpath(METADATA, ROOT), len(entries)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
