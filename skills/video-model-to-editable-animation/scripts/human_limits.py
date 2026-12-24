"""Is every joint, in every frame, somewhere a person could hold it?

    blender -b --factory-startup "scene.blend" --python-exit-code 1 -P human_limits.py -- [options]

    --rig NAME                    only this armature (repeat for more). Without it: every armature it can read
    --map bones.json              bone names for a rig it doesn't know, e.g. {"upperarm.L": "Arm_L", "lowerarm.L": "ForeArm_L", ...}
    --from F --to F               only these frames (otherwise the scene's range)
    --step 0.5                    also read between the frames
    --look 8 --broken 20          degrees past a joint's end: from the first on it is listed, from the second on it is broken
    --allow "left wrist:120:128"  a stretch somebody has looked at and wants like that (repeat)
    --json out.json               the findings as data
    --only-print                  never fail

It ends with exit code 1 when a joint is broken, so a build that runs it can't pass off a broken pose as finished. It changes nothing in the file.

What it knows by name: Roblox R15, Unreal's mannequins, Mixamo, Blender's own human (Rigify's plain skeleton). An R6 body has no elbows and no
knees: check the R15 it is made from. The body's rest pose may be hanging arms, an A or a T, facing any way.

How it reads a joint: not as Euler angles of a bone, which mean something else on every rig, but as what a doctor would measure. Where does the
upper arm point, seen from the chest? How far is it turned about its own line, for the way it points? How far is the elbow bent, and does it bend
the way elbows bend? Where is the thumb against the elbow's fold? And so on for hips, knees, feet, waist and neck. Every number is "degrees past
the end of what a trained grown person can do": 0 is fine. The usual clinical ranges are in the tables below; how far an upper arm turns depends
on where it points (straight up it can hardly turn outward any more), so that has a table of its own.

numpy is all it needs, and Blender brings that.
"""
import json
import sys

import numpy as np

LOOK, BROKEN = 8.0, 20.0
D = np.pi / 180
# ---------------------------------------------------------------------------------------------------- what a person can do (degrees)
WAIST = dict(turn=55, forward=85, back=35, side=40)            # chest against hips
NECK = dict(turn=80, forward=60, back=65, side=45)             # head against chest
ELBOW = dict(bend=148, sideways=6)                             # and never backwards
FOREARM = dict(palm_down=85, palm_up=92)                       # from the thumb-up middle
WRIST = dict(palm=75, back=70, thumb=25, little=40)
THIGH = dict(out=60, into=50)                                  # turned about its own line
KNEE = dict(bend=152, sideways=6)
FOOT = dict(up=38, down=62, turned=42, sole_in=45, sole_out=25)  # against the shin
ADVICE = {
    "shoulder too far": "the arm is too far behind the body or across it: turn the chest (and the hips) that way, or bring the hand back in front of the shoulder",
    "upper arm turned": "the elbow points where it can't: move its pole. For most poses the point of a bent elbow looks down, out or back, not up or in",
    "elbow": "it bends backwards or too far: move the elbow's pole, or the hand",
    "elbow sideways": "the forearm leaves the way the elbow folds: turn the upper arm about its own line until its front looks where the forearm goes",
    "forearm rolled": "the palm is turned too far: turn the whole arm at the shoulder, or let the held thing turn. After a back-hand cut the palm looks forward with the thumb up",
    "wrist": "the hand is bent too far: let the held thing tilt by 10 to 20 degrees, or move the hand so that the forearm comes from behind it",
    "hip too far": "the leg goes further than a hip lets it: turn or lean the hips with it",
    "thigh turned": "the knee looks where it can't: turn the knee's pole, or the hips and the foot with it",
    "knee": "it bends forwards or too far: move the knee's pole, or the foot",
    "knee sideways": "the shin leaves the way the knee folds: turn the thigh about its own line until its front looks where the shin comes from",
    "ankle": "the foot is bent too far up or down against its shin: lift the heel, or bring the knee forward",
    "foot against knee": "the foot looks past where the knee looks: turn the knee with it, or pivot the foot on its ball",
    "foot on its edge": "the foot is tipped too far sideways against the shin: point it along the way the leg leans, or let it rock onto the edge that is down",
    "waist turned": "the chest is wrung against the hips: let hips and feet turn with it",
    "waist bent": "the back is bent too far: tip the hips with it",
    "neck turned": "the head looks too far round: turn the chest too, or let the eyes do the rest",
    "neck bent": "the head is tipped too far against the chest"}


