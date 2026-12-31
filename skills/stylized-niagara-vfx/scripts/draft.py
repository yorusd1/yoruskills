"""Draw an effect without the engine: meshes, your own shading rule, lamps and tone curve, on the processor.

    python scripts/draft.py scene.py rows.jpg --times 0.05,0.1,0.2,0.4 --columns 4
    python scripts/draft.py scene.py film.mp4 --from 0 --to 1.5 --fps 60 --jobs 4
    python scripts/draft.py scene.py shapes.jpg --times 0.1,0.2 --shape --only bolt

`scripts/draft_example.py` is a complete scene. A scene file imports this one and names, for a moment t in seconds:

    camera(t)   dict(eye, look, fov)              centimetres, x forward, y right, z up, fov across the picture in degrees
    layers(t)   [Layer(name, mesh, shade), ...]   drawn in this order
    solids(t)   [Solid(mesh, colour), ...]        hide the effect and take its light (optional)
    lamps(t)    [(place, colour, reach), ...]     (optional)
    place(t)    dict(ambient, sun, floor, sky, haze), linear colours, floor=None for no floor at z = 0 (optional)
    show(light) your post process: linear light in, 0 to 1 as it looks on the screen out (optional)

shade(p) gets the spots a layer covers: p.uv, p.at, p.normal, p.view and p.pixel, the size of one picture point there
in centimetres. It gives back (light, cover): light is added, cover hides what lies behind, as in a premultiplied
material. A body is light = colour * cover, a glow has cover 0, and one layer can carry both.
--shape draws the effect alone as a black shape, cut by how light it looks. Read those pictures for chance figures.
What a draft can't show: shadows, outlines, cost. Triangles that reach behind the lens are left out.
Needs Python 3 with NumPy and OpenCV, and ffmpeg for a film that every player opens.
"""
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from typing import Callable, NamedTuple

import cv2
import numpy as np

sys.modules.setdefault("draft", sys.modules[__name__])          # a scene that says "import draft" gets this very file
NEAR = 5.0


class Mesh(NamedTuple):
    points: np.ndarray          # n x 3
    uv: np.ndarray              # n x 2
    tris: np.ndarray            # m x 3


class Layer(NamedTuple):
    name: str
    mesh: Mesh
    shade: Callable


class Solid(NamedTuple):
    mesh: Mesh
    colour: tuple


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def axes(camera):
    """Right, up and forward of the camera."""
    f = unit(np.subtract(camera["look"], camera["eye"]))
    r = np.cross((0, 0, 1), f)
    r = unit(r if np.linalg.norm(r) > 1e-4 else (0, 1, 0))
    return np.stack([r, np.cross(f, r), f])


# --- shapes ----------------------------------------------------------------------------------------------------------

def grid(points):
    """A mesh from rows of points (rows x columns x 3). uv.x runs along the rows, uv.y across them."""
    points = np.asarray(points, float)
    a, b = points.shape[:2]
    i = np.arange((a - 1) * b).reshape(a - 1, b)[:, :-1].ravel()
    u, v = np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing="ij")
    return Mesh(points.reshape(-1, 3), np.stack([u.ravel(), v.ravel()], 1), np.concatenate([np.stack([i, i + 1, i + b], 1), np.stack([i + 1, i + b + 1, i + b], 1)]))


def ribbon(path, widths, camera=None, side=None):
    """A strip along a path. It turns its face to the camera, or lies with its width along `side`."""
    path, widths = np.asarray(path, float), np.broadcast_to(np.asarray(widths, float), (len(path),))
    if side is None:
        side = np.cross(np.gradient(path, axis=0), np.asarray(camera["eye"], float) - path)
    half = unit(np.broadcast_to(side, path.shape)) * widths[:, None] / 2
    return grid(np.stack([path - half, path + half], 1))


def card(at, wide, high, camera):
    r, u, _ = axes(camera)
    at = np.asarray(at, float)
    return grid(np.stack([[at - r * wide / 2 + u * high / 2, at + r * wide / 2 + u * high / 2], [at - r * wide / 2 - u * high / 2, at + r * wide / 2 - u * high / 2]]))


def ball(at, radius, fine=32):
    a, b = np.meshgrid(np.linspace(0, np.pi, fine // 2 + 1), np.linspace(0, 2 * np.pi, fine + 1), indexing="ij")
    return grid(np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1) * radius + np.asarray(at, float))


def box(at, size, turn=0.0):
    """`at` is the middle of the foot, turn in degrees round the upright axis."""
    c = np.array([[x, y, z] for z in (0, 1) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]) * np.asarray(size, float)
    a = np.radians(turn)
    c = c @ np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) + np.asarray(at, float)
    q = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    return Mesh(c[np.array(q).ravel()], np.tile([[0, 0], [1, 0], [1, 1], [0, 1.0]], (5, 1)), np.array([[k, k + 1, k + 2, k, k + 2, k + 3] for k in range(0, 20, 4)]).reshape(-1, 3))


