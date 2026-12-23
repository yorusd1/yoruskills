"""The model against the drawing, all four views, the biggest difference first.

    python match.py CONCEPT.png LOOK_FOLDER --like layout.json --out match.jpg [--only hair] [--first 8]

CONCEPT.png    the finished drawing on the layout of body.py (any size, same shape as the layout)
LOOK_FOLDER    where views.py wrote clay_sheet.png (and ids_sheet.png with ids.json, if you made them: then each difference also names the piece)
--only NAME    compare only where pieces with this word in their name are (needs the ids)
--ground N     how far a colour must be from the drawing's ground to count as figure (default 26; raise it when the ground is spotted)

It prints the share of the two outlines that is the same in each view (1.000 is the same outline) and a list: which view, where in studs, what is wrong by how much. In the picture the drawing's
outline is blue, the model's orange, and the numbers stand at the places of the list. A list is a start, not a verdict: afterwards look at both pictures yourself.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

VIEWS = ("front", "left", "back", "right")
BLUE, ORANGE = (30, 90, 230), (255, 110, 20)


def read(path, like=None):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        sys.exit(f"cannot read {path}")
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if like and (im.shape[1], im.shape[0]) != tuple(like):
        w, h = like
        off = abs(im.shape[1] * h / (im.shape[0] * w) - 1)
        if off > 0.02:
            sys.exit(f"{os.path.basename(path)} is {im.shape[1]} x {im.shape[0]}, another shape than the layout's {w} x {h}: it was cropped or drawn on another canvas")
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if im.shape[1] > w else cv2.INTER_LANCZOS4)
    return im


def drawn(im, far):
    """Where the figure is in a drawing on a plain ground. The ground is read along the picture's edge and may change slowly over it."""
    lab = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    edge = max(4, min(h, w) // 100)
    rim = np.concatenate([lab[:edge].reshape(-1, 3), lab[-edge:].reshape(-1, 3), lab[:, :edge].reshape(-1, 3), lab[:, -edge:].reshape(-1, 3)])
    d = np.linalg.norm(lab - np.median(rim, 0), axis=2)
    m = (d > far).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    out = np.zeros_like(m)
    lines, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)       # white cloth on a pale ground: the ink line round it closes it
    big = [c for c in lines if cv2.contourArea(c) > h * w * 2e-5]
    cv2.drawContours(out, big, -1, 1, -1)
    return cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0


def boxes(like):
    """The part of the sheet that belongs to each view: half way to its neighbours."""
    w, h = like["size"]
    order = sorted(VIEWS, key=lambda v: like["views"][v]["x"])
    x = [like["views"][v]["x"] for v in order]
    cut = [0] + [int((a + b) / 2) for a, b in zip(x, x[1:])] + [w]
    return {v: (cut[i], cut[i + 1]) for i, v in enumerate(order)}