# ---------------------------------------------------------------------------------------------------------------- small maths
def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def dot(a, b):
    return np.sum(np.asarray(a) * np.asarray(b), axis=-1)


def orth(v, n):
    """v without its part along the unit vector n, made unit."""
    return norm(v - dot(v, n)[..., None] * n)


def mv(m, v):
    return np.einsum("...ij,...j->...i", m, v)


def T(m):
    return np.swapaxes(m, -1, -2)


def between(a, b):
    return np.degrees(np.arccos(np.clip(dot(norm(a), norm(b)), -1, 1)))


def about(u, a, b):
    """Signed degrees from a to b, turning about u."""
    a, b = orth(a, u), orth(b, u)
    return np.degrees(np.arctan2(dot(np.cross(a, b), u), dot(a, b)))


def frame(a, b):
    x = norm(a)
    y = orth(b, x)
    return np.stack([x, y, np.cross(x, y)], -1)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _twist(R):
    """How far R turns about its first axis (radians), whatever else it does."""
    w, x = 1 + R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2], R[:, 2, 1] - R[:, 1, 2]
    a = 2 * np.arctan2(x, w)
    flip = w < 1e-6                                                          # half a turn: read it from the other axes
    if flip.any():
        a = np.where(flip, np.where(np.abs(R[:, 0, 0] + 1) < 1e-6, 0, np.pi), a)
    return (a + np.pi) % (2 * np.pi) - np.pi


def swing_twist(R):
    """R: a line and two axes square to it, against the same of its parent. How far it is turned about the parent's line (degrees), and where its
    line points then, seen from the turned parent."""
    a, v = _twist(R), R[:, :, 0]
    return np.degrees(a), np.stack([v[:, 0], v[:, 1] * np.cos(a) + v[:, 2] * np.sin(a), -v[:, 1] * np.sin(a) + v[:, 2] * np.cos(a)], -1)


def oval(a, b, a1, a0, b1, b0):
    """Degrees past an oval with four different half axes: a up to a1 one way and a0 the other, b the same."""
    r = np.hypot(a / np.where(a > 0, a1, a0), b / np.where(b > 0, b1, b0))
    return np.hypot(a, b) * np.maximum(1 - 1 / np.maximum(r, 1e-9), 0)


def past(v, over, under):
    return np.sign(v) * np.maximum(np.abs(v) - np.where(v > 0, over, under), 0)


# ---------------------------------------------------------------------------------------------------- where a limb may point: a fence
OUT, FWD, UP = np.eye(3)                                       # what the chest or the hips see: out to the limb's own side, forward, up


def _c(a):
    return np.cos(a * D)


def _s(a):
    return np.sin(a * D)


def _n(*v):
    return norm(np.array(v, float))


def compass(az, el):
    """0 = straight out to the side, 90 = forward, -90 = back, 180 = across the body; height -90 = down, 90 = up."""
    return np.array([_c(az) * _c(el), _s(az) * _c(el), _s(el)])


class Fence:
    def __init__(s, middle, points):
        s.mid = middle
        s.x = orth(OUT, middle)
        s.y = np.cross(middle, s.x)
        P = np.array([compass(*p) for p in points])
        a = np.arctan2(P @ s.y, P @ s.x)
        o = np.argsort(a)
        a, r = a[o], np.degrees(np.arccos(np.clip(P[o] @ middle, -1, 1)))
        s.a, s.r = np.r_[a[-1] - 2 * np.pi, a, a[0] + 2 * np.pi], np.r_[r[-1], r, r[0]]

    def past(s, u):
        a, r = np.arctan2(u @ s.y, u @ s.x), np.degrees(np.arccos(np.clip(u @ s.mid, -1, 1)))
        return np.maximum(r - np.interp(a, s.a, s.r), 0)


