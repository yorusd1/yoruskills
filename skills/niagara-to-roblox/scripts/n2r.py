"""Niagara to Roblox, one step at a time. Every effect has a folder of its own in <home>/work, and is called by its short name after `look`.

  setup --project X.uproject [--engine folder]     once: finds the engine, builds the plugin (Visual Studio's C++ tools needed)
  systems                                          the project's Niagara systems
  look /Game/Path/NS_Thing [--seconds 5]           what it is made of, when it shows, how large it gets; a contact sheet to look at
                                                   (--without Floor,Sky leaves layers out that belong to the showroom, not to the effect)
  bake thing [--first N --frames N --fps 60]       takes it apart: every layer, every frame (--detail 2 for pictures twice as fine)
  build thing [--skip A,B] [--scale 3.5714]        meshes, pictures and the play list for Roblox
  film thing                                       Niagara's own picture of it, through the review cameras: "cast" and "circle"
  push thing                                       puts the kit where Studio can read it; prints the line to run in Studio
  grab thing cast [--window title]                 films Studio's window while shared.N2R.Film("cast") runs there
  compare thing                                    Niagara and Studio beside each other: numbers, a video, a sheet of moments
  watch thing                                      what is known about it"""
import argparse
import json
import math
import re
import shutil
import sys
import time
from pathlib import Path

try:
    import cv2
    import numpy as np
    from PIL import Image
    import scipy  # noqa: F401
except ImportError as e:
    raise SystemExit("A Python package is missing (%s): pip install numpy scipy pillow opencv-python" % e.name)

import engine

HERE, SKILL = Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent
WORK = engine.no_spaces(engine.HOME / "work")
FOV = 60.  # across the picture


def home(name):
    return WORK / re.sub(r"\W+", "", name).lower()


def note(effect, **new):
    """What is known about an effect, kept from step to step."""
    path = home(effect) / "effect.json"
    had = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if new:
        had.update(new)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(had, indent=1), encoding="utf-8")
    if not had:
        raise SystemExit("Nothing is known about %s yet: first n2r.py look <its path in the project>" % effect)
    return had


def settings(path, **what):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(what), encoding="utf-8")
    return path.as_posix()


def stand(middle, radius, fov=FOV, wide=16 / 9, way=(-.50, -.80, .34)):
    """A camera that has a ball in view: in front, to the side, a little above (Unreal looks along +X, so effects mostly point there)."""
    way = np.array(way) / np.linalg.norm(way)
    half = math.atan(math.tan(math.radians(fov) / 2) / wide)
    return (np.array(middle) + way * radius / math.sin(half) * 1.04).tolist()


def look_of(e):
    from look import Look
    return Look(e.get("curve", "film"), e.get("exposure", 0.))


def developed(raw, w, h, look):
    for frame in np.memmap(raw, "<f2", "r").reshape(-1, h, w, 4):
        yield np.round(look.shown(np.maximum(np.nan_to_num(np.asarray(frame[..., :3], np.float32)), 0)) * 255).astype(np.uint8)


