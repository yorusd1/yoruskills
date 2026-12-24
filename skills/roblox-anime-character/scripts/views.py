"""Draws a character from all sides, bent at its joints, and looks for holes.

  blender -b --factory-startup -P views.py -- character.blend --like layout.json --mode clay --out pictures

--like layout.json   the same four views in the same places and at the same size as body.py's picture, in the same stand
--mode               clay    plain grey with soft light and a thin line where one piece ends on another (default)
                     flat    each cloth in its material's colour, no light
                     painted the picture on the material, no light
                     lit     the picture (or the colour) with one soft sun
                     ids     every piece in a plain colour of its own; ids.json says which is which
                     wire    clay with every triangle drawn on it
--turn 8             eight pictures, once round, in one sheet
--pose kick          one or more of guard, run, kick, crouch, reach, twist (or all): front, both sides and back in one sheet a pose
--holes              looks at every pose from all round and names each place where one sees through a piece from its inside, or bare background at a joint; skin that
                     comes out between two clothed parts; and pieces that lie in one plane, which flicker in a game. Then, as the character stands, each piece of
                     clothing the body comes through and how far (hair is left out: its roots stand in the head), and every gap in the hair where sky or skin shows
Writes <mode>_sheet.png (see-through where nothing is) and <mode>_front.png, _left, _back, _right; <mode>_turn.png; <mode>_pose_<name>.png.

It draws with common.py's own picture maker, on the processor: Blender's fast engines (Workbench, EEVEE) want a graphics card and a display and fail on
many servers and remote machines. A sheet of 5040 x 2160 takes about half a minute.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import common
import kit
from kit import A, unit


INNER = ("inside", "lid", "joint", "end", "back")                                # the kit's strips that nobody is meant to see


def seen_colour(c):
    c = A(c, float)[:3].clip(0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255


def picture_of(mat):
    """The picture a material wears and the UV map it lies on: the image node that is active, else the first one that has a picture."""
    if mat is None or mat.node_tree is None:
        return None, None
    n = mat.node_tree.nodes.active
    if n is None or n.type != "TEX_IMAGE" or n.image is None:
        n = next((x for x in mat.node_tree.nodes if x.type == "TEX_IMAGE" and x.image), None)
    if n is None:
        return None, None
    link = n.inputs["Vector"].links
    uv = link[0].from_node.uv_map if link and link[0].from_node.type == "UVMAP" else None
    return n.image, uv or None


def part_of(name):
    """The body part an object moves with: what stands before the two underscores."""
    return re.sub(r"\.\d{3}$", "", name).split("__")[0]


def gather(only=None):
    """All pieces that would be rendered, as plain arrays (see common.draw)."""
    P, N, piece, colour, uv, image, images, names, inner, dressed = [], [], [], [], [], [], [], [], [], []
    graph = bpy.context.evaluated_depsgraph_get()
    hidden = {o.name for c in bpy.data.collections if c.hide_render for o in c.all_objects}
    for o in kit.pieces():
        if o.hide_render or o.name in hidden or (only and not any(re.search(x, o.name) for x in only)):
            continue
        e = o.evaluated_get(graph)
        me = e.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if n == 0:
            e.to_mesh_clear()
            continue
        get = lambda what, size, kind=np.float32: (lambda b: (what[0].foreach_get(what[1], b), b)[1])(np.empty(size, kind))
        co = get((me.vertices, "co"), len(me.vertices) * 3).reshape(-1, 3)
        no = get((me.corner_normals, "vector"), len(me.loops) * 3).reshape(-1, 3)
        tv, tl = get((me.loop_triangles, "vertices"), n * 3, np.int32).reshape(-1, 3), get((me.loop_triangles, "loops"), n * 3, np.int32).reshape(-1, 3)
        mi = get((me.loop_triangles, "material_index"), n, np.int32)
        W = A(o.matrix_world, float)
        flip = np.linalg.det(W[:3, :3]) < 0
        co, no = co @ W[:3, :3].T + W[:3, 3], no @ np.linalg.inv(W[:3, :3])
        tp, tn = co[tv], no[tl]
        col, im, tu = np.zeros((n, 3)), np.full(n, -1), np.zeros((n, 3, 2), np.float32)
        for i, m in enumerate(o.material_slots):
            q = mi == i
            if m.material is None or not q.any():
                continue
            col[q] = seen_colour(m.material.diffuse_color)
            pic, name = picture_of(m.material)
            if pic is not None:
                if pic not in images:
                    images.append(pic)
                im[q] = images.index(pic)
                layer = me.uv_layers.get(name) if name else next((u for u in me.uv_layers if u.active_render), None)
                if layer is not None:
                    tu[q] = get((layer.data, "uv"), len(me.loops) * 2).reshape(-1, 2)[tl[q]]
        lies, a = (o.data.get("strips") or "").split(","), me.attributes.get("strip")
        if a is not None and a.domain == "FACE" and len(lies) > 1:                # faces of the kit's shapes that lie inside something on purpose
            hid = A([x in INNER for x in lies])
            inner.append(hid[get((a.data, "value"), len(me.polygons), np.int32).clip(0, len(lies) - 1)][get((me.loop_triangles, "polygon_index"), n, np.int32)])
        else:
            inner.append(np.zeros(n, bool))
        s = slice(None, None, -1) if flip else slice(None)
        P.append(tp[:, s]), N.append(tn[:, s]), uv.append(tu[:, s]), colour.append(col), image.append(im), piece.append(np.full(n, len(names)))
        names.append(o.name)
        dressed.append("__" not in o.name and {q.material.name.split(".")[0] for q in o.material_slots if q.material} <= {"trousers", "shoe"})      # the grey body's own trousers
        e.to_mesh_clear()
    if not names:
        common.fail("nothing to draw: the file has no meshes in the collections BODY and OUTFIT")
    pics = []
    for p in images:
        w, h = p.size
        if w == 0:
            common.fail(f"the picture {p.name} ({p.filepath}) cannot be read")
        b = np.empty(w * h * p.channels, np.float32)
        p.pixels.foreach_get(b)
        b = b.reshape(h, w, p.channels)[::-1]
        pics.append(np.round((b[..., :3] if p.channels > 2 else b[..., :1].repeat(3, 2)).clip(0, 1) * 255).astype(np.uint8))
    f = lambda x: np.concatenate(x)
    N = f(N)
    m = {"P": f(P), "N": N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9), "piece": f(piece), "colour": f(colour), "uv": f(uv), "image": f(image), "images": pics, "names": names, "dressed": A(dressed), "inner": f(inner),
         "part": [part_of(n) for n in names], "ids": common.paint_order(len(names))}
    known = {p for t in common.RIGS.values() for p, *_ in t}
    odd = [n for n, p in zip(names, m["part"]) if p not in known]
    if odd:
        print("NOTE: no body part of that name, these pieces stay where they are in a pose: " + ", ".join(odd[:8]))
    m["rig"] = common.rig_of(m["part"])
    m["joints"] = {o.name[6:]: list(o.matrix_world.translation) for o in bpy.data.objects if o.name.startswith("joint_")}
    return m


def moved(m, M):
    """The pieces with every body part at its place in M ({part: 4x4})."""
    P, N = m["P"].copy(), m["N"].copy()
    for i, n in enumerate(m["part"]):
        if n in M:
            q = m["piece"] == i
            P[q], N[q] = P[q] @ M[n][:3, :3].T + M[n][:3, 3], N[q] @ M[n][:3, :3].T
    return {**m, "P": P, "N": N}


def rig_places(m, lay=None):
    parts, joints = common.rig(m["rig"])
    joints = {**joints, **{k: v for k, v in m["joints"].items() if k in joints}}
    if lay and lay.get("rig") == m["rig"]:
        joints = {**joints, **lay.get("joints", {})}
    return parts, joints


def sheet(m, lay, mode, lines=True, fine=2):
    """The four views of a layout as one see-through picture of the layout's size."""
    parts, joints = rig_places(m, lay)
    s = moved(m, common.stand(parts, joints, lay.get("stand")))
    w, h = lay["size"]
    out = np.zeros((h, w, 4), np.uint8)
    for n, v in lay["views"].items():
        a, b, c, d, pic = common.cut_out(s, common.VIEWS[n], v["k"], w, h, v["x"], v["y"], mode, fine, lines=lines)
        q = pic[..., 3] > out[a:b, c:d, 3]                                      # views may come close to one another
        out[a:b, c:d][q] = pic[q]
    return out


