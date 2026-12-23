"""A whole head of hair to start from: a full core over the skull and locks in rows over it, like tiles on a roof, from the nape up to the crown.

In your hair.py:
    import kit, hairdo
    rows = hairdo.rows("short", seed=3)                    a list, one row a lock; "short", "spiky" or "long"
    rows = [r for r in rows if r["name"] != "top_04"]      take out, change or add single locks until it is the drawing's hair
    hairdo.put_all(rows, hair=(60, 62, 84), dark=(38, 38, 56))
    kit.save("C/character.blend")

A row: name, points (three or four places from the root to the tip, in studs, he looks towards -y), width, thick, and for a lock that stands up `out`, the way its ridge looks. `lay` makes the points of a lock that lies on the head.
Every row is only a beginning. The drawing decides: the big points of its outline first (match.py shows them), then the fringe, then the rest.
"""
import numpy as np

import kit

HEAD = (0.0, 0.0, 0.59, 0.59)                                                # the head's middle, its half width and its half depth
TOP, CHIN, CORNER = 2.20, 1.22, 0.20
WHORL = np.array([0.04, 0.14, TOP + 0.19])                                   # where all hair starts, a little behind the middle


def place(around, z, off):
    return np.array(kit.at(HEAD, around, z, off, CORNER), float)


def lay(name, around, z0, z1, off0, off1, width, sway=0.0, swell=0.05, thick=None):
    """A lock that lies on the head: from height z0 down (or up) to z1, `around` the head (0 in front, 90 his left, 180 behind), standing off0 away at its root and off1
    at its tip. sway: how many degrees its tip runs to the side. swell: how far its belly stands out."""
    p = [place(around, z0, off0), place(around + sway * 0.25, z0 + (z1 - z0) * 0.38, off0 + (off1 - off0) * 0.3 + swell), place(around + sway * 0.6, z0 + (z1 - z0) * 0.72, off0 + (off1 - off0) * 0.6 + swell), place(around + sway, z1, off1)]
    return dict(name=name, points=p, width=width, thick=thick)


def over(name, around, z1, off1, width, sway=0.0, rise=0.06, thick=None):
    """A lock from the whorl over the edge of the head: rise is how high it goes on the way, z1 and off1 where its tip ends."""
    edge = place(around + sway * 0.4, TOP - 0.02, 0.03)
    way = np.array([edge[0] - WHORL[0], edge[1] - WHORL[1], 0])
    a, b = WHORL + way * 0.12 - [0, 0, 0.05], WHORL + way * 0.62 + [0, 0, rise]
    return dict(name=name, points=[a, b, place(around + sway * 0.6, TOP + 0.02 + rise * 0.6, 0.09), place(around + sway, z1, off1)], width=width, thick=thick)


