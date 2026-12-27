"""THE FORGOTTEN - Unity corrections (Blender 4.2 headless), non-destructive.

Fixes two defects ONLY in Unity-specific copies under unity_work/corrections/.
Original source blends, exports/upgraded FBX and layout JSON are never modified.

1. C12 handrails (C12_Rail_A, C12_Rail_B)
   Cause in tools/build_world.py: the rail mesh vertices are in world coordinates
   (centre -233, y, -2.75) with object location (0,0,0); the script then set
   rotation_euler = (0, atan2(-9, 16), 0), which rotates the mesh around the
   world origin, and the rotation sign is opposite to the stair slope.
   Stair reference: steps run x -241 (z=-9) to x -225 (z=0), rise 9 m, run 16 m.
   Posts (unchanged): x=-241 top z=-7.9, x=-233 top z=-3.4, x=-225 top z=+1.1,
   at y=118.6 (A side) and y=113.4 (B side).
   Fix: rail = 18.36 m box (sqrt(16^2+9^2)), 0.07 x 0.07, material M_hazard,
   centre (-233, y, -3.4), rotation Y = +atan2(9, 16) = +29.3578 deg.
   Result: rail ends at (-241, y, -7.9) and (-225, y, +1.1) = post tops.

2. 45 no-UV objects that use U_steel_dark (window frames, accent housings).
   U_steel_dark samples T_metal_D/N, so they need UVs. Box-projection UVs are
   added with the same convention as the upgraded kit builder (coordinate * 0.5).
   The 28 emissive no-UV primitives (U_em_*) are solid colour and stay as-is.

Outputs:
  unity_work/corrections/connectors/CHn_Connectors_upgraded.fbx
  unity_work/corrections/areas/<Axx>_upgraded.fbx
  unity_work/corrections/corridors/<split room>.fbx
  unity_work/corrections/corrections_metrics.json
"""
import bpy, bmesh, json, os, sys, math, glob
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default


if arg("--root"):
    ROOT = str(arg("--root"))
UPG = os.path.join(ROOT, "exports", "upgraded")
WORK = os.path.join(ROOT, "unity_work", "corrections")
CORR_SEC = os.path.join(WORK, "corridors")


def export_objs(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        try:
            o.hide_set(False)
        except Exception:
            pass
        o.hide_viewport = False
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", bake_anim=False,
                             mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)


