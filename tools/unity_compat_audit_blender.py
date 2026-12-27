"""THE FORGOTTEN - Unity compatibility audit (Blender 4.2 headless).

Imports every upgraded FBX (areas, connectors, collision, modular assets, LOD1/LOD2),
parses FBX global settings from the binary header, then checks Unity-relevant
properties: scale/axis, bounds vs layout, pivots, UVs, normals (degenerate faces),
material slots, LOD consistency, collision coverage, unknown material names.

Run from project root:
  blender -b -P tools/unity_compat_audit_blender.py -- --out exports/unity/unity_compat_audit.json
"""
import bpy, json, os, sys, struct, math, glob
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
OUT = str(arg("--out", os.path.join(ROOT, "exports", "unity", "unity_compat_audit.json")))
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRS = {c["id"]: c for c in LAYOUT["corridors"]}
SECR = {s["id"]: s for s in LAYOUT["secret_rooms"]}
ASSET_MANIFEST = json.load(open(os.path.join(ROOT, "exports", "upgraded", "metrics", "assets_manifest_upgraded.json")))
ASSETS_BY_NAME = {a["asset"]: a for a in ASSET_MANIFEST}

KNOWN_BASE = ["M_" + n for n in ["concrete", "metal", "rust", "tile", "carpet", "rubber", "wet", "nature",
                                 "hazard", "wood", "water", "glass", "emissive"]]
KNOWN_UPG = ["U_steel", "U_steel_dark", "U_steel_blue", "U_steel_white", "U_rust", "U_rust_orange",
             "U_company_blue", "U_teal", "U_toy_red", "U_toy_blue", "U_toy_yellow", "U_toy_green",
             "U_emergency_red", "U_cold_white", "U_hosp_green", "U_dark_grey", "U_cream", "U_cardboard",
             "U_paper", "U_plastic_dark", "U_rubber", "U_wood", "U_glass", "U_glass_dirty", "U_water",
             "U_nature", "U_concrete", "U_carpet", "U_hazard", "U_screen_blue", "U_screen_green",
             "U_screen_red", "U_em_red", "U_em_blue", "U_em_cold", "U_em_green", "U_em_amber",
             "U_atlas_ui", "U_stain", "U_color_trim"]
KNOWN = set(KNOWN_BASE + KNOWN_UPG)


# ---------------------------------------------------------------- FBX binary header
def fbx_global_settings(path):
    """Read GlobalSettings P values from the FBX binary (7400) by structure, not by full node parse."""
    try:
        data = open(path, "rb").read()
        ver = struct.unpack("<I", data[23:27])[0]
        res = {"fbx_version": ver}

        def read_s(d, i):
            # d[i] == ord('S'); returns (string, next_index)
            n = struct.unpack("<I", d[i + 1:i + 5])[0]
            return d[i + 5:i + 5 + n].decode("utf-8", "replace"), i + 5 + n

        want = ["UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign",
                "UnitScaleFactor", "OriginalUnitScaleFactor"]
        for key in want:
            kb = key.encode()
            pos = 0
            while True:
                i = data.find(kb + b"S", pos)
                if i < 0:
                    break
                try:
                    j = i + len(kb)
                    typ, j = read_s(data, j)
                    sub, j = read_s(data, j)
                    if typ not in ("int", "double", "float", "bool"):
                        pos = i + 1
                        continue
                    lab, j = read_s(data, j)
                    vt = data[j:j + 1]
                    if vt == b"I":
                        res[key] = struct.unpack("<i", data[j + 1:j + 5])[0]
                    elif vt == b"D":
                        res[key] = struct.unpack("<d", data[j + 1:j + 9])[0]
                    elif vt == b"F":
                        res[key] = struct.unpack("<f", data[j + 1:j + 5])[0]
                    elif vt == b"Y":
                        res[key] = struct.unpack("<h", data[j + 1:j + 3])[0]
                    elif vt == b"C":
                        res[key] = data[j + 1]
                    break  # first well-formed record wins
                except Exception:
                    pos = i + 1
        return res
    except Exception as e:
        return {"error": str(e)}


