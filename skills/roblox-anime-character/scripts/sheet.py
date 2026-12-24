"""One flat picture for the whole character: lay the pieces out, block the colours in from the drawing, bring the painted sheet back.

    python sheet.py lay   character.blend --out FOLDER [--size 4096] [--skip NAME,NAME]
        Cuts nothing: every piece already carries its flat shape (UV map `flat`, in studs; without one Blender unwraps it). This packs them into one square at one scale and writes them as UV
        map `sheet`. A left piece that mirrors a right one shares its place, so both get twice the pixels. The head is left out: its face has a picture of its own (face.py).
        -> FOLDER/pieces.json, FOLDER/guide.png (what lies where), and the blend file with the new UV map

    python sheet.py rough character.blend --drawing CONCEPT.png --like layout.json --out FOLDER
        Every piece in its material's tone, tuned to the drawing. On top the folds and shade the drawing shows inside that piece, each place from the view that sees it best; a neighbour's colour,
        an outline and the paper stay away. Locks of hair (a material with `hair` in its name) get a plain tone, a darker side and a light ridge.
        -> FOLDER/rough.png, the sheet to hand to the image model

    python sheet.py take  character.blend --painted PAINTED.png --out FOLDER [--keep-tones 1]
        Checks that nothing moved, brings each piece back to the tones that were sent (an image model keeps the drawing and shifts the colours), closes the seams, puts the picture on the model.
        -> FOLDER/body.png, FOLDER/took.jpg (sent, painted, taken) and the blend file wearing it
        --keep-tones 0 takes the painter's own colours, 1 the ones that were sent
        --calm-reds 1 holds full, clean reds a little less full: Roblox's picture check may take them for blood. Without it their share is only named
        What the painter added in a colour that piece never had (a buckle, goggles) goes out again and is named; --keep-added 1 leaves it in

Run it with normal Python (numpy, opencv-python). It starts Blender by itself for the mesh.
"""
import argparse
import json
import os
import sys

import numpy as np

try:
    import bpy
except ImportError:
    bpy = None

GROUND = (128, 128, 128)
PAD = 6                                                                      # pixels between two pieces and to the edge, at any size


# ---------------------------------------------------------------- inside Blender
def pieces():
    out = []
    for name in ("BODY", "OUTFIT"):
        c = bpy.data.collections.get(name)
        if c is None:
            sys.exit(f"the file has no collection {name}")
        out += [o for o in c.all_objects if o.type == "MESH" and len(o.data.polygons) and not (name == "BODY" and o.name == "Head")]
    return sorted(set(out), key=lambda o: o.name)


def colour(mat):
    if mat is None:
        return (0.7, 0.7, 0.7)
    if mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and not n.inputs["Base Color"].is_linked:
                return tuple(n.inputs["Base Color"].default_value)[:3]
    return tuple(mat.diffuse_color)[:3]


def dump(path, skip):
    skip = {s for s in skip.split(",") if s}
    P, N, F, obj, mat, loops, names, mats, first = [], [], [], [], [], [], [], [], [0]
    have = {}
    for o in pieces():
        if o.name in skip:
            continue
        if o.modifiers:
            bpy.context.view_layer.objects.active = o
            for x in bpy.context.selected_objects:
                x.select_set(False)
            o.select_set(True)
            bpy.ops.object.convert(target="MESH")
        me = o.data
        if "flat" not in me.uv_layers and "sheet" not in me.uv_layers:
            bpy.context.view_layer.objects.active = o
            for x in bpy.context.selected_objects:
                x.select_set(False)
            o.select_set(True)
            me.uv_layers.new(name="flat")
            me.uv_layers.active = me.uv_layers["flat"]
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0)
            bpy.ops.object.mode_set(mode="OBJECT")
        me.calc_loop_triangles()
        n, k = len(me.loop_triangles), len(me.loops)
        t = np.zeros(n * 3, np.int64)
        me.loop_triangles.foreach_get("loops", t)
        v = np.zeros(k, np.int64)
        me.loops.foreach_get("vertex_index", v)
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        M = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        no = np.zeros(k * 3, np.float32)
        me.corner_normals.foreach_get("vector", no)
        no = no.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
        no /= np.maximum(np.linalg.norm(no, axis=1), 1e-9)[:, None]
        layers = []
        for name in ("flat", "sheet"):
            uv = np.zeros(k * 2, np.float32)
            if name in me.uv_layers:
                me.uv_layers[name].data.foreach_get("uv", uv)
            layers.append(uv.reshape(-1, 2))
        mi = np.zeros(n, np.int64)
        me.loop_triangles.foreach_get("material_index", mi)
        slots = []
        for m in (o.material_slots or [None]):
            m = m.material if m else None
            key = m.name if m else "plain"
            if key not in have:
                have[key] = len(mats)
                mats.append((key, *colour(m)))
            slots.append(have[key])
        P.append(co[v[t]].reshape(-1, 3, 3)), N.append(no[t].reshape(-1, 3, 3)), F.append(np.concatenate([layers[0][t], layers[1][t]], 1).reshape(-1, 3, 4))
        obj.append(np.full(n, len(names))), mat.append(np.array(slots)[np.minimum(mi, len(slots) - 1)]), loops.append(t.reshape(-1, 3))
        names.append(o.name), first.append(first[-1] + k)
    np.savez(path, P=np.concatenate(P), N=np.concatenate(N), uv=np.concatenate(F), obj=np.concatenate(obj), mat=np.concatenate(mat), loops=np.concatenate(loops), names=names, first=first,
             mats=[m[0] for m in mats], colours=np.array([m[1:] for m in mats], float))
    bpy.ops.wm.save_mainfile()
    print(f"{len(names)} pieces, {sum(len(p) for p in P)} triangles")


