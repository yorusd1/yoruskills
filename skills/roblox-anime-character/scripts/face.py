"""The face: a rough one in hard shapes for the image model to draw over, and the finished one laid on the head.

    python face.py example face.json [--look calm|hard|young] a face to start from; change the numbers
    python face.py layout  face.json --out rough.png          the rough face on the head's flat front
    python face.py blink   face.json --calm face.png --out blink_rough.png      the finished face with only the eyes shut, roughly
    python face.py lay     character.blend --face face.png [--blink blink.png] --out FOLDER [--skin R,G,B] [--size 2048]
                                                              puts both on the head: FOLDER/face_calm.png, FOLDER/face_blink.png, and the blend file wearing the calm one

Places on the face: x from 0 (the middle) to 1 (the edge of the head), to the picture's right; y from 0 (chin) to 1 (top of the head). Both halves are drawn from one, unless a part says "both": false.
The upper and the lower lid run through one point or through several: "top": [x, y] is a pointed eye, "top": [[x, y], [x, y]] a round, open one. "shaded": false leaves the shade under the brow out.
Colours are [r, g, b] of 255. Run it with normal Python (numpy, opencv-python); `lay` starts Blender by itself.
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

SIZE, FRAME, GREY = 2048, 24, (141, 141, 145)                                # the rough picture, the thin grey frame round it, its colour

CALM = {
    "about": "calm, sure of himself, level brows, half open eyes",
    "skin": [246, 211, 181], "shade": [206, 162, 140], "ink": [24, 20, 22],
    "eye": {"inner": [0.18, 0.450], "outer": [0.59, 0.478], "top": [[0.30, 0.528], [0.47, 0.535]], "bottom": [0.39, 0.408], "white": [250, 250, 250], "shaded": True},
    "iris": {"at": [0.375, 0.472], "r": 0.066, "colour": [88, 108, 128], "pupil": 0.42, "light": [0.34, 0.12]},
    "lid": {"wide": 0.030}, "lower": {"wide": 0.011},
    "brow": {"inner": [0.14, 0.590], "peak": [0.48, 0.640], "outer": [0.66, 0.590], "wide": 0.040, "colour": [24, 20, 22]},
    "nose": {"tip": [0.02, 0.300], "wide": 0.060, "bridge": 0.42},
    "mouth": {"left": [-0.15, 0.174], "middle": [0.0, 0.166], "right": [0.15, 0.174], "wide": 0.013, "lip": 0.118},
    "more": [],
}
LOOKS = {
    "calm": CALM,
    "hard": dict(CALM, about="hard, dangerous: heavy brows down on narrow eyes",
                 eye=dict(CALM["eye"], inner=[0.17, 0.445], outer=[0.60, 0.500], top=[0.42, 0.535], bottom=[0.40, 0.415]), iris=dict(CALM["iris"], at=[0.370, 0.478]), lid={"wide": 0.040}, lower={"wide": 0.014},
                 brow=dict(CALM["brow"], inner=[0.11, 0.530], peak=[0.52, 0.640], outer=[0.68, 0.585], wide=0.062),
                 more=[{"what": "a line under the eye", "line": [[0.20, 0.385], [0.36, 0.362], [0.50, 0.385]], "wide": [0.003, 0.010, 0.003]}]),
    "young": dict(CALM, about="young, lively: tall open eyes low on the head, thin high brows, a small nose",
                  eye=dict(CALM["eye"], inner=[0.20, 0.430], outer=[0.60, 0.440], top=[[0.28, 0.538], [0.50, 0.545]], bottom=[[0.50, 0.362], [0.30, 0.360]], shaded=False),
                  iris=dict(CALM["iris"], at=[0.400, 0.452], r=0.086, pupil=0.45, light=[0.34, 0.30]), lid={"wide": 0.030}, lower={"wide": 0.008},
                  brow=dict(CALM["brow"], inner=[0.20, 0.650], peak=[0.46, 0.690], outer=[0.64, 0.650], wide=0.024), nose=dict(CALM["nose"], wide=0.035, bridge=0.32),
                  mouth=dict(CALM["mouth"], left=[-0.16, 0.186], middle=[0.0, 0.164], right=[0.17, 0.192])),
}


# ---------------------------------------------------------------- inside Blender
def wear(calm, blink):
    head = next((o for o in bpy.data.objects if o.type == "MESH" and o.name == "Head"), None)
    if head is None:
        sys.exit("the file has no mesh named Head")
    me = head.data
    M = head.matrix_world
    co = np.array([M @ v.co for v in me.vertices])
    lo, hi = co.min(0), co.max(0)
    side = max(hi[0] - lo[0], hi[2] - lo[2])
    mid = (lo + hi) / 2
    lay = me.uv_layers.get("face") or me.uv_layers.new(name="face")
    R = M.to_3x3().inverted().transposed()
    for p in me.polygons:
        n = R @ p.normal
        front = n.y / max(n.length, 1e-9) < -0.30                             # he looks towards -Y; everything else is plain skin
        for i in p.loop_indices:
            c = co[me.loops[i].vertex_index]
            lay.data[i].uv = (0.04 + 0.92 * ((c[0] - mid[0]) / side + 0.5), 0.04 + 0.92 * ((c[2] - mid[2]) / side + 0.5)) if front else (0.012, 0.012)
    me.uv_layers.active = lay
    lay.active_render = True
    ims = []
    for path in (calm, blink):
        if path and path != "-":
            name = os.path.basename(path)
            if name in bpy.data.images:
                bpy.data.images.remove(bpy.data.images[name])
            im = bpy.data.images.load(path)
            im.name = name
            im.use_fake_user = True
            im.pack()
            ims.append(im)
    old = bpy.data.materials.get("painted_face")
    if old:
        bpy.data.materials.remove(old)
    m = bpy.data.materials.new("painted_face")
    m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1
    for name in ("Specular IOR Level", "Specular"):
        if name in b.inputs:
            b.inputs[name].default_value = 0
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = ims[0]
    u = t.nodes.new("ShaderNodeUVMap")
    u.uv_map = "face"
    t.links.new(u.outputs[0], n.inputs[0])
    t.links.new(n.outputs[0], b.inputs["Base Color"])
    t.nodes.active = n
    me.materials.clear()
    me.materials.append(m)
    bpy.ops.wm.save_mainfile()


# ---------------------------------------------------------------- outside
class Paper:
    """The head's front, flat."""

    def __init__(self, skin):
        self.im = np.full((SIZE, SIZE, 3), GREY, np.float32)
        self.im[FRAME:-FRAME, FRAME:-FRAME] = skin
        self.k = SIZE - 2 * FRAME

    def px(self, p, s=1):
        p = np.asarray(p, float).reshape(-1, 2)
        return np.stack([FRAME + (0.5 + s * p[:, 0] / 2) * self.k, FRAME + (1 - p[:, 1]) * self.k], 1)

    def mask(self, p):
        import cv2
        m = np.zeros((SIZE * 2, SIZE * 2), np.uint8)
        cv2.fillPoly(m, [np.round(p * 32).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return cv2.resize(m, (SIZE, SIZE), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255

    def put(self, w, col):
        self.im = self.im * (1 - w) + np.array(col, np.float32) * w

    def poly(self, p, col, both=True, clip=None):
        for s in both if isinstance(both, tuple) else (1, -1) if both else (1,):      # a tuple names the side: (1,) his left eye, (-1,) his right one
            w = self.mask(self.px(p, s))
            self.put(w * self.mask(self.px(clip, s)) if clip is not None else w, col)

    def disc(self, at, r, col, clip=None, both=True):
        a = np.linspace(0, 2 * np.pi, 97)[:-1]
        self.poly(np.stack([at[0] + r * np.cos(a) * 2, at[1] + r * np.sin(a)], 1), col, both, clip)      # x runs over half a head, y over a whole one

    def line(self, p, wide, col, both=True):
        q = curve(p)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q * [0.5, 1], axis=0), axis=1))]
        w = np.interp(d / d[-1], np.linspace(0, 1, len(wide)), wide) / 2
        t = np.gradient(q * [0.5, 1], axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None] * w[:, None] * [2, 1]
        self.poly(np.vstack([q + n, (q - n)[::-1]]), col, both)


