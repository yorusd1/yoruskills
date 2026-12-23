"""Runs a script inside Blender, wherever Blender is, without a window and without anyone's add-ons.

    python run.py body.py --rig R15 --body muscular --out C/body.blend --layout C/layout.png
    python run.py C/clothes.py --open C/body.blend
    python run.py views.py C/character.blend --turn 8 --out C/look

The first word is the script: a path, or the name of one that lies beside this file. --open names the Blender file to open first (a script of
your own then finds it open). Everything else goes to the script as it stands. Your own script can `import kit` straight away.
Every other script of this skill (match, sheet, face, check) is started with plain python; they call Blender by themselves.
"""
import os
import sys

import find_blender

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    words = sys.argv[1:]
    if not words or words[0] in ("-h", "--help"):
        return print(__doc__)
    script, words = words[0], words[1:]
    if os.path.basename(script) == script and os.path.isfile(os.path.join(HERE, script)):          # a bare name is the skill's own script, also when the current folder holds one of that name
        script = os.path.join(HERE, script)
    if not os.path.isfile(script):
        sys.exit(f"no such script: {script}")
    blend = None
    if "--open" in words:
        i = words.index("--open")
        if i + 1 >= len(words) or not os.path.isfile(words[i + 1]):
            sys.exit("--open needs a Blender file that exists")
        blend = os.path.abspath(words[i + 1])
        del words[i:i + 2]
    find_blender.run(os.path.abspath(script), *words, blend=blend)


main()
