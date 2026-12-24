"""python -m unittest tests/test_human_limits.py      (numpy only; no Blender)

A small stick person is put into poses everybody can judge: fine ones have to pass, broken ones have to be caught, at the right joint."""
import sys
import unittest
from pathlib import Path

import numpy as np

for up in (Path(__file__).resolve().parents[1] / "scripts",):
    sys.path.insert(0, str(up))
import human_limits as hl

D = np.pi / 180
X, Y, Z = np.eye(3)
NAMES = {r: r for r in hl.NEEDED + ["toe.L", "toe.R", "hips", "chest"]}
PARENT = {"hips": None, "chest": "hips", "head": "chest", **{f"{b}{s}": (a + s if a not in ("chest", "hips") else a) for s in (".L", ".R")
          for a, b in (("chest", "upperarm"), ("upperarm", "lowerarm"), ("lowerarm", "hand"), ("hips", "thigh"), ("thigh", "shin"), ("shin", "foot"), ("foot", "toe"))}}


def turn(axis, deg):
    """A turn about any axis, right-handed."""
    a, K = hl.norm(np.array(axis, float)), None
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(deg * D) * K + (1 - np.cos(deg * D)) * K @ K


def rest(arms="hang"):
    """Joints of a person who faces -Y, left is +X. arms: how they are held in the rest pose."""
    J = {"hips": (0, 0, 1.0), "chest": (0, 0, 1.25), "head": (0, 0, 1.6)}
    for s, x in ((".L", 1), (".R", -1)):
        d = {"hang": (0, 0, -1), "A": (x * .7071, 0, -.7071), "T": (x, 0, 0)}[arms]
        S = np.array([.2 * x, 0, 1.5])
        J.update({"upperarm" + s: S, "lowerarm" + s: S + .3 * np.array(d), "hand" + s: S + .55 * np.array(d)})
        J.update({"thigh" + s: (.1 * x, 0, 1.0), "shin" + s: (.1 * x, 0, .55), "foot" + s: (.1 * x, 0, .1), "toe" + s: (.1 * x, -.15, .02)})
    return {k: np.array(v, float) for k, v in J.items()}


def pose(turns, arms="hang", stand=np.eye(3)):
    """turns[bone]: how the bone is turned against its parent, in the world's axes of the person standing with hanging arms. Later parts carry on."""
    J0, J = rest("hang"), rest(arms)
    W, P = {}, {}
    for b in PARENT:                                                         # parents come first
        up = PARENT[b]
        W[b] = (W[up] if up else np.asarray(stand)) @ turns.get(b, np.eye(3))
        P[b] = P[up] + W[up] @ (J0[b] - J0[up]) if up else J0[b] * 1.0
    A = {b: W[b] for b in W}
    if arms != "hang":                                                       # the same person built with other arms: undo that first
        for s, x in ((".L", 1), (".R", -1)):
            back = turn(Y, {"A": 45, "T": 90}[arms] * x)                     # from the built pose down to hanging
            for b in ("upperarm", "lowerarm", "hand"):
                A[b + s] = W[b + s] @ back
    return J, {b: np.eye(3) for b in J}, {b: P[b][None] for b in P}, {b: A[b][None] for b in A}


def look(turns, arms="hang", stand=np.eye(3), blocks=False):
    J, R, P, W = pose(turns, arms, stand)
    out = hl.joints(hl.read(J, R, P, W, PARENT, NAMES, blocks=blocks))
    return {k: float(v[0]) for k, v in out.items() if abs(v[0]) > .5}


def broken(turns, **o):
    return {k for k, v in look(turns, **o).items() if abs(v) > hl.LOOK}


def bend(side, deg):
    """The elbow bent the way it bends: the forearm comes forward and up."""
    return {"lowerarm" + side: turn(X, -deg)}


