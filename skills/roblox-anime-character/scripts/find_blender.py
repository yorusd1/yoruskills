"""Finds Blender on this computer. Used by the other scripts; run it alone to see which one they will take.

    python find_blender.py

Order: the environment variable BLENDER, then `blender` on the path, then the usual places on Windows, macOS and Linux (the newest version wins).
"""
import glob
import os
import re
import shutil
import subprocess
import sys

PLACES = [
    r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
    r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
    "/Applications/Blender*.app/Contents/MacOS/Blender",
    os.path.expanduser("~/Applications/Blender*.app/Contents/MacOS/Blender"),
    "/usr/bin/blender", "/snap/bin/blender", os.path.expanduser("~/blender-*/blender"), "/opt/blender*/blender",
]


def find():
    """The path of Blender, or None."""
    named = os.environ.get("BLENDER") or os.environ.get("BLENDER_BIN")
    if named and os.path.isfile(named):
        return named
    on_path = shutil.which("blender")
    if on_path:
        return on_path
    found = [p for pattern in PLACES for p in glob.glob(pattern)]
    number = lambda p: [int(x) for x in re.findall(r"\d+", os.path.basename(os.path.dirname(p)))] or [0]
    return max(found, key=number) if found else None


def version(path):
    """(major, minor) of that Blender, or None."""
    try:
        text = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=120).stdout
    except OSError:
        return None
    hit = re.search(r"Blender (\d+)\.(\d+)", text)
    return (int(hit[1]), int(hit[2])) if hit else None


def run(script, *args, blend=None):
    """Runs a script inside Blender, without a window. Its printed lines come through; what Blender says about itself stays out. Ends the program when the script failed."""
    path = find()
    if path is None:
        sys.exit("Blender was not found. Install it from blender.org (4.2 or newer), or put its full path into the environment variable BLENDER.")
    here = os.path.dirname(os.path.abspath(__file__))
    call = [path, "-b", "--factory-startup", *([str(blend)] if blend else []), "--python-exit-code", "1",
            "--python-expr", f"import sys; sys.path.insert(0, {here!r})", "-P", str(script), "--", *map(str, args)]
    done = subprocess.run(call, capture_output=True, text=True, encoding="utf-8", errors="replace")
    quiet = ("Blender ", "Read blend", "Info: ", "Saved ", "Fra:", "Warning: ")
    for line in done.stdout.splitlines():
        if line.strip() and not line.startswith(quiet):
            print(line)
    if done.returncode:
        sys.exit("Inside Blender: " + "\n".join(done.stderr.splitlines()[-12:]))


if __name__ == "__main__":
    at = find()
    print(f"{at}  version {version(at)}" if at else "no Blender found: install 4.2 or newer from blender.org, or set BLENDER to its full path")
    sys.exit(0 if at else 1)