# --- for shading -----------------------------------------------------------------------------------------------------

def smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def ramp(x, stops):
    """Colours between stops [(place, (r, g, b)), ...], linear light."""
    return np.stack([np.interp(x, [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], -1)


def noise(at, seed=0, octaves=3):
    """Smooth noise, 0 to 1, from two or three numbers a spot. A whole-number hash: the same rule works in HLSL."""
    at, out, gain, full = np.atleast_2d(at), 0.0, 1.0, 0.0
    for k in range(octaves):
        q = at * 2 ** k + 31.7 * (k + 1)
        cell = np.floor(q)
        f, cell = q - cell, cell.astype(np.int64).astype(np.uint32)
        f = f * f * (3 - 2 * f)
        for corner in range(2 ** at.shape[1]):
            h, w = np.full(len(at), (seed * 7919 + k * 104729 + 1) & 0xFFFFFFFF, np.uint32), gain
            for d in range(at.shape[1]):
                on = corner >> d & 1
                h = (h ^ (cell[:, d] + np.uint32(on))) * np.uint32(16777619)
                h = (h ^ (h >> np.uint32(15))) * np.uint32(2246822519)
                w = w * (f[:, d] if on else 1 - f[:, d])
            out = out + w * ((h ^ (h >> np.uint32(13))) & np.uint32(0xFFFF)) / 65535.0
        full += gain
        gain *= 0.5
    return out / full


def picture(path):
    """A texture as numbers from 0 to 1, for sample()."""
    p = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if p is None:
        raise SystemExit(f"cannot read {path}")
    p = p.astype(np.float32) / (65535.0 if p.dtype == np.uint16 else 255.0)
    return p[..., None] if p.ndim == 2 else p[..., [2, 1, 0] + ([3] if p.shape[2] == 4 else [])]


def sample(p, uv, wrap=False):
    """Channels of a picture() at uv, smooth between its points. Outside it is empty unless it wraps."""
    h, w = p.shape[:2]
    x, y = uv[:, 0] * w - 0.5, uv[:, 1] * h - 0.5
    x0, y0, out = np.floor(x).astype(int), np.floor(y).astype(int), 0.0
    for i in (0, 1):
        for j in (0, 1):
            a, b = x0 + i, y0 + j
            here = (1 - abs(x - a)) * (1 - abs(y - b))
            if not wrap:
                here = here * ((a >= 0) & (a < w) & (b >= 0) & (b < h))
            out = out + here[:, None] * p[b % h, a % w]
    return out


# --- drawing ---------------------------------------------------------------------------------------------------------

def spots(mesh, camera, w, h, depth):
    """Every picture point a mesh covers in front of `depth`: which one, how far, and what the shading needs."""
    points, uv, tris = (np.asarray(v) for v in mesh)
    eye, ax, tx = np.asarray(camera["eye"], float), axes(camera), np.tan(np.radians(camera["fov"]) / 2)
    q = (points - eye) @ ax.T
    tris = tris[(q[tris, 2] > NEAR).all(1)]
    z = np.maximum(q[:, 2], NEAR)
    x, y, i = (0.5 + 0.5 * q[:, 0] / z / tx) * w, h / 2 - 0.5 * q[:, 1] / z / tx * w, 1 / z
    x, y, i = x[tris], y[tris], i[tris]
    x0, x1 = np.clip(np.ceil(x.min(1) - 0.5), 0, w).astype(int), np.clip(np.floor(x.max(1) - 0.5), -1, w - 1).astype(int)
    y0, y1 = np.clip(np.ceil(y.min(1) - 0.5), 0, h).astype(int), np.clip(np.floor(y.max(1) - 0.5), -1, h - 1).astype(int)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    many = np.maximum(x1 - x0 + 1, 0) * np.maximum(y1 - y0 + 1, 0) * (np.abs(area) > 1e-9)
    got, part = [], np.cumsum(many) // 4_000_000
    for g in np.unique(part[many > 0]):
        k = np.nonzero((part == g) & (many > 0))[0]
        n = many[k]
        t = np.repeat(k, n)
        step, wide = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n), (x1 - x0 + 1)[t]
        px, py = x0[t] + step % wide, y0[t] + step // wide
        cx, cy = px + 0.5, py + 0.5
        a = ((x[t, 1] - cx) * (y[t, 2] - cy) - (x[t, 2] - cx) * (y[t, 1] - cy)) / area[t]
        b = ((x[t, 2] - cx) * (y[t, 0] - cy) - (x[t, 0] - cx) * (y[t, 2] - cy)) / area[t]
        ok = (a >= 0) & (b >= 0) & (a + b <= 1)
        px, py, t, a, b = px[ok], py[ok], t[ok], a[ok], b[ok]
        by = np.stack([a, b, 1 - a - b], 1) * i[t]
        far = 1 / by.sum(1)
        ok = far <= depth[py, px] * 1.0002
        got.append((py[ok] * w + px[ok], far[ok], t[ok], by[ok] * far[ok, None]))
    if not got or not sum(len(g[0]) for g in got):
        return None
    pix, far, t, by = (np.concatenate(v) for v in zip(*got))
    corner = tris[t]
    at = np.einsum("nk,nkd->nd", by, points[corner])
    normal = unit(np.cross(points[tris[:, 1]] - points[tris[:, 0]], points[tris[:, 2]] - points[tris[:, 0]]))[t]
    view = unit(eye - at)
    normal = np.where((normal * view).sum(1, keepdims=True) < 0, -normal, normal)
    return SimpleNamespace(pix=pix, far=far, uv=np.einsum("nk,nkd->nd", by, uv[corner]), at=at, normal=normal, view=view, pixel=far * 2 * tx / w)


def lit(at, normal, colour, lamps, about):
    sun = np.maximum(normal @ unit((-0.45, -0.55, 0.7)), 0)[:, None]
    light = np.asarray(about["ambient"], float) + sun * np.asarray(about["sun"], float)
    for where, strength, reach in lamps:
        way = np.asarray(where, float) - at
        off = np.linalg.norm(way, axis=1, keepdims=True)
        light = light + np.maximum((normal * way).sum(1, keepdims=True) / np.maximum(off, 1), 0) * np.asarray(strength, float) / (1 + (off / reach) ** 2) ** 2
    return light * np.asarray(colour, float)


def show(light):
    """A plain post process: colours stay themselves up to 1, keep their hue above it and turn white from 2 to 6."""
    top = light.max(-1, keepdims=True)
    c = np.where(top > 1, light / np.maximum(top, 1e-6), light)
    c = c + (1 - c) * smooth(2.0, 6.0, top)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0.0031308) ** (1 / 2.4) - 0.055)


