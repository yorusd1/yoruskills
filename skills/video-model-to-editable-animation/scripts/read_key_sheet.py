"""Reads a drawn key pose sheet: finds every coloured joint point (a disc of one colour inside a thin dark ring), follows the thin lines between
them and names the joints from that.

    python read_key_sheet.py sheet.png columns rows [--weapon]

Colours: aqua for the body's own left limbs, amber for its right ones, pearl for head, neck, chest, waist and hips, pink for points on a weapon.
Writes sheet.points.json (pixels of the whole sheet, y down) and sheet.read.jpg, a picture of the reading. Look at that picture every time.

What it gets wrong or can't find you correct in sheet.fix.json, then run it again:
  {"scale": 2.0, "4": {"handL": [812, 377], "toeR": null}, "9": {"weapon": {"tip": [900, 120], "guard": [840, 300]}}}
Cell numbers count from 1. "scale" is how many times smaller the picture was in which you read the numbers. null: don't use this joint.
A corrected point snaps to the nearest disc of its colour if there is one close by. Needs numpy, scipy and opencv-python."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as nd

NAMES = {"L": (40, 205, 232), "R": (250, 170, 45), "W": (238, 66, 186), "P": (243, 243, 240)}      # left, right, weapon, spine (RGB)
SPINE = ["head", "neck", "chest", "waist", "hips"]
ARM, LEG = ["shoulder", "elbow", "wrist", "hand"], ["hip", "knee", "ankle", "toe"]
# how long each piece can look at most, in shares of the standing height between the head's point and the toes
LONG = dict(neck=.165, chest=.205, waist=.105, hips=.075, shoulder=.125, elbow=.175, wrist=.170, hand=.085, hip=.080, knee=.270, ankle=.245, toe=.105)


def lab_of(bgr):
    return cv2.cvtColor(np.float32(bgr) / 255, cv2.COLOR_BGR2LAB)


def tone(k):
    return lab_of([[NAMES[k][::-1]]])[0, 0]


def off(lab, k):
    d = lab - tone(k)
    if k == "P":
        return np.sqrt(d[..., 0] ** 2 + (1.6 * d[..., 1]) ** 2 + (1.6 * d[..., 2]) ** 2)
    return np.sqrt((d[..., 0] * .45) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)


LIMIT = dict(L=30, R=30, W=34, P=13)
SIG = dict(L=17.0, R=20.0, W=22.0, P=7.0)


def ringed(lab, r, colours="LRWP"):
    """For every pixel and colour: how much it looks like the middle of a disc of radius r in that colour inside a thin dark ring."""
    R = int(np.ceil(r + 3))
    y, x = np.mgrid[-R:R + 1, -R:R + 1]
    d = np.hypot(x, y)
    inner = np.float32(np.clip(r - .6 - d + .5, 0, 1))
    ring = np.float32(np.clip(1.6 - abs(d - (r + 1.0)), 0, 1))
    dark = np.clip((66 - lab[..., 0]) / 34, 0, 1).astype(np.float32)
    g = cv2.filter2D(dark, -1, ring / ring.sum(), borderType=cv2.BORDER_REPLICATE)
    out = {}
    for k in colours:
        m = np.exp(-(off(lab, k) / SIG[k]) ** 2).astype(np.float32)
        out[k] = cv2.filter2D(m, -1, inner / inner.sum(), borderType=cv2.BORDER_REPLICATE) * np.clip(g * 1.15, 0, 1)
    return out


def tops(m, r, low):
    pk = (m >= cv2.dilate(m, np.ones((2 * int(.8 * r) + 1,) * 2, np.uint8)) - 1e-7) & (m > low)
    lb, n = nd.label(pk, np.ones((3, 3)))
    return [(float(x), float(y), float(m[int(round(y)), int(round(x))])) for y, x in nd.center_of_mass(pk, lb, range(1, n + 1))]


def radius(lab):
    """The size of the discs on a sheet: the one that finds the most and the clearest. Looked for coarsely, then finely, in one figure."""
    def score(r):
        q = ringed(lab, r, "LR")
        return sum(sorted((t[2] for k in "LR" for t in tops(q[k], r, .45)), reverse=True)[:16])
    v = {r: score(r) for r in (5.0, 6.5, 8.0, 9.5, 11.5, 13.5)}
    r = max(v, key=v.get)
    v.update({x: score(x) for x in (r - .75, r + .75)})
    return float(max(v, key=v.get))


def discs(lab, r0, low=.36):
    """Every disc of the four colours in a cell: (colour, x, y, radius, how sure)."""
    q = ringed(lab, r0)
    out = [(k, x, y, r0, v) for k in NAMES for x, y, v in tops(q[k], r0, low)]
    out.sort(key=lambda o: -o[4])
    keep = []
    for o in out:
        if all(np.hypot(o[1] - p[1], o[2] - p[2]) > .75 * r0 for p in keep):
            keep.append(o)
    return keep


def lines_of(lab, r0):
    """For each colour a map that is 1 on a line or disc of that colour and a little round it, so that one look at a point is enough."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(round(.34 * r0))) + 1,) * 2)
    return {c: cv2.dilate((off(lab, c) < LIMIT[c] * 1.2).astype(np.uint8), k) for c in NAMES}


