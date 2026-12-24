"""Makes the grey body a character is drawn on and dressed on, and its picture from four sides.

  blender -b --factory-startup -P body.py -- --rig R15 --body muscular --out body.blend --layout layout.png

--rig R15 or R6. --body blocky (Roblox's plain block body) or muscular (the same blocks with a trained body on them, in plain trousers and shoes).
Writes body.blend (one mesh a body part in the collection BODY, an empty joint_<name> at every joint), layout.png (front, left, back, right in the drawn
stand, on plain ground) and layout.json next to it: where each view lies in the picture, and the rig's joints and parts.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np

import common
import kit
from kit import A, Shape, cap, section, strip

GREY, GROUND = (178, 178, 178), (236, 236, 236)
# the head, row by row: height, half its width, how far it goes to the front and to the back, how square it is (2 is a circle)
HEAD = [(0.94, 0.400, 0.380, 0.400, 2.2), (1.030, 0.405, 0.390, 0.405, 2.3), (1.052, 0.440, 0.452, 0.440, 2.5), (1.090, 0.492, 0.512, 0.490, 2.7), (1.150, 0.534, 0.548, 0.530, 2.8), (1.240, 0.560, 0.568, 0.556, 2.85),
        (1.380, 0.5745, 0.578, 0.574, 2.9), (1.600, 0.5795, 0.5805, 0.5805, 2.9), (1.860, 0.5785, 0.5795, 0.5800, 2.9), (2.000, 0.5740, 0.5740, 0.5740, 2.9)]


def block(x, y, z0, z1, a, b, seam, r=kit.ROUND, top=0.05, under=0.05, head=0.0, slim=0.012):
    """A block with cut edges from z0 up to z1 (put() shades them round). head: instead of a flat top, a round one inside the part above: it turns with the joint and keeps it closed."""
    ring = lambda z, i=0.0, flat=1.0: np.c_[section(a - i, (b - min(i, 0.008) if flat < 1 else b - i) * flat, r, seam, 1, 1) + [x, y], np.full(9, z)]
    rows, more = [ring(z0, under), ring(z0 + under)], []
    if head:
        R = b - 0.008
        if head < R:                                                            # a low one draws in at the sides: the waist also twists
            more = [ring(z1 + R * np.sin(q), slim * t, np.cos(q)) for q, t in ((0.22, 1), (0.48, 3))]
        else:
            more = [ring(z1 + R * np.sin(q), slim * 2 * np.sin(q), np.cos(q)) for q in np.radians([36, 72])]
        rows.append(ring(z1))
        more = strip(np.stack(rows[-1:] + more), True, "joint") + cap(more[-1], 1, "end")
    else:
        rows += [ring(z1 - top), ring(z1, top)]
    return kit.tidy(strip(np.stack(rows), True) + (more or cap(rows[-1], 1, "top")) + cap(rows[0], -1, "under"))


def head():
    """The head: a rounded block with a soft crown. Its face lies flat as one straight-on square, everything else beside it."""
    n, t = 20, A(HEAD).T
    rows = np.r_[0.94, 1.035, 1.055, 1.11, 1.20, 1.36, 1.92]
    h = np.sin(np.radians([0, 26, 50, 74])) * 0.177                              # the crown
    wide, front, back, square = [np.r_[np.interp(rows, t[0], t[i]), t[i][-1] * (1 - (h / 0.177) ** 2.3) ** (1 / 2.3) if i < 4 else np.full(len(h), 2.9)] for i in (1, 2, 3, 4)]
    a, R = np.radians(90 + np.arange(0, 360, 0.5)), []                            # once round, starting at the back
    for i, z in enumerate(np.r_[rows, 2.0 + h]):
        g = lambda v: np.sign(v) * np.abs(v) ** (2 / square[i])
        c, s = np.cos(a), np.sin(a)
        p = np.stack([wide[i] * g(c), np.where(s < 0, front[i], back[i]) * g(s)], 1)
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1))]
        d = np.unwrap(np.arctan2(*np.gradient(np.vstack([p[-1:], p, p[:1]]), axis=0)[1:-1].T[::-1]))
        w = way / way[-1] + np.r_[0, np.cumsum(np.abs(np.diff(d))), 2 * np.pi] / (2 * np.pi)      # columns by the way round and by how much it turns: more at the corners
        u = np.interp(np.arange(n) * 2 / n, w, way)
        R.append(np.stack([np.interp(u, way, np.r_[p[:, 0], p[0, 0]]), np.interp(u, way, np.r_[p[:, 1], p[0, 1]]), np.full(n, z)], 1))
    s = strip(np.stack(R), True)
    P = s.V[np.where(s.F < 0, s.F[:, 2:3], s.F)]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    face = (N[:, 1] < -0.5) & (N[:, 2] < 0.75) & (P[..., 2].mean(1) > 1.05)
    where = np.where(face, 0, np.where(N[:, 2] > 0.75, 2, 1))
    flat, turn = s.UV.copy(), s.UV[..., 0].max()
    flat[where == 0], flat[where == 2] = P[where == 0][..., [0, 2]], P[where == 2][..., [0, 1]]
    flat[(where == 1) & (s.UV[..., 0].mean(1) < turn / 2), :, 0] += turn          # the strip was cut at the back: its two ends meet there, now that the face is out of it
    x = 0.0
    for i in range(3):
        lo, hi = flat[where == i].reshape(-1, 2).min(0), flat[where == i].reshape(-1, 2).max(0)
        flat[where == i] += [x - lo[0], -lo[1]]
        x += hi[0] - lo[0] + 0.06
    return kit.tidy(Shape(s.V, s.F, flat, where, ("face", "sides", "crown")) + cap(R[-1], 1, "top") + cap(R[0], -1, "under"))


def blocky(rig):
    """Every part of the plain block body, as {part: shape}. Heads of the lower parts reach up into the part above, so that a bent joint stays closed."""
    out = {"Head": head()}
    if rig == "R6":
        out["Torso"] = block(0, 0, -1, 1, 1.0, 0.5, (0, 1))
        out["Right Arm"] = block(-1.5, 0, -1, 1, 0.5, 0.5, (1, 0))
        out["Right Leg"] = block(-0.5, 0, -2.988, -1, 0.5, 0.5, (1, 0), head=0.5)
    else:
        out["UpperTorso"] = block(0, 0, -0.602, 1.049, 0.9715, 0.502, (0, 1), under=0.02, top=0.07)
        out["LowerTorso"] = block(0, 0, -1.0, -0.6, 0.9955, 0.502, (0, 1), under=0.03, head=0.24, slim=0.11)
        out["RightUpperArm"] = block(-1.5, 0, 0.012, 0.990, 0.5005, 0.501, (1, 0), under=0.02, top=0.07)
        out["RightLowerArm"] = block(-1.5, 0, -0.783, 0.014, 0.5005, 0.501, (1, 0), under=0.03, head=0.5)
        out["RightHand"] = block(-1.5, 0, -1.008, -0.692, 0.492, 0.501, (1, 0), under=0.06, top=0.085)
        out["RightUpperLeg"] = block(-0.5, 0, -1.872, -1.0, 0.4965, 0.4865, (1, 0), under=0.02, head=0.5)
        out["RightLowerLeg"] = block(-0.5, 0, -2.8515, -1.87, 0.4965, 0.4865, (1, 0), under=0.03, head=0.5)
        out["RightFoot"] = block(-0.5, 0, -2.988, -2.694, 0.5, 0.501, (1, 0), under=0.05, top=0.15)      # a hair above the ground (-3), so that a sole there covers it
    return both_sides(out)


def both_sides(out):
    out.update({n.replace("Right", "Left"): s.mirrored() for n, s in out.items() if n.startswith("Right")})
    return out


def hips(top=True):
    """Hips in plain trousers with a waistband round the trained waist, which is slimmer than the hip block. top: closed inside the waist, for a waist that bends."""
    rows = [(-1.0, 0.9655, 0.472), (-0.97, 0.9955, 0.502), (-0.80, 0.9955, 0.502), (-0.715, 0.935, 0.503), (-0.70, 0.950, 0.527), (-0.535, 0.935, 0.522), (-0.51, 0.915, 0.505)]
    rows += [(-0.52, 0.85, 0.45), (-0.43, 0.76, 0.41), (-0.37, 0.50, 0.27)]      # its upper edge turns in to the waist, so that nobody looks behind it
    R = np.stack([np.c_[section(a, b, 0.10, (0, 1), 1, 1), np.full(9, z)] for z, a, b in rows])
    return kit.tidy(strip(R[:-2], True) + cap(R[0], -1, "under") + (strip(R[-3:], True, "joint") + cap(R[-1], 1, "end") if top else 0))


def muscular(rig):
    """The trained body: torso and arms as clean grids that follow the muscles (from the file in assets/), hips, legs and feet of the block body in plain trousers and
    shoes. R6 takes the same body limb by limb, without elbows, knees and waist."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "muscular_r15.npz")
    if not os.path.exists(path):
        common.fail("assets/muscular_r15.npz is missing: it belongs next to the scripts folder")
    d = np.load(path)

    def part(n, leave=()):
        V, F, UV, N, I, names = d[n + ".v"] / 1e4, d[n + ".f"].astype(int), d[n + ".flat"] / 4000.0, d[n + ".normal"] / 32000.0, d[n + ".strip"].astype(int), [str(x) for x in d[n + ".strips"]]
        ok = ~np.isin(I, [names.index(x) for x in leave])
        return kit.tidy(Shape(V, np.where(F[ok] == 65535, -1, F[ok]), UV[ok], I[ok], names, N[ok]))
    out = blocky(rig)
    hand = block(-1.5, 0, -1.008, -0.69, 0.469, 0.468, (1, 0), 0.10, under=0.08, top=0.02)
    if rig == "R6":
        out["Torso"] = part("UpperTorso", ("under",)) + hips(top=False)
        out["Right Arm"] = part("RightUpperArm", ("under",)) + part("RightLowerArm", ("joint", "end", "under")) + hand
    else:
        out.update({"UpperTorso": part("UpperTorso"), "LowerTorso": hips(), "RightUpperArm": part("RightUpperArm"), "RightLowerArm": part("RightLowerArm"), "RightHand": hand})
    return both_sides(out)


