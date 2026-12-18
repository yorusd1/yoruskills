"""Reads what the plugin wrote: every layer's points and pictures, frame by frame, and what every particle carried."""
import json
import zlib
from pathlib import Path

import numpy as np


class Layer:
    def __init__(self, take, about):
        self.take, self.about, self.name, self.kind = take, about, about["name"], about["kind"]
        self.look = about["about"]
        self.raw = np.memmap(take.folder / (self.name + ".bin"), np.uint8, "r")
        self.tile = tuple(int(v) for v in about["tile"])  # (wide, high) in pixels
        self.index = take.shape(about["index"], "<u4").reshape(-1, 3)
        self.flat = take.shape(about["flat"], "<f4").reshape(-1, 3, 2)  # each corner's place on the tile, 0 to 1, down
        rest = take.shape(about["rest"], "<f4").reshape(-1, 6)
        self.rest, self.rest_normal = rest[:, :3], rest[:, 3:]
        self.slot = np.zeros(len(self.index), int)
        for slot, first, count in about["parts"]:
            self.slot[int(first):int(first + count)] = int(slot)

    def _block(self, where, kind):
        return np.frombuffer(zlib.decompress(bytes(self.raw[int(where[0]):int(where[0] + where[1])])), kind)

    def alive(self, f):
        return int(self.about["frames"][f]["alive"])

    def shown(self, f):
        """Which particles of this frame the layer really draws (its mesh, its visibility tag)."""
        n = self.alive(f)
        keep = np.ones(n, bool)
        entry = self.particles(f, "meshIndex")
        if self.kind == "mesh" and len(self.look.get("meshes", [])) > 1 and entry is not None:
            keep &= entry[:, 0].astype(int) % len(self.look["meshes"]) == int(self.about["entry"])
        tag = self.particles(f, "visibility")
        if tag is not None:
            keep &= tag[:, 0].astype(int) == int(self.look.get("visibility", 0))
        return keep

    def particles(self, f, what):
        """An attribute by what it is bound to ("position", "color", "size"...): (particles, numbers), or None."""
        name = self.look["binds"].get(what, "")
        return self.take.particles(self.about["emitter"], name.split(".", 1)[-1], f)

    def paint(self, f):
        """Every particle's surface laid flat: (particles, high, wide, 4), light and cover."""
        (w, cols, per), (tw, th), n = [int(v) for v in self.about["paintSheet"]], self.tile, self.alive(f)
        out = np.zeros((n, th, tw, 4), np.float32)
        for page, where in enumerate(self.about["frames"][f]["paint"]):
            sheet = self._block(where, "<f2").reshape(-1, w, 4).astype(np.float32)
            for k in range(min(per, n - page * per)):
                y, x = divmod(k, cols)
                out[page * per + k] = sheet[y * th:(y + 1) * th, x * tw:(x + 1) * tw]
        return out

    def places(self, f):
        """Where every point of every particle's mesh really is, in centimetres: (particles, points, 3)."""
        (w, cols, per, wide, high), n = [int(v) for v in self.about["placeSheet"]], self.alive(f)
        points = int(self.about["points"])
        out = np.zeros((n, points, 3), np.float32)
        for page, where in enumerate(self.about["frames"][f]["place"]):
            sheet = self._block(where, "<f2").reshape(-1, w, 6).astype(np.float32)
            whole = (sheet[..., :3] - 1024) * 6.25 + sheet[..., 3:]
            whole[sheet[..., :3].min(-1) <= 0] = np.nan
            for k in range(min(per, n - page * per)):
                y, x = divmod(k, cols)
                block = whole[y * high:(y + 1) * high, x * wide:(x + 1) * wide]
                out[page * per + k] = block.reshape(-1, 3)[:points]
        return out


class Carried:
    """What every particle carried, frame by frame, as the plugin recorded it."""

    def __init__(self, folder, index):
        self.folder = Path(folder)
        self.about = json.loads((self.folder / index).read_text(encoding="utf-8"))
        self._sim = (self.folder / "particles.bin").read_bytes()
        self.frames, self.fps = int(self.about["frames"]), self.about["fps"]
        self._had = {}

    def alive(self, emitter, f):
        kept, e = int(self.about["kept"][f]), self.about["emitters"].get(emitter)
        return 0 if kept < 0 or e is None else int(e["alive"][kept])

    def particles(self, emitter, name, f):
        e = self.about["emitters"].get(emitter)
        a = e["attributes"].get(name) if e else None
        kept = int(self.about["kept"][f])
        if a is None or kept < 0:
            return None
        key = (emitter, name)
        if key not in self._had:
            at, size, full = [int(v) for v in a["data"]]
            data = np.frombuffer(zlib.decompress(self._sim[at:at + size]), "<f4") if size else np.zeros(0, "f4")
            w, rows, p = int(a["width"]), [], 0
            for n in e["alive"]:
                n = int(n)
                rows.append(data[p:p + w * n].reshape(w, n).T)
                p += w * n
            self._had[key] = rows
        return self._had[key][kept]


class Take(Carried):
    """A bake: the layers as they were taken apart."""

    def __init__(self, folder):
        super().__init__(folder, "take.json")
        self._shapes = (self.folder / "shapes.bin").read_bytes()
        self.layers = [Layer(self, a) for a in self.about["layers"]]

    def shape(self, where, kind):
        return np.frombuffer(zlib.decompress(self._shapes[int(where[0]):int(where[0] + where[1])]), kind)


class Trace(Carried):
    """A system that only ran, unseen: who is alive when, and how far it all reaches."""

    def __init__(self, folder):
        super().__init__(folder, "trace.json")
        self.renderers = self.about["renderers"]

    def reach(self, r, f, widest=200):
        """The box round what one renderer draws in a frame, in centimetres: (low, high), or None."""
        look, n = r["about"], self.alive(r["emitter"], f)
        if not n or look["kind"] not in ("mesh", "sprite") or not look["enabled"]:
            return None
        get = lambda what: self.particles(r["emitter"], look["binds"].get(what, "").split(".", 1)[-1], f)
        pos = get("position")
        if pos is None or not len(pos):
            return None
        if look["kind"] == "sprite":
            size = get("size")
            half = np.full((len(pos), 1), 25.) if size is None else np.linalg.norm(size, axis=1, keepdims=True) / 2
            keep = half[:, 0] < widest * 50
            if not keep.any():
                return None
            return (pos - half)[keep].min(0), (pos + half)[keep].max(0)
        boxes = [np.array(m["box"], float).reshape(2, 3) for m in look["meshes"] if "box" in m]
        if not boxes:
            return pos.min(0), pos.max(0)
        low, high = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
        scale, turned = get("scale"), get("orientation")
        scale = np.ones((len(pos), 3)) if scale is None else np.abs(scale)
        if turned is not None and np.abs(turned[:, :3]).max() > 1e-3:   # (turned any way: a ball round it)
            far = np.linalg.norm(np.maximum(np.abs(low), np.abs(high)) * scale, axis=1, keepdims=True)
            return (pos - far).min(0), (pos + far).max(0)
        return (pos + low * scale).min(0), (pos + high * scale).max(0)
