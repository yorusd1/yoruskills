"""Turn a painted flame into a burn-out field: a picture that stores WHEN each spot goes out.

    python scripts/burnout.py flame_pages.png field.png --grid 4 3 --preview field.jpg
    python scripts/burnout.py one_flame.png field.png --preview field.jpg --root bottom

With --grid the sheet holds pages of one burning flame, row by row. Without it, one still flame is
eaten from its root and from holes in its middle. In the material show a spot while field > t, with t
running from 0 to 1 over the life of the flame: every rendered frame gets a drawing of its own.
--channels writes a colour picture instead: red = when a spot goes out, green = when it lights up,
blue = the light and shade painted on it. The size printed at the end is the one of the crop: give the
card the same proportions. Needs Python 3 with NumPy and OpenCV.
"""
import argparse

import cv2
import numpy as np


def load(path):
    p = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if p is None:
        raise SystemExit(f"cannot read {path}")
    top = 65535.0 if p.dtype == np.uint16 else 255.0
    p = p.astype(np.float32) / top
    if p.ndim == 2:
        return p
    if p.shape[2] == 4 and p[..., 3].min() < 0.98:
        return p[..., 3]
    return p[..., :3].max(-1)


def noise(h, w, cells, seed, upright):
    """Smooth value noise with a few octaves, 0 to 1, drawn out along the flame so that holes tear it into tongues."""
    rnd, out, gain = np.random.default_rng(seed), np.zeros((h, w), np.float32), 1.0
    for k in range(4):
        n = cells * 2 ** k
        down, across = (n * h / w / 3, n) if upright else (n * h / w, n / 3)
        grid = rnd.random((max(2, round(down)) + 1, max(2, round(across)) + 1), dtype=np.float32)
        out += gain * cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)
        gain *= 0.5
    return (out - out.min()) / max(1e-6, float(np.ptp(out)))


def crossing(inside, outside):
    """Where between two pages a border passes a spot, 0 to 1, from the distances to both outlines: a slope even when the pages have hard edges."""
    return np.clip(inside / np.maximum(inside - outside, 1e-6), 0, 1)


def from_pages(sheet, cols, rows, count, cut):
    h, w = sheet.shape[0] // rows, sheet.shape[1] // cols
    pages = np.stack([sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(count)])
    ys, xs = np.nonzero(pages.max(0) > cut)          # cells are often mostly empty: keep what the flame fills over all its pages
    if len(ys) == 0:
        raise SystemExit("nothing in the pages is brighter than --cut")
    pages = np.pad(pages[:, ys.min():ys.max() + 1, xs.min():xs.max() + 1], ((0, 0), (3, 3), (3, 3)))
    away = []          # how far each spot lies inside (+) or outside (-) the outline of each page, in picture points
    for p in pages:
        on = (p > cut).astype(np.uint8)
        away.append(cv2.distanceTransform(on, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - on, cv2.DIST_L2, 5) if on.any() else np.full(p.shape, -1e3, np.float32))
    out, born = np.zeros(pages.shape[1:], np.float32), np.zeros(pages.shape[1:], np.float32)
    for i in range(count):          # the last page in which a spot burns, and how much of the way to the next one it lasts
        left = crossing(away[i], away[i + 1]) if i + 1 < count and away[i + 1].max() > 0 else np.clip(away[i] / max(1e-6, away[i].max()), 0, 1)
        out = np.where(away[i] > 0, (i + 0.05 + 0.95 * left) / count, out)
    for i in range(count - 1, -1, -1):          # the first one, looking back
        born = np.where(away[i] > 0, (i - crossing(away[i], away[i - 1])) / count if i else 0, born)
    burns = pages > cut
    shade = (pages * burns).sum(0) / np.maximum(burns.sum(0), 1)
    return out, np.clip(born, 0, 1), shade


