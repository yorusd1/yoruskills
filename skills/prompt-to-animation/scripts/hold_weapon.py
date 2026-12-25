"""Puts a weapon in a hand, so that the first pictures and the poses know where it is.

    blender -b person.blend -P hold_weapon.py -- person-armed.blend [options]

    --object NAME      a weapon that is already in the file: its origin comes into the palm, its longest side points ahead of the hand.
                       Without it a plain stand-in sword is made, called Sword
    --length 1.1       the stand-in's length for a person of 1.8 m, from pommel to tip (it grows and shrinks with the body)
    --hand right       right or left
    --down 40          how far its far end points down from straight ahead, in degrees, while the arm hangs
    --rig NAME --map bones.json      as in first_pictures.py

It hangs the weapon from the hand's bone. Look at it once and seat it better by hand if the grip isn't in the fist. A stand-in has no edge and no style:
swap it for the real model before the move is finished, at the same place of the hand."""
import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body_points import Body, find_rig, load_map, options


def stand_in(length, k):
    """A flat box along its own -Y with a small cross guard; the origin is where the hand holds it."""
    def box(x, y0, y1, z):
        n = len(V)
        V.extend([(a, b, c) for a in (-x, x) for b in (y0, y1) for c in (-z, z)])
        F.extend([[n + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])
    V, F = [], []
    grip = .145 * length
    box(.006 * k, -(length - grip) * k, grip * k, .015 * k)
    box(.012 * k, -.075 * k, -.055 * k, .055 * k)
    me = bpy.data.meshes.new("Sword")
    me.from_pydata(V, [], F)
    o = bpy.data.objects.new("Sword", me)
    bpy.context.scene.collection.objects.link(o)
    return o, 1, -1, 2


def longest(o):
    """The long axis of a weapon, which way its far end lies from the origin, and its second axis."""
    c = np.array([(o.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for x in [o, *o.children_recursive] if x.type == "MESH" for b in x.bound_box])
    if not len(c):
        raise SystemExit("There is no mesh in " + o.name)
    size = np.ptp(c, 0) * np.abs(np.array(o.matrix_world.to_scale()))
    a, b = np.argsort(-size)[:2]
    return o, int(a), 1 if c[:, a].max() > -c[:, a].min() else -1, int(b)


def main():
    o, w = options(sys.argv, ())
    if not w:
        raise SystemExit("Say where to save it: ... -P hold_weapon.py -- armed.blend")
    arm, roles = find_rig(o.get("rig"), load_map(o))
    B, W = Body(arm, roles), arm.matrix_world
    s = ".L" if o.get("hand", "right") == "left" else ".R"
    k = B.height * B.scale / 1.8
    if o.get("object"):
        if o["object"] not in bpy.data.objects:
            raise SystemExit("There is no object called %s in this file." % o["object"])
        gun, axis, far, second = longest(bpy.data.objects[o["object"]])
    else:
        gun, axis, far, second = stand_in(float(o.get("length", 1.1)), k)
    wrist, elbow = (W @ arm.pose.bones[roles[r + s]].head for r in ("hand", "lowerarm"))
    down = (wrist - elbow).normalized()
    ahead = W.to_3x3() @ Vector(B.fwd)
    ahead = (ahead - down * ahead.dot(down)).normalized()
    t = math.radians(float(o.get("down", 40)))
    tip, up = ahead * math.cos(t) + down * math.sin(t), down * math.cos(t) - ahead * math.sin(t)
    R = [None] * 3
    R[axis], R[second] = tip * far, up
    third = 3 - axis - second
    R[third] = R[(third + 1) % 3].cross(R[(third + 2) % 3])
    size = gun.matrix_world.to_scale()
    gun.parent = None
    M = Matrix((R[0], R[1], R[2])).transposed().to_4x4()
    M.translation = wrist + down * .08 * k
    M = M @ Matrix.Diagonal((*size, 1))
    gun.parent, gun.parent_type, gun.parent_bone = arm, "BONE", roles["hand" + s]
    bpy.context.view_layer.update()
    gun.matrix_world = M
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(w[0]))
    print("WEAPON %s hangs from %s. Use it as --weapon %s" % (gun.name, roles["hand" + s], gun.name), flush=True)


main()
