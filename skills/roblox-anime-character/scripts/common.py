"""What the scripts of this skill share: the two Roblox rigs, the drawn stand and the poses, and a small picture maker.

Numbers only (numpy and Python's own library), no Blender in here. Axes are Blender's: x to the character's left, y to its back, z up;
it faces -y. One unit is one stud. The origin is the middle of the root part, the soles are at z -3.

The picture maker draws triangles on the processor. It needs no graphics card and no display, so it gives the same picture on a laptop,
in a terminal and on a server, and its pixels lie exactly where layout.json says.
"""
import json
import os
import struct
import sys
import zlib

import numpy as np

A = np.asarray
VIEWS = {"front": 0, "left": 90, "back": 180, "right": 270}                    # which way round the camera stands; left is the character's left


# ---------------------------------------------------------------- the rigs: part, what it hangs on, joint, the joint's place, middle, size

def _both(rows):
    """Rows are written for the left side; the right side is their mirror image."""
    out = []
    for name, up, joint, at, mid, size in rows:
        out.append((name, up, joint, at, mid, size))
        if name.startswith("Left"):
            r = lambda s: s and s.replace("Left", "Right")
            out.append((r(name), r(up), r(joint), (-at[0], *at[1:]), (-mid[0], *mid[1:]), size))
    return out


RIGS = {
    "R15": _both([
        ("LowerTorso", None, "Root", (0, 0, -1.0), (0, 0, -0.80), (1.991, 1.004, 0.401)),
        ("UpperTorso", "LowerTorso", "Waist", (0, 0, -0.60), (0, 0, 0.20), (1.943, 1.004, 1.698)),
        ("Head", "UpperTorso", "Neck", (0, 0, 1.049), (0, 0, 1.586), (1.159, 1.161, 1.182)),
        ("LeftUpperArm", "UpperTorso", "LeftShoulder", (1.0, 0, 0.79), (1.5, 0, 0.369), (1.001, 1.002, 1.242)),
        ("LeftLowerArm", "LeftUpperArm", "LeftElbow", (1.5, 0, 0.014), (1.5, 0, -0.224), (1.001, 1.002, 1.118)),
        ("LeftHand", "LeftLowerArm", "LeftWrist", (1.5, 0, -0.756), (1.5, 0, -0.85), (0.984, 1.028, 0.316)),
        ("LeftUpperLeg", "LowerTorso", "LeftHip", (0.5, 0, -1.0), (0.5, 0, -1.421), (0.993, 0.973, 1.363)),
        ("LeftLowerLeg", "LeftUpperLeg", "LeftKnee", (0.5, 0, -1.87), (0.5, 0, -2.201), (0.993, 0.973, 1.301)),
        ("LeftFoot", "LeftLowerLeg", "LeftAnkle", (0.5, 0, -2.797), (0.5, 0, -2.85), (1.009, 1.001, 0.312))]),
    "R6": _both([
        ("Torso", None, "RootJoint", (0, 0, 0), (0, 0, 0), (2, 1, 2)),
        ("Head", "Torso", "Neck", (0, 0, 1.0), (0, 0, 1.586), (1.159, 1.161, 1.182)),
        ("Left Arm", "Torso", "Left Shoulder", (1.0, 0, 0.5), (1.5, 0, 0), (1, 1, 2)),
        ("Left Leg", "Torso", "Left Hip", (1.0, 0, -1.0), (0.5, 0, -2), (1, 1, 2))]),
}
STAND = {"arm": 9, "leg": 3.5}                                                  # how a character is drawn: arms this many degrees out, legs too


def rig(name):
    """The rig as layout.json writes it: (parts, joints)."""
    if name not in RIGS:
        fail(f"no rig called {name}: use R15 or R6")
    parts = {n: {"joint": j, "parent": up, "centre": list(mid), "size": list(size)} for n, up, j, at, mid, size in RIGS[name]}
    return parts, {j: list(at) for _, _, j, at, _, _ in RIGS[name]}


