"""Turns a bake into a kit Studio plays. Nothing is flattened: every Niagara layer stays a layer of its own in its own place.

  mesh layers      real meshes, one set for every frame, each wearing its own rectangle of the layer's flipbook. Only triangles that show
  sprite layers    cards: those that face the camera, those that lie along a direction and turn round it, and (as small meshes) those
                   that keep their own direction. A picture that is another one, only dimmer or tinted, is kept once

Out: <out>/play.json (what stands where and when) with the pictures (1024 x 1024 pages) and meshes it names."""
import json
import math
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import rbxmesh
from look import MOST, ROOT, Look, picture
from take import Take

PAGE, GUT, TRIANGLES = 1024, 2, 19900  # a page's side, the free rim round each picture, and the most triangles in one mesh (Roblox: 20,000)
STUD = 0.28                            # metres: Roblox's own size of a stud


def to_roblox(p, scale):
    """Unreal's centimetres (x ahead, y right, z up) as studs (x right, y up, -z ahead): the same shape, not mirrored."""
    p = np.asarray(p)
    return np.stack([p[..., 1], p[..., 2], -p[..., 0]], -1) * scale


class Pages:
    """Pictures filled shelf by shelf."""

    def __init__(self, out, stem):
        self.out, self.stem, self.n, self.im = out, stem, 0, None

    def save(self):
        if self.im is not None:
            Image.fromarray(self.im).save(self.out / ("%s%02d.png" % (self.stem, self.n)), compress_level=4)
            self.n += 1
            self.im = None

    def place(self, tile):
        """-> page, x, y of the picture's own corner (inside its rim)."""
        tile = np.pad(tile, ((GUT, GUT), (GUT, GUT), (0, 0)), mode="edge")
        h, w = tile.shape[:2]
        if self.im is not None and self.x + w > PAGE:
            self.x, self.y, self.h = 0, self.y + self.h, 0
        if self.im is None or self.y + h > PAGE:
            self.save()
            self.im, self.x, self.y, self.h = np.zeros((PAGE, PAGE, 4), np.uint8), 0, 0, 0
        self.im[self.y:self.y + h, self.x:self.x + w] = tile
        at = (self.n, self.x + GUT, self.y + GUT)
        self.x, self.h = self.x + w, max(self.h, h)
        return at


class Looks:
    """The different pictures of a layer. With `tint`, one that is another one only dimmer, thinner or coloured otherwise counts as the same
    (a screen picture can be tinted and faded as it is shown); without, only one that can't be told apart."""

    def __init__(self, pages, tint, same):
        self.pages, self.tint, self.same = pages, tint, same / 255
        self.small, self.norm, self.kept, self.at = [np.zeros((0, 256), np.float32) for _ in range(4)], None, [], []

    def find(self, G, A):
        """-> (page, x, y), (red, green, blue, cover) to show it with; None when nothing shows."""
        G = G / ROOT
        top = float(A.max())
        if top < 2 / 255:
            return None
        rgb = np.ones(3, np.float32)
        if self.tint:
            rgb = np.maximum(G.reshape(-1, 3).max(0) / top, 1 / 255)
            rgb = np.minimum(np.maximum(rgb, (G / np.maximum(A, 1e-5)[..., None])[A > .5 * top].max(0)), 1)
        else:
            top = 1.
        one = np.dstack([G / (rgb * top), A / top]).astype(np.float32)
        key = cv2.resize(one, (16, 16), interpolation=cv2.INTER_AREA).reshape(256, 4)
        if self.kept:
            off = sum(((self.small[c] - key[:, c]) ** 2).mean(1) for c in range(4))
            for j in np.argsort(off)[:3]:
                was = self.kept[j]
                if was.shape != one.shape:
                    continue
                d = np.abs(was - one).max(-1) * top
                if d.mean() < self.same and np.percentile(d, 99) < 4 * self.same:
                    return self.at[j], (*rgb, top)
        for c in range(4):
            self.small[c] = np.concatenate([self.small[c], key[None, :, c]])
        self.kept.append(one)
        self.at.append(self.pages.place(picture(one[..., :3] * ROOT, one[..., 3])))
        return self.at[-1], (*rgb, top)