def put(path):
    """The packed places back into the file as UV map `sheet`."""
    d = np.load(path, allow_pickle=True)
    for i, name in enumerate(d["names"]):
        me = bpy.data.objects[str(name)].data
        lay = me.uv_layers.get("sheet") or me.uv_layers.new(name="sheet")
        uv = np.zeros(len(me.loops) * 2, np.float32)
        lay.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        on = d["obj"] == i
        uv[d["loops"][on].reshape(-1)] = d["sheet"][on].reshape(-1, 2)
        lay.data.foreach_set("uv", uv.reshape(-1))
        me.uv_layers.active = lay
        lay.active_render = True
    bpy.ops.wm.save_mainfile()


def wear(picture, skip):
    skip = {s for s in skip.split(",") if s}
    old = bpy.data.materials.get("painted")
    if old:
        bpy.data.materials.remove(old)
    im = bpy.data.images.load(os.path.abspath(picture), check_existing=False)
    im.name = "body.png"
    im.pack()
    m = bpy.data.materials.new("painted")
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1
    b.inputs["Metallic"].default_value = 0
    for name in ("Specular IOR Level", "Specular"):
        if name in b.inputs:
            b.inputs[name].default_value = 0
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = im
    u = t.nodes.new("ShaderNodeUVMap")
    u.uv_map = "sheet"
    t.links.new(u.outputs[0], n.inputs[0])
    t.links.new(n.outputs[0], b.inputs["Base Color"])
    t.nodes.active = n
    for o in pieces():
        if o.name in skip or "sheet" not in o.data.uv_layers:
            continue
        o["was"] = ",".join(s.material.name for s in o.material_slots if s.material)
        o.data.materials.clear()
        o.data.materials.append(m)
        o.data.uv_layers.active = o.data.uv_layers["sheet"]
        o.data.uv_layers["sheet"].active_render = True
    bpy.ops.wm.save_mainfile()


