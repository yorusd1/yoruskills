"""Writes a finished character out for Roblox.

  blender -b --factory-startup -P export.py -- character.blend --out export --name hero [--budget 5000] [--join]

Into the folder come:
  hero.fbx, hero.glb        every piece as a mesh of its own, at its place, one unit = one stud, colours and pictures included
  *.png                     every picture the character wears (and the blink), to upload by hand if you like
  manifest.json             the pieces: name, body part, triangles, place, size, colour, picture
  attach_to_rig.luau        the script that hangs the pieces on a rig in Studio, with this character's table filled in
--budget   the most triangles for the whole character: body, head, hair and clothes together. Left out it is 5000 for the blocky body and 10000 for the muscular one;
         10000 is the most this script writes. A character that is within it goes out exactly as you built it. A heavier one gets lighter, only in the exported copy:
         first goes what nobody can see, then what one sees least. That mends a little too much, not a lot: it tells how much it took, and warns when it shows.
--join   one mesh a body part and material instead of one a piece: fewer parts in the game. A mesh never gets more than 20,000 triangles.
--no-body   leaves out the plain body parts (when clothes cover all of them, or the rig's own body shall show)

Roblox takes the first UV map of a mesh, so each one goes out with one map: `sheet` after painting, `face` on the head, else `flat`.
Roblox refuses a mesh of more than 20,000 triangles: then this script stops and names it.
"""
import re
import argparse
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import common
import kit
import light
import views

MOST, SHOP, MOST_ALL = 20000, 10742, 10000
LIMIT = {"blocky": 5000, "muscular": 10000}


