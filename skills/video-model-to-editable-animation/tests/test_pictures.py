"""Checks of the picture tools on made-up figures: python -m unittest tests/test_pictures.py (from the skill's folder)"""
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(HERE))
import lift_points as lp

LEN = dict(neck=.62, chest=.75, waist=.4, hips=.27, shoulder=.45, elbow=.78, wrist=.72, hand=.3, hip=.28, knee=1.25, ankle=1.2, toe=.45)


def figure(seed):
    """A made-up body: every limb in a random direction, but none exactly along the view."""
    r = np.random.default_rng(seed)
    P = {"hips": np.zeros(3)}
    for a, b, n in lp.CHAIN:
        v = r.normal(0, 1, 3) * [.5, 1, 1] + [0, 0, 1.2 if n in ("waist", "chest", "neck") else -.6]
        P[a] = P[b] + v / np.linalg.norm(v) * LEN[n]
    return P


def seen(P, view, px, at):
    right, up, to = lp.axes(view["az"], view["el"])
    return {k: [at[0] + px * v @ right, at[1] - px * v @ up] for k, v in P.items()}, [a for a, b, n in lp.CHAIN if (P[a] - P[b]) @ to > 0]


class Lift(unittest.TestCase):
    def test_true_choices_give_the_true_body(self):
        view = dict(az=-70, el=6)
        for seed in range(6):
            P = figure(seed)
            pts, near = seen(P, view, 150, (400, 500))
            got, size, choose, over = lp.lift(pts, LEN, view, near, 150)
            self.assertFalse(over)
            self.assertLess(max(np.linalg.norm(np.array(got[k]) - P[k]) for k in P), .01)

    def test_a_wrong_choice_is_listed(self):
        view = dict(az=-90, el=0)
        P = figure(3)
        pts, near = seen(P, view, 150, (400, 500))
        j = lp.lift(pts, LEN, view, near, 150)[2][0][0]
        flip = [n for n in near if n != j] if j in near else near + [j]
        got = lp.lift(pts, LEN, view, flip, 150)[0]
        self.assertGreater(np.linalg.norm(np.array(got[j]) - P[j]), .1)


class Read(unittest.TestCase):
    def test_points_are_found_again(self):
        import cv2
        view, col = dict(az=-90, el=0), {"L": (232, 205, 40), "R": (45, 170, 250), "P": (240, 243, 243)}
        stand = {"hips": (0, 0, 0), "waist": (0, .02, .27), "chest": (0, .05, .67), "neck": (0, .02, 1.42), "head": (0, -.1, 2.03)}
        for s, x, y in (("L", .45, -.35), ("R", -.45, .3)):
            stand.update({"shoulder" + s: (x, .1 + y * .8, 1.36), "elbow" + s: (x, y * 1.6 - .3, .74), "wrist" + s: (x, y * 1.4 - .95, 1.02), "hand" + s: (x, y * 1.4 - 1.22, 1.12),
                          "hip" + s: (x * .6, y * .5, -.1), "knee" + s: (x * .6, y * 1.7 - .4, -1.2), "ankle" + s: (x * .6, y * 2.4, -2.3), "toe" + s: (x * .6, y * 2.4 - .45, -2.42)})
        P = {k: np.array(v, float) for k, v in stand.items()}
        im = np.full((900, 1600, 3), 214, np.uint8)
        true = []
        for c in range(2):
            pts, _ = seen(P, view, 150, (400 + 800 * c, 430))
            for a, b, n in lp.CHAIN:
                k = a[-1] if a[-1] in "LR" else "P"
                cv2.line(im, *[tuple(int(round(v)) for v in pts[q]) for q in (b, a)], (90, 90, 90), 5, cv2.LINE_AA)
                cv2.line(im, *[tuple(int(round(v)) for v in pts[q]) for q in (b, a)], col[k], 3, cv2.LINE_AA)
            for q, v in pts.items():
                k = q[-1] if q[-1] in "LR" else "P"
                cv2.circle(im, tuple(int(round(x)) for x in v), 9, (30, 30, 30), -1, cv2.LINE_AA)
                cv2.circle(im, tuple(int(round(x)) for x in v), 7, col[k], -1, cv2.LINE_AA)
            true.append(pts)
        for ending in (".png", ".jpeg"):                              # the files beside the sheet carry its name, whatever its ending is
            with self.subTest(ending), tempfile.TemporaryDirectory() as d:
                f = os.path.join(d, "sheet" + ending)
                cv2.imwrite(f, im)
                r = subprocess.run([sys.executable, str(HERE / "read_key_sheet.py"), f, "2", "1"], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr[-600:])
                got = json.load(open(os.path.join(d, "sheet.points.json")))["cells"]
                self.assertTrue(os.path.exists(os.path.join(d, "sheet.read.jpg")))
                far = [np.hypot(*np.subtract(g["points"][k], t[k])) for g, t in zip(got, true) for k in t if k in g["points"]]
                self.assertGreater(len(far), .9 * 2 * len(P))
                self.assertLess(np.median(far), 2.0)
                self.assertLess(np.mean(np.array(far) > 6), .1)


if __name__ == "__main__":
    unittest.main()
