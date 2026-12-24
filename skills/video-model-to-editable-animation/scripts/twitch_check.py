"""Does anything snap, flick or wobble? Every body of a saved scene, on its frames and between them.

    blender -b --factory-startup "scene.blend" --python-exit-code 1 -P twitch_check.py -- [options]

    --rig NAME                    only this armature (repeat for more). Without it: every armature that moves
    --held NAME                   an object that moves on its own, such as a held sword or its scabbard (repeat)
    --fine 3                      limits three times as tight: for a slow move, a close-up, or hands right in front of the eyes (there 4 to 6)
    --height H                    what ways are measured against, in the scene's units, when it isn't the height of the body: for first-person arms,
                                  how much of the scene fits into the picture from top to bottom where the arms are
    --from F --to F               only these frames (otherwise the scene's range)
    --skip twist,index,thumb      bones to leave out, by a piece of their name (default: twist bones and fingers)
    --allow "hand_r:120:128"      a stretch somebody has looked at and wants like that (repeat; "*" for every bone)
    --json out.json               the findings as data
    --only-print                  never fail

It ends with exit code 1 when something is found that isn't allowed, so a build that runs it can't pass off a twitch as finished. It changes
nothing in the file. Three things, none of which shows in a still picture:

  snap      for one or two frames a part turns or moves several times as far as in the frames before AND after. A blow speeds up or stops on one
            side of its fastest frame. A snap does neither: it is two poses that were keyed a frame or two apart, or a foot handed from the
            floor to the air in a single frame.
  flick     a part goes somewhere and is back one frame later.
  between   the frames are fine and the curve isn't: it runs through a frame, or through the gap between two, much faster or another way than the
            steps beside it. Nobody sees it frame by frame. Motion blur smears it into a double image, and an engine that plays the clip at
            another frame rate shows it as a shiver. It comes from handles that are too long or too steep, mostly after keys were thinned out or
            fitted to whole frames only.

Ways are parts of the body's height, so the scene's units don't matter; turns are degrees. The limits come from sword fights and martial arts at 60
frames a second whose faults were known: a clean blow stays under them, a twitch that somebody noticed stood at 2 to 5 times as much. At another
frame rate they follow by themselves. numpy is all it needs, and Blender brings that.
"""
import json
import sys

import numpy as np

SNAP = {1: (6.0, .025), 2: (15.0, .05)}             # one or two frames in a row: degrees a frame, parts of the height a frame
TIMES = 3.0                                         # and how many times the frames beside it
FLICK = (14.0, .05)                                 # degrees, parts of the height
BETWEEN = (10.0, .045)                              # a frame, the same units (twice that for a quarter of a gap); and at least this part of the
SHARE = .15                                         # step beside it
SKIP = "twist,index,middle,ring,pinky,thumb,metacarpal"


def size(v):
    return np.linalg.norm(v, axis=-1)


def turn(A, B):
    """The way from A to B as a vector in A's own axes, as long as its angle in degrees; A, B (..., 3, 3)."""
    R = np.einsum("...ji,...jk->...ik", A, B)
    v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)
    angle = np.degrees(np.arctan2(size(v), np.trace(R, axis1=-2, axis2=-1) - 1))
    return angle[..., None] * v / np.maximum(size(v), 1e-9)[..., None]


def snaps(step, unit, fine=1.0):
    """step (frames - 1, parts): [(first step, how many steps, part, size, limit)]: one or two steps that stand out from both sides."""
    out, n = [], len(step)
    for m, low in SNAP.items():
        for t in range(1, n - m):
            here = step[t:t + m].min(0)
            beside = np.maximum(step[max(0, t - 2):t].max(0), step[t + m:t + m + 2].max(0))
            for i in np.flatnonzero((here > low[unit] / fine) & (here > TIMES * beside)):
                out.append((t, m, int(i), float(step[t:t + m, i].max()), low[unit] / fine))
    return out


