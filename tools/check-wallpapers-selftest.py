#!/usr/bin/env python3
"""Proves that tools/check-wallpapers.py is capable of failing.

A checker which cannot report a problem is worse than no checker, because it is trusted. Every gate
in `check-wallpapers.py` is asserted here against a fixture broken in exactly that gate's way, and
the control case is asserted to pass clean. This is not ceremony: the first version of this set
shipped a pair-geometry gate that could not fire at all - byte equality under the tone table already
implies it - and one mutation here was itself at first invalid, appending a petal pair to a fixture
whose SVG has no path element to copy, so it quietly did nothing and the mark gate looked sound. A
self-test can fail for reasons of its own, and the only way to tell a dead gate from a dead test is
to make the test say exactly what it broke.

The fixture is synthetic rather than a copy of sources/, for two reasons: it is a few hundred
kilobytes instead of twelve megabytes, so ten mutated copies are cheap; and a mutation has to be
something this script can state exactly, which it cannot do if it is editing real artwork.

Usage: check-wallpapers-selftest.py [--keep]
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "check-wallpapers.py")

WIDTH, HEIGHT = 3840, 2160
CONCEPT_COUNT = 10

# The tone table, in the direction the generator uses. Kept here as well as in the checker on
# purpose: if the two ever disagree, the fixture stops being the thing the checker describes.
TONE_MAP = {
    "#FFF3E2": "#101817", "#CFC7E6": "#1C2826", "#9FB79A": "#2F5B58", "#6F8A6C": "#4F8B86",
    "#4F8B86": "#9FB79A", "#2F5B58": "#C9D6CB", "#16211F": "#E8EFE7",
}

# One petal outline, in a 1000-unit canvas. The checker's NOT-THE-MARK gate reads the transform, not
# the path data, so any real shape will do; this one is the brand's own fold so the fixture at least
# looks like the material it is meant to police.
PETAL = ("M91.07,60.41L305.21,60.41A178.22,178.22 0 0 1 483.43,238.63L483.43,443.36"
         "A41.72,41.72 0 0 1 441.71,485.08L269.29,485.08A178.22,178.22 0 0 1 91.07,306.87"
         "L91.07,60.41Z")


def svg_of(index, variant):
    """One concept as the generator would emit it: a ground, a wash, a motif, in palette colours."""
    light = variant == "light"
    pick = (lambda colour: colour if light else TONE_MAP[colour])
    base = pick("#FFF3E2" if index % 2 else "#CFC7E6")
    wash = pick("#9FB79A")
    motif = pick("#4F8B86")
    turn = 20.0 * index
    x, y = 400 + 300 * index, 500 + 120 * (index % 5)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d">\n'
            '<title>Fixture %d - %s</title>\n'
            '<rect x="0" y="0" width="%d" height="%d" fill="%s" opacity="1"/>\n'
            '<defs><linearGradient id="w%d" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
            'x2="%d" y2="%d"><stop offset="0" stop-color="%s" stop-opacity="0.6"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient></defs>\n'
            '<rect x="0" y="0" width="%d" height="%d" fill="url(#w%d)" opacity="1"/>\n'
            '<path d="%s" transform="translate(%d %d) scale(1.%d) rotate(%s) '
            'translate(-500 -500)" fill="%s" opacity="0.55"/>\n'
            '</svg>\n'
            % (WIDTH, HEIGHT, WIDTH, HEIGHT, index, variant, WIDTH, HEIGHT, base, index, WIDTH, HEIGHT,
               wash, base, WIDTH, HEIGHT, index, PETAL, x, y, index + 2, turn, motif))


def build_fixture(directory):
    """A complete, passing wallpaper set: ten concepts, twenty sources, twenty rasters, one manifest."""
    concepts = os.path.join(directory, "concepts")
    sources = os.path.join(directory, "sources")
    metadata = os.path.join(directory, "metadata")
    tools = os.path.join(directory, "tools")
    for path in (concepts, sources, metadata, tools):
        os.makedirs(path)
    # The fixture carries its own copy of the checker, because the checker finds its data relative to
    # where it is stored and a mutated set has to be judged by the rules it is being judged by.
    shutil.copy(CHECKER, os.path.join(tools, "check-wallpapers.py"))

    manifest = {"version": 1, "width": WIDTH, "height": HEIGHT, "concepts": []}
    names = []
    for index in range(1, CONCEPT_COUNT + 1):
        identifier = "fixture-%02d" % index
        entry = {"id": identifier, "title": "Fixture %d" % index, "note": "synthetic",
                 "files": {"light": "%s-light.png" % identifier,
                           "dark": "%s-dark.png" % identifier}}
        manifest["concepts"].append(entry)
        for variant in ("light", "dark"):
            source = os.path.join(concepts, "%s-%s.svg" % (identifier, variant))
            with open(source, "w") as handle:
                handle.write(svg_of(index, variant))
            names.append("%s-%s.png" % (identifier, variant))
    with open(os.path.join(metadata, "wallpapers.json"), "w") as handle:
        json.dump(manifest, handle, indent=1)

    with open(os.path.join(sources, "CMakeLists.txt"), "w") as handle:
        handle.write("set(CONCEPTS\n" + "".join("\t%s\n" % name for name in names) + ")\n\n"
                     "install(FILES ${CONCEPTS} DESTINATION /usr/share/backgrounds/cutefishos)\n")

    for name in names:
        # PNG straight out of rsvg, as tools/render-concepts.py ships it: the fixture has to be
        # judgeable by the same rules, including the one that re-renders and compares.
        subprocess.run(["rsvg-convert", "-w", str(WIDTH), "-h", str(HEIGHT),
                        "-o", os.path.join(sources, name),
                        os.path.join(concepts, name.replace(".png", ".svg"))], check=True)


def mutate(directory, case):
    """Breaks exactly one thing about a fixture, so that exactly one gate has to notice."""
    first = "fixture-01"

    def edit(name, old, new):
        path = os.path.join(directory, "concepts", name)
        document = open(path).read()
        assert old in document, "%s does not contain %r" % (name, old)
        # Write through a new file: never edit a fixture's SVG in place, so a stray shared inode
        # between copies cannot reach the tree it was copied from.
        with open(path + ".next", "w") as handle:
            handle.write(document.replace(old, new))
        os.replace(path + ".next", path)

    if case == "missing-source":
        os.remove(os.path.join(directory, "concepts", "%s-dark.svg" % first))
    elif case == "wrong-size":
        raster = os.path.join(directory, "sources", "%s-dark.png" % first)
        subprocess.run(["convert", raster, "-resize", "1920x1080!", raster + ".n"], check=True)
        os.replace(raster + ".n", raster)
    elif case == "borrowed-black":
        edit("%s-dark.svg" % first, 'fill="#101817"', 'fill="#000000"')
    elif case == "off-palette":
        edit("%s-dark.svg" % first, 'fill="#9FB79A"', 'fill="#FF00FF"')
    elif case == "halves-diverge":
        edit("%s-dark.svg" % first, 'stop-opacity="0.6"', 'stop-opacity="0.2"')
    elif case == "not-installed":
        path = os.path.join(directory, "sources", "CMakeLists.txt")
        document = open(path).read()
        with open(path + ".next", "w") as handle:
            handle.write(document.replace("\t%s-dark.png\n" % first, ""))
        os.replace(path + ".next", path)
    elif case == "same-file-twice":
        shutil.copy(os.path.join(directory, "sources", "%s-light.png" % first),
                    os.path.join(directory, "sources", "%s-dark.png" % first))
    elif case == "assembled-mark":
        # Two petals, one centre, the same size, half a turn apart: the brand mark, assembled.
        # Both halves get it with mapped colours, so the tone table still agrees and the only gate
        # left to object is the one whose whole job is to object.
        for variant, fill in (("light", "#4F8B86"), ("dark", "#9FB79A")):
            extra = ('<path d="%s" transform="translate(1900 1080) scale(1.8) rotate(0) '
                     'translate(-500 -500)" fill="%s" opacity="0.7"/>\n'
                     '<path d="%s" transform="translate(1900 1080) scale(1.8) rotate(180) '
                     'translate(-500 -500)" fill="%s" opacity="0.7"/>\n' % (PETAL, fill, PETAL, fill))
            path = os.path.join(directory, "concepts", "%s-%s.svg" % (first, variant))
            with open(path + ".next", "w") as handle:
                handle.write(open(path).read().replace("</svg>", extra + "</svg>"))
            os.replace(path + ".next", path)
    elif case == "edited-not-rendered":
        # The motif recoloured from the mid teal to the deep green, consistently across both halves,
        # so every source-only gate still agrees: palette, tone table, no mark. Only the pixels know
        # that the shipped raster is the picture somebody stopped painting.
        edit("%s-light.svg" % first, 'fill="#FFF3E2"', 'fill="#CFC7E6"')
        edit("%s-dark.svg" % first, 'fill="#101817"', 'fill="#1C2826"')
    else:
        raise AssertionError("no such case: %s" % case)


CASES = [
    ("control", None),
    ("missing-source", "no SVG source beside"),
    ("wrong-size", "not 3840x2160"),
    ("borrowed-black", "belongs to the boot splash"),
    ("off-palette", "colours the identity does not name"),
    ("halves-diverge", "carried through the tone table"),
    ("not-installed", "is not installed by sources/CMakeLists.txt"),
    ("same-file-twice", "not a dark ground"),
    ("assembled-mark", "assembles the mark"),
    ("edited-not-rendered", "edited without re-rendering"),
]


def run_checker(directory, render):
    command = [sys.executable, os.path.join(directory, "tools", "check-wallpapers.py")]
    if not render:
        command.append("--no-render")
    done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.returncode, done.stdout.decode()


def main(argv):
    keep = "--keep" in argv
    for tool in ("rsvg-convert", "convert"):
        if shutil.which(tool) is None:
            print("ok: skipped, %s is not installed" % tool)
            return 0

    base = tempfile.mkdtemp(prefix="mori-wallpapers-selftest-")
    pristine = os.path.join(base, "pristine")
    print("building the fixture (one raster per file, %d x %d)" % (WIDTH, HEIGHT))
    build_fixture(pristine)

    failures = []
    for case, expectation in CASES:
        directory = os.path.join(base, "case-" + case)
        shutil.copytree(pristine, directory, symlinks=True)
        if case != "control":
            mutate(directory, case)
        # Only the two cases about pixels pay for a re-render; the rest of the gates are source-only.
        render = case in ("control", "edited-not-rendered")
        code, output = run_checker(directory, render)
        reported = [line for line in output.splitlines() if line.startswith("FAIL")]
        detail = "\n    ".join(reported[:4]) or "the checker said nothing"
        if expectation is None:
            if code != 0:
                failures.append("control: the unmutated fixture should pass, and the checker said:\n"
                                "    %s" % detail)
            else:
                print("  ok   control passes clean")
        elif code == 0:
            failures.append("%s: the checker accepted a set this script broke, so the gate looking "
                            "for %r never fires" % (case, expectation))
        elif not any(expectation in line for line in reported):
            failures.append("%s: failed, but not for the reason this case is about; wanted %r, got:\n"
                            "    %s" % (case, expectation, detail))
        else:
            print("  ok   %-20s -> %s" % (case, next(line[5:110] for line in reported
                                                     if expectation in line)))

    if failures:
        for failure in failures:
            print("\nFAIL %s" % failure)
        if keep:
            print("fixture kept at %s" % base)
        return 1
    print("\nok: %d cases, and every gate in check-wallpapers.py was seen to fire at the thing it is "
          "there for" % len(CASES))
    if keep:
        print("fixture kept at %s" % base)
    else:
        shutil.rmtree(base, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