ARM0 = _n(.50, .85, -.15)
ARM = Fence(ARM0, ((-90, -30), (-64, -14), (-50, 0), (-44, 20), (-42, 45), (-50, 66), (-100, 78), (180, 70), (152, 48), (143, 18), (140, 0), (144, -30), (160, -50), (180, -60), (-150, -57), (-118, -48)))
LEG = Fence(_n(.30, .70, -.60), ((-90, -58), (-60, -42), (-30, -18), (0, 0), (30, 22), (60, 38), (90, 42), (110, 34), (124, 8), (136, -26), (160, -52), (180, -60), (-140, -60)))

# ------------------------------------------------------------------ how far an upper arm turns about its own line, for the way it points
# the way it points; where a forearm bent to a right angle points at the end of the outward turn; and at the end of the inward turn
TURN = [((.05, 0, -1), _c(80) * FWD + _s(80) * OUT, _c(100) * FWD - _s(100) * OUT),                                 # hanging
        ((1, 0, -1), _c(85) * FWD + _s(85) * _n(1, 0, 1), _c(82) * FWD - _s(82) * _n(1, 0, 1)),                     # out, half way up
        ((1, 0, 0), _c(100) * FWD + _s(100) * UP, _c(80) * FWD - _s(80) * UP),                                      # straight out
        ((1, 0, 1), _c(112) * FWD + _s(112) * _n(-1, 0, 1), _c(45) * FWD - _s(45) * _n(-1, 0, 1)),                  # out and up
        (compass(-40, 0), _c(100) * compass(50, 0) + _s(100) * UP, _c(68) * compass(50, 0) - _s(68) * UP),          # out and back, level
        ((.6, -.6, -.75), _c(75) * _n(.55, .80, -.2) + _s(75) * _n(.75, -.1, .65), _c(88) * _n(.55, .80, -.2) - _s(88) * _n(.75, -.1, .65)),   # out and back, low
        ((.1, -.766, -.643), _c(60) * _n(0, .643, -.766) + _s(60) * OUT, _c(100) * _n(0, .643, -.766) - _s(100) * OUT),                        # straight back
        ((0, 1, -1), _c(68) * _n(0, 1, 1) + _s(68) * OUT, _c(98) * _n(0, 1, 1) - _s(98) * OUT),                     # forward, half way up
        ((.1, 1, 0), _c(48) * UP + _s(48) * OUT, _c(112) * UP - _s(112) * OUT),                                     # straight forward
        ((1, 1, 0), _c(80) * _n(-.5, .5, .707) + _s(80) * _n(.5, -.5, .707), _c(92) * _n(-.5, .5, .707) - _s(92) * _n(.5, -.5, .707)),         # forward and out, level
        ((-.5, .85, 0), _c(32) * UP + _s(32) * _n(.85, .5, 0), _c(108) * UP - _s(108) * _n(.85, .5, 0)),            # across the chest
        ((.15, 1, 1), _c(32) * _n(0, -1, 1) + _s(32) * OUT, _c(105) * _n(0, -1, 1) - _s(105) * OUT),                # forward and up
        ((.15, 0, 1), _c(18) * -FWD + _s(18) * OUT, _c(120) * -FWD - _s(120) * OUT)]                                # overhead
_F0 = orth(np.array([-.35, 0, .9]), ARM0)


def carried(u):
    """The way a forearm folds with the arm in front and the elbow down, carried to any other direction of the arm without turning."""
    c, v = u @ ARM0, np.cross(np.broadcast_to(ARM0, u.shape), u)
    return _F0 * c[:, None] + np.cross(v, np.broadcast_to(_F0, u.shape)) + v * (v @ _F0)[:, None] / (1 + np.maximum(c, -.999))[:, None]


_A = np.array([norm(np.array(t[0], float)) for t in TURN])
_o, _i = (about(_A, carried(_A), np.array([t[j] for t in TURN])) for j in (1, 2))
_i = _o - (_o - _i) % 360
_MID, _HALF = (_o + _i) / 2, (_o - _i) / 2


