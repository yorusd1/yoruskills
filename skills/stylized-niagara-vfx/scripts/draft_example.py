"""A small scene for draft.py: a bolt comes down on a post, its light runs over the floor, sparks fly.

    python scripts/draft.py scripts/draft_example.py rows.jpg --times 0.05,0.2,0.217,0.233,0.283,0.35,0.417,0.5 --columns 4
    python scripts/draft.py scripts/draft_example.py film.mp4 --to 1.2 --fps 30
"""
import numpy as np

import draft as d

HIT, TIP = 0.2, np.array([0.0, 0.0, 300.0])          # when and where the bolt lands
GOLD = [(0.0, (0.55, 0.16, 0.02)), (0.18, (1.3, 0.62, 0.10)), (0.50, (2.2, 1.55, 0.70)), (0.80, (5.0, 4.6, 3.6))]          # rim, colour, pale, white: one heat, four tones


def camera(t):
    return dict(eye=(-900, -230, 150), look=(0, 60, 270), fov=64)


def power(t):          # 0 before the blow, 1 at the blow, trembling with every new drawing
    return 0.0 if t < HIT else float(np.exp(-3.2 * (t - HIT))) * (0.75 + 0.25 * np.random.default_rng(int(t * 30)).random())


def place(t):          # the place goes dark while the power stands, so that its light counts
    day = np.interp(t, [0.0, 0.15, 0.8, 1.2], [0.6, 0.10, 0.10, 0.6])
    return dict(ambient=np.multiply((0.30, 0.36, 0.50), day), sun=np.multiply((0.8, 0.72, 0.6), max(day - 0.1, 0)), sky=np.multiply((0.14, 0.22, 0.36), day), haze=np.multiply((0.40, 0.44, 0.50), day))


def solids(t):
    return [d.Solid(d.box((0, 0, 0), (70, 90, 300), 25), (0.45, 0.42, 0.40))] + [d.Solid(d.box((700, y, 0), (90, 110, s), y), (0.45, 0.42, 0.40)) for y, s in ((-620, 340), (-240, 260), (330, 390), (760, 300))]


def lamps(t):          # it stands behind the post: the post stays dark in front of the light
    return [((130, 50, 330), np.multiply((9.0, 5.4, 2.0), power(t)), 420)]


def way(start, end, seed, wild, kinks=11):
    """A bolt's path: uneven kinks, no piece further off the way than about sixty degrees, or it draws loops and letters."""
    r, start, end = np.random.default_rng(seed), np.asarray(start, float), np.asarray(end, float)
    s = np.concatenate([[0], np.cumsum(r.uniform(0.3, 1.7, kinks + 1))])
    s, long, line, off = s / s[-1], np.linalg.norm(end - start), d.unit(end - start), np.zeros((kinks + 2, 3))
    for k in range(1, kinks + 1):
        aside = r.normal(size=3)
        off[k] = 0.8 * off[k - 1] + d.unit(aside - line * (aside @ line)) * (s[k] - s[k - 1]) * long * r.uniform(0.3, 1.2) * wild
    return start + (end - start) * s[:, None] + off * (1 - s ** 6)[:, None]          # still at both ends


def bolt(path, widths, strength, cam, name):
    """The body, and behind it a wide glow along the same way without its kinks, or the glow would fold over itself there."""
    widths = np.asarray(widths, float)
    fine = np.linspace(0, len(path) - 1, 40)
    calm = np.stack([np.interp(fine, np.arange(len(path)), path[:, k]) for k in range(3)], 1)
    calm = np.stack([np.convolve(np.pad(calm[:, k], 7, "edge"), np.hanning(17)[1:-1] / 8, "valid") for k in range(3)], 1)
    broad = np.interp(fine, np.arange(len(path)), np.broadcast_to(widths, (len(path),))) * 7 + 12

    def body(p):
        half = np.interp(p.uv[:, 0], np.linspace(0, 1, len(widths)), widths) / 2
        heat = 1 - np.abs(2 * p.uv[:, 1] - 1)          # 0 at the rim, 1 in the middle: every tone comes from it
        cover = np.clip(heat * half / (1.5 * p.pixel), 0, 1) * np.clip(half / p.pixel, 0, 1)          # a line under a picture point loses cover, not softness
        return d.ramp(heat, GOLD) * cover[:, None], cover

    def glow(p):
        ends = np.clip(p.uv[:, 0] * (1 - p.uv[:, 0]) * 6, 0, 1)          # no glow is cut straight by the end of its strip
        return np.multiply((1.0, 0.42, 0.08), strength * 0.45) * (d.smooth(1, 0, np.abs(2 * p.uv[:, 1] - 1)) ** 2 * ends)[:, None], 0.0

    return [d.Layer(name + "-glow", d.ribbon(calm, broad, cam), glow), d.Layer(name, d.ribbon(path, widths, cam), body)]


def layers(t):
    cam, out, u = camera(t), [], t - HIT
    if 0 <= u < 0.45:
        new, thin = int(t * 20), float(np.interp(u, [0, 0.25, 0.45], [1, 0.8, 0]))          # another drawing every third picture. It grows thin before it goes
        trunk = way((60, -40, 1500), TIP, new, 1.0, 18)
        out += bolt(trunk, np.linspace(40, 13, 20) * thin, thin, cam, "bolt")
        fork = trunk[np.argmin(np.abs(trunk[:, 2] - 640))]
        out += bolt(way(fork, fork + (0, 230, -250), new + 500, 0.8, 8), np.linspace(13, 0, 10) * thin, thin * 0.5, cam, "arm")
    if 0 <= u < 0.6:
        r = np.random.default_rng(4)          # sparks: thin, long, every one on a way and with a life of its own
        for k in range(16):
            push, life = d.unit(r.normal(size=3) + (0, 0, 0.8)) * r.uniform(350, 1100), r.uniform(0.18, 0.6)
            if u < life:
                at, speed = TIP + push * (u + 0.02) - np.array([0, 0, 490]) * u * u, push - np.array([0, 0, 980]) * u
                out += bolt(np.stack([at - speed * 0.03, at, at + speed * 0.012]), [0, 5 * (1 - u / life), 0], 0.5, cam, "sparks")
    return out
