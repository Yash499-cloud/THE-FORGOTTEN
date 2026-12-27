"""Build the Godot asset import manifest for the vertical slice (A07)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "godot", "THE_FORGOTTEN")
OUT = os.path.join(G, "Documentation", "asset_import_manifest.json")


def main():
    rep = json.load(open(os.path.join(G, "Documentation", "A07_Showroom_report.json")))
    col = json.load(open(os.path.join(G, "Documentation", "COL_A07_report.json")))
    mmap = json.load(open(os.path.join(G, "Settings", "material_map_godot.json")))["materials"]
    used = rep["materials"]
    missing_mats = [m for m in used if m not in mmap]
    tex_present = []
    tex_missing = []
    for m in used:
        d = mmap.get(m, {})
        for k in ("albedo", "normal", "roughness_map"):
            t = d.get(k)
            if not t:
                continue
            exists = os.path.exists(os.path.join(G, "Assets", "Textures", t))
            (tex_present if exists else tex_missing).append(t)
    assets = []
    for area, src, dst in [
        ("A07", "exports/upgraded/fbx/areas/A07_Showroom_upgraded.fbx", "Assets/Architecture/A07_Showroom.glb"),
        ("A07_collision", "exports/upgraded/fbx/collision/COL_A07_upgrade.fbx", "Assets/Architecture/COL_A07.glb"),
    ]:
        assets.append({
            "area": area, "source_fbx": src, "godot_glb": dst,
            "source_exists": os.path.exists(os.path.join(ROOT, src)),
            "godot_exists": os.path.exists(os.path.join(G, dst)),
        })
    man = {
        "project": "THE FORGOTTEN",
        "engine": "Godot 4.8.stable",
        "slice": "A07 Toy Showroom",
        "pipeline": "Blender 4.2.3 FBX -> GLB (tools/godot_export_blender.py) -> Godot 4.8",
        "assets": assets,
        "a07": {
            "mesh_objects": rep["mesh_objects"], "triangles": rep["triangles"],
            "material_count": rep["material_count"], "glb_bytes": rep["glb_bytes"],
            "bounds_min_blender": rep["bounds_min"], "bounds_max_blender": rep["bounds_max"],
        },
        "collision": {"triangles": col["triangles"], "glb_bytes": col["glb_bytes"]},
        "materials_used": used,
        "materials_mapped": len(used) - len(missing_mats),
        "missing_materials": missing_mats,
        "textures_referenced_present": sorted(set(tex_present)),
        "textures_missing": sorted(set(tex_missing)),
        "missing_references": [
            {"object": n, "issue": "no UV layer (emissive fixture, untextured material U_em_amber)"}
            for n in rep["objects_without_uv"]
        ],
        "pending": {
            "areas_not_imported_yet": 23,
            "connectors_not_imported_yet": 24,
            "secret_rooms_not_imported_yet": 6,
            "prop_kit_glb_converted_on_t4": True,
            "note": "Only A07 + kit FBX were staged on the T4 runtime for the slice. Stage 9 migrates the full world.",
        },
    }
    json.dump(man, open(OUT, "w"), indent=1)
    print("wrote", OUT)
    print("missing_materials:", missing_mats)
    print("textures_missing:", sorted(set(tex_missing)))
    print("missing_refs:", man["missing_references"])


if __name__ == "__main__":
    main()
