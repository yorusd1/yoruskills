"""The pictures an image model draws key poses from: your own body without perspective on a plain light floor, its left limbs blue, its right ones orange,
a coloured point on every joint and thin lines between them.

    blender -b body.blend -P first_pictures.py -- out_folder [options]

    --rig NAME            which armature (else the first one with known bone names)       --map bones.json   bone names of a rig of your own
    --views front,three,side      the pictures to make                                    --height 1400      pixels high
    --side right          the side the camera of the side view stands on: right or left. The sheet is asked from the same side
    --frame 0             the frame of the file to show; pose the body first if the move starts from a certain stance
    --weapon OBJECT       what it holds, hanging from a hand. Three pink points: its near end, --guard, its far end. More exact: --marks "0,0,-.2; 0,0,.05; 0,0,.9"
                          (near end, guard, far end, in the object's own space). For a gun: butt, sight, muzzle
    --frames 0,20,40 --grid 4     no first pictures but one sheet of these frames, seen like the side view: to lay beside the drawn sheet
    --plain               without points and lines

It writes the pictures, joints.json (every joint's place in every picture and in space) and figure.json, the limb lengths lift_points.py asks for.
It changes nothing in the file. Drawn on the processor (Cycles), so it runs without a graphics card."""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from body_points import Body, CHAIN, find_rig, load_map, meshes_of, options

BLUE, ORANGE, GREY, PINK, PEARL, DARK = (.157, .804, .91), (.98, .667, .176), (.72, .72, .745), (.933, .259, .729), (.953, .953, .941), (.07, .075, .09)
FLOOR = (.955, .955, .948)
lin = lambda c: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def paint(arm, body):
    """Left limbs blue, right limbs orange, the rest grey, by the bone that carries each face."""
    mats = {}
    for k, c in (("L", BLUE), ("R", ORANGE), ("M", GREY)):
        m = bpy.data.materials.new("first pictures " + k)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*lin(tuple(.82 * x + .06 for x in c)), 1), .75
        mats[k] = m
    side = {}
    for x in "LR":
        for r in ("upperarm", "thigh"):
            stack = [arm.data.bones[body.roles[f"{r}.{x}"]]]
            while stack:
                b = stack.pop()
                side[b.name] = x
                stack += list(b.children)
    for i, o in enumerate(meshes_of(arm)):
        me = o.data = o.data.copy()
        if o.parent_type == "BONE" and len(me.vertices):               # blocks that overlap with a common side flicker black: each a hair smaller than the last
            V = np.array([v.co for v in me.vertices])
            m = (V.max(0) + V.min(0)) / 2
            me.vertices.foreach_set("co", (m + (V - m) * (1 - .0012 * (i % 6))).astype(np.float32).ravel())
        if o.parent == arm and o.parent_type == "BONE":
            who = [side.get(o.parent_bone, "M")] * len(me.polygons)
        else:
            names = {g.index: g.name for g in o.vertex_groups}
            top = [side.get(names.get(max(v.groups, key=lambda g: g.weight).group), "M") if v.groups else "M" for v in me.vertices]
            who = [max(set(q), key=q.count) for q in ([top[i] for i in p.vertices] for p in me.polygons)]
        me.materials.clear()
        for k in "LRM":
            me.materials.append(mats[k])
        me.polygons.foreach_set("material_index", ["LRM".index(k) for k in who])


