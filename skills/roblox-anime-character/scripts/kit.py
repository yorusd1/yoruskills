"""The shapes clothes and hair are made of. Import it in a build script that runs inside Blender:

  import sys; sys.path.insert(0, "<this folder>")
  import kit
  kit.open_file("body.blend")
  kit.put("LeftUpperArm", "sleeve", kit.tube(...), "cloth_red", (190, 40, 36))
  kit.save("character.blend")

Every shape gives points and faces and its own flat strips (UV map `flat`, in studs, as the piece lies when it is cut open and spread), so that the
painting step only has to pack them. put() makes the object: name <Part>__<piece>, one material, and a light of its own, so that few faces look round.
Axes: x to the character's left, y to its back, z up; it faces -y; one unit is one stud. Build the left side and take .mirrored() for the right.

Built this way a character stays under 10,000 triangles by itself, in clean strips of four-sided faces: a sleeve or trouser leg has about 130 to 200, a scarf 180, a
belt 80, a buckle 20, a fold 10 to 25, a lock of hair 21. Few faces look round because put() gives every edge its light. Add faces only where the outline shows them.

  blender -b --factory-startup -P kit.py -- demo demo.blend          dresses the block body: trousers, belt, boots, a jacket sleeve, 20 locks of hair
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

try:
    import bpy
except ImportError:
    bpy = None                                                                  # the shapes themselves work without Blender

A = np.asarray
ROUND = 0.075                                                                   # how round the upright edges of the body's blocks are
ANKLE = -2.66                                                                   # the lowest anything on a shin may reach: lower down its corner comes out through the sole when the foot bends
NARROWER = 0.004                                                                # how far the sides of a sleeve's or a leg's lower half stay inside the upper one's at the joint


# ---------------------------------------------------------------- the file

def linear(c):
    """A colour as one sees it (0..255 or "#rrggbb") as the numbers Blender's materials want (0..1)."""
    if isinstance(c, str):
        c = [int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    c = A(c, float)[:3] / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def empty_file():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0


def open_file(path):
    if not os.path.exists(path):
        common.fail(f"no such file: {path}")
    if path.lower().endswith((".glb", ".gltf")):                                  # what export.py wrote, to look at it beside the full one
        empty_file()
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
        bpy.context.view_layer.update()
        for o in [o for o in bpy.data.objects if o.type == "MESH"]:
            m = o.matrix_world.copy()
            o.parent = None
            o.data.transform(m)
            o.matrix_world.identity()
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection("OUTFIT" if "__" in o.name else "BODY").objects.link(o)
        return
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    bpy.context.preferences.filepaths.save_version = 0


def save(path):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)


def body_kind():
    """blocky or muscular: the word body.py left in the file; without it, by the trunk's shape. A block is as broad at the waist as at the chest."""
    said = bpy.context.scene.get("body")
    if said in ("blocky", "muscular"):
        return said
    o = bpy.data.objects.get("UpperTorso") or bpy.data.objects.get("Torso")
    if not o or o.type != "MESH":
        return "blocky"
    V = A([o.matrix_world @ v.co for v in o.data.vertices])
    wide = [np.ptp(V[np.abs(V[:, 2] - z) < 0.25, 0]) if (np.abs(V[:, 2] - z) < 0.25).any() else 0 for z in (-0.45, 0.55)]
    return "muscular" if 0 < wide[0] < wide[1] - 0.1 else "blocky"


def collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def material(name, colour=None):
    """The material of that name; made when there is none. colour as one sees it: (190, 40, 36) or "#be2824"."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        if m.node_tree is None:
            m.use_nodes = True
        colour = (178, 178, 178) if colour is None else colour
    if colour is not None:
        c = (*linear(colour), 1.0)
        m.diffuse_color = c
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value = c
                n.inputs["Roughness"].default_value = 1.0
        m.use_backface_culling = True                                            # Roblox draws one side of a face
    return m


def put(part, piece, shape, cloth, colour=None, sharp=50, where="OUTFIT"):
    """Puts a shape into the file as the object <part>__<piece>. part: the body part it moves with. cloth: the material's name. sharp: edges that turn by more
    degrees than this stay hard, all others look round (0: every face flat). An older object of the same name is replaced."""
    name = f"{part}__{piece}" if piece else part
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.meshes.remove(old.data)
    me = bpy.data.meshes.new(name)
    F = [f[:3] if f[3] < 0 else f for f in shape.F.tolist()]
    me.from_pydata(shape.V.tolist(), [], F)
    if len(me.polygons) != len(F):
        common.fail(f"{name}: Blender did not take every face of this shape")
    uv = np.concatenate([u[:3] if f[3] < 0 else u for f, u in zip(shape.F, shape.UV)]) if len(F) else np.zeros((0, 2))
    me.uv_layers.new(name="flat").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.attributes.new("strip", "INT", "FACE").data.foreach_set("value", shape.I.astype(np.int32))
    me["strips"] = ",".join(shape.names)
    me.materials.append(material(cloth, colour))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set((shade(shape, sharp) if shape.N is None else shape.N)[shape.F >= 0].tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    collection(where).objects.link(ob)
    if shape.shin is not None:
        _pull_up(part.replace("Foot", "LowerLeg"), shape.shin + 0.02)
    return ob


def _pull_up(part, z):
    """Lets the lower end of a bare limb stop at the height z, inside its clothes."""
    o = bpy.data.objects.get(part)
    if o is None or o.type != "MESH":
        return
    V = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    up = z - o.matrix_world.translation.z
    low, q = V[:, 2].min(), V[:, 2] < up
    V[q, 2] = up + (V[q, 2] - low) * 0.15
    o.data.vertices.foreach_set("co", V.ravel())
    o.data.update()


def pieces(*where):
    """The mesh objects of BODY and OUTFIT, or of the collections named."""
    out = []
    for w in where or ("BODY", "OUTFIT"):
        c = bpy.data.collections.get(w)
        out += [o for o in c.all_objects if o.type == "MESH"] if c else []
    return sorted(out, key=lambda o: o.name)


def joints(places):
    """An empty at every joint, named joint_<name>."""
    for n, at in places.items():
        o = bpy.data.objects.get("joint_" + n) or bpy.data.objects.new("joint_" + n, None)
        o.location, o.empty_display_size = at, 0.15
        if not o.users_collection:
            collection("BODY").objects.link(o)


# ---------------------------------------------------------------- a shape

class Shape:
    """Points V (n, 3), faces F (m, 4; the fourth is -1 in a triangle), a flat picture place for every face corner UV (m, 4, 2) in studs, and the number of the
    flat strip each face lies in. Faces turn against the clock seen from outside. Shapes add up: a + b is one piece whose strips lie side by side.
    N (m, 4, 3): a normal for every corner, when the shape brings its own; else put() works them out. shin: how low the shin goes that ends inside it (shoe())."""
    shin = None

    def _with(self, shin):
        self.shin = shin
        return self

    def __init__(self, V, F, UV, I=None, names=("side",), N=None):
        self.V, self.F, self.UV, self.N = A(V, float), A(F, int), A(UV, float), N
        self.I, self.names = np.zeros(len(self.F), int) if I is None else A(I, int), list(names)

    def __add__(self, o):
        if isinstance(o, int):                                                       # a + 0: nothing to add
            return self
        gap = self.UV[..., 0].max() + 0.06 - o.UV[..., 0].min() if len(self.F) else 0
        F = np.where(o.F < 0, -1, o.F + len(self.V))
        N = None if self.N is None and o.N is None else np.concatenate([shade(q) if q.N is None else q.N for q in (self, o)])
        return Shape(np.vstack([self.V, o.V]), np.vstack([self.F, F]), np.concatenate([self.UV, o.UV + [gap, 0]]), np.r_[self.I, o.I + len(self.names)], self.names + o.names, N)._with(
            self.shin if self.shin is not None else o.shin)

    def __radd__(self, o):
        return self if o == 0 else o + self                                      # so that sum([...]) works

    def moved(self, f):
        """The same shape with its points put through f (points in, points out)."""
        return Shape(f(self.V.copy()), self.F, self.UV, self.I, self.names)._with(self.shin)

    def mirrored(self):
        """The same shape on the body's other side. It keeps its flat strips: sheet.py gives both sides one painted picture."""
        order = np.where(self.F[:, 3:] < 0, [0, 2, 1, 3], [0, 3, 2, 1])          # the first corner stays first: so each four-sided face folds along the same line as its twin
        turn = lambda q: np.take_along_axis(q, order[..., None], 1)
        return Shape(self.V * [-1, 1, 1], np.take_along_axis(self.F, order, 1), turn(self.UV), self.I, self.names, None if self.N is None else turn(self.N) * [-1, 1, 1])._with(self.shin)


    def cut(self, low=None, high=None):
        """What lies between two heights. The cut edges stay open: see tight() for one that is rolled in."""
        N = shade(self) if self.N is None else self.N
        X = np.concatenate([self.V[self.F], self.UV, N], 2)                      # every corner with all that hangs on it: its place, its flat place, its normal
        rows, strips = [], []
        for x, f, i in zip(X, self.F, self.I):
            p = x[f >= 0]
            for edge, way in ((low, 1), (high, -1)):
                if edge is None or not len(p):
                    continue
                d, q = (p[:, 2] - edge) * way, []
                for k in range(len(p)):
                    m = (k + 1) % len(p)
                    if d[k] >= 0:
                        q.append(p[k])
                    if d[k] * d[m] < 0:
                        u, v = (k, m) if d[k] < 0 else (m, k)                    # always from the same end, so that both faces at an edge get the same point
                        q.append(p[u] + (p[v] - p[u]) * (d[u] / (d[u] - d[v])))
                p = A(q).reshape(-1, X.shape[2])
            for j in range(1, len(p) - 1, 2):                                    # five corners become a face with four and one with three
                r = p[[0, j, j + 1, min(j + 2, len(p) - 1)]]
                rows.append((r, j + 2 < len(p)))
                strips.append(i)
        if not rows:
            return Shape(np.zeros((0, 3)), np.zeros((0, 4)), np.zeros((0, 4, 2)), None, self.names)
        X, F = np.stack([r for r, _ in rows]), np.arange(4 * len(rows)).reshape(-1, 4)
        F[[not four for _, four in rows], 3] = -1
        return tidy(Shape(X[..., :3].reshape(-1, 3), F, X[..., 3:5], A(strips, int), self.names, X[..., 5:]))