def turned_too_far(u, fold):
    """Degrees an upper arm is turned past its end: + outward, - inward."""
    a = np.degrees(np.arccos(np.clip(u @ _A.T, -1, 1)))
    w = np.exp(-(a / 24) ** 2) + 1e-4 / (1 + (a / 24) ** 4)
    w /= w.sum(1, keepdims=True)
    middle = np.degrees(np.angle((w * np.exp(1j * _MID * D)).sum(1)))
    t = (about(u, carried(u), fold) - middle + 180) % 360 - 180
    return past(t, w @ _HALF, w @ _HALF)


# ------------------------------------------------------------------------------------------------------------------- the joints
def off_hinge(lower, upper, fold, rest=0.0):
    """A hinge lets a lower limb move in half a plane. Degrees it is folded to the wrong side; degrees it leaves the plane. rest: sideways by build."""
    side = np.degrees(np.arcsin(np.clip(dot(lower, np.cross(upper, fold)), -1, 1))) - rest
    wrong = np.degrees(np.arcsin(np.clip(-dot(lower, fold), 0, 1)))
    return wrong, side


def spine_joint(A, B, ends):
    """One trunk part against the one below it; both with their axes left, back, up."""
    R = T(A) @ B
    R = R[:, [2, 1, 0]][:, :, [2, 1, 0]] * np.array([[1, 1, -1], [1, 1, -1], [-1, -1, 1]])
    a, v = swing_twist(R)
    w = np.maximum(np.hypot(v[:, 1], v[:, 2]), 1e-9)
    lean = np.degrees(np.arctan2(w, v[:, 0]))
    return past(a, ends["turn"], ends["turn"]), oval(-v[:, 1] / w * lean, v[:, 2] / w * lean, ends["forward"], ends["back"], ends["side"], ends["side"])


def joints(r):
    """{joint: degrees past its end for every frame}. r: what read() gives."""
    out = {}
    out["waist turned"], out["waist bent"] = spine_joint(r["hips"], r["chest"], WAIST)
    out["neck turned"], out["neck bent"] = spine_joint(r["chest"], r["head"], NECK)
    for side, sx in (("left", 1.0), ("right", -1.0)):
        x, X = r[side], np.array([sx, -1, 1.0])
        see = lambda v, R=r["chest"]: mv(T(R), v) * X
        u, f, b = see(x["upper"]), see(x["fore"]), see(x["fold"])
        bend = between(u, f)
        way = b if r["blocks"] else np.where((bend > 20)[:, None], orth(f, u), b)         # a bent elbow shows its own hinge
        out[side + " shoulder too far"] = ARM.past(u)
        out[side + " upper arm turned"] = turned_too_far(u, way) * (1 if r["blocks"] else ease((bend - 8) / 22))
        wrong, off = off_hinge(f, u, way)
        out[side + " elbow"] = np.maximum(bend - ELBOW["bend"], 0) + np.maximum(wrong - ELBOW["sideways"], 0)
        out[side + " elbow sideways"] = past(off, ELBOW["sideways"], ELBOW["sideways"])
        fold = orth(way * _c(bend)[:, None] - u * _s(bend)[:, None], f)                    # the same hinge, seen from the forearm
        a, v = swing_twist(T(frame(f, fold)) @ frame(see(x["hand"]), see(x["thumb"])))
        a = -a                                                                             # the mirror of X turns the sense round: + = palm down
        w = np.maximum(np.hypot(v[:, 1], v[:, 2]), 1e-9)
        lean = np.degrees(np.arctan2(w, v[:, 0]))
        out[side + " forearm rolled"] = past(a, FOREARM["palm_down"], FOREARM["palm_up"])
        out[side + " wrist"] = oval(-v[:, 2] / w * lean, v[:, 1] / w * lean, WRIST["palm"], WRIST["back"], WRIST["thumb"], WRIST["little"])
        see = lambda v, R=r["hips"]: mv(T(R), v) * X
        t, k, s = see(x["thigh"]), see(x["cap"]), see(x["shin"])
        bend = between(t, s)
        out[side + " hip too far"] = LEG.past(t)
        e, c = np.cross(np.array([0, 0, -1.0]), t), -t[:, 2]
        F = np.broadcast_to(FWD, t.shape)
        g = F * c[:, None] + np.cross(e, F) + e * (e @ FWD)[:, None] / (1 + np.maximum(c, -.999))[:, None]
        out[side + " thigh turned"] = past(-about(t, g, k), THIGH["out"], THIGH["into"]) * ease((bend - 8) / 25)
        wrong, off = off_hinge(s, t, -k, x["knock"] * sx)
        out[side + " knee"] = np.maximum(bend - KNEE["bend"], 0) + np.maximum(wrong - KNEE["sideways"], 0)
        out[side + " knee sideways"] = past(off, KNEE["sideways"], KNEE["sideways"])
        S = frame(x["shin"], x["shinfront"])
        toes, sole = mv(T(S), x["foot"]), mv(T(S), x["soleup"])
        down, flat = toes[:, 0], -sole[:, 0]
        up = -np.degrees(np.arctan2(down, flat))                                           # all the way round: past straight down reads as more than 90
        h = toes[:, 1:] * flat[:, None] + sole[:, 1:] * down[:, None]
        out[side + " ankle"] = past(up, FOOT["up"], FOOT["down"])
        out[side + " foot against knee"] = past(np.degrees(np.arctan2(h[:, 1] * sx, h[:, 0])), FOOT["turned"], FOOT["turned"])
        tip = np.degrees(np.arcsin(np.clip(np.cross(toes, sole)[:, 0] * sx, -1, 1)))         # + = the sole looks out, - = it looks in
        out[side + " foot on its edge"] = past(tip, FOOT["sole_out"], FOOT["sole_in"])
    return out


