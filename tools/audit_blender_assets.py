import bpy, json, sys, os, math

def audit_blend(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    res = {"file": path, "objects": len(bpy.data.objects),
           "meshes": [], "lights": 0, "empties": 0, "armatures": 0,
           "collections": [c.name for c in bpy.data.collections],
           "materials": sorted({m.name for m in bpy.data.materials})}
    tris_total = 0
    verts_total = 0
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            res["lights"] += 1
        elif o.type == "EMPTY":
            res["empties"] += 1
        elif o.type == "ARMATURE":
            res["armatures"] += 1
        elif o.type == "MESH":
            m = o.data
            n_verts = len(m.vertices)
            n_faces = len(m.polygons)
            n_tris = sum(len(p.vertices)-2 for p in m.polygons) if m.polygons else 0
            tris_total += n_tris
            verts_total += n_verts
            # scale
            sx, sy, sz = o.scale
            non_uniform = not (abs(sx-sy) < 1e-4 and abs(sy-sz) < 1e-4)
            # origin vs bbox
            origin_offset = None
            if n_verts:
                xs = [v.co.x for v in m.vertices]; ys=[v.co.y for v in m.vertices]; zs=[v.co.z for v in m.vertices]
                cx = (min(xs)+max(xs))/2; cy=(min(ys)+max(ys))/2; cz=(min(zs)+max(zs))/2
                origin_offset = round(math.sqrt(cx*cx+cy*cy+cz*cz), 4)
            # UVs
            uv_layers = [u.name for u in m.uv_layers]
            has_lightmap_uv = any("light" in u.lower() or "lm" == u.lower() or u.lower().startswith("uv2") for u in uv_layers)
            # normals: check zero-area faces
            zero_area = sum(1 for p in m.polygons if p.area < 1e-9)
            # material slots
            mat_slots = [ (s.material.name if s.material else None) for s in o.material_slots]
            missing_mat = any(m is None for m in mat_slots) if mat_slots else (len(m.materials)==0 and n_faces>0)
            res["meshes"].append({
                "name": o.name,
                "verts": n_verts, "faces": n_faces, "tris": n_tris,
                "scale": [round(sx,4),round(sy,4),round(sz,4)],
                "non_uniform_scale": non_uniform,
                "origin_offset_from_bbox_center": origin_offset,
                "location": [round(o.location.x,3),round(o.location.y,3),round(o.location.z,3)],
                "uv_layers": uv_layers,
                "uv_count": len(uv_layers),
                "has_lightmap_uv": has_lightmap_uv,
                "zero_area_faces": zero_area,
                "material_slots": mat_slots,
                "missing_material": bool(missing_mat),
                "collection": (o.users_collection[0].name if o.users_collection else None),
            })
    res["tris_total"] = tris_total
    res["verts_total"] = verts_total
    # duplicate mesh data check: count meshes sharing same data
    data_names = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            data_names.setdefault(o.data.name, []).append(o.name)
    res["shared_mesh_data"] = {k: v for k, v in data_names.items() if len(v) > 1}
    return res

def main():
    list_file = sys.argv[-2] if len(sys.argv) >= 3 else None
    out_file = sys.argv[-1]
    if list_file and os.path.isfile(list_file):
        with open(list_file) as f:
            paths = [l.strip() for l in f if l.strip()]
    else:
        # treat last arg as dir? fallback: paths from argv
        paths = sys.argv[1:-1]
    results = []
    for p in paths:
        try:
            results.append(audit_blend(p))
            print("AUDITED", p, file=sys.stderr)
        except Exception as e:
            results.append({"file": p, "error": str(e)})
            print("ERROR", p, e, file=sys.stderr)
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print("WROTE", out_file, len(results), file=sys.stderr)

if __name__ == "__main__":
    main()