def shade(s, sharp=50):
    """A normal for every face corner: the mean of the faces round its point that turn by less than `sharp` degrees, the large ones counting most. A flat side stays
    flat and the narrow face along its edge reads as a round one: four times fewer faces for the same look."""
    V, F = s.V, s.F
    W = np.where(F[:, 3:] < 0, np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]))
    f, k = np.nonzero(F >= 0)
    o = np.argsort(F[f, k], kind="stable")
    f, k, v = f[o], k[o], F[f[o], k[o]]
    many = np.bincount(v, minlength=len(V))
    m, first = many[v], (np.cumsum(many) - many)[v]
    i = np.repeat(np.arange(len(v)), m)                                          # every corner with every face at the same point
    j = np.repeat(first, m) + np.arange(len(i)) - np.repeat(np.cumsum(m) - m, m)
    n = unit(W)
    w = W[f[j]] * ((n[f[i]] * n[f[j]]).sum(1) > np.cos(np.radians(sharp)))[:, None]
    N = np.zeros(F.shape + (3,))
    N[f, k] = unit(np.stack([np.bincount(i, w[:, x], len(v)) for x in range(3)], 1) + 1e-9 * W[f])
    return N


def skin(P, uv, closed=False, name="side"):
    """Faces between rows of points. P (rows, columns, 3): rows run upward and columns to the right, seen from outside. uv (rows, columns, 2), one column more when closed."""
    P, uv = A(P, float), A(uv, float)
    r, c = P.shape[:2]
    j = np.arange(c if closed else c - 1)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(r - 1), j, indexing="ij")]
    k = (j + 1) % c
    F = np.stack([i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j], 1)
    UV = np.stack([uv[i, j], uv[i, j + 1], uv[i + 1, j + 1], uv[i + 1, j]], 1)
    return tidy(Shape(P.reshape(-1, 3), F, UV, names=(name,)))


