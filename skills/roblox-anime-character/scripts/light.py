"""Makes a character light: at most so many triangles for all of it together, taken away where one sees it least. export.py works with this.

1. Faces nobody can see go: skin under clothes, the insides of joints. The character is looked at from 40 sides at rest and from 12 sides in every pose;
   what lies within 0.05 studs of a seen place on the same piece stays, as a reserve for poses in between.
2. Edges are drawn together one by one, over the whole character at once, always the one that changes the shape least. A flat sleeve gives away more than a
   lock of hair, without anyone sharing out numbers by hand.
3. Only whole corners go. Each one that stays keeps its place, its spot in the picture and its normal, so the picture still fits and folds keep their light.
4. What stands behind the hair (skull, scalp) stays whole, seen or not: when locks get lighter, one looks through between them. No piece gets fewer than 12
   triangles, or small locks turn into shards.
"""
import heapq
import re
import sys

import numpy as np

import common

A = np.asarray


def directions(n):
    """n ways to look, evenly round a ball, few from straight below."""
    i = np.arange(n) + 0.5
    return np.stack([np.degrees(np.pi * (1 + 5 ** 0.5) * i) % 360, np.degrees(np.arcsin(1 - 1.75 * i / n))], 1)


def share_seen(P, part, rig, k=64, rest=40, posed=12):
    """How much of every triangle shows, 0 to 1, over all the looks. P: (n, 3, 3) corners of the resting character, part: each triangle's body part."""
    parts, joints = common.rig(rig)
    got, could = np.zeros(len(P)), np.zeros(len(P))
    names = np.unique(part)
    for name in ["rest", *common.POSES]:
        M = common.stand(parts, joints) if name == "rest" else common.pose(parts, joints, name)
        T = P.copy()
        for n in names:
            if n in M:
                T[part == n] = P[part == n] @ M[n][:3, :3].T + M[n][:3, 3]
        lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
        mid, size = (lo + hi) / 2, int(np.linalg.norm(hi - lo) * k) + 6
        for az, up in directions(rest if name == "rest" else posed):
            right, high, toward = common.eye(az, up)
            X, Y, Z = size / 2 + (T - mid) @ right * k, size / 2 - (T - mid) @ high * k, (T - mid) @ toward
            area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
            ids = np.nonzero(area < 0)[0]                                       # Roblox draws only the side that faces us
            seen, _ = common.scan(X[ids], Y[ids], Z[ids], size, size)
            got[ids] += np.bincount(seen[seen >= 0], minlength=len(ids))
            could[ids] -= area[ids] / 2
    return np.where(got > 0, np.maximum(got / np.maximum(could, 1e-9), 1e-3), 0).clip(0, 1)


def near_seen(V, F, share, margin=0.05):
    """Which faces of a piece stay: the seen ones and what lies near them."""
    from mathutils.bvhtree import BVHTree
    keep = share > 0
    if keep.all() or not keep.any():
        return keep
    tree = BVHTree.FromPolygons(V.tolist(), F[keep].tolist())
    on = np.zeros(len(V), bool)
    on[F[keep]] = True
    for v in np.unique(F[~keep]):
        on[v] = on[v] or tree.find_nearest(V[v].tolist(), margin)[0] is not None
    return keep | on[F].any(1)


def spots(F, uv, N):
    """A number for every corner: corners that share a point, a spot in the picture and a normal share the number. Gives (numbers, uv a number, normal a number)."""
    C, U, M, known = np.empty(F.shape, np.int64), [], [], {}
    key = np.round(uv * 1e5).astype(np.int64)
    for f, (vs, ks, ns, us) in enumerate(zip(F.tolist(), key.tolist(), N.tolist(), uv.tolist())):
        for i in range(3):
            n, group = ns[i], known.setdefault((vs[i], *ks[i]), [])
            w = next((w for w, m in group if n[0] * m[0] + n[1] * m[1] + n[2] * m[2] > 0.94), None)
            if w is None:
                w = len(U)
                group.append((w, n))
                U.append(us[i])
                M.append(n)
            C[f, i] = w
    return C, A(U, float), A(M, float)