# the arm is turned at the shoulder about the world's axes: X- = forward and up, Y = sideways, Z = round
FINE = {
    "standing": {},
    "arms bent to a guard": {**{"upperarm" + s: turn(X, -35) for s in (".L", ".R")}, **bend(".L", 110), **bend(".R", 110)},
    "left arm straight out": {"upperarm.L": turn(Y, -90)},
    "right arm straight out": {"upperarm.R": turn(Y, 90)},
    "arm straight forward": {"upperarm.R": turn(X, -90)},
    "arm overhead": {"upperarm.R": turn(X, -175)},
    "arm back a little, bent, like in a run": {"upperarm.L": turn(X, 45), **bend(".L", 90)},
    "a deep squat": {**{"thigh" + s: turn(X, -115) for s in (".L", ".R")}, **{"shin" + s: turn(X, 140) for s in (".L", ".R")}, **{"foot" + s: turn(X, -30) for s in (".L", ".R")}},
    "a high front kick": {"thigh.R": turn(X, -110), "shin.R": turn(X, 20), "foot.R": turn(X, 40)},
    "a wide side lunge on a flat foot": {"thigh.L": turn(Y, -42), "foot.L": turn(Y, 42)},
    "on tiptoe": {"foot.L": turn(X, 55), "foot.R": turn(X, 55)},
    "looking over the shoulder": {"chest": turn(Z, 45), "head": turn(Z, 70)},
    "bowing": {"chest": turn(X, 70)}}
BROKEN = {
    "an elbow bent backwards": ({"lowerarm.L": turn(X, 40)}, "left upper arm turned"),          # seen from outside that is an arm turned right round
    "an elbow bent sideways": ({"lowerarm.R": turn(Y, 60)}, "right upper arm turned"),
    "an elbow folded into itself": ({"lowerarm.R": turn(X, -168)}, "right elbow"),
    "a knee bent forwards": ({"shin.L": turn(X, -35)}, "left knee"),
    "an arm far behind the back at shoulder height": ({"upperarm.L": turn(Z, 85) @ turn(Y, -90)}, "left shoulder too far"),
    "an arm straight up behind": ({"upperarm.R": turn(X, 110)}, "right shoulder too far"),
    "a hand turned right round": ({**bend(".R", 60), "hand.R": turn(Z, 178)}, "right forearm rolled"),
    "a hand folded back on the arm": ({"hand.L": turn(Y, -115)}, "left wrist"),
    "an elbow turned inside out": ({"upperarm.L": turn(Z, 165), **bend(".L", 90)}, "left upper arm turned"),
    "a leg pulled up behind": ({"thigh.R": turn(X, 80)}, "right hip too far"),
    "a knee looking inward": ({"thigh.L": turn(Z, -95), "shin.L": turn(X, 70)}, "left thigh turned"),
    "a foot bent back past straight down": ({"foot.R": turn(X, 125)}, "right ankle"),
    "a foot looking backwards": ({"foot.L": turn(Z, 100)}, "left foot against knee"),
    "a flat foot under a leg that lies far out": ({"thigh.L": turn(Y, -72), "foot.L": turn(Y, 72)}, "left foot on its edge"),
    "a foot tipped over on its inner edge": ({"foot.R": turn(Y, 50)}, "right foot on its edge"),
    "a chest wrung round": ({"chest": turn(Z, 100)}, "waist turned"),
    "a head turned to the back": ({"head": turn(Z, 130)}, "neck turned")}