def tidy(s, eps=1e-5):
    """Points on the same spot become one, faces without a surface go, four corners with two on one spot become three."""
    _, first, back = np.unique(np.round(s.V / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = np.where(s.F < 0, -1, back.reshape(-1)[s.F])
    UV = s.UV.copy() if s.N is None else np.concatenate([s.UV, s.N], 2)
    for a, b in ((3, 0), (0, 1), (1, 2), (2, 3)):                               # one side of the four has no length: close up
        q = (F[:, 3] >= 0) & (F[:, a] == F[:, b])
        if q.any():
            o = [x for x in range(4) if x != b]
            F[q], UV[q] = np.c_[F[q][:, o], np.full(q.sum(), -1)], np.concatenate([UV[q][:, o], UV[q][:, o[-1:]]], 1)
    x = s.V[first]
    n = np.cross(x[F[:, 1]] - x[F[:, 0]], x[F[:, 2]] - x[F[:, 0]]) + np.where(F[:, 3:] < 0, 0, np.cross(x[F[:, 2]] - x[F[:, 0]], x[F[:, 3]] - x[F[:, 0]]))
    ok = (np.linalg.norm(n, axis=1) > 1e-10) & (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, UV, I = F[ok], UV[ok], s.I[ok]
    used, F2 = np.unique(F, return_inverse=True)
    F2 = F2.reshape(F.shape)
    if len(used) and used[0] < 0:
        used, F2 = used[1:], F2 - 1
    return Shape(x[used], F2, UV[..., :2], I, s.names, None if s.N is None else UV[..., 2:])


def cap(ring, up=1, name="end", dome=0.0):
    """Closes a ring of points (columns to the right seen from outside, as in skin). up: +1 faces up, -1 faces down. dome: how far its middle stands out."""
    R = A(ring, float)
    n = len(R)
    V = np.vstack([R, (R.mean(0) + [0, 0, dome * up])[None]])
    i = np.arange(n) if dome else np.arange(1, n - 1)
    F = np.stack([i, (i + 1) % n, np.full(len(i), n if dome else 0), np.full(len(i), -1)], 1)
    F = F if up > 0 else F[:, [1, 0, 2, 3]]
    flat = V[:, :2] * [1, 1 if up > 0 else -1]
    return tidy(Shape(V, F, flat[np.where(F < 0, F[:, 2:3], F)], names=(name,)))


# ---------------------------------------------------------------- round a limb

def box_of(limb):
    """(middle x, middle y, half the width, half the depth) of a body part by name, or the four numbers as they are."""
    if not isinstance(limb, str):
        return tuple(limb)
    for rig in common.RIGS.values():
        for n, _, _, _, mid, size in rig:
            if n == limb:
                return mid[0], mid[1], size[0] / 2, size[1] / 2
    common.fail(f"no body part called {limb}")


def _corner(limb, corner):
    """How round the upright edges are at the block itself (the distance from it comes on top). None: as round as the body is there, so that no edge of it comes through."""
    return corner if corner is not None else 0.26 if limb == "Head" else ROUND


def section(a, b, r, seam=(0, 1), corner=2, side=1):
    """A rectangle 2a wide and 2b deep with round corners, once round against the clock seen from above, starting in the middle of the side `seam` looks at.
    corner: faces in each round corner; side: faces along each side (1: only the seam's side is parted, that makes 13 in all)."""
    r = min(r, a * 0.98, b * 0.98)
    t = np.linspace(0, np.pi / 2, corner + 1)
    pts, turns = [], ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180))
    at = lambda i, q: np.stack([turns[i][0] * (a - r) + r * np.cos(q + np.radians(turns[i][2])), turns[i][1] * (b - r) + r * np.sin(q + np.radians(turns[i][2]))], -1)
    s = A(seam, float)
    for i, way in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        arc, nxt = at(i, t), at((i + 1) % 4, np.zeros(1))
        n = side + (side % 2 and way @ s > 0.5)
        pts += [arc, arc[-1] + (nxt - arc[-1]) * (np.arange(1, n) / n)[:, None]]
    p = np.vstack(pts)
    return np.roll(p, -int(np.argmax(p @ s - 0.001 * np.abs(p @ [-s[1], s[0]]))), 0)


def few(x, Y, eps=0.008):
    """Which of the places x a line really needs: those that a straight line between their neighbours would miss by more than eps."""
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a > 1:
            t = ((x[a + 1:b] - x[a]) / (x[b] - x[a]))[:, None]
            d = np.abs(Y[a + 1:b] - Y[a] - t * (Y[b] - Y[a])).max(1)
            m = a + 1 + int(d.argmax())
            if d.max() > eps:
                keep.add(m)
                todo += [(a, m), (m, b)]
    return sorted(keep)


def best(x, Y, n):
    """The n of the places x, first and last among them, between which straight lines come closest to the whole line."""
    m = len(x)
    cost = np.full((m, m), np.inf)
    for a in range(m - 1):
        for b in range(a + 1, m):
            t = ((x[a:b + 1] - x[a]) / (x[b] - x[a]))[:, None]
            cost[a, b] = ((Y[a:b + 1] - Y[a] - t * (Y[b] - Y[a])) ** 2).sum()
    got, back, way = cost[0], [], [m - 1]
    for _ in range(min(n, m) - 2):
        total = got[:, None] + cost
        back.append(total.argmin(0))
        got = total.min(0)
    for q in back[::-1]:
        way.append(int(q[way[-1]]))
    return [0] + way[::-1]


def curve(x, y, q, soft=True):
    """Values at q on a line through (x, y): soft, but never past the numbers given (or straight from one to the next)."""
    x, y, q = A(x, float), A(y, float), A(q, float)
    if len(x) < 3 or not soft:
        return np.interp(q, x, y)
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros(len(x))
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    ok = d[:-1] * d[1:] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(ok, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(h) - 1)
    t = ((q - x[i]) / h[i]).clip(0, 1)
    return y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h[i] * t * t * (1 - t)


def lengths(R, ax):
    """How far along its lines (ax 1: across, 0: up) each point of a grid lies, taken from the longest line."""
    d = np.linalg.norm(np.diff(R, axis=ax), axis=2)
    d = d[np.argmax(d.sum(1))] if ax == 1 else d.max(1)
    return np.r_[0, np.cumsum(d)]


def strip(R, closed=False, name="side"):
    """A grid of points as one flat strip."""
    G = np.concatenate([R, R[:, :1]], 1) if closed else R
    return skin(R, np.stack(np.meshgrid(lengths(G, 1), lengths(G, 0)), -1), closed, name)


def tube(limb, rows, wall=0.035, top="open", bottom="open", inside=0.2, corner=None, step=None, soft=True, round=2, side=1, start=None, end=None):
    """Cloth round a limb, a block with round corners: sleeve, trouser leg, boot shaft, jacket, skirt. 13 faces round and as few rows as its outline needs.

    limb: a body part's name, or (x, y, half width, half depth). rows: (height, off) or (height, off at the sides, in front, behind): how far the cloth stands off
    the block there. Between the rows it runs softly (soft=False: straight). wall: the cloth's thickness at an edge.
    The trained body stands out further than the block: add 0.11 in front of the chest, 0.05 behind it, 0.06 round the upper arm; views.py --holes tells what is missing.
    corner: how round its upright edges are at the block, None: like the body's own. More looks softer, but then the body's edges need more distance (0.2 wants 0.05).
    top, bottom: "open" (a thick edge and an inner side, `inside` deep, closed there), "closed", "plain" (nothing: the edge lies under something), or for the top
    "joint": a round head that reaches up into the piece above and turns with the joint, so that a bent elbow, knee or hip stays closed. End the piece above right at
    the joint and keep the sides of this one 0.004 inside its sides (halves(), sleeves() and trousers() do both). Folds: lay them on with folds(). For a shape of your own put more points in: step (rows at even steps), side and round (faces along a side, in a corner).
    start, end: only from one direction to another, in degrees (0 in front, 90 at its left, 180 behind): an open jacket, a coat tail, a cape. Closed all round."""
    (x, y, a, b), corner = box_of(limb), _corner(limb, corner)
    q = A([(r[0], r[1], r[1], r[1]) if len(r) == 2 else r for r in sorted(rows)], float)
    zs = np.unique(np.concatenate([np.linspace(u, v, max(int(np.round((v - u) / (step or 0.02))), 1) + 1) for u, v in zip(q[:-1, 0], q[1:, 0])]))
    off = lambda z: np.stack([curve(q[:, 0], q[:, i], z, soft) for i in (1, 2, 3)], -1)
    zs = zs if step else zs[few(zs, off(zs))]
    seam = (-np.sign(x), 0) if abs(x) > 0.05 else (0, 1)

    def ring(z, d=0.0, lift=0.0, slim=0.0, flat=1.0):
        """Once round at the height z, d further out. lift: moved up by so much; slim, flat: narrower, less deep."""
        s, f, k = off(z)
        w, h, m = a + s + d - slim, (b + (f + k) / 2 + d) * flat, (k - f) / 2
        p = section(max(w, 0.01), max(h, 0.004), max(corner + (s + f) / 2 + d, 0.02), seam, round, side)
        return np.c_[p + [x, y + m], np.full(len(p), z + lift)]
    if start is not None:
        return _part_of_tube(ring, zs, wall, start, end)
    body, extra = [ring(z) for z in zs], []
    for up, how in ((-1, bottom), (1, top)):
        z = zs[-1] if up > 0 else zs[0]
        if how == "open":
            edge = [ring(z, -wall / 2, up * wall / 2), ring(z, -wall)]
            deep = z - up * np.linspace(0, min(inside, np.ptp(zs) * 0.9), 9)
            deep = [ring(u, -wall) for u in deep[few(deep, off(deep), wall * 0.4)][1:]]
            body = body + edge if up > 0 else edge[::-1] + body
            extra += [strip(np.stack(edge[-1:] + deep if up > 0 else deep[::-1] + edge[-1:]), True, "inside"), cap(deep[-1], up, "lid")]
        elif how == "closed":
            extra.append(cap(body[-1] if up > 0 else body[0], up, "top" if up > 0 else "under"))
        elif how == "joint" and up > 0:
            R = b + off(z)[1:].mean() - 0.006
            head = [ring(z)] + [ring(z, 0, R * np.sin(v), 0.026 * np.sin(v), np.cos(v)) for v in np.radians([34, 72])]
            extra += [strip(np.stack(head), True, "joint"), cap(head[-1], 1, "end")]
    return tidy(sum(extra, strip(np.stack(body), True)))


def _part_of_tube(ring, zs, wall, start, end):
    """The piece of a tube between two directions, with its own thickness and closed all round. Its columns are those of the whole tube, so that pieces fit over one another."""
    if not 5 < end - start < 356:
        common.fail("start and end want 5 to 356 degrees between them")

    def four(z, d):
        """The ring four times round, with the direction and the way along it for every point."""
        p = ring(z, d)
        m, h = (p.min(0) + p.max(0)) / 2, np.ptp(p, axis=0) / 2
        g = np.degrees(np.unwrap(np.arctan2((p[:, 0] - m[0]) / h[0], -(p[:, 1] - m[1]) / h[1])))
        p, g = np.vstack([p, p, p, p]), np.r_[g - 720, g - 360, g, g + 360]
        return p, g, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    g = four(zs[len(zs) // 2], 0)[1]
    mine = np.nonzero((g > start + 4) & (g < end - 4))[0]

    def part(z, d):
        p, g, at = four(z, d)
        first, last = np.interp(start, g, at), np.interp(end, g, at)
        u = np.r_[first, at[mine].clip(first, last), last]
        return np.stack([np.interp(u, at, p[:, j]) for j in range(3)], 1)
    O, I = np.stack([part(z, 0) for z in zs]), np.stack([part(z, -wall) for z in zs])
    half = lambda p, q, way: (p + q) / 2 + A(way) * wall / 2
    out = strip(np.concatenate([I[:1], half(I[:1], O[:1], [0, 0, -1]), O, half(I[-1:], O[-1:], [0, 0, 1]), I[-1:]]))
    for p, q, c, d in ((I, O, 0, 1), (O, I, -1, -2)):                            # the two upright edges
        way = O[:, c] - O[:, d]
        m = half(I[:, c], O[:, c], way / np.linalg.norm(way, axis=1, keepdims=True))
        out = out + strip(np.stack([p[:, c], m, q[:, c]], 1), name="edge")
    return tidy(out + strip(I[:, ::-1], name="inside"))


def hips():
    """The round head of the hips that stands up into the trunk, read off the body: (height, half width, half depth) from below."""
    o = bpy.data.objects.get("LowerTorso")
    p = np.array([o.matrix_world @ v.co for v in o.data.vertices]) if o and o.type == "MESH" else np.zeros((0, 3))
    p = p[p[:, 2] > -0.605] if len(p) else p
    zs = np.unique(np.round(p[:, 2], 3)) if len(p) else []
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 0.02]
    return [(z, *np.abs(p[np.abs(p[:, 2] - z) < 0.012][:, :2]).max(0)) for z in zs]


def slim(rows=None):
    """Is the waist slimmer than the block, as on the muscular body?"""
    rows = hips() if rows is None else rows
    return len(rows) > 1 and rows[0][1] < 0.957


def waist(off=0.012):
    """The hips' round head, a hair larger than the bare one: cloth over the waist, inside the jacket. It turns with the waist, so that no strip of skin opens over the belt.
    0 (nothing to add) on the muscular body: its waist is slimmer than the block and its own belly closes there."""
    rows = hips()
    if len(rows) < 2 or slim(rows):
        return 0                                                              # shape + 0 is the shape itself
    rings = [np.c_[section(a + off, b + off, ROUND, (0, 1), 1, 1), np.full(9, z + off * i / (len(rows) - 1))] for i, (z, a, b) in enumerate(rows)]
    return strip(np.stack(rings), True, "joint") + cap(rings[-1], 1, "end")


def four(row):
    """A row with its three distances written out: (height, sides, front, behind)."""
    return (row[0], row[1], row[1], row[1]) if len(row) == 2 else tuple(row)


def halves(rows, joint, above=None, gap=NARROWER):
    """A limb's rows cut at a joint, for two pieces: (above, below), each with its row right at the joint. When the joint bends, the flat sides of the two slide over each
    other for half a stud. Where they lie in one plane there, a game flickers between them. So from the joint on, as long as the sides hardly change, both run dead straight,
    the lower one a hair (gap) inside. Front and back stay as asked. above: the upper piece's rows, when it is another garment part with rows of its own, as a seat."""
    r = sorted(four(x) for x in rows)
    here = tuple(float(np.interp(joint, [x[0] for x in r], [x[i] for x in r])) for i in (1, 2, 3))
    up = sorted(four(x) for x in above) if above else [(joint, *here)] + [x for x in r if x[0] > joint + 0.02]
    low, side = [x for x in r if x[0] < joint - 0.02] + [(joint, *here)], up[0][1]

    def level(part, to):
        out, same = [], True
        for z, s, f, k in part:
            same = same and abs(s - side) < 0.016
            out.append((z, to if same else s, f, k))
        return out
    return level(up, side), level(low[::-1], side - gap)[::-1]


def sleeves(rows, wall=0.035, top="closed", bottom="open", **more):
    """A pair of sleeves cut for the elbow. rows: (height, off ...) of one arm from the shoulder (1.0) to the cuff (-0.7 at the most); a short sleeve ends above the elbow
    (0.014). Gives {body part: shape} for put()."""
    elbow = 0.014
    if min(x[0] for x in rows) > elbow - 0.03:
        out = {"LeftUpperArm": tube("LeftUpperArm", rows, wall, top, bottom, **more)}
    else:
        up, low = halves(rows, elbow)
        out = {"LeftUpperArm": tube("LeftUpperArm", up, wall, top, "closed", **more), "LeftLowerArm": tube("LeftLowerArm", low, wall, "joint", bottom, **more)}
    return {**out, **{n.replace("Left", "Right"): s.mirrored() for n, s in out.items()}}


def trousers(rows, seat=None, wall=0.035, **more):
    """A pair of trousers cut for the joints. rows: (height, off ...) of one leg from the hip (-1.0) to the hem. Gives {body part: shape} for put().
    seat: the rows of the part on the hips. Left out, it ends under a belt whose upper edge lies at -0.63; on the muscular body it lies over the waistband, edge at -0.50."""
    seat = seat or (((-0.50, -0.065, 0.02, 0.02), (-0.535, -0.047, 0.034, 0.034), (-0.70, -0.03, 0.04, 0.04), (-0.745, -0.01, 0.03, 0.03), (-1.0, 0.04, 0.04, 0.04)) if slim() else
                    ((-0.59, 0.0), (-0.70, 0.03), (-1.0, 0.04)))
    hip, knee, low = -1.0, -1.87, min(x[0] for x in rows)
    long = low < knee - 0.03
    seat, leg = halves(rows, hip, seat, NARROWER + 0.001)                        # the block of the thigh is 0.001 broader than that of the hips
    seat[0] = (min(seat[0][0], -1.008), *seat[0][1:])                            # a hair below the bare hips, or skin flickers through the seat from below
    thigh, shin = halves(leg, knee) if long else (leg, None)
    out = {"LowerTorso": tube("LowerTorso", seat, wall, "closed", "closed", **more) + waist(),
           "LeftUpperLeg": tube("LeftUpperLeg", thigh, wall, "joint", "closed" if long else "open", **more)}
    if long:
        out["LeftLowerLeg"] = tube("LeftLowerLeg", shin, wall, "joint", "open", **more)
    for n in list(out):
        if n.startswith("Left"):
            out[n.replace("Left", "Right")] = out[n].mirrored()
    return out


def bare(part):
    """The body part itself, read back out of the file as a shape."""
    o = bpy.data.objects.get(part)
    if o is None or o.type != "MESH":
        common.fail(f"there is no body part {part} in this file: open it with run.py ... --open body.blend")
    me, many = o.data, len(o.data.polygons)
    first, n, strips = np.empty(many, int), np.empty(many, int), np.zeros(many, int)
    me.polygons.foreach_get("loop_start", first)
    me.polygons.foreach_get("loop_total", n)
    if "strip" in me.attributes:
        me.attributes["strip"].data.foreach_get("value", strips)
    at = np.where(np.arange(4) < n[:, None], first[:, None] + np.arange(4), first[:, None])
    of, uv = np.empty(len(me.loops), int), np.empty(len(me.loops) * 2)
    me.loops.foreach_get("vertex_index", of)
    me.uv_layers[0].data.foreach_get("uv", uv)
    F = of[at]
    F[n < 4, 3] = -1
    N = A([v.vector for v in me.corner_normals])
    return Shape(A([o.matrix_world @ v.co for v in me.vertices]), F, uv.reshape(-1, 2)[at], strips, str(me.get("strips", "side")).split(","), N[at])


def tight(part, off=0.02, low=None, high=None, bridge=2):
    """Tight cloth, for put(): the body part's own skin, `off` further out, so that the muscles read through it. (A tube() is measured from the block and buries them.)
    low, high: the heights where it ends, with a rolled edge there; left out, it goes as far as the body part. The round head in a joint comes along, so it bends as the
    bare body does. bridge: how much it spans the grooves, as stretched cloth does (0: it follows every one)."""
    s = bare(part)
    V, F = s.V.copy(), s.F
    X = V[np.where(F < 0, F[:, 2:3], F)]
    W = np.cross(X[:, 2] - X[:, 0], X[:, 3] - X[:, 1])
    n, (f, k) = unit(W), np.nonzero(F >= 0)
    out = np.zeros_like(V)
    np.add.at(out, F[f, k], W[f])
    out = unit(out)
    least = np.ones(len(V))
    np.minimum.at(least, F[f, k], (out[F[f, k]] * n[f]).sum(1))                 # at an edge a point goes further, so that both sides move out by `off`
    a, b = F[f, k], F[f, np.where(k + 1 < (F >= 0).sum(1)[f], k + 1, 0)]
    a, b = np.r_[a, b], np.r_[b, a]
    many = np.bincount(a, minlength=len(V)).clip(1)
    for _ in range(bridge):
        mean = np.stack([np.bincount(a, V[b, i], len(V)) for i in range(3)], 1) / many[:, None]
        V += out * (((mean - V) * out).sum(1).clip(0) * 0.5)[:, None]            # only outward: what lies in a groove comes up
    soft = Shape(V + out * (off / least.clip(0.6))[:, None], F, s.UV, s.I, s.names)
    soft.N = unit(s.N + shade(soft, 70)) if bridge else s.N                       # the light on it is calmer than on the skin
    s = soft.cut(low, high)
    (x, y), hems = box_of(part)[:2], 0
    for z, up in ((low, -1), (high, 1)):
        q = np.nonzero(np.abs(s.V[:, 2] - z) < 1e-6)[0] if z is not None else []
        if len(q) < 4:
            continue
        p = s.V[q][:, :2] - [x, y]
        p = p[np.argsort(np.arctan2(p[:, 0], -p[:, 1]))]
        ring = lambda d, lift: np.c_[p * (1 - d / np.linalg.norm(p, axis=1, keepdims=True)) + [x, y], np.full(len(p), z + up * lift)]
        R = [ring(0, 0), ring(off * 0.4, off * 0.5), ring(off + 0.012, 0)]
        hems = hems + strip(np.stack(R if up > 0 else R[::-1]), True, "hem")
    return s + hems


def shirt(sleeve=0.30, hem=None, off=0.02, **more):
    """A tight shirt for the muscular body, both rigs. sleeve: the height its sleeves end at (0.30 short, -0.60 long, None: no sleeves). hem: where the shirt ends; left out,
    it goes down inside the trousers. Gives {body part: shape} for put()."""
    r15 = bpy.data.objects.get("UpperTorso") is not None
    out = {"UpperTorso": tight("UpperTorso", off, hem, **more)} if r15 else {"Torso": tight("Torso", off, -0.50 if hem is None else hem, **more)}
    if sleeve is not None:
        elbow = 0.014
        arm = {"LeftUpperArm": tight("LeftUpperArm", off, sleeve if sleeve > elbow + 0.03 else None, **more)} if r15 else {"Left Arm": tight("Left Arm", off, sleeve, **more)}
        if r15 and sleeve <= elbow + 0.03:
            arm["LeftLowerArm"] = tight("LeftLowerArm", off, sleeve, **more)
        out.update({**arm, **{n.replace("Left", "Right"): s.mirrored() for n, s in arm.items()}})
    return out


def shoe(rows=((-2.93, 0.03, 0.12, 0.03), (-2.82, 0.03, 0.11, 0.03), (-2.62, 0.035, 0.05, 0.035)), shin=0.02, **more):
    """The left shoe, or the foot of a boot, for "LeftFoot". A round head comes out of its top and turns inside what comes down the shin, as in an elbow: without it a bent
    foot opens a gap over the heel. rows as for tube(); the ones given here are a plain low shoe whose upper edge goes over the end of the shaft.
    shin: how far the shaft or the trouser leg stands off the shin there. Let that one end at ANKLE (-2.66), never lower, or its corner comes out through the sole.
    put() lets the bare shin end in there too."""
    x, y, a, b = box_of("LeftLowerLeg")
    a, b = a + shin - 0.012, b + shin - 0.012
    head = [np.c_[section(a - 0.075 * np.sin(v), b * np.cos(v), ROUND, (-1, 0), 1, 1) + [x, y], np.full(9, -2.797 + b * np.sin(v))] for v in np.radians([15, 44, 72])]      # narrower toward its top: a foot also rolls
    return (tube("LeftFoot", rows, top="closed", bottom="closed", **more) + strip(np.stack(head), True, "joint") + cap(head[-1], 1, "end"))._with(ANKLE)


def hip_split(rows, wall=0.035, front=100, lap=14, limb="LowerTorso", opening=0, **more):
    """A skirt or a coat's lower half, cut so that a kick takes only its front along: the back and the sides stay with the hips, the front left and right ride on the
    thighs. They lie over one another by `lap` degrees and start under the belt. opening: degrees left open in front, as in a coat.
    rows as in tube(), the top one 0.1 to 0.2 above the belt's lower edge. Gives {body part: shape} for put()."""
    under = [(r[0], *(v - 0.014 for v in r[1:])) for r in rows]                  # the front lies a little lower than the back where they overlap
    left = tube(limb, under, wall, start=opening / 2, end=front + lap / 2, **more)
    return {"LowerTorso": tube(limb, rows, wall, start=front - lap / 2, end=360 - front + lap / 2, **more), "LeftUpperLeg": left, "RightUpperLeg": left.mirrored()}


def at(limb, around, z, off=0.0, corner=None):
    """A place on a body part's block. around: degrees, 0 in front, 90 at its left, 180 behind, 270 at its right."""
    (x, y, a, b), corner = box_of(limb), _corner(limb, corner)
    p = section(a + off, b + off, corner + off, (0, -1), 6, 40)
    g = np.degrees(np.unwrap(np.arctan2(p[:, 0] / (a + off), -p[:, 1] / (b + off))))
    p, g = np.vstack([p, p[:1]]), np.r_[g, g[0] + 360]
    return A([x + np.interp(around % 360, g, p[:, 0]), y + np.interp(around % 360, g, p[:, 1]), z])


def loop(limb, z, off=0.0, tilt=0.0, corner=None, high=None):
    """A closed line round a body part, for a belt or a cuff: the same 13 columns as a tube there. tilt: how much lower it hangs in front.
    It follows the plain block. high: the height of the band that is to lie on it. With it the line follows what is really there, the muscles and every piece put on so
    far: for a belt, a wrap or a bracer on the muscular body, which would stand off at the corners. So put those on last."""
    (x, y, a, b), corner = box_of(limb), _corner(limb, corner)
    p = section(a + off, b + off, corner + off, (-np.sign(x), 0) if abs(x) > 0.05 else (0, 1))
    far = reach(limb, z, high) if high else None
    if far is not None:
        turn, n = np.linspace(0, 2 * np.pi, len(far), endpoint=False), len(p)
        g, need = np.arctan2(p[:, 0], -p[:, 1]) % (2 * np.pi), lambda t: np.interp(t % (2 * np.pi), np.r_[turn, 2 * np.pi], np.r_[far, far[0]]) + off
        r = need(g)
        for _ in range(4):                                                      # the straight line between two of its points must clear what bulges in between
            more = np.zeros(n)
            for i in range(n):
                j = (i + 1) % n
                u, v = [r[k] * A([np.sin(g[k]), -np.cos(g[k])]) for k in (i, j)]
                q = u + (v - u) * np.linspace(0, 1, 9)[1:-1, None]
                short = max(0.0, (need(np.arctan2(q[:, 0], -q[:, 1])) - np.linalg.norm(q, axis=1)).max())
                more[[i, j]] = np.maximum(more[[i, j]], short)
            r += more
        p = np.c_[np.sin(g), -np.cos(g)] * r[:, None]
    return np.c_[p + [x, y], z + tilt * p[:, 1] / (b + off)]


def reach(limb, z, high, n=120):
    """How far the body part and all it wears so far stand out from its middle, between two heights: n distances, from the front round by its left. None when nothing is there."""
    x, y = box_of(limb)[:2]
    on = ("UpperTorso", "LowerTorso") if limb in ("UpperTorso", "LowerTorso") else (limb,)
    far = np.zeros(n)
    for o in pieces() if bpy else []:
        if o.name.split("__")[0] not in on:
            continue
        o.data.calc_loop_triangles()
        P = A([o.matrix_world @ v.co for v in o.data.vertices])[A([t.vertices for t in o.data.loop_triangles], int).reshape(-1, 3)]
        for h in np.linspace(z - high / 2, z + high / 2, 7):
            d = P[..., 2] - h
            up = (d > 0).sum(1)
            q = (up == 1) | (up == 2)
            if not q.any():
                continue
            T, d, i = P[q], d[q], ((d[q] > 0) == (up[q] == 1)[:, None]).argmax(1)      # the corner that is alone on its side of the cut
            k = np.arange(len(T))
            ends = [T[k, i] + (T[k, (i + s) % 3] - T[k, i]) * (d[k, i] / (d[k, i] - d[k, (i + s) % 3]))[:, None] for s in (1, 2)]
            c = (ends[0][:, None] + (ends[1] - ends[0])[:, None] * np.linspace(0, 1, 17)[None, :, None]).reshape(-1, 3)[:, :2] - [x, y]
            np.maximum.at(far, np.round(np.arctan2(c[:, 0], -c[:, 1]) / (2 * np.pi) * n).astype(int) % n, np.linalg.norm(c, axis=1))
    got = np.flatnonzero(far)
    return np.interp(np.arange(n), np.r_[got - n, got, got + n], np.tile(far[got], 3)) if len(got) > n / 4 else None


# ---------------------------------------------------------------- bands, plates, cords

def unit(v):
    v = A(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth(points, n, closed=False):
    """n places at even steps on a soft curve through the points."""
    p = A(points, float)
    if len(p) == 2 and not closed:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out, t = [], np.linspace(0, 1, 16, endpoint=False)[:, None]
    for i in range(1, len(q) - 2):                                              # Catmull-Rom, with knots by the square root of the distance: no loops
        a, b, c, d = q[i - 1:i + 3]
        k = np.cumsum(np.r_[0, np.sqrt(np.linalg.norm(np.diff([a, b, c, d], axis=0), axis=1)).clip(1e-4)])
        m1 = (c - b) / (k[2] - k[1]) - (c - a) / (k[2] - k[0]) + (b - a) / (k[1] - k[0])
        m2 = (d - c) / (k[3] - k[2]) - (d - b) / (k[3] - k[1]) + (c - b) / (k[2] - k[1])
        m1, m2 = m1 * (k[2] - k[1]), m2 * (k[2] - k[1])
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * b + (t ** 3 - 2 * t ** 2 + t) * m1 + (3 * t ** 2 - 2 * t ** 3) * c + (t ** 3 - t ** 2) * m2)
    p = np.vstack(out + [q[-2][None]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(u, s, p[:, i]) for i in range(3)], 1)


def _along(P, closed):
    return unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))