def planes(V, F, C, weight, real):
    """What every point remembers of the shape: the planes of its faces, and planes that stand on open edges and on the seams of the picture."""
    P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    size = np.linalg.norm(n, axis=1)
    n /= np.maximum(size, 1e-12)[:, None]
    Q, S = np.zeros((len(V), 10)), np.zeros(len(V))

    def add(at, n, p, w):
        q = np.c_[n, -(n * p).sum(1)]
        i, j = np.triu_indices(4)
        m = q[:, i] * q[:, j] * w[:, None]
        for c in at:
            for x in range(10):
                Q[:, x] += np.bincount(c, m[:, x], len(V))
    add(F.T, n, P[:, 0], size / 2 * weight)
    for c in F.T:
        S += np.bincount(c, size / 2, len(V))
    a, b = F[:, [0, 1, 2]].ravel(), F[:, [1, 2, 0]].ravel()
    ca, cb, f = C[:, [0, 1, 2]].ravel(), C[:, [1, 2, 0]].ravel(), np.repeat(np.arange(len(F)), 3)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    ca, cb = np.where(a < b, ca, cb), np.where(a < b, cb, ca)
    _, back, many = np.unique(lo * len(V) + hi, return_inverse=True, return_counts=True)
    first = np.full((len(many), 2), -1)
    first[back] = np.c_[ca, cb]                                                 # one of its faces; another one that differs makes the edge a seam
    differs = np.zeros(len(many), bool)
    np.logical_or.at(differs, back, (first[back] != np.c_[ca, cb]).any(1))
    open_, seam = many[back] == 1, differs[back] & (many[back] == 2)
    hard = np.where(open_, np.where(real[lo] & real[hi], 2.0, 0.06), np.where(seam, 0.5, 0))
    q = hard > 0
    e = V[hi[q]] - V[lo[q]]
    m = np.cross(e, n[f[q]])
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    add((lo[q], hi[q]), m, V[lo[q]], (e ** 2).sum(1) * hard[q] * weight[f[q]])
    return Q, S