def findings(over, frames, look=LOOK, broken=BROKEN, allow=(), gap=3):
    """[{joint, worst (degrees past the end), at, first, last, broken}] for every stretch past `look`."""
    out, frames = [], np.asarray(frames, float)
    for name, v in over.items():
        v = v.copy()
        for joint, a, b in allow:
            if joint == name:
                v[(frames >= a) & (frames <= b)] = 0
        i = np.flatnonzero(np.abs(v) > look)
        for s in np.split(i, np.flatnonzero(np.diff(i) > gap) + 1):
            if len(s):
                j = s[np.argmax(np.abs(v[s]))]
                hard = look if name.endswith(("elbow", "knee")) else broken                # these two have no give at all
                out.append(dict(joint=name, worst=round(float(v[j]), 1), at=float(frames[j]), first=float(frames[s[0]]), last=float(frames[s[-1]]), broken=bool(abs(v[j]) > hard)))
    return sorted(out, key=lambda x: (-x["broken"], x["first"]))


# ------------------------------------------------------------------------------------------------------------- reading a skeleton
def _sides(l, r, **names):
    return {k + s: v.format(x) for k, v in names.items() for s, x in ((".L", l), (".R", r))}


KNOWN = {
    "R15": dict(_sides("Left", "Right", upperarm="{}UpperArm", lowerarm="{}LowerArm", hand="{}Hand", thigh="{}UpperLeg", shin="{}LowerLeg", foot="{}Foot"), head="Head"),
    "Unreal": dict(_sides("l", "r", upperarm="upperarm_{}", lowerarm="lowerarm_{}", hand="hand_{}", thigh="thigh_{}", shin="calf_{}", foot="foot_{}", toe="ball_{}",
                          index="index_01_{}", middle="middle_01_{}", little="pinky_01_{}"), head="head"),
    "Mixamo": dict(_sides("Left", "Right", upperarm="mixamorig:{}Arm", lowerarm="mixamorig:{}ForeArm", hand="mixamorig:{}Hand", thigh="mixamorig:{}UpLeg", shin="mixamorig:{}Leg",
                          foot="mixamorig:{}Foot", toe="mixamorig:{}ToeBase", index="mixamorig:{}HandIndex1", middle="mixamorig:{}HandMiddle1", little="mixamorig:{}HandPinky1"), head="mixamorig:Head"),
    "Blender human": dict(_sides("L", "R", upperarm="upper_arm.{}", lowerarm="forearm.{}", hand="hand.{}", thigh="thigh.{}", shin="shin.{}", foot="foot.{}", toe="toe.{}",
                                 index="f_index.01.{}", middle="f_middle.01.{}", little="f_pinky.01.{}"), head="spine.006")}
NEEDED = [x + s for x in ("upperarm", "lowerarm", "hand", "thigh", "shin", "foot") for s in (".L", ".R")] + ["head"]