DAY = dict(ambient=(0.35, 0.35, 0.40), sun=(0.75, 0.70, 0.62), floor=(0.42, 0.38, 0.33), sky=(0.16, 0.24, 0.36), haze=(0.55, 0.55, 0.52))


def draw(scene, t, w, h, over=2, only=None, shape=False):
    """One picture, 8 bit, blue green red."""
    ask = lambda name, default: getattr(scene, name)(t) if hasattr(scene, name) else default
    camera, W, H = scene.camera(t), w * over, h * over
    about, lamps, depth = {**DAY, **ask("place", {})}, ask("lamps", []), np.full((H, W), np.inf)
    ax, tx = axes(camera), np.tan(np.radians(camera["fov"]) / 2)
    sx, sy = np.meshgrid(((np.arange(W) + 0.5) / W * 2 - 1) * tx, (H - 2 * np.arange(H) - 1) / W * tx)
    way = sx[..., None] * ax[0] + sy[..., None] * ax[1] + ax[2]
    rise = np.clip(unit(way)[..., 2:] * 2.5, 0, 1)
    c = np.asarray(about["haze"], float) * (1 - rise) + np.asarray(about["sky"], float) * rise
    if about["floor"] is not None:
        down = way[..., 2] < -1e-6
        far = np.where(down, -camera["eye"][2] / np.where(down, way[..., 2], -1), np.inf)
        down &= (far > NEAR) & (far < 60000)
        depth[down] = far[down]
        at = np.asarray(camera["eye"], float) + way[down] * far[down, None]
        thin = far[down] * 2 * tx / W          # joints every two metres, to judge place and size by
        joint = np.minimum(*(np.abs((at[:, k] + 100) % 200 - 100) for k in (0, 1)))
        tile = np.asarray(about["floor"], float) * (1 - 0.25 * np.clip(1.5 - joint / np.maximum(thin, 1.5), 0, 1) * np.clip(8 / thin, 0, 1))[:, None]
        mist = np.clip(far[down] / 30000, 0, 1)[:, None]
        c[down] = lit(at, np.tile([0, 0, 1.0], (len(at), 1)), 1.0, lamps, about) * tile * (1 - mist) + np.asarray(about["haze"], float) * mist
    c = c.reshape(-1, 3)
    stands = [(s, spots(s.mesh, camera, W, H, depth)) for s in ask("solids", [])]
    for _, p in stands:
        if p is not None:
            np.minimum.at(depth.reshape(-1), p.pix, p.far)
    for s, p in stands:
        if p is not None:
            front = p.far <= depth.reshape(-1)[p.pix] * 1.00001
            c[p.pix[front]] = lit(p.at[front], p.normal[front], s.colour, lamps, about)
    if shape:
        c[:] = 0
    for layer in scene.layers(t):
        p = None if only and layer.name not in only else spots(layer.mesh, camera, W, H, depth)
        if p is None:
            continue
        light, cover = layer.shade(p)
        light, cover = np.broadcast_to(np.asarray(light, float), p.at.shape), np.clip(np.broadcast_to(np.asarray(cover, float), p.pix.shape), 0, 1)
        order = np.lexsort((-p.far, p.pix))          # where a layer lies over itself: the far side first
        pix = p.pix[order]
        first = np.concatenate([[True], pix[1:] != pix[:-1]])
        rank = np.arange(len(pix)) - np.maximum.accumulate(np.where(first, np.arange(len(pix)), 0))
        for r in range(rank.max() + 1):
            k = rank == r
            c[pix[k]] = light[order][k] + c[pix[k]] * (1 - cover[order][k, None])
    c = c.reshape(H, W, 3).astype(np.float32)
    finish = getattr(scene, "show", show)
    if shape:          # by lightness: cut at its halo every glowing thing is a sausage
        seen = finish(c) @ np.array([0.2126, 0.7152, 0.0722])
        return cv2.cvtColor(cv2.resize(np.where(seen > 0.55, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_GRAY2BGR)
    small = cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA)
    top = small.max(-1, keepdims=True)
    hot = np.minimum(small, 60) * np.clip((top - 1.2) / 2, 0, 1)
    glow = sum(k * cv2.GaussianBlur(hot, (0, 0), h * s) for k, s in ((0.16, 0.004), (0.07, 0.014), (0.03, 0.05)))
    seen = finish(c + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR))
    seen = cv2.resize(np.clip(seen, 0, 1).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    return np.round(seen[..., ::-1] * 255).astype(np.uint8)


# --- pictures and films ----------------------------------------------------------------------------------------------

def load(path):
    path = os.path.abspath(path)
    sys.path[:0] = [os.path.dirname(path), os.path.dirname(os.path.abspath(__file__))]
    spec = importlib.util.spec_from_file_location("scene", path)
    scene = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scene)
    return scene


