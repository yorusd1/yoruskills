"""R6 from a finished R15 motion: the tops of the arms and legs stand in for elbows and knees.

    blender -b "take.blend" --python-exit-code 1 -P r6_follow.py -- "take - R6 follow.blend" [options]

    --r15 NAME, --r6 NAME      the two armatures (R15, R6)
    --rule follow|share        follow: this rule. share: the older way, a fixed share of the way to the knee and elbow
    --much 0.8                 how far the tops go at a deep bend: 1 = all the way to elbow and knee and past them, 0 = they stay at their joints
    --straight 35,45           up to this bend in degrees (elbow, knee) a limb stays straight and its top doesn't move
    --over 0.35                how far a straight arm reaches on past the R15's hand (studs)
    --both-hands               both hands hold one weapon: their two blocks move out together, so the grips keep their distance
    --hip-gap 0.17             how far a leg's block may come off the torso so that its foot stands on the floor (studs; 0 = never)
    --calm 2.5,1.5             over how many frames a top's place at its hip, and at its shoulder, is evened out (0,0 = not at all)
    --ease 1.0                 how far a block's line is spread over the frames beside it, where it turns very fast (frames; 0 = not at all)
    --short-step 9             a foot that is off the floor for fewer frames than this still counts as standing (0 = never)
    --soon 3                   a leg changes from flying to standing this many frames before its foot is down, and back as many after (0 = at once)
    --leg 0.6 --arm 0.5        the two shares, only for --rule share
    --from F --to F            only these frames
    --label "text"             name of the new action

What the rule does, limb by limb and frame by frame:

  1. A slightly bent limb stays straight: its block lies along the line from shoulder to hand, or from hip to sole.
  2. A deeper bend moves its top towards the place where it would stand in for the joint: with the far end held at the R15's hand or sole and
     the block laid along the forearm or shin, a block of 2 studs reaches past the elbow or knee by itself. That is down and back when an
     elbow bends, forward and up when a knee lifts, forward in a crouch while the torso comes down. The top goes a part of that way (--much),
     more with every degree, and all of it at 110 degrees (elbow) and 115 (knee).
  3. What the top doesn't go back, the hand goes further out (at most 0.55 studs), so punches and kicks reach further. A sole that stands
     on the floor stays where the R15's is. A small step counts as standing (--short-step): its foot just goes where the R15's goes. Else
     the block would change to a flying leg, which reaches on past the foot, and back again within a few frames, and flick. And the change
     to standing begins a few frames before the foot is down (--soon): a fast foot covers the last bit in one frame, and the block's foot
     fell half a stud in it.
  4. The body rises until slightly bent legs are nearly straight under it and none of them sits deep in it.
  5. A block doesn't spin about its own line. The R15's forearm turns with the elbow, and a block that copied it would spin while the arm
     hardly moves. It is carried along with the limb's direction instead, and its front comes only slowly to where the R15's elbow or knee
     points; a leg that stands on the floor is there sooner. So shoes and knees keep pointing forward: a bare block looks the same after a
     quarter turn, one with a shoe on it doesn't. Nor does its top dart about at the shoulder or the hip: its place there is evened out
     over a few frames (--calm). And where an elbow stretches and bends again within a few frames, as in the middle of a cut,
     the block changes its line a little sooner and a little later than that (--ease). Hand and foot stay on their way.
     Else a block jumps out and back within two frames, and that is seen as a twitch.
  6. Blocks that still sit in each other turn a little about their own hand or sole, smoothly over neighbouring frames: an arm by 48 degrees
     at most, a leg by 16. No corner goes under the floor. An arm whose hand sits in a lifted thigh rises as it is (at most 0.45 studs), so
     that its top doesn't flip up. Then no limb hangs in the air: at most 0.08 studs stay between its block and the torso.
  7. A block foot stands wherever the R15's foot does. On its toes the R15's heel is up, and a block put at the middle of that sole would hang
     over the floor. So the block goes straight down until its lowest corner is as low as the R15's, and lets go again as that foot rises.
     It never leaves the torso by more than 0.17 studs for it (--hip-gap). Where that isn't enough the body sinks, by 0.25 studs at most,
     slowly down and slowly up again; a hand on the floor stays there.

It reads the R15 as it is evaluated (constraints and all), changes nothing on it, and writes a new action on the R6. The older one stays in
the file. Only numpy is needed, which Blender brings.
"""
import sys
import numpy as np

D = np.pi / 180
L, HALF = 2.0, 0.5                                   # a limb block: 1 x 1 x 2 studs
SIDE = {"Left": 1.0, "Right": -1.0}                  # the body faces -Y, its left is +X, Z is up
LEGS, ARMS = ("Left Leg", "Right Leg"), ("Left Arm", "Right Arm")
LIMBS = LEGS + ARMS
PARTS = ("Torso", "Head") + ARMS + LEGS
# the point each R6 part is placed by, standing: the middle of the torso, the neck, the middle of each limb's top face
J = {k: np.array(v, float) for k, v in {"Torso": (0, 0, 3), "Head": (0, 0, 4), "Left Arm": (1.5, 0, 4), "Right Arm": (-1.5, 0, 4), "Left Leg": (.5, 0, 2), "Right Leg": (-.5, 0, 2)}.items()}
MID = {"Torso": (0, 0, 0), "Head": (0, 0, .6), **{k: (0, 0, -1) for k in LIMBS}}          # from that point to the block's middle
BOX = {"Torso": (1, .5, 1), "Head": (.6, .6, .6), **{k: (HALF, HALF, 1) for k in LIMBS}}   # half sizes
# how deep a block may sit in another one, in studs: a plain R6 leg that swings always has a corner of its top inside the torso
ROOM = [("Left Arm", "Torso", .16), ("Right Arm", "Torso", .16), ("Left Leg", "Torso", .34), ("Right Leg", "Torso", .34), ("Left Arm", "Head", .04), ("Right Arm", "Head", .04),
        ("Left Arm", "Right Arm", .10), ("Right Arm", "Left Arm", .10), ("Left Leg", "Right Leg", .20), ("Right Leg", "Left Leg", .20),
        ("Left Arm", "Left Leg", .14), ("Right Arm", "Right Leg", .14), ("Left Arm", "Right Leg", .14), ("Right Arm", "Left Leg", .14)]