def names_for(bones):
    """(kind, {role: bone}) for a skeleton known by its names, or (None, None)."""
    bones = list(bones)
    for kind, m in KNOWN.items():
        got = {role: next((b for b in bones if b == n or b.split(":")[-1] == n.split(":")[-1]), None) for role, n in m.items()}
        if all(got[r] for r in NEEDED):
            return kind, {r: b for r, b in got.items() if b}
    return None, None


def common(parents, a, b):
    """The nearest bone both hang from: the chest for the arms, the hips for the legs."""
    up, x = [], a
    while x:
        up.append(x)
        x = parents.get(x)
    x = b
    while x and x not in up:
        x = parents.get(x)
    return x


def read(rest_at, rest_turn, at, turn, parents, m, blocks=False):
    """What joints() wants, from a skeleton: rest_at[bone] (3), rest_turn[bone] (3,3) in the armature's space, at[bone] (n,3) and turn[bone]
    (n,3,3) in the world. m: {role: bone}. blocks: a body of blocks (R15), whose limbs lie along the block and not from joint to joint."""
    J = {r: np.asarray(rest_at[b], float) for r, b in m.items()}
    chest, hips = m.get("chest") or common(parents, m["upperarm.L"], m["upperarm.R"]), m.get("hips") or common(parents, m["thigh.L"], m["thigh.R"])
    if not chest or not hips or chest == hips:
        raise ValueError("can't tell the chest from the hips: name them with --map (\"chest\", \"hips\")")
    snap = lambda v: (np.sign(v[np.argmax(np.abs(v))]) * np.eye(3)[np.argmax(np.abs(v))]) if np.abs(norm(v)).max() > .9 else norm(v)      # rest poses stand along an axis
    left = snap(J["thigh.L"] - J["thigh.R"])
    up = snap(orth(J["head"] - (J["thigh.L"] + J["thigh.R"]) / 2, left))
    back = np.cross(up, left)
    B = np.stack([left, back, up], -1)                                                     # the body's own axes in the armature's space
    A = {b: turn[b] @ np.asarray(rest_turn[b], float).T for b in {*m.values(), chest, hips}}            # what the bone has done to its rest pose, in the world
    front = -back
    r = dict(hips=A[hips] @ B, chest=A[chest] @ B, head=A[m["head"]] @ B, blocks=blocks)
    for side, s, sx in (("left", ".L", 1.0), ("right", ".R", -1.0)):
        g = lambda role, v: mv(A[m[role + s]], np.asarray(v, float))
        line = lambda a, b: -up if blocks else norm(J[b + s] - J[a + s])
        run = lambda a, b: g(a, -up) if blocks else norm(at[m[b + s]] - at[m[a + s]])
        du, dl = line("upperarm", "lowerarm"), line("lowerarm", "hand")
        fold = orth(dl, du) if not blocks and between(du, dl) > 4 else orth(front, du)      # arms that are straight at rest fold to the front
        dh = norm(J["middle" + s] - J["hand" + s]) if "middle" + s in J else dl
        th = J["index" + s] - J["little" + s] if "index" + s in J and "little" + s in J else front
        toes = J["toe" + s] - J["foot" + s] if "toe" + s in J else front
        x = dict(upper=run("upperarm", "lowerarm"), fore=run("lowerarm", "hand"), fold=g("upperarm", fold), hand=g("hand", dh), thumb=g("hand", orth(th, dh)),
                 thigh=run("thigh", "shin"), shin=run("shin", "foot"), foot=g("foot", norm(toes - (toes @ up) * up)), soleup=g("foot", up))
        dt, ds = line("thigh", "shin"), line("shin", "foot")
        cap = norm(np.cross(dt, left))
        x["cap"], x["shinfront"] = g("thigh", cap), g("shin", norm(np.cross(ds, left)))
        x["knock"] = float(np.degrees(np.arcsin(np.clip(ds @ np.cross(dt, -cap), -1, 1))))          # a shin rarely stands exactly in line with its thigh
        r[side] = x
    return r