def one(job):
    path, t, rest = job
    if one.path != path:
        cv2.setNumThreads(1)
        one.scene, one.path = load(path), path
    return draw(one.scene, t, *rest)


one.scene = one.path = None


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("scene"), a.add_argument("out")
    a.add_argument("--times", help="moments in seconds, with commas, for one sheet")
    a.add_argument("--from", dest="start", type=float, default=0.0), a.add_argument("--to", type=float, default=1.0)
    a.add_argument("--fps", type=int, default=60), a.add_argument("--columns", type=int, default=4)
    a.add_argument("--size", default=None, help="width x height, 640x360 for a sheet and 960x540 for a film if left out")
    a.add_argument("--over", type=int, default=2, help="picture points drawn for each one shown, along each side")
    a.add_argument("--only", help="names of layers, with commas"), a.add_argument("--shape", action="store_true")
    a.add_argument("--jobs", type=int, default=2, help="programs at once")
    o = a.parse_args()
    w, h = (int(v) for v in (o.size or ("640x360" if o.times else "960x540")).lower().split("x"))
    times = [float(v) for v in o.times.split(",")] if o.times else [o.start + k / o.fps for k in range(round((o.to - o.start) * o.fps))]
    jobs = [(o.scene, t, (w, h, o.over, set(o.only.split(",")) if o.only else None, o.shape)) for t in times]
    with ProcessPoolExecutor(min(o.jobs, len(jobs))) as pool:
        drawn = pool.map(one, jobs)
        if o.times:
            cells = list(drawn)
            for c, t in zip(cells, times):
                for colour, thick in (((0, 0, 0), 1),) if o.shape else (((0, 0, 0), 4), ((255, 255, 255), 1)):
                    cv2.putText(c, f"{t:.3f} s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, thick, cv2.LINE_AA)
            cells += [np.zeros_like(cells[0])] * (-len(cells) % o.columns)
            cv2.imwrite(o.out, np.vstack([np.hstack(cells[k:k + o.columns]) for k in range(0, len(cells), o.columns)]), [cv2.IMWRITE_JPEG_QUALITY, 92])
        elif shutil.which("ffmpeg"):
            f = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(o.fps), "-i", "-",
                                  "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", o.out], stdin=subprocess.PIPE)
            for c in drawn:
                f.stdin.write(c.tobytes())
            f.stdin.close()
            if f.wait():
                raise SystemExit("ffmpeg could not write the film")
        else:
            f = cv2.VideoWriter(o.out, cv2.VideoWriter_fourcc(*"mp4v"), o.fps, (w, h))
            for c in drawn:
                f.write(c)
            f.release()
    print(f"{o.out}: {len(times)} pictures, {w} x {h}")


if __name__ == "__main__":
    main()
