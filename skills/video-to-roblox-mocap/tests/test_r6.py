"""The R6 rule, sentence by sentence, on made-up R15 poses: python -m unittest tests/test_r6.py (from the skill's folder)"""
import sys, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "scripts"), str(HERE / "workspace" / "work" / "r6_follow")]
import r6_follow as r6

AT = {"LowerTorso": (0, 0, 2.0), "UpperTorso": (0, 0, 2.4), "Head": (0, 0, 4.0), "UpperArm": (1, 0, 3.763), "LowerArm": (1.5, 0, 3.035), "Hand": (1.5, 0, 2.275), "UpperLeg": (.5, 0, 2.0), "LowerLeg": (.5, 0, 1.178), "Foot": (.5, 0, .252)}


def rx(d):
    c, s = np.cos(np.radians(d)), np.sin(np.radians(d))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def body(arm=0, elbow=0, hip=0, knee=0, lean=0, n=12):
    """A body that faces -Y. arm: how far the upper arm is raised to the front; elbow, knee: their bend; hip: the thigh raised to the front.
    The hips come down until the lower foot stands. The right side does the same as the left."""
    P, W = {}, {}
    P["LowerTorso"], W["LowerTorso"] = np.array(AT["LowerTorso"], float), np.eye(3)
    for a, b in (("UpperTorso", "LowerTorso"), ("Head", "UpperTorso")):
        W[a] = rx(lean) if a == "UpperTorso" else np.eye(3)
        P[a] = P[b] + W[b] @ (np.array(AT[a], float) - AT[b])
    for s, x in r6.SIDE.items():
        for chain, turns, root in ((("UpperArm", "LowerArm", "Hand"), (-arm, -arm - elbow, -arm - elbow), "UpperTorso"), (("UpperLeg", "LowerLeg", "Foot"), (-hip, -hip + knee, 0), "LowerTorso")):
            before, Rb = root, W[root]
            for part, d in zip(chain, turns):
                P[s + part] = P[before] + Rb @ (np.array(AT[part], float) * [x, 1, 1] - np.array(AT[before.replace(s, "")], float) * ([x, 1, 1] if before != root else [1, 1, 1]))
                W[s + part] = (rx(lean) if root == "UpperTorso" else np.eye(3)) @ rx(d)
                before, Rb = s + part, W[s + part]
    low = min(P[s + "Foot"][2] for s in r6.SIDE) - .252
    return {k: np.repeat((v - [0, 0, low])[None], n, 0) for k, v in P.items()}, {k: np.repeat(v[None], n, 0) for k, v in W.items()}


def tops(p, w):
    """How far each block's top is from its joint, in the torso's own directions: (sideways, back, up)."""
    return {k: (w["Torso"][0].T @ (p[k][0] - r6.joint_of(p["Torso"], w["Torso"], k)[0])) for k in r6.LIMBS}


def far_ends(p, w):
    return {k: p[k][0] - w[k][0, :, 2] * r6.L for k in r6.LIMBS}


