"""Look at consecutive frames of a film and count its flashes.

    python scripts/frames.py film.mp4 rows.jpg --frames 120-143 --columns 6
    python scripts/frames.py film.mp4 rows.jpg --frames 100,140,180-190 --crop 400 0 640 480
    python scripts/frames.py film.mp4 --flashes

--flashes looks for opposite jumps in relative luminance (0.10 or more, the darker side under 0.80)
on a grid over the picture. A flash is a rise and a fall that at least a quarter of the picture makes
together. Keep the worst second at three or less. Flicker that every spot makes on its own (streaks
racing through) is named separately: lower its contrast where it fills the picture. This is a working
check, not a medical certificate.
Needs Python 3 with NumPy and OpenCV.
"""
import argparse

import cv2
import numpy as np


def wanted(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return out


def rows(film, out, picks, columns, width, crop):
    c, cells, k, want = cv2.VideoCapture(film), {}, 0, set(picks)
    rate = c.get(cv2.CAP_PROP_FPS) or 60.0
    while want and k <= max(want):
        ok, f = c.read()
        if not ok:
            break
        if k in want:
            if crop:
                x, y, w, h = crop
                f = f[y:y + h, x:x + w]
            f = cv2.resize(f, (width, round(width * f.shape[0] / f.shape[1])), interpolation=cv2.INTER_AREA)
            for colour, thick in (((0, 0, 0), 4), ((255, 255, 255), 1)):
                cv2.putText(f, f"{k}  {k / rate:.2f} s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colour, thick, cv2.LINE_AA)
            cells[k] = f
        k += 1
    show = [cells[k] for k in picks if k in cells]
    if not show:
        raise SystemExit("none of these frames is in the film")
    show += [np.zeros_like(show[0])] * (-len(show) % columns)
    cv2.imwrite(out, np.vstack([np.hstack(show[i:i + columns]) for i in range(0, len(show), columns)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{out}: {len(cells)} of {len(picks)} frames")


def flashes(film):
    c = cv2.VideoCapture(film)
    rate = c.get(cv2.CAP_PROP_FPS) or 60.0
    light = []
    while True:
        ok, f = c.read()
        if not ok:
            break
        f = cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        f = np.where(f <= 0.04045, f / 12.92, ((f + 0.055) / 1.055) ** 2.4)
        light.append(f @ np.array([0.0722, 0.7152, 0.2126], np.float32))
    if not light:
        raise SystemExit("cannot read the film")
    light = np.stack(light)
    n = len(light)
    turn = np.zeros(light.shape, np.int8)          # +1 a jump up of 0.10 or more against the last one, -1 a jump down
    low, high, last = light[0].copy(), light[0].copy(), np.zeros(light.shape[1:], np.int8)
    for i in range(1, n):
        low, high = np.minimum(low, light[i]), np.maximum(high, light[i])
        up = (light[i] - low >= 0.10) & (low < 0.80) & (last != 1)
        down = (high - light[i] >= 0.10) & (light[i] < 0.80) & (last != -1)
        turn[i][up], turn[i][down] = 1, -1
        last[up], last[down] = 1, -1
        high[up], low[up] = light[i][up], light[i][up]
        high[down], low[down] = light[i][down], light[i][down]
    share = turn.reshape(n, -1).mean(1)          # more cells rising than falling, or the other way, in one frame
    share = np.convolve(share, np.ones(3), "full")[:n]          # a flash may take three frames to come up
    beat, state = np.zeros(n, np.int32), 0
    for i in range(n):
        now = 1 if share[i] >= 0.25 else -1 if share[i] <= -0.25 else 0
        if now and now != state:
            beat[i], state = 1, now
    span = max(1, round(rate))
    whole = np.concatenate([[0], np.cumsum(beat)])
    each = np.concatenate([np.zeros((1,) + light.shape[1:], np.int32), np.cumsum(turn != 0, 0, dtype=np.int32)])
    starts = range(max(1, n - span + 1))
    together = [(whole[min(n, i + span)] - whole[i]) / 2 for i in starts]
    alone = [float(np.quantile((each[min(n, i + span)] - each[i]) / 2, 0.75)) for i in starts]
    at, by = int(np.argmax(together)), int(np.argmax(alone))
    worst = together[at]
    print(f"{n} frames at {rate:g} a second. Worst second: frames {at} to {min(n, at + span) - 1}, {worst:g} flashes of a quarter of the picture or more.")
    print(f"Flicker of single spots: most in frames {by} to {min(n, by + span) - 1}, {alone[by]:g} times over a quarter of the picture.")
    print("Within three." if worst <= 3 else "MORE THAN THREE: spread the bright frames, shrink them or lower their contrast.")


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("film"), a.add_argument("out", nargs="?")
    a.add_argument("--frames", default="0-23"), a.add_argument("--columns", type=int, default=6)
    a.add_argument("--width", type=int, default=420), a.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    a.add_argument("--flashes", action="store_true")
    o = a.parse_args()
    if o.out:
        rows(o.film, o.out, wanted(o.frames), o.columns, o.width, o.crop)
    if o.flashes:
        flashes(o.film)
    if not o.out and not o.flashes:
        a.error("give an output picture, --flashes, or both")


if __name__ == "__main__":
    main()