def rows(style="short", seed=1, round=0.7, height=1.0):
    """Fifty to sixty locks. short: tousled, combed off the crown. spiky: the crown stands up. long: the back falls down to the shoulder blades.
    round: 0 follows the square head, 1 is a round crown. height: how high the crown stands (0.5 flat, 1.5 full); for spiky, how long its spikes are."""
    g, out = np.random.default_rng(seed), []
    j = lambda v: float(g.uniform(-v, v))
    turn = lambda n, a, b, half: [a + (b - a) * (i + 0.5 * half + 0.25) / n for i in range(n)]
    down = {"short": 0.0, "spiky": 0.0, "long": 1.0}[style]
    # the nape and the sides: long, slim blades in two rows, each half a lock further round than the one below, all combed a little toward the back
    for k, (n, z0, z1, off, w) in enumerate(((13, 1.80, 1.14, 0.045, 0.31), (13, 2.08, 1.40, 0.10, 0.33))):
        for i, a in enumerate(turn(n, 72, 288, k)):
            back = np.clip((np.cos(np.radians(a - 180)) - 0.1) / 0.6, 0, 1)                  # 1 behind, 0 at the ears
            fall = down * back * (0.95 - 0.25 * k)
            comb = (10 if a < 180 else -10) * (1 - back)
            out.append(lay(f"side{k}_{i:02d}", a + j(3), z0 + j(0.03), z1 - fall + (0.10 if i % 3 == 1 else 0) + j(0.07), off - 0.06, off + (0.05 + 0.10 * g.random()) * (1 - 0.6 * down * back), w * (1 + j(0.15)), sway=comb + j(7), swell=0.045))
    # over the crown, all round: the longest ones, they run into the sides
    if style == "spiky":
        # an outer ring that leans out, an inner one that stands, two in the middle: together they fill the top, from behind too
        ring = [(0.50 * np.sin(a), -0.50 * np.cos(a), 0.60, 0.72) for a in np.radians(np.arange(12) * 30 + 12)] + [(0.27 * np.sin(a), 0.04 - 0.27 * np.cos(a), 0.28, 1.00) for a in np.radians(np.arange(6) * 60 + 25)] + [(-0.08, 0.02, 0.05, 1.16), (0.12, 0.16, 0.10, 1.04)]
        for i, (x, y, out_, tall) in enumerate(ring):
            d = np.array([x, y, 0]) / max(np.hypot(x, y), 0.05) * out_ + [0.04, 0.10, 1.0]
            d, r, h = d / np.linalg.norm(d), np.array([x, y, TOP - 0.10 * (i < 12)]), tall * height * (1 + j(0.14))
            tip = r + d * h + [x * 0.25 + j(0.05), 0.10, -0.03]
            out.append(dict(name=f"top_{i:02d}", points=[r, r + d * h * 0.35, r + d * h * 0.72 + [0, 0.02, 0.01], tip], width=(0.42 if i < 12 else 0.46) * (1 + j(0.10)), thick=0.19, out=(x, y - 0.06, 0.12)))      # out: which way its ridge looks
    else:
        n = 14
        for i in range(n):
            a = 360 * i / n + 10 + j(5)
            front = max(np.cos(np.radians(a)), 0)
            out.append(over(f"top_{i:02d}", a, (1.84 if i % 2 else 1.68) + j(0.06) + 0.26 * front, 0.16 + 0.07 * g.random(), 0.40 * (1 + j(0.12)), sway=j(10) + (8 if a < 180 else -8), rise=0.13))
            p = out[-1]["points"]
            p[1] = p[1] * [1 - 0.09 * round, 1 - 0.09 * round, 1] + [0, 0, 0.30 * (height - 1)]
            p[2] = p[2] * [1 - 0.07 * round, 1 - 0.07 * round, 1] + [0, 0, 0.12 * (height - 1) - 0.10 * round]
    # the fringe: out of the crown, over the edge, down the forehead; long ones and short ones, skin between them
    for i, (a, z1, w, s) in enumerate(((-52, 1.50, 0.30, -5), (-35, 1.68, 0.30, 4), (-17, 1.55, 0.32, 7), (3, 1.72, 0.28, -8), (19, 1.58, 0.34, 9), (38, 1.70, 0.28, -4), (54, 1.48, 0.30, 4))):
        o = over(f"fringe_{i:02d}", a, z1 + j(0.03), 0.055 + 0.02 * g.random(), w, sway=s, rise=0.05)
        o["points"][2] = place(a + s * 0.6, TOP - 0.08, 0.12)
        out.append(o)
    # before the ears
    for i, (a, z1) in enumerate(((72, 1.26), (-72, 1.32))):
        out.append(lay(f"ear_{i:02d}", a, 1.92, z1, 0.02, 0.05, 0.24, sway=-3, swell=0.05))
    # two thin ones that flick out of the shape
    for i, (a, s) in enumerate(((64, 26), (-70, -24))):
        out.append(lay(f"stray_{i:02d}", a, 2.12, 1.78 + j(0.05), 0.06, 0.30, 0.16, sway=s, swell=0.09))
    return out


def press(rows, height, gap=0.03, reach=0.22):
    """Room for a strap, a headband or the rim of a hat: every lock lies close to the head there, `gap` away. height: how high it sits, a number or a function of the
    depth y (a strap that is high in front and low behind: lambda y: 1.95 - 0.2 * y). Put the band on afterwards, about gap + 0.05 off the head."""
    for r in rows:
        for n, q in enumerate(r["points"]):
            q = np.array(q, float)
            if abs(q[2] - (height(q[1]) if callable(height) else height)) < reach:
                q[:2] = np.clip(q[:2], [-HEAD[2] - gap, -HEAD[3] - gap], [HEAD[2] + gap, HEAD[3] + gap])
                r["points"][n] = q
    return rows


def core(hair_dark, cloth="hair_dark", style="short"):
    """The full shape under the locks, in the hair's deep tone: whatever shows between two locks is shade, never skin."""
    kit.put("Head", "scalp", kit.tube((0, 0.02, 0.59, 0.57), [(1.90, 0.030), (2.06, 0.055), (2.22, 0.045), (2.35, -0.07), (2.42, -0.30)], top="closed", bottom="closed", corner=0.24), cloth, hair_dark)
    kit.put("Head", "scalp_back", kit.tube((0, 0.02, 0.59, 0.58), [(1.22, 0.012), (1.45, 0.030), (1.95, 0.040)], start=80, end=280, corner=CORNER), cloth, hair_dark)


def put_all(rows, hair, dark, cloth="hair"):
    core(dark, cloth + "_dark")
    for r in rows:
        kit.put("Head", "hair_" + r["name"], kit.lock(r["points"], r["width"], r.get("thick"), out=r.get("out"), belly=0.24, root=0.72), cloth, hair)
    print(f"{len(rows)} locks")