def triangles(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def pictures(out, used):
    """Saves every picture as a PNG and lets it point there. Gives {picture: file name}."""
    names = {}
    for im in list(bpy.data.images):
        if im.type != "IMAGE" or im.size[0] == 0 or not (im in used or im.use_fake_user or "blink" in im.name):
            continue
        stem = re.sub(r"(\.(png|jpe?g|\d{3}))+$", "", os.path.basename(im.name), flags=re.I) or "picture"      # Blender calls a second copy body.png.001
        name, n = stem + ".png", 2
        while name in names.values():
            name, n = f"{stem}_{n}.png", n + 1
        path = os.path.join(os.path.abspath(out), name)
        w, h = im.size
        b = np.empty(w * h * im.channels, np.float32)
        im.pixels.foreach_get(b)
        b = np.round(b.reshape(h, w, im.channels)[::-1].clip(0, 1) * 255).astype(np.uint8)
        b = b if im.channels in (3, 4) else np.repeat(b[..., :1], 3, 2)
        common.save_png(path, b[..., :3] if im.channels == 3 or b[..., 3].min() == 255 else b)
        names[im] = name
    return names


def plain_material(name, colour, path):
    """A simple material that FBX and glTF both understand: a colour, or a picture on the base colour, fully rough."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1.0
    if path:
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path)
        t.links.new(n.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*kit.linear(colour), 1)
        m.diffuse_color = (*kit.linear(colour), 1)
    m.use_backface_culling = True
    return m


def copies(objects, out):
    """Every piece as a plain mesh in world places with one UV map and simple materials. Gives rows (name, body part, material name, colour, picture, mesh)."""
    graph = bpy.context.evaluated_depsgraph_get()
    used = {views.picture_of(s.material)[0] for o in objects for s in o.material_slots} - {None}
    files = pictures(out, used)
    made, rows, called = {}, [], {m: m.name for m in bpy.data.materials}
    for m in called:                                                            # the simple ones get the plain names
        m.name = "old_" + m.name
    for o in objects:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        W = o.matrix_world.copy()
        me.transform(W)
        if W.determinant() < 0:
            me.flip_normals()
        if not len(me.polygons):
            continue
        slots = [s.material for s in o.material_slots] or [None]
        most = np.bincount([p.material_index for p in me.polygons], minlength=len(slots)).argmax()
        mat = slots[most]
        pic, wanted = views.picture_of(mat)
        order = [wanted, "face" if views.part_of(o.name) == "Head" and "face" in called.get(mat, "") else None, "sheet", "flat"]
        uv = next((n for n in order if n and n in me.uv_layers), None) or (me.uv_layers[0].name if len(me.uv_layers) else None)
        for n in [u.name for u in me.uv_layers if u.name != uv]:
            me.uv_layers.remove(me.uv_layers[n])
        if uv:
            me.uv_layers[0].name = "UVMap"
        for a in [a.name for a in me.attributes if a.name == "strip"]:
            me.attributes.remove(me.attributes[a])
        colour = [int(round(c)) for c in views.seen_colour(mat.diffuse_color)] if mat else [178, 178, 178]
        key = (called.get(mat, "plain"), files.get(pic))
        if key not in made:
            made[key] = plain_material(key[0], colour, os.path.join(os.path.abspath(out), files[pic]) if pic in files else None)
        me.materials.clear()
        me.materials.append(made[key])
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
        rows.append({"name": o.name, "part": views.part_of(o.name), "material": key[0], "colour": colour, "picture": files.get(pic), "mesh": me})
    return rows, sorted(files.values())


def lighter(rows, budget):
    """Brings the whole character down to the budget (light.py) and says how much that took. One that is within it stays as it was built."""
    built = sum(triangles(r["mesh"]) for r in rows)
    if built <= budget:
        print(f"lighter: nothing taken away, {built} triangles as built")
        return rows
    for r in rows:
        me = r["mesh"]
        me.calc_loop_triangles()
        n, got = len(me.loop_triangles), {}
        for key, what, name, size, kind in (("V", me.vertices, "co", len(me.vertices) * 3, np.float32), ("N", me.corner_normals, "vector", len(me.loops) * 3, np.float32), ("uv", me.uv_layers[0].data if me.uv_layers else None, "uv", len(me.loops) * 2, np.float32),
                                            ("F", me.loop_triangles, "vertices", n * 3, np.int32), ("L", me.loop_triangles, "loops", n * 3, np.int32)):
            got[key] = np.zeros(size, kind)
            if what is not None:
                what.foreach_get(name, got[key])
        V, back = np.unique(np.round(got["V"].reshape(-1, 3).astype(float), 5), axis=0, return_inverse=True)      # points that lie on one another become one
        F, L = back.reshape(-1)[got["F"]].reshape(-1, 3), got["L"].reshape(-1, 3)
        ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
        r.update(V=V, F=F[ok], uv=got["uv"].reshape(-1, 2)[L[ok]].astype(float), N=got["N"].reshape(-1, 3)[L[ok]].astype(float))
    light.lighten(rows, common.rig_of([r["part"] for r in rows]), budget)
    for r in rows:
        me = bpy.data.meshes.new(r["name"] + "_light")
        me.from_pydata(r["V"].tolist(), [], r["F"].tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", r["uv"].reshape(-1).astype(np.float32))
        me.materials.append(r["mesh"].materials[0])
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.normals_split_custom_set(r["N"].reshape(-1, 3).tolist())
        r["mesh"] = me
    rows = [r for r in rows if len(r["F"])]
    kept, seen = sum(len(r["F"]) for r in rows), sum(r["seen"] for r in rows)
    print("by piece (built, seen, kept): " + "; ".join(f"{r['name']} {r['full']} {r['seen']} {len(r['F'])}" for r in rows))
    print(f"lighter: took away {built - kept} of {built} triangles ({100 * (built - kept) / built:.0f} %), {built - max(seen, kept)} of them never seen: {kept} left")
    if seen - kept > 0.12 * seen:
        worst = sorted(rows, key=lambda r: len(r["F"]) - r["seen"])[:6]
        print(f"WARNING: {100 * (seen - kept) / seen:.0f} % of what one sees is gone, and that shows: soft shapes get lumpy, small ones turn into shards. Build these with fewer triangles instead, "
              "or give a higher --budget: " + ", ".join(f"{r['name']} ({r['seen']} seen, {len(r['F'])} left)" for r in worst))
    if kept > budget:
        print(f"WARNING: {kept} is still over {budget}: {len(rows)} pieces of at least 12 triangles do not go lower. Use fewer pieces.")
    return rows


def joined(rows):
    """Pieces with the same body part and material as one mesh, never past Roblox's limit."""
    groups, out = {}, []
    for r in rows:
        groups.setdefault((r["part"], r["material"]), []).append(r)
    for (part, mat), g in groups.items():
        packs, count = [[]], 0
        for r in sorted(g, key=lambda r: ("__" in r["name"], r["name"])):
            n = triangles(r["mesh"])
            if packs[-1] and count + n > MOST:
                packs.append([])
                count = 0
            packs[-1].append(r)
            count += n
        for i, p in enumerate(packs):
            name = part if any(r["name"] == part for r in p) else f"{part}__{mat}" + (f"_{i + 1}" if len(packs) > 1 else "")
            obs = [bpy.data.objects.new("j", r["mesh"]) for r in p]
            for o in obs:
                bpy.context.scene.collection.objects.link(o)
                o.select_set(True)
            bpy.context.view_layer.objects.active = obs[0]
            if len(obs) > 1:
                bpy.ops.object.join()
            me = obs[0].data
            bpy.data.objects.remove(obs[0])
            out.append({**p[0], "name": name, "mesh": me, "pieces": [r["name"] for r in p]})
    return out


def own_backs(me):
    """The back of a thin tip can lie over the very same corners as its front. It gets corners of its own here: otherwise whoever opens the FBX throws it away as a double, and the tip has a hole from behind."""
    seen, backs = set(), []
    for p in me.polygons:
        key = tuple(sorted(p.vertices))
        if key in seen:
            backs.append(p.index)
        seen.add(key)
    if not backs:
        return
    N = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", N)
    loops = [i for b in backs for i in me.polygons[b].loop_indices]
    at = np.array([me.vertices[me.loops[i].vertex_index].co for i in loops])
    first = len(me.vertices)
    me.vertices.add(len(loops))
    for k, i in enumerate(loops):
        me.vertices[first + k].co = at[k]
        me.loops[i].vertex_index = first + k
    me.update(calc_edges=True)
    me.normals_split_custom_set(N.reshape(-1, 3).tolist())


def read_back(path, rows):
    """Opens the FBX again and compares every piece with what was meant to go out: its place, its size, its triangles."""
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.fbx_import(filepath=path) if hasattr(bpy.types, "WM_OT_fbx_import") else bpy.ops.import_scene.fbx(filepath=path)
    except (AttributeError, RuntimeError) as e:
        return f"not read back ({e})"
    bpy.context.view_layer.update()
    got = {}
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            v = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", v)
            W = np.array(o.matrix_world)
            p = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
            got[o.name.split(".")[0] if o.name not in {r["name"] for r in rows} else o.name] = (p.min(0), p.max(0), triangles(o.data))
    bad = [r["name"] for r in rows if r["name"] not in got or np.abs(np.r_[got[r["name"]][:2]] - np.r_[r["lo"], r["hi"]]).max() > 0.01]
    if bad:
        common.fail(f"{len(bad)} of {len(rows)} pieces did not come back from the FBX as they were, first {bad[:4]}")
    less = [f"{r['name']} ({got[r['name']][2]} of {r['triangles']})" for r in rows if got[r["name"]][2] != r["triangles"]]
    if less:
        return "read back: every piece in its place. WARNING: some came back with fewer triangles, look at them from both sides for holes: " + ", ".join(less[:6])
    return "read back: every piece in its place, every triangle there"


def main():
    p = argparse.ArgumentParser(prog="blender -b --factory-startup -P export.py --", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", help="the Blender file with the character")
    p.add_argument("--out", default="export", help="the folder to write into")
    p.add_argument("--name", default="character", help="the files' name")
    p.add_argument("--budget", type=int, help="the most triangles for the whole character, 10000 or less; left out: 5000 for the blocky body, 10000 for the muscular one")
    p.add_argument("--join", action="store_true", help="one mesh a body part and material")
    p.add_argument("--no-body", action="store_true", help="leave out the plain body parts")
    a = p.parse_args(common.arguments())
    kit.open_file(a.file)
    os.makedirs(a.out, exist_ok=True)
    hidden = {o.name for c in bpy.data.collections if c.hide_render for o in c.all_objects}
    objects = [o for o in kit.pieces(*(["OUTFIT"] if a.no_body else [])) if not o.hide_render and o.name not in hidden]
    if not objects:
        common.fail("nothing to export: the file has no meshes in the collections BODY and OUTFIT")
    known = {n for t in common.RIGS.values() for n, *_ in t}
    odd = [o.name for o in objects if views.part_of(o.name) not in known]
    if odd:
        common.fail("these names start with no body part of R15 or R6: " + ", ".join(odd[:8]))
    body = kit.body_kind()
    rows, files = copies(objects, a.out)
    if a.budget is None:
        a.budget = LIMIT[body]
        print(f"a {body} body: {a.budget} triangles at most (--budget changes that)")
    if not 0 < a.budget <= MOST_ALL:
        print(f"--budget {a.budget}: this script writes {MOST_ALL} at most, so {MOST_ALL} it is")
        a.budget = MOST_ALL
    rows = lighter(rows, a.budget)
    if sum(triangles(r["mesh"]) for r in rows) > MOST_ALL:
        common.fail(f"over {MOST_ALL} triangles and it goes no lower: build it with fewer pieces. Nothing was written")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mine = {r["mesh"] for r in rows}
    for me in [m for m in bpy.data.meshes if m not in mine]:                     # so that the new ones get the plain names here too
        bpy.data.meshes.remove(me)
    if a.join:
        rows = joined(rows)
    big = [f"{r['name']} ({triangles(r['mesh'])})" for r in rows if triangles(r["mesh"]) > MOST]
    if big:
        common.fail(f"Roblox refuses meshes of more than {MOST} triangles: " + ", ".join(big))
    for r in rows:
        me = r["mesh"]
        own_backs(me)
        me.name = r["name"]
        o = bpy.data.objects.new(r["name"], me)
        bpy.context.scene.collection.objects.link(o)
        o.select_set(True)
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        r.update(lo=v.min(0), hi=v.max(0), triangles=triangles(me))
    bpy.context.view_layer.objects.active = bpy.context.scene.collection.objects[0]
    fbx, glb = (os.path.join(os.path.abspath(a.out), a.name + e) for e in (".fbx", ".glb"))
    # these axes put the character into Roblox as it stands here: facing the rig's front, its left on the rig's left
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y", global_scale=1.0, apply_scale_options="FBX_SCALE_UNITS",
                             use_mesh_modifiers=False, mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):      # the exporter counts every piece aloud
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True)
    said = read_back(fbx, rows)
    total = sum(r["triangles"] for r in rows)
    lo, hi = np.min([r["lo"] for r in rows], 0), np.max([r["hi"] for r in rows], 0)
    f = lambda v: [round(float(x), 4) for x in v]
    man = {"name": a.name, "rig": common.rig_of([r["part"] for r in rows]), "unit": "stud", "axes": "x to its left, y to its back, z up; soles at z -3", "triangles": total, "size": f(hi - lo), "pictures": files,
           "pieces": [{"name": r["name"], "part": r["part"], "triangles": r["triangles"], "centre": f((r["lo"] + r["hi"]) / 2), "size": f(r["hi"] - r["lo"]), "material": r["material"], "colour": r["colour"], "picture": r["picture"],
                       **({"joined": r["pieces"]} if "pieces" in r else {})} for r in rows]}
    common.save_json(os.path.join(a.out, "manifest.json"), man)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "attach_to_rig.luau"), encoding="utf-8") as h:
        lua = h.read()
    # Roblox's axes: x to its right, y up, z to its back
    table = ", ".join(f'["{q["name"]}"] = {{{-q["centre"][0]:.4f}, {q["centre"][2]:.4f}, {q["centre"][1]:.4f}, {", ".join(map(str, q["colour"]))}, {1 if q["picture"] else 0}}}' for q in man["pieces"])
    if "local PIECES = {}" not in lua:
        common.fail("attach_to_rig.luau next to this script was changed: its line `local PIECES = {}` is gone")
    with open(os.path.join(a.out, "attach_to_rig.luau"), "w", encoding="utf-8", newline="\n") as h:
        h.write(lua.replace("local PIECES = {}", "local PIECES = {" + table + "}"))
    print(said)
    if total > SHOP:
        print(f"NOTE: {total} triangles in all. That is fine in a game of your own; an avatar for Roblox's shop may have {SHOP} at most.")
    print(f"wrote {a.name}.fbx, {a.name}.glb, manifest.json, attach_to_rig.luau{''.join(', ' + n for n in files)} in {a.out}: {len(rows)} meshes, {total} triangles, the largest {max(r['triangles'] for r in rows)}")


if __name__ == "__main__":
    common.run(main)