# ---------------------------------------------------------------- Blender import audit
def audit_fbx(path, kind, meta):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    scene = bpy.context.scene
    objs = [o for o in scene.objects if o.type == "MESH"]
    rec = {"file": os.path.relpath(path, ROOT).replace("\\", "/"), "kind": kind}
    if meta:
        rec["id"] = meta
    tris = 0; verts = 0
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    non_uniform = 0; zero_area = 0; missing_mat = 0; no_uv = 0
    mats = set(); objs_out = []
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        t = len(me.loop_triangles)
        tris += t; verts += len(me.vertices)
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        for i in range(3):
            mn[i] = min(mn[i], lo[i]); mx[i] = max(mx[i], hi[i])
        s = o.scale
        if not (abs(s[0] - s[1]) < 1e-4 and abs(s[1] - s[2]) < 1e-4):
            non_uniform += 1
        za = sum(1 for p in me.polygons if p.area < 1e-10)
        if za:
            zero_area += za
            objs_out.append({"object": o.name, "zero_area_faces": za})
        slots = [m.name if m else None for m in me.materials]
        for sn in slots:
            if sn:
                mats.add(sn)
        if not slots or any(x is None for x in slots):
            missing_mat += 1
        if len(me.uv_layers) == 0 and t > 0:
            no_uv += 1
    rec.update({
        "meshes": len(objs), "tris": tris, "verts": verts,
        "bounds_min": [round(v, 3) for v in mn] if objs else None,
        "bounds_max": [round(v, 3) for v in mx] if objs else None,
        "size": [round(mx[i] - mn[i], 3) for i in range(3)] if objs else None,
        "non_uniform_scale_objects": non_uniform,
        "zero_area_faces": zero_area,
        "objects_without_material": missing_mat,
        "visual_objects_without_uv": no_uv,
        "materials": sorted(mats),
        "unknown_materials": sorted(m for m in mats if m not in KNOWN and not m.startswith("COL")),
    })
    if objs_out:
        rec["zero_area_detail"] = objs_out[:10]
    # world basis after Blender FBX import (Z up expected after importer conversion)
    gs = fbx_global_settings(path)
    rec["fbx_header"] = {k: gs.get(k) for k in ("fbx_version", "UpAxis", "UpAxisSign", "FrontAxis",
                                                "FrontAxisSign", "CoordAxis", "CoordAxisSign",
                                                "UnitScaleFactor", "OriginalUnitScaleFactor", "error") if k in gs}
    return rec


