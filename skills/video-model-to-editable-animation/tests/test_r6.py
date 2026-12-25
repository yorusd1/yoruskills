"""The R6 rule, sentence by sentence, on made-up R15 poses: python -m unittest tests/test_r6.py (from the skill's folder)"""
import sys, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(HERE / "scripts"), str(HERE / "workspace" / "work" / "r6_follow")]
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

    def roll(self, degrees):
        """The R15's right forearm turns about its own line, so many degrees at each frame, and nothing else moves."""
        P, W = body(arm=70, elbow=20, n=len(degrees))
        for part in ("RightLowerArm", "RightHand"):
            for i, d in enumerate(np.radians(degrees)):
                c, s = np.cos(d), np.sin(d)
                W[part][i] = W[part][i] @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        return P, W

    def test_a_block_doesnt_spin_with_the_forearm(self):
        """The forearm rolls 120 degrees within 8 frames and stays: the block's front comes after it, but slowly."""
        P, W = self.roll(120 * np.clip((np.arange(130) - 60) / 8, 0, 1))
        p, w = r6.follow_rule(P, W)
        off, spin = r6.turned(p, w, P, W)["Right Arm"]
        self.assertLess(abs(spin).max(), 15 / 3)                        # the forearm does 15 degrees a frame
        self.assertLess(max(abs(off[0]), abs(off[-1])), 12)

    def test_a_roll_out_and_back_leaves_the_block_alone(self):
        P, W = self.roll(90 * np.sin(np.pi * np.clip((np.arange(60) - 25) / 8, 0, 1)))
        p, w = r6.follow_rule(P, W)
        x = w["Right Arm"][:, :, 0]
        self.assertLess(np.degrees(np.arccos(np.clip(x @ x[0], -1, 1))).max(), 25)

    def kick_round(self, n=90):
        """The left leg goes out to the side, high round to the front and down again; its knee points forward, then up, as a person's does."""
        P, W = body(hip=5, knee=20, n=n)
        left, front, up = np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0])
        keys = [(15, -up, left), (25, left, up), (32, left + front + .5 * up, up), (39, front, left + .3 * up), (54, -up, left)]
        f = np.arange(n)
        at = [k[0] for k in keys]
        line, wide = (r6.blur(np.stack([np.interp(f, at, [r6.norm(k[j])[i] for k in keys]) for i in range(3)], 1), 1.5) for j in (1, 2))
        R = r6.block(r6.norm(line), r6.orth(wide, r6.norm(line)))
        for part in ("UpperLeg", "LowerLeg", "Foot"):
            i = slice(12, 58)
            P["Left" + part][i] = P["LeftUpperLeg"][i] + r6.mv(R[i], np.array(AT[part], float) - AT["UpperLeg"])
            W["Left" + part][i] = R[i]
        return P, W

    def test_shoes_point_forward_again_after_a_kick(self):
        """That way round alone turns a block that is only carried along by a quarter. A bare block looks the same then, a shoe doesn't."""
        P, W = self.kick_round()
        p, w = r6.follow_rule(P, W)
        off, spin = r6.turned(p, w, P, W)["Left Leg"]
        self.assertGreater(P["LeftFoot"][24:42, 2].min(), 1.5)          # it was a kick
        self.assertLess(abs(off[65:]).max(), 12)
        self.assertLess(abs(off).max(), 60)
        self.assertLess(abs(spin).max(), 9)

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

    def on_its_toes(self, lift, n=24):
        """The left foot stands on its toes, its heel well up under a nearly upright shin; lift: how high that foot is in the air."""
        P, W = body(hip=10, knee=30, n=n)
        for part in ("UpperLeg", "LowerLeg", "Foot"):                  # the right leg stands flat under the body
            Q, V = body(n=n)
            P["Right" + part], W["Right" + part] = Q["Right" + part], V["Right" + part]
        W["LeftFoot"] = np.repeat(rx(50)[None], n, 0)
        z = r6.foot_low(P, W, "Left")
        P["LeftFoot"] = P["LeftFoot"] + np.outer(lift - z, [0, 0, 1.0])
        return P, W

    def stretch(self, bend, **how):
        rows = [body(arm=60, elbow=e, n=1) for e in bend]
        return r6.follow_rule(*({k: np.concatenate([r[i][k] for r in rows]) for k in rows[0][i]} for i in (0, 1)), **how)

    def test_a_quick_stretch_doesnt_flick_the_block(self):
        bend = [95] * 10 + [60, 15, 15, 60] + [95] * 10                            # an elbow that opens and closes within four frames, as in the middle of a cut
        (p, w), (q, v) = self.stretch(bend, ease=0), self.stretch(bend)
        corner = lambda R: np.linalg.norm(R[2:, :, 2] - 2 * R[1:-1, :, 2] + R[:-2, :, 2], axis=1).max()
        for k in r6.ARMS:
            self.assertLess(corner(v[k]), .6 * corner(w[k]), k)
            self.assertLess(np.linalg.norm((p[k] - w[k][:, :, 2] * r6.L) - (q[k] - v[k][:, :, 2] * r6.L), axis=1).max(), .01, k)      # the hand stays on its way

    def test_a_slow_stretch_is_left_alone(self):
        bend = np.concatenate([np.linspace(95, 15, 20), np.linspace(15, 95, 20)])
        (p, _), (q, _) = self.stretch(bend, ease=0), self.stretch(bend)
        for k in r6.ARMS:
            self.assertLess(np.linalg.norm(p[k] - q[k], axis=1).max(), .10, k)

    def test_a_top_doesnt_dart_about(self):
        bend = [95] * 10 + [70, 100, 72, 98, 75, 95] + [95] * 10                      # an elbow that trembles
        rows = [body(arm=60, elbow=e, n=1) for e in bend]
        p, w, _ = r6.place(*({k: np.concatenate([r[i][k] for r in rows]) for k in rows[0][i]} for i in (0, 1)))
        q, v = r6.calmed(p, w)
        for k in r6.ARMS:
            way = lambda p, w: np.einsum("nji,nj->ni", w["Torso"], p[k] - p["Torso"])
            jump = lambda x: np.linalg.norm(x[2:] - 2 * x[1:-1] + x[:-2], axis=1).max()
            self.assertLess(jump(way(q, v)), .7 * jump(way(p, w)), k)                    # the rest is the hand going to and fro
            self.assertLess(np.linalg.norm((p[k] - w[k][:, :, 2] * r6.L) - (q[k] - v[k][:, :, 2] * r6.L), axis=1).max(), .01, k)      # the hand stays on its way

    def test_what_lasts_is_kept_what_is_over_at_once_isnt(self):
        ramp = np.array([.2, .5, .8])
        long = np.concatenate([np.zeros(20), ramp, np.ones(15), ramp[::-1], np.zeros(20)])
        short = np.concatenate([np.zeros(20), ramp, np.ones(2), ramp[::-1], np.zeros(20)])
        self.assertLess(abs(r6.lasting(long, 9) - long).max(), 1e-9)
        self.assertLess(r6.lasting(short, 9).max(), .21)

    def left_leg(self, hip, knee):
        """The left leg goes its own way, a hip and a knee angle for each frame; the right one stands."""
        rows = []
        for h, k in zip(hip, knee):
            P, W = body(hip=5, knee=20, n=1)
            Q, V = body(hip=h, knee=k, n=1)
            for part in ("UpperLeg", "LowerLeg", "Foot"):
                P["Left" + part], W["Left" + part] = Q["Left" + part] - Q["LowerTorso"] + P["LowerTorso"], V["Left" + part]
            rows.append((P, W))
        return tuple({k: np.concatenate([r[i][k] for r in rows]) for k in rows[0][i]} for i in (0, 1))

    def step(self, frames, n=60):
        """The left foot is lifted behind the body and put down again within that many frames."""
        u = np.sin(np.pi * np.clip((np.arange(n) - 25) / frames, 0, 1))
        return self.left_leg(5 - 5 * u, 20 + 75 * u)

    def landing(self, frames, n=60):
        """A kicking leg comes down within that many frames."""
        u = 1 - np.clip((np.arange(n) - 25) / frames, 0, 1)
        return self.left_leg(5 + 60 * u, 20 + 10 * u)

    def test_a_small_step_doesnt_flick_the_leg(self):
        P, W = self.step(6)
        far = lambda p, w: np.linalg.norm(p["Left Leg"] - w["Left Leg"][:, :, 2] * r6.L - P["LeftFoot"] - r6.mv(W["LeftFoot"], (0, 0, -.252)), axis=1).max()
        q, v = r6.follow_rule(P, W)
        was, r6.SHORT, r6.SOON = (r6.SHORT, r6.SOON), 0, 0
        try:
            p, w = r6.follow_rule(P, W)
        finally:
            r6.SHORT, r6.SOON = was
        self.assertGreater(far(p, w), far(q, v) + .1)                   # without it the block's foot reaches past the R15's for a moment
        self.assertLess(far(q, v), .35)
        self.assertEqual(r6.flicks(P, W, q, v), [])

    def test_a_fast_landing_doesnt_drop_the_foot(self):
        P, W = self.landing(6)
        off = lambda p, w: p["Left Leg"] - w["Left Leg"][:, :, 2] * r6.L - P["LeftFoot"] - r6.mv(W["LeftFoot"], (0, 0, -.252))
        jump = lambda p, w: np.linalg.norm(np.diff(off(p, w), axis=0), axis=1).max()        # how far the block's foot leaves the shoe's way within one frame
        q, v = r6.follow_rule(P, W)
        was, r6.SOON = r6.SOON, 0
        try:
            p, w = r6.follow_rule(P, W)
        finally:
            r6.SOON = was
        self.assertLess(jump(q, v), .7 * jump(p, w))

    def test_a_flick_is_told(self):
        P, W = body(hip=5, knee=20, n=30)
        p, w = r6.follow_rule(P, W)
        self.assertEqual(r6.flicks(P, W, p, w), [])
        w["Left Leg"][15] = rx(20) @ w["Left Leg"][15]
        self.assertEqual([(k, i) for k, i, _ in r6.flicks(P, W, p, w)], [("Left Leg", 15)])

    def test_a_real_step_is_left_alone(self):
        P, W = self.step(24)
        p, w = r6.follow_rule(P, W)
        was, r6.SHORT = r6.SHORT, 0
        try:
            q, v = r6.follow_rule(P, W)
        finally:
            r6.SHORT = was
        self.assertLess(max(np.linalg.norm(p[k] - q[k], axis=1).max() for k in r6.PARTS), .02)

    def test_a_foot_on_its_toes_stands_on_the_floor(self):
        P, W = self.on_its_toes(np.zeros(24))
        (p, w), (q, v) = r6.follow_rule(P, W, hip_gap=0), r6.follow_rule(P, W)
        self.assertGreater(r6.lowest(p["Left Leg"], w["Left Leg"]).max(), .1)              # without this step it hangs
        self.assertLess(r6.lowest(q["Left Leg"], v["Left Leg"]).max(), .06)
        self.assertGreater(r6.lowest(q["Left Leg"], v["Left Leg"]).min(), -.01)

    def test_a_foot_in_the_air_is_let_go(self):
        P, W = self.on_its_toes(np.full(24, .6))
        (p, w), (q, v) = r6.follow_rule(P, W, hip_gap=0), r6.follow_rule(P, W)
        self.assertLess(abs(p["Left Leg"] - q["Left Leg"]).max(), 1e-6)

    def test_the_leg_stays_at_its_hip(self):
        P, W = self.on_its_toes(np.zeros(24))
        for part in ("LowerTorso", "UpperTorso", "Head"):              # hips so high that the block can't reach the floor
            P[part] = P[part] + [0, 0, .9]
        p, w = r6.follow_rule(P, W)
        for k in r6.LEGS:
            q = (r6.shell() @ w[k][0].T + p[k][0] - p["Torso"][0]) @ w["Torso"][0]
            self.assertLess(np.linalg.norm(np.maximum(abs(q) - r6.BOX["Torso"], 0), axis=1).min(), .19, k)

    def test_the_body_sinks_after_a_leg_that_is_too_short(self):
        P, W = self.on_its_toes(np.zeros(60), 60)
        for part in ("LowerTorso", "UpperTorso", "Head"):
            P[part][20:40] = P[part][20:40] + [0, 0, .5]
        p, w = r6.follow_rule(P, W)
        plain, _ = r6.follow_rule(P, W, hip_gap=0)
        gone = plain["Torso"][:, 2] - p["Torso"][:, 2]
        self.assertGreater(gone[25:35].min(), .05)
        self.assertLess(gone.max(), .26)
        self.assertLess(abs(np.diff(gone)).max(), .04)                 # slowly
        self.assertGreater(min(r6.lowest(p[k], w[k]).min() for k in r6.LIMBS), -.01)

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
