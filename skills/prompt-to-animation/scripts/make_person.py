"""A plain jointed person for drawing key poses, for everybody without Unreal's mannequin. Human proportions, 1.8 units tall, facing -Y, made from
numbers alone. The bones carry Unreal's names, so every script here knows them.

    blender -b --factory-startup -P make_person.py -- person.blend [--studs]          --studs: 5.2 units tall, as high as a Roblox body

Use it to draw from (first_pictures.py) and to pose on (pose_from_points.py). The motion goes on to R15 with the way of video-to-roblox-mocap."""
import bpy, os, sys
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body_points import options

o, w = options(sys.argv, ("studs",))
K = 5.2 / 1.8 if o.get("studs") else 1.0
# bone: (parent, from, to) in metres; the left side is written, the right one mirrored
MID = {"pelvis": (None, (0, 0, .985), (0, 0, 1.07)), "spine_01": ("pelvis", (0, 0, 1.07), (0, .005, 1.20)), "spine_03": ("spine_01", (0, .005, 1.20), (0, .01, 1.49)),
       "neck_01": ("spine_03", (0, .01, 1.49), (0, -.005, 1.585)), "head": ("neck_01", (0, -.005, 1.585), (0, -.01, 1.80))}
LEFT = {"clavicle": ("spine_03", (.02, 0, 1.45), (.175, .01, 1.455)), "upperarm": ("clavicle", (.175, .01, 1.455), (.255, .015, 1.175)), "lowerarm": ("upperarm", (.255, .015, 1.175), (.315, -.01, .925)),
        "hand": ("lowerarm", (.315, -.01, .925), (.335, -.02, .83)), "thigh": ("pelvis", (.095, 0, .945), (.115, -.005, .515)), "calf": ("thigh", (.115, -.005, .515), (.125, .02, .09)),
        "foot": ("calf", (.125, .02, .09), (.135, -.12, .025)), "ball": ("foot", (.135, -.12, .025), (.14, -.19, .02))}
BONES = {k: (p, np.array(a), np.array(b)) for k, (p, a, b) in MID.items()}
for k, (p, a, b) in LEFT.items():
    for s, x in (("_l", 1), ("_r", -1)):
        BONES[k + s] = (p if p in MID else p + s, np.array(a) * [x, 1, 1], np.array(b) * [x, 1, 1])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 60
data = bpy.data.armatures.new("Person")
arm = bpy.data.objects.new("Person", data)
sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for k, (p, a, b) in BONES.items():
    e = data.edit_bones.new(k)
    e.head, e.tail = Vector(a * K), Vector(b * K)
    e.align_roll(Vector((0, -1, 0)))
    if p:
        e.parent = data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")
for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"
grey = bpy.data.materials.new("Grey")
grey.diffuse_color = (.62, .62, .65, 1)


def loft(name, bone, rings, n=20):
    """A smooth limb: rings = (place, half width along x, half depth along y, how square 2 = round) with the axis from ring to ring."""
    V, F, C = [], [], [np.array(r[0], float) for r in rings]
    for i, (c, rx, ry, q) in enumerate(rings):
        t = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        x = np.array([1.0, 0, 0]) - t[0] * t
        x = x / np.linalg.norm(x)
        y = np.cross(t, x)
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            u, v = np.cos(a), np.sin(a)
            V.append(C[i] + x * rx * np.sign(u) * abs(u) ** (2 / q) + y * ry * np.sign(v) * abs(v) ** (2 / q))
    for i in range(len(rings) - 1):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(np.array(v) * K) for v in V], [], F)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    me.materials.append(grey)
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.parent, ob.parent_type, ob.parent_bone = arm, "BONE", bone
    b = data.bones[bone]
    ob.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local @ __import__("mathutils").Matrix.Translation((0, b.length, 0))).inverted()
    return ob


def tube(name, bone, a, b, radii, squash=1.0, bow=(0, 0, 0)):
    """radii at even steps from a to b, closed by round ends."""
    a, b, bow = np.array(a, float), np.array(b, float), np.array(bow, float)
    d = b - a
    L, r0, r1, m = np.linalg.norm(d), radii[0], radii[-1], len(radii)
    R = [(a - d / L * r0 * s, r0 * c, r0 * c * squash, 2) for s, c in ((.95, .3), (.6, .8))]
    R += [(a + d * i / (m - 1) + bow * np.sin(np.pi * i / (m - 1)), r, r * squash, 2) for i, r in enumerate(radii)]
    R += [(b + d / L * r1 * s, r1 * c, r1 * c * squash, 2) for s, c in ((.6, .8), (.95, .3))]
    return loft(name, bone, R)