def flicks(s):
    """s (frames - 1, parts, 3), every step as a vector: how far a part is out for one frame only. 0 for anything that stops, starts or runs on."""
    out = np.zeros((len(s) + 1, s.shape[1]))
    if len(s) < 4:
        return out
    a, b, c, d = s[:-3], s[1:-2], s[2:-1], s[3:]
    sharp = size(-a + 3 * b - 3 * c + d) / 6                                        # an arc gives nothing here, a single frame its whole way
    way = b + c
    k = np.clip((b * way).sum(-1) / np.maximum((way * way).sum(-1), 1e-18), 0, 1)[..., None]
    out[2:-2] = np.minimum(sharp, size(b - k * way))                                # how far off the way from the frame before to the one after
    return out


def aside(v, a, b):
    """How far v lies off the straight line from a to b: 0 for every speed between the two, so a blow that stops dead gives nothing."""
    d = b - a
    k = np.clip(((v - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0, 1)[..., None]
    return size(v - a - k * d)


def between(s, through, gaps):
    """s (frames - 1, parts, 3): the steps. through (frames - 2, ...): how fast every inner frame is passed. gaps: [(frames - 1, ...), ...], the
    pieces of the way from each frame to the next. All as far as a whole frame would take them. Returns how far off, for every frame: at the frame
    or in the gap after it. A piece counts half when it is a quarter of the gap (it is four times as sensitive)."""
    out = np.zeros((len(s) + 1, s.shape[1]))
    if len(s) < 4:
        return out
    a, b = s[:-1], s[1:]
    at = aside(through, a, b)
    out[1:-1] = np.where(at > SHARE * np.maximum(size(a), size(b)), at, 0)
    beside = np.maximum(np.maximum(size(s[:-2]), size(s[1:-1])), size(s[2:]))
    for gap, much in zip(gaps, (1, .5, .5)):
        mid = much * np.minimum(aside(gap[1:-1], s[:-2], s[1:-1]), aside(gap[1:-1], s[1:-1], s[2:]))
        out[1:-2] = np.maximum(out[1:-2], np.where(mid > SHARE * beside, mid, 0))
    return out


def allowed(allow, part, a, b):
    return any((n == "*" or n.lower() == part.lower()) and lo <= a and b <= hi for n, lo, hi in allow)


def findings(names, M, P, first=0, height=1.0, allow=(), fine=1.0):
    """names: the parts; M (frames, 3, parts, 3, 3) and P (frames, 3, parts, 3): how they stand on every frame, a quarter and three quarters after it.
    Returns [dict(kind, frames=[from, to], part, size, unit)], the worst first, one for each part and place."""
    raw = []
    ways = (("degrees", lambda i, j: turn(M[i], M[j])), ("height", lambda i, j: (P[j] - P[i]) / height))
    every, inner = slice(None, -1), slice(1, -1)
    for u, (unit, go) in enumerate(ways):
        s = go((every, 0), (slice(1, None), 0))
        through = 2 * go((slice(None, -2), 2), (inner, 1))
        gaps = 2 * go((every, 1), (every, 2)), 4 * go((every, 0), (every, 1)), 4 * go((every, 2), (slice(1, None), 0))
        for t, m, i, v, low in snaps(size(s), u, fine):
            raw.append(("snap", first + t, first + t + m, names[i], v, unit, v / low))
        f = flicks(s)
        for t, i in zip(*np.nonzero(f > FLICK[u] / fine)):
            raw.append(("flick", first + int(t), first + int(t), names[i], float(f[t, i]), unit, f[t, i] / FLICK[u]))
        g = between(s, through, gaps)
        for t, i in zip(*np.nonzero(g > BETWEEN[u] / fine)):
            raw.append(("between", first + int(t), first + int(t) + 1, names[i], float(g[t, i]), unit, g[t, i] / BETWEEN[u]))
    out = []
    for kind, a, b, part, v, unit, worth in sorted(raw, key=lambda r: r[1]):
        if allowed(allow, part, a, b):
            continue
        q = next((q for q in out if q["kind"] == kind and q["part"] == part and a <= q["frames"][1] + 2), None)
        if q is None:
            out.append(dict(kind=kind, frames=[a, b], part=part, size=round(v, 4), unit=unit, worth=float(worth)))
        else:
            q["frames"][1] = max(q["frames"][1], b)
            if worth > q["worth"]:
                q.update(size=round(v, 4), unit=unit, worth=float(worth))
    return sorted(out, key=lambda q: -q["worth"])


def tell(name, frames, found, most=12):
    if not found:
        return f"TWITCH {name} ({frames} frames): nothing snaps, flicks or wobbles between the frames"
    lines = [f"TWITCH {name} ({frames} frames): {len(found)} to look at"]
    for q in found[:most]:
        a, b = q["frames"]
        much = f"{q['size']:.0f} degrees" if q["unit"] == "degrees" else f"{100 * q['size']:.1f}% of the body's height"
        lines.append(f"  {q['kind']:8}{a if a == b else f'{a}-{b}':>9}  {q['part']}: {much}")
    if len(found) > most:
        lines.append(f"  and {len(found) - most} more")
    return "\n".join(lines)


def read_blender(obs, frames, skip=(), held=()):
    """How the bones of the armatures and the held objects stand on the frames, a quarter and three quarters after them.
    {armature: (names, M, P, height)}"""
    import bpy
    scene = bpy.context.scene
    held = [bpy.data.objects[n] for n in held]
    bones = {o.name: [b.name for b in o.data.bones if not any(s and s in b.name.lower() for s in skip)] for o in obs}
    got = {o.name: [] for o in obs}
    for f in frames:
        for part in (0, .25, .75):
            scene.frame_set(int(f), subframe=part)
            see = bpy.context.evaluated_depsgraph_get()
            more = [np.array(o.evaluated_get(see).matrix_world) for o in held]
            for o in obs:
                e = o.evaluated_get(see)
                w = np.array(e.matrix_world)
                got[o.name].append([w @ np.array(e.pose.bones[n].matrix) for n in bones[o.name]] + more)
    out = {}
    for o in obs:
        W = np.array(got[o.name], float).reshape(len(frames), 3, -1, 4, 4)
        rest = np.array([list(o.matrix_world @ p) for b in o.data.bones for p in (b.head_local, b.tail_local)])
        box = rest.max(0) - rest.min(0)
        R = W[..., :3, :3] / np.maximum(np.linalg.norm(W[..., :3, :3], axis=-2, keepdims=True), 1e-12)
        out[o.name] = bones[o.name] + [h.name for h in held], R, W[..., :3, 3], float(box[2] if box[2] > .3 * box.max() else box.max())
    return out


def main():
    import bpy
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def many(k):
        return [a[i + 1] for i, x in enumerate(a) if x == k]

    def one(k, d=None):
        return (many(k) or [d])[-1]

    scene = bpy.context.scene
    lo, hi = int(one("--from", scene.frame_start)), int(one("--to", scene.frame_end))
    if hi - lo < 5:
        raise SystemExit("needs at least six frames")
    skip = [s.strip().lower() for s in one("--skip", SKIP).split(",")]
    allow = [(n, int(x), int(y)) for n, x, y in (s.rsplit(":", 2) for s in many("--allow"))]
    fine = float(one("--fine", 1)) * scene.render.fps / scene.render.fps_base / 60        # at 30 frames a second every step is twice as long
    moves = lambda d: d and (d.action or any(t.strips for t in d.nla_tracks))
    rigs = many("--rig") or [o.name for o in scene.objects if o.type == "ARMATURE" and moves(o.animation_data)]
    if gone := [n for n in rigs + many("--held") if n not in bpy.data.objects]:
        raise SystemExit(f"not in this file: {', '.join(gone)}")
    if not rigs:
        raise SystemExit("no armature that moves in this file")
    for o in scene.objects:                                # only the bones matter: meshes would be worked out for nothing
        if o.type not in ("ARMATURE", "EMPTY") and o.name not in many("--held"):
            o.hide_viewport = True
    out, bad = {}, 0
    for n, (names, M, P, height) in read_blender([bpy.data.objects[n] for n in rigs], range(lo, hi + 1), skip, many("--held")).items():
        found = findings(names, M, P, lo, float(one("--height", height)), allow, fine)
        out[n] = [{k: v for k, v in q.items() if k != "worth"} for q in found]
        bad += len(found)
        print(tell(n, hi - lo + 1, found), flush=True)
    if one("--json"):
        with open(one("--json"), "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    if bad and "--only-print" not in a:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
