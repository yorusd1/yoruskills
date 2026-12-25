"""The drawn key poses onto a real rig: turns hips, chest, head, arms, legs and feet until the body stands as the points say, puts every standing foot on one
spot, and keys the poses at their frames. The keys hold still until the next one: this is the slide show the real animation is made from.

    blender -b body.blend -P pose_from_points.py -- sheet.joints.json out.blend [options]

    --plan sheet.plan.json     what you decide for each pose. Not there yet: it is written with a first guess. Correct it and run again
    --points sheet.points.json --weapon OBJECT     turn the hand that holds it until the blade or barrel lies as drawn (its pink points)
    --marks "0,0,-.2; 0,0,.05; 0,0,.9"             near end, guard, far end in the weapon's own space. Without it: the two ends of its longest side
    --rig NAME   --map bones.json   --every 20     the armature, its bone names, frames between two poses in the first guess

sheet.joints.json comes from lift_points.py: make figure.json from the same rig (first_pictures.py), or the limbs don't fit.

The plan, by cell number:
  "frame": 36                      where the pose goes
  "stand": {"L": [x, y, turn]}     feet on the floor: the spot of the ball of the foot, and where the toes point (degrees; 0 = -Y, + = to the body's left).
                                   Give a foot the same numbers for as long as it stands, and it can't slide. No entry: that foot is in the air as drawn
  "heel": {"L": 30}                heel up, degrees
  "hips": [x, y, z]                only for a pose with no foot down
  "look": [x, y]                   the way the face looks along the floor; left out: at the opponent, towards -Y
  "blade": "near" or "far"         does the far end of the weapon come towards the camera or away from it
  "skip": true                     leave this cell out

After it: look at the sheet of frames beside the drawing (first_pictures.py --frames), then human_limits.py. A pose no person can do is repaired
now, before anything is keyed between. Hands, wrists and depth are a start and not the end: one picture doesn't show them."""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body_points import Body, find_rig, load_map, options, orth, unit

Z = np.array([0, 0, 1.0])


def frame(a, b):
    """Axes from a main direction and a second one that is only roughly across it."""
    a = unit(a)
    b = orth(b, a)
    return np.stack([a, b, np.cross(a, b)], 1)


def turn(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))


def least(a, b):
    """The smallest turn that takes a to b."""
    return np.array(Vector(unit(a)).rotation_difference(Vector(unit(b))).to_matrix())


def part(R, w):
    """A share w of a turn."""
    q = Matrix(R.tolist()).to_quaternion()
    q = q if q.w >= 0 else -q
    return np.array(Matrix.Identity(3).to_quaternion().slerp(q, w).to_matrix())


def foot_way(J, x, right):
    """Where a foot points (0 = -Y): the picture shows how much of it goes left or right, and the knee says which of the two depths is meant."""
    ankle, toe, knee, hip = (J.get(j + x) for j in ("ankle", "toe", "knee", "hip"))
    look = np.array([0, -1.0])
    if "hipL" in J and "hipR" in J:
        s = (J["hipL"] - J["hipR"])[:2]
        look = np.array([s[1], -s[0]]) / max(np.linalg.norm(s), 1e-9)
    if hip is not None and knee is not None and ankle is not None:
        n = unit(ankle - hip)
        pole = (knee - hip) - ((knee - hip) @ n) * n
        look = look + 2.2 * (pole / np.linalg.norm(knee - hip))[:2]
        look = look / max(np.linalg.norm(look), 1e-9)
    if ankle is not None:
        t, r = toe - ankle, right[:2] / np.linalg.norm(right[:2])
        flat = math.sqrt(max(t @ t - t[2] ** 2, 0)) / max(np.linalg.norm(t), 1e-9)          # a foot on its toes shows little of where it points
        p = float(np.clip(t[:2] @ r / max(flat * np.linalg.norm(t), 1e-9), -1, 1))
        q, w = np.array([-r[1], r[0]]) * math.sqrt(1 - p * p), .5 * max(0, min(1, (flat - .45) / .4))
        look = max((r * p + q, r * p - q), key=lambda v: v @ look) * w + look * (1 - w)
    return round(math.degrees(math.atan2(look[0], -look[1])))