MUCH = .80                                           # how much of the whole way a top goes at a deep bend
SHORT, CALM = 9, (2.5, 1.5)                          # frames: a step this short counts as standing; how far a top's place at hip and shoulder is evened out
SOON = 3                                             # frames: so long before a foot is down its leg begins to stand, and so long after it has left it still does
ELBOW, KNEE = (35, 110), (45, 115)                   # degrees of bend: up to the first a limb stays straight, from the second on its top goes that much
R15 = ["LowerTorso", "UpperTorso", "Head"] + [s + p for s in SIDE for p in ("UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot")]


# ---------------------------------------------------------------------------------------------------------------- small maths
def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def dot(a, b):
    return (a * b).sum(-1)


def mv(m, v):
    return np.einsum("...ij,...j->...i", m, np.asarray(v, float))


def orth(v, n):
    return norm(v - dot(v, n)[..., None] * n)


def ang(a, b):
    return np.degrees(np.arccos(np.clip(dot(norm(a), norm(b)), -1, 1)))


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def between(a, b, t):
    """Directions a to b by t, along the shorter arc."""
    a, b = norm(a), norm(b)
    w = np.arccos(np.clip(dot(a, b), -1, 1))
    s = np.sin(w)
    flat = s < 1e-5
    s = np.where(flat, 1, s)
    return norm(np.where(flat, 1 - t, np.sin((1 - t) * w) / s)[..., None] * a + np.where(flat, t, np.sin(t * w) / s)[..., None] * b)


def turn_to(a, b):
    """The shortest turn that takes unit directions a to b."""
    v, c = np.cross(a, b), dot(a, b)
    K = np.zeros(a.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]
    return np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-6)[..., None, None]


def halfway(A, B, t):
    """Rotation matrices A to B by t (B after the turn A'B taken by its share)."""
    R = np.swapaxes(A, -1, -2) @ B
    w = np.arccos(np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1))
    x = norm(np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1))
    a = w * t
    K = np.zeros(R.shape)
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -x[..., 2], x[..., 1], x[..., 2], -x[..., 0], -x[..., 1], x[..., 0]
    return A @ (np.eye(3) + np.sin(a)[..., None, None] * K + (1 - np.cos(a))[..., None, None] * K @ K)


def blur(x, sigma, reach=4):
    """A soft average over neighbouring frames, the ends held."""
    if len(x) < 7:
        return x
    r = int(reach * sigma + .5)
    k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    y = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)]).reshape(len(x) + 2 * r, -1)
    return np.stack([np.convolve(y[:, i], k, "valid") for i in range(y.shape[1])], 1).reshape(x.shape)


def depth(ca, A, ha, cb, B, hb):
    """How deep two turned boxes sit in each other: the shortest push that parts them, one number a row, 0 when they are apart."""
    ha, hb = np.asarray(ha, float), np.asarray(hb, float)
    C = np.swapaxes(A, 1, 2) @ B
    c = np.abs(C)
    s = np.einsum("nji,nj->ni", A, cb - ca)
    d = np.minimum((ha + c @ hb - np.abs(s)).min(1), (hb + ha @ c - np.abs(np.einsum("nij,ni->nj", C, s))).min(1))
    for i in range(3):
        i1, i2 = (i + 1) % 3, (i + 2) % 3
        for j in range(3):
            j1, j2 = (j + 1) % 3, (j + 2) % 3
            m = np.sqrt(np.maximum(1 - C[:, i, j] ** 2, 0))
            e = ha[i1] * c[:, i2, j] + ha[i2] * c[:, i1, j] + hb[j1] * c[:, i, j2] + hb[j2] * c[:, i, j1] - np.abs(s[:, i2] * C[:, i1, j] - s[:, i1] * C[:, i2, j])
            d = np.where(m > 1e-3, np.minimum(d, e / np.maximum(m, 1e-3)), d)
    return np.maximum(d, 0)


# ------------------------------------------------------------------------------------------------------------------- the rule
def block(axis, across):
    """Turn of a limb block: from its top to its far end along axis, its width near the given sideways direction."""
    z = -norm(axis)
    x = orth(across, z)
    return np.stack([x, np.cross(z, x), z], -1)


def limb_points(P, W, sole=.252, palm=.125, more=.15):
    """What is read from the R15, for each limb: far end (hand or sole), joint (elbow or knee), how much it bends, and which way it is wide."""
    out = {}
    for s in SIDE:
        hand = P[s + "Hand"] + mv(W[s + "Hand"], (0, 0, -palm))
        down = lambda part: -W[s + part][:, :, 2]
        out[s + " Arm"] = dict(far=hand + norm(hand - P[s + "LowerArm"]) * more, joint=P[s + "LowerArm"], end=P[s + "Hand"], bend=ang(down("UpperArm"), down("LowerArm")), wide=W[s + "LowerArm"][:, :, 0])
        out[s + " Leg"] = dict(far=P[s + "Foot"] + mv(W[s + "Foot"], (0, 0, -sole)), joint=P[s + "LowerLeg"], end=P[s + "Foot"], bend=ang(down("UpperLeg"), down("LowerLeg")), wide=W[s + "LowerLeg"][:, :, 0])
    return out


