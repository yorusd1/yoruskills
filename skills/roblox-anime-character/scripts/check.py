"""Is everything here that this skill needs? Run it once before the first character.

    python check.py

Looks for Blender, the three Python packages, and the skills the single steps use. Changes nothing and installs nothing: it prints what to do.
"""
import importlib.util
import os
import sys

import find_blender

SKILLS = {
    "roblox-anime-wardrobe": "concept, clothes, face, Roblox",
    "blender-image-to-3d": "reading the picture, the check against the drawing",
    "model-characters": "body and hair",
    "sculpt-models": "muscles",
    "game-asset-modeling": "clothes and gear",
    "uv-guided-texturing": "painting the sheet and the face",
    "keyframe-coach": "animations",
}
PACKAGES = {"numpy": "numpy", "cv2": "opencv-python", "PIL": "pillow"}
VAULT = "https://github.com/yorusd1/yoruskills"


def main():
    if sys.argv[1:] in (["-h"], ["--help"]):
        return print(__doc__)
    fine = True

    at = find_blender.find()
    v = find_blender.version(at) if at else None
    if v is None:
        fine = False
        print("MISSING  Blender 4.2 or newer: blender.org (free). Already there? Put its full path into the environment variable BLENDER.")
    elif v < (4, 2):
        fine = False
        print(f"OLD      Blender {v[0]}.{v[1]} at {at}: this skill needs 4.2 or newer.")
    else:
        print(f"ok       Blender {v[0]}.{v[1]}: {at}")

    lacking = [pip for name, pip in PACKAGES.items() if importlib.util.find_spec(name) is None]
    if lacking:
        fine = False
        print("MISSING  Python packages:  python -m pip install " + " ".join(lacking))
    else:
        print("ok       Python packages: " + ", ".join(PACKAGES.values()))

    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    homes = [here, os.path.expanduser("~/.claude/skills"), os.path.join(os.getcwd(), ".claude", "skills")]
    for name, what in SKILLS.items():
        there = any(os.path.isfile(os.path.join(h, name, "SKILL.md")) for h in homes)
        print(f"{'ok      ' if there else 'optional'} skill {name}: {what}" + ("" if there else f". Not installed; free at {VAULT}. The work goes on without it."))

    print("Ready." if fine else "Not ready: do what stands behind MISSING or OLD, then run this again.")
    sys.exit(0 if fine else 1)


main()