def pairs(M, A, B, col, r0, n=36):
    """How much of the way between every disc of A and every disc of B is drawn as a line of that colour, and how long it is."""
    if not len(A) or not len(B):
        return np.zeros((len(A), len(B))), np.zeros((len(A), len(B)))
    m = M[col]
    H, W = m.shape
    p, q = np.array([a[1:3] for a in A])[:, None], np.array([b[1:3] for b in B])[None]
    L = np.linalg.norm(q - p, axis=-1)
    u = (q - p) / np.maximum(L, 1e-6)[..., None]
    lo = np.minimum(1.35 * r0, L * .5)
    t = lo[..., None] + (L - 2 * lo)[..., None] * np.linspace(0, 1, n)
    P = p[:, :, None] + u[:, :, None] * t[..., None]
    x, y = np.clip(np.round(P[..., 0]), 0, W - 1).astype(int), np.clip(np.round(P[..., 1]), 0, H - 1).astype(int)
    S = m[y, x].mean(-1)
    S = np.where(L < 3.0 * r0, np.maximum(S, .75), S)                 # they touch or nearly: nothing to see between them
    return np.where(L < 1e-3, 0, S), L


def chain(s0, l0, S, L, names, H, keep=80, gap=.30):
    """The best ways through discs of one colour. s0, l0: from the fixed start to each disc. Returns [(score, [index or None, ...])], best first."""
    n = len(S)
    paths = [(0.0, [])]
    for i, nm in enumerate(names):
        top = LONG[nm] * H * 1.12
        new = []
        for sc, path in paths:
            last = path[-1] if path else -1
            for j in range(n):
                if j in path:
                    continue
                if last is None:
                    new.append((sc - .10, path + [j]))
                    continue
                s, l = (s0[j], l0[j]) if last == -1 else (S[last, j], L[last, j])
                if l > top * 1.3 or (s < .30 and l > .16 * H):
                    continue
                new.append((sc + (s if s >= .30 else s - .30) - max(0, l / top - 1) * 4 - .35 * l / H, path + [j]))
            new.append((sc - gap, path + [None]))
        new.sort(key=lambda o: -o[0])
        paths = new[:keep]
    return paths