def from_one(flame, cut, root, holes, seed):
    solid = (flame > cut).astype(np.uint8)
    if not solid.any():
        raise SystemExit("nothing in the picture is brighter than --cut")
    h, w = solid.shape
    depth = cv2.distanceTransform(solid, cv2.DIST_L2, 5)
    depth /= depth.max()
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    way = {"bottom": 1 - y / h, "top": y / h, "left": x / w, "right": 1 - x / w}[root]          # 0 at the root, 1 at the tip
    field = 0.45 * way + 0.35 * np.sqrt(depth) + 0.20 * flame - holes * noise(h, w, 5, seed, root in ("bottom", "top")) * (0.35 + 0.65 * depth)
    inside = field[solid > 0]
    lo, hi = np.percentile(inside, 1), np.percentile(inside, 99.5)
    field = np.where(solid > 0, np.clip(0.04 + 0.96 * (field - lo) / (hi - lo), 0.04, 1), 0).astype(np.float32)
    return field, np.where(solid > 0, 0.12 * np.clip(way + 0.25 * (noise(h, w, 4, seed + 9, True) - 0.5), 0, 1), 0).astype(np.float32), flame          # it shoots up from the root in the first eighth


def shown(field, t, tones):
    """What the material draws at time t: one field, four tones inside one another, one hard edge outside."""
    heat = field - t
    edge = np.clip(heat * 60, 0, 1)[..., None]
    at = np.array([0.0, 0.10, 0.28, 0.50, 1.0])
    ramp = np.stack([np.interp(heat, at, [c[k] for c in tones] + [tones[-1][k]]) for k in range(3)], -1)
    return ramp * edge + np.array([40, 34, 30]) * (1 - edge)


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("flame"), a.add_argument("field")
    a.add_argument("--grid", nargs=2, type=int, metavar=("COLUMNS", "ROWS"))
    a.add_argument("--count", type=int, help="pages used, if the last cells are empty")
    a.add_argument("--cut", type=float, default=0.12, help="darker than this is empty")
    a.add_argument("--root", choices=["bottom", "top", "left", "right"], default="bottom", help="where one still flame is eaten first")
    a.add_argument("--holes", type=float, default=0.55, help="how strongly holes open inside, 0 to 1")
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--channels", action="store_true", help="also when each spot lights up, and its painted light")
    a.add_argument("--preview", help="a picture of eight moments of its life")
    o = a.parse_args()
    p = load(o.flame)
    if o.grid:
        cols, rows = o.grid
        field, born, shade = from_pages(p, cols, rows, min(o.count or cols * rows, cols * rows), o.cut)
    else:
        field, born, shade = from_one(p, o.cut, o.root, o.holes, o.seed)
    soft = cv2.GaussianBlur(field, (0, 0), 1.2)
    field = np.where(field > 0, soft, 0)
    save = np.stack([shade / max(1e-6, float(shade.max())), born, field], -1) if o.channels else field
    cv2.imwrite(o.field, np.round(np.clip(save, 0, 1) * 65535).astype(np.uint16))          # 16 bit: import it as linear data and keep all 16, without block compression
    print(f"{o.field}: {field.shape[1]} x {field.shape[0]}, a card {field.shape[1] / field.shape[0]:.2f} times as wide as high, {100 * float((field > 0).mean()):.0f} % of it filled")
    if o.preview:
        tones = [(20, 60, 200), (30, 120, 245), (110, 200, 255), (225, 245, 255)]          # blue, green, red
        cells = [shown(field, t, tones) for t in np.linspace(0.0, 0.93, 8)]
        side = max(1, round(320 * field.shape[0] / field.shape[1]))
        cells = [cv2.resize(c.astype(np.float32), (320, side), interpolation=cv2.INTER_AREA) for c in cells]
        both = np.vstack([np.hstack(cells[:4]), np.hstack(cells[4:])])
        cv2.imwrite(o.preview, np.clip(both, 0, 255).astype(np.uint8))
        print(o.preview)


if __name__ == "__main__":
    main()
