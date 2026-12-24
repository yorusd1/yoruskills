"""Joint points of one picture and the body's true limb lengths -> joints in space.

    python lift_points.py sheet.points.json figure.json [out.json]

Seen without perspective, a limb looks as long as it is only when it lies across the view. How much shorter it looks says how far it points
towards or away from the camera, but not which of the two. So every joint has two answers, and you choose by looking at the picture.

figure.json:
  {"lengths": {"neck": .31, "chest": .38, "waist": .2, "hips": .13, "shoulder": .2, "elbow": .3, "wrist": .27, "hand": .1,
               "hip": .12, "knee": .45, "ankle": .43, "toe": .16},      each joint's distance to the one before it, in the rig's units
   "view": {"az": -90, "el": 5},                                        where the camera stands: az 0 looks at a body that faces -Y from the front, -90 from its right side; el up
   "near": {"1": ["elbowL", "kneeR"], "2": []},                         by cell: joints that lie nearer to the camera than the one before them
   "scale": null}                                                       pixels in one unit; left out, it is read off the longest limbs on the sheet

The order down the body: hips - waist - chest - neck - head; neck - shoulder - elbow - wrist - hand; hips - hip - knee - ankle - toe, with L and R.
What comes out for each cell: the joints in space (hips at 0), the cell's own size, every joint whose choice moves it by more than a tenth of the
body's reach (look at those first), and limbs that look longer than they are (a wrong point, or the drawing is off)."""
import json, sys
import numpy as np

CHAIN = [("waist", "hips", "hips"), ("chest", "waist", "waist"), ("neck", "chest", "chest"), ("head", "neck", "neck")]
CHAIN += [(a + s, b if b in ("neck", "hips") else b + s, n) for s in "LR" for a, b, n in (("shoulder", "neck", "shoulder"), ("elbow", "shoulder", "elbow"), ("wrist", "elbow", "wrist"), ("hand", "wrist", "hand"),
                                                                                 ("hip", "hips", "hip"), ("knee", "hip", "knee"), ("ankle", "knee", "ankle"), ("toe", "ankle", "toe"))]
LONG = ("elbow", "wrist", "knee", "ankle")


def axes(az, el):
    """Right, up and towards the camera, in the world (Z up)."""
    a, e = np.radians(az), np.radians(el)
    to = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), np.sin(a), 0.0])
    return right, np.cross(to, right), to


def scale_of(cells, length):
    """Pixels in a unit: on some cell every kind of limb lies nearly across the view, so its two longest showings give the scale."""
    v = []
    for a, b, n in CHAIN:
        if n in LONG:
            l = sorted(np.hypot(*(np.subtract(c[a], c[b]))) / length[n] for c in cells if a in c and b in c)
            if len(l) > 1:
                v.append(np.mean(l[-2:]))
    return float(np.median(v))


def lift(points, length, view, near=(), px=1.0):
    """One cell. points: {joint: [x, y]} in pixels, y down."""
    right, up, to = axes(view.get("az", -90), view.get("el", 0))
    reach = sum(length[n] for n in ("shoulder", "elbow", "wrist", "hand"))
    seen = [np.hypot(*np.subtract(points[a], points[b])) / px / length[n] for a, b, n in CHAIN if n in LONG and a in points and b in points]
    size = max(1.0, float(np.sort(seen)[-2:].mean())) if len(seen) > 1 else 1.0        # a figure drawn larger than the others
    out, choose, over = {"hips": np.zeros(3)}, [], []
    for a, b, n in CHAIN:
        if a not in points or b not in points or b not in out:
            continue
        d = np.subtract(points[a], points[b]) / (px * size) * [1, -1]
        L, s = length[n], float(np.hypot(*d))
        if s > L:
            if s > 1.06 * L:
                over.append([a, round(s / L, 2)])
            d, s = d * L / s, L
        deep = float(np.sqrt(max(L * L - s * s, 0)))
        if 2 * deep > .1 * reach:
            choose.append([a, round(2 * deep, 3)])
        out[a] = out[b] + right * d[0] + up * d[1] + to * (deep if a in near else -deep)
    return {k: v.round(4).tolist() for k, v in out.items()}, round(size, 3), sorted(choose, key=lambda x: -x[1]), over


def main(args):
    sheet, fig = json.load(open(args[0])), json.load(open(args[1]))
    cells = [c["points"] for c in sheet["cells"]]
    px = fig.get("scale") or scale_of(cells, fig["lengths"])
    res = dict(sheet=sheet.get("sheet"), pixels_a_unit=round(px, 2), view=fig["view"], cells={})
    for i, c in enumerate(cells, 1):
        if "hips" not in c:
            print(i, "no hips point: left out")
            continue
        P, size, choose, over = lift(c, fig["lengths"], fig["view"], fig.get("near", {}).get(str(i), ()), px)
        res["cells"][str(i)] = dict(joints=P, size=size, choose=choose, too_long=over)
        print(i, "size", size, "| look at:", ", ".join(f"{a} ({d})" for a, d in choose[:6]) or "-", "| too long:", ", ".join(f"{a} x{r}" for a, r in over) or "-")
    out = args[2] if len(args) > 2 else args[0].replace(".points.json", "") + ".joints.json"
    json.dump(res, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