def read(lab, r0, H, weapon=0, D=None):
    """Names every joint of one cell. H: the standing height in pixels."""
    D = D or discs(lab, r0)
    M = lines_of(lab, r0)
    got, sure = {}, {}
    P = [d for d in D if d[0] == "P"]
    if len(P) >= 2:
        S, L = pairs(M, P, P, "P", r0)
        # the aqua and amber lines leave from the neck (shoulders) and from the hips
        hub = {}
        for nm in ("shoulder", "hip"):
            v = np.zeros(len(P))
            for c in "LR":
                C = [d for d in D if d[0] == c]
                if C:
                    s_, l_ = pairs(M, P, C, c, r0)
                    v += .5 * np.where(l_ < LONG[nm] * H * 1.3, s_, 0).max(1)
            hub[nm] = v
        best = (-9, None)
        for a in range(len(P)):                    # every disc may be the head
            for sc, path in chain(S[a], L[a], S, L, SPINE[1:], H, keep=24, gap=.55):
                if a in path or path[0] is None or path[3] is None:
                    continue
                X = [np.array(P[i][1:3]) for i in [a] + path if i is not None]
                if any((X[i + 1] - X[i]) @ (X[i + 2] - X[i + 1]) < 0 for i in range(len(X) - 2)):       # a spine never folds back on itself
                    continue
                q = sc + .35 * sum(np.linalg.norm(v - u) for u, v in zip(X, X[1:])) / H + hub["shoulder"][path[0]] + hub["hip"][path[3]] + .3 * np.mean([P[i][4] for i in [a] + path if i is not None])
                if q > best[0]:
                    best = (q, [a] + path)
        if best[1] is not None:
            for n, i in zip(SPINE, best[1]):
                if i is not None:
                    got[n] = P[i][1:3]
            sure["spine"] = round(float(best[0]) / 6, 2)
    for s in "LR":
        C = [d for d in D if d[0] == s]
        if "neck" not in got or "hips" not in got or not C:
            continue
        S, L = pairs(M, C, C, s, r0)
        sn, ln = pairs(M, [("P",) + tuple(got["neck"])], C, s, r0)
        sh, lh = pairs(M, [("P",) + tuple(got["hips"])], C, s, r0)
        A, B = chain(sn[0], ln[0], S, L, ARM, H), chain(sh[0], lh[0], S, L, LEG, H)
        best = (-9, None, None)
        for a in A:
            ia = set(x for x in a[1] if x is not None)
            for b in B:
                if a[0] + b[0] <= best[0]:
                    break
                if ia & set(x for x in b[1] if x is not None):
                    continue
                best = (a[0] + b[0], a, b)
        if best[1] is None:
            continue
        for nm, (sc, path) in ((ARM, best[1]), (LEG, best[2])):
            for n, j in zip(nm, path):
                if j is not None:
                    got[n + s] = C[j][1:3]
            sure[nm[0] + s] = round(float(sc) / 4, 2)
        used = [x for x in best[1][1] + best[2][1] if x is not None]
        if len(C) > len(used):
            sure["left over " + s] = [[round(C[j][1]), round(C[j][2])] for j in range(len(C)) if j not in used]
    if weapon:
        got["weapon"] = [c[1:3] for c in D if c[0] == "W"]
    return got, sure, D


def grid(cols, rows, w, h, trim=.012):
    t = int(trim * h / rows * 2)
    return [(int(c * w / cols) + t, int(r * h / rows) + t, int((c + 1) * w / cols) - t, int((r + 1) * h / rows) - t) for r in range(rows) for c in range(cols)]


def drawn(im, boxes, res, scale=1.0):
    o = (im * .5 + 255 * .5).astype(np.uint8)
    short = dict(shoulder="s", elbow="e", wrist="w", hand="h", hip="p", knee="k", ankle="a", toe="t")
    t = max(1, int(round(2 * scale)))
    for (x0, y0, x1, y1), g in zip(boxes, res):
        for a, b in [("head", "neck"), ("neck", "chest"), ("chest", "waist"), ("waist", "hips")] + [e for S in "LR" for e in (("neck", "shoulder" + S), ("shoulder" + S, "elbow" + S), ("elbow" + S, "wrist" + S), ("wrist" + S, "hand" + S), ("hips", "hip" + S), ("hip" + S, "knee" + S), ("knee" + S, "ankle" + S), ("ankle" + S, "toe" + S))]:
            if a in g and b in g:
                cv2.line(o, (int(g[a][0]), int(g[a][1])), (int(g[b][0]), int(g[b][1])), (0, 150, 0), t, cv2.LINE_AA)
        w_ = g.get("weapon", [])
        for i, q in (w_.items() if isinstance(w_, dict) else enumerate(w_)):
            cv2.circle(o, (int(q[0]), int(q[1])), int(7 * scale), (190, 60, 230), t + 1, cv2.LINE_AA)
            cv2.putText(o, str(i), (int(q[0] + 7 * scale), int(q[1] + 16 * scale)), cv2.FONT_HERSHEY_SIMPLEX, .6 * scale, (190, 60, 230), t, cv2.LINE_AA)
        for n, p in g.items():
            if n == "weapon":
                continue
            c = (160, 90, 0) if n.endswith("L") else (0, 90, 220) if n.endswith("R") else (60, 60, 60)
            q = (int(p[0]), int(p[1]))
            cv2.circle(o, q, int(4 * scale), c, -1, cv2.LINE_AA)
            cv2.putText(o, short.get(n[:-1], n[:2]), (int(q[0] + 6 * scale), int(q[1] - 5 * scale)), cv2.FONT_HERSHEY_SIMPLEX, .6 * scale, c, t, cv2.LINE_AA)
    return o


WANT = SPINE + [a + s for s in "LR" for a in ARM + LEG]