def guess_plan(cells, B, every, right, k_len):
    """First guess: the frames evenly, a foot stands when it is the lowest or as low as that, and stays on its spot as long as it stands."""
    plan, was, before, hips = {}, {}, {}, np.zeros(2)
    for n, k in enumerate(sorted(cells, key=int)):
        J = {j: np.array(p) * k_len for j, p in cells[k]["joints"].items()}
        low = {x: J["toe" + x][2] for x in "LR" if "toe" + x in J}
        down = [x for x in low if low[x] < min(low.values()) + .07 * B.height * B.scale]
        spots, both = {}, [x for x in down if x in was]
        if len(both) == 2:                                             # two feet that change their distance can't both have stood still
            gap = np.linalg.norm((J["toeL"] - J["toeR"])[:2] - (np.array(was["L"][:2]) - was["R"][:2]))
            if gap > .06 * B.height * B.scale:
                x = max("LR", key=lambda x: np.linalg.norm(J["toe" + x] - before["toe" + x]))
                both = [q for q in both if q != x]
                was = {q: v for q, v in was.items() if q != x}
                print(f"PLAN pose {k}: the feet are {gap / (B.height * B.scale) * 100:.0f}% of the body's height farther apart or closer than before, so one of them stepped. Guessed: {x}. Look and correct", flush=True)
        if both:                                                       # the body goes where the foot that keeps standing holds it
            hips = np.mean([np.array(was[x][:2]) - J["toe" + x][:2] for x in both], 0)
        for x in down:
            spots[x] = was.get(x) or [round(float(q), 3) for q in hips + J["toe" + x][:2]] + [foot_way(J, x, right)]
        plan[k] = dict(frame=n * every, stand=spots)
        for x in down:
            t = J["toe" + x] - J.get("ankle" + x, J["toe" + x])
            up = math.degrees(math.asin(max(-1, min(1, -t[2] / max(np.linalg.norm(t), 1e-9))))) - B.sole[x]
            if up > 22:
                plan[k].setdefault("heel", {})[x] = int(min(85, round(up)))
        was, before = spots, J
    return plan