def band(path, width, thick=0.05, out=None, closed=False, bevel=None, crown=0.0, n=None, back=None):
    """A belt, strap, cuff or wrap with real thickness, along the path of its middle line on the body: an outer side and one slope down to each edge.

    out: which way its outer side looks: one direction, one for every point, or None: away from the middle of the path (right for everything that goes round).
    bevel: how wide the slopes are (None: soft edges; 0.01: a hard, upright edge). crown: how much its middle stands out.
    back: also a side toward the body. None: only when it has two ends; a closed one dips 0.045 into what lies under it instead.
    For a belt: band(loop("LowerTorso", -0.62, 0.05), 0.2, closed=True)."""
    P = smooth(path, n, closed) if n else A(path, float)
    T = _along(P, closed)
    if out is None:
        O = P - P.mean(0)
        axis = np.linalg.svd(O)[2][2]
        O = O - (O @ axis)[:, None] * axis
    else:
        O = np.broadcast_to(A(out, float), P.shape)
    O = unit(O - (O * T).sum(1, keepdims=True) * T)
    back = not closed if back is None else back
    W, h, e, dip = np.cross(O, T), width / 2, min(thick * 0.6 if bevel is None else bevel, width * 0.3), 0 if back else 0.045
    g = h + e * dip / thick
    sec = [(-g, -dip), (-h + e, thick)] + [(0, thick + crown)] * (crown != 0) + [(h - e, thick), (g, -dip)]
    R = np.stack([P + W * w + O * o for w, o in sec])
    s = strip(R, closed, "front")
    if bevel is None:
        s.N = shade(s, 65)
    if back:
        s = s + strip(R[[-1, 0]], closed, "back")
    if not closed:
        s = s + _fan(R[:, 0], -T[0], "end") + _fan(R[:, -1], T[-1], "end")
    return tidy(s)