def nearest_part(like, view, across, up):
    """The body part whose middle lies next to a place of a view."""
    best = ("", 9e9)
    for name, p in like.get("parts", {}).items():
        x, y, z = p["centre"]
        a = {"front": x, "left": y, "back": -x, "right": -y}[view]
        s = {"front": p["size"][0], "back": p["size"][0]}.get(view, p["size"][1])
        d = np.hypot(max(abs(a - across) - s / 2, 0), max(abs(z - up) - p["size"][2] / 2, 0)) + 0.05 * np.hypot(a - across, z - up)
        if d < best[1]:
            best = (name, d)
    return best[0]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("concept"), a.add_argument("look"), a.add_argument("--like", required=True), a.add_argument("--out", default="match.jpg")
    a.add_argument("--only", default=""), a.add_argument("--first", type=int, default=8), a.add_argument("--ground", type=float, default=26)
    g = a.parse_args()
    like = json.load(open(g.like, encoding="utf-8"))
    pic = read(g.concept, like["size"])[..., :3]
    clay = read(os.path.join(g.look, "clay_sheet.png"), like["size"])
    if clay.shape[2] != 4:
        sys.exit("clay_sheet.png has no see-through ground: make it with this skill's views.py")
    mine, his = clay[..., 3] > 127, drawn(pic, g.ground)
    ids, names = None, {}
    if os.path.isfile(os.path.join(g.look, "ids_sheet.png")) and os.path.isfile(os.path.join(g.look, "ids.json")):
        ids = cv2.cvtColor(read(os.path.join(g.look, "ids_sheet.png"), like["size"])[..., :3], cv2.COLOR_BGR2RGB)
        names = {tuple(map(int, k.split(","))): v for k, v in json.load(open(os.path.join(g.look, "ids.json"), encoding="utf-8")).items()}

    near = np.ones_like(mine)
    if g.only:
        if ids is None:
            sys.exit("--only needs ids_sheet.png and ids.json: run views.py with --mode ids first")
        it = np.zeros_like(mine)
        for c, n in names.items():
            if g.only.lower() in n.lower():
                it |= np.abs(ids.astype(int) - c).max(2) < 3
        if not it.any():
            sys.exit(f"no piece with '{g.only}' in its name; there are: " + ", ".join(sorted(set(names.values()))[:40]))
        k = next(iter(like["views"].values()))["k"]
        near = cv2.dilate(it.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(k * 0.5) | 1,) * 2)) > 0

    found, share = [], {}
    for v, (x0, x1) in boxes(like).items():
        at, k = like["views"][v], like["views"][v]["k"]
        A, B, N = mine[:, x0:x1], his[:, x0:x1], near[:, x0:x1]
        share[v] = (A & B & N).sum() / max(((A | B) & N).sum(), 1)
        for much, only in ((True, A & ~B & N), (False, B & ~A & N)):
            other = B if much else A                                                 # how far a place lies from the other outline
            deep = cv2.distanceTransform((~other).astype(np.uint8), cv2.DIST_L2, 5) / k
            n, lab, st, _ = cv2.connectedComponentsWithStats(only.astype(np.uint8), connectivity=4)
            for i in range(1, n):
                if st[i, cv2.CC_STAT_AREA] < (0.03 * k) ** 2:
                    continue
                x, y, w, h = st[i, :4]
                part = np.where(lab[y:y + h, x:x + w] == i, deep[y:y + h, x:x + w], 0)
                j = np.unravel_index(part.argmax(), part.shape)
                far, area = float(part.max()), st[i, cv2.CC_STAT_AREA] / k ** 2
                px, py = x0 + x + j[1], y + j[0]
                across, up = (px - at["x"]) / k, (at["y"] - py) / k
                if far < 0.03:
                    continue
                name = ""
                if ids is not None and much:
                    name = names.get(tuple(int(c) for c in ids[py, px]), "")
                if not name:
                    # x of the front view runs to the picture's right, which is his left (+x)
                    name = nearest_part(like, v, across, up)
                found.append(dict(view=v, across=round(across, 2), height=round(up, 2), what="too much" if much else "missing", by=round(far, 2), area=round(area, 3), near=name, score=far * area ** 0.5, px=(px, py)))
    found.sort(key=lambda f: -f["score"])
    kept, of = [], {}
    for f in found:                                                                  # one line for a place that two opposite views show, and hair must not fill the list
        twin = any(f["what"] == o["what"] and {f["view"], o["view"]} in ({"front", "back"}, {"left", "right"}) and abs(f["across"] + o["across"]) < 0.12 and abs(f["height"] - o["height"]) < 0.12 for o in kept)
        kind = "hair" if "hair" in f["near"].lower() or f["near"].startswith("Head") else f["near"]
        if twin or of.get(kind, 0) >= (g.first if g.only else max(2, g.first // 3)):
            continue
        of[kind] = of.get(kind, 0) + 1
        kept.append(f)
        if len(kept) == g.first:
            break
    found = kept

    even = {}                                                                        # the whole outline a little too fat or too thin: no single place shows it
    for where in ("head", "body"):
        d = []
        for v, (x0, x1) in boxes(like).items():
            at, k = like["views"][v], like["views"][v]["k"]
            A, B = mine[:, x0:x1].astype(np.uint8), his[:, x0:x1].astype(np.uint8)
            edge = (A - cv2.erode(A, np.ones((3, 3), np.uint8))) > 0
            up = (at["y"] - np.arange(len(A))) / k
            edge &= ((up > 1.25) if where == "head" else (up < 1.1))[:, None]
            away = cv2.distanceTransform(1 - B, cv2.DIST_L2, 5) - cv2.distanceTransform(B, cv2.DIST_L2, 5)
            d.append(away[edge] / k)
        d = np.concatenate(d)
        even[where] = float(np.median(d)) if len(d) else 0.0

    show = cv2.cvtColor(pic, cv2.COLOR_BGR2RGB)
    show = (show * 0.55 + 255 * 0.45).astype(np.uint8)
    thick = max(2, round(like["size"][1] / 700))
    for m, col in ((his, BLUE), (mine, ORANGE)):
        c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(show, c, -1, col, thick, cv2.LINE_AA)
    r = round(like["size"][1] / 55)
    for i, f in enumerate(found, 1):
        cv2.circle(show, f["px"], r, (20, 20, 20), -1, cv2.LINE_AA)
        t = str(i)
        (tw, th), _ = cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, r / 18, max(2, r // 9))
        cv2.putText(show, t, (f["px"][0] - tw // 2, f["px"][1] + th // 2), cv2.FONT_HERSHEY_SIMPLEX, r / 18, (255, 255, 255), max(2, r // 9), cv2.LINE_AA)
    s = min(1.0, 2600 / show.shape[1])
    cv2.imwrite(g.out, cv2.resize(show, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)[..., ::-1], [1, 92])
    for f in found:
        del f["px"], f["score"]
    json.dump(dict(share={v: round(float(x), 3) for v, x in share.items()}, differences=found), open(os.path.splitext(g.out)[0] + ".json", "w", encoding="utf-8"), indent=1)

    print("same outline:  " + "   ".join(f"{v} {share[v]:.3f}" for v in VIEWS))
    for where, e in even.items():
        if abs(e) >= 0.02 and not g.only:
            print(f"the {where}'s outline is too {'fat' if e > 0 else 'thin'} all round by about {abs(e):.2f} stud: change every offset by that much before single places")
    for i, f in enumerate(found, 1):
        side = "picture's right" if f["across"] >= 0 else "picture's left"
        print(f"{i}. {f['view']}: {f['what']} by {f['by']:.2f} stud at height {f['height']:+.2f}, {abs(f['across']):.2f} to the {side} of his middle ({f['near']}); area {f['area']:.2f}")
    print("wrote", g.out)


main()
