"""The joints of a body by the names its bones have: Roblox R15, Unreal's mannequins, Mixamo, Blender's own human, or your own with a map.
Used by first_pictures.py and pose_from_points.py, inside Blender. Nothing here changes the file.

A map for another rig: {"upperarm.L": "Arm_L", "lowerarm.L": ..., "hand.L", "thigh.L", "shin.L", "foot.L", the same with .R, "head": ...};
"toe.L", "middle.L" (first bone of the middle finger), "neck" and "hips" may be added."""
import bpy, json
import numpy as np


def _sides(l, r, **names):
    return {k + s: v.format(x) for k, v in names.items() for s, x in ((".L", l), (".R", r))}


KNOWN = [
    dict(_sides("Left", "Right", upperarm="{}UpperArm", lowerarm="{}LowerArm", hand="{}Hand", thigh="{}UpperLeg", shin="{}LowerLeg", foot="{}Foot"), head="Head", hips="LowerTorso"),
    dict(_sides("l", "r", upperarm="upperarm_{}", lowerarm="lowerarm_{}", hand="hand_{}", thigh="thigh_{}", shin="calf_{}", foot="foot_{}", toe="ball_{}", middle="middle_01_{}"), head="head", neck="neck_01", hips="pelvis"),
    dict(_sides("Left", "Right", upperarm="{}Arm", lowerarm="{}ForeArm", hand="{}Hand", thigh="{}UpLeg", shin="{}Leg", foot="{}Foot", toe="{}ToeBase", middle="{}HandMiddle1"), head="Head", neck="Neck", hips="Hips"),
    dict(_sides("L", "R", upperarm="upper_arm.{}", lowerarm="forearm.{}", hand="hand.{}", thigh="thigh.{}", shin="shin.{}", foot="foot.{}", toe="toe.{}", middle="f_middle.01.{}"), head="spine.006", neck="spine.004", hips="spine")]
NEEDED = [x + s for x in ("upperarm", "lowerarm", "hand", "thigh", "shin", "foot") for s in (".L", ".R")] + ["head"]
# joint, the one before it, the name of the length (as lift_points.py wants them)
CHAIN = [("waist", "hips", "hips"), ("chest", "waist", "waist"), ("neck", "chest", "chest"), ("head", "neck", "neck")]
CHAIN += [(a + s, b if b in ("neck", "hips") else b + s, n) for s in "LR" for a, b, n in (("shoulder", "neck", "shoulder"), ("elbow", "shoulder", "elbow"), ("wrist", "elbow", "wrist"), ("hand", "wrist", "hand"),
                                                                                 ("hip", "hips", "hip"), ("knee", "hip", "knee"), ("ankle", "knee", "ankle"), ("toe", "ankle", "toe"))]


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def orth(v, n):
    """v without its part along the unit vector n, made unit."""
    return unit(v - np.dot(v, n) * np.asarray(n))


def roles_of(arm, given=None):
    """{role: bone name}, or None when the names are not known."""
    bones = [b.name for b in arm.data.bones]
    for m in ([given] if given else KNOWN):
        got = {role: next((b for b in bones if b == n or b.split(":")[-1] == n), None) for role, n in m.items()}
        if all(got.get(r) for r in NEEDED):
            return {r: b for r, b in got.items() if b}


def find_rig(name=None, given=None):
    """The armature to work on and its bones by role."""
    for o in bpy.data.objects:
        if o.type == "ARMATURE" and name in (None, o.name):
            r = roles_of(o, given)
            if r:
                return o, r
    raise SystemExit("No body with known bone names here. Give --rig NAME, and --map bones.json for a rig with names of its own.")


def up_from(arm, bone):
    b, out = arm.data.bones[bone], []
    while b:
        out.append(b.name)
        b = b.parent
    return out


def meshes_of(arm):
    """Every mesh that rides on this armature."""
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and (o.parent == arm or any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))]


