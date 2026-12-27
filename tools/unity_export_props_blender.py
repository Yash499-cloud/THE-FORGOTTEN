"""THE FORGOTTEN - Unity-ready prop FBX export (Blender 4.2 headless).

The original upgraded kit FBX (LOD0/LOD1/LOD2) keep the ModularAssets library grid
placement in the object translation (4 m steps), so 49 of 50 props import off-pivot.
This script re-exports the SAME meshes with object translation cleared (origin = asset
origin: base centre for floor props, back plane for wall props, hang point for ceiling
props). No geometry, material or UV data is changed. Originals are not overwritten.

Outputs:
  exports/unity/fbx/props/<name>.fbx
  exports/unity/fbx/props_lod1/<name>_LOD1.fbx
  exports/unity/fbx/props_lod2/<name>_LOD2.fbx
  exports/unity/prop_reexport_metrics.json
"""
import bpy, os, sys, json, glob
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
OUT = os.path.join(ROOT, "exports", "unity", "fbx")
UPG = os.path.join(ROOT, "exports", "upgraded")
MAN = json.load(open(os.path.join(UPG, "metrics", "assets_manifest_upgraded.json")))


def bounds(objs):
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    for o in objs:
        if o.type != "MESH":
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        for p in pts:
            for i in range(3):
                mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
    return mn, mx


def tris(objs):
    n = 0
    for o in objs:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def process(src, dst, expect_tris):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src)
    scene = bpy.context.scene
    objs = [o for o in scene.objects if o.type == "MESH"]
    if not objs:
        return {"error": "no mesh in " + src}
    before_mn, before_mx = bounds(objs)
    before_c = [round((before_mn[i] + before_mx[i]) / 2.0, 3) for i in range(3)]
    before_t = tris(objs)
    for o in objs:
        o.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    after_mn, after_mx = bounds(objs)
    after_c = [round((after_mn[i] + after_mx[i]) / 2.0, 3) for i in range(3)]
    # local mesh origin check (mesh data is not translated)
    local_mn, local_mx = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
    for o in objs:
        for v in o.data.vertices:
            for i in range(3):
                local_mn[i] = min(local_mn[i], v.co[i]); local_mx[i] = max(local_mx[i], v.co[i])
    local_c = [round((local_mn[i] + local_mx[i]) / 2.0, 3) for i in range(3)]
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", bake_anim=False,
                             mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)
    rec = {
        "source": os.path.relpath(src, ROOT).replace("\\", "/"),
        "unity_file": os.path.relpath(dst, ROOT).replace("\\", "/"),
        "objects": len(objs), "tris": before_t, "tris_expected": expect_tris,
        "before_bounds_center": before_c, "after_bounds_center": after_c,
        "after_bounds_min": [round(v, 3) for v in after_mn], "after_bounds_max": [round(v, 3) for v in after_mx],
        "mesh_local_center": local_c,
        "grid_offset_removed_m": round(((before_c[0] ** 2 + before_c[1] ** 2) ** 0.5), 3),
    }
    return rec


def main():
    results = []
    for a in MAN:
        name = a["asset"]
        src0 = os.path.join(UPG, "assets_fbx", name + ".fbx")
        src1 = os.path.join(UPG, "assets_fbx_lod", "LOD1", name + "_LOD1.fbx")
        src2 = os.path.join(UPG, "assets_fbx_lod", "LOD2", name + "_LOD2.fbx")
        r0 = process(src0, os.path.join(OUT, "props", name + ".fbx"), a["tris_lod0"])
        r1 = process(src1, os.path.join(OUT, "props_lod1", name + "_LOD1.fbx"), a["tris_lod1"])
        r2 = process(src2, os.path.join(OUT, "props_lod2", name + "_LOD2.fbx"), a["tris_lod2"])
        rec = {"asset": name, "lod0": r0, "lod1": r1, "lod2": r2}
        results.append(rec)
        print("[props] %s offset %s -> %s tris %s/%s/%s" % (
            name, r0.get("before_bounds_center"), r0.get("after_bounds_center"),
            r0.get("tris"), r1.get("tris"), r2.get("tris")), flush=True)
    os.makedirs(os.path.dirname(os.path.join(ROOT, "exports", "unity")), exist_ok=True)
    json.dump({"meta": {"note": "Unity-ready prop FBX: object translation cleared; mesh data unchanged; "
                                "same FBX axis/unit settings. Original upgraded FBX untouched."},
               "count": len(results), "assets": results},
              open(os.path.join(ROOT, "exports", "unity", "prop_reexport_metrics.json"), "w"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("[props] DONE", len(results), flush=True)


main()