def run(path, cols, rows, weapon=0):
    name = os.path.splitext(path)[0]                             # .png, .jpg, .jpeg, .webp: the files beside it carry its name
    im = cv2.imread(path)
    h, w = im.shape[:2]
    boxes = grid(cols, rows, w, h)
    # only the part of a cell with something in it
    tight = []
    for x0, y0, x1, y1 in boxes:
        g = np.abs(np.int16(im[y0:y1, x0:x1]) - np.int16(np.median(im[y0:y1, x0:x1].reshape(-1, 3), 0))).max(-1) > 40
        g = cv2.morphologyEx(g.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        yy, xx = np.where(g)
        tight.append((max(0, x0 + xx.min() - 30), max(0, y0 + yy.min() - 30), min(w, x0 + xx.max() + 30), min(h, y0 + yy.max() + 30)))
    boxes = tight
    labs = [lab_of(im[y0:y1, x0:x1]) for x0, y0, x1, y1 in boxes]
    r0 = radius(labs[min(1, len(labs) - 1)])                 # the points are the same size in every cell
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(4)
    Ds = list(pool.map(lambda l: discs(l, r0), labs))
    hs = []
    for d_ in Ds:
        y = [d[2] for d in d_ if d[0] != "W"]
        hs.append(max(y) - min(y) if len(y) > 8 else 0)
    H = float(np.percentile(hs, 85))
    found = list(pool.map(lambda a: read(a[0], r0, H, weapon, a[1]), zip(labs, Ds)))
    fix = json.load(open(name + ".fix.json")) if os.path.exists(name + ".fix.json") else {}
    js = dict(sheet=path, size=[w, h], cols=cols, rows=rows, disc_radius=round(r0, 2), height=round(H, 1), cells=[])
    res = []
    for i, ((x0, y0, x1, y1), l) in enumerate(zip(boxes, labs)):
        g, s, D = found[i]
        g = {n: ([p[0] + x0, p[1] + y0] if n != "weapon" else [[q[0] + x0, q[1] + y0] for q in p]) for n, p in g.items()}
        k_ = fix.get("scale", 1.0)
        for n, p in fix.get(str(i + 1), {}).items():            # by hand (in pixels of a picture "scale" times smaller), or null for "not to be used"
            if p is None:
                g.pop(n, None)
                continue
            if n == "weapon":                                   # {name: place}
                g[n] = {}
                for m_, v in p.items():
                    v = np.array(v, float) * k_
                    c = [d for d in D if d[0] == "W" and np.hypot(d[1] + x0 - v[0], d[2] + y0 - v[1]) < 2.2 * r0]
                    c = min(c, key=lambda d: np.hypot(d[1] + x0 - v[0], d[2] + y0 - v[1])) if c else None
                    g[n][m_] = [round(c[1] + x0, 1), round(c[2] + y0, 1)] if c else [round(float(v[0]), 1), round(float(v[1]), 1)]
                continue
            p = np.array(p, float) * k_
            c = [d for d in D if d[0] == ("P" if n in SPINE else n[-1])]
            near = min(c, key=lambda d: np.hypot(d[1] + x0 - p[0], d[2] + y0 - p[1])) if c else None
            g[n] = [near[1] + x0, near[2] + y0] if near is not None and np.hypot(near[1] + x0 - p[0], near[2] + y0 - p[1]) < 2.2 * r0 else list(p)
        miss = [n for n in WANT if n not in g]
        g = {n: ([round(p[0], 1), round(p[1], 1)] if n != "weapon" else p if isinstance(p, dict) else [[round(q[0], 1), round(q[1], 1)] for q in p]) for n, p in g.items()}
        js["cells"].append(dict(points=g, missing=miss, sure=s))
        res.append(g)
        print(i + 1, "discs", len(D), "| missing", ",".join(miss) or "-", "|", {k: v for k, v in s.items()}, ("| weapon points %d" % len(g.get("weapon", []))) if weapon else "")
    json.dump(js, open(name + ".points.json", "w"), indent=0)
    o = drawn(im, boxes, res, scale=w / 2720)
    k = min(1.0, 2560 / o.shape[1])
    cv2.imwrite(name + ".read.jpg", cv2.resize(o, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(f"disc radius {r0:.1f}, standing height {H:.0f} pixels")
    return js


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 3:
        raise SystemExit(__doc__)
    run(a[0], int(a[1]), int(a[2]), int("--weapon" in sys.argv))
