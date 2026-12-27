"""THE FORGOTTEN - final Blender audit of the Unity project asset copies.

Imports every FBX that the Unity project actually contains (Environment/*,
Props, Props/LODs) and reports geometry counts, material slots, no-UV objects
(with material and size), unknown materials and zero-area triangles.
Also re-checks the C12 handrails against the C12 posts/steps in the Unity copy.

Run on a machine with Blender:
  blender -b -P tools/unity_final_audit_blender.py -- --root /content/the_forgotten \
      --out exports/unity/unity_final_asset_audit.json
"""
import bpy, json, os, sys, glob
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
OUT = str(arg("--out", os.path.join(ROOT, "exports", "unity", "unity_final_asset_audit.json")))
ASSETS = os.path.join(ROOT, "unity", "THE_FORGOTTEN", "Assets", "THE_FORGOTTEN")

EMISSIVE = {"U_em_red", "U_em_blue", "U_em_cold", "U_em_green", "U_em_amber"}
EMISSIVE_HINT = ("AccentFixture", "AccentGlow", "WindowGlow", "AccentHousing")  # names checked; material decides


def audit_fbx(path, rel):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    rec = {"file": rel, "objects": 0, "tris": 0, "materials": set(), "no_uv": [], "zero_area": 0, "bounds_min": None, "bounds_max": None}
    for o in bpy.context.scene.objects:
        if o.type != "MESH":
            continue
        me = o.data
        me.calc_loop_triangles()
        rec["objects"] += 1
        tris = len(me.loop_triangles)
        rec["tris"] += tris
        mats = [m.name for m in me.materials if m]
        rec["materials"].update(mats)
        for p in me.polygons:
            if p.area < 1e-9:
                rec["zero_area"] += 1
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        if rec["bounds_min"] is None:
            rec["bounds_min"], rec["bounds_max"] = mn, mx
        else:
            rec["bounds_min"] = [min(a, b) for a, b in zip(rec["bounds_min"], mn)]
            rec["bounds_max"] = [max(a, b) for a, b in zip(rec["bounds_max"], mx)]
        if len(me.uv_layers) == 0:
            dims = sorted((mx[i] - mn[i] for i in range(3)), reverse=True)
            rec["no_uv"].append({"object": o.name, "tris": tris, "materials": mats,
                                 "max_dim_m": round(dims[0], 3),
                                 "bounds_min": [round(v, 3) for v in mn], "bounds_max": [round(v, 3) for v in mx]})
    rec["materials"] = sorted(rec["materials"])
    rec["bounds_min"] = [round(v, 3) for v in rec["bounds_min"]] if rec["bounds_min"] else None
    rec["bounds_max"] = [round(v, 3) for v in rec["bounds_max"]] if rec["bounds_max"] else None
    return rec


