#!/usr/bin/env python3
"""Installs the package into a throwaway root and asks whether the manifest's files arrived.

The other checks judge the artwork. This one judges the packaging claim: `metadata/wallpapers.json`
says ten concepts with a light and a dark raster each, `sources/CMakeLists.txt` says what installs,
and the appearance service reads the catalogue out of `/usr/share/backgrounds/cutefishos` at run
time. Those three agree today because this script says so on every push, not because somebody
remembered to add a line.

Run by path, never inlined into a CI step, so the same command works in a container and on a laptop.

Usage: check-install.py [DESTDIR]
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TARGET = "/usr/share/backgrounds/cutefishos"


def run(command, **kwargs):
    print("$ " + " ".join(command))
    subprocess.run(command, cwd=ROOT, check=True, **kwargs)


def main(argv):
    if shutil.which("cmake") is None:
        print("ok: skipped, cmake is not installed")
        return 0

    staging = argv[0] if argv else tempfile.mkdtemp(prefix="mori-wallpapers-install-")
    build = os.path.join(staging, "build")
    run(["cmake", "-S", ".", "-B", build], stdout=subprocess.DEVNULL)
    run(["cmake", "--install", build, "--prefix", "/usr"], stdout=subprocess.DEVNULL,
        env=dict(os.environ, DESTDIR=staging))

    directory = os.path.join(staging, TARGET.lstrip("/"))
    if not os.path.isdir(directory):
        raise SystemExit("nothing installed into %s" % TARGET)
    installed = set(os.listdir(directory))

    with open(os.path.join(ROOT, "metadata", "wallpapers.json")) as handle:
        manifest = json.load(handle)

    problems = []
    missing = [name for entry in manifest["concepts"] for name in entry["files"].values()
               if name not in installed]
    if missing:
        problems.append("the manifest names %d rasters that did not install: %s"
                        % (len(missing), " ".join(sorted(missing))))
    for name, size in sorted((n, os.path.getsize(os.path.join(directory, n))) for n in installed):
        if size == 0:
            problems.append("%s installed empty" % name)
    if "wallpapers.json" not in installed:
        problems.append("the catalogue itself does not install beside its rasters, so a service "
                        "reading %s at runtime finds files it cannot group into concepts" % TARGET)

    print("%d files in %s, %d named by the manifest"
          % (len(installed), TARGET, len(manifest["concepts"]) * 2))
    if argv:
        shutil.rmtree(build, ignore_errors=True)
    else:
        shutil.rmtree(staging, ignore_errors=True)

    if problems:
        for problem in problems:
            print("FAIL %s" % problem)
        return 1
    print("ok: every concept the catalogue names is on the path the shell will look for it at")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
