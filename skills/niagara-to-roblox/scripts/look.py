"""What light looks like on both sides. Unreal adds light up in linear light and shows it through a film curve; Studio lays pictures over
each other in the square root of light and has a curve of its own. Everything here turns one into the other."""
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

TONE = json.loads((Path(__file__).resolve().parent / "studio_tone.json").read_text(encoding="utf-8"))
MOST = float(TONE["most"])  # the light a white texel stands for in Studio: over 2, so the game's own bloom takes the hottest parts
ROOT = math.sqrt(MOST)
# what Studio shows (0..255) for a grey texel of 0..255, made to rise all the way so it can be read backwards
SHOWN = np.maximum(np.maximum.accumulate(np.array(TONE["shown_for_texel"], float)) - 1.6 * np.linspace(1, 0, 256) ** 8, 0) + np.arange(256) * 1e-4


class Look:
    """curve: "film" (the usual fit of the ACES film curve, close to what Unreal's viewport shows) or "plain" (no curve, for projects that
    switched the tone mapper off). exposure: how much brighter or darker, in stops, as the camera's exposure compensation."""

    def __init__(self, curve="film", exposure=0.0, behind=.35):
        self.curve, self.gain, self.behind = curve, 2.0 ** exposure, behind

    def shown(self, x):
        """Linear light -> 0..1 as Unreal shows it."""
        x = np.maximum(x, 0) * self.gain
        if self.curve == "plain":
            x = np.minimum(x, 1)
            return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
        return np.sqrt(np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1))

    def root(self, x):
        """Linear light -> the root of the light at which Studio shows the same."""
        return (np.interp(self.shown(x) * 255., SHOWN, np.arange(256)) / 255. * ROOT).astype(np.float32)

    def card(self, light, cover, solid):
        """One surface (its light over black, and how much it hides) -> root light already times its cover, and the cover. What is behind a
        see-through surface isn't known: it comes out the same over black and over something pale, and close to it in between."""
        if solid:
            a = (cover > .5).astype(np.float32)
            return self.root(light) * a[..., None], a
        y1 = self.root(light)
        y2 = self.root(light + self.behind * (1 - cover[..., None]))
        keep = np.clip((y2 - y1).mean(-1) / float(self.root(np.array(self.behind))), 0, 1)
        return y1, np.clip(np.maximum(1 - keep, y1.max(-1) / ROOT), 0, 1)


def spread(rgb, there):
    """Colours carried on under what is cut away, so an edge never blends toward black."""
    if there.all() or not there.any():
        return rgb
    i = ndimage.distance_transform_edt(~there, return_distances=False, return_indices=True)
    return rgb[tuple(i)]


_NOISE = np.random.default_rng(7)


def picture(G, A, smooth=True):
    """Root light and cover -> the picture's bytes."""
    there = A > 1.5 / 255
    t = spread(np.clip(G / np.maximum(A, 1e-5)[..., None] / ROOT, 0, 1), there)
    out = np.dstack([t * 255, np.where(there, A, 0) * 255])
    if smooth:  # (a little noise instead of steps in soft light)
        out = out + _NOISE.uniform(-.5, .5, out.shape) * (out > .25) * (out < 254.75)
    return np.round(np.clip(out, 0, 255)).astype(np.uint8)