def _fan(ring, way, name):
    """Closes a flat ring of points; way: where the lid looks."""
    i = np.arange(1, len(ring) - 1)
    F = np.stack([0 * i, i, i + 1, 0 * i - 1], 1)
    if (np.cross(ring[F[:, 1]] - ring[F[:, 0]], ring[F[:, 2]] - ring[F[:, 0]]).sum(0) @ way) < 0:
        F[:, [1, 2]] = F[:, [2, 1]]
    u = unit(np.cross([0, 0, 1.0], way) if abs(way[2]) < 0.9 else np.cross([0, 1.0, 0], way))
    flat = np.stack([ring @ u, ring @ np.cross(way, u)], 1)
    return Shape(ring, F, flat[np.where(F < 0, F[:, 2:3], F)], names=(name,))


def sweep(path, radius, sides=5, closed=False, n=None, strands=0, turns=4.0):
    """A cord, a piping, a rope: round, along a path. radius: one number, or one for every point (a taper). n: how many rings (None: as few as its bends need).
    strands: 2 or 3 give a twisted rope; that takes many faces, so keep it for a rope one looks at."""
    m = n or (max(len(path) * 9, 27) if strands else 49)
    P, r = smooth(path, m, closed), np.interp(np.linspace(0, 1, m), np.linspace(0, 1, max(np.size(radius), 2)), np.ravel(radius) if np.size(radius) > 1 else np.full(2, float(np.ravel(radius)[0])))
    if not (n or strands):
        k = few(np.linspace(0, 1, m), np.c_[P, r], max(0.18 * r.max(), 0.003))
        P, r, m = P[k], r[k], len(k)
    T = _along(P, closed)
    N = [unit(np.cross(T[0], [0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.cross(T[0], [0, 1.0, 0]))]
    for i in range(1, m):                                                       # carried along without a twist
        N.append(unit(N[-1] - (N[-1] @ T[i]) * T[i]))
    N, sides = A(N), max(sides, strands * 4)
    B, g = np.cross(T, N), 2 * np.pi * np.arange(sides) / sides
    a = g[None] + (2 * np.pi * turns * np.arange(m) / m)[:, None] * (strands > 0)
    k = r[:, None] * (np.ones(sides) if not strands else 0.86 + 0.18 * np.abs(np.cos(g * strands / 2)))
    R = P[:, None] + N[:, None] * (np.cos(a) * k)[..., None] + B[:, None] * (np.sin(a) * k)[..., None]
    s = strip(np.concatenate([R, R[:1]]) if closed else R, True, "side")
    return tidy(s if closed else s + _fan(R[0], -T[0], "end") + _fan(R[-1], T[-1], "end"))


def scarf(z=1.0, high=0.46, fat=0.21, lean=0.06, hang=0.0, front=True, neck=(0, 0.02, 0.47, 0.47)):
    """A scarf, a cowl, a hood that is let down: soft rolls round the neck that lie over one another, each leaning to the other side. (One upright tube there reads as
    a bucket.) Under 200 triangles. It goes on UpperTorso; the head turns inside it,
    and one that leans far back dips into the roll behind it.

    z: its lower edge on the shoulders. high: how far up it reaches: 0.46 to under the mouth, 0.65 over the nose. fat: how far it stands out.
    lean: how much each roll hangs lower on one side than in the middle; the minus sign turns it round. hang: how far its back hangs down (0.4: a hood that is let down).
    front: a third roll in front, tucked in at both sides. neck: (middle x, y, half width, half depth) of what it lies round.
    Its loose ends are bands: band([(0.2, -0.62, 1.1), (0.24, -0.62, 0.7), (0.27, -0.58, 0.3)], 0.3, 0.05, out=(0, -1, 0))."""
    x0, y0, a, b = neck
    out = 0
    for i, (at_, tall, near, far, dip, n) in enumerate(((0.26, 0.43, 0.0, 1.0, 0.06, 12), (0.57, 0.40, 0.05, 0.94, 0.0, 12), (0.86, 0.28, 0.07, 0.86, -0.02, 8))[:3 if front else 2]):
        g = np.radians(np.arange(n) * 30 + 195) if n == 12 else np.radians(np.linspace(-118, 118, n))      # 0 in front, counted to its left
        s, c, end = np.sin(g), np.cos(g), np.ones(n) if n == 12 else np.sin(np.linspace(0, np.pi, n)) ** 0.9
        back = np.clip(-c, 0, 1) ** 1.2 * hang * (i == 0)
        w = high * tall * (1 + 0.12 * np.sin(2 * g + 2 * i)) * (0.2 + 0.8 * end) + back * 0.5
        h = z + high * at_ + lean * (-1) ** i * s - dip * c - back * 0.5 - (1 - end) * high * 0.32      # the front roll's ends dive under the one below
        thick = near + (fat * far * (1 + 0.10 * c + 0.08 * np.sin(3 * g + 2 * i)) - near) * end + back * 0.3
        near, thick = near + 0.05 * (1 - end), thick + 0.05 * (1 - end)          # the tucked ends lie on the head, not in it
        X, Y = np.sign(s) * np.abs(s) ** 0.8, -np.sign(c) * np.abs(c) ** 0.8     # rounder than the block, squarer than a circle
        place = lambda d, up: np.stack([x0 + (a + d) * X, y0 + (b + d) * Y, h + w * up], 1)
        roll = strip(np.stack([place(near - 0.03 * end, -1), place(near + (thick - near) * 0.95, -0.56), place(thick, 0.42), place(near - 0.13 * end, 1)]), n == 12, "roll")
        roll.N = shade(roll, 110)                                                # its upper side runs far in, so that a nod of the head opens no gap
        out = out + roll
    return out


def plate(outline, side="front", limb="UpperTorso", off=0.03, thick=0.05, bevel=0.02, dome=0.0, step=None, corner=None, back=False):
    """A flat or slightly domed piece with a bevelled edge, laid on the body: armour, buckle, badge, pocket, collar piece.

    outline: its corners as (across, height), read off the drawing's view of that side, in studs: across is x in front and behind, y at the sides.
    It follows the block's round corners. off: how far its underside lies off the block. dome: how much its middle stands out. back: also close it behind.
    step: points at even steps along the edge and inside, for a shape of your own; None: only where it bends."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    (x0, y0, a, b), corner = box_of(limb), _corner(limb, corner)
    if side in ("left", "right"):
        x0, y0, a, b = y0, x0, b, a
    sign = {"front": -1, "back": 1, "left": 1, "right": -1}[side]                # which way the outside looks
    turned = side in ("back", "right")                                           # seen from outside, across runs to the left there
    L = A(outline, float)
    if (L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1]).sum() < 0:
        L = L[::-1]
    bends, pts, on = [x0 + s * (a - corner * t) for s in (-1, 1) for t in (1, 0.5, 0.15)], [], []      # where the block's round corners begin and bend
    for p, q in zip(L, np.roll(L, -1, 0)):
        m = max(int(round(np.linalg.norm(q - p) / step)), 1) if step else 1
        cuts = {(v - p[0]) / (q[0] - p[0]): i for i, v in enumerate(bends) if (p[0] - v) * (q[0] - v) < -1e-9}
        for t in sorted({0.0, *cuts, *(np.arange(1, m) / m)}):
            pts.append(p + (q - p) * t), on.append(cuts.get(t, -1))
    L = A(pts)
    d = unit(np.roll(L, -1, 0) - L)
    n0 = np.stack([d[:, 1], -d[:, 0]], 1)
    m = unit(n0 + np.roll(n0, 1, 0))
    top = L - m / np.maximum((m * n0).sum(1, keepdims=True), 0.5) * bevel        # the upper edge, a bevel further in

    def lay(p, h):
        """Places on the block's side at (across, height), h above it."""
        e = (np.abs(p[:, 0] - x0) - (a - corner)).clip(0, corner * 0.995)
        U = p[:, 0] + e / corner * np.sign(p[:, 0] - x0) * h
        D = y0 + sign * (b - corner + np.sqrt(corner ** 2 - e ** 2) + np.sqrt(1 - (e / corner) ** 2) * h)
        return np.stack([U, D, p[:, 1]] if side in ("front", "back") else [D, U, p[:, 1]], 1)
    lo, hi, k, inner = top.min(0), top.max(0), len(top), np.zeros((0, 2))
    far = np.zeros(0)
    if dome or step:                                                             # points inside, so that it can swell
        gap = step or min(hi - lo) * 0.5
        gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], max(int(round((hi[0] - lo[0]) / gap)), 2) * 2 + 1)[1::2 if step else 1], np.linspace(lo[1], hi[1], max(int(round((hi[1] - lo[1]) / gap)), 2) * 2 + 1)[1::2 if step else 1])
        g, p, q = np.stack([gx, gy], -1).reshape(-1, 2), top, np.roll(top, -1, 0)
        t = (((g[:, None] - p) * (q - p)).sum(2) / np.maximum(((q - p) ** 2).sum(1), 1e-12)).clip(0, 1)
        far = np.linalg.norm(g[:, None] - (p + (q - p) * t[..., None]), axis=2).min(1)
        cross = ((p[:, 1] > g[:, None, 1]) != (q[:, 1] > g[:, None, 1])) & (g[:, None, 0] < p[:, 0] + (q[:, 0] - p[:, 0]) * (g[:, None, 1] - p[:, 1]) / np.where(q[:, 1] == p[:, 1], 1e-9, q[:, 1] - p[:, 1]))
        far = np.where(cross.sum(1) % 2 == 1, far, 0)
        keep = []
        for i in np.argsort(-far, kind="stable"):                               # the deepest first, none closer than half a step to the edge or 0.9 to another
            if far[i] > gap * 0.45 and all(np.linalg.norm(g[i] - g[j]) > gap * 0.9 for j in keep):
                keep.append(i)
        inner, far = g[keep], far[keep]
    lines = []
    for i in range(len(bends)):                                                 # no face lies across a bend
        o = sorted((n for n in range(k) if on[n] == i), key=lambda n: L[n, 1])
        lines += list(zip(o[::2], o[1::2]))
    got = delaunay_2d_cdt([Vector(v) for v in np.vstack([top, inner])], lines, [list(range(k))], 1, 1e-6)
    X, F, far = A([tuple(v) for v in got[0]]), A([f for f in got[2] if len(f) == 3], int), np.r_[np.zeros(k), far]
    if len(F) == 0:
        common.fail("plate: this outline crosses itself or is too small")
    rise = A([far[o[0]] if len(o) else 0 for o in got[3]])
    V = lay(X, off + thick + dome * (1 - (1 - rise / max(rise.max(), 1e-6)) ** 2))
    flat, o = X * [-1 if turned else 1, 1], [2, 1, 0] if turned else [0, 1, 2]
    F = F[:, o]
    out = Shape(V, np.c_[F, np.full(len(F), -1)], flat[F[:, [0, 1, 2, 2]]], names=("front",))
    walls = np.stack([lay(L, off - 0.012), lay(L, off + thick - bevel), lay(top, off + thick)])
    out = out + strip(walls[:, ::-1] if turned else walls, True, "edge")
    if back:
        F = F[:, ::-1]
        out = out + Shape(lay(X, off - 0.012), np.c_[F, np.full(len(F), -1)], flat[F[:, [0, 1, 2, 2]]] * [-1, 1], names=("back",))
    return tidy(out)