def rest_points(o, arm):
    """{bone: its corners at rest, in the armature's space}: which bone carries which part of this mesh."""
    M = np.array(arm.matrix_world.inverted() @ o.matrix_world)
    V = np.array([v.co for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3] if len(o.data.vertices) else np.zeros((0, 3))
    if o.parent == arm and o.parent_type == "BONE":
        P, B = arm.pose.bones[o.parent_bone], arm.data.bones[o.parent_bone]
        K = np.array(B.matrix_local @ P.matrix.inverted())
        return {o.parent_bone: V @ K[:3, :3].T + K[:3, 3]}
    names, out = {g.index: g.name for g in o.vertex_groups}, {}
    for v in o.data.vertices:
        g = max(v.groups, key=lambda g: g.weight, default=None)
        if g:
            out.setdefault(names.get(g.group), []).append(V[v.index])
    return {k: np.array(v) for k, v in out.items() if k in arm.data.bones}


class Body:
    """A rig at rest: where each joint point sits and which bone carries it. Everything in the armature's own space."""

    def __init__(s, arm, roles):
        s.arm, s.roles = arm, roles
        s.rest = {b.name: np.array(b.matrix_local) for b in arm.data.bones}
        s.parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        H = lambda r: s.rest[roles[r]][:3, 3]
        a, b = up_from(arm, roles["thigh.L"]), up_from(arm, roles["thigh.R"])
        s.hips = roles.get("hips") if roles.get("hips") in s.rest else next(x for x in a[1:] if x in b)
        a, b = up_from(arm, roles["upperarm.L"]), up_from(arm, roles["upperarm.R"])
        s.chest = next(x for x in a[1:] if x in b)
        chain = up_from(arm, s.chest)                                  # chest ... down to the hips
        s.spine = chain[:chain.index(s.hips)][::-1] if s.hips in chain else [s.chest]       # from the waist up, the chest last
        parts = {}
        for o in meshes_of(arm):
            for k, v in rest_points(o, arm).items():
                parts.setdefault(k, []).append(v)
        parts = {k: np.concatenate(v) for k, v in parts.items()}
        mid = lambda r: (H(r + ".L") + H(r + ".R")) / 2
        s.up = unit(mid("upperarm") - mid("thigh"))
        s.left = orth(H("thigh.L") - H("thigh.R"), s.up)
        s.fwd = np.cross(s.left, s.up) * 1.0                            # a body that faces -Y has its left at +X
        s.at = {}                                                      # joint: (bone, place at rest)
        put = lambda j, bone, p: s.at.__setitem__(j, (bone, np.asarray(p, float)))
        put("hips", s.hips, s.rest[s.hips][:3, 3])
        put("waist", s.spine[0], s.rest[s.spine[0]][:3, 3])
        neck = s.rest[roles["neck"]][:3, 3] if roles.get("neck") in s.rest else H("head")
        put("neck", s.chest, neck)
        put("chest", s.chest, s.at["waist"][1] * .5 + neck * .5)
        if np.linalg.norm(s.at["waist"][1] - s.at["hips"][1]) < .02 * np.linalg.norm(neck - s.at["hips"][1]):
            s.at["waist"] = (s.spine[0], s.at["hips"][1] * .8 + neck * .2)
        h = parts.get(roles["head"])
        put("head", roles["head"], H("head") + s.up * (.55 * np.ptp(h @ s.up) if h is not None else .12 * np.linalg.norm(neck - s.at["hips"][1])))
        for x in "LR":
            S = "." + x
            put("shoulder" + x, roles["upperarm" + S], H("upperarm" + S)), put("elbow" + x, roles["lowerarm" + S], H("lowerarm" + S)), put("wrist" + x, roles["hand" + S], H("hand" + S))
            fore = H("hand" + S) - H("lowerarm" + S)
            put("hand" + x, roles["hand" + S], H("middle" + S) if roles.get("middle" + S) else H("hand" + S) + fore * .32)
            put("hip" + x, roles["thigh" + S], H("thigh" + S)), put("knee" + x, roles["shin" + S], H("shin" + S)), put("ankle" + x, roles["foot" + S], H("foot" + S))
            f = parts.get(roles["foot" + S])
            if roles.get("toe" + S):
                toe = H("toe" + S)
            elif f is not None:
                along, low = f @ s.fwd, f @ s.up
                toe = H("foot" + S) + s.fwd * (.82 * along.max() + .18 * along.min() - H("foot" + S) @ s.fwd) + s.up * (.8 * low.min() + .2 * low.max() - H("foot" + S) @ s.up)
            else:
                toe = H("foot" + S) + (s.fwd * .30 - s.up * .12) * np.linalg.norm(H("foot" + S) - H("shin" + S))
            put("toe" + x, roles["foot" + S], toe)
        s.floor = min((v @ s.up).min() for v in parts.values()) if parts else min(s.at["toe" + x][1] @ s.up for x in "LR")
        s.height = max((v @ s.up).max() for v in parts.values()) - s.floor if parts else (s.at["head"][1] @ s.up - s.floor) * 1.08
        s.scale = float(np.mean(arm.matrix_world.to_scale()))

    def lengths(s):
        """Each joint's distance to the one before it, in the scene's units."""
        out = {}
        for a, b, n in CHAIN:
            out.setdefault(n, []).append(np.linalg.norm(s.at[a][1] - s.at[b][1]) * s.scale)
        return {k: round(float(np.mean(v)), 4) for k, v in out.items()}

    def now(s):
        """{joint: its place in the world} as the rig stands at this moment."""
        W, out = np.array(s.arm.matrix_world), {}
        for j, (b, p) in s.at.items():
            K = W @ np.array(s.arm.pose.bones[b].matrix) @ np.linalg.inv(s.rest[b])
            out[j] = K[:3, :3] @ p + K[:3, 3]
        return out


def options(argv, flags=()):
    """--name value pairs and plain words after the -- of Blender's command line."""
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    o, w, i = {}, [], 0
    while i < len(argv):
        if argv[i].startswith("--"):
            k = argv[i][2:]
            if k in flags:
                o[k] = True
            else:
                o[k] = argv[i + 1]
                i += 1
        else:
            w.append(argv[i])
        i += 1
    return o, w


def load_map(o):
    return json.load(open(o["map"], encoding="utf-8")) if o.get("map") else None