def main():
    o, w = options(sys.argv)
    arm, roles = find_rig(o.get("rig"), load_map(o))
    B = Body(arm, roles)
    sheet = json.load(open(w[0], encoding="utf-8"))
    cells = sheet["cells"]
    W = np.array(arm.matrix_world)
    G = W[:3, :3] / B.scale                                            # the armature's axes in the world
    yaw = math.degrees(math.atan2((G @ B.fwd)[0], -(G @ B.fwd)[1]))    # the points stand in a world where the body faces -Y
    IN = G.T @ turn(Z, yaw)                                            # from that world to the armature's space
    at = lambda j: B.at[j][1]
    for x in "LR":                                                     # how steep the line from ankle to toe is with the sole flat
        B.sole = {**getattr(B, "sole", {}), x: math.degrees(math.asin(max(-1, min(1, float(unit(at("ankle" + x) - at("toe" + x)) @ B.up)))))}
    V = sheet["view"]
    a, e = math.radians(V.get("az", -90)), math.radians(V.get("el", 0))
    to = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    right = np.array([math.cos(a), math.sin(a), 0.0])
    upv = np.cross(to, right)
    legs = [sum(np.linalg.norm(np.subtract(c["joints"][a + x], c["joints"][b + x])) for a, b in (("knee", "hip"), ("ankle", "knee"))) for c in cells.values() for x in "LR" if all(j + x in c["joints"] for j in ("hip", "knee", "ankle"))]
    mine = np.mean([np.linalg.norm(at("knee" + x) - at("hip" + x)) + np.linalg.norm(at("ankle" + x) - at("knee" + x)) for x in "LR"]) * B.scale
    k_len = float(mine / np.median(legs))                              # another body than the drawn one: its limbs point the same way, its steps are as many legs long
    if abs(k_len - 1) > .03:
        print(f"SIZE the drawn body's legs are {1 / k_len:.2f} of this one's: directions are kept, distances scaled", flush=True)
    file = o.get("plan") or w[0].replace(".joints.json", "") + ".plan.json"
    if os.path.exists(file):
        plan = json.load(open(file, encoding="utf-8"))
    else:
        plan = guess_plan(cells, B, int(o.get("every", 20)), right, k_len)
        json.dump(plan, open(file, "w", encoding="utf-8"), indent=1)
        print("PLAN written with a first guess:", file, flush=True)
    if o.get("weapon") and o["weapon"] not in bpy.data.objects:
        raise SystemExit("There is no object called %s in this file. Hang the weapon from a hand first: hold_weapon.py does it." % o["weapon"])
    gun, blade, marks, held = bpy.data.objects.get(o.get("weapon", "")), {}, None, None
    if gun:
        px = json.load(open(o["points"], encoding="utf-8"))["cells"] if o.get("points") else []
        blade = {str(i + 1): c["points"].get("weapon") for i, c in enumerate(px)}
        blade = {i: [v[q] for q in ("pommel", "guard", "tip") if v.get(q)] if isinstance(v, dict) else v for i, v in blade.items()}
        P = gun
        while P and not (P.parent == arm and P.parent_type == "BONE"):
            P = P.parent
        if not P:
            raise SystemExit("The weapon has to hang from a hand bone first: hold_weapon.py does it.")
        held = "L" if P.parent_bone in [b.name for b in [arm.data.bones[roles["hand.L"]], *arm.data.bones[roles["hand.L"]].children_recursive]] else "R"
        rel = np.linalg.inv(np.array(arm.pose.bones[P.parent_bone].matrix)) @ np.linalg.inv(W) @ np.array(gun.matrix_world)
        M = B.rest[P.parent_bone] @ rel                                # the weapon where it sits with the hand at rest
        if o.get("marks"):
            q = [np.array([float(v) for v in p.split(",")]) for p in o["marks"].split(";")]
        else:
            c = np.array([(gun.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for x in [gun, *gun.children_recursive] if x.type == "MESH" for b in x.bound_box])
            k = int(np.ptp(c, 0).argmax())
            a, b = c.mean(0), c.mean(0)
            a[k], b[k] = c[:, k].min(), c[:, k].max()
            q = [a, b]
        marks = [M[:3, :3] @ p + M[:3, 3] for p in q]
        if len(marks) == 2 and np.linalg.norm(marks[0] - at("wrist" + held)) > np.linalg.norm(marks[1] - at("wrist" + held)):
            marks = marks[::-1]
    order = []                                                         # every bone after its parent
    stack = [b for b in arm.data.bones if not b.parent]
    while stack:
        b = stack.pop(0)
        order.append(b.name)
        stack += list(b.children)
    if arm.animation_data:
        arm.animation_data.action = None
    arm.animation_data_create()
    act = bpy.data.actions.new(arm.name + " key poses")
    arm.animation_data.action = act
    frames = []
    for k in sorted(cells, key=int):
        c = plan.get(k, {"skip": True})
        if c.get("skip"):
            continue
        J = {j: IN @ (np.array(p) * k_len / B.scale) for j, p in cells[k]["joints"].items()}
        d = lambda i, j, other: J[i] - J[j] if i in J and j in J else other
        gone = [j for j in B.at if j not in J and j[:4] not in ("hips", "hand", "ches", "wais")]
        if gone:
            print(f"MISSING pose {k}: no {', '.join(gone)}. What hangs on them stays as it is at rest: set the point in the sheet's .fix.json and read it again", flush=True)
        R = {}                                                         # bone: its turn away from rest, in the armature's space
        rest_trunk = frame(at("neck") - at("hips"), B.left)
        hips = frame(d("chest", "hips", d("neck", "hips", B.up)), d("hipL", "hipR", B.left)) @ rest_trunk.T
        chest = frame(d("neck", "chest", d("neck", "hips", B.up)), d("shoulderL", "shoulderR", d("hipL", "hipR", B.left))) @ frame(at("neck") - at("chest"), B.left).T
        R[B.hips] = hips
        for i, b in enumerate(B.spine):
            R[b] = part(chest @ hips.T, (i + 1) / len(B.spine)) @ hips
        look = IN @ np.array([*c.get("look", [0, -1]), 0.0])
        seen = chest @ B.fwd
        side = math.degrees(math.atan2(np.cross(orth(seen, B.up), orth(look, B.up)) @ B.up, orth(seen, B.up) @ orth(look, B.up)))
        side = max(-65.0, min(65.0, side))
        up = unit(unit(d("head", "neck", B.up)) + .6 * (chest @ B.up))
        R[roles["head"]] = frame(up, turn(B.up, side) @ (chest @ B.left)) @ frame(B.up, B.left).T
        if roles.get("neck"):
            R[roles["neck"]] = part(R[roles["head"]] @ chest.T, .5) @ chest

        def limb(x, upper, lower, end, mid, last, base, fold0, bend_way):
            """Two parts that fold on a hinge: aim both, and turn them about their own line so that the hinge lies as it bends."""
            u0, f0 = at(mid + x) - at(upper + x), at(last + x) - at(mid + x)
            u1, f1 = d(mid + x, upper + x, base @ u0), d(last + x, mid + x, base @ f0)
            return aim(u0, f0, u1, f1, base, fold0, bend_way)

        def aim(u0, f0, u1, f1, base, fold0, bend_way):
            h0 = np.cross(unit(u0), orth(fold0, unit(u0)))
            carried = least(base @ u0, u1) @ base @ h0                 # where the hinge goes when nothing twists
            h1 = np.cross(unit(u1), unit(f1))
            s = np.linalg.norm(h1)
            if s > .12:
                h1 = h1 / s * bend_way
                t = min(1, (s - .12) / .35)
                h1 = unit(t * h1 + (1 - t) * unit(carried)) if h1 @ carried > -.2 or t > .6 else unit(carried)
            else:
                h1 = unit(carried)
            return frame(u1, h1) @ frame(u0, h0).T, frame(f1, h1) @ frame(f0, h0).T
        for x in "LR":
            S = "." + x
            ua, fa = limb(x, "shoulder", None, None, "elbow", "wrist", chest, B.fwd, 1.0)
            R[roles["upperarm" + S]], R[roles["lowerarm" + S]] = ua, fa
            h0 = at("hand" + x) - at("wrist" + x)
            R[roles["hand" + S]] = part(least(fa @ h0, d("hand" + x, "wrist" + x, fa @ h0)), .7) @ fa
            if gun and x == held and blade.get(k) and len(blade[k]) > 1:
                P = np.array(blade[k][-2:], float)
                v = (P[1] - P[0]) * [1, -1] / (sheet["pixels_a_unit"] * cells[k]["size"]) * k_len / B.scale
                L = np.linalg.norm(marks[-1] - marks[-2])
                deep = math.sqrt(max(L * L - v @ v, 0)) * (1 if c.get("blade") == "near" else -1 if c.get("blade") == "far" else 0)
                want = IN @ (right * v[0] + upv * v[1] + to * deep)
                have = R[roles["hand" + S]] @ (marks[-1] - marks[-2])
                T = least(have, want)
                q = Matrix(T.tolist()).to_quaternion()                 # what turns about the forearm's own line belongs into the forearm
                ax = unit(fa @ (at("wrist" + x) - at("elbow" + x)))
                roll = 2 * math.degrees(math.atan2(np.array(q.axis) @ ax * math.sin(q.angle / 2), math.cos(q.angle / 2)))
                roll = (roll + 180) % 360 - 180
                R[roles["lowerarm" + S]] = turn(ax, max(-80, min(80, .8 * roll))) @ fa
                R[roles["hand" + S]] = T @ R[roles["hand" + S]]
        # where the hips are: held by the feet that stand
        A = {x: hips @ (at("hip" + x) - at("hips")) for x in "LR"}     # hip joints seen from the hips
        spots, feet = {}, {}
        for x, s in c.get("stand", {}).items():
            tw = turn(B.up, s[2])
            heel = float(c.get("heel", {}).get(x, 0))
            way = tw @ B.fwd
            shin = d("ankle" + x, "knee" + x, -B.up)                   # a shin that leans forward farther than an ankle bends lifts the heel
            lean = math.degrees(math.atan2(-(shin @ way), -(shin @ B.up)))
            if x not in c.get("heel", {}):
                heel = max(heel, min(85.0, lean - 30))
            F = tw @ turn(B.left, heel)                                # toes stay, the heel comes up
            ball = IN @ (np.array([s[0], s[1], 0.0]) / B.scale) + B.up * (at("toe" + x) @ B.up)
            feet[x], spots[x] = F, ball - F @ (at("toe" + x) - at("ankle" + x))
        if spots:
            want = {x: spots[x] - A[x] - (d("kneeL".replace("L", x), "hip" + x, -B.up) + d("ankle" + x, "knee" + x, -B.up)) for x in spots}
            H = np.mean(list(want.values()), 0)
            for _ in range(40):                                        # no leg longer than it is
                worst = 0
                for x in spots:
                    reach = np.linalg.norm(at("knee" + x) - at("hip" + x)) + np.linalg.norm(at("ankle" + x) - at("knee" + x))
                    v = spots[x] - H - A[x]
                    over = np.linalg.norm(v) - .985 * reach
                    if over > 0:
                        H = H + unit(v) * over * .7 - B.up * over * .1
                        worst = max(worst, over)
                if worst < 1e-4:
                    break
        else:
            p = c.get("hips")
            H = IN @ (np.array(p) / B.scale) if p else at("hips") * 1.0
            low = min((H + J[j]) @ B.up for j in ("toeL", "toeR", "ankleL", "ankleR") if j in J)
            if not p:
                H = H + B.up * (B.floor + .06 * B.height - low)
        for x in "LR":
            S = "." + x
            u0, f0 = at("knee" + x) - at("hip" + x), at("ankle" + x) - at("knee" + x)
            u1, f1 = d("knee" + x, "hip" + x, hips @ u0), d("ankle" + x, "knee" + x, hips @ f0)
            if x in spots:
                v, l1, l2 = spots[x] - H - A[x], np.linalg.norm(u0), np.linalg.norm(f0)
                D = np.clip(np.linalg.norm(v), abs(l1 - l2) * 1.02, (l1 + l2) * .9995)
                n = unit(v)
                pole = u1 - (u1 @ n) * n
                front = feet[x] @ B.fwd
                pole = unit(pole) if np.linalg.norm(pole) > .12 * l1 else orth(front, n)
                pole = orth(pole + .35 * orth(front, n), n)            # a knee looks about where its foot looks
                ca = np.clip((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1)
                u1 = (n * ca + pole * math.sqrt(1 - ca * ca)) * l1
                f1 = n * D - u1
            t, s = aim(u0, f0, u1, f1, hips, -B.fwd, 1.0)
            R[roles["thigh" + S]], R[roles["shin" + S]] = t, s
            h0 = at("toe" + x) - at("ankle" + x)
            R[roles["foot" + S]] = feet[x] if x in feet else least(s @ h0, d("toe" + x, "ankle" + x, s @ h0)) @ s
        # onto the bones, parents first
        pose = {}
        for b in order:
            pb, r, p = arm.pose.bones[b], B.rest[b], B.parent[b]
            carried = pose[p] @ np.linalg.inv(B.rest[p]) @ r if p else r.copy()
            m = carried.copy()
            if b in R:
                m[:3, :3] = R[b] @ r[:3, :3]
            if b == B.hips:
                m[:3, 3] = H
            pose[b] = m
            basis = Matrix((np.linalg.inv(carried) @ m).tolist())
            if b in R:
                mode = pb.rotation_mode
                if mode == "QUATERNION":
                    q = basis.to_quaternion()
                    pb.rotation_quaternion = q if q.dot(pb.rotation_quaternion) >= 0 else -q
                    ch = "rotation_quaternion"
                elif mode == "AXIS_ANGLE":
                    pb.rotation_mode = "QUATERNION"
                    pb.rotation_quaternion, ch = basis.to_quaternion(), "rotation_quaternion"
                else:
                    pb.rotation_euler, ch = basis.to_euler(mode, pb.rotation_euler), "rotation_euler"
                pb.keyframe_insert(ch, frame=c["frame"])
                if b == B.hips:
                    pb.location = basis.to_translation()
                    pb.keyframe_insert("location", frame=c["frame"])
        frames.append((k, c["frame"], J, H))
    from bpy_extras import anim_utils
    try:
        curves = anim_utils.action_get_channelbag_for_slot(act, arm.animation_data.action_slot).fcurves
    except AttributeError:
        curves = act.fcurves
    for f in curves:
        for p in f.keyframe_points:
            p.interpolation = "CONSTANT"
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = min(f for _, f, *_ in frames), max(f for _, f, *_ in frames) + 20
    for k, f, J, H in frames:                                          # how far the rig is from the drawing, and from the floor
        sc.frame_set(f)
        now, off = {j: np.array(arm.matrix_world.inverted() @ Vector(p)) for j, p in B.now().items()}, {}
        for name, a, b in [("trunk", "neck", "hips")] + [(n + x, a + x, b + x) for x in "LR" for n, a, b in (("upper arm ", "elbow", "shoulder"), ("lower arm ", "wrist", "elbow"), ("thigh ", "knee", "hip"), ("shin ", "ankle", "knee"))]:
            if a in J and b in J:
                off[name] = math.degrees(math.acos(max(-1, min(1, float(unit(now[a] - now[b]) @ unit(J[a] - J[b]))))))
        bad = sorted(off, key=off.get)[::-1][:3]
        print(f"POSE {k} at {f}: its limbs point {np.mean(list(off.values())):.0f} degrees away from the drawing on average; most: " + ", ".join(f"{j} {off[j]:.0f}" for j in bad), flush=True)
    sc.frame_set(sc.frame_start)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(w[1]))
    print("SAVED", w[1], len(frames), "poses; now look at them beside the drawing, then human_limits.py", flush=True)


main()