# ---------------------------------------------------------------- outside
def raster(xy, vals, shape, depth=None):
    """Fills triangles. xy (n,3,2) pixels, vals (n,3,c), depth (n,3): the smallest wins. Gives (h,w,c), and where anything is."""
    import common
    h, w = shape
    X, Y = np.asarray(xy[..., 0], np.float64), np.asarray(xy[..., 1], np.float64)
    who, _ = common.scan(X, Y, -np.asarray(depth, np.float64) if depth is not None else np.zeros(X.shape), w, h)
    on = who >= 0
    out = np.zeros((h * w, vals.shape[2]), np.float32)
    at = np.flatnonzero(on)
    for a in range(0, len(at), 2_000_000):
        q = at[a:a + 2_000_000]
        t_ = who.ravel()[q]
        b = common.corners(X, Y, t_, q // w, q % w).astype(np.float32)
        v = np.asarray(vals, np.float32)[t_]
        out[q] = v[:, 0] * b[:, :1] + v[:, 1] * b[:, 1:2] + v[:, 2] * b[:, 2:]
    return out.reshape(h, w, -1), on


def islands(key, uv):
    """Which triangles hang together in the flat picture."""
    q = np.concatenate([np.repeat(key, 3)[:, None], np.round(uv.reshape(-1, 2) * 2000).astype(np.int64)], 1)
    _, node = np.unique(q, axis=0, return_inverse=True)
    node = node.reshape(-1, 3)
    L = np.arange(node.max() + 1)
    while True:
        m = L[node].min(1)
        new = L.copy()
        np.minimum.at(new, node.reshape(-1), np.repeat(m, 3))
        new = new[new]
        if (new == L).all():
            break
        L = new
    return np.unique(L[node[:, 0]], return_inverse=True)[1].reshape(-1)


def twins(d):
    """For each triangle of a left piece the mirrored one of the right piece, corner by corner; -1 where there is none."""
    P, names, obj = d["P"], [str(n) for n in d["names"]], d["obj"]
    to = np.full((len(P), 3), -1)
    for j, n in enumerate(names):
        if "Left" not in n:
            continue
        o = n.replace("Left", "Right", 1)
        if o not in names:
            continue
        a, b = np.nonzero(obj == j)[0], np.nonzero(obj == names.index(o))[0]
        if len(a) != len(b):
            continue
        A, B = P[a] * [-1, 1, 1], P[b]
        way = lambda q: np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) / np.maximum(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1, keepdims=True), 1e-12)
        fa, fb = np.c_[A.mean(1), way(A) * -0.05], np.c_[B.mean(1), way(B) * 0.05]      # where a triangle lies and which way it looks
        ia = np.arange(len(a))
        ib = np.concatenate([((q[:, None] - fb[None]) ** 2).sum(2).argmin(1) for q in np.array_split(fa, len(fa) // 500 + 1)])
        if len(np.unique(ib)) != len(ib) or np.abs(A.mean(1) - B[ib].mean(1)).max() > 0.004:
            continue
        far = np.linalg.norm(A[ia][:, :, None] - B[ib][:, None], axis=3)       # which corner lies on which
        c = far.argmin(2)
        if np.take_along_axis(far, c[..., None], 2).max() > 0.01:
            continue
        to[a[ia]] = b[ib][:, None] * 3 + c
    return to


def seen_of(d, names):
    """How much of every triangle anyone can ever see, standing and in the poses."""
    import common
    import light
    part = np.array([m.split("__")[0] for m in names])[d["obj"]]
    return light.share_seen(np.asarray(d["P"], float), part, common.rig_of(set(part)), k=36, rest=26, posed=8)


def pack(size, w, h):
    """Places for boxes of w x h pixels in a square, high ones first, each as low as the skyline allows. None when they don't fit."""
    order = np.argsort(-(h * 1000 + w))
    sky = [(0, 0, size)]                                                     # (x, height, width)
    at = np.zeros((len(w), 2), int)
    for i in order:
        best = None
        for j in range(len(sky)):
            x = sky[j][0]
            if x + w[i] > size:
                break
            top, k, need = 0, j, w[i]
            while need > 0:
                top = max(top, sky[k][1])
                need -= sky[k][2]
                k += 1
                if k == len(sky) and need > 0:
                    break
            if need <= 0 and top + h[i] <= size and (best is None or (top + h[i], x) < best[:2]):
                best = (top + h[i], x, top)
        if best is None:
            return None
        new, x, y = best[0], best[1], best[2]
        at[i] = x, y
        out = []
        for a, t, b in sky:
            if a + b <= x or a >= x + w[i]:
                out.append((a, t, b))
                continue
            if a < x:
                out.append((a, t, x - a))
            if a + b > x + w[i]:
                out.append((x + w[i], t, a + b - x - w[i]))
        out.append((x, new, int(w[i])))
        out.sort()
        sky = []
        for s in out:
            if sky and sky[-1][1] == s[1]:
                sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
            else:
                sky.append(s)
    return at


def load(blend, out, skip=""):
    import find_blender
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, "mesh.npz")
    find_blender.run(os.path.abspath(__file__), "dump", os.path.abspath(f), skip or "-", blend=os.path.abspath(blend))
    return dict(np.load(f, allow_pickle=True))


def lay(g):
    import cv2
    import find_blender
    d = load(g.blend, g.out, g.skip)
    flat = d["uv"][..., :2].astype(float)
    if np.abs(flat).max() < 1e-6:
        sys.exit("the pieces have no UV map `flat`")
    isl = islands(d["obj"], flat)
    n = isl.max() + 1
    area3 = np.linalg.norm(np.cross(d["P"][:, 1] - d["P"][:, 0], d["P"][:, 2] - d["P"][:, 0]), axis=1) / 2
    e1, e2 = flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]
    area2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    scale = np.sqrt(np.bincount(isl, area3, n) / np.maximum(np.bincount(isl, area2, n), 1e-12))      # every piece at its real size, whatever its map was made with
    names = [str(x) for x in d["names"]]
    of = np.zeros(n, int)
    of[isl] = d["obj"]
    dens = np.array([0.4 if any(w in names[o].lower() for w in ("inner", "inside", "lining")) else 1.0 for o in of])
    twin = twins(d)
    shows = np.bincount(isl, seen_of(d, names) * area3, n) / np.maximum(np.bincount(isl, area3, n), 1e-12)
    pair = (twin >= 0).all(1)
    np.maximum.at(shows, isl[twin[pair, 0] // 3], shows[isl[pair]])                    # two sides on one place: the side that shows more decides
    hidden = shows < 0.004
    dens = np.where(hidden, np.minimum(dens, 0.22), dens)                              # skin under a shirt: a little room is enough
    flat = flat * (scale * dens)[isl][:, None, None]
    shared = np.zeros(n, bool)
    shared[isl[pair]] = True
    lo = np.full((n, 2), np.inf)
    hi = np.full((n, 2), -np.inf)
    for c in range(3):
        np.minimum.at(lo, isl, flat[:, c])
        np.maximum.at(hi, isl, flat[:, c])
    box = hi - lo
    own = np.nonzero(~shared)[0]
    S, a, b, good = g.size, 1.0, 4000.0, None
    for _ in range(22):
        k = (a * b) ** 0.5
        w, h = (np.ceil(box[own] * k).astype(int) + 2 * PAD).T
        at = pack(S, w, h) if w.max() <= S and h.max() <= S else None
        if at is None:
            b = k
        else:
            a, good = k, (k, at)
        if b / a < 1.004:
            break
    if good is None:
        sys.exit("the pieces don't fit: is the file in studs?")
    k, at = good
    place = np.zeros((n, 2))
    place[own] = at + PAD
    px = (flat - lo[isl][:, None]) * k + place[isl][:, None]                    # from the top left corner, up is up: turned over below
    H = box[:, 1] * k
    px[..., 1] = place[isl][:, None, 1] + H[isl][:, None] - (px[..., 1] - place[isl][:, None, 1])
    t = (twin >= 0).all(1)
    px[t] = px.reshape(-1, 2)[twin[t]]
    d["sheet"] = np.stack([px[..., 0] / S, 1 - px[..., 1] / S], -1).astype(np.float32)
    f = os.path.join(g.out, "places.npz")
    np.savez(f, names=d["names"], obj=d["obj"], loops=d["loops"], sheet=d["sheet"])
    find_blender.run(os.path.abspath(__file__), "put", os.path.abspath(f), blend=os.path.abspath(g.blend))
    info = [dict(piece=names[of[i]], material=str(d["mats"][np.bincount(d["mat"][isl == i]).argmax()]), x=int(place[i, 0]), y=int(place[i, 1]), w=int(box[i, 0] * k), h=int(H[i])) for i in own]
    info.sort(key=lambda q: (q["y"] // 200, q["x"]))
    json.dump(dict(size=S, pixels_a_stud=round(k, 1), skip=g.skip, pieces=info), open(os.path.join(g.out, "pieces.json"), "w", encoding="utf-8"), indent=1)
    idm, hit = raster(px[~t], np.repeat(isl[~t][:, None, None], 3, 1).astype(np.float32), (S, S))
    lut = np.vstack([np.random.default_rng(5).integers(120, 235, (n, 3)), [[255, 255, 255]]]).astype(np.uint8)
    g_ = lut[np.where(hit, np.round(idm[..., 0]).astype(int), n)]
    s = 2048 / S
    g_ = cv2.resize(g_, (2048, 2048), interpolation=cv2.INTER_AREA)
    for q in info:
        if q["w"] * s > 60:
            cv2.putText(g_, q["piece"][:int(q["w"] * s / 8)], (int(q["x"] * s) + 4, int((q["y"] + q["h"] / 2) * s) + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(g.out, "guide.png"), g_[..., ::-1])
    print(f"{len(own)} islands on {S} x {S}, {k:.0f} pixels a stud, {hit.mean():.0%} covered, {shared.sum()} shared with their mirror, {int((hidden & ~shared).sum())} small because nobody sees them; wrote pieces.json and guide.png")


def turned(d, like):
    """The mesh as it stands in the drawing: arms and legs a little apart, each about its own joint."""
    P, N = d["P"].astype(float).copy(), d["N"].astype(float).copy()
    names = [str(n) for n in d["names"]]
    J = like["joints"]
    for i, n in enumerate(names):
        part = n.split("__")[0]
        side = "Left" if "Left" in part else "Right" if "Right" in part else None
        arm, leg = any(w in part for w in ("Arm", "Hand")), any(w in part for w in ("Leg", "Foot"))
        if side is None or not (arm or leg):
            continue
        j = next((np.array(v, float) for q, v in J.items() if side in q and ("Shoulder" if arm else "Hip") in q), None)
        if j is None:
            continue
        a = np.radians(like["stand"]["arm" if arm else "leg"]) * (1 if side == "Left" else -1)
        c, s = np.cos(a), np.sin(a)
        R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])                       # what hangs down swings away from the body
        on = d["obj"] == i
        P[on] = (P[on] - j) @ R.T + j
        N[on] = N[on] @ R.T
    return P, N


LOOK = {"front": ((0, 1), (1, 1)), "left": ((1, 1), (0, -1)), "back": ((0, -1), (1, -1)), "right": ((1, -1), (0, 1))}      # view: (axis across, sign), (axis away from the eye, sign)


def same_skip(g):
    """What was left out when the sheet was laid stays out."""
    g.skip = g.skip or json.load(open(os.path.join(g.out, "pieces.json"), encoding="utf-8")).get("skip", "")


def rough(g):
    import cv2
    same_skip(g)
    d = load(g.blend, g.out, g.skip)
    like = json.load(open(g.like, encoding="utf-8"))
    S = json.load(open(os.path.join(g.out, "pieces.json")))["size"]
    pic = cv2.imread(g.drawing)
    if pic is None:
        sys.exit(f"cannot read {g.drawing}")
    W, H = like["size"]
    pic = cv2.resize(pic, (W, H), interpolation=cv2.INTER_AREA if pic.shape[1] > W else cv2.INTER_LANCZOS4)[..., ::-1].astype(np.float32)
    ground = np.median(np.concatenate([pic[:8].reshape(-1, 3), pic[-8:].reshape(-1, 3)]), 0)
    P, N = turned(d, like)
    sheet = d["uv"][..., 2:].astype(float)
    px = np.stack([sheet[..., 0] * S, (1 - sheet[..., 1]) * S], -1)
    isl = islands(d["obj"] * 0, sheet)
    vals = np.concatenate([P, N, np.repeat(isl[:, None, None], 3, 1), np.repeat(d["mat"][:, None, None], 3, 1)], 2).astype(np.float32)
    left = np.array(["Left" in str(n) for n in d["names"]])[d["obj"]]
    order = np.argsort(~left, kind="stable")                                    # where both sides share a place, the right one is painted
    m, hit = raster(px[order], vals[order], (S, S))
    P_, N_ = m[..., :3], m[..., 3:6]
    I, M = np.round(m[..., 6]).astype(int), np.round(m[..., 7]).astype(int)
    N_ /= np.maximum(np.linalg.norm(N_, axis=2), 1e-6)[..., None]
    flat = (np.clip(np.where(d["colours"] <= 0.0031308, d["colours"] * 12.92, 1.055 * np.maximum(d["colours"], 1e-9) ** (1 / 2.4) - 0.055), 0, 1) * 255).astype(np.float32)
    out = flat[M]
    mats = [str(x) for x in d["mats"]]
    lab_of = lambda c: cv2.cvtColor(np.clip(np.asarray(c, np.float32).reshape(-1, 1, 3) / 255, 0, 1), cv2.COLOR_RGB2LAB).reshape(-1, 3)

    Oid, _ = raster(px[order], np.repeat(d["obj"][order][:, None, None], 3, 1).astype(np.float32), (S, S))
    Oid = np.round(Oid[..., 0]).astype(np.int32)                                # which piece every place of the sheet belongs to (of two mirrored ones, the one that was measured)

    # 1. where every place of the sheet stands in the drawing, view by view
    looks = []
    for v, ((ax, sx), (dx, sd)) in LOOK.items():
        at = like["views"][v]
        q = np.stack([at["x"] + sx * P[..., ax] * at["k"], at["y"] - P[..., 2] * at["k"]], -1) / 2
        z, any_ = raster(q, np.stack([sd * P[..., dx], np.repeat(d["obj"][:, None], 3, 1)], -1).astype(np.float32), (H // 2, W // 2), depth=sd * P[..., dx])
        what = np.where(any_, np.round(z[..., 1]), -1).astype(np.int16)           # which piece is in front
        z = np.where(any_, z[..., 0], 1e3).astype(np.float32)
        r = np.ones((2 * max(1, round(0.045 * at["k"] / 2)) + 1,) * 2, np.uint8)
        low = np.where(any_, z, -9).astype(np.float32)
        step = (cv2.dilate(low, r) - cv2.erode(low, r)) > 0.10                    # an edge of the figure: the drawing's outline runs here, not a fold
        rim = np.ones((2 * max(1, round(0.02 * at["k"] / 2)) + 1,) * 2, np.uint8)
        step |= cv2.dilate(what, rim) != cv2.erode(what, rim)                     # two pieces meet: that line belongs to the upper one (a pocket on a jacket)
        row = np.ones((1, 2 * max(1, round(0.075 * at["k"] / 2)) + 1), np.uint8)
        side = cv2.dilate(what, row) != cv2.erode(what, row)                      # left and right rim of a shape: its outline and the shade along it would stand on the model as a line down each corner
        z = cv2.dilate(z, np.ones((3, 3)))                                       # a place at the very edge of a piece still counts as seen
        u = (at["x"] + sx * P_[..., ax] * at["k"]).astype(np.float32)
        w = (at["y"] - P_[..., 2] * at["k"]).astype(np.float32)
        face = -sd * N_[..., dx]
        near = cv2.remap(z, u / 2 - 0.25, w / 2 - 0.25, cv2.INTER_NEAREST, borderValue=-1e3)
        ok = np.flatnonzero(hit & (face > 0.35) & (sd * P_[..., dx] < near + 0.04))
        mine = Oid.ravel()[ok]
        at_ = np.clip((w.ravel()[ok] / 2).astype(int), 0, H // 2 - 1), np.clip((u.ravel()[ok] / 2).astype(int), 0, W // 2 - 1)
        near_ = lambda dy, dx_: what[np.clip(at_[0] + dy, 0, H // 2 - 1), np.clip(at_[1] + dx_, 0, W // 2 - 1)] == mine
        ok = ok[near_(0, 0) | near_(0, 1) | near_(0, -1) | near_(1, 0) | near_(-1, 0)]
        looks.append((ok, face.ravel()[ok], u.ravel()[ok], w.ravel()[ok], (step + 2 * side.astype(np.uint8)).repeat(2, 0).repeat(2, 1)))

    # 2. each material's tone as the drawing has it (the grey body gets its skin here)
    picl = cv2.cvtColor(np.clip(pic / 255, 0, 1), cv2.COLOR_RGB2LAB)
    empty = np.linalg.norm(pic - ground, axis=2) < 14
    tone = lab_of(flat)
    given = tone.copy()
    inky = cv2.dilate((picl[..., 0] < 27).astype(np.uint8), np.ones((2 * max(1, round(0.02 * next(iter(like["views"].values()))["k"])) + 1,) * 2, np.uint8)) > 0
    hand = np.array([n.split("__")[0].endswith(("Hand", " Arm")) for n in map(str, d["names"])])
    O = np.zeros(I.max() + 1, bool)
    O[isl] = hand[d["obj"]]
    for m_ in sorted(range(len(mats)), key=lambda q: "skin" in mats[q].lower()):
        got, more, skin = [], [], "skin" in mats[m_].lower()
        for ok, face, u, w, step in looks:
            s = (M.ravel()[ok] == m_) & (face > 0.8)
            y, x = np.clip(w[s].astype(int), 0, H - 1), np.clip(u[s].astype(int), 0, W - 1)
            clear = ~empty[y, x] & (~inky[y, x] | (flat[m_].max() < 80))               # not beside an ink line: a thin rim would come out as dark as its outline
            bare_hand = O[I.ravel()[ok][s]] if skin else np.ones(len(y), bool)
            got.append(picl[y, x][clear & bare_hand]), more.append(picl[y, x][clear])
        got = np.concatenate(got)
        if skin and len(got) < 2000:                                            # gloves: take the skin wherever it shows
            got = np.concatenate(more)
        if not skin and len(got):                                               # where drawing and model don't quite meet, the neighbour's colour lies there: leave it out
            got = got[::len(got) // 100000 + 1]
            akin = np.linalg.norm((given - given[m_]) * [0.5, 1, 1], axis=1) < 14        # two shades of one cloth count as one
            got = got[akin[np.linalg.norm((got[:, None] - given[None]) * [0.5, 1, 1], axis=2).argmin(1)]]
        if skin and len(got):                                                    # bare skin only: no pixel in the tone of a cloth, no ink
            cloth = np.array([q for q in range(len(mats)) if q != m_])
            got = got[::len(got) // 100000 + 1]
            got = got[(np.linalg.norm((got[:, None] - tone[cloth][None]) * [0.5, 1, 1], axis=2).min(1) > 7) & (got[:, 0] > 30)]
        if len(got) > 200:
            mid = np.median(got[got[:, 0] >= np.percentile(got[:, 0], 50)], 0)       # the lighter half: shade is no main tone
            plain = np.abs(tone[m_][1:]).max() < 3 and "skin" in mats[m_].lower()
            if "dark" in mats[m_].lower():
                continue                                                         # the darker shade of a colour stays as it was chosen
            if plain or np.linalg.norm((mid - tone[m_]) * [0.5, 1, 1]) < 22:
                tone[m_] = mid

    # 3. which material every place of the drawing shows; dark ink is nobody's
    best, who = np.full((H, W), 1e9, np.float32), np.full((H, W), -1, np.int16)
    for m_ in range(len(mats)):
        e = np.sqrt(((picl - tone[m_].astype(np.float32)) * np.float32([0.5, 1, 1])) ** 2 @ np.ones(3, np.float32))
        w_ = e < best
        best[w_], who[w_] = e[w_], m_
    line = (picl[..., 0] < 27) & (tone[np.maximum(who, 0), 0] > picl[..., 0] + 9)
    who[empty] = -1

    # 4. a piece takes from the drawing only what is its own colour, and ink only where it is a fold inside it
    seen, sure = np.zeros(S * S, bool), np.zeros(S * S, np.float32)
    flat_out = out.reshape(-1, 3)
    k = next(iter(like["views"].values()))["k"]
    hairy = np.array(["hair" in x.lower() or "scalp" in x.lower() for x in mats])
    for m_ in range(len(mats)):
        flat_out[(M.ravel() == m_) & hit.ravel()] = cv2.cvtColor(tone[m_].reshape(1, 1, 3).astype(np.float32), cv2.COLOR_LAB2RGB).reshape(3) * 255
        if hairy[m_]:
            continue
        kin = np.linalg.norm((tone - tone[m_]) * [0.5, 1, 1], axis=1) < 12
        bare = np.array(["skin" in x.lower() for x in mats])
        kin &= bare == bare[m_]                                                 # skin and sand-coloured cloth stay apart
        own = kin[np.maximum(who, 0)] & (who >= 0) & ~line
        thin = np.ones((2 * max(1, round(0.012 * k)) + 1,) * 2, np.uint8)
        other = cv2.morphologyEx((~own & ~line).astype(np.uint8), cv2.MORPH_OPEN, thin)      # the soft rim of an ink line has the tone of leather: too thin to be a piece
        close = cv2.dilate(other, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(2, round(0.035 * k)) + 1,) * 2)) > 0
        own &= cv2.dilate(other, np.ones((3, 3), np.uint8)) == 0
        for ok, face, u, w, step in looks:
            s = np.flatnonzero((M.ravel()[ok] == m_) & (face > sure[ok]))
            if not len(s):
                continue
            y, x = np.clip((w[s] + 0.5).astype(int), 0, H - 1), np.clip((u[s] + 0.5).astype(int), 0, W - 1)
            st = step[np.minimum(y, len(step) - 1), np.minimum(x, step.shape[1] - 1)]
            st, rim_ = (st & 1) > 0, (st >= 2) & (picl[y, x, 0] < tone[m_, 0] - 4)
            inner = line | (~own & (other == 0) & (who >= 0))                      # ink with its soft rim
            s = s[~st & ~rim_ & (own[y, x] | inner[y, x] & ~close[y, x])]
            to = ok[s]
            fx, fy = np.clip(u[s], 0, W - 1.01), np.clip(w[s], 0, H - 1.01)
            x0, y0 = fx.astype(int), fy.astype(int)
            fx, fy = (fx - x0)[:, None], (fy - y0)[:, None]
            flat_out[to] = (pic[y0, x0] * (1 - fx) + pic[y0, x0 + 1] * fx) * (1 - fy) + (pic[y0 + 1, x0] * (1 - fx) + pic[y0 + 1, x0 + 1] * fx) * fy
            seen[to], sure[to] = True, face[s]
    out, seen = flat_out.reshape(S, S, 3), seen.reshape(S, S)
    plain = (cv2.cvtColor(tone[None].astype(np.float32), cv2.COLOR_LAB2RGB)[0] * 255)[M]
    marks = (np.abs(out - plain).max(2) > 16) & hit
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(marks.astype(np.uint8), connectivity=8)
    size = json.load(open(os.path.join(g.out, "pieces.json")))["pixels_a_stud"]
    crumb = (np.maximum(st_[:, cv2.CC_STAT_WIDTH], st_[:, cv2.CC_STAT_HEIGHT]) < 0.12 * size) | (st_[:, cv2.CC_STAT_AREA] < (0.03 * size) ** 2)
    on_skin = np.bincount(lab_[hit], np.array(["skin" in x.lower() for x in mats])[M[hit]], n_) > 0.5 * st_[:, cv2.CC_STAT_AREA]
    crumb |= on_skin & (np.maximum(st_[:, cv2.CC_STAT_WIDTH], st_[:, cv2.CC_STAT_HEIGHT]) < 0.3 * size)      # bare skin is calm: only a long line is a muscle
    wide, high_, full = st_[:, cv2.CC_STAT_WIDTH], st_[:, cv2.CC_STAT_HEIGHT], st_[:, cv2.CC_STAT_AREA]
    crumb |= (full > 0.55 * wide * high_) & (np.maximum(wide, high_) < 4 * np.minimum(wide, high_)) & (np.maximum(wide, high_) < 0.25 * size)      # a small block is no fold
    crumb[0] = False
    out = np.where(crumb[lab_][..., None], plain, out)                           # crumbs of shade say nothing: a clean sheet gives clean paint

    # 5. a lock of hair: the plain tone, a darker plane along one side and at the root, a light one along the ridge
    white = np.array([255, 255, 255], np.float32)
    on = np.flatnonzero(hit & hairy[M])
    on = on[np.argsort(I.ravel()[on], kind="stable")]
    for at_ in np.split(on, np.flatnonzero(np.diff(I.ravel()[on])) + 1):
        y, x = np.divmod(at_, S)
        i = int(I[y[0], x[0]]) if len(y) else 0
        if not len(y) or not hairy[M[y[0], x[0]]] or "dark" in mats[M[y[0], x[0]]].lower():
            continue
        y0, h = y.min(), y.max() - y.min() + 1
        a, b = np.full(h, 1 << 30), np.zeros(h, int)
        np.minimum.at(a, y - y0, x), np.maximum.at(b, y - y0, x)
        along, across = (y - y0) / h, (x - a[y - y0]) / np.maximum(b - a, 1)[y - y0]
        c = out[y[0], x[0]].copy()
        deep, high = c * [0.70, 0.66, 0.72], c + (white - c) * 0.26
        tip = (a + b)[-max(2, h // 12):].mean() / 2
        if h < 1.2 * (b - a).max() or abs((tip - a.min()) / max(b.max() - a.min(), 1) - 0.5) > 0.3:      # the underside, or no lock at all
            out[y, x] = deep if h >= 1.2 * (b - a).max() else c
            continue
        side = across if i % 2 else 1 - across
        cut = 0.30 + 0.10 * np.sin(along * 5 + i)
        out[y, x] = np.where(((side < cut) | (along < 0.10 + 0.05 * np.abs(across - 0.5)))[:, None], deep, c)
        ridge = (np.abs(across - 0.55 + 0.1 * (i % 2)) < 0.07 * np.sin(np.pi * np.clip((along - 0.18) / 0.5, 0, 1))) & (along > 0.18) & (along < 0.68)
        out[y[ridge], x[ridge]] = high
        seen[y, x] = True
    soft = cv2.medianBlur(np.clip(out, 0, 255).astype(np.uint8), 5)
    out = np.where(hit[..., None], soft, np.array(GROUND, np.float32))
    f = os.path.join(g.out, "rough.png")
    cv2.imwrite(f, np.clip(out + 0.5, 0, 255).astype(np.uint8)[..., ::-1])
    np.savez_compressed(os.path.join(g.out, "ids.npz"), ids=np.where(hit, I, -1).astype(np.int32))
    print(f"{(seen & hit).sum() / hit.sum():.0%} of the surface came from the drawing, the rest is each piece's plain tone; wrote {f}")


def bleed(im, on):
    import cv2
    _, near = cv2.distanceTransformWithLabels((~on).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    table = np.zeros((near.max() + 1, 3), im.dtype)
    table[near[on]] = im[on]
    return np.where(on[..., None], im, table[near])


def spots(ids):
    """The places of every piece on the sheet, as (number, rows, columns). Sorted once: looking through the whole sheet for every piece takes minutes."""
    on = np.flatnonzero(ids >= 0)
    of = ids.ravel()[on]
    o = np.argsort(of, kind="stable")
    on, of = on[o], of[o]
    for q in np.split(np.arange(len(on)), np.flatnonzero(np.diff(of)) + 1):
        if len(q) >= 200:
            yield int(of[q[0]]), *np.divmod(on[q], ids.shape[1])


def strangers(g, A, B, ids):
    """A painter likes to add a buckle or a pair of goggles where none was. In another colour than anything that was sent for that piece it is easy to tell: put back what was sent."""
    import cv2
    info = json.load(open(os.path.join(g.out, "pieces.json"), encoding="utf-8"))
    k = info["pixels_a_stud"]
    out, names, back = B.copy(), [], np.zeros(ids.shape, bool)
    if g.keep_added:
        return out, names, back
    dot = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(r * k)) + 1,) * 2)
    for i, y, x in spots(ids):
        y0, y1, x0, x1 = y.min(), y.max() + 1, x.min(), x.max() + 1
        on = ids[y0:y1, x0:x1] == i
        a, b = A[y0:y1, x0:x1], B[y0:y1, x0:x1]
        tones, many = np.unique((a[on] / [8, 5, 5]).round().astype(int), axis=0, return_counts=True)
        tones = (tones[many > 0.004 * on.sum()] * [8, 5, 5]).astype(np.float32)
        if not len(tones):
            continue
        far = np.full(on.shape, 1e9, np.float32)
        for q in tones:
            c0, c1 = q[1:] - 128, b[..., 1:] - 128                               # a darker or lighter shade of a colour lies on the same line from grey: that is shade, nothing new
            s = np.clip((c1 @ c0) / max(float(c0 @ c0), 1.0), 0.5, 1.7)
            far = np.minimum(far, np.hypot(c1[..., 0] - s * c0[0], c1[..., 1] - s * c0[1]))
        odd = ((far > 9) & (b[..., 0] > 75) & on).astype(np.uint8)
        odd = cv2.morphologyEx(odd, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        whole = cv2.morphologyEx(cv2.copyMakeBorder(odd, *[int(0.1 * k)] * 4, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, dot(0.05))
        n, lab, st, _ = cv2.connectedComponentsWithStats(whole)
        big = np.zeros(n, bool)
        big[1:] = st[1:, cv2.CC_STAT_AREA] > (0.045 * k) ** 2
        whole = cv2.dilate(big[lab].astype(np.uint8), dot(0.03))                   # with its ink outline
        c = int(0.1 * k)
        whole = whole[c:-c, c:-c]
        if whole.any():                                                         # and whatever else was drawn with it: the rim of a lens, a buckle's tongue
            near = cv2.dilate(whole, dot(0.15)) > 0
            new = ((np.abs(b - a).max(2) > 18) & on & near) | (whole > 0)
            n, lab = cv2.connectedComponents(new.astype(np.uint8))
            whole = np.isin(lab, np.setdiff1d(np.unique(lab[whole > 0]), [0]))
        whole = (whole > 0) & on
        if whole.any():
            out[y0:y1, x0:x1][whole] = a[whole]
            back[y0:y1, x0:x1] |= whole
            who = [q["piece"] for q in info["pieces"] if abs(q["x"] - x0) < 12 and abs(q["y"] - y0) < 12]
            names.append(f"{who[0] if who else f'the piece at {x0}, {y0}'} ({whole.sum() / on.sum():.0%})")
    return out, names, back


def take(g):
    import cv2
    import find_blender
    same_skip(g)
    sent = cv2.imread(os.path.join(g.out, "rough.png"))
    got = cv2.imread(g.painted)
    if sent is None or got is None:
        sys.exit("rough.png or the painted sheet is missing")
    S = sent.shape[0]
    if abs(got.shape[0] / got.shape[1] - 1) > 0.01:
        sys.exit(f"the painted sheet is {got.shape[1]} x {got.shape[0]}, not square: ask for the same aspect ratio as the sheet you sent")
    if got.shape[0] != S:
        print(f"the painter answered with {got.shape[1]} pixels, the sheet has {S}")
        got = cv2.resize(got, (S, S), interpolation=cv2.INTER_LANCZOS4 if got.shape[0] < S else cv2.INTER_AREA)
    ids = np.load(os.path.join(g.out, "ids.npz"))["ids"]
    on = ids >= 0
    grey = lambda im: cv2.GaussianBlur(np.linalg.norm(im.astype(np.float32) - GROUND[0], axis=2), (0, 0), 2)
    (dx, dy), trust = cv2.phaseCorrelate(cv2.resize(grey(sent), (1024, 1024)), cv2.resize(grey(got), (1024, 1024)), cv2.createHanningWindow((1024, 1024), cv2.CV_32F))
    dx, dy = dx * S / 1024, dy * S / 1024
    if np.hypot(dx, dy) > S / 150:
        sys.exit(f"the painted sheet lies {dx:.0f}, {dy:.0f} pixels off: the painter moved the pieces. Ask again and say that every piece stays at its place, size and outline")
    if np.hypot(dx, dy) > 0.7:
        got = cv2.warpAffine(got, np.float32([[1, 0, dx], [0, 1, dy]]), (S, S), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    inside = cv2.erode(on.astype(np.uint8), np.ones((5, 5))) > 0
    lost = inside & (np.linalg.norm(got.astype(np.float32) - GROUND[0], axis=2) < 14) & (np.linalg.norm(sent.astype(np.float32) - GROUND[0], axis=2) > 40)
    hole = cv2.dilate((lost | on & ~inside & (np.linalg.norm(got.astype(np.float32) - GROUND[0], axis=2) < 40)).astype(np.uint8), np.ones((5, 5))) > 0
    got = np.where((hole & on)[..., None], sent, got)                               # a piece the painter drew narrower than it is
    A, B = (cv2.cvtColor(x, cv2.COLOR_BGR2LAB).astype(np.float32) for x in (sent, got))
    B, added, back = strangers(g, A, B, ids)
    out = B.copy()
    if g.keep_tones > 0:
        for i, y, x in spots(ids):
            a, b = A[y, x], B[y, x]
            level = np.quantile(b[:, 0], [0.08, 0.3, 0.5, 0.7, 0.92])              # how far the painter moved this piece's dark, middle and light tones
            width = max(4.0, (level[-1] - level[0]) / 5)
            same = (np.abs(a[:, 0] - b[:, 0]) < 26) & (a[:, 0] > 60)                # only where both show the same thing: a new line or shade isn't a shifted colour
            if same.sum() < 0.05 * len(a):
                same[:] = True
            whole = np.median(a[same] - b[same], 0)
            move = []
            for q in level:
                near = np.abs(b[:, 0] - q) < width
                also = near & same
                move.append(np.median(a[also] - b[also], 0) if also.sum() > 0.25 * near.sum() else whole)
            move = np.array(move)
            step = np.maximum.accumulate(level + np.arange(5) * 1e-3)
            ink = np.clip((b[:, 0] - 35) / 45, 0, 1)                               # dark ink stays ink
            for c in range(3):
                out[y, x, c] += g.keep_tones * ink * np.interp(b[:, 0], step, move[:, c])
    out[back] = A[back]
    out = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    k = json.load(open(os.path.join(g.out, "pieces.json"), encoding="utf-8"))["pixels_a_stud"]
    line = np.zeros(on.shape, np.uint8)                                             # where one piece ends and the next begins
    line[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    line[1:] |= ids[1:] != ids[:-1]
    deep = cv2.distanceTransform(1 - line, cv2.DIST_L2, 3)
    dark = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)[..., 0] < A[..., 0] - 26
    rim = (dark & on & (deep < 0.045 * k)).astype(np.uint8)
    rim = (cv2.dilate(rim, np.ones((5, 5), np.uint8)) > 0) & on & (deep < 0.055 * k)       # the painter's outline round a piece would show as a dark seam on the model: the colour that was sent goes there
    out = np.where(rim[..., None], sent, out)
    core = on & (deep > 1.5)
    out = bleed(out, core)
    f = os.path.join(g.out, "body.png")
    cv2.imwrite(f, out)
    s = 900
    cv2.imwrite(os.path.join(g.out, "took.jpg"), np.hstack([cv2.resize(x, (s, s), interpolation=cv2.INTER_AREA) for x in (sent, got, out)]), [1, 92])
    import common
    red = common.strong_red(out[..., ::-1]) & on
    if g.calm_reds and red.any():
        out = common.calm_red(out[..., ::-1])[..., ::-1]
        cv2.imwrite(f, out)
        print(f"{red.sum() / on.sum():.2%} of the picture was a full red; now it is a little less full (--calm-reds 0 leaves it)")
    elif red.sum() > 0.0005 * on.sum():
        print(f"NOTE: {red.sum() / on.sum():.2%} of the picture is a full, clean red. Roblox's check may take it for blood: --calm-reds 1 holds it a little less full.")
    find_blender.run(os.path.abspath(__file__), "wear", os.path.abspath(f), g.skip or "-", blend=os.path.abspath(g.blend))
    print(f"moved by {dx:.1f}, {dy:.1f} pixels (put right); {lost.sum() / max(inside.sum(), 1):.1%} of the pieces came back empty; wrote {f}; the model wears it")
    if added:
        print("The painter had added something in a colour that piece never had; taken out again (--keep-added 1 leaves it in): " + ", ".join(added))
    if lost.sum() > 0.01 * inside.sum():
        print("More than one percent is empty: look at took.jpg, the painter left a piece out.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("step", choices=["lay", "rough", "take"]), a.add_argument("blend"), a.add_argument("--out", required=True), a.add_argument("--size", type=int, default=4096)
    a.add_argument("--skip", default=""), a.add_argument("--drawing"), a.add_argument("--like"), a.add_argument("--painted"), a.add_argument("--keep-tones", type=float, default=1.0), a.add_argument("--keep-added", type=int, default=0), a.add_argument("--calm-reds", type=int, default=0)
    g = a.parse_args()
    for step, need in (("rough", ("drawing", "like")), ("take", ("painted",))):
        lack = [n for n in need if g.step == step and not getattr(g, n)]
        if lack:
            sys.exit(f"{step} also needs --" + " and --".join(lack))
    {"lay": lay, "rough": rough, "take": take}[g.step](g)


if bpy is not None:
    x = sys.argv[sys.argv.index("--") + 1:]
    {"dump": lambda: dump(x[1], x[2].strip("-")), "put": lambda: put(x[1]), "wear": lambda: wear(x[1], x[2].strip("-"))}[x[0]]()
elif __name__ == "__main__":
    main()