# ---------------------------------------------------------------- hair

def _spindle(L, M, R, ridge, name):
    """Three lines of points side by side, a left edge, a ridge and a right edge, that run together in a point: a lock, a fold. ridge: 0 round, 1 a hard edge."""
    P = np.stack([L, M, R], 1)
    n = len(P)
    seg = [unit(np.cross(P[:-1, k + 1] - P[:-1, k] + P[1:, k + 1] - P[1:, k], P[1:, k] - P[:-1, k] + P[1:, k + 1] - P[:-1, k + 1])) for k in (0, 1)]
    fl, fr = [unit(np.r_[q[:1], q[1:] + q[:-1], q[-1:]]) for q in seg]          # which way the left and the right half look at every row
    mid = unit(fl + fr)
    N = np.stack([unit(fl * (2 - ridge) - mid * (1 - ridge)), unit(mid * (1 - ridge) + fl * ridge), unit(mid * (1 - ridge) + fr * ridge), unit(fr * (2 - ridge) - mid * (1 - ridge))], 1)
    down = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]
    flat = np.stack([np.stack([np.linalg.norm(M - L, axis=1), 0 * down, -np.linalg.norm(R - M, axis=1)], 1), np.repeat(-down[:, None], 3, 1)], -1)      # in the picture the root is above
    i, k = [q.ravel() for q in np.meshgrid(np.arange(n - 1), (0, 1), indexing="ij")]
    row, col = np.stack([i, i, i + 1, i + 1], 1), np.stack([k, k + 1, k + 1, k], 1)
    return tidy(Shape(P.reshape(-1, 3), row * 3 + col, flat[row, col], names=(name,), N=N[row, col + k[:, None]]))