def inside(tri, w, h):
    """Which pixels' middles lie in a triangle of the flat layout. tri: (n, 3, 2) in pixels."""
    out = np.zeros((h, w), bool)
    lo = np.floor(tri.min(1)).astype(int)
    size = np.ceil(tri.max(1)).astype(int) - lo + 1
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    sign = np.where(area < 0, -1., 1.)
    edge = lambda p, q, x, y: ((q[:, 0] - p[:, 0]) * (y - p[:, 1]) - (q[:, 1] - p[:, 1]) * (x - p[:, 0]))
    small = size.max(1) <= 12
    for pick, big in ((np.nonzero(small)[0], False), (np.nonzero(~small)[0], True)):
        if big:
            for i in pick:
                x, y = np.meshgrid(np.arange(lo[i, 0], lo[i, 0] + size[i, 0]), np.arange(lo[i, 1], lo[i, 1] + size[i, 1]))
                q = [np.repeat(v[i:i + 1], x.size, 0) for v in (a, b, c)]
                e = np.stack([edge(q[k], q[(k + 1) % 3], x.ravel() + .5, y.ravel() + .5) for k in range(3)]) * sign[i]
                ok = (e >= -1e-4).all(0) & (x.ravel() >= 0) & (x.ravel() < w) & (y.ravel() >= 0) & (y.ravel() < h)
                out[y.ravel()[ok], x.ravel()[ok]] = True
        elif len(pick):
            q = [v[pick] for v in (a, b, c)]
            for dy in range(size[pick, 1].max()):
                for dx in range(size[pick, 0].max()):
                    x, y = lo[pick, 0] + dx, lo[pick, 1] + dy
                    e = np.stack([edge(q[k], q[(k + 1) % 3], x + .5, y + .5) for k in range(3)]) * sign[pick]
                    ok = (e >= -1e-4).all(0) & (x >= 0) & (x < w) & (y >= 0) & (y < h)
                    out[y[ok], x[ok]] = True
    return out