def thin(V, F, C, U, M, weight, piece, real, budget, least=12, light=0.09):
    """Draws edges together until no more than budget faces are left. Gives the faces' points and corner numbers, and which faces they were.
    light: how much a wrong normal counts, as studs: a point goes only where the points that stay give the same light at its place."""
    Q, S = planes(V, F, C, weight, real)
    P = V[F]
    T = np.bincount(F.ravel(), np.repeat(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2 * weight, 3), len(V)).tolist()
    Q, S, X, U, M, F, C, piece = Q.tolist(), S.tolist(), V.tolist(), U.tolist(), M.tolist(), F.tolist(), C.tolist(), piece.tolist()
    left, count, lost = np.bincount(piece).tolist(), len(F), [0.0] * len(X)
    at, stamp = [set() for _ in X], [0] * len(X)
    for f, vs in enumerate(F):
        for v in vs:
            at[v].add(f)

    def price(u, v):
        p, q, (x, y, z), (a, b, c) = Q[u], Q[v], X[v], X[u]
        e = [i + j for i, j in zip(p, q)]
        d = e[0] * x * x + e[4] * y * y + e[7] * z * z + e[9] + 2 * (e[1] * x * y + e[2] * x * z + e[3] * x + e[5] * y * z + e[6] * y + e[8] * z)
        return (max(d, 0) + lost[u] + lost[v] + dim(u, v)) / (S[u] + S[v] + 1e-9) ** 0.5 + 1e-8 * ((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2)

    def dim(u, v):
        """How wrong the light at u's place would be without u."""
        o, x, worst = X[u], X[v], 0.0
        both = at[u] & at[v]
        for f in at[u] - both:
            a, c = F[f], C[f]
            i = a.index(u)
            p, q = X[a[i - 2]], X[a[i - 1]]
            r, s, t = (p[0] - x[0], p[1] - x[1], p[2] - x[2]), (q[0] - x[0], q[1] - x[1], q[2] - x[2]), (o[0] - x[0], o[1] - x[1], o[2] - x[2])
            rr, ss, rs = r[0] * r[0] + r[1] * r[1] + r[2] * r[2], s[0] * s[0] + s[1] * s[1] + s[2] * s[2], r[0] * s[0] + r[1] * s[1] + r[2] * s[2]
            tr, ts, k = t[0] * r[0] + t[1] * r[1] + t[2] * r[2], t[0] * s[0] + t[1] * s[1] + t[2] * s[2], rr * ss - rs * rs
            if k < 1e-14:
                continue
            g, h = (tr * ss - ts * rs) / k, (ts * rr - tr * rs) / k
            if g < -0.01 or h < -0.01:                                          # u does not lie in this one of the new faces
                continue
            w = c[i]
            e = next((C[n][F[n].index(v)] for n in both if C[n][F[n].index(u)] == w), None)
            if e is None:
                continue
            j, A1, A2, A3, l = max(1 - g - h, 0), M[e], M[c[i - 2]], M[c[i - 1]], M[w]
            n = [j * b + g * y + h * z for b, y, z in zip(A1, A2, A3)]
            m = (n[0] * l[0] + n[1] * l[1] + n[2] * l[2]) / max((n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5, 1e-9)
            worst = max(worst, 2 - 2 * m)
        return light * light * worst * T[u]

    def offer(u, v):
        a, b = price(u, v), price(v, u)
        heapq.heappush(heap, (a, u, v, stamp[u], stamp[v], b) if a <= b else (b, v, u, stamp[v], stamp[u], a))

    def around(v):
        return {n for f in at[v] for n in F[f]} - {v}

    def allowed(u, v):
        """The new corner number for each of u's, when u may go to v; else None."""
        both, ring, mine, to = at[u] & at[v], {}, set(), {}
        if not 1 <= len(both) <= 2:
            return None
        for f in at[u]:
            a = F[f]
            i = a.index(u)
            mine.add(C[f][i])
            for n in (a[i - 1], a[i - 2]):
                ring[n] = ring.get(n, 0) + 1
        rim = sum(n == 1 for n in ring.values())
        if max(ring.values()) > 2 or len(mine) > 2 or rim and (rim != 2 or len(both) != 1 or len(mine) != 1):
            return None
        for f in both:
            i, j = C[f][F[f].index(u)], C[f][F[f].index(v)]
            if to.setdefault(i, j) != j:
                return None
        if len(to) != len(mine) or len(ring.keys() & around(v)) != len(both):
            return None                                                         # u lies on a seam that does not lead to v, or the skin would fold onto itself
        x = X[v]
        for f in at[u] - both:
            a, c = F[f], C[f]
            i = a.index(u)
            p, q, o = X[a[i - 2]], X[a[i - 1]], X[u]                             # the next corner and the one after it
            d = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
            r, s = (x[0] - p[0], x[1] - p[1], x[2] - p[2]), (o[0] - p[0], o[1] - p[1], o[2] - p[2])
            n = (d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0])
            m = (d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0])
            nn, mm = n[0] ** 2 + n[1] ** 2 + n[2] ** 2, m[0] ** 2 + m[1] ** 2 + m[2] ** 2
            dot = n[0] * m[0] + n[1] * m[1] + n[2] * m[2]
            if nn < 1e-14 or dot <= 0 or dot * dot < 0.1 * nn * mm:
                return None                                                     # a face would turn over or vanish
            w = to[c[i]]
            k = [M[w], M[c[i - 1]], M[c[i - 2]]]
            if sum(n[0] * g[0] + n[1] * g[1] + n[2] * g[2] for g in k) < 0.6 * nn ** 0.5:
                return None
            a, b, e, g = U[c[i - 2]], U[c[i - 1]], U[w], U[c[i]]
            old = (b[0] - a[0]) * (g[1] - a[1]) - (b[1] - a[1]) * (g[0] - a[0])
            new = (b[0] - a[0]) * (e[1] - a[1]) - (b[1] - a[1]) * (e[0] - a[0])
            if old * new <= 0 and abs(old) > 1e-12:
                return None                                                     # the picture would fold
        return to
    going = True
    while count > budget and going:
        going, heap = False, []
        for u, v in {(min(a, b), max(a, b)) for f, vs in enumerate(F) if vs for a, b in ((vs[0], vs[1]), (vs[1], vs[2]), (vs[2], vs[0]))}:
            offer(u, v)
        while heap and count > budget:
            cost, u, v, su, sv, other = heapq.heappop(heap)
            if stamp[u] != su or stamp[v] != sv:
                continue
            to = allowed(u, v) if left[piece[next(iter(at[u]))]] - 2 >= least else None
            if to is None:
                if other is not None:                                           # then v to u, when its turn comes
                    heapq.heappush(heap, (other, v, u, sv, su, None))
                continue
            lost[v] += lost[u] + dim(u, v)
            for f in at[u] & at[v]:
                for n in F[f]:
                    at[n].discard(f)
                F[f] = None
                left[piece[f]] -= 1
                count -= 1
            for f in at[u]:
                i = F[f].index(u)
                F[f][i], C[f][i] = v, to[C[f][i]]
                at[v].add(f)
            at[u], stamp[u] = set(), -1
            Q[v], S[v], T[v] = [i + j for i, j in zip(Q[u], Q[v])], S[u] + S[v], T[u] + T[v]
            stamp[v] += 1
            going = True
            for n in around(v):
                offer(v, n)
    ids = [f for f, vs in enumerate(F) if vs]
    return A([F[f] for f in ids], int).reshape(-1, 3), A([C[f] for f in ids], int).reshape(-1, 3), A(ids, int)