loft("Pelvis", "pelvis", [((0, .01, .86), .05, .06, 2), ((0, .012, .895), .125, .098, 2.2), ((0, .015, .955), .168, .108, 2.3), ((0, .008, 1.01), .158, .1, 2.3), ((0, .002, 1.07), .138, .09, 2.2), ((0, 0, 1.10), .12, .08, 2.2)])
loft("Belly", "spine_01", [((0, 0, 1.055), .125, .08, 2.2), ((0, 0, 1.09), .136, .09, 2.2), ((0, .002, 1.15), .135, .09, 2.3), ((0, .004, 1.22), .142, .096, 2.3), ((0, .005, 1.25), .13, .088, 2.2)])
loft("Chest", "spine_03", [((0, .004, 1.19), .13, .09, 2.2), ((0, .004, 1.24), .152, .104, 2.4), ((0, 0, 1.32), .172, .118, 2.5), ((0, .002, 1.40), .175, .112, 2.5), ((0, .008, 1.455), .15, .092, 2.3), ((0, .01, 1.495), .085, .068, 2.1), ((0, .01, 1.515), .055, .055, 2)])
tube("Neck", "neck_01", (0, .01, 1.49), (0, -.002, 1.60), [.058, .054, .053, .054])
loft("Head", "head", [((0, -.03, 1.572), .03, .035, 2), ((0, -.028, 1.59), .05, .06, 2), ((0, -.018, 1.625), .066, .082, 2), ((0, -.006, 1.68), .076, .098, 2), ((0, 0, 1.73), .076, .1, 2), ((0, .004, 1.77), .062, .082, 2), ((0, .006, 1.79), .035, .048, 2), ((0, .006, 1.796), .012, .016, 2)])
tube("Nose", "head", (0, -.092, 1.672), (0, -.099, 1.65), [.011, .014])
for s, x in (("_l", 1), ("_r", -1)):
    A = lambda k, i: BONES[k + s][i]
    tube("Shoulder" + s, "upperarm" + s, A("upperarm", 1) * [1, 1, 1] + [x * .002, 0, .004], A("upperarm", 1) + [x * .022, 0, -.075], [.057, .058, .052])
    tube("Upper arm" + s, "upperarm" + s, A("upperarm", 1), A("upperarm", 2), [.046, .05, .049, .043, .037], bow=(0, -.004, 0))
    tube("Lower arm" + s, "lowerarm" + s, A("lowerarm", 1), A("lowerarm", 2), [.038, .043, .039, .031, .026])
    h, t = A("hand", 1), A("hand", 2)
    loft("Hand" + s, "hand" + s, [(h + (t - h) * u, a, b, 2.6) for u, a, b in ((-.12, .018, .022), (.05, .02, .03), (.45, .017, .041), (.85, .015, .042), (1.35, .012, .036), (1.75, .009, .026))])
    tube("Thumb" + s, "hand" + s, h + (t - h) * .35 + [0, -.034, 0], h + (t - h) * 1.0 + [0, -.058, 0], [.013, .012, .01])
    tube("Thigh" + s, "thigh" + s, A("thigh", 1) + [0, 0, .01], A("thigh", 2), [.083, .087, .079, .067, .056], bow=(x * .006, -.012, 0))
    tube("Shin" + s, "calf" + s, A("calf", 1), A("calf", 2), [.054, .058, .056, .044, .035], bow=(0, .012, 0))
    a = A("foot", 1)
    loft("Foot" + s, "foot" + s, [((a[0], .075, .035), .022, .022, 2.2), ((a[0], .055, .042), .036, .04, 2.4), ((a[0], .01, .048), .038, .046, 2.4), ((a[0] + x * .004, -.05, .039), .043, .037, 2.5), ((a[0] + x * .008, -.105, .029), .048, .027, 2.6), ((a[0] + x * .009, -.13, .025), .047, .023, 2.6)])
    loft("Toes" + s, "ball" + s, [((a[0] + x * .009, -.115, .026), .046, .023, 2.6), ((a[0] + x * .009, -.155, .021), .044, .019, 2.6), ((a[0] + x * .005, -.19, .017), .034, .014, 2.4), ((a[0], -.205, .015), .016, .009, 2)])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(w[0] if w else "person.blend"))
print("PERSON", w[0] if w else "person.blend", len(BONES), "bones,", round(1.8 * K, 2), "units tall", flush=True)