def rig_of(names):
    """R6 or R15, told by the names of the parts."""
    return "R6" if any(n in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg") for n in names) else "R15"


# ---------------------------------------------------------------- poses

def turn(swing=0, twist=0, side=0):
    """A part's turn in degrees. swing: a hanging limb goes forward; twist: about the upright line, to its left; side: a hanging limb goes to its right."""
    a, b, c = np.radians([-swing, twist, side])
    X = A([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Z = A([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    Y = A([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]])
    return Z @ X @ Y


def posed(parts, joints, angles):
    """Every part's place in a pose, as one 4x4 matrix a part: a point p of the resting body goes to M @ p. angles: {part: (swing, twist, side)}."""
    up = {n: u for t in RIGS.values() for n, u, *_ in t}
    out = {}

    def place(n):
        if n not in out:
            M = np.eye(4)
            M[:3, :3] = turn(*angles.get(n, (0, 0, 0)))
            at = A(joints[parts[n]["joint"]], float)
            M[:3, 3] = at - M[:3, :3] @ at
            above = parts[n].get("parent", up.get(n))
            out[n] = place(above) @ M if above in parts else M
        return out[n]
    for n in parts:
        place(n)
    return out


def stand(parts, joints, stand=None):
    """The stand a character is drawn in: arms and legs a little out, soles level. One 4x4 matrix a part."""
    s = {**STAND, **(stand or {})}
    arm, leg = s["arm"], s["leg"]
    return posed(parts, joints, {"RightUpperArm": (0, 0, arm), "LeftUpperArm": (0, 0, -arm), "RightUpperLeg": (0, 0, leg), "LeftUpperLeg": (0, 0, -leg), "RightFoot": (0, 0, -leg), "LeftFoot": (0, 0, leg),
                                 "Right Arm": (0, 0, arm), "Left Arm": (0, 0, -arm), "Right Leg": (0, 0, leg), "Left Leg": (0, 0, -leg)})


# every one of them a pose a person could hold: no joint turned further than it goes
POSES = {
    "run": {"LowerTorso": (-8, 12, 0), "UpperTorso": (-8, -26, 0), "Head": (6, 14, 0), "RightUpperArm": (52, 0, 8), "RightLowerArm": (88, 0, 0), "LeftUpperArm": (-50, 0, -10), "LeftLowerArm": (80, 0, 0),
            "RightUpperLeg": (-32, 0, 0), "RightLowerLeg": (-62, 0, 0), "RightFoot": (-20, 0, 0), "LeftUpperLeg": (74, 0, 0), "LeftLowerLeg": (-78, 0, 0), "LeftFoot": (8, 0, 0)},
    "guard": {"LowerTorso": (0, 24, 0), "UpperTorso": (-6, 14, 0), "Head": (2, -34, 0), "RightUpperArm": (34, 0, 24), "RightLowerArm": (122, 0, 0), "RightHand": (-10, 0, 0), "LeftUpperArm": (62, 0, -14),
              "LeftLowerArm": (74, 0, 0), "RightUpperLeg": (-16, 0, 14), "RightLowerLeg": (-24, 0, 0), "RightFoot": (22, 0, -8), "LeftUpperLeg": (40, 0, -10), "LeftLowerLeg": (-46, 0, 0), "LeftFoot": (6, 0, 6)},
    "twist": {"LowerTorso": (-4, -30, 0), "UpperTorso": (-10, -38, 4), "Head": (8, 48, 0), "RightUpperArm": (-44, 0, 40), "RightLowerArm": (125, 0, 0), "LeftUpperArm": (92, 0, 16), "LeftLowerArm": (20, 0, 0),
              "RightUpperLeg": (-26, 0, 12), "RightLowerLeg": (-34, 0, 0), "RightFoot": (18, 0, 0), "LeftUpperLeg": (48, 0, -8), "LeftLowerLeg": (-52, 0, 0), "LeftFoot": (4, 0, 0)},
    "reach": {"UpperTorso": (12, 0, 0), "Head": (18, 0, 0), "RightUpperArm": (18.9, 58.1, 168.6), "Right Arm": (5, 0, 158), "RightLowerArm": (14, 0, 0), "LeftUpperArm": (0, 0, -100), "LeftLowerArm": (30, 0, 0),
              "RightUpperLeg": (-10, 0, 20), "RightLowerLeg": (-10, 0, 0), "LeftUpperLeg": (8, 0, -20), "LeftLowerLeg": (-14, 0, 0)},
    "kick": {"LowerTorso": (12, 0, 0), "UpperTorso": (10, -20, 0), "Head": (-14, 10, 0), "RightUpperArm": (-30, 0, 34), "RightLowerArm": (70, 0, 0), "LeftUpperArm": (50, 0, -40), "LeftLowerArm": (96, 0, 0),
             "RightUpperLeg": (104, 0, 0), "RightLowerLeg": (-12, 0, 0), "RightFoot": (26, 0, 0), "LeftUpperLeg": (-14, 0, 0), "LeftLowerLeg": (-10, 0, 0)},
    "crouch": {"LowerTorso": (-24, 0, 0), "UpperTorso": (-18, 0, 0), "Head": (30, 0, 0), "RightUpperArm": (30, 0, 30), "RightLowerArm": (60, 0, 0), "LeftUpperArm": (30, 0, -30), "LeftLowerArm": (60, 0, 0),
               "RightUpperLeg": (118, 0, 16), "RightLowerLeg": (-110, 0, 0), "RightFoot": (12, 0, 0), "LeftUpperLeg": (96, 0, -16), "LeftLowerLeg": (-110, 0, 0), "LeftFoot": (30, 0, 0)},
}


def pose(parts, joints, name):
    """A named pose for either rig. R6 has no elbows, knees and waist: its limbs take the upper joint's turn and a third of the lower one's, or the turn the pose names for them."""
    turns = POSES[name]
    if "Torso" not in parts:
        return posed(parts, joints, turns)
    g = lambda n: A(turns.get(n, (0, 0, 0)), float)
    p = {"Torso": g("LowerTorso"), "Head": g("Head") + g("UpperTorso") * 0.5}
    for s in ("Left", "Right"):
        p[s + " Arm"] = g(s + " Arm") if s + " Arm" in turns else g(s + "UpperArm") + g(s + "LowerArm") * 0.33
        p[s + " Leg"] = g(s + "UpperLeg") + g(s + "LowerLeg") * 0.33
    return posed(parts, joints, p)


# ---------------------------------------------------------------- looking at things

def eye(az, up=0.0):
    """The camera's right, up and the way toward it, for a camera that stands az degrees round (0 in front, 90 at its left) and looks down by up degrees."""
    a, e = np.radians(az), np.radians(up)
    right, toward = A([np.cos(a), np.sin(a), 0.0]), A([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    return right, np.cross(toward, right), toward


def scan(X, Y, Z, w, h, most=3_000_000):
    """Which triangle is seen at every pixel's middle (-1: none) and how near it is. X, Y, Z: three corners a triangle, in pixels, larger Z nearer."""
    seen, near = np.full(w * h, -1, np.int32), np.full(w * h, -np.inf, np.float32)
    area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
    ids = np.nonzero(np.abs(area) > 1e-9)[0]
    o = np.argsort(Y[ids], axis=1)
    x, y, z = [np.take_along_axis(v[ids], o, 1) for v in (X, Y, Z)]
    d = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    dx = ((z[:, 1] - z[:, 0]) * (y[:, 2] - y[:, 0]) - (z[:, 2] - z[:, 0]) * (y[:, 1] - y[:, 0])) / d
    dy = ((z[:, 2] - z[:, 0]) * (x[:, 1] - x[:, 0]) - (z[:, 1] - z[:, 0]) * (x[:, 2] - x[:, 0])) / d
    r0, r1 = np.ceil(y[:, 0] - 0.5).clip(0, h).astype(np.int64), np.ceil(y[:, 2] - 0.5).clip(0, h).astype(np.int64)
    rows = (r1 - r0).clip(0)
    t = np.repeat(np.arange(len(ids)), rows)
    row = r0[t] + np.arange(len(t)) - np.repeat(np.cumsum(rows) - rows, rows)
    yc = row + 0.5
    safe = lambda v: np.maximum(v, 1e-9)
    long = x[t, 0] + (yc - y[t, 0]) / safe(y[t, 2] - y[t, 0]) * (x[t, 2] - x[t, 0])
    low = x[t, 0] + (yc - y[t, 0]) / safe(y[t, 1] - y[t, 0]) * (x[t, 1] - x[t, 0])
    high = x[t, 1] + (yc - y[t, 1]) / safe(y[t, 2] - y[t, 1]) * (x[t, 2] - x[t, 1])
    short = np.where(yc < y[t, 1], low, high)
    c0 = np.ceil(np.minimum(long, short) - 0.5).clip(0, w).astype(np.int64)
    c1 = np.ceil(np.maximum(long, short) - 0.5).clip(0, w).astype(np.int64)
    n = (c1 - c0).clip(0)
    ends = np.cumsum(n)
    lo, hi = z.min(1), z.max(1)
    i = 0
    while i < len(t):
        j = max(int(np.searchsorted(ends, (ends[i - 1] if i else 0) + most, "right")), i + 1)
        m = n[i:j]
        s = np.repeat(np.arange(i, j), m)
        c = c0[s] + np.arange(len(s)) - np.repeat(np.cumsum(m) - m, m)
        q = t[s]
        v = (z[q, 0] + dx[q] * (c + 0.5 - x[q, 0]) + dy[q] * (row[s] + 0.5 - y[q, 0])).clip(lo[q], hi[q]).astype(np.float32)
        at, who = row[s] * w + c, ids[q].astype(np.int32)
        while len(at):                                                          # the last one written stays: write again whatever is still nearer
            k = v > near[at]
            at, v, who = at[k], v[k], who[k]
            near[at], seen[at] = v, who
        i = j
    return seen.reshape(h, w), near.reshape(h, w)


def corners(X, Y, t, r, c):
    """The place of pixel (row r, column c) in the triangle t that is seen there, as three weights."""
    x, y = X[t], Y[t]
    d = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    a = ((c + 0.5 - x[:, 0]) * (y[:, 2] - y[:, 0]) - (r + 0.5 - y[:, 0]) * (x[:, 2] - x[:, 0])) / d
    b = ((r + 0.5 - y[:, 0]) * (x[:, 1] - x[:, 0]) - (c + 0.5 - x[:, 0]) * (y[:, 1] - y[:, 0])) / d
    return np.stack([1 - a - b, a, b], 1).clip(0, 1)


def blur(v, r):
    """A soft mean over about r pixels round every pixel."""
    v = (v - v.mean()).astype(np.float32) if v.size else v
    n = 2 * r + 1
    for ax in (0, 1):
        for _ in range(2):
            v = np.moveaxis(v, ax, 0)
            s = np.cumsum(np.concatenate([np.repeat(v[:1], r + 1, 0), v, np.repeat(v[-1:], r, 0)]), 0, dtype=np.float32)
            v = np.moveaxis((s[n:] - s[:-n]) / n, 0, ax)
    return v


SUN = A([-0.42, 0.58, 0.70])                                                    # from the upper left, in front


def draw(m, az, k, w, h, x0, y0, mode="clay", fine=2, up=0.0, both=False, lines=True):
    """One view as an RGBA picture (h, w, 4), see-through where nothing is. x0, y0: the pixel of the body's origin; k: pixels a stud.

    m: P (n, 3, 3) corners, N (n, 3, 3) normals, piece (n), colour (n, 3) 0..255, uv (n, 3, 2), image (n) index into images or -1, images [(h, w, 3) uint8, first row on top]
    mode: clay, wire, flat, painted, lit or ids. both: also draw faces that look away (Roblox does not)."""
    a, b, u, v, pic = cut_out(m, az, k, w, h, x0, y0, mode, fine, up, both, lines)
    out = np.zeros((h, w, 4), np.uint8)
    out[a:b, u:v] = pic
    return out


def cut_out(m, az, k, w, h, x0, y0, mode="clay", fine=2, up=0.0, both=False, lines=True):
    """As draw, but only the part of the picture that has something in it: (first row, last, first column, last, picture)."""
    if mode == "ids":
        fine, lines = 1, False
    wire, mode = mode == "wire", "clay" if mode == "wire" else mode
    lines = lines and not wire
    right, high, toward = eye(az, up)
    P = m["P"]
    X, Y, Z = x0 + (P @ right) * k, y0 - (P @ high) * k, P @ toward
    keep = np.ones(len(P), bool) if both else (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]) < 0
    keep &= (X.max(1) > 0) & (X.min(1) < w) & (Y.max(1) > 0) & (Y.min(1) < h)
    if not keep.any():
        return 0, 0, 0, 0, np.zeros((0, 0, 4), np.uint8)
    a, b = max(int(Y[keep].min()) - 3, 0), min(int(Y[keep].max()) + 4, h)
    u, v = max(int(X[keep].min()) - 3, 0), min(int(X[keep].max()) + 4, w)
    ids = np.nonzero(keep)[0]
    X, Y, Z = (X[ids] - u) * fine, (Y[ids] - a) * fine, Z[ids]
    H, W = (b - a) * fine, (v - u) * fine
    seen, near = scan(X, Y, Z, W, H)
    at = np.flatnonzero(seen >= 0)
    lit = mode in ("clay", "lit")
    if lit:                                                                     # how near things are round about: a little darker where something stands in front
        far = np.full(H * W, near.ravel()[at].min() - 0.5, np.float32)
        far[at] = near.ravel()[at]
        front = (blur(far.reshape(H, W), max(int(0.05 * k * fine), 1)).ravel() + far.mean() - far) / 0.12
    X, Y, pic = X.astype(np.float32), Y.astype(np.float32), np.zeros((H * W, 4), np.float32)
    N = np.stack([m["N"][ids] @ right, m["N"][ids] @ high, m["N"][ids] @ toward], 2).astype(np.float32) if lit else None      # normals as the camera sees them
    sun = (SUN / np.linalg.norm(SUN)).astype(np.float32)
    for i in range(0, len(at), 1 << 18):                                        # in portions that fit the processor's own memory
        p = at[i:i + (1 << 18)]
        s = seen.ravel()[p]
        t = ids[s]
        bary = corners(X, Y, s, (p // W).astype(np.float32), (p % W).astype(np.float32))
        col = m["ids"][m["piece"][t]].astype(np.float32) if mode == "ids" else np.full((len(p), 3), 205, np.float32) if mode == "clay" else m["colour"][t].astype(np.float32)
        if mode in ("painted", "lit"):
            for j, im in enumerate(m["images"]):
                q = m["image"][t] == j
                if q.any():
                    col[q] = sample(im, (m["uv"][t[q]] * bary[q][..., None]).sum(1))
        if lit:
            n = (N[s] * bary[..., None]).sum(1)
            n /= np.maximum(np.sqrt((n * n).sum(1, keepdims=True)), 1e-9)
            if both:
                n *= np.where(n[:, 2:] < 0, -1, 1)
            g = (0.5 + 0.5 * (n @ sun)) ** 1.4
            g = 0.42 + 0.68 * g if mode == "clay" else 0.62 + 0.48 * g
            col *= (g * (1 - 0.5 * front[p].clip(0, 1)))[:, None]
        if wire:                                                                # how far, in pixels, the nearest edge of its own triangle is
            x, y = X[s], Y[s]
            twice = np.abs((x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0]))
            long = np.stack([np.hypot(x[:, i] - x[:, j], y[:, i] - y[:, j]) for i, j in ((1, 2), (2, 0), (0, 1))], 1)
            edge = (bary * twice[:, None] / np.maximum(long, 1e-6)).min(1) / fine
            col *= (0.28 + 0.72 * ((edge - 0.35) / 0.5).clip(0, 1))[:, None]
        pic[p, :3], pic[p, 3] = col, 255
    pic = pic.reshape(H, W, 4)
    if lines and mode == "clay":                                                # a thin line where one piece ends on another
        who = np.where(seen >= 0, m["piece"][ids[seen]], -1).astype(np.int16)
        near = np.where(seen >= 0, near, -1e6)
        e = np.zeros((H, W), bool)
        for ax in (0, 1):
            for s in (1, -1):
                o, zo = np.roll(who, s, ax), np.roll(near, s, ax)
                e |= (o >= 0) & (o != who) & (zo - near > 0.004) & (who >= 0)
        pic[e, :3] *= 0.55
    if fine > 1:                                                                # empty pixels are 0 all through, so the sum over the pixels that count is the sum over all
        pic = sum(pic[i::fine, j::fine] for i in range(fine) for j in range(fine))
        pic[..., :3] *= 255 / np.maximum(pic[..., 3:], 1)
        pic[..., 3] /= fine ** 2
    return a, b, u, v, np.round(pic).clip(0, 255).astype(np.uint8)


def sample(im, uv):
    """The picture's colour at uv (0..1, v from below), softly between four pixels."""
    h, w = im.shape[:2]
    x, y = (uv[:, 0] % 1.0000001) * w - 0.5, (1 - uv[:, 1] % 1.0000001) * h - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - i)[:, None], (y - j)[:, None]
    g = lambda b, a: im[b.clip(0, h - 1), a.clip(0, w - 1), :3].astype(np.float32)
    return (g(j, i) * (1 - fx) + g(j, i + 1) * fx) * (1 - fy) + (g(j + 1, i) * (1 - fx) + g(j + 1, i + 1) * fx) * fy


def over(pic, ground):
    """An RGBA picture on plain ground, as RGB."""
    out = np.where(pic[..., 3:] == 255, pic[..., :3], A(ground, np.uint8))
    q = (pic[..., 3] > 0) & (pic[..., 3] < 255)
    a = pic[q][:, 3:] / 255
    out[q] = np.round(pic[q][:, :3] * a + A(ground, float) * (1 - a))
    return out


def paint_order(n):
    """n plain colours that are easy to tell apart, none of them black or white."""
    i = np.arange(1, n + 1)
    h, s, v = (i * 0.61803398875) % 1, 0.45 + 0.5 * ((i * 0.7548) % 1), 0.55 + 0.4 * ((i * 0.5698) % 1)
    f = lambda q: v * (1 - s * np.clip(np.minimum((q + h * 6) % 6, 4 - (q + h * 6) % 6), 0, 1))
    c = np.round(np.stack([f(5), f(3), f(1)], 1) * 255).astype(np.uint8)
    seen = {}
    for k in range(n):                                                          # never the same twice
        while tuple(c[k]) in seen:
            c[k, k % 3] ^= 1 + k % 7
        seen[tuple(c[k])] = k
    return c


# ---------------------------------------------------------------- files

def strong_red(pic):
    """Where an RGB picture (0..255) holds a full, clean red: hue within 14 degrees of red, saturation over 0.62, not dark."""
    a = pic[..., :3].astype(np.float32)
    hi, lo = a.max(-1), a.min(-1)
    span = np.maximum(hi - lo, 1e-6)
    off = np.where(a[..., 0] >= hi, np.abs(a[..., 1] - a[..., 2]) / span * 60, 180)
    return (off < 14) & (span / np.maximum(hi, 1e-6) > 0.62) & (hi > 0.35 * 255)


def calm_red(pic):
    """The picture with its strong reds just under that line. Hue, lightness and brushwork stay, only how full the tone is gives way a little; other colours are not touched."""
    a = pic[..., :3].astype(np.float32)
    hi, lo = a.max(-1), a.min(-1)
    span = np.maximum(hi - lo, 1e-6)
    sat = span / np.maximum(hi, 1e-6)
    off = np.where(a[..., 0] >= hi, np.abs(a[..., 1] - a[..., 2]) / span * 60, 180)
    top = np.minimum(0.612, 0.62 - 1 / np.maximum(hi, 60))                       # rounding alone lifts a dark tone over the line
    knee = np.minimum(0.58, top - 0.02)
    held = np.where(sat > knee, knee + (top - knee) * (1 - np.exp(-(sat - knee) / (top - knee))), sat)
    k = 1 + (held / np.maximum(sat, 1e-6) - 1) * ((19 - off) / 4).clip(0, 1)       # less and less toward orange and purple, so that nothing gets a border
    out = pic.copy()
    out[..., :3] = np.floor((hi[..., None] - (hi[..., None] - a) * k[..., None] + 0.5).clip(0, 255))
    return out


def fail(what):
    print("ERROR: " + what, flush=True)
    sys.stdout.flush()
    os._exit(1)                                                                 # Blender swallows a plain sys.exit in some versions


def save_png(path, pic):
    """Writes an RGB or RGBA picture, first row on top."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    h, w, c = pic.shape
    raw = np.zeros((h, w * c + 1), np.uint8)
    raw[:, 1:] = pic.reshape(h, -1)
    chunk = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw.tobytes(), 4)) + chunk(b"IEND", b""))


def load_layout(path):
    if not os.path.exists(path):
        fail(f"no such file: {path}")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if "views" not in d or "size" not in d:
        fail(f"{path} is no layout: body.py writes one next to its picture")
    return d


def arguments():
    """What stands after the two dashes in blender -b -P script.py -- ..."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]


def save_json(path, d):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)


def run(main):
    """Runs a script's main and ends with code 0, or with code 1 and one clear line."""
    try:
        main()
    except SystemExit as e:                                                     # --help or a wrong word on the command line
        sys.stdout.flush(), sys.stderr.flush()
        os._exit(0 if not e.code else 1)
    except Exception as e:
        import traceback
        traceback.print_exc()
        fail(f"{type(e).__name__}: {e}")
    sys.stdout.flush()
    os._exit(0)