def main():
    files = []
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "upgraded", "fbx", "areas", "*.fbx"))):
        aid = os.path.basename(p)[:3]
        files.append((p, "area", aid))
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "upgraded", "fbx", "connectors", "*.fbx"))):
        files.append((p, "connector_group", os.path.basename(p)[:3]))
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "upgraded", "fbx", "collision", "*.fbx"))):
        files.append((p, "collision", os.path.basename(p)[:3]))
    unity_props = os.path.join(ROOT, "exports", "unity", "fbx", "props")
    if os.path.isdir(unity_props) and glob.glob(os.path.join(unity_props, "*.fbx")):
        p0, p1, p2 = unity_props, os.path.join(ROOT, "exports", "unity", "fbx", "props_lod1"), os.path.join(ROOT, "exports", "unity", "fbx", "props_lod2")
        props_source = "unity_reexport"
    else:
        p0, p1, p2 = (os.path.join(ROOT, "exports", "upgraded", "assets_fbx"),
                      os.path.join(ROOT, "exports", "upgraded", "assets_fbx_lod", "LOD1"),
                      os.path.join(ROOT, "exports", "upgraded", "assets_fbx_lod", "LOD2"))
        props_source = "original_upgraded"
    for p in sorted(glob.glob(os.path.join(p0, "*.fbx"))):
        files.append((p, "asset_lod0", os.path.splitext(os.path.basename(p))[0]))
    for p in sorted(glob.glob(os.path.join(p1, "*.fbx"))):
        files.append((p, "asset_lod1", os.path.basename(p).replace("_LOD1.fbx", "")))
    for p in sorted(glob.glob(os.path.join(p2, "*.fbx"))):
        files.append((p, "asset_lod2", os.path.basename(p).replace("_LOD2.fbx", "")))
    results = []
    for i, (p, kind, meta) in enumerate(files):
        try:
            r = audit_fbx(p, kind, meta)
        except Exception as e:
            r = {"file": os.path.relpath(p, ROOT), "kind": kind, "id": meta, "error": str(e)}
        results.append(r)
        if (i + 1) % 20 == 0:
            print(f"[audit] {i + 1}/{len(files)}", flush=True)

    # ---------------- cross checks
    findings = []
    by = {(r.get("kind"), r.get("id")): r for r in results if "error" not in r}

    # header axis/units summary
    axis_ok = 0; units = {}
    for r in results:
        h = r.get("fbx_header", {})
        if h.get("UpAxis") == 1 and h.get("FrontAxis") == 2 and h.get("CoordAxis") == 0:
            axis_ok += 1
        u = h.get("UnitScaleFactor")
        units[str(u)] = units.get(str(u), 0) + 1
    findings.append({"check": "FBX axis (Y-up, -Z front, X coord) on all files", "ok": axis_ok == len(results),
                     "detail": f"{axis_ok}/{len(results)}; UnitScaleFactor counts={units}"})
    # area bounds vs layout rect
    area_bad = []
    for aid, a in AREAS.items():
        r = by.get(("area", aid))
        if not r:
            area_bad.append([aid, "missing audit"]); continue
        if r["meshes"] == 0:
            area_bad.append([aid, "no meshes"]); continue
        mn, mx = r["bounds_min"], r["bounds_max"]
        x0, y0, x1, y1 = a["x0"], a["y0"], a["x1"], a["y1"]
        tol = 5.0 if (a.get("open_sky") or a.get("style") == "forest") else 2.0
        if not (mn[0] >= x0 - tol and mx[0] <= x1 + tol and mn[1] >= y0 - tol and mx[1] <= y1 + tol):
            area_bad.append([aid, "xy bounds vs layout", mn, mx, [x0, y0, x1, y1], "tol", tol])
        if abs(mn[2] - a["floor_z"]) > 1.5:
            area_bad.append([aid, "floor z", mn[2], a["floor_z"]])
        if mx[2] > a["floor_z"] + a["height"] + 1.5:
            area_bad.append([aid, "height", mx[2], a["floor_z"] + a["height"]])
    findings.append({"check": "24 area FBX bounds match authoritative layout rect/floor/height (<=2m tol; 5m for open-sky/forest foliage)",
                     "ok": len(area_bad) == 0, "detail": area_bad[:8]})
    # collision coverage
    col_bad = []
    cols = {r["id"]: r for r in results if r.get("kind") == "collision" and "error" not in r}
    for aid, a in AREAS.items():
        r = cols.get("COL_" + aid) or cols.get(aid)
        if not r:
            # collision id extraction: basename[:3] = "COL"
            continue
    # re-map collision by filename
    cols = {}
    for r in results:
        if r.get("kind") == "collision":
            fn = os.path.basename(r["file"])
            key = fn.replace("COL_", "").replace("_upgrade.fbx", "")
            cols[key] = r
    for aid, a in AREAS.items():
        r = cols.get(aid)
        if not r:
            col_bad.append([aid, "missing collision"]); continue
        if r["meshes"] == 0:
            col_bad.append([aid, "empty collision"]); continue
        mn, mx = r["bounds_min"], r["bounds_max"]
        if not (mn[0] >= a["x0"] - 2.0 and mx[0] <= a["x1"] + 2.0 and mn[1] >= a["y0"] - 2.0 and mx[1] <= a["y1"] + 2.0
                and mn[2] >= a["floor_z"] - 2.0 and mx[2] <= a["floor_z"] + a["height"] + 2.0):
            col_bad.append([aid, "collision outside area bounds", mn, mx])
    for ch in (1, 2, 3, 4):
        if ("CH%d" % ch) not in cols:
            col_bad.append(["CH%d" % ch, "missing connector collision"])
    findings.append({"check": "28 collision FBX present; collision bounds inside area bounds (collision covers walkable slabs/walls/props, not the full rect)",
                     "ok": len(col_bad) == 0 and len(cols) == 28, "detail": col_bad[:8] + [{"count": len(cols)}]})
    # asset LOD checks
    lod_bad = []; size_bad = []; lod_minor = []; pivot_off = []
    for a in ASSET_MANIFEST:
        name = a["asset"]
        l0 = by.get(("asset_lod0", name)); l1 = by.get(("asset_lod1", name)); l2 = by.get(("asset_lod2", name))
        if not (l0 and l1 and l2):
            lod_bad.append([name, "missing LOD"]); continue
        for tag, x in (("LOD1", l1), ("LOD2", l2)):
            if l0["bounds_min"] and x["bounds_min"]:
                d = max(abs(l0["bounds_min"][i] - x["bounds_min"][i]) for i in range(3))
                d = max(d, max(abs(l0["bounds_max"][i] - x["bounds_max"][i]) for i in range(3)))
                if d > 0.20:
                    lod_bad.append([name, tag, "bounds differ", round(d, 3)])
                elif d > 0.05:
                    lod_minor.append([name, tag, round(d, 3)])
            if x["tris"] > l0["tris"]:
                lod_bad.append([name, tag, "more tris than LOD0"])
        # pivot: origin relative to base centre
        mn, mx = l0["bounds_min"], l0["bounds_max"]
        cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
        pivot_off.append([name, round(cx, 3), round(cy, 3), round(mn[2], 3)])
        if abs(cx) > 0.6 or abs(cy) > 0.6:
            size_bad.append([name, "origin far from asset origin", round(cx, 3), round(cy, 3)])
        # size vs manifest
        sz = a.get("size_m")
        if sz:
            got = [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]]
            if max(abs(sorted(got)[i] - sorted(sz)[i]) for i in range(3)) > 0.08:
                size_bad.append([name, "size mismatch", [round(v, 3) for v in got], sz])
    findings.append({"check": "50 asset kits have LOD0/LOD1/LOD2 with matching bounds (<=0.20m) and reduced tris",
                     "ok": len(lod_bad) == 0, "detail": {"fail": lod_bad[:8], "minor_0.05_0.20m": lod_minor[:12]}})
    findings.append({"check": "Unity prop FBX pivots have no library grid offset (centre within 0.6m of origin) and size matches manifest",
                     "ok": len(size_bad) == 0,
                     "detail": {"props_source": props_source, "fail": size_bad[:8],
                                "largest_xy_centres": sorted(pivot_off, key=lambda r: -(abs(r[1]) + abs(r[2])))[:5]}})
    # global defects
    tot_uv = sum(r.get("visual_objects_without_uv", 0) for r in results if r.get("kind") != "collision")
    tot_zero = sum(r.get("zero_area_faces", 0) for r in results)
    tot_nonuniform = sum(r.get("non_uniform_scale_objects", 0) for r in results)
    tot_missing = sum(r.get("objects_without_material", 0) for r in results if r.get("kind") != "collision")
    unknown = {}
    for r in results:
        for m in r.get("unknown_materials", []):
            unknown[m] = unknown.get(m, 0) + 1
    findings.append({"check": "no non-uniform / unapplied scale on imported objects", "ok": tot_nonuniform == 0,
                     "detail": {"objects": tot_nonuniform}})
    findings.append({"check": "no degenerate (zero-area) faces", "ok": tot_zero == 0, "detail": {"faces": tot_zero}})
    findings.append({"check": "all visual objects have material slots", "ok": tot_missing == 0, "detail": {"objects": tot_missing}})
    findings.append({"check": "all visual objects have UV channel", "ok": tot_uv == 0,
                     "detail": {"objects_without_uv": tot_uv,
                                "note": "known: small solid-colour upgraded primitives have no UV; emit as solid colour / unlit-friendly in Unity"}})
    findings.append({"check": "material names known to the Unity URP material map", "ok": len(unknown) == 0,
                     "detail": unknown})

    summary = {
        "generated": "2026-12-22", "tool": "Blender 4.2.3 LTS headless + FBX binary header parser",
        "fbx_count": len(results), "error_count": sum(1 for r in results if "error" in r),
        "errors": [r for r in results if "error" in r][:10],
        "checks": findings, "all_checks_ok": all(f["ok"] for f in findings),
        "not_checked": [
            "flipped/inward normals cannot be trusted from an automatic check; check one sample per area in Unity",
            "lightmap UV (UV2): not authored in Blender; enable 'Generate Lightmap UVs' in Unity ModelImporter",
            "collision feel and actual in-engine import require Unity Editor (see docs/13_UNITY_EDITOR_TEST_REPORT.md)",
        ],
        "files": results,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(summary, open(OUT, "w"), indent=1)
    print("[audit] WROTE", OUT, "fbx=", len(results), "all_ok=", summary["all_checks_ok"], flush=True)
    for f in findings:
        print("[audit]", "PASS" if f["ok"] else "FAIL", "-", f["check"], "-", str(f["detail"])[:200], flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)


main()
