#!/bin/sh
# Builds Flipspire with Nuitka for the machine this runs on and lays out the
# archive's contents in out/. The players need no Python.
#
#   sh asciiverse/build.sh            (macOS, Windows in Git Bash; PYTHON=... to choose one)
#   asciiverse/build-linux.sh         (Linux: this script in the manylinux container)
#
# The result is a folder, not one file (Nuitka's --standalone): one file would
# unpack itself into the temporary folder at every start.
set -eu
cd "$(dirname "$0")/.."
: "${PYTHON:=python3}" "${JOBS:=0}"
[ "$JOBS" = 0 ] && JOBS=$("$PYTHON" -c 'import os; print(os.cpu_count())')

"$PYTHON" -m pip install --quiet --disable-pip-version-check "nuitka[onefile]==4.4.4"

# What the game never uses, but Python's library would bring along: OpenSSL
# (hashlib), bz2, lzma and uuid. The text codecs
# stay: Python needs the one of the system's language on Windows. _bisect is the
# fast version of a module, which Nuitka leaves out unless asked.
rm -rf build out
"$PYTHON" -m nuitka --standalone --assume-yes-for-downloads --quiet --jobs="$JOBS" \
  --output-dir=build --output-filename=flipspire \
  --include-module=_bisect \
  --nofollow-import-to=_hashlib,_ssl,_bz2,_lzma,_uuid,unittest \
  --report=build/report.xml \
  flipspire.py

mkdir out
cp -R build/flipspire.dist/. out/
cp LICENSE PATCHES.md out/
"$PYTHON" - <<'PY'
"""The licenses of Python and, where the build brings it along, of ncurses."""
import glob, os, shutil, sys, sysconfig
for folder in (sysconfig.get_path("stdlib"), sys.base_prefix):
    found = [os.path.join(folder, name) for name in ("LICENSE.txt", "LICENSE") if os.path.isfile(os.path.join(folder, name))]
    if found:
        shutil.copy(found[0], "out/LICENSE-python.txt")
        break
else:
    sys.exit("Python's license file was not found")
if glob.glob("out/libncurses*") or glob.glob("out/libtinfo*"):
    shutil.copy("asciiverse/LICENSE-ncurses.txt", "out/")
PY