def row(m, angles, k, mode, fine=2, up=6.0):
    """The same figure from several sides next to one another."""
    P = m["P"].reshape(-1, 3)
    lo, hi = P.min(0), P.max(0)
    mid = (lo + hi) / 2
    r = max(np.hypot(*(P - mid)[:, :2].T).max(), 1.0)
    w, h = int(2 * r * k * 0.97) + 30, int((hi[2] - lo[2]) * k + 2 * r * k * np.sin(np.radians(up))) + 30
    out = []
    for a in angles:
        right, high, _ = common.eye(a, up)
        out.append(common.draw(m, a, k, w, h, w / 2 - mid @ right * k, h / 2 + mid @ high * k, mode, fine, up))
    return np.concatenate(out, 1)


def cut(pic, pad=12):
    y, x = np.nonzero(pic[..., 3])
    return pic[max(y.min() - pad, 0):y.max() + pad, max(x.min() - pad, 0):x.max() + pad] if len(y) else pic[:8, :8]


def holes(m, poses, k=90):
    """Places where a pose shows the inside of a piece, or bare background right at a joint. Gives rows (pose, what, size in square studs, place, from where)."""
    parts, joints = rig_places(m)
    found = []
    for name in ["rest"] + poses:
        M = common.posed(parts, joints, {}) if name == "rest" else common.pose(parts, joints, name)
        s = moved(m, M)
        P = s["P"].reshape(-1, 3)
        mid = (P.min(0) + P.max(0)) / 2
        size = int(np.linalg.norm(P - mid, axis=1).max() * 2 * k) + 20
        got = {}
        for up in (0, 25, -20):
            for az in range(0, 360, 45):
                right, high, toward = common.eye(az, up)
                x0, y0 = size / 2 - mid @ right * k, size / 2 + mid @ high * k
                X, Y, Z = x0 + s["P"] @ right * k, y0 - s["P"] @ high * k, s["P"] @ toward
                seen, near = common.scan(X, Y, Z, size, size)
                r, c = np.nonzero(seen >= 0)
                t = seen[r, c]
                away = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]) > 0
                q = away[t]
                if q.any():                                                     # Roblox does not draw that side: it is a hole when nothing lies close behind it
                    front = np.nonzero(~away)[0]
                    _, behind = common.scan(X[front], Y[front], Z[front], size, size)
                    q &= near[r, c] - behind[r, c] > 0.12
                for i in np.unique(s["piece"][t[q]]):
                    j = q & (s["piece"][t] == i)
                    area = j.sum() / k ** 2
                    if area > got.get(i, (0,))[0]:
                        at = right * ((c[j].mean() - x0) / k) + high * ((y0 - r[j].mean()) / k) + toward * near[r[j], c[j]].mean()
                        got[i] = (area, at, az, up)
                for n, at in joints.items():
                    part = next(p for p, d in parts.items() if d["joint"] == n)
                    if part not in m["part"] or parts[part]["parent"] not in m["part"] or m["rig"] == "R6" and "Shoulder" in n:
                        continue
                    p = M[part][:3, :3] @ A(at) + M[part][:3, 3]
                    if "Hip" in n and m["rig"] == "R6":
                        p = M[part][:3, :3] @ (A(at) * [0.5, 1, 1]) + M[part][:3, 3]
                    x, y, w = x0 + p @ right * k, y0 - p @ high * k, 0.1 * k
                    if "Shoulder" in n:
                        continue
                    bare = (seen[int(y - w):int(y + w), int(x - w):int(x + w)] < 0).sum() / k ** 2
                    if bare > max(got.get("joint " + n, (0,))[0], 0.002):
                        got["joint " + n] = (bare, p, az, up)
        for i, (area, at, az, up) in got.items():
            if area > 0.004:
                what = f"background at the {i}" if isinstance(i, str) else f"inside of {m['names'][i]}"
                found.append((name, what, area, at, az, up))
    return found