def curve(p, n=60):
    p = np.asarray(p, float)
    if len(p) < 3:
        t = np.linspace(0, 1, n)[:, None]
        return p[0] * (1 - t) + p[-1] * t
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n // (len(p) - 1) + 1)[:-1, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


def eye_shape(f):
    e = f["eye"]
    return np.vstack([curve(lid(e, "top")), curve(lid(e, "bottom")[::-1])])


def lid(e, which):
    """The upper or the lower edge of the eye from its inner to its outer corner, through one point or several, whatever order those stand in."""
    p = np.asarray(e[which], float).reshape(-1, 2)
    return [e["inner"], *p[np.argsort(p[:, 0])], e["outer"]]


def brow(P, f):
    b = f["brow"]
    P.line([b["inner"], b["peak"], b["outer"]], [b["wide"] * 0.8, b["wide"], b["wide"] * 0.08], b["colour"])


def rough(f):
    P = Paper(f["skin"])
    e, ink, shade = f["eye"], f["ink"], f["shade"]
    if e.get("shaded", True):                                                       # under the brow
        P.poly([[e["inner"][0] - 0.05, e["inner"][1] + 0.03], [np.mean([q[0] for q in lid(e, "top")[1:-1]]), f["brow"]["peak"][1] - 0.02], [e["outer"][0], e["outer"][1] + 0.05], *curve(lid(e, "top")[::-1])], shade)
    shape = eye_shape(f)
    P.poly(shape, e["white"])
    i = f["iris"]
    P.disc(i["at"], i["r"], ink, clip=shape)
    P.disc(i["at"], i["r"] * 0.84, i["colour"], clip=shape)
    P.disc(i["at"], i["r"] * i["pupil"], ink, clip=shape)
    if i.get("light"):
        for s in (1, -1):                                                       # one lamp for both eyes: the white spot sits on the same side in each, not mirrored
            P.disc([i["at"][0] - s * i["r"] * i["light"][0] * 2, i["at"][1] + i["r"] * i["light"][1]], i["r"] * 0.17, (255, 255, 255), clip=shape, both=(s,))
    w = f["lid"]["wide"]
    P.line(lid(e, "top"), [w * 0.35, w, w * 0.8], ink)
    P.line(lid(e, "bottom"), [f["lower"]["wide"] * 0.2, f["lower"]["wide"], f["lower"]["wide"] * 0.9], ink)
    brow(P, f)
    n = f["nose"]
    x, y = n["tip"]
    P.poly([[x - n["wide"] * 0.2, n["bridge"]], [x + n["wide"] * 1.7, y - 0.004], [x, y - 0.022], [x - n["wide"] * 0.4, y + 0.02]], shade, both=False)
    P.line([[x - n["wide"] * 0.9, y - 0.006], [x, y - 0.024], [x + n["wide"] * 1.3, y - 0.004]], [0.003, 0.014, 0.003], ink, both=False)
    m = f["mouth"]
    P.line([m["left"], m["middle"], m["right"]], [m["wide"] * 0.3, m["wide"], m["wide"] * 0.3], ink, both=False)
    P.line([[-0.06, m["lip"]], [0.0, m["lip"] - 0.006], [0.06, m["lip"]]], [0.002, 0.012, 0.002], shade, both=False)
    for q in f.get("more", []):
        if "line" in q:
            P.line(q["line"], q["wide"], q.get("colour", ink), q.get("both", True))
        else:
            P.poly(q["poly"], q.get("colour", ink), q.get("both", True))
    return P