def cloth_of(name, body):
    if body == "blocky":
        return "skin"
    return "trousers" if "Leg" in name or name == "LowerTorso" else "shoe" if "Foot" in name else "skin"


def layout_for(rig, body, size):
    """Places for the four views: as large as fits, with room for hair above and wide sleeves at the sides."""
    w, h = size
    wide = {"front": 4.95, "left": 1.75, "back": 4.95, "right": 1.75}
    gap = 0.42
    k = min(w / (sum(wide.values()) + 5 * gap), h / 6.55)
    k = float(int(k / 5) * 5 if k > 50 else k)                                    # a round number reads better
    x = (w - (sum(wide.values()) + 3 * gap) * k) / 2
    views = {}
    for n, s in wide.items():
        views[n] = {"x": round(x + s * k / 2), "y": round(h * 0.5 - 0.27 * k + 0.0), "k": k}
        x += (s + gap) * k
    parts, joints = common.rig(rig)
    return {"size": [w, h], "rig": rig, "body": body, "ground": list(GROUND), "stand": dict(common.STAND), "views": views, "joints": joints, "parts": parts}


def main():
    p = argparse.ArgumentParser(prog="blender -b --factory-startup -P body.py --", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rig", choices=("R15", "R6"), default="R15", help="Roblox rig (R15: 15 parts, bends at elbow, knee and waist; R6: 6 parts)")
    p.add_argument("--body", choices=("blocky", "muscular"), default="blocky")
    p.add_argument("--out", default="body.blend", help="the Blender file to write")
    p.add_argument("--layout", default="layout.png", help="the picture to write; layout.json goes next to it")
    p.add_argument("--size", default="5040x2160", help="the picture's size in pixels")
    a = p.parse_args(common.arguments())
    try:
        size = [int(x) for x in a.size.lower().split("x")]
        assert len(size) == 2 and min(size) >= 200
    except (ValueError, AssertionError):
        common.fail("--size wants width x height, for example 5040x2160")
    kit.empty_file()
    kit.bpy.context.scene["body"] = a.body                                         # export.py takes its triangle limit from this
    shapes = blocky(a.rig) if a.body == "blocky" else muscular(a.rig)
    lay = layout_for(a.rig, a.body, size)
    for n in lay["parts"]:
        kit.put(n, None, shapes[n], cloth_of(n, a.body), GREY, where="BODY")
    kit.joints(lay["joints"])
    import views
    pic = views.sheet(views.gather(), lay, "clay", lines=False)
    common.save_png(a.layout, common.over(pic, GROUND))
    kit.save(a.out)
    common.save_json(os.path.splitext(a.layout)[0] + ".json", lay)               # last: when it is there, everything is
    print(f"wrote {a.out} ({len(shapes)} parts, {sum(len(o.data.loop_triangles) for o in kit.pieces('BODY'))} triangles), {a.layout} and {os.path.splitext(a.layout)[0]}.json")


if __name__ == "__main__":
    common.run(main)