def tri_count(objs):
    n = 0
    for o in objs:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def wbbox(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def box_uv(ob, scale=0.5):
    me = ob.data
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv[li].uv = (u * scale, v * scale)
    me.update()


def make_box_mesh(name, sx, sy, sz, material_slots, mat_name):
    """Box centred at local origin; faces use the material slot named mat_name."""
    me = bpy.data.meshes.new(name)
    for m in material_slots:
        me.materials.append(m)
    idx = next((i for i, m in enumerate(material_slots) if m and m.name == mat_name), 0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        f.material_index = idx
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 0:
                u, v = c.y, c.z
            elif ax == 1:
                u, v = c.x, c.z
            else:
                u, v = c.x, c.y
            l[uv].uv = (u * 0.5, v * 0.5)
    bm.to_mesh(me)
    bm.free()
    return me


RAIL_DEF = {"C12_Rail_A": 118.6, "C12_Rail_B": 113.4}
STAIR_RUN = 16.0
STAIR_RISE = 9.0
RAIL_LEN = math.hypot(STAIR_RUN, STAIR_RISE)  # 18.3576
RAIL_ANGLE = math.atan2(STAIR_RISE, STAIR_RUN)  # +0.5124 rad (+29.3578 deg)
RAIL_CX = -233.0
RAIL_BASE_Z = -9.0 + (STAIR_RISE / STAIR_RUN) * (RAIL_CX - (-241.0)) + 1.10  # stair line + post height


def fix_rails(scene):
    out = {}
    post_tops = {}
    for o in scene.objects:
        if o.type == "MESH" and o.name.startswith("C12_Post_"):
            mn, mx = wbbox(o)
            post_tops[o.name] = mx[2]
    for name, y in RAIL_DEF.items():
        ob = scene.objects.get(name)
        if ob is None:
            raise RuntimeError("missing " + name)
        mn, mx = wbbox(ob)
        before = {"bounds_min": [round(v, 3) for v in mn], "bounds_max": [round(v, 3) for v in mx],
                  "location": [round(v, 3) for v in ob.location],
                  "rotation_euler": [round(v, 4) for v in ob.rotation_euler]}
        slots = list(ob.data.materials)
        newme = make_box_mesh(name + "_mesh", RAIL_LEN, 0.07, 0.07, slots, "M_hazard")
        old = ob.data
        ob.data = newme
        ob.location = (RAIL_CX, y, RAIL_BASE_Z)
        ob.rotation_euler = (0.0, RAIL_ANGLE, 0.0)
        bpy.context.view_layer.update()
        nmn, nmx = wbbox(ob)
        out[name] = {
            "before": before,
            "cause": "mesh vertices in world coordinates + object at origin rotated by -atan2(9,16) around world origin; rail slope sign also opposite to stair",
            "after": {
                "object_location": [round(v, 3) for v in ob.location],
                "rotation_euler_y_rad": round(ob.rotation_euler[1], 6),
                "rotation_y_deg": round(math.degrees(ob.rotation_euler[1]), 4),
                "size_m": [round(RAIL_LEN, 4), 0.07, 0.07],
                "bounds_min": [round(v, 3) for v in nmn], "bounds_max": [round(v, 3) for v in nmx],
            },
        }
    return {"rails": out, "post_tops": {k: round(v, 3) for k, v in sorted(post_tops.items())},
            "stair_ref": {"x_bottom": -241.0, "z_bottom": -9.0, "x_top": -225.0, "z_top": 0.0,
                          "run_m": STAIR_RUN, "rise_m": STAIR_RISE,
                          "rail_z_at_x": {"-241": round(RAIL_BASE_Z - 4.5, 3), "-233": round(RAIL_BASE_Z, 3), "-225": round(RAIL_BASE_Z + 4.5, 3)}}}


def room_prefix(id_):
    return id_


def export_connector(ch, metrics):
    src = os.path.join(UPG, "blend", "connectors", f"CH{ch}_Connectors_upgraded.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    scene = bpy.context.scene
    rec = {"chapter": ch, "uv_fixed": [], "rooms_to_export": []}
    if ch == 3:
        rec["rails"] = fix_rails(scene)
    touched_rooms = set()
    for o in list(scene.objects):
        if o.type != "MESH" or o.name.startswith("COL_"):
            continue
        if len(o.data.uv_layers) != 0:
            continue
        mats = [m.name for m in o.data.materials if m]
        if "U_steel_dark" not in mats:
            continue
        tris_before = tri_count([o])
        box_uv(o)
        rec["uv_fixed"].append({"object": o.name, "tris": tris_before, "materials": mats})
        parts = o.name.split("_")
        if parts[0] == "UPG":
            touched_rooms.add(parts[1])
    # export corrected full connector FBX
    all_vis = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    dst = os.path.join(WORK, "connectors", f"CH{ch}_Connectors_upgraded.fbx")
    export_objs(dst, all_vis)
    rec["connector_fbx"] = os.path.relpath(dst, ROOT).replace("\\", "/")
    rec["connector_objects"] = len(all_vis)
    rec["connector_tris"] = tri_count(all_vis)
    # export corrected split room FBX for touched rooms (+C12 for CH3 rails)
    if ch == 3:
        touched_rooms.add("C12")
    for rid in sorted(touched_rooms):
        objs = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")
                and (o.name.startswith(rid + "_") or o.name.startswith("UPG_" + rid + "_"))]
        if not objs:
            rec["rooms_to_export"].append({"room": rid, "error": "no objects matched prefix"})
            continue
        existing = glob.glob(os.path.join(ROOT, "exports", "unity", "fbx", "corridors", rid + "_*.fbx"))
        if existing:
            base = os.path.basename(existing[0])
        else:
            base = rid + "_Room_upgraded.fbx"
        dst2 = os.path.join(CORR_SEC, base)
        export_objs(dst2, objs)
        rec["rooms_to_export"].append({"room": rid, "file": os.path.relpath(dst2, ROOT).replace("\\", "/"),
                                       "objects": len(objs), "tris": tri_count(objs)})
    metrics["connectors"].append(rec)


def export_area(aid, metrics):
    cand = glob.glob(os.path.join(UPG, "blend", "areas", aid + "_*.blend"))
    if not cand:
        raise RuntimeError("no area blend for " + aid)
    bpy.ops.wm.open_mainfile(filepath=cand[0])
    scene = bpy.context.scene
    rec = {"area": aid, "uv_fixed": []}
    for o in list(scene.objects):
        if o.type != "MESH" or o.name.startswith("COL_"):
            continue
        if len(o.data.uv_layers) != 0:
            continue
        mats = [m.name for m in o.data.materials if m]
        if "U_steel_dark" not in mats:
            continue
        tris_before = tri_count([o])
        box_uv(o)
        rec["uv_fixed"].append({"object": o.name, "tris": tris_before, "materials": mats})
    vis = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    base = os.path.basename(glob.glob(os.path.join(UPG, "fbx", "areas", aid + "_*.fbx"))[0])
    dst = os.path.join(WORK, "areas", base)
    export_objs(dst, vis)
    rec["fbx"] = os.path.relpath(dst, ROOT).replace("\\", "/")
    rec["objects"] = len(vis)
    rec["tris"] = tri_count(vis)
    metrics["areas"].append(rec)


def main():
    metrics = {"meta": {"tool": "tools/unity_corrections_blender.py", "originals_modified": False,
                        "note": "corrected copies for Unity under unity_work/corrections/"},
               "connectors": [], "areas": []}
    for ch in (1, 2, 3, 4):
        export_connector(ch, metrics)
    for aid in ("A06", "A19", "A20", "A21", "A22", "A23"):
        export_area(aid, metrics)
    # verify: no-UV remaining in corrected files
    check = {}
    for p in sorted(glob.glob(os.path.join(WORK, "connectors", "*.fbx")) + glob.glob(os.path.join(WORK, "areas", "*.fbx")) + glob.glob(os.path.join(CORR_SEC, "*.fbx"))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=p)
        rem = []
        for o in bpy.context.scene.objects:
            if o.type == "MESH" and len(o.data.uv_layers) == 0:
                rem.append({"object": o.name, "mats": [m.name for m in o.data.materials if m]})
        check[os.path.relpath(p, ROOT).replace("\\", "/")] = {"no_uv_objects": len(rem),
                                                              "materials": sorted({m for r in rem for m in r["mats"]}),
                                                              "examples": [r["object"] for r in rem[:3]]}
        if p.endswith("C12_Descent_Stairwell_upgraded.fbx"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=p)
            for o in bpy.context.scene.objects:
                if o.type == "MESH" and o.name in RAIL_DEF:
                    mn, mx = wbbox(o)
                    check["C12_rails_reimport"] = check.get("C12_rails_reimport", {})
                    check["C12_rails_reimport"][o.name] = {"bounds_min": [round(v, 3) for v in mn], "bounds_max": [round(v, 3) for v in mx]}
    metrics["verification"] = check
    os.makedirs(WORK, exist_ok=True)
    json.dump(metrics, open(os.path.join(WORK, "corrections_metrics.json"), "w"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("[corrections] DONE areas=%d connectors=%d" % (len(metrics["areas"]), len(metrics["connectors"])), flush=True)
    for ch in metrics["connectors"]:
        print("[corrections] CH%d uv_fixed=%d rooms=%s" % (ch["chapter"], len(ch["uv_fixed"]), [r.get("room") for r in ch["rooms_to_export"]]), flush=True)
    for a in metrics["areas"]:
        print("[corrections] %s uv_fixed=%d" % (a["area"], len(a["uv_fixed"])), flush=True)


main()