class Limits(unittest.TestCase):
    def test_fine_poses_pass(self):
        for name, t in FINE.items():
            with self.subTest(name):
                self.assertEqual(broken(t), set())

    def test_broken_poses_are_caught(self):
        for name, (t, joint) in BROKEN.items():
            with self.subTest(name):
                self.assertIn(joint, broken(t))

    def test_no_other_limb_is_blamed(self):
        for name, (t, joint) in BROKEN.items():
            with self.subTest(name):
                self.assertEqual({k.split()[0] for k in broken(t)}, {joint.split()[0]}, look(t))

    def test_blocks_show_their_own_elbow(self):
        """R15's blocks show which way they are turned: there a wrong bend is the elbow's own fault."""
        self.assertIn("left elbow", broken({"lowerarm.L": turn(X, 40)}, blocks=True))
        self.assertIn("right elbow sideways", broken({"lowerarm.R": turn(Y, 60)}, blocks=True))

    def test_blocks_may_stand_a_little_askew(self):
        """A captured R15's forearm often leaves its upper arm's plane by 10 to 20 degrees: worth a look, not a broken arm."""
        found = hl.findings({k: np.full(5, float(np.ravel(v)[0])) for k, v in look({"lowerarm.R": turn(Y, 18)}, blocks=True).items()}, np.arange(5))
        self.assertEqual([(x["joint"], x["broken"]) for x in found], [("right elbow sideways", False)])
        for name, t in FINE.items():
            with self.subTest(name):
                self.assertEqual(broken(t, blocks=True), set())

    def test_mirror(self):
        M = np.diag([-1.0, 1, 1])
        swap = lambda b: b[:-1] + {"L": "R", "R": "L"}[b[-1]] if b[-2] == "." else b
        for name, t in {**FINE, **{k: v[0] for k, v in BROKEN.items()}}.items():
            with self.subTest(name):
                a, b = look(t), look({swap(k): M @ R @ M for k, R in t.items()})
                other = {k.replace("left", "?").replace("right", "left").replace("?", "right"): v for k, v in b.items()}
                self.assertEqual({k: round(abs(v), 3) for k, v in a.items()}, {k: round(abs(v), 3) for k, v in other.items()})

    def test_the_way_the_body_was_built_does_not_matter(self):
        for name, t in {**FINE, **{k: v[0] for k, v in BROKEN.items()}}.items():
            for arms in ("A", "T"):
                with self.subTest(name + ", built with arms in " + arms):
                    a, b = look(t), look(t, arms=arms)
                    for k in set(a) | set(b):
                        self.assertAlmostEqual(a.get(k, 0), b.get(k, 0), delta=1)

    def test_facing_and_lying_down_do_not_matter(self):
        for name, t in {**FINE, **{k: v[0] for k, v in BROKEN.items()}}.items():
            for stand in (turn(Z, 137), turn(X, 90), turn((1, 2, 3), 200)):
                with self.subTest(name):
                    a, b = look(t), look(t, stand=stand)
                    for k in set(a) | set(b):
                        self.assertAlmostEqual(a.get(k, 0), b.get(k, 0), delta=.01)


class BackHand(unittest.TestCase):
    """The case this check was made for: the held end of a level back-hand cut, the arm out to the side and a little back."""
    def arm(self, hand, elbow=-12):
        return {"upperarm.R": turn(Z, -20) @ turn(Y, 90), **bend(".R", -elbow), "hand.R": hand}

    def test_palm_forward_thumb_up_is_fine(self):
        self.assertEqual(broken(self.arm(turn(Z, 85))), set())

    def test_turned_on_the_other_way_is_not(self):
        self.assertIn("right forearm rolled", broken(self.arm(turn(Z, -150))))


class Lists(unittest.TestCase):
    def test_a_stretch_is_one_finding(self):
        v = np.zeros(100)
        v[10:20], v[22:30], v[60:63] = 12, 15, -25
        f = hl.findings({"left wrist": v}, np.arange(100))
        self.assertEqual([(x["first"], x["last"], x["worst"], x["broken"]) for x in f], [(60, 62, -25, True), (10, 29, 15, False)])

    def test_elbows_and_knees_have_no_give(self):
        v = np.full(5, 10.0)
        self.assertTrue(hl.findings({"left elbow": v}, np.arange(5))[0]["broken"])
        self.assertFalse(hl.findings({"left wrist": v}, np.arange(5))[0]["broken"])

    def test_what_somebody_wants_like_that_is_left_out(self):
        v = np.full(50, 30.0)
        f = hl.findings({"left wrist": v, "right wrist": v}, np.arange(50), allow=[("left wrist", 0, 49)])
        self.assertEqual([x["joint"] for x in f], ["right wrist"])

    def test_every_joint_has_a_word_of_advice(self):
        self.assertLessEqual({k.replace("left ", "").replace("right ", "") for k in hl.joints(hl.read(*pose({}), PARENT, NAMES))}, set(hl.ADVICE))

    def test_known_skeletons(self):
        r15 = ["LowerTorso", "UpperTorso", "Head"] + [s + p for s in ("Left", "Right") for p in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]
        self.assertEqual(hl.names_for(r15)[0], "R15")
        mix = ["mixamorig:" + b for b in ["Hips", "Spine2", "Head"] + [s + p for s in ("Left", "Right") for p in ("Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")]]
        self.assertEqual(hl.names_for(mix)[0], "Mixamo")
        self.assertEqual(hl.names_for([b.split(":")[1] for b in mix])[0], "Mixamo")
        self.assertEqual(hl.names_for(["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"]), (None, None))

    def test_chest_and_hips_are_found(self):
        self.assertEqual((hl.common(PARENT, "upperarm.L", "upperarm.R"), hl.common(PARENT, "thigh.L", "thigh.R")), ("chest", "hips"))


if __name__ == "__main__":
    unittest.main()