def normals(points, faces):
    a, b, c = (points[faces[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    out = np.zeros_like(points)
    for k in range(3):
        np.add.at(out, faces[:, k], n)
    long = np.linalg.norm(out, axis=1, keepdims=True)
    return np.where(long > 1e-12, out / np.maximum(long, 1e-12), [0., 1., 0.])


class Meshes:
    """Gathers one layer's surfaces frame by frame and writes them as meshes, one for each page they wear."""

    def __init__(self, out, stem, scale):
        self.out, self.stem, self.scale, self.frames, self.tris, self.most, self.count = out, stem, scale, [], 0, 0, 0
        self.low, self.high = np.full(3, np.inf), np.full(3, -np.inf)

    def frame(self, f, items):
        """items: (page, kind, points in cm, uv in pixels of the page, faces)"""
        parts, seen = [], 0
        for key in sorted({i[:2] for i in items}):
            mine = [i for i in items if i[:2] == key]
            while mine:
                take, n = [], 0
                while mine and (not take or n + len(mine[0][4]) <= TRIANGLES):
                    q = mine.pop(0)
                    if len(q[4]) > TRIANGLES:      # (one surface too fine for one mesh: in strips)
                        for k in range(TRIANGLES, len(q[4]), TRIANGLES):
                            mine.insert(k // TRIANGLES - 1, (*q[:4], q[4][k:k + TRIANGLES]))
                        q = (*q[:4], q[4][:TRIANGLES])
                    take.append(q)
                    n += len(q[4])
                pts, uvs, fcs, base = [], [], [], 0
                for _, _, p, t, face in take:
                    ids, face = np.unique(face, return_inverse=True)
                    pts.append(p[ids])
                    uvs.append(t[ids])
                    fcs.append(face.reshape(-1, 3) + base)
                    base += len(ids)
                pts, uvs, fcs = to_roblox(np.concatenate(pts).astype(np.float64), self.scale), np.concatenate(uvs) / PAGE, np.concatenate(fcs)
                mid = (pts.min(0) + pts.max(0)) / 2
                if (pts.max(0) - pts.min(0)).max() < .002:
                    continue
                self.low, self.high = np.minimum(self.low, pts.min(0)), np.maximum(self.high, pts.max(0))
                name = "%s_f%03d_%d" % (self.stem, f, len(parts))
                rbxmesh.write(self.out / (name + ".mesh"), pts - mid, normals(pts, fcs), uvs, fcs)
                parts.append({"mesh": name, "page": int(key[0]), "kind": int(key[1]), "at": [round(float(v), 5) for v in mid], "tris": int(n)})
                seen += n
        if parts:
            self.frames.append({"f": f, "parts": parts})
            self.tris, self.most, self.count = self.tris + seen, max(self.most, seen), self.count + len(parts)


SOLID = ("BLEND_Opaque", "BLEND_Masked")


def mesh_layer(L, opt, out, stem):
    look, (w, h) = Look(**opt["look"]), L.tile
    # corners that share a point and a place on the flat picture are one vertex
    flat = L.flat * [w, h]
    key = np.concatenate([L.index.reshape(-1, 1), np.round(flat.reshape(-1, 2) * 256).astype(np.int64)], 1)
    _, first, faces = np.unique(key, axis=0, return_index=True, return_inverse=True)
    faces = faces.reshape(-1, 3)
    point, uv = L.index.reshape(-1)[first], flat.reshape(-1, 2)[first].astype(np.float32)
    # which side is outside: the mesh's own normals say
    a, b, c = (L.rest[L.index[:, k]] for k in range(3))
    way = np.einsum("ij,ij->i", np.cross(b - a, c - a), L.rest_normal[L.index].sum(1))
    if np.median(np.sign(way[way != 0])) > 0:     # (Unreal's space is left-handed, Roblox's is right-handed: the turn changes once)
        faces = faces[:, [0, 2, 1]]
    # the paint runs on a little past its own edges, or every seam would show as a dark line
    here = inside(flat, w, h)
    from scipy import ndimage
    far, near = ndimage.distance_transform_edt(~here, return_indices=True)
    near, rim = tuple(near), (far <= 4)[..., None]
    wears = L.look.get("wears") or [{}]
    slot = np.minimum(L.slot, len(wears) - 1)
    solid = np.array([q.get("blend", "BLEND_Opaque") in SOLID for q in wears])[slot]
    both = np.array([bool(q.get("twoSided", True)) for q in wears])[slot]
    kind = solid * 1 + both * 2                   # 1 solid, 2 seen from both sides
    lo, hi = np.floor(flat.min(1)).astype(int) - 1, np.ceil(flat.max(1)).astype(int) + 1
    lo, hi = np.maximum(lo, 0), np.minimum(hi, [w, h])
    # a picture larger than a page goes out in blocks that lie over each other by more than a triangle
    room = PAGE - 2 * GUT
    block = np.zeros((len(flat), 2), int)
    for k, side in enumerate((w, h)):
        if side > room:
            step = room - int((hi - lo)[:, k].max()) - 2
            if step < 64:
                raise SystemExit("%s: its triangles are too large for a %d pixel picture; bake it with a smaller tile" % (L.name, side))
            step = -(-side // -(-side // step))      # (as many blocks as it takes, all of one size: no sliver is left over)
            block[:, k] = lo[:, k] // step
    many = L.about["most"] >= 4 and w <= room and h <= room
    pages = Pages(out, stem + "_")
    looks = Looks(pages, False, opt["same"]) if many else None
    meshes = Meshes(out, stem, opt["scale"])
    groups = [(k, np.nonzero(kind == k)[0]) for k in np.unique(kind)]
    for f in range(opt["frames"]):
        if not L.alive(f) or f % opt["every"]:
            continue
        show = L.shown(f)
        if not show.any():
            continue
        paint, place, items = L.paint(f), L.places(f), []
        for n in np.nonzero(show)[0]:
            t = np.where(rim, np.nan_to_num(paint[n])[near], 0)
            if t.max() <= 0:
                continue
            for k, of in groups:
                G, A = look.card(t[..., :3], t[..., 3], bool(k & 1))
                S = cv2.integral((A > 2 / 255).astype(np.uint8))
                seen = S[hi[of, 1], hi[of, 0]] - S[lo[of, 1], hi[of, 0]] - S[hi[of, 1], lo[of, 0]] + S[lo[of, 1], lo[of, 0]] > 0
                missing = np.isnan(place[n]).any(1)
                seen &= ~missing[L.index[of]].any(1)
                mine = of[seen]
                if not len(mine):
                    continue
                p = place[n][point]
                if many:
                    (page, x, y), _ = looks.find(G, A)
                    items.append((page, k, p, uv + [x, y], faces[mine]))
                    continue
                for b in np.unique(block[mine], axis=0):
                    these = mine[(block[mine] == b).all(1)]
                    x0, y0 = lo[these].min(0)
                    x1, y1 = hi[these].max(0)
                    page, x, y = pages.place(picture(G[y0:y1, x0:x1], A[y0:y1, x0:x1], not k & 1))
                    items.append((page, k, p, uv + [x - x0, y - y0], faces[these]))
        meshes.frame(f, items)
    pages.save()
    return done(L, meshes, pages)


def done(L, meshes, pages):
    if not meshes.frames:
        return None, "%-18s nothing shows" % L.name
    said = "%-18s frames %d to %d: %d meshes, %d triangles at most, %d pages" % (
        L.name, meshes.frames[0]["f"], meshes.frames[-1]["f"], meshes.count, meshes.most, pages.n)
    return {"name": L.name, "kind": "mesh", "stem": pages.stem, "pages": pages.n, "frames": meshes.frames,
            "box": [meshes.low.tolist(), meshes.high.tolist()]}, said


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def sprite_layer(L, opt, out, stem):
    look, (w, h) = Look(**opt["look"]), L.tile
    solid = (L.look.get("wears") or [{}])[0].get("blend", "") in SOLID
    facing, align = L.look.get("facing", "FaceCamera"), L.look.get("alignment", "Unaligned")
    some = next((f for f in range(opt["frames"]) if L.alive(f)), None)
    if some is None:
        return None, "%-18s nothing shows" % L.name
    has = lambda what: L.particles(some, what) is not None
    if facing == "Automatic":
        facing = "CustomFacingVector" if has("facingVector") else "FaceCamera"
    if align == "Automatic":
        align = "CustomAlignment" if has("alignmentVector") else "Unaligned"
    fixed = facing == "CustomFacingVector"
    axis = not fixed and align != "Unaligned"
    size_ = L.particles(some, "size")
    if size_ is not None and np.abs(size_).max() > opt["widest"] * 100:
        return None, "%-18s left out: its cards are %d m wide, which is a trick with the screen, not a thing in the world" % (L.name, np.abs(size_).max() / 100)
    pages = Pages(out, stem + "_")
    looks = Looks(pages, not fixed, opt["same"])
    meshes, frames, scale = Meshes(out, stem, opt["scale"]), [], opt["scale"]
    eye, aim = np.array(L.take.about["eye"]), np.array(L.take.about["aim"])
    up = unit(np.cross(np.cross(aim - eye, [0., 0., 1.]), aim - eye))
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    cut = w / opt["card"] if w > opt["card"] else 1
    for f in range(opt["frames"]):
        if not L.alive(f) or f % opt["every"]:
            continue
        show, n = L.shown(f), L.alive(f)
        paint, pos = L.paint(f), L.particles(f, "position")
        get = lambda what, plain: np.tile(np.asarray(plain, np.float32), (n, 1)) if L.particles(f, what) is None else L.particles(f, what)
        size, turn = np.abs(get("size", [50., 50.])), np.radians(get("rotation", [0.])[:, 0])
        pivot, ahead = get("pivot", L.look.get("pivot", [.5, .5])), get("cameraOffset", [0.])[:, 0]
        along = unit(get("velocity", [0., 0., 1.]) if align == "VelocityAligned" else get("alignmentVector", [0., 0., 1.]))
        along = np.where(np.linalg.norm(along, axis=1, keepdims=True) < .5, [0., 0., 1.], along)
        face = unit(get("facingVector", [0., 0., 1.]))
        rows, items = [], []
        for i in np.nonzero(show)[0]:
            if size[i].min() * scale < .004 or not np.isfinite(pos[i]).all():
                continue
            G, A = look.card(np.nan_to_num(paint[i][..., :3]), np.nan_to_num(paint[i][..., 3]), solid)
            if cut > 1:
                G, A = (cv2.resize(q, (round(w / cut), round(h / cut)), interpolation=cv2.INTER_AREA) for q in (G, A))
            got = looks.find(G, A)
            if not got:
                continue
            (page, x, y), tint = got
            tw, th = A.shape[1], A.shape[0]
            s, c = math.sin(turn[i]), math.cos(turn[i])
            wide, tall = size[i]
            px, py = pivot[i]
            if fixed:
                # (the engine's own axes: u to the right, v down, both turned by the sprite's rotation)
                right = unit(np.cross(face[i], along[i] if align != "Unaligned" else up))
                down = np.cross(face[i], right)
                r, d = right * c + down * s, down * c - right * s
                p = np.array([pos[i] + wide * (u - px) * r + tall * (v - py) * d for u, v in ((0, 0), (1, 0), (0, 1), (1, 1))])
                items.append((page, int(solid) + 2, p, np.array([[x, y], [x + tw, y], [x, y + th], [x + tw, y + th]], np.float32),
                              np.array([[0, 2, 1], [1, 2, 3]])))
                continue
            ox, oy = wide * (.5 - px), tall * (.5 - py)
            at = to_roblox(pos[i], scale)
            low, high = np.minimum(low, at - size[i].max() * scale / 2), np.maximum(high, at + size[i].max() * scale / 2)
            row = [page, x, y, *at, wide * scale, tall * scale, math.degrees(turn[i]), *tint, ahead[i] * scale,
                   (ox * c - oy * s) * scale, -(ox * s + oy * c) * scale]
            if axis:
                row += list(to_roblox(along[i], 1))
            rows.append([int(v) for v in row[:3]] + [round(float(v), 4) for v in row[3:]])
        if items:
            meshes.frame(f, items)
        if rows:
            frames.append({"f": f, "rows": rows})
    pages.save()
    if fixed:
        return done(L, meshes, pages)
    if not frames:
        return None, "%-18s nothing shows" % L.name
    most = max(len(q["rows"]) for q in frames)
    said = "%-18s frames %d to %d: %d cards at most (%s), %d different pictures on %d pages" % (
        L.name, frames[0]["f"], frames[-1]["f"], most, "turning round their own direction" if axis else "facing the camera", len(looks.at), pages.n)
    return {"name": L.name, "kind": "axis" if axis else "face", "stem": pages.stem, "pages": pages.n,
            "tile": [round(w / cut), round(h / cut)], "frames": frames, "box": [low.tolist(), high.tolist()]}, said


def one(job):
    cv2.setNumThreads(1)
    folder, n, opt, out, stem = job
    L = Take(folder).layers[n]
    return (mesh_layer if L.kind == "mesh" else sprite_layer)(L, opt, Path(out), stem)


def build(folder, out, name, short, studs_per_metre=1 / STUD, skip=(), exposure=0., curve="film", same=1.5, every=1, card=256, widest=200, workers=6):
    """-> play list, what to say. `skip`: layers to leave out. `every`: 2 keeps every second frame. `same`: how far apart (of 255) two
    pictures may be and still count as one. `card`: the widest picture of a sprite."""
    take, out = Take(folder), Path(out)
    if out.exists():
        for old in list(out.glob("*.png")) + list(out.glob("*.mesh")):
            old.unlink()
    out.mkdir(parents=True, exist_ok=True)
    opt = dict(scale=studs_per_metre / 100, look=dict(curve=curve, exposure=exposure), same=same, frames=take.frames, every=every, card=card, widest=widest)
    jobs = [(str(folder), n, opt, str(out), "%s_%s" % (short, "".join(c for c in L.name if c.isalnum() or c == "_")))
            for n, L in enumerate(take.layers) if L.name not in skip and L.name.split("_")[0] not in skip]
    layers, said, notes = [], [], {}
    with ProcessPoolExecutor(min(workers, max(len(jobs), 1))) as pool:
        for (_, n, *_), (layer, text) in zip(jobs, pool.map(one, jobs)):
            said.append(text)
            for note in take.layers[n].look.get("notes", []):
                notes.setdefault(note, []).append(take.layers[n].name)
            if layer:
                layer["order"] = int(take.layers[n].look.get("sortHint", 0))
                layers.append(layer)
    for note, names in notes.items():               # (a note that many layers share is said once)
        said.append("note, %s: %s" % ("all layers" if len(names) == len(jobs) > 1 else ", ".join(names), note))
    if not layers:
        raise SystemExit("\n".join(said) + "\nNothing to build.")
    last = max(q["frames"][-1]["f"] for q in layers)
    box = np.array([q.pop("box") for q in layers])
    play = {"made": "niagara-to-roblox 1", "name": name, "short": short, "fps": take.fps, "frames": last + every, "every": every,
            "most": MOST, "scale": opt["scale"], "box": [np.round(box[:, 0].min(0), 3).tolist(), np.round(box[:, 1].max(0), 3).tolist()], "layers": layers}
    (out / "play.json").write_text(json.dumps(play, separators=(",", ":")), encoding="utf-8")
    pages = sum(q["pages"] for q in layers)
    count = sum(len(f["parts"]) for q in layers if q["kind"] == "mesh" for f in q["frames"])
    busiest = max(sum(p["tris"] for q in layers if q["kind"] == "mesh" for fr in q["frames"] if fr["f"] == f for p in fr["parts"]) for f in range(last + 1))
    size = sum(p.stat().st_size for p in out.glob("*.mesh")) / 1e6
    said.append("%d frames at %g a second (%.2f s), %d meshes (%.0f MB), %d pages of 1024 x 1024, %d triangles in the busiest frame" % (
        play["frames"], take.fps, play["frames"] / take.fps, count, size, pages, busiest))
    return play, said