def main():
    # known material names (mirror of tools/unity_prepare.py + tools/assets_lib.py)
    prep = open(os.path.join(ROOT, "tools", "unity_prepare.py")).read()
    mats = set()
    for line in prep.splitlines():
        s = line.strip()
        if s.startswith('"M_') or s.startswith('"U_') or s.startswith('"T_'):
            pass
    matmap = json.load(open(os.path.join(ROOT, "exports", "unity", "urp_material_map.json")))
    known = {m["name"] for m in matmap["materials"]}

    groups = [
        ("architecture", os.path.join(ASSETS, "Environment", "Architecture")),
        ("corridors", os.path.join(ASSETS, "Environment", "Corridors")),
        ("secrets", os.path.join(ASSETS, "Environment", "SecretRooms")),
        ("collision", os.path.join(ASSETS, "Environment", "Collision")),
        ("props", os.path.join(ASSETS, "Props")),
        ("props_lod", os.path.join(ASSETS, "Props", "LODs")),
    ]
    report = {"tool": "tools/unity_final_audit_blender.py", "unity_run": False,
              "note": "Blender audit of the FBX copies inside unity/THE_FORGOTTEN. Not a Unity Editor import.",
              "groups": {}, "files": [], "no_uv_total": 0, "accepted_exceptions": [], "non_exempt_no_uv": [],
              "unknown_materials": [], "zero_area_polys": 0, "c12": {}}
    for gname, gdir in groups:
        files = sorted(glob.glob(os.path.join(gdir, "**", "*.fbx"), recursive=True))
        gobj = {"files": len(files), "objects": 0, "tris": 0}
        for p in files:
            rel = os.path.relpath(p, ROOT).replace("\\", "/")
            rec = audit_fbx(p, rel)
            report["files"].append(rec)
            gobj["objects"] += rec["objects"]
            gobj["tris"] += rec["tris"]
            report["zero_area_polys"] += rec["zero_area"]
            report["no_uv_total"] += len(rec["no_uv"])
            for u in rec["no_uv"]:
                entry = dict(u); entry["file"] = rel
                if set(u["materials"]) <= EMISSIVE:
                    report["accepted_exceptions"].append(entry)
                else:
                    report["non_exempt_no_uv"].append(entry)
            for m in rec["materials"]:
                if m not in known:
                    report["unknown_materials"].append({"file": rel, "material": m})
            if gname == "corridors" and "C12_Descent_Stairwell" in os.path.basename(p):
                rails, posts, steps = {}, {}, []
                for o in bpy.context.scene.objects:
                    if o.type != "MESH":
                        continue
                    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
                    mn = [min(q[i] for q in pts) for i in range(3)]
                    mx = [max(q[i] for q in pts) for i in range(3)]
                    if o.name in ("C12_Rail_A", "C12_Rail_B"):
                        rails[o.name] = {"min": [round(v, 3) for v in mn], "max": [round(v, 3) for v in mx]}
                    elif o.name.startswith("C12_Post_"):
                        posts[o.name] = {"x": round((mn[0] + mx[0]) / 2, 3), "y": round((mn[1] + mx[1]) / 2, 3),
                                         "top_z": round(mx[2], 3)}
                    elif o.name.startswith("C12_Step"):
                        steps.append((round((mn[0] + mx[0]) / 2, 3), round((mn[2] + mx[2]) / 2, 3)))
                # rail z at post x positions (linear from bounds)
                align = []
                for rn, r in rails.items():
                    x0, x1 = r["min"][0], r["max"][0]
                    z0, z1 = r["min"][2], r["max"][2]
                    for pn, pv in posts.items():
                        if abs(pv["y"] - ((r["min"][1] + r["max"][1]) / 2)) > 0.2:
                            continue
                        zr = z0 + (z1 - z0) * (pv["x"] - x0) / (x1 - x0)
                        align.append({"rail": rn, "post": pn, "post_top_z": pv["top_z"],
                                      "rail_axis_z_at_post_x": round(zr, 3), "delta_m": round(zr - pv["top_z"], 3)})
                report["c12"] = {"rails": rails, "post_tops": posts, "steps_count": len(steps),
                                 "step_x_range": [min(s[0] for s in steps), max(s[0] for s in steps)] if steps else None,
                                 "step_z_range": [min(s[1] for s in steps), max(s[1] for s in steps)] if steps else None,
                                 "rail_vs_post_tops": align}
        report["groups"][gname] = gobj
    report["accepted_exceptions_count"] = len(report["accepted_exceptions"])
    report["accepted_exception_materials"] = sorted({m for e in report["accepted_exceptions"] for m in e["materials"]})
    report["result"] = "PASS" if (not report["non_exempt_no_uv"] and not report["unknown_materials"]) else "FAIL"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(report, open(OUT, "w"), indent=1)
    print("[final-audit] groups:", report["groups"], flush=True)
    print("[final-audit] no_uv_total=%d accepted=%d non_exempt=%d unknown_mats=%d zero_area=%d => %s" % (
        report["no_uv_total"], len(report["accepted_exceptions"]), len(report["non_exempt_no_uv"]),
        len(report["unknown_materials"]), report["zero_area_polys"], report["result"]), flush=True)
    print("[final-audit] C12:", json.dumps(report["c12"]), flush=True)


main()