def lighten(pieces, rig, budget, say=print):
    """pieces: rows {"name", "part", "V" (n, 3), "F" (m, 3), "uv" (m, 3, 2), "N" (m, 3, 3)}. Puts the light version in their place, and "full" and "seen" with the numbers."""
    P = np.concatenate([p["V"][p["F"]] for p in pieces])
    part = np.concatenate([np.full(len(p["F"]), p["part"]) for p in pieces])
    share, i = share_seen(P, part, rig), 0
    Vs, Fs, Cs, Us, Ms, ws, ids, real = [], [], [], [], [], [], [], []
    nv = nc = 0
    for j, p in enumerate(pieces):
        V, F = p["V"], p["F"]
        s = share[i:i + len(F)]
        i += len(F)
        behind = p["part"] == "Head" and not re.search("hair|lock|strand", p.get("name", ""), re.I)
        keep = np.ones(len(F), bool) if behind else near_seen(V, F, s)
        s = np.maximum(s, 0.25) if behind else s
        p["full"], p["seen"] = len(F), int(keep.sum())
        border = np.zeros(len(V), bool)                                         # points on an edge that was open before anything went
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        e, many = np.unique(e, axis=0, return_counts=True)
        border[e[many == 1]] = True
        F, s = F[keep], s[keep]
        C, U, M = spots(F, p["uv"][keep], p["N"][keep])
        Vs.append(V), Fs.append(F + nv), Cs.append(C + nc), Us.append(U.reshape(-1, 2)), Ms.append(M.reshape(-1, 3)), real.append(border)
        ws.append(0.04 + s), ids.append(np.full(len(F), j))
        nv, nc = nv + len(V), nc + len(U)
    V, U, M, piece = np.concatenate(Vs).astype(float), np.concatenate(Us), np.concatenate(Ms), np.concatenate(ids)
    F, C, was = thin(V, np.concatenate(Fs), np.concatenate(Cs), U, M, np.concatenate(ws), piece, np.concatenate(real), budget)
    for j, p in enumerate(pieces):
        q = piece[was] == j
        used, f = np.unique(F[q], return_inverse=True)
        p["V"], p["F"], p["uv"], p["N"] = V[used], f.reshape(-1, 3), U[C[q]], M[C[q]]
    return pieces