class Rule(unittest.TestCase):
    def apart(self, p, w, more=.15):
        for a, b, room in r6.ROOM:
            d = r6.depth(p[a] + r6.mv(w[a], r6.MID[a]), w[a], r6.BOX[a], p[b] + r6.mv(w[b], r6.MID[b]), w[b], r6.BOX[b]).max()
            self.assertLess(d, room + more, (a, b))

    def test_standing_still_nothing_moves(self):
        for k, v in tops(*r6.follow_rule(*body())).items():
            self.assertLess(np.linalg.norm(v), .1, (k, v))

    def test_a_slight_bend_leaves_the_limbs_straight(self):
        for k, v in tops(*r6.follow_rule(*body(arm=25, elbow=33, hip=18, knee=36))).items():
            self.assertLess(np.linalg.norm(v), .3, (k, v))

    def test_a_bent_elbow_brings_the_top_down_and_back(self):
        small, big = (tops(*r6.follow_rule(*body(arm=20, elbow=e)))["Left Arm"] for e in (60, 110))
        self.assertLess(big[2], -.5)
        self.assertGreater(big[1], .15)
        self.assertGreater(np.linalg.norm(big), np.linalg.norm(small) + .3)               # it keeps growing with the bend

    def test_a_straight_arm_brings_it_back_up_and_forward(self):
        P, W = body(arm=90)
        p, w = r6.follow_rule(P, W)
        v = tops(p, w)["Left Arm"]
        self.assertLess(v[1], -.1)
        self.assertGreater(v[2], -.2)
        self.assertLess(far_ends(p, w)["Left Arm"][1], r6.limb_points(P, W)["Left Arm"]["far"][0, 1] - .3)      # the fist reaches further out

    def test_a_lifted_knee_brings_the_top_forward_and_up(self):
        v = tops(*r6.follow_rule(*body(hip=95, knee=95)))["Left Leg"]
        self.assertLess(v[1], -.35)
        self.assertGreater(v[2], .05)

    def test_a_crouch_brings_the_tops_forward_and_the_torso_down(self):
        P, W = body(hip=70, knee=120, lean=20)
        p, w = r6.follow_rule(P, W)
        self.assertLess(tops(p, w)["Left Leg"][1], -.3)
        self.assertLess(p["Torso"][0, 2], 3 - .3)

    def test_the_torso_rises_until_its_legs_fit_under_it(self):
        P, W = body(hip=40, knee=80)
        p, w = r6.follow_rule(P, W)
        self.assertGreater(p["Torso"][0, 2], P["LowerTorso"][0, 2] + 1.0 + .1)             # 1.0: where it is when nothing pushes it up
        self.apart(p, w)

    def test_much_is_how_far_the_tops_go(self):
        P, W = body(arm=20, elbow=110)
        none, some, all_ = (np.linalg.norm(tops(*r6.follow_rule(P, W, much=m))["Left Arm"]) for m in (0, .5, 1))
        self.assertLess(none + .3, some)
        self.assertLess(some + .3, all_)

    def test_both_hands_on_a_weapon_keep_their_distance(self):
        P, W = body(arm=40, elbow=80)
        P["LeftHand"], P["LeftLowerArm"] = P["LeftHand"] - [0, .5, 0], P["LeftLowerArm"] - [0, .5, 0]
        q = r6.limb_points(P, W)
        want = q["Left Arm"]["far"][0] - q["Right Arm"]["far"][0]
        for both, most in ((None, 9), (1.0, .06)):
            e = far_ends(*r6.follow_rule(P, W, both=both))
            miss = np.linalg.norm(e["Left Arm"] - e["Right Arm"] - want)
            self.assertLess(miss, most)
        self.assertGreater(np.linalg.norm(e["Left Arm"] - q["Left Arm"]["far"][0]), .1)        # they still move out

    def test_a_block_doesnt_turn_about_its_own_line(self):
        """The R15's forearm rolls 120 degrees while the arm swings a little: the block goes with the swing, not with the roll."""
        n = 24
        P, W = body(arm=70, elbow=20, n=n)
        at = {"LowerArm": W["RightLowerArm"][0], "Hand": W["RightHand"][0]}
        for i in range(n):
            t = np.radians(120 * i / (n - 1))
            c, s = np.cos(t), np.sin(t)
            for part, R in at.items():
                W["Right" + part][i] = R @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        p, w = r6.follow_rule(P, W)
        x = w["Right Arm"][:, :, 0]
        self.assertLess(np.degrees(np.arccos(np.clip((x[1:] * x[:-1]).sum(1), -1, 1))).max(), 1)
        self.assertLess(np.degrees(np.arccos(np.clip(x[0] @ x[-1], -1, 1))), 3)

    def test_no_limb_hangs_in_the_air(self):
        for pose in (body(arm=90), body(arm=170), body(hip=80, knee=10), body(hip=100, knee=140)):
            p, w = r6.follow_rule(*pose)
            for k in r6.LIMBS:
                q = (r6.shell() @ w[k][0].T + p[k][0] - p["Torso"][0]) @ w["Torso"][0]
                self.assertLess(np.linalg.norm(np.maximum(abs(q) - r6.BOX["Torso"], 0), axis=1).min(), .1, k)

    def test_a_hand_on_a_lifted_thigh_doesnt_flip_the_arm(self):
        P, W = body(arm=54, elbow=43, hip=102, knee=130, lean=6)
        for s, x in r6.SIDE.items():
            for part in ("UpperArm", "LowerArm", "Hand"):
                P[s + part] = P[s + part] - [.6 * x, 0, 0]
        p, w = r6.follow_rule(P, W)
        for k in r6.ARMS:
            self.assertLess(tops(p, w)[k][2], .2, k)

    def test_hands_soles_floor_and_overlap(self):
        P, W = body(arm=35, elbow=100, hip=60, knee=100, lean=15)
        p, w = r6.follow_rule(P, W)
        for k, q in r6.limb_points(P, W).items():
            miss = far_ends(p, w)[k] - q["far"][0]
            self.assertLess(np.linalg.norm(miss[:2] if "Leg" in k else miss), .02 if "Leg" in k else 1.3, k)        # a standing sole stays where it is
        low = min((np.minimum(p[k][:, 2], p[k][:, 2] - w[k][:, 2, 2] * r6.L) - r6.HALF * (abs(w[k][:, 2, 0]) + abs(w[k][:, 2, 1]))).min() for k in r6.LIMBS)
        self.assertGreater(low, -.01)
        self.apart(p, w)

    def test_blocks_that_meet_are_parted(self):
        """Both hands in front of the chest: without the parting the arms would sit in it by more than half a block."""
        for inwards, arm, elbow in ((.9, 10, 120), (1.4, 20, 60)):
            P, W = body(arm=arm, elbow=elbow)
            for s, x in r6.SIDE.items():
                for part, share in (("LowerArm", .5), ("Hand", 1)):
                    P[s + part] = P[s + part] - [inwards * x * share, 0, 0]
            self.apart(*r6.follow_rule(P, W))

    def test_in_a_deep_crouch_the_body_rises_to_its_legs(self):
        P, W = body(hip=70, knee=120)
        p, w = r6.follow_rule(P, W)
        self.assertGreater(p["Torso"][0, 2], r6.torso(P, W)[0][0, 2] + .2)
        self.assertLess(p["Torso"][0, 2], 3 - .15)                                          # and is still lower than standing
        for k in r6.LEGS:
            self.assertLess(np.linalg.norm(tops(p, w)[k]), 1.25, k)

    def test_depth_of_boxes(self):
        I = np.eye(3)[None]
        z = np.zeros((1, 3))
        self.assertAlmostEqual(float(r6.depth(z, I, (.5, .5, 1), z + [.8, 0, 0], I, (.5, .5, 1))[0]), .2, 6)
        self.assertEqual(float(r6.depth(z, I, (.5, .5, 1), z + [1.1, 0, 0], I, (.5, .5, 1))[0]), 0)
        c = np.cos(np.pi / 4)
        t = np.array([[[c, -c, 0], [c, c, 0], [0, 0, 1]]])
        self.assertAlmostEqual(float(r6.depth(z, I, (.5, .5, 1), z + [1.1, 0, 0], t, (.5, .5, 1))[0]), .5 + np.sqrt(.5) - 1.1, 6)


if __name__ == "__main__":
    unittest.main()
