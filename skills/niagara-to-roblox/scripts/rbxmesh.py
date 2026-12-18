"""Roblox's own mesh file, version 2.00: points, normals, picture places and triangles, nothing else."""
import struct

import numpy as np


def write(path, points, normals, uvs, faces):
    """points (n, 3) in studs, uvs (n, 2) with v down the picture, faces (m, 3) counterclockwise from outside."""
    n = len(points)
    v = np.zeros(n, dtype=[("p", "<f4", 3), ("n", "<f4", 3), ("t", "<f4", 2), ("g", "i1", 4), ("c", "u1", 4)])
    v["p"], v["n"], v["t"], v["g"], v["c"] = points, normals, uvs, (127, 0, 0, 127), 255
    faces = np.asarray(faces, "<u4")
    with open(path, "wb") as f:
        f.write(b"version 2.00\n")
        f.write(struct.pack("<HBBII", 12, v.itemsize, 12, n, len(faces)))
        f.write(v.tobytes())
        f.write(faces.tobytes())