def shut(f, calm):
    """The finished face, its eyes covered with plain lid and one bowed stroke."""
    import cv2
    P = Paper(f["skin"])
    P.im = calm.astype(np.float32)
    core = calm[FRAME * 6:-FRAME * 6, FRAME * 6:-FRAME * 6].reshape(-1, 3)
    key = (core // 6).astype(int) @ [4096, 64, 1]
    v, at, c = np.unique(key, return_inverse=True, return_counts=True)
    skin = np.median(core[at == c.argmax()], 0)
    e, w = f["eye"], f["lid"]["wide"]
    brow_ = Paper((0, 0, 0))
    brow_.im[:] = 0
    brow(brow_, dict(f, brow=dict(f["brow"], colour=[255, 255, 255])))
    keep = cv2.dilate(brow_.im[..., 0], np.ones((5, 5))) / 255                 # the eyebrow stays as it is painted
    m = np.zeros((SIZE, SIZE), np.uint8)
    for s in (1, -1):
        cv2.fillPoly(m, [np.round(P.px(eye_shape(f), s)).astype(np.int32)], 255)
    round_ = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(r * P.k) + 1,) * 2)
    over = cv2.GaussianBlur(cv2.dilate(m, round_(w * 1.05)), (0, 0), 2).astype(np.float32) / 255      # the eye with its lashes
    P.put((over * (1 - keep))[..., None], skin)
    low, across = min(q[1] for q in lid(e, "bottom")[1:-1]) + 0.015, np.mean([q[0] for q in lid(e, "top")[1:-1]])
    P.line([[e["inner"][0], e["inner"][1] - 0.012], [across - 0.03, low], [e["outer"][0], e["outer"][1] - 0.02]], [w * 0.15, w * 0.8, w * 0.3], f["ink"])
    m = np.where(keep > 0.02, 0, cv2.dilate(m, round_(w * 1.5))).astype(np.uint8)
    return P, m


def inside_frame(path):
    """A painted face without its grey frame, wherever the painter put that."""
    import cv2
    im = cv2.imread(path)
    if im is None:
        sys.exit(f"cannot read {path}")
    im = im[..., ::-1]
    h, w = im.shape[:2]
    if abs(h / w - 1) > 0.01:
        sys.exit(f"{path} is {w} x {h}: the face must come back square like the layout")
    grey = np.linalg.norm(im.astype(np.float32) - GREY, axis=2) < 30
    lim = round(w * 0.04)
    side = lambda q: next((i for i in range(lim) if q[i] < 0.5), 0)
    c, r = grey[lim:-lim].mean(0), grey[:, lim:-lim].mean(1)
    x0, x1, y0, y1 = side(c), w - side(c[::-1]), side(r), h - side(r[::-1])
    return im[y0:y1, x0:x1].astype(np.float32)