def seen_spots(P, want, k=50, grain=0.04, ups=(0, 40, -40)):
    """Places spread over every surface that is seen from somewhere, once each: (points, their triangles). want: which triangles count."""
    Q = P.reshape(-1, 3)
    mid, W = (Q.min(0) + Q.max(0)) / 2, unit(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))
    size, spots = int(np.linalg.norm(Q - mid, axis=1).max() * 2 * k) + 20, {}
    for up in ups:
        for az in range(0, 360, 45):
            right, high, toward = common.eye(az, up)
            x0, y0 = size / 2 - mid @ right * k, size / 2 + mid @ high * k
            seen, near = common.scan(x0 + P @ right * k, y0 - P @ high * k, P @ toward, size, size)
            r, c = np.nonzero(seen >= 0)
            f = seen[r, c]
            q = want[f] & (W[f] @ toward > 0.05)
            r, c, f = r[q], c[q], f[q]
            at = right * ((c + 0.5 - x0) / k)[:, None] + high * ((y0 - r - 0.5) / k)[:, None] + toward * near[r, c][:, None]
            key, i = np.unique(np.round(at / grain).astype(int), axis=0, return_index=True)
            for u, j in zip(map(tuple, key.tolist()), i):
                spots.setdefault(u, (at[j], f[j]))
    return A([v[0] for v in spots.values()]).reshape(-1, 3), A([v[1] for v in spots.values()], int), W