def lock(points, width, thick=None, out=None, ridge=0.45, belly=0.33, root=0.55, rows=5, middle=(0, 0.02, 1.62), twist=0.0, under=True):
    """A lock of hair along a curve from its root to its tip: one swell, one sharp point, a soft ridge along the outside.

    points: 3 to 5 places, the first one 0.03 to 0.08 inside the scalp. width: at its widest, which is at `belly` of its length. thick: about a third of the width.
    out: which way its outer side looks; None: away from the head's middle. ridge: 0 round, 1 a hard edge. root: how wide it starts, as a share of the width.
    twist: degrees it turns on the way to the tip. rows: places along the curve, the tip is the last: 5 make 21 triangles; a long lock with two bends takes 7.
    under: its plain inner side; leave it out (False) where a lock lies on others, that saves a third."""
    s = np.linspace(0, 1, 25)
    P = smooth(points, 25)
    T = _along(P, False)
    O = P - A(middle, float) if out is None else np.broadcast_to(A(out, float), P.shape)
    O = unit(O - (O * T).sum(1, keepdims=True) * T)
    for i in range(1, len(O)):                                                  # never flips over on the way
        if O[i] @ O[i - 1] < 0:
            O[i] = -O[i]
    C, g = np.cross(T, O), (np.radians(twist) * s)[:, None]
    O, C = O * np.cos(g) + C * np.sin(g), C * np.cos(g) - O * np.sin(g)
    f = np.where(s < belly, root + (1 - root) * np.sin(np.pi / 2 * (s / belly).clip(0, 1)), 1 - ((s - belly) / (1 - belly)).clip(0, 1) ** 1.7)
    h = (width * 0.34 if thick is None else thick) * 0.85 * f ** 0.85
    k = best(s, np.c_[P, f * width / 2, h], rows)
    side = (C * (f * width / 2)[:, None])[k]
    L, M, R = P[k] - side, (P + O * h[:, None])[k], P[k] + side
    lock = _spindle(L, M, R, ridge, "front")
    if under:
        q = strip(np.stack([R, L], 1), name="back")
        lock = lock + tidy(Shape(q.V, q.F, -q.UV, q.I, q.names))
    return lock


# ---------------------------------------------------------------- folds