def lay(g):
    import cv2
    import common
    import find_blender
    os.makedirs(g.out, exist_ok=True)
    n, m = g.size, round(g.size * 0.04)
    paths = []
    for mood, src in (("calm", g.face), ("blink", g.blink)):
        if not src:
            paths.append("-")
            continue
        im = cv2.resize(inside_frame(src), (n - 2 * m, n - 2 * m), interpolation=cv2.INTER_AREA)
        q = im[n // 10:-n // 10, n // 10:-n // 10].reshape(-1, 3)
        key = (q // 6).astype(int) @ [4096, 64, 1]
        v, at, c = np.unique(key, return_inverse=True, return_counts=True)
        came = np.median(q[at == c.argmax()], 0)
        want = np.array([float(x) for x in g.skin.split(",")]) if g.skin else came if mood == "calm" else want
        near = np.exp(-(np.linalg.norm(im - came, axis=2) / 60) ** 2)[..., None]
        im = np.clip(im + (want - came) * near, 0, 255)                         # his face and his body are one skin
        y, x = np.mgrid[0:len(im), 0:len(im)] + 0.5
        d = np.minimum(np.minimum(x, len(im) - x), np.minimum(y, len(im) - y)) / len(im)
        w = np.clip(d / 0.045, 0, 1)[..., None]
        w = w * w * (3 - 2 * w)
        full = np.full((n, n, 3), want, np.float32)
        full[m:n - m, m:n - m] = im * w + want * (1 - w)                         # at its edge the picture runs into plain skin, which goes on round the head
        red = common.strong_red(full).mean()
        if red > 0.0005:
            print(f"NOTE: {red:.2%} of the {mood} face is a full, clean red. Roblox's check may take it for blood" + ("; now it is a little less full" if g.calm_reds else ": --calm-reds 1 holds it a little less full"))
            full = common.calm_red(full) if g.calm_reds else full
        f = os.path.abspath(os.path.join(g.out, f"face_{mood}.png"))
        cv2.imwrite(f, np.clip(full + 0.5, 0, 255).astype(np.uint8)[..., ::-1])
        paths.append(f)
        print(f"{mood}: skin came as {came.round().astype(int).tolist()}, now {np.round(want).astype(int).tolist()}; wrote {f}")
    find_blender.run(os.path.abspath(__file__), *paths, blend=os.path.abspath(g.file))
    print("the head wears face_calm.png")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("step", choices=["example", "layout", "blink", "lay"]), a.add_argument("file"), a.add_argument("--out"), a.add_argument("--calm"), a.add_argument("--face"), a.add_argument("--blink")
    a.add_argument("--look", default="calm", choices=sorted(LOOKS)), a.add_argument("--skin", default=""), a.add_argument("--size", type=int, default=2048), a.add_argument("--calm-reds", type=int, default=0)
    g = a.parse_args()
    if g.step == "example":
        if os.path.exists(g.file):
            sys.exit(f"{g.file} is there already: change it, or take another name")
        json.dump(LOOKS[g.look], open(g.file, "w", encoding="utf-8"), indent=1)
        return print("wrote", g.file)
    if not g.out or (g.step == "blink" and not g.calm) or (g.step == "lay" and not g.face):
        sys.exit(f"{g.step} also needs " + {"layout": "--out", "blink": "--calm and --out", "lay": "--face and --out"}[g.step])
    if g.step == "lay":
        return lay(g)
    import cv2
    f = json.load(open(g.file, encoding="utf-8"))
    if g.step == "layout":
        P = rough(f)
    else:
        calm = cv2.imread(g.calm)
        if calm is None:
            sys.exit(f"cannot read {g.calm}")
        P, m = shut(f, cv2.resize(calm, (SIZE, SIZE), interpolation=cv2.INTER_AREA)[..., ::-1])
        cv2.imwrite(os.path.splitext(g.out)[0] + "_mask.png", m)
        print("wrote", os.path.splitext(g.out)[0] + "_mask.png (white: the only places that may change)")
    cv2.imwrite(g.out, np.clip(P.im + 0.5, 0, 255).astype(np.uint8)[..., ::-1])
    print("wrote", g.out)


if bpy is not None:
    x = sys.argv[sys.argv.index("--") + 1:]
    wear(*x)
elif __name__ == "__main__":
    main()
