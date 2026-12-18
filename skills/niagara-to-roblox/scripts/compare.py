"""Niagara's own film and Studio's, the same moment through the same camera: how far apart, and both in one video."""
import json
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np


def pair(a, b):
    """Both at the film's height, cut to the width they share."""
    h, w = a.shape[:2]
    b = cv2.resize(b, (round(b.shape[1] * h / b.shape[0]), h), interpolation=cv2.INTER_AREA if b.shape[0] >= h else cv2.INTER_CUBIC)
    c = min(w, b.shape[1]) // 2 * 2
    return a[:, (w - c) // 2:(w - c) // 2 + c], b[:, (b.shape[1] - c) // 2:(b.shape[1] - c) // 2 + c]


def likeness(a, b):
    """SSIM of the two greys: 1 is the same picture."""
    a, b = (cv2.cvtColor(q, cv2.COLOR_BGR2GRAY).astype(np.float32) for q in (a, b))
    g = lambda q: cv2.GaussianBlur(q, (11, 11), 1.5)
    ma, mb = g(a), g(b)
    va, vb, vab = g(a * a) - ma * ma, g(b * b) - mb * mb, g(a * b) - ma * mb
    c1, c2 = (.01 * 255) ** 2, (.03 * 255) ** 2
    return (((2 * ma * mb + c1) * (2 * vab + c2)) / ((ma * ma + mb * mb + c1) * (va + vb + c2)))


def one(job):
    cv2.setNumThreads(1)
    film, studio, n = job
    a, b = cv2.imread(str(film / ("f%05d.png" % n))), cv2.imread(str(studio / ("f%05d.png" % n)))
    if a is None or b is None:
        return None
    a, b = pair(a, b)
    d = np.abs(a.astype(int) - b.astype(int))
    lit = cv2.dilate((np.maximum(a, b).max(-1) > 12).astype(np.uint8), np.ones((9, 9))) > 0   # (black everywhere else says nothing)
    s = likeness(a, b)
    shows = [int((q.max(-1) > 12).sum()) for q in (a, b)]
    return [n, float(d[lit].mean()) if lit.any() else 0., float((d.max(-1)[lit] > 24).mean() * 100) if lit.any() else 0., float(s[lit].mean()) if lit.any() else 1., *shows]


def label(image, text, colour):
    cv2.putText(image, text, (18, 34), cv2.FONT_HERSHEY_SIMPLEX, .9, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(image, text, (18, 34), cv2.FONT_HERSHEY_SIMPLEX, .9, colour, 2, cv2.LINE_AA)
    return image


def side_by_side(film, studio, n):
    a, b = pair(cv2.imread(str(film / ("f%05d.png" % n))), cv2.imread(str(studio / ("f%05d.png" % n))))
    gap = np.full((a.shape[0], 8, 3), 40, np.uint8)
    return np.concatenate([label(a.copy(), "Niagara", (255, 214, 112)), gap, label(b.copy(), "Roblox Studio", (92, 205, 255))], 1)


def compare(work, moves, fps):
    work, every = Path(work), {}
    for move in moves:
        film, studio = work / "film" / move, work / "studio" / move
        ks = sorted({int(p.stem[1:]) for p in film.glob("f*.png")} & {int(p.stem[1:]) for p in studio.glob("f*.png")})
        if not ks:
            print("%-8s nothing to compare yet" % move)
            continue
        with ProcessPoolExecutor() as pool:
            rows = [r for r in pool.map(one, [(film, studio, k) for k in ks], chunksize=8) if r]
        all_, every[move] = np.array(rows), rows
        q = all_[(all_[:, 4] + all_[:, 5]) > 0]      # (a moment that is black in both says nothing, and would only flatter the numbers)
        if not len(q):
            print("%-8s all %d moments are black in both films: nothing was compared. Is the effect in the picture?" % (move, len(all_)))
            continue
        print("%-8s %d moments. Where either shows something: %.1f of 255 apart on average (worst moment %.1f), %.1f %% of pixels more than 24 apart, likeness %.3f (worst %.3f at %d)" % (
            move, len(q), q[:, 1].mean(), q[:, 1].max(), q[:, 2].mean(), q[:, 3].mean(), q[:, 3].min(), q[q[:, 3].argmin(), 0]))
        empty, one_sided = len(all_) - len(q), int(((q[:, 4] == 0) | (q[:, 5] == 0)).sum())
        if empty > .4 * len(all_):
            print("         ! %d of %d moments are black in both films and were not counted. If the effect should be in view there, the camera misses it." % (empty, len(all_)))
        if one_sided:
            print("         ! in %d moments only one of the two shows anything" % one_sided)
        out = work / ("compare_%s.mp4" % move)
        first = side_by_side(film, studio, ks[0])
        h, w = first.shape[0] // 2 * 2, first.shape[1] // 2 * 2
        tool = shutil.which("ffmpeg")
        if tool:
            pipe = subprocess.Popen([tool, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (w, h), "-r", str(fps), "-i", "-",
                                     "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
            put, end = (lambda f: pipe.stdin.write(np.ascontiguousarray(f).tobytes())), (lambda: (pipe.stdin.close(), pipe.wait()))
        else:
            v = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
            put, end = v.write, v.release
        for k in ks:
            put(side_by_side(film, studio, k)[:h, :w])
        end()
        # the moments to look at: spread over the take, and the worst
        seen = [int(v) for v in q[:, 0]]
        pick = [seen[int(i)] for i in np.linspace(len(seen) * .08, max(len(seen) * .92 - 1, 0), 5)] + [int(q[q[:, 3].argmin(), 0])]
        sheet = np.concatenate([cv2.resize(side_by_side(film, studio, k), (960, round(960 * h / w)), interpolation=cv2.INTER_AREA) for k in pick], 0)
        cv2.imwrite(str(work / ("compare_%s.png" % move)), sheet)
        print("         %s and %s (five moments, then the worst)" % (out, work / ("compare_%s.png" % move)))
    (work / "compare.json").write_text(json.dumps(every))