def weapon_marks(o, opt, hand):
    """Near end, guard, far end in the world: from --marks, or the two ends of its longest side as seen from the hand."""
    if opt.get("marks"):
        P = [Vector([float(x) for x in p.split(",")]) for p in opt["marks"].split(";")]
    else:
        q = [Vector(c) for x in [o] + list(o.children_recursive) if x.type == "MESH" for c in ((o.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for b in x.bound_box)]
        lo, hi = (Vector([f(v[i] for v in q) for i in range(3)]) for f in (min, max))
        k, m = max(range(3), key=lambda i: hi[i] - lo[i]), (lo + hi) / 2
        a, b = m.copy(), m.copy()
        a[k], b[k] = lo[k], hi[k]
        h = o.matrix_world.inverted() @ Vector(hand)
        a, b = (a, b) if (a - h).length < (b - h).length else (b, a)
        P = [a, h + (b - a).normalized() * (b - a).length * .10, b]
        P[1] = a + (b - a) * max(0, min(1, (P[1] - a).dot(b - a) / (b - a).length_squared))
    return [np.array(o.matrix_world @ p) for p in P]


class View:
    """A camera without perspective. az 0 looks at a body that faces -Y from the front, -90 from its right side."""

    def __init__(s, az, el, mid, tall, W, H):
        a, e = math.radians(az), math.radians(el)
        s.to = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        s.right = np.array([math.cos(a), math.sin(a), 0.0])
        s.up, s.mid, s.px, s.W, s.H = np.cross(s.to, s.right), np.asarray(mid, float), H / tall, W, H

    def see(s, p):
        d = np.asarray(p) - s.mid
        return [float(s.W / 2 + d @ s.right * s.px), float(s.H / 2 - d @ s.up * s.px)]

    def shoot(s, file, far):
        sc = bpy.context.scene
        cam = sc.camera
        cam.matrix_world = Matrix([[*r, 0] for r in np.stack([s.right, s.up, s.to], 1).tolist()] + [[0, 0, 0, 1]])
        cam.location = Vector(s.mid + s.to * far)
        cam.data.ortho_scale = max(s.W, s.H) / s.px
        sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = s.W, s.H, file
        bpy.ops.render.render(write_still=True)


def pixels(file):
    im = bpy.data.images.load(file, check_existing=False)
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    a[..., :3] = a[..., :3] * a[..., 3:] + np.array(FLOOR, np.float32) * (1 - a[..., 3:]) if a[..., 3].min() < 1 else a[..., :3]
    a[..., 3] = 1
    return a


def save(a, file):
    im = bpy.data.images.new("out", a.shape[1], a.shape[0], alpha=False)
    im.pixels.foreach_set(a[::-1].astype(np.float32).ravel())
    im.filepath_raw, im.file_format = file, "PNG"
    im.save()
    bpy.data.images.remove(im)


def lay(a, d, x0, y0, col):
    """Colour where the distance field d is below 0, with soft edges."""
    m = np.clip(.5 - d, 0, 1)[..., None]
    q = a[y0:y0 + d.shape[0], x0:x0 + d.shape[1], :3]
    q[:] = q * (1 - m) + np.array(col, np.float32) * m


def field(a, pts, grow):
    x0, y0 = (int(max(0, min(p[i] for p in pts) - grow - 2)) for i in (0, 1))
    x1, y1 = (int(min(a.shape[1 - i], max(p[i] for p in pts) + grow + 3)) for i in (0, 1))
    return (None, 0, 0) if x1 <= x0 or y1 <= y0 else (np.stack(np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5), -1), x0, y0)


def disc(a, p, r, col):
    for q, c in ((r + r * .28 + 1, DARK), (r, col)):
        g, x, y = field(a, [p], q)
        if g is not None:
            lay(a, np.hypot(g[..., 0] - p[0], g[..., 1] - p[1]) - q, x, y, c)


def line(a, p, q, w, col):
    p, q = np.array(p), np.array(q)
    for t, c in ((w + 1.2, DARK), (w, col)):
        g, x, y = field(a, [p, q], t)
        if g is not None:
            u = np.clip(((g - p) @ (q - p)) / max((q - p) @ (q - p), 1e-9), 0, 1)
            lay(a, np.linalg.norm(g - p - u[..., None] * (q - p), axis=-1) - t, x, y, c)


def draw(a, seen, marks, tall):
    r = max(3.2, tall / 108)
    col = lambda j: BLUE if j.endswith("L") else ORANGE if j.endswith("R") else PEARL
    for j, b, _ in CHAIN:
        if j in seen and b in seen:
            line(a, seen[b], seen[j], r * .2, col(j))
    for p, q in zip(marks, marks[1:]):
        line(a, p, q, r * .2, PINK)
    for j in sorted(seen, key=lambda j: j[-1] in "LR"):
        disc(a, seen[j], r, col(j))
    for p in marks:
        disc(a, p, r, PINK)