def tree_of(P):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist())


def meets(tree, piece, at, n, pair, close):
    """Do both pieces of the pair show the same way within `close` of this place?"""
    q, left, got = at + n * close, 2 * close, set()
    while left > 0:
        hit, face, i, d = tree.ray_cast(q, -n, left)
        if hit is None:
            break
        if face.dot(n) > 0.997:
            got.add(int(piece[i]))
        q, left = hit - n * 1e-5, left - d - 1e-5
    return got >= set(pair)


def bends(m, poses, close=0.0025, grain=0.04):
    """Two faults that a still figure hides, looked for in every pose. Gives (flicker, bare), each time the worst pose.

    flicker: two pieces that show the same way in the same plane; a game draws now the one, now the other. Two halves of a sleeve or a trouser leg do it when they are
    equally broad: at rest they only meet, bent their flat sides slide over one another. Rows (piece, other piece, square studs, how far apart, place, pose). Left out: bare
    skin on bare skin and a piece on its own mirror image, which have one tone on both sides.
    bare: skin that nobody sees at rest and that comes out between two clothed parts, most often a strip of waist over the belt. Rows (body part, square studs, place, pose)."""
    from mathutils import Vector
    parts, joints = rig_places(m)
    names, part, piece = m["names"], m["part"], m["piece"]
    body = A(["__" not in n for n in names])
    twin = lambda n: re.sub("Left|Right", "", n)
    whole = np.linalg.norm(np.cross(m["P"][:, 1] - m["P"][:, 0], m["P"][:, 2] - m["P"][:, 0]), axis=1) / 2
    worst, bare, rest, shown = {}, {}, {}, {}
    for name in ["rest"] + poses:
        M = common.posed(parts, joints, {}) if name == "rest" else common.pose(parts, joints, name)
        s = moved(m, M)
        at, f, W = seen_spots(s["P"], np.ones(len(s["P"]), bool), grain=grain)
        tree, got = tree_of(s["P"]), {}
        for p, t in zip(at, f):
            n, q, left, me = Vector(W[t]), Vector(p + W[t] * close), 2 * close, piece[t]
            while left > 0:
                hit, face, i, d = tree.ray_cast(q, -n, left)
                if hit is None:
                    break
                it = piece[i]
                if it != me and face.dot(n) > 0.997 and not (body[it] and body[me]) and twin(names[it]) != twin(names[me]):
                    got.setdefault(tuple(sorted((int(me), int(it)))), []).append((abs((Vector(p) - hit).dot(n)), p, t))
                    break
                q, left = hit - n * 1e-5, left - d - 1e-5
        for pair, found in got.items():
            if len(found) * grain ** 2 < 0.02:
                continue
            real = []                                                            # where two pieces only meet in a line, most of a spot is free: look at nine places in each
            for _, p, t in found[::len(found) // 200 + 1]:
                n = Vector(W[t])
                u = n.orthogonal().normalized()
                v = n.cross(u)
                real.append(np.mean([meets(tree, piece, Vector(p) + (u * i + v * j) * grain / 3, n, pair, close) for i in (-1, 0, 1) for j in (-1, 0, 1)]))
            area = len(found) * grain ** 2 * float(np.mean(real))
            if area > max(worst.get(pair, (0,))[0], 0.025):
                worst[pair] = (area, float(np.mean([v[0] for v in found])), np.mean([v[1] for v in found], 0), name)
        for i in np.nonzero(body)[0]:
            n = part[i]
            if n not in M:
                continue
            p = (at[piece[f] == i] - M[n][:3, 3]) @ M[n][:3, :3]                    # back to where it lies at rest
            if name == "rest":
                rest[n], shown[n] = p, len(p) * grain ** 2 / max(whole[piece == i].sum(), 1e-9)
                continue
            new = p[np.linalg.norm(p[:, None] - rest[n][None], axis=2).min(1) > 0.07] if len(p) and len(rest[n]) else p
            near = {}                                                            # the joint each of these places lies at, and the part on its other side
            for a, d in parts.items():
                for one, other in ((a, d["parent"]), (d["parent"], a)):
                    if one == n and other in shown and d["joint"] in joints:
                        near[other] = A(joints[d["joint"]], float)
            if not len(new) or not near or shown[n] > 0.15:
                continue
            other = [*near]
            side = np.stack([np.abs(new - near[o]) @ [0.3, 0, 1] for o in other]).argmin(0)      # the joint at that height: a waist is as broad as two hips
            q = new[A([shown[o] < 0.15 for o in other])[side]]                     # skin beside bare skin is meant to show
            area = len(q) * grain ** 2
            if not m["dressed"][i] and area > max(bare.get(n, (0,))[0], 0.016):
                bare[n] = (area, q.mean(0) @ M[n][:3, :3].T + M[n][:3, 3], name)
    return sorted(((names[i], names[j], *v) for (i, j), v in worst.items()), key=lambda r: -r[2]), sorted(((n, *v) for n, v in bare.items()), key=lambda r: -r[1])


def spread(seed, room):
    """Everything in room that hangs together with seed."""
    now = seed & room
    while True:
        new = now.copy()
        new[1:] |= now[:-1]
        new[:-1] |= now[1:]
        new[:, 1:] |= now[:, :-1]
        new[:, :-1] |= now[:, 1:]
        new &= room
        if new.sum() == now.sum():
            return now
        now = new


def hair_gaps(m, k=80, least=(0.008, 0.0025)):
    """The head by itself from 72 sides: every patch of sky or bare skin with hair all round it. Gives rows (what, size in square studs, place, from where), the largest first.
    least: what counts, sky and skin: a sliver of sky between two crossing points is only hair."""
    head = np.nonzero(A([p == "Head" for p in m["part"]])[m["piece"]])[0]
    hair, skin = A([bool(re.search("hair|lock", n.split("__")[-1], re.I)) and "__" in n for n in m["names"]]), A([n == "Head" for n in m["names"]])
    if not len(head) or not hair[m["piece"][head]].any():
        return []
    P = m["P"][head]
    Q = P.reshape(-1, 3)
    mid = (Q.min(0) + Q.max(0)) / 2
    size, found = int(np.linalg.norm(Q - mid, axis=1).max() * 2 * k) + 12, []
    for up in (0, 28, -14):
        for az in range(0, 360, 15):
            right, high, toward = common.eye(az, up)
            x0, y0 = size / 2 - mid @ right * k, size / 2 + mid @ high * k
            seen, near = common.scan(x0 + P @ right * k, y0 - P @ high * k, P @ toward, size, size)
            who = np.where(seen >= 0, m["piece"][head][seen], -1)
            sky = who < 0
            frame = np.zeros(sky.shape, bool)
            frame[[0, -1]] = frame[:, [0, -1]] = True
            out = spread(frame, sky)
            is_skin = (who >= 0) & skin[who]
            other = (who >= 0) & ~skin[who] & ~hair[who]                         # a hat, a band, an ear: skin beside it is meant to show
            beside = np.zeros(sky.shape, bool)
            for ax in (0, 1):
                for s in (1, -1):
                    beside |= np.roll(out | other, s, ax)
            for what, room in (("sky", sky & ~out), ("bare skin", is_skin & ~spread(beside, is_skin))):
                while room.any():
                    first = np.zeros(room.shape, bool)
                    first[np.unravel_index(room.argmax(), room.shape)] = True
                    patch = spread(first, room)
                    room = room & ~patch
                    if patch.sum() > least[what != "sky"] * k * k:
                        r, c = np.nonzero(patch)
                        deep = near[patch].mean() if what != "sky" else mid @ toward
                        found.append((what, patch.sum() / k ** 2, right * ((c.mean() - x0) / k) + high * ((y0 - r.mean()) / k) + toward * deep, az, up))
    rows = []
    for g in sorted(found, key=lambda v: -v[1]):                                # the same gap is seen from several sides: once is enough
        if not any(g[0] == h[0] and np.linalg.norm(g[2] - h[2]) < 0.18 for h in rows):
            rows.append(g)
    return rows


def through(m, k=50, grain=0.04):
    """Where the body shows outside a piece that should lie over it: from every seen spot of the body a look straight inward; what meets the outer side of a piece there
    has come through it. Gives rows (body part, piece, size in square studs, how far out, place)."""
    from mathutils import Vector
    body, cloth = A(["__" not in n for n in m["names"]]), A(["__" in n and not re.search("hair|lock|brow|lash", n.split("__")[1], re.I) for n in m["names"]])
    t = np.nonzero(cloth[m["piece"]] & ~m["inner"])[0]
    if not len(t) or not body.any():
        return []
    tree = tree_of(m["P"][t])
    near_by = {(n, n) for n in m["part"]}                                       # a piece lies over its own body part and the next ones, but no belt over a hand
    for n, (up, joint) in {n: (u, j) for t_ in common.RIGS.values() for n, u, j, *_ in t_}.items():
        if up and "Shoulder" not in joint:
            near_by |= {(n, up), (up, n)}
    at_, f_, W = seen_spots(m["P"], body[m["piece"]] & ~m["inner"], k, grain)
    got = {}
    for at, f in zip(at_, f_):
        n, p, way = Vector(W[f]), Vector(at), 0.0
        while way < 0.2:
            hit, face, i, d = tree.ray_cast(p - n * 1e-4, -n, 0.2 - way)
            if hit is None:
                break
            way += d + 1e-4
            if face.dot(n) > 0.7 and (m["part"][m["piece"][f]], m["part"][m["piece"][t[i]]]) in near_by:      # the outer side of a piece that lies along the skin, not its edge
                got.setdefault((m["piece"][f], m["piece"][t[i]]), []).append((way, at))
                break
            p = hit
    rows = []
    for (b, c), found in got.items():
        far = max(found, key=lambda v: v[0])
        if len(found) * grain ** 2 > 0.006 and far[0] > 0.003:
            rows.append((m["names"][b], m["names"][c], len(found) * grain ** 2, *far))
    return sorted(rows, key=lambda r: -r[2])


def main():
    p = argparse.ArgumentParser(prog="blender -b --factory-startup -P views.py --", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="the Blender file with the character")
    p.add_argument("--like", help="layout.json: draw the four views as they lie there")
    p.add_argument("--mode", choices=("clay", "wire", "flat", "painted", "lit", "ids"), default="clay")
    p.add_argument("--out", default="views", help="the folder for the pictures")
    p.add_argument("--turn", type=int, metavar="N", help="N pictures once round")
    p.add_argument("--pose", nargs="+", metavar="POSE", choices=[*common.POSES, "all"], help="guard run kick crouch reach twist, or all")
    p.add_argument("--holes", action="store_true", help="name every hole, bare strip and flickering pair in the poses, where the body comes through clothes, and every gap in the hair")
    p.add_argument("--only", nargs="+", metavar="WORD", help="only pieces whose name has one of these words")
    p.add_argument("--scale", type=float, default=150, help="pixels a stud for --turn and --pose")
    p.add_argument("--no-lines", action="store_true", help="clay without the thin lines between pieces")
    a = p.parse_args(common.arguments())
    kit.open_file(a.file)
    m = gather(a.only)
    wrote = []

    def save(name, pic, ground=None):
        path = os.path.join(a.out, name)
        common.save_png(path, pic if ground is None else common.over(pic, ground))
        wrote.append(name)
    if a.like or not (a.turn or a.pose or a.holes):
        import body
        lay = common.load_layout(a.like) if a.like else body.layout_for(m["rig"], "", (2520, 1080))
        pic = sheet(m, lay, a.mode, not a.no_lines)
        save(f"{a.mode}_sheet.png", pic)
        order = sorted(lay["views"].items(), key=lambda v: v[1]["x"])
        cuts = [0] + [int((u[1]["x"] + v[1]["x"]) / 2) for u, v in zip(order, order[1:])] + [lay["size"][0]]
        for (n, _), x0, x1 in zip(order, cuts, cuts[1:]):
            save(f"{a.mode}_{n}.png", cut(pic[:, x0:x1]))
        if a.mode == "ids":
            common.save_json(os.path.join(a.out, "ids.json"), {",".join(str(int(x)) for x in c): n for c, n in zip(m["ids"], m["names"])})
            wrote.append("ids.json")
    ground = (236, 236, 236)
    if a.turn:
        save(f"{a.mode}_turn.png", row(m, [360 * i / a.turn for i in range(a.turn)], a.scale, a.mode), ground)
    poses = [*common.POSES] if a.pose and "all" in a.pose else (a.pose or [])
    parts, joints = rig_places(m)
    for n in poses:
        save(f"{a.mode}_pose_{n}.png", row(moved(m, common.pose(parts, joints, n)), (25, 115, 205, 300), a.scale, a.mode), ground)
    if a.holes:
        found = holes(m, poses or [*common.POSES])
        where = {}
        for f in sorted(found, key=lambda f: -f[2]):
            where.setdefault(f[1], []).append(f)
        for what, rows in where.items():
            name, _, area, at, az, up = rows[0]
            print(f"hole: {what:40s} {area:.3f} square studs in the pose {name}, at x {at[0]:.2f} y {at[1]:.2f} z {at[2]:.2f}, seen from {az} degrees round, {up} up"
                  + (", smaller in " + ", ".join(r[0] for r in rows[1:]) if rows[1:] else ""))
        out = through(m)
        for part, piece, area, far, at in out:
            print(f"comes through: {part:14s} stands up to {far:.3f} studs outside {piece:32s} {area:.2f} square studs, most at x {at[0]:.2f} y {at[1]:.2f} z {at[2]:.2f}")
        same, bare = bends(m, poses or [*common.POSES])
        for part, area, at, name in bare:
            print(f"bare: {area:.2f} square studs of {part} come out in the pose {name}, at x {at[0]:.2f} y {at[1]:.2f} z {at[2]:.2f}, and nobody sees them at rest: let the cloth go on there")
        for one, two, area, far, at, name in same[:12]:
            print(f"flickers: {one} and {two} lie in one plane, {area:.2f} square studs, {far:.4f} apart, in the pose {name}, at x {at[0]:.2f} y {at[1]:.2f} z {at[2]:.2f}")
        gaps = hair_gaps(m)
        for what, area, at, az, up in gaps[:12]:
            print(f"hair: {what} shows through, {area:.3f} square studs at x {at[0]:.2f} y {at[1]:.2f} z {at[2]:.2f}, seen from {az} degrees round, {up} up")
        if any(g[0] == "sky" for g in gaps):
            print("hair: sky between two points that stand off is fine; in the middle of the hair it is a hole")
        print(f"{len(where)} places with a hole, {len(bare)} bare strips and {len(same)} pairs that flicker in {len(poses or common.POSES) + 1} poses; as it stands, the body comes through {len({r[1] for r in out})} pieces, and the hair has {len(gaps)} gaps")
    print("wrote " + (", ".join(wrote) + f" in {a.out}" if wrote else "no pictures"))


if __name__ == "__main__":
    common.run(main)