# --------------------------------------------------------------------------------------------------------------------- Blender
def read_blender(ob, frames, given=None):
    import bpy
    bones = ob.data.bones
    kind, m = names_for(b.name for b in bones)
    if given:
        m = {**(m or {}), **given}
        kind = kind or "named by --map"
    if not m or any(r not in m for r in NEEDED):
        return None, None
    missing = [b for b in m.values() if b not in bones]
    if missing:
        raise SystemExit(f"{ob.name}: no bone called {', '.join(missing)}")
    turned = lambda M: np.array((M.to_3x3().normalized()), float)
    use = {b.name for b in bones}
    rest_at, rest_turn = {b: np.array(bones[b].head_local, float) for b in use}, {b: turned(bones[b].matrix_local) for b in use}
    parents = {b.name: b.parent.name if b.parent else None for b in bones}
    want = sorted({*m.values(), common(parents, m["upperarm.L"], m["upperarm.R"]), common(parents, m["thigh.L"], m["thigh.R"])} - {None})
    at, turn = {b: np.zeros((len(frames), 3)) for b in want}, {b: np.zeros((len(frames), 3, 3)) for b in want}
    scene = bpy.context.scene
    for i, f in enumerate(frames):
        scene.frame_set(int(np.floor(f)), subframe=float(f - np.floor(f)))
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for b in want:
            M = e.matrix_world @ e.pose.bones[b].matrix
            at[b][i], turn[b][i] = np.array(M.translation, float), turned(M)
    return kind, read(rest_at, rest_turn, at, turn, parents, m, blocks=kind == "R15")


def main():
    import bpy
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default
    many = lambda name: [args[i + 1] for i, a in enumerate(args) if a == name]
    scene = bpy.context.scene
    step = float(opt("--step", 1))
    frames = np.arange(float(opt("--from", scene.frame_start)), float(opt("--to", scene.frame_end)) + 1e-6, step)
    allow = [(a.rsplit(":", 2)[0], float(a.rsplit(":", 2)[1]), float(a.rsplit(":", 2)[2])) for a in many("--allow")]
    given = json.load(open(opt("--map"), encoding="utf-8")) if opt("--map") else None
    look, broken = float(opt("--look", LOOK)), float(opt("--broken", BROKEN))
    was, only, report, bad, kinds = (scene.frame_current, scene.frame_subframe), many("--rig"), {}, 0, set()
    if only and (gone := [n for n in only if n not in bpy.data.objects]):
        raise SystemExit("no armature called " + ", ".join(gone))
    for ob in [o for o in scene.objects if o.type == "ARMATURE" and (not only or o.name in only)]:
        kind, r = read_blender(ob, frames, given)
        if r is None:
            why = "an R6 body has no elbows and knees: check the R15 it is made from" if "Left Arm" in ob.data.bones else "bones it doesn't know: name them with --map"
            print(f"HUMAN {ob.name}: not checked ({why})")
            report[ob.name] = dict(checked=False, why=why)
            bad += bool(only) and "Left Arm" not in ob.data.bones
            continue
        found = findings(joints(r), frames, look, broken, allow, gap=3 / step)
        report[ob.name] = dict(checked=True, skeleton=kind, frames=[float(frames[0]), float(frames[-1])], step=step, look=look, broken=broken, findings=found)
        for x in found:
            print(f"HUMAN {ob.name}: {'BROKEN' if x['broken'] else 'look at'} {x['joint']}, {abs(x['worst']):.0f} degrees past its end at {x['at']:g} ({x['first']:g} to {x['last']:g})")
            kinds.add(x["joint"].replace("left ", "").replace("right ", ""))
        n = sum(x["broken"] for x in found)
        bad += n
        print(f"HUMAN {ob.name} ({kind}, {len(frames)} frames): " + (f"{n} broken, {len(found) - n} to look at" if found else "every joint inside what a person can do"))
    for k in sorted(kinds):
        print(f"HUMAN   {k}: {ADVICE[k]}")
    scene.frame_set(was[0], subframe=was[1])
    if not any(v["checked"] for v in report.values()):
        print("HUMAN nothing was checked: no armature it can read")
        bad += 1
    if opt("--json"):
        json.dump(report, open(opt("--json"), "w", encoding="utf-8"), indent=1)
    if bad and "--only-print" not in args:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