def main():
    o, w = options(sys.argv, ("plain",))
    out = os.path.abspath(w[0] if w else "first pictures")
    os.makedirs(out, exist_ok=True)
    arm, roles = find_rig(o.get("rig"), load_map(o))
    sc = bpy.context.scene
    B = Body(arm, roles)
    paint(arm, B)
    keep = set(meshes_of(arm))
    if o.get("weapon") and o["weapon"] not in bpy.data.objects:
        raise SystemExit("There is no object called %s in this file. Hang the weapon from a hand first: hold_weapon.py does it." % o["weapon"])
    gun = bpy.data.objects[o["weapon"]] if o.get("weapon") else None
    if gun:
        keep |= {gun, *gun.children_recursive}
    for x in bpy.data.objects:                                         # nothing else in the picture
        if x.type not in ("ARMATURE", "EMPTY") and x not in keep:
            x.hide_render = True
    cam = bpy.data.objects.new("first pictures", bpy.data.cameras.new("first pictures"))
    cam.data.type, cam.data.clip_end = "ORTHO", 1e4
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 24, False
    sc.render.film_transparent, sc.view_settings.view_transform = True, "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode, sc.render.resolution_percentage, sc.render.use_border = "PNG", "RGBA", 100, False
    sc.world = bpy.data.worlds.new("first pictures")
    sc.world.use_nodes = True
    next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.62, .63, .66, 1)
    sun = bpy.data.objects.new("first pictures sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, .2
    sc.collection.objects.link(sun)
    H, S = int(o.get("height", 1400)), B.scale
    tall = B.height * S
    sx = -90 if o.get("side", "right") == "right" else 90
    face = math.degrees(math.atan2((np.array(arm.matrix_world.to_3x3()) @ B.fwd)[0], -(np.array(arm.matrix_world.to_3x3()) @ B.fwd)[1]))      # a body that doesn't face -Y
    VIEWS = dict(front=(0, 0), three=(sx * .5, 8), side=(sx, 5))

    def scene_now(f):
        sc.frame_set(int(f), subframe=float(f) % 1)
        J = B.now()
        hand = min((J["handL"], J["handR"]), key=lambda h: (Vector(h) - gun.matrix_world.translation).length) if gun else None
        return J, weapon_marks(gun, o, hand) if gun else []

    def light(v):
        d = -(v.to * .62 + v.up * .9 + v.right * .45)
        sun.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()

    def one(v, J, marks, file):
        light(v)
        v.shoot(file, tall * 6)
        a, seen, m = pixels(file), {k: v.see(p) for k, p in J.items()}, [v.see(p) for p in marks]
        if not o.get("plain"):
            draw(a, seen, m, tall * v.px)
        return a, seen, m
    if o.get("frames"):
        F, n = [float(x) for x in o["frames"].split(",")], int(o.get("grid", 4))
        cell, rows = [], []
        for i, f in enumerate(F):
            J, marks = scene_now(f)
            v = View(sx + face, 5, [J["hips"][0], J["hips"][1], arm.matrix_world.translation.z + (B.floor + .5 * B.height) * S], tall * 1.35, int(H * .42 * 1.5), int(H * .42))
            a, seen, m = one(v, J, marks, os.path.join(out, "cell.png"))
            cell.append(a)
            rows.append(dict(frame=f, joints={k: [round(q, 1) for q in p] for k, p in seen.items()}, weapon=m))
        cell += [np.full_like(cell[0], 1)] * (-len(cell) % n)
        save(np.concatenate([np.concatenate(cell[i:i + n], 1) for i in range(0, len(cell), n)]), os.path.join(out, "sheet of frames.png"))
        os.remove(os.path.join(out, "cell.png"))
        json.dump(dict(cells=rows), open(os.path.join(out, "sheet of frames.json"), "w"), indent=1)
        print("FRAMES", len(F), "->", os.path.join(out, "sheet of frames.png"), flush=True)
        return
    J, marks = scene_now(o.get("frame", sc.frame_current))
    P = np.array(list(J.values()) + list(marks))
    info = dict(units="the scene's own", space={k: [round(float(x), 4) for x in p] for k, p in J.items()}, weapon=[[round(float(x), 4) for x in p] for p in marks], views={})
    for name in o.get("views", "front,three,side").split(","):
        az, el = VIEWS[name][0] + face, VIEWS[name][1]
        v = View(az, el, (0, 0, 0), tall, H, H)
        x, y = P @ v.right, P @ v.up                                   # everything in the picture, the weapon's tip too
        wide, high = np.ptp(x) + .34 * tall, max(np.ptp(y) + .24 * tall, 1.16 * tall)
        mid = v.right * (x.max() + x.min()) / 2 + v.up * (y.max() + y.min()) / 2
        v = View(az, el, mid, high, int(max(H * wide / high, H * .6)) // 2 * 2, H)
        file = os.path.join(out, name + ".png")
        a, seen, m = one(v, J, marks, file)
        save(a, file)
        info["views"][name] = dict(az=round(az, 1), el=el, pixels_a_unit=round(v.px, 3), size=[v.W, v.H], joints={k: [round(q, 1) for q in p] for k, p in seen.items()}, weapon=[[round(q, 1) for q in p] for p in m])
        print("PICTURE", file, v.W, "x", v.H, flush=True)
    json.dump(info, open(os.path.join(out, "joints.json"), "w"), indent=1)
    json.dump(dict(lengths=B.lengths(), view=dict(az=round(sx + face, 1), el=5), near={}, scale=None), open(os.path.join(out, "figure.json"), "w"), indent=1)
    print("FIGURE", B.lengths(), flush=True)


main()
