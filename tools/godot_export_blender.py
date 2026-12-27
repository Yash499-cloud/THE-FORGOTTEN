"""THE FORGOTTEN - Blender -> Godot 4.8 GLB export (repeatable, non-destructive).

Reads FBX files (never saves or modifies the source .blend files) and writes GLB
plus a JSON import report. Run headless:

  blender -b -P tools/godot_export_blender.py -- --batch jobs.json
  blender -b -P tools/godot_export_blender.py -- --src in.fbx --out out.glb [--report r.json]

jobs.json: [{"src": "...fbx", "out": "...glb", "report": "...json"}, ...]
"""
import json
import os
import re
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    out = {"batch": None, "src": None, "out": None, "report": None}
    i = 0
    while i < len(argv):
        k = argv[i].lstrip("-")
        if k in out and i + 1 < len(argv):
            out[k] = argv[i + 1]
            i += 2
        else:
            i += 1
    return out


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def clean_material_name(name):
    return re.sub(r"\.\d{3}$", "", name)


def inspect_and_export(job):
    src, dst, rep = job["src"], job["out"], job.get("report")
    reset_scene()
    bpy.ops.import_scene.fbx(filepath=src, use_custom_normals=True, use_anim=False)
    os.makedirs(os.path.dirname(dst), exist_ok=True)

    report = {
        "source": src,
        "output": dst,
        "objects": 0,
        "mesh_objects": 0,
        "triangles": 0,
        "vertices": 0,
        "materials": [],
        "objects_without_uv": [],
        "objects_without_material": [],
        "empty_transforms": True,
        "bounds_min": [1e9, 1e9, 1e9],
        "bounds_max": [-1e9, -1e9, -1e9],
        "nodes": [],
    }
    mats = []
    bmin = Vector((1e9, 1e9, 1e9))
    bmax = Vector((-1e9, -1e9, -1e9))
    bpy.context.view_layer.update()
    for ob in bpy.context.scene.objects:
        report["objects"] += 1
        if ob.type != "MESH":
            continue
        report["mesh_objects"] += 1
        me = ob.data
        me.calc_loop_triangles()
        report["triangles"] += len(me.loop_triangles)
        report["vertices"] += len(me.vertices)
        if not me.uv_layers:
            report["objects_without_uv"].append(ob.name)
        if not me.materials:
            report["objects_without_material"].append(ob.name)
        for m in me.materials:
            if m is None:
                continue
            nm = clean_material_name(m.name)
            m.name = nm
            if nm not in mats:
                mats.append(nm)
        if tuple(round(v, 5) for v in ob.location) != (0.0, 0.0, 0.0):
            report["empty_transforms"] = False
        for corner in ob.bound_box:
            w = ob.matrix_world @ Vector(corner)
            bmin = Vector((min(bmin.x, w.x), min(bmin.y, w.y), min(bmin.z, w.z)))
            bmax = Vector((max(bmax.x, w.x), max(bmax.y, w.y), max(bmax.z, w.z)))
        report["nodes"].append({
            "name": ob.name,
            "tris": len(me.loop_triangles),
            "materials": [clean_material_name(m.name) for m in me.materials if m],
        })
    report["materials"] = mats
    report["material_count"] = len(mats)
    report["bounds_min"] = [round(v, 4) for v in bmin]
    report["bounds_max"] = [round(v, 4) for v in bmax]
    report["size"] = [round(bmax[i] - bmin[i], 4) for i in range(3)]

    kwargs = dict(
        filepath=dst,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=False,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        kwargs.pop("export_tangents", None)
        kwargs.pop("export_animations", None)
        bpy.ops.export_scene.gltf(**kwargs)
    report["glb_bytes"] = os.path.getsize(dst)
    if rep:
        os.makedirs(os.path.dirname(rep), exist_ok=True)
        with open(rep, "w") as fh:
            json.dump(report, fh, indent=1)
    print("[GODOT_EXPORT]", json.dumps({k: report[k] for k in (
        "source", "output", "objects", "mesh_objects", "triangles", "material_count",
        "bounds_min", "bounds_max", "glb_bytes")}))
    return report


def main():
    a = parse_args()
    if a["batch"]:
        with open(a["batch"]) as fh:
            jobs = json.load(fh)
    else:
        jobs = [{"src": a["src"], "out": a["out"], "report": a["report"]}]
    for job in jobs:
        inspect_and_export(job)


if __name__ == "__main__":
    main()