def sheet_of(frames, names, cols, path):
    h, w = frames[0].shape[:2]
    rows = -(-len(frames) // cols)
    out = np.full((rows * (h + 4), cols * (w + 4), 3), 45, np.uint8)
    for k, (f, n) in enumerate(zip(frames, names)):
        y, x = divmod(k, cols)
        f = f.copy()
        cv2.putText(f, str(n), (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 220, 90), 1, cv2.LINE_AA)
        out[y * (h + 4):y * (h + 4) + h, x * (w + 4):x * (w + 4) + w] = f
    Image.fromarray(out).save(path)


def setup(a):
    project = Path(a.project).resolve()
    if not project.exists():
        raise SystemExit("There is no project at %s" % project)
    folder, version = (a.engine, engine.version_of(a.engine)) if a.engine else engine.engine_of(project)
    print("project  %s\nengine   Unreal %s in %s" % (project, version, folder))
    plugin = Path(a.plugin) if a.plugin else engine.build(folder, version)
    engine.config(project=project.as_posix(), engine=Path(folder).as_posix(), plugin=Path(plugin).as_posix(), version=version)
    print("plugin   %s\nReady. Next: python n2r.py systems" % plugin)


def systems(a):
    for s in engine.run([{"do": "list"}], "systems")["systems"]:
        print(s)


def asset(path):
    """The system's path in the project. (Git's shell on Windows turns /Game/... into a folder of its own: turned back here.)"""
    path = path.replace("\\", "/")
    made = re.match(r"^[A-Za-z]:/.*?/(?:Git|msys64|msys2)(/.*)$", path)
    return (made.group(1) if made else path).split(".")[0]


def look(a):
    from take import Trace
    a.system = asset(a.system)
    name = a.name or re.sub(r"^(NS|FX|P)_", "", a.system.rstrip("/").split("/")[-1].split(".")[0])
    to = home(name)
    ticks = int(a.seconds * a.fps)
    basis = dict(fps=a.fps, sub=a.sub, seed=a.seed)
    print("running it unseen for %g s" % a.seconds, flush=True)
    engine.run([{"do": "trace", "system": a.system, "settings": settings(to / "trace.json", out=(to / "trace").as_posix(), frames=ticks, skip=0, **basis)}], "look")
    t = Trace(to / "trace")
    without = [n for n in (a.without or "").split(",") if n]
    low, high, lives = np.full(3, np.inf), np.full(3, -np.inf), []
    for r in t.renderers:
        look_, many = r["about"], [t.alive(r["emitter"], f) for f in range(ticks)]
        on = [f for f in range(ticks) if many[f]]
        boxes = [b for b in (t.reach(r, f) for f in on[::max(1, len(on) // 40)]) if b]
        what = "%s%s" % (look_["kind"], "" if look_["enabled"] else " (off)")
        if look_["kind"] == "mesh":
            what += " of %s triangles" % "/".join(str(int(m["triangles"])) for m in look_["meshes"])
        elif look_["kind"] == "sprite":
            what += ", %s, %s" % (look_["facing"], look_["alignment"])
        wears = ", ".join(sorted({w.get("blend", "?").replace("BLEND_", "").lower() + ("" if w.get("unlit", True) else " and lit") for w in look_["wears"]}))
        size, out = "", r["name"] in without or r["emitter"] in without
        if on and not boxes and look_["kind"] == "sprite" and not out:
            # (cards hundreds of metres wide are a trick with the screen, or the study's own backdrop: nothing that stands in the world)
            without.append(r["name"])
            out = True
        if boxes:
            l, h = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
            size = "%.1f x %.1f x %.1f m" % tuple((h - l) / 100)
            if not out:
                low, high = np.minimum(low, l), np.maximum(high, h)
        size += " LEFT OUT" if out else ""
        print("  %-20s %-48s %-14s %s" % (r["name"], what, wears, "never alive" if not on else "%d at most, ticks %d to %d, %s" % (max(many), on[0], on[-1], size)))
        for line in look_["notes"]:
            print("  %-20s ! %s" % ("", line))
        if on and look_["enabled"] and not out:
            lives += [on[0], on[-1]]
    if not lives or not np.isfinite(low).all():
        raise SystemExit("Nothing of it could be seen: no mesh or sprite was ever alive.")
    middle, radius = (low + high) / 2, float(np.linalg.norm(high - low) / 2)
    first, last = min(lives), max(lives)
    w, h, every = 480, 270, max(1, (last - first + 1) // 400)
    shown = list(range(first, last + 1, every))
    # Where it really is and how large: a mesh's own box says little once its material has moved its points, so four cameras look at it
    # and it is whatever all of them see.
    def film_of(shots, name):
        engine.run([{"do": "film", "system": a.system, "settings": settings(to / "lookfilm.json", out=(to / "look").as_posix(), width=w, height=h, shots=shots,
                                                                             skip=0, without=without, **basis)}], name)
        return np.array([f for f in developed(to / "look/film.f16", w, h, look_of({}))])
    coarse, per = shown[::max(1, len(shown) // 60)], math.tan(math.radians(FOV) / 2) / (w / 2)

    def turned(u, way=(-.50, -.80, .34)):
        x, y, z = way
        return (x * math.cos(u) - y * math.sin(u), x * math.sin(u) + y * math.cos(u), z)
    ways = [turned(0), turned(math.pi * 2 / 3), turned(math.pi * 4 / 3), (-.17, -.27, .95)]   # (from three sides and from above)

    def seen_at(points, eye, target):
        """Where points of space stand in a camera's picture, in pixels."""
        ahead = (target - eye) / np.linalg.norm(target - eye)
        right = np.cross([0., 0., 1.], ahead) / np.linalg.norm(np.cross([0., 0., 1.], ahead))
        v = points - eye
        depth = np.maximum(v @ ahead, 1e-3)
        return w / 2 + (v @ right) / depth / per, h / 2 - (v @ np.cross(ahead, right)) / depth / per

    for again in range(7):
        eyes = [np.array(stand(middle, radius, way=v)) for v in ways]
        lit = (film_of([[k, *eye, *map(float, middle), FOV] for k in coarse for eye in eyes], "look").max(-1) > 14).reshape(len(coarse), len(ways), h, w).any(0)
        cut = False
        for q in lit:
            rows, cols = np.nonzero(q.any(1))[0], np.nonzero(q.any(0))[0]
            cut = cut or not len(rows) or rows[0] == 0 or cols[0] == 0 or rows[-1] == h - 1 or cols[-1] == w - 1
        if cut:                                    # (it leaves a picture, or a camera misses it: from further away)
            if again == 6:
                raise SystemExit("It could not be framed: it never stood whole in the picture. Is it drawn at all in the editor? (--seconds, --without)")
            radius *= 2.5
            continue
        # everything that all the cameras see inside what was lit: the effect is somewhere in there, wherever its points were moved to
        side = radius * 2
        g = np.linspace(-side, side, 72)
        grid = (middle + np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)).astype(np.float32)
        keep = np.ones(len(grid), bool)
        fat = max(3, int(math.ceil(side * 2 / 71 / (np.linalg.norm(eyes[0] - middle) * per))) | 1)   # (the grid's spacing as a camera sees it: no thin spike slips between its points)
        for eye, q in zip(eyes, lit):
            q = cv2.dilate(q.astype(np.uint8), np.ones((fat, fat), np.uint8)) > 0
            x, y = seen_at(grid, eye.astype(np.float32), middle.astype(np.float32))
            xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
            ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
            keep &= ok
            keep[ok] &= q[yi[ok], xi[ok]]
        hull = grid[keep].astype(np.float64)
        if len(hull) < 60:                          # (still a speck in these pictures: nearer first, towards where the lines of sight meet)
            rays = []
            for eye, q in zip(eyes[:2], lit[:2]):
                rows, cols = np.nonzero(q.any(1))[0], np.nonzero(q.any(0))[0]
                ahead = (middle - eye) / np.linalg.norm(middle - eye)
                right = np.cross([0., 0., 1.], ahead) / np.linalg.norm(np.cross([0., 0., 1.], ahead))
                way = ahead + right * ((cols[0] + cols[-1] + 1) / 2 - w / 2) * per - np.cross(ahead, right) * ((rows[0] + rows[-1] + 1) / 2 - h / 2) * per
                rays.append((eye, way / np.linalg.norm(way), max(rows[-1] - rows[0] + 1, (cols[-1] - cols[0] + 1) * 9 / 16) / h))
            (p1, d1, f1), (p2, d2, f2) = rays
            gap, along = p1 - p2, float(d1 @ d2)
            s1, s2 = (along * (d2 @ gap) - d1 @ gap) / (1 - along * along), (d2 @ gap - along * (d1 @ gap)) / (1 - along * along)
            middle, radius = (p1 + s1 * d1 + p2 + s2 * d2) / 2, radius * max(f1, f2, .02) * 2.2
            continue
        aim = (hull.min(0) + hull.max(0)) / 2

        def fits(r):
            for u in np.linspace(0, 2 * math.pi, 24, endpoint=False):
                x, y = seen_at(hull, np.array(stand(aim, r, way=turned(u))), aim)
                if x.min() < w * .05 or x.max() > w * .95 or y.min() < h * .06 or y.max() > h * .94:
                    return False
            return True
        low_, high_ = side / 200, side * 4
        for _ in range(24):
            mid = math.sqrt(low_ * high_)
            low_, high_ = (low_, mid) if fits(mid) else (mid, high_)
        settled = radius / 1.4 < high_ < radius * 1.4 and np.linalg.norm(aim - middle) < .25 * radius
        middle, radius = aim, float(high_)
        if settled:
            break
    print("  it stands at %s cm and fills a ball about %.1f m across" % (np.round(middle).astype(int).tolist(), radius * 2 / 100), flush=True)
    eye = stand(middle, radius)
    frames = list(film_of([[k, *eye, *map(float, middle), FOV] for k in shown], "look"))
    lit = np.array([f.max(-1) > 14 for f in frames])
    if not lit.any():
        raise SystemExit("It runs, but nothing showed on black from %s. Is it drawn at all in the editor?" % np.round(eye))
    much = lit.mean((1, 2))
    on = [k for k, m in zip(shown, much) if m * w * h >= 3]   # (a few lit dots count: an effect often begins and ends with sparks)
    pick = [int(round(v)) for v in np.linspace(0, len(shown) - 1, 40)] if len(shown) > 40 else range(len(shown))
    pick = sorted(set(pick))
    sheet_of([frames[k] for k in pick], [shown[k] for k in pick], 5, to / "look.png")
    ends = on[-1] < ticks - 1 - every
    e = dict(system=a.system, name=name, first=max(on[0] - 1, 0), eye=stand(middle, radius), aim=list(map(float, middle)), radius=radius, loop=not ends, without=without, **basis)
    if ends:
        e["frames"] = on[-1] - e["first"] + 2
        print("It shows from tick %d to %d (%.2f s)." % (on[0], on[-1], (on[-1] - on[0] + 1) / a.fps))
    else:
        small = np.stack([cv2.resize(f, (48, 27), interpolation=cv2.INTER_AREA) for f in frames]).astype(np.float32).reshape(len(frames), -1)
        start = len(frames) // 3
        best = min(((np.abs(small[s] - small[s + n]).mean() + np.abs(small[s + 1] - small[s + n - 1 + 1 + (s + n + 1 < len(frames))]).mean() if s + n + 1 < len(frames) else 1e9) + 8. / n, s, n)
                   for s in range(start, len(frames) - 20) for n in range(20, min(150, len(frames) - s - 2)))
        e["first"], e["frames"] = shown[best[1]], best[2] * every
        print("It doesn't end within %g s. The loop that closes best: from tick %d, %d frames. (For one that ends later: --seconds.)" % (a.seconds, e["first"], e["frames"]))
    note(name, **e)
    print("Look at %s, then: python n2r.py bake %s     (first %d, frames %d; say --first and --frames to choose others)" % (to / "look.png", home(name).name, e["first"], e["frames"]))


def stretch_of(L, frames):
    """How far a mesh layer's picture reaches over its real, bent shape: centimetres across the picture and down it, when it is largest."""
    e1, e2 = L.flat[:, 1] - L.flat[:, 0], L.flat[:, 2] - L.flat[:, 0]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    flat, best = np.abs(det) > 1e-9, None
    for f in frames:
        place, us, vs, ws = L.places(f), 0., 0., 0.
        for one in place[::max(1, len(place) // 24)]:
            c = one[L.index]
            d1, d2 = c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]
            ok = flat & np.isfinite(d1).all(-1) & np.isfinite(d2).all(-1)
            if not ok.any():
                continue
            du = (d1[ok] * e2[ok, 1:2] - d2[ok] * e1[ok, 1:2]) / det[ok, None]
            dv = (d2[ok] * e1[ok, 0:1] - d1[ok] * e2[ok, 0:1]) / det[ok, None]
            area = np.linalg.norm(np.cross(d1[ok], d2[ok]), axis=-1).astype(np.float64)
            us, vs, ws = us + float(((du.astype(np.float64) ** 2).sum(-1) * area).sum()), vs + float(((dv.astype(np.float64) ** 2).sum(-1) * area).sum()), ws + float(area.sum())
        if ws > 0 and (best is None or us * vs / ws ** 2 > (best[0] * best[1]) ** 2):
            best = ((us / ws) ** .5, (vs / ws) ** .5)
    return best


def snapped(w, h):
    """A picture's size as the pages like it: whole strips of a page's height when it is tall, strips that fill a page's width beside each other."""
    if h > 1020:
        h = 980 * min(4, math.ceil(h / 980))
    else:
        h = max(16, round(h / 4) * 4)
    if w > 1020:
        w = 980 * min(4, math.ceil(w / 980))
    else:
        w = max(16, round(w / 4) * 4)
        fit = (1024 // max(1, round(1024 / (w + 4))) - 4) // 4 * 4
        if h >= 900 and abs(fit - w) <= .15 * w:
            w = fit
    return [int(w), int(h)]


def sized(e, to, what, given, detail):
    """Each mesh layer's picture, sized by the layer itself: a texel for every pixel the review camera sees of it. A quick first take measures how
    large and how stretched the material really makes each one; the mesh's own size says little about that."""
    from take import Take
    k = max(1, min(12, e["frames"] // 7))
    shutil.rmtree(to / "measure", ignore_errors=True)
    quick = dict(what, out=(to / "measure").as_posix(), fps=e["fps"] / k, sub=e["sub"] * k, frames=-(-e["frames"] // k), tiles={"mesh": 16, "sprite": 16})
    print("measuring how large each layer really gets", flush=True)
    engine.run([{"do": "bake", "system": e["system"], "settings": settings(to / "measure.json", **quick)}], "bake")
    t = Take(to / "measure")
    pixel = 2 * float(np.linalg.norm(np.array(e["eye"]) - np.array(e["aim"]))) * math.tan(math.radians(FOV) / 2) / e.get("size", [1280, 720])[0]
    out = {}
    for L in t.layers:
        if L.kind != "mesh" or L.name in given:
            continue
        reach = stretch_of(L, [f for f in range(t.frames) if L.alive(f)])
        if not reach:
            continue
        w, h = snapped(reach[0] / pixel * detail, reach[1] / pixel * detail)
        out[L.name] = [w, h]
        print("  %-18s %4d x %4d: a texel covers %.1f x %.1f cm of it" % (L.name, w, h, reach[0] / w, reach[1] / h))
    print("  (a pixel of the review picture covers %.1f cm there. --detail 2 makes every picture twice as fine, --tile Layer=WxH sets one)" % pixel, flush=True)
    t = L = None        # (their files are open until they are let go)
    shutil.rmtree(to / "measure", ignore_errors=True)
    return out


def bake(a):
    e = note(a.name)
    new = {k: v for k, v in (("first", a.first), ("frames", a.frames), ("fps", a.fps), ("sub", a.sub), ("seed", a.seed)) if v is not None}
    e = note(a.name, **new)
    to = home(a.name)
    tiles = dict(e.get("tiles", {}))
    for name, size in (t.split("=") for t in a.tile or []):          # (Layer=512: a side, shaped by the mesh. Layer=256x2048: wide and high)
        tiles[name] = [float(v) for v in size.lower().split("x")] if "x" in size.lower() else float(size)
    e = note(a.name, tiles=tiles, detail=a.detail if a.detail is not None else e.get("detail", 1.))
    shutil.rmtree(to / "bake", ignore_errors=True)
    what = dict(out=(to / "bake").as_posix(), frames=e["frames"], skip=round(e["first"] * e["sub"]), fps=e["fps"], sub=e["sub"], seed=e["seed"], eye=e["eye"], aim=e["aim"],
                sheet=a.sheet, tiles=tiles, without=e.get("without", []))
    if a.only:
        what["only"] = a.only.split(",")
    if e["detail"] > 0:
        what["tiles"] = dict(sized(e, to, what, tiles, e["detail"]), **tiles)
    said = engine.run([{"do": "bake", "system": e["system"], "settings": settings(to / "bake.json", **what)}], "bake")["bake"][0]
    for line in said.get("notes", []) + ["left out: " + s for s in said.get("skipped", [])]:
        print("  " + line)
    bad = [m for m in said.get("materials", []) if m["says"] != "compiled"]
    for m in bad:
        print("  ! %s: %s" % (m["name"], m["says"][:300]))
    print("%d layers, %d frames: %s (%.0f MB)\nNext: python n2r.py build %s" % (said["layers"], said["frames"], to / "bake",
          sum(p.stat().st_size for p in (to / "bake").iterdir()) / 1e6, a.name))


def build(a):
    from build import build as make
    e = note(a.name)
    new = {k: v for k, v in (("scale", a.scale), ("curve", a.curve), ("exposure", a.exposure), ("every", a.every), ("same", a.same), ("card", a.card)) if v is not None}
    if a.skip is not None:
        new["skip"] = [s for s in a.skip.split(",") if s]
    e = note(a.name, **new) if new else e
    short = home(a.name).name
    play, said = make(home(a.name) / "bake", home(a.name) / "kit", e["name"], short, studs_per_metre=e.get("scale", 1 / .28), skip=tuple(e.get("skip", ())),
                      exposure=e.get("exposure", 0.), curve=e.get("curve", "film"), same=e.get("same", 1.5), every=e.get("every", 1), card=e.get("card", 256))
    print("\n".join(said) + "\nNext: python n2r.py film %s, then push %s" % (a.name, a.name))


def moves_of(e, size):
    """The review cameras: the cast as it is, and a full turn round it while it goes by slowly."""
    w, h = size
    eye, aim, n = np.array(e["eye"]), np.array(e["aim"]), e["frames"]
    cast = [[k, *eye.tolist(), *aim.tolist(), FOV] for k in range(n)]
    hold = max(1, round(300 / n))
    circle = []
    for k in range(n * hold):
        u = 2 * math.pi * k / (n * hold)
        d = eye - aim
        turn = [d[0] * math.cos(u) - d[1] * math.sin(u), d[0] * math.sin(u) + d[1] * math.cos(u), d[2]]
        circle.append([k // hold, *(aim + turn).tolist(), *aim.tolist(), FOV])
    return {"cast": dict(width=w, height=h, shots=cast), "circle": dict(width=w, height=h, shots=circle)}


def film(a):
    e = note(a.name)
    size = [int(v) for v in a.size.lower().split("x")]
    e = note(a.name, size=size)
    moves, steps = moves_of(e, size), []
    to = home(a.name)
    which = a.moves.split(",")
    for m in which:
        steps.append({"do": "film", "system": e["system"], "settings": settings(to / ("film_%s.json" % m), out=(to / "film" / m).as_posix(), skip=round(e["first"] * e["sub"]), fps=e["fps"],
                                                                                 sub=e["sub"], seed=e["seed"], without=e.get("without", []), smooth=a.smooth, **moves[m])})
    engine.run(steps, "film")
    for m in which:
        raw = to / "film" / m / "film.f16"
        for old in raw.parent.glob("f*.png"):
            old.unlink()
        for k, f in enumerate(developed(raw, *size, look_of(e))):
            Image.fromarray(f).save(raw.parent / ("f%05d.png" % k), compress_level=1)
        raw.unlink()
        print("%s: %d pictures in %s" % (m, len(moves[m]["shots"]), raw.parent))


LOADER = ('local A,F=game:GetService("AssetService"),"rbxasset://n2r/%s/" local function T(p) local i=A:CreateEditableImageAsync(Content.fromUri(p)) '
          'local r=i:ReadPixelsBuffer(Vector2.zero,i.Size) local n=buffer.len(r)//4 local o=buffer.create(n*3) for k=0,n-1 do for c=0,2 do '
          'buffer.writeu8(o,k*3+c,buffer.readu8(r,k*4+c)) end end i:Destroy() return buffer.readstring(o,4,buffer.readu32(o,0)) end '
          'local m=Instance.new("ModuleScript") m.Source=T(F.."Boot.png") return require(m)(T,F)')


def push(a):
    import studio
    e = note(a.name)
    kit, short = home(a.name) / "kit", home(a.name).name
    root = studio.content()
    for old in root.glob(short + "_[0-9]*"):      # (earlier pushes of this effect; Studio keeps what it has read by name, so each gets a new one)
        shutil.rmtree(old, ignore_errors=True)
    folder = root / ("%s_%s" % (short, time.strftime("%H%M%S")))
    folder.mkdir()
    n = 0
    for f in kit.iterdir():
        if f.suffix in (".png", ".mesh"):
            shutil.copyfile(f, folder / f.name)
            n += 1
    text = (kit / "play.json").read_text(encoding="utf-8")
    part = 3000000
    pieces = [text[k:k + part] for k in range(0, len(text), part)]
    for k, piece in enumerate(pieces):
        studio.as_picture(piece, folder / ("play%d.png" % k))
    studio.as_picture(json.dumps({"parts": len(pieces), "moves": moves_of(e, e.get("size", [1280, 720]))}), folder / "moves.png")
    for script in (SKILL / "studio").glob("*.luau"):
        studio.as_picture(script.read_text(encoding="utf-8").replace("\r", ""), folder / (script.stem + ".png"))
    line = LOADER % folder.name
    (home(a.name) / "load.luau").write_text(line, encoding="utf-8")
    print("%d files in %s\nIn Studio (Edit), through execute_luau or the command bar (the line is also in %s):\n\n%s\n" % (n, folder, home(a.name) / "load.luau", line))


def grab(a):
    import studio
    e = note(a.name)
    count = len(moves_of(e, e.get("size", [1280, 720]))[a.move]["shots"])
    folder = home(a.name) / "studio" / a.move
    if not a.more:
        for old in folder.glob("f*.png"):
            old.unlink()
    studio.grab(folder, count, a.window, a.seconds)


def compare(a):
    from compare import compare as make
    e = note(a.name)
    make(home(a.name), a.moves.split(","), e["fps"])


def watch(a):
    print(json.dumps(note(a.name), indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="do", required=True)
    q = s.add_parser("setup"); q.add_argument("--project", required=True); q.add_argument("--engine"); q.add_argument("--plugin")
    s.add_parser("systems")
    q = s.add_parser("look"); q.add_argument("system"); q.add_argument("--name"); q.add_argument("--seconds", type=float, default=5)
    q.add_argument("--fps", type=float, default=60); q.add_argument("--sub", type=int, default=1); q.add_argument("--seed", type=int, default=7); q.add_argument("--without")
    q = s.add_parser("bake"); q.add_argument("name"); q.add_argument("--first", type=int); q.add_argument("--frames", type=int); q.add_argument("--fps", type=float)
    q.add_argument("--sub", type=int); q.add_argument("--seed", type=int); q.add_argument("--tile", action="append"); q.add_argument("--only"); q.add_argument("--sheet", type=int, default=2048); q.add_argument("--detail", type=float)
    q = s.add_parser("build"); q.add_argument("name"); q.add_argument("--skip"); q.add_argument("--scale", type=float); q.add_argument("--curve", choices=["film", "plain"])
    q.add_argument("--exposure", type=float); q.add_argument("--every", type=int); q.add_argument("--same", type=float); q.add_argument("--card", type=int)
    q = s.add_parser("film"); q.add_argument("name"); q.add_argument("--moves", default="cast,circle"); q.add_argument("--size", default="1280x720"); q.add_argument("--smooth", type=int, default=2)
    q = s.add_parser("push"); q.add_argument("name")
    q = s.add_parser("grab"); q.add_argument("name"); q.add_argument("move"); q.add_argument("--window", default=""); q.add_argument("--more", action="store_true"); q.add_argument("--seconds", type=float, default=300)
    q = s.add_parser("compare"); q.add_argument("name"); q.add_argument("--moves", default="cast,circle")
    q = s.add_parser("watch"); q.add_argument("name")
    a = p.parse_args()
    globals()[a.do](a)