def torso(P, W, share=.72, up=0.0):
    """One stiff torso hangs from the R15's neck and is turned between its hips and its chest."""
    R = halfway(W["LowerTorso"], W["UpperTorso"], np.full(len(P["Head"]), share))
    return P["Head"] - R[:, :, 2] + np.array([0, 0, 1.0]) * np.broadcast_to(up, len(R))[:, None], R


def joint_of(Pt, Rt, k):
    return Pt + mv(Rt, J[k] - J["Torso"])


def on_floor(far, a, R):
    """Lifts a limb until none of its corners is under the floor."""
    low = np.minimum(far[:, 2], far[:, 2] - a[:, 2] * L) - HALF * (np.abs(R[:, 2, 0]) + np.abs(R[:, 2, 1]))
    return far + np.array([0, 0, 1.0]) * np.maximum(-low, 0)[:, None]


def lasting(x, n):
    """What comes and goes within fewer than n frames (an odd number) is left out; what lasts longer stays as it is."""
    if n < 3 or len(x) <= 2 * n:
        return x
    for f in (np.min, np.max):
        y = np.pad(x, n // 2, mode="edge")
        x = f([y[i:len(x) + i] for i in range(n // 2 * 2 + 1)], 0)
    return x


def sooner(x, n):
    """What goes up begins to do so n frames sooner, and what comes down does so n frames later, softly."""
    if n < 1 or len(x) <= 2 * n + 1:
        return x
    y = np.pad(x, n, mode="edge")
    return np.maximum(x, blur(np.max([y[i:len(x) + i] for i in range(2 * n + 1)], 0), n / 2))


def standing(P, W, s, sole=.252):
    """1 while a foot is on the floor, 0 in the air; a foot on its toes stands too, and so does one that is up for less than SHORT frames. The
    change begins SOON frames before a foot comes down."""
    z = np.minimum(*[(P[s + "Foot"] + mv(W[s + "Foot"], (0, y, -sole)))[:, 2] for y in (-.5, .5)])
    return sooner(1 - lasting(1 - smooth((.45 - z) / .3), SHORT), SOON)


def share_of(bend, span, much=1.0):
    return much * smooth((bend - span[0]) / (span[1] - span[0]))


def whole_way(q, t0, Rt, arm, back=.90):
    """Where a top would stand in fully for the elbow or knee: the far end held, the block along the forearm or shin; a bent arm's top is
    drawn back past that line."""
    a = between(q["far"] - t0, q["far"] - q["joint"], smooth((q["bend"] - 12) / (58 if arm else 63)))
    top = q["far"] - a * L
    if not arm:
        return on_floor(q["far"], a, block(a, q["wide"])) - a * L
    top = top + Rt[:, :, 1] * (back * smooth((q["bend"] - 25) / 55))[:, None]                      # the body's back is +Y
    return q["far"] - norm(q["far"] - top) * L


def place(P, W, sole=.252, much=MUCH, elbow=ELBOW, knee=KNEE, over=.35, over_leg=.20, past=.55, up=0.0, both=None):
    """Steps 1 to 3. up: how far the body is raised, a number a frame. both: 0 to 1 a frame, both hands on one weapon."""
    Pt, Rt = torso(P, W, up=up)
    n = len(Pt)
    Z = np.array([0, 0, 1.0]) * np.broadcast_to(np.asarray(up, float), (n,))[:, None]
    p, w, end = {"Torso": Pt, "Head": Pt + Rt[:, :, 2]}, {"Torso": Rt, "Head": W["Head"]}, {}
    Q = limb_points(P, W, sole)
    hand = {k: Q[k]["far"] + Z * smooth((Q[k]["far"][:, 2] - .5) / .6)[:, None] for k in ARMS}      # a hand on the floor stays there

    def reach(k):
        """An arm's direction and how far its block goes past the hand."""
        q, t0 = Q[k], joint_of(Pt, Rt, k)
        top = t0 + (whole_way(q, t0, Rt, True) + hand[k] - q["far"] - t0) * share_of(q["bend"], elbow, much)[:, None]
        d = hand[k] - top
        a = norm(d)
        on = np.clip(L - np.linalg.norm(d, axis=1), 0, past) * smooth((q["far"][:, 2] - .5) / .6)
        return a, on + over * smooth((48 - q["bend"]) / 30) * smooth((1 + dot(a, Rt[:, :, 2])) / .5)     # an arm that just hangs down isn't pushed

    A = {k: reach(k) for k in ARMS}
    if both is not None:                                              # one weapon: it moves out by what suits both arms
        both = np.broadcast_to(np.asarray(both, float), (n,))[:, None]
        out = {k: A[k][0] * A[k][1][:, None] for k in ARMS}
        go = (out[ARMS[0]] + out[ARMS[1]]) / 2 * both
        for k in ARMS:
            hand[k] = hand[k] + go
        A = {k: (a, on * (1 - both[:, 0])) for k, (a, on) in ((k, reach(k)) for k in ARMS)}
    for k in ARMS:
        a, on = A[k]
        end[k] = hand[k] + a * on[:, None]
        p[k], w[k] = end[k] - a * L, block(a, Q[k]["wide"])
    for k in LEGS:
        q, t0, s = Q[k], joint_of(Pt, Rt, k), standing(P, W, k.split()[0], sole)
        g = share_of(q["bend"], knee, much)
        foot = q["far"] + Z * (1 - s)[:, None]
        d = foot - (t0 + (whole_way(q, t0, Rt, False) - t0) * g[:, None])
        on = np.clip(L - np.linalg.norm(d, axis=1), 0, past) + over_leg * smooth((40 - q["bend"]) / 30)
        a = between(d, between(foot - t0, foot - q["joint"], g), blur(s, 2.0))      # in the air the block runs from its top, on the floor from its sole; it changes over softly, or a small step flips the block
        end[k] = foot + a * (on * (1 - s))[:, None]
        w[k] = block(a, q["wide"])
        p[k] = on_floor(end[k], a, w[k]) - a * L
    return p, w, end


def body_up(P, W, sole=.252, much=MUCH, knee=KNEE, far=(.15, .85), most=.60):
    """Step 4: how far the body rises so that a standing leg's top is near its hip: far[0] studs at a slight bend, far[1] more at a deep one."""
    Pt, Rt = torso(P, W)
    n = len(Pt)
    Q, out = limb_points(P, W, sole), np.zeros(n)
    for k in LEGS:
        q = Q[k]
        g, h0 = share_of(q["bend"], knee), joint_of(Pt, Rt, k)
        need, todo = np.full(n, most), np.ones(n, bool)
        for z in np.arange(0, most + .01, .02):
            h = h0 + [0, 0, z]
            a = between(q["far"] - h, q["far"] - q["joint"], much * g)
            ok = np.linalg.norm(q["far"] - a * L - h, axis=1) <= far[0] + far[1] * g
            need[todo & ok] = z
            todo &= ~ok
        out = np.maximum(out, need * standing(P, W, k.split()[0], sole))
    return held(out, 7, 5.0)


def rise(c, R, h, others, most):
    """How far up a block (centre c, turn R, half sizes h) has to go until the others sit no deeper in it than they may, a number a frame."""
    n = len(c)
    z, todo = np.full(n, most), np.ones(n, bool)
    for up in np.arange(0, most, .02):
        d = np.max([depth(c + np.array([0, 0, up]), R, h, oc, oR, oh) - room for oc, oR, oh, room in others], 0)
        z[todo & (d <= 0)] = up
        todo &= d > 0
    return z


def held(z, wide, sigma):
    """The largest of the neighbouring frames, then a soft average: a lift that comes and goes slowly."""
    if len(z) < 7:
        return z
    y = np.pad(z, wide // 2, mode="edge")
    return blur(np.max([y[i:len(z) + i] for i in range(wide)], 0), sigma)


def clear(p, w, end, carry, steps=40, rounds=3, rate=.05, sigma=2.5, most=(48.0, 16.0), keep=.004, tilt=56.0, arms=.45):
    """Step 5. Every limb turns about its own far end, by small steps down the slope of how deep it sits in the others, an arm by most[0]
    degrees at most and a leg by most[1]. carry: 0 to 1 a frame for each leg, how much it carries the body; such a leg isn't pushed flatter
    than tilt degrees from upright. arms: how far an arm whose hand's half lies in a lifted thigh may rise first (never a hand on the floor)."""
    n = len(p["Torso"])
    a0 = {k: -w[k][:, :, 2] for k in LIMBS}
    W0 = {k: w[k].copy() for k in LIMBS}
    far = {k: p[k] + a0[k] * L for k in LIMBS}
    e1 = {k: orth(w["Torso"][:, :, 0], a0[k]) for k in LIMBS}
    e2 = {k: np.cross(a0[k], e1[k]) for k in LIMBS}
    V, end = {k: np.zeros((n, 2)) for k in LIMBS}, dict(end)
    least = {k: -1 + (1 + np.cos(tilt * D)) * carry[k] if k in carry else np.full(n, -1.0) for k in LIMBS}
    slim = {k: np.array(BOX[k]) - .02 for k in PARTS}
    q = .015
    probes = np.array([[q, 0], [-q, 0], [0, q], [0, -q]])

    def aim(k, v, i=slice(None)):
        a = norm(a0[k][i] + e1[k][i] * v[:, :1] + e2[k][i] * v[:, 1:])
        return a, turn_to(a0[k][i], a) @ W0[k][i]

    four = np.tile(np.arange(n), 4)
    for r in range(rounds):
        for k in LIMBS:
            if r == 0 and k in ARMS and arms:                         # the legs have found their place by now
                legs = [(p[o] + mv(w[o], MID[o]), w[o], slim[o], .10) for o in LEGS]
                z = held(rise(far[k] - a0[k] * .5, w[k], slim[k] * [1, 1, .5], legs, arms) * smooth((end[k][:, 2] - .5) / .5), 7, 3.5)
                end[k] = end[k] + np.array([0, 0, 1.0]) * z[:, None]
                far[k] = far[k] + np.array([0, 0, 1.0]) * z[:, None]
            others = [(np.tile(p[o] + mv(w[o], MID[o]), (4, 1)), np.tile(w[o], (4, 1, 1)), slim[o], room) for m, o, room in ROOM if m == k]
            for it in range(steps):
                v = np.concatenate([V[k] + h for h in probes])
                a, R = aim(k, v, four)
                c = keep * (v ** 2).sum(1) + 12 * np.maximum(least[k][four] + a[:, 2], 0) ** 2
                for oc, oR, oh, room in others:
                    c += 6 * np.maximum(depth(far[k][four] - a, R, slim[k], oc, oR, oh) - room, 0) ** 2
                c = c.reshape(4, n)
                g = blur(np.stack([c[0] - c[1], c[2] - c[3]], 1) / (2 * q), sigma)
                v = V[k] - g / (np.linalg.norm(g, axis=1, keepdims=True) + .10) * rate * (1 - .7 * it / steps)
                v *= np.minimum(1, np.tan(most[k in LEGS] * D) / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9))
                V[k] = v + .2 * (blur(v, 3.0) - v)                     # neighbouring frames find the same way out
            a, R = aim(k, V[k])
            far[k] = on_floor(end[k], a, R)
            p[k], w[k] = far[k] - a * L, R
    return p, w


def held_up(p, w, most=.40, spare=.04):
    """Step 4 too: how much further the torso has to rise until its legs fit under it."""
    rooms = {m: t for m, o, t in ROOM if o == "Torso"}
    legs = [(p[k] + mv(w[k], MID[k]), w[k], np.array(BOX[k]) - .02, rooms[k] + spare) for k in LEGS]
    return held(rise(p["Torso"], w["Torso"], np.array(BOX["Torso"]) - .02, legs, most), 5, 3.0)


def even(ref, w, stiff):
    """The angle that stays at ref where w is near 1 and otherwise turns as little as it can: springs from frame to frame, stiff frames long."""
    n, k = len(ref), float(stiff) ** 2
    d, r, x = w + 1e-6, w * ref, np.empty(n)
    d[:-1] += k
    d[1:] += k
    for i in range(1, n):                                             # three numbers a row: solved down and back up
        m = k / d[i - 1]
        d[i] -= m * k
        r[i] += m * r[i - 1]
    x[-1] = r[-1] / d[-1]
    for i in range(n - 2, -1, -1):
        x[i] = (r[i] + k * x[i + 1]) / d[i]
    return x


def steady(w, P, W, sole=.252, arm=14.0, leg=4.0, fly=.2):
    """Step 5: the blocks' turns about their own lines, evened out. They come in pointing where the R15's elbows and knees do, and follow those
    slowly (arm, leg: over about that many frames; a leg in the air slower than one on the floor: fly)."""
    Rt, n = w["Torso"], len(w["Torso"])
    if n < 5:
        return w
    w = dict(w)
    for k in LIMBS:
        V = np.swapaxes(Rt, 1, 2) @ w[k]                              # as the torso sees it
        a, side = -V[:, :, 2], V[:, :, 0]
        F = np.empty((n, 3))                                          # one side of the block, carried along without turning
        F[0] = side[0]
        for i in range(1, n):
            F[i] = orth(turn_to(a[i - 1][None], a[i][None])[0] @ F[i - 1], a[i])
        ref = np.degrees(np.unwrap(np.arctan2(dot(np.cross(F, side), a), dot(F, side))))
        g, stiff = (np.ones(n), arm) if k in ARMS else (fly + (1 - fly) * standing(P, W, k.split()[0], sole), leg)
        t = even(ref, g, stiff) * D
        w[k] = Rt @ block(a, F * np.cos(t)[:, None] + np.cross(a, F) * np.sin(t)[:, None])
    return w


def turned(p, w, P, W, sole=.252):
    """For each limb and frame: how far the block's front is from where the R15's elbow or knee points, and how fast it turns about its own line."""
    out, back = {}, np.swapaxes(w["Torso"], 1, 2)
    for k, q in limb_points(P, W, sole).items():
        a, x = -w[k][:, :, 2], w[k][:, :, 0]
        side = orth(q["wide"], a)
        b, y = mv(back, a), mv(back, x)
        z = np.array([orth(turn_to(b[i - 1][None], b[i][None])[0] @ y[i - 1], b[i]) for i in range(1, len(b))]).reshape(-1, 3)
        spin = np.degrees(np.arctan2(dot(np.cross(z, y[1:]), b[1:]), dot(z, y[1:])))
        out[k] = np.degrees(np.arctan2(dot(np.cross(x, side), a), dot(x, side))), np.concatenate([[0], spin])
    return out


def shell(n=9):
    """Points on the upper two thirds of a limb's block, against the middle of its top."""
    g = np.linspace(-HALF, HALF, n)
    X, Y = (v.ravel() for v in np.meshgrid(g, g))
    Z, U = (v.ravel() for v in np.meshgrid(np.linspace(-1.4, 0, 2 * n), g))
    o = np.ones(len(Z))
    return np.concatenate([np.stack([X, Y, 0 * X], 1)] + [np.stack([a * o, U, Z], 1) for a in (-HALF, HALF)] + [np.stack([U, a * o, Z], 1) for a in (-HALF, HALF)])


def attached(p, w, most=.08, rounds=3):
    """The end of step 6: where more air than most is between a limb's block and the torso, the block comes back to it."""
    S, h, p = shell(), np.array(BOX["Torso"], float), dict(p)
    for k in LIMBS:
        for _ in range(rounds):
            x = np.einsum("nij,kj->nki", w[k], S) + (p[k] - p["Torso"])[:, None]
            d = np.einsum("nji,nkj->nki", w["Torso"], x)
            v = np.clip(d, -h, h) - d                                 # from each point to the torso
            v = v[np.arange(len(v)), np.argmin(np.linalg.norm(v, axis=2), axis=1)]
            g = np.linalg.norm(v, axis=1)
            if g.max() <= most + .005:
                break
            m = mv(w["Torso"], v * (np.maximum(g - most, 0) / np.maximum(g, 1e-9))[:, None])
            p[k] = p[k] + (blur(m, 1.2) if len(m) > 5 else m)
    return p, w


def calmed(p, w, hip=CALM[0], shoulder=CALM[1]):
    """Step 5 too: a top's place at its hip or shoulder, as the torso sees it, is evened out over the frames beside it. Its far end stays."""
    Rt, p, w = w["Torso"], dict(p), dict(w)
    for k in LIMBS:
        sigma = hip if k in LEGS else shoulder
        if sigma <= 0 or len(Rt) < 7:
            continue
        far, h = p[k] - w[k][:, :, 2] * L, J[k] - J["Torso"]
        u = blur(np.einsum("nji,nj->ni", Rt, p[k] - p["Torso"]) - h, sigma)
        a = norm(far - p["Torso"] - mv(Rt, h + u))
        w[k] = turn_to(-w[k][:, :, 2], a) @ w[k]
        p[k] = on_floor(far, a, w[k]) - a * L
    return p, w


def eased(p, w, P, W, sole=.252, sigma=1.0):
    """The end of step 5: a block's line, as the torso sees it, is spread over the frames beside it. Its far end stays where it is, and so
    does a leg that stands on the floor."""
    if sigma <= 0 or len(w["Torso"]) < 7:
        return p, w
    Rt, p, w = w["Torso"], dict(p), dict(w)
    back = np.swapaxes(Rt, 1, 2)
    for k in LIMBS:
        far, a = p[k] - w[k][:, :, 2] * L, mv(back, -w[k][:, :, 2])
        g = 1 - standing(P, W, k.split()[0], sole) if k in LEGS else np.ones(len(a))
        b = norm(a * (1 - g[:, None]) + norm(blur(a, sigma)) * g[:, None])
        w[k] = Rt @ turn_to(a, b) @ back @ w[k]
        far = on_floor(far, -w[k][:, :, 2], w[k])
        p[k] = far + w[k][:, :, 2] * L
    return p, w


def lowest(top, R):
    """The lowest corner of a limb block's far end."""
    return (top - R[:, :, 2] * L)[:, 2] - HALF * (np.abs(R[:, 2, 0]) + np.abs(R[:, 2, 1]))


def foot_low(P, W, s, sole=.252):
    """The lowest corner of the R15's foot: a foot on its toes stands on them."""
    return np.min([(P[s + "Foot"] + mv(W[s + "Foot"], (x, y, -sole)))[:, 2] for x in (-HALF, HALF) for y in (-HALF, HALF)], 0)


def feet_down(P, W, p, w, sole=.252, gap=.17, rise=.40, sigma=1.5, sink=.25):
    """Step 7: a leg's block goes straight down until its foot is as low as the R15's. rise: over a foot this high in the air it has let go.
    gap: its top doesn't come off the torso by more than this for it (a gap that is there already may stay). sink: how far the body may go
    down after a leg that is still too short."""
    if gap <= 0:
        return dict(p), w
    if sink > 0:
        q, _ = feet_down(P, W, p, w, sole, gap, rise, sigma, 0)
        left = np.max([np.where(foot_low(P, W, k.split()[0], sole) < .06, lowest(q[k], w[k]), 0) for k in LEGS], 0)
        z = held(np.minimum(np.where(left > .05, left, 0), sink), 9, 6.0)
        p = {k: v if k in LEGS else v - np.outer(z, [0, 0, 1.0]) for k, v in p.items()}
        for k in ARMS:                                                # a hand on the floor stays there
            p[k] = p[k] + np.outer(z * (1 - smooth(lowest(p[k], w[k]) / .5)), [0, 0, 1.0])
    p = dict(p)
    S, h, down = shell(), np.array(BOX["Torso"], float), np.array([0, 0, 1.0])

    def off(top, R):
        x = np.einsum("nij,kj->nki", R, S) + (top - p["Torso"])[:, None]
        return np.linalg.norm(np.maximum(np.abs(np.einsum("nji,nkj->nki", w["Torso"], x)) - h, 0), axis=2).min(1)
    for k in LEGS:
        low, want = lowest(p[k], w[k]), np.maximum(foot_low(P, W, k.split()[0], sole), 0)
        need = np.maximum(low - want, 0) * smooth((rise - want) / (rise - .06))
        most = np.maximum(off(p[k], w[k]), gap)
        a, b = np.zeros(len(need)), np.ones(len(need))                # halved nine times: the part of the way its hip allows
        whole = off(p[k] - down * need[:, None], w[k]) <= most
        for _ in range(9):
            m = (a + b) / 2
            ok = off(p[k] - down * (need * m)[:, None], w[k]) <= most
            a, b = np.where(ok, m, a), np.where(ok, b, m)
        need = np.where(whole, need, need * a)
        p[k] = p[k] - down * np.minimum(blur(need, sigma), np.maximum(low, 0))[:, None]
    return p, w


def follow_rule(P, W, much=MUCH, elbow=ELBOW, knee=KNEE, over=.35, both=None, sole=.252, high=(1.20, 1.45), hip_gap=.17, ease=1.0, calm=CALM):
    """P, W: for every R15 part its joint and its turn away from the standing pose, one row a frame (studs; Z up, facing -Y).
    Back: the same for the six parts of the R6, placed by the points in J."""
    low = smooth((P["LowerTorso"][:, 2] - high[0]) / (high[1] - high[0]))
    carry = {s + " Leg": low * standing(P, W, s, sole) for s in SIDE}
    how = dict(sole=sole, much=much, elbow=elbow, knee=knee, over=over, both=both)
    up = body_up(P, W, sole, much, knee)
    for _ in range(2):
        up = up + held_up(*place(P, W, up=up, **how)[:2])
    p, w, end = place(P, W, up=up, **how)
    p, w = calmed(p, steady(w, P, W, sole), *calm)
    p, w = attached(*eased(*clear(p, w, end, carry), P, W, sole, ease))
    w = steady(w, P, W, sole, leg=2.5)                                # parting the blocks turns some of them about their own lines again
    return feet_down(P, W, p, w, sole, hip_gap)


def share_rule(P, W, leg=.6, arm=.5, sole=.252, grow=(4, 20)):
    """The older way, to put beside it: a top slides a fixed share of the way to the elbow or knee, and the block aims at the wrist or ankle."""
    Pt, Rt = torso(P, W)
    p, w = {"Torso": Pt, "Head": Pt + Rt[:, :, 2]}, {"Torso": Rt, "Head": W["Head"]}
    for k, q in limb_points(P, W, sole).items():
        t0 = joint_of(Pt, Rt, k)
        if "Arm" in k:
            t = t0 + (q["joint"] - t0) * (arm * smooth((q["bend"] - grow[0]) / (grow[1] - grow[0])))[:, None]
            p[k], w[k] = t, block(q["end"] - t, q["wide"])
            continue
        far = q["far"]
        xy = t0[:, :2] * (1 - leg) + q["joint"][:, :2] * leg
        d = np.linalg.norm(xy - far[:, :2], axis=1)
        xy = far[:, :2] + (xy - far[:, :2]) * np.minimum(1, L * .997 / np.maximum(d, 1e-9))[:, None]
        d = np.minimum(d, L * .997)
        up = np.where(q["joint"][:, 2] + t0[:, 2] > 2 * far[:, 2] - 1e-6, 1.0, -1.0)
        a = norm(far - np.concatenate([xy, (far[:, 2] + up * np.sqrt(L * L - d * d))[:, None]], 1))
        w[k] = block(a, q["wide"])
        p[k] = on_floor(far, a, w[k]) - a * L
    return p, w


# ------------------------------------------------------------------------------------------------------------- numbers to read
def flicks(P, W, p, w, sole=.252, least=8.0):
    """Where a block goes out and comes back within a frame or two each way, by at least so many degrees and half as much again as the
    R15's limb does (its line from shoulder to hand, or hip to sole): (limb, frame, degrees)."""
    def back(a, k):
        u, v = a[k:-k] - a[:-2 * k], a[2 * k:] - a[k:-k]
        m, n = np.linalg.norm(u, axis=1), np.linalg.norm(v, axis=1)
        return np.degrees(np.minimum(m, n)) * np.maximum(-dot(u, v) / np.maximum(m * n, 1e-9), 0)
    out = []
    for k, q in limb_points(P, W, sole).items():
        line, own, seen = norm(q["far"] - P[k.replace(" ", "Upper")]), -w[k][:, :, 2], []
        for j in (1, 2) if len(own) > 5 else ():
            x, y = back(own, j), back(line, j)
            for i in np.argsort(-x):
                if x[i] < least:
                    break
                if x[i] > 1.5 * y[i] and all(abs(i + j - f) > 4 for _, f, _ in seen):
                    seen.append((k, int(i + j), float(x[i])))
        out += seen
    return sorted(out, key=lambda q: -q[2])


def report(P, W, p, w, sole=.252):
    """What to look at: how far each top travels, how deep blocks sit in each other, how far a planted foot moves."""
    rows = []
    for k, q in limb_points(P, W, sole).items():
        t0 = joint_of(p["Torso"], w["Torso"], k)
        off = np.einsum("nji,nj->ni", w["Torso"], p[k] - t0)
        f = p[k] - w[k][:, :, 2] * L
        rows.append(f"  {k}: top leaves its joint by {np.linalg.norm(off, axis=1).max():.2f} studs at most (forward {-off[:, 1].min():.2f}, back {off[:, 1].max():.2f}, down {-off[:, 2].min():.2f}, up {off[:, 2].max():.2f}); "
                    f"its far end is at most {np.linalg.norm(f - q['far'], axis=1).max():.2f} from the R15's")
    seen = []
    for i, a in enumerate(PARTS):
        for b in PARTS[i + 1:]:
            if {a, b} == {"Torso", "Head"}:
                continue
            d = depth(p[a] + mv(w[a], MID[a]), w[a], BOX[a], p[b] + mv(w[b], MID[b]), w[b], BOX[b])
            seen.append((d.max(), a, b, int(d.argmax()), int((d > .2).sum())))
    for d, a, b, i, m in sorted(seen, reverse=True)[:4]:
        rows.append(f"  {a} in {b}: {d:.2f} studs deep at most (frame {i} of the clip), {m} frames over 0.2")
    low = min((p[k][:, 2] - np.maximum(w[k][:, 2, 2], 0) * L - HALF * (np.abs(w[k][:, 2, 0]) + np.abs(w[k][:, 2, 1]))).min() for k in LIMBS)
    rows.append(f"  lowest corner of a limb: {low:.3f}")
    for k in LEGS:                                                    # a foot that hangs where the R15 stands: what is left of it
        z = np.where(foot_low(P, W, k.split()[0], sole) < .03, lowest(p[k], w[k]), 0)
        rows.append(f"  {k}: its foot is at most {z.max():.2f} studs over the floor while the R15's stands (frame {int(z.argmax())} of the clip), {int((z > .1).sum())} frames over 0.1")
    q = {k: (abs(a), abs(b)) for k, (a, b) in turned(p, w, P, W, sole).items()}
    k, m = max(q, key=lambda n: q[n][0].max()), max(q, key=lambda n: q[n][1].max())
    rows.append(f"  a block's front is at most {q[k][0].max():.0f} degrees from where the R15's elbow or knee points ({k}, frame {int(q[k][0].argmax())} of the clip); "
                f"the fastest turn about its own line is {q[m][1].max():.1f} degrees a frame ({m}, frame {int(q[m][1].argmax())})")
    f = flicks(P, W, p, w, sole)
    rows.append("  blocks that go out and back within a few frames where the R15's limb doesn't: " + ("none" if not f else ", ".join(f"{k} at frame {i} ({d:.0f} degrees)" for k, i, d in f[:6]) + (f" and {len(f) - 6} more" if len(f) > 6 else "")))
    return "\n".join(rows)


# ------------------------------------------------------------------------------------------------------------------- in Blender
def read_r15(ob, frames):
    """Every part's joint and its turn away from the rest pose, in the armature's own space."""
    import bpy
    from mathutils import Matrix
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    rest = {b: ob.data.bones[b].matrix_local.to_3x3().normalized().inverted() for b in R15}
    P, W = {b: [] for b in R15}, {b: [] for b in R15}
    for f in frames:
        sc.frame_set(f)
        pb = ob.evaluated_get(dg).pose.bones
        for b in R15:
            m = pb[b].matrix
            P[b].append(m.to_translation()[:])
            W[b].append(np.array(m.to_3x3().normalized() @ rest[b]))
    return {b: np.array(v, float) for b, v in P.items()}, {b: np.array(v, float) for b, v in W.items()}


def limb_blocks(ob, off):
    """R6's own square blocks. Limb meshes that are already square stay; the rounded or jointed ones of the plain rig are replaced."""
    import bpy
    made = []
    for k in LIMBS:
        name = "R6_Block" + k.replace(" ", "")
        if name in bpy.data.objects:
            continue
        for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and o.vertex_groups and o.vertex_groups[0].name == k and any(m.type == "ARMATURE" and m.object == ob for m in o.modifiers)]:
            bpy.data.objects.remove(o, do_unlink=True)
        c = J[k] + off + np.array(MID[k])
        v = [tuple(c + np.array([x, y, z])) for x in (-.5, .5) for y in (-.5, .5) for z in (-1, 1)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.vertex_groups.new(name=k).add(list(range(8)), 1.0, "REPLACE")
        o.modifiers.new("Rigid joint", "ARMATURE").object = ob
        made.append(k)
    return made


def write_r6(ob, frames, p, w, label):
    """The new motion as an action of its own: location and rotation of six bones, a key a frame."""
    import bpy
    from mathutils import Matrix, Vector
    bones = ob.data.bones
    off = np.array(bones["Torso"].head_local) - J["Torso"]                     # where the R6 stands in its own rest pose
    old = ob.animation_data.action if ob.animation_data else None
    if old:
        old.use_fake_user = True
    act = bpy.data.actions.new(label)
    act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=ob.name)
    bag = act.layers.new("Keys").strips.new(type="KEYFRAME").channelbag(slot, ensure=True)
    rows = {k: ([], []) for k in PARTS}
    for i in range(len(frames)):
        M = {}
        for k in PARTS:
            at = Matrix(np.asarray(w[k][i]).tolist()).to_4x4()
            at.translation = Vector(p[k][i] + off)
            M[k] = at @ Matrix.Translation(Vector(-(J[k] + off))) @ bones[k].matrix_local
        for k in PARTS:
            b, up = bones[k], bones[k].parent
            more = dict(parent_matrix=M[up.name], parent_matrix_local=up.matrix_local) if up and up.name in M else {}
            loc, q, _ = b.convert_local_to_pose(M[k], b.matrix_local, invert=True, **more).decompose()
            if rows[k][1]:
                q.make_compatible(rows[k][1][-1])
            rows[k][0].append(loc)
            rows[k][1].append(q)
    for k in PARTS:
        ob.pose.bones[k].rotation_mode = "QUATERNION"
        for path, vals, n in (("location", rows[k][0], 3), ("rotation_quaternion", rows[k][1], 4)):
            for j in range(n):
                c = bag.fcurves.new(ob.pose.bones[k].path_from_id(path), index=j, group_name=k)
                c.keyframe_points.add(len(frames))
                c.keyframe_points.foreach_set("co", np.array([(f, v[j]) for f, v in zip(frames, vals)], float).ravel())
                c.keyframe_points.foreach_set("interpolation", [1] * len(frames))       # linear between neighbouring frames
                c.update()
    ob.animation_data_create()
    ob.animation_data.action, ob.animation_data.action_slot = act, slot
    return act, off


def saved(ob, frames, p, off):
    """After saving and reopening: how far the parts are from what was meant, in studs."""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    worst = 0.0
    for i, f in enumerate(frames):
        bpy.context.scene.frame_set(f)
        e = ob.evaluated_get(dg)
        for k in PARTS:
            m = np.array(e.pose.bones[k].matrix @ ob.data.bones[k].matrix_local.inverted())
            worst = max(worst, float(np.linalg.norm(m[:3, :3] @ (J[k] + off) + m[:3, 3] - (p[k][i] + off))))
    return worst


def main(args):
    import bpy

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default
    out = args[0]
    sc = bpy.context.scene
    a, b = bpy.data.objects[opt("--r15", "R15")], bpy.data.objects[opt("--r6", "R6")]
    frames = list(range(int(opt("--from", sc.frame_start)), int(opt("--to", sc.frame_end)) + 1))
    P, W = read_r15(a, frames)
    ground = float(a.data.bones["LeftFoot"].head_local.z)                      # the rest pose stands on the floor, so this is ankle to sole
    kind = opt("--rule", "follow")
    if kind == "share":
        leg, arm = float(opt("--leg", .6)), float(opt("--arm", .5))
        p, w = share_rule(P, W, leg, arm, ground)
        label = opt("--label", f"R6 share, legs {leg:.0%} arms {arm:.0%}")
    else:
        e, k = (float(x) for x in opt("--straight", f"{ELBOW[0]},{KNEE[0]}").split(","))
        globals()["SHORT"], globals()["SOON"] = int(opt("--short-step", SHORT)), int(opt("--soon", SOON))
        p, w = follow_rule(P, W, float(opt("--much", MUCH)), (e, max(ELBOW[1], e + 40)), (k, max(KNEE[1], k + 40)), float(opt("--over", .35)),
                           1.0 if "--both-hands" in args else None, ground, hip_gap=float(opt("--hip-gap", .17)), ease=float(opt("--ease", 1.0)),
                           calm=[float(x) for x in opt("--calm", f"{CALM[0]},{CALM[1]}").split(",")])
        label = opt("--label", "R6 follow")
    act, off = write_r6(b, frames, p, w, label)
    made = limb_blocks(b, off)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    bpy.ops.wm.open_mainfile(filepath=out)
    b = bpy.data.objects[opt("--r6", "R6")]
    err = saved(b, frames, p, off)
    print(f"R6 {kind}: {len(frames)} frames, action '{b.animation_data.action.name}'" + (f", square blocks made for {', '.join(made)}" if made else ""))
    print(report(P, W, p, w, ground))
    print(f"  saved and reopened: at most {err:.5f} studs from what was meant")
    if err > .002:
        raise SystemExit("the saved file is not what was meant")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