def _nearest(q, V, F, N):
    """The nearest place on the triangles F to every point of q, and the way out there."""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    ab, ac, p = b - a, c - a, q[:, None] - a
    aa, bb, cc = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    d1, d2 = (p * ab).sum(2), (p * ac).sum(2)
    det = np.maximum(aa * cc - bb * bb, 1e-14)
    u, v = (d1 * cc - d2 * bb) / det, (d2 * aa - d1 * bb) / det
    tries = [np.stack([u, v], 2), np.stack([(d1 / np.maximum(aa, 1e-14)).clip(0, 1), 0 * u], 2), np.stack([0 * u, (d2 / np.maximum(cc, 1e-14)).clip(0, 1)], 2)]
    t = ((d2 - d1 + aa - bb) / np.maximum(aa + cc - 2 * bb, 1e-14)).clip(0, 1)
    tries.append(np.stack([1 - t, t], 2))
    far = np.stack([np.linalg.norm(p - ab * w[..., :1] - ac * w[..., 1:], axis=2) for w in tries], 2)
    far[(u < 0) | (v < 0) | (u + v > 1), 0] = np.inf
    i, j = np.unravel_index(far.reshape(len(q), -1).argmin(1), far.shape[1:])
    w = np.stack(tries, 2)[np.arange(len(q)), i, j]
    w = np.c_[1 - w.sum(1), w]
    return (V[F[i]] * w[..., None]).sum(1), unit((N[i] * w[..., None]).sum(1))


def folds(shape, lines):
    """Lays folds on cloth: ridges that start wide where the cloth gathers and run out to a point, 10 to 25 triangles each. The cloth below stays as light as it was.
    lines: (points, height, width) each; the points lie on or near the cloth (see at()), in the order from the wide end to the point. Height 0.03 to 0.06, width
    0.10 to 0.18. Two or three where the outline shows them; paint the others."""
    n, F = shade(shape), shape.F
    T, N = np.vstack([F[:, :3], F[F[:, 3] >= 0][:, [0, 2, 3]]]), np.vstack([n[:, :3], n[F[:, 3] >= 0][:, [0, 2, 3]]])
    P = shape.V[T]
    outer = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * (P.mean(1) - (shape.V.min(0) + shape.V.max(0)) / 2) * [1, 1, 0]).sum(1) > 1e-9      # not the inner side, not the lids
    on = lambda q: _nearest(q, shape.V, T[outer], N[outer])
    s = np.linspace(0, 1, 33)
    grow, fall = np.sin(np.pi / 2 * (s / 0.22).clip(0, 1)), 1 - ((s - 0.22) / 0.78).clip(0, 1) ** 1.6
    for pts, high, wide in lines:
        p, o = on(smooth(pts, 33))
        soft = lambda v: np.stack([np.convolve(np.pad(v[:, i], 4, "edge"), np.ones(9) / 9, "valid") for i in range(3)], 1)
        o, ridge = unit(soft(o)), np.r_[p[:1], soft(p)[1:-1], p[-1:]]
        w, h = wide / 2 * np.where(s < 0.22, 0.45 + 0.55 * grow, fall), high * np.where(s < 0.22, grow, fall) - 0.004
        C = np.cross(_along(p, False), o) * w[:, None]
        (l, nl), (r, nr) = on(p - C), on(p + C)
        ridge = ridge + o * h[:, None]
        c, out = on(ridge)                                                       # round an edge of the cloth it would cut the corner: keep it above
        ridge = ridge + out * (0.8 * h - ((ridge - c) * out).sum(1)).clip(0)[:, None]
        Y = np.c_[l - nl * 0.004, ridge, r - nr * 0.004]
        for rows in range(4, 11):                                                # as few places along it as its bends allow
            k = best(s, Y, rows)
            if np.abs(np.stack([np.interp(s, s[k], q) for q in Y[k].T], 1) - Y).max() < max(0.15 * high, 0.006):
                break
        shape = shape + _spindle(Y[k, :3], Y[k, 3:6], Y[k, 6:], 0.5, "fold")
    return shape


# ---------------------------------------------------------------- an example

def demo(path):
    """The block body in trousers, belt, boots, one jacket sleeve and twenty locks. Read it as a pattern for a build script of your own."""
    import body
    empty_file()
    for n, s in body.blocky("R15").items():
        put(n, None, s, "skin", (232, 190, 156), where="BODY")
    joints(common.rig("R15")[1])
    leg = trousers([(-1.0, 0.03), (-1.4, 0.05), (-1.87, 0.045), (-2.15, 0.10), (-2.34, 0.05)])
    on = lambda around, z: at("LeftUpperLeg", around, z, 0.05)
    leg["LeftUpperLeg"] = folds(leg["LeftUpperLeg"], [([on(320, -1.10), on(10, -1.20), on(45, -1.48)], 0.045, 0.14), ([on(205, -1.74), on(165, -1.66), on(110, -1.50)], 0.04, 0.13)])
    leg["RightUpperLeg"] = leg["LeftUpperLeg"].mirrored()
    for n, s in leg.items():
        put(n, "trousers", s, "cloth_blue", (52, 70, 110))
    put("LowerTorso", "belt", band(loop("LowerTorso", -0.69, 0.045), 0.17, 0.05, closed=True), "leather", (96, 60, 40))
    put("LowerTorso", "buckle", plate([(-0.13, -0.79), (0.13, -0.79), (0.13, -0.59), (-0.13, -0.59)], "front", "LowerTorso", 0.09, 0.04, 0.015), "steel", (170, 176, 186))
    shaft = tube("LeftLowerLeg", [(ANKLE, 0.035), (-2.45, 0.05), (-2.24, 0.08)], bottom="closed", inside=0.12)
    foot = shoe([(-2.92, 0.05, 0.16, 0.05), (-2.84, 0.05, 0.16, 0.05), (-2.72, 0.055, 0.10, 0.055), (-2.62, 0.05, 0.06, 0.05)], shin=0.035)
    sole = tube("LeftFoot", [(-3.0, 0.07, 0.19, 0.07), (-2.90, 0.07, 0.19, 0.07)], top="closed", bottom="closed")
    for part, piece, s, cloth, colour in (("LowerLeg", "boot_shaft", shaft, "leather", None), ("Foot", "boot", foot, "leather", None), ("Foot", "sole", sole, "rubber", (40, 38, 42))):
        put("Left" + part, piece, s, cloth, colour)
        put("Right" + part, piece, s.mirrored(), cloth)
    on = lambda around, z: at("LeftUpperArm", around, z, 0.07)
    arm = sleeves([(-0.62, 0.05), (-0.5, 0.075), (-0.25, 0.06), (0.014, 0.07), (0.5, 0.06), (0.98, 0.055), (1.05, 0.02)])
    put("LeftUpperArm", "sleeve", folds(arm["LeftUpperArm"], [([on(70, 0.10), on(20, 0.18), on(-40, 0.40)], 0.05, 0.15)]), "cloth_red", (172, 74, 66))
    put("LeftLowerArm", "sleeve", arm["LeftLowerArm"], "cloth_red")
    put("LeftLowerArm", "cuff", band(loop("LeftLowerArm", -0.6, 0.04), 0.13, 0.05, closed=True), "cloth_white", (226, 224, 216))
    put("Head", "scalp", tube((0, 0, 0.58, 0.58), [(1.72, 0.012), (2.0, 0.006), (2.13, -0.12), (2.19, -0.32)], top="closed", bottom="closed", corner=0.30), "hair_dark", (44, 34, 48))
    rng = np.random.default_rng(3)
    for i in range(20):                                                          # a table of your own is better: one row a lock
        a, low = np.radians(18 * i + 6), i % 2
        way = lambda r, z: A([np.sin(a) * r, -np.cos(a) * r, z])
        pts = [way(0.36 - 0.12 * low, 2.10), way(0.62 + 0.05 * low, 2.12 + 0.10 * low), way(0.76 + 0.08 * low, 1.86 + 0.20 * low), way(0.80 + 0.10 * low, 1.55 + 0.42 * low + rng.uniform(-0.08, 0.08))]
        put("Head", f"hair_{i:03d}", lock(pts, 0.34 + 0.05 * low), "hair", (70, 54, 78))
    save(path)
    ps = pieces()
    print(f"wrote {path}: {len(ps)} pieces, {sum(len(p.vertices) - 2 for o in ps for p in o.data.polygons)} triangles")


if __name__ == "__main__":
    args = common.arguments()
    if len(args) == 2 and args[0] == "demo" and bpy:
        common.run(lambda: demo(args[1]))
    print(__doc__, flush=True)
    if args and args[0] not in ("-h", "--help"):
        common.fail("say: -- demo FILE.blend")
    os._exit(0)
