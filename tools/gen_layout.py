"""Validate world_data and produce layout/world_layout.json (+ layout report)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world_data import AREAS, CORRIDORS, SECRET_ROOMS, PORTALS

TOL = 0.01
STAIR_TOPS = {"C12": 0.0}  # stairwells have two usable floor levels

def rect(obj):
    if isinstance(obj, dict):
        return obj["x0"], obj["y0"], obj["x1"], obj["y1"]
    return obj[0], obj[1], obj[2], obj[3]

def overlap(a, b):
    ax0, ay0, ax1, ay1 = a; bx0, by0, bx1, by1 = b
    return min(ax1, bx1) - max(ax0, bx0) > TOL and min(ay1, by1) - max(ay0, by0) > TOL

# ---------------------------------------------------------------- geometry helpers
def area_index():
    idx = {}
    for a in AREAS:
        idx[a[0]] = {"kind": "area", "rect": a[4:8], "z": a[8], "h": a[9], "name": a[1]}
    for c in CORRIDORS:
        z0, z1 = c[6], c[7]
        idx[c[0]] = {"kind": c[8], "rect": c[2:6], "z": z0, "h": z1 - z0, "name": c[1]}
    for s in SECRET_ROOMS:
        idx[s[0]] = {"kind": "secret", "rect": s[3:7], "z": s[7], "h": s[8], "name": s[1]}
    return idx

def check_portal(p, idx):
    pid, kind, a, b, axis, plane, center, z, w, h = p
    issues = []
    for eid in (a, b):
        if eid not in idx:
            issues.append(f"{pid}: unknown endpoint {eid}"); continue
        e = idx[eid]
        x0, y0, x1, y1 = e["rect"]
        if kind == "elevator":
            continue
        ok_plane = abs(plane - x0) < TOL or abs(plane - x1) < TOL if axis == "x" else abs(plane - y0) < TOL or abs(plane - y1) < TOL
        if not ok_plane:
            issues.append(f"{pid}: plane {plane} not on boundary of {eid} ({axis} edge) [{x0},{y0},{x1},{y1}]")
        lo, hi = (y0, y1) if axis == "x" else (x0, x1)
        if center - w / 2 < lo - TOL or center + w / 2 > hi + TOL:
            issues.append(f"{pid}: opening [{center-w/2:.1f},{center+w/2:.1f}] outside {eid} span [{lo},{hi}]")
        if abs(z - e["z"]) > TOL and not (eid in STAIR_TOPS and abs(z - STAIR_TOPS[eid]) < TOL):
            issues.append(f"{pid}: portal z {z} != floor z {e['z']} of {eid}")
        if h > e["h"] + TOL:
            issues.append(f"{pid}: door height {h} > height {e['h']} of {eid}")
    return issues

def portal_world(p):
    pid, kind, a, b, axis, plane, center, z, w, h = p
    if axis == "x":
        return {"id": pid, "kind": kind, "from": a, "to": b, "axis": "x", "plane_m": plane,
                "center_m": center, "gap_m": [plane, center], "z_m": z, "width_m": w, "height_m": h,
                "ue_cm": {"gap": [round(plane*100), round(center*100), round(z*100)], "size": [round(w*100), round(h*100)]}}
    if axis == "y":
        return {"id": pid, "kind": kind, "from": a, "to": b, "axis": "y", "plane_m": plane,
                "center_m": center, "gap_m": [center, plane], "z_m": z, "width_m": w, "height_m": h,
                "ue_cm": {"gap": [round(center*100), round(plane*100), round(z*100)], "size": [round(w*100), round(h*100)]}}
    return {"id": pid, "kind": kind, "from": a, "to": b, "axis": "z", "plane_m": plane,
            "center_m": center, "gap_m": [center, z], "z_m": z, "width_m": w, "height_m": h,
            "ue_cm": {"gap": [round(center*100), round(plane*100), round(z*100)], "size": [round(w*100), round(h*100)]}}

def validate():
    idx = area_index()
    issues, warnings = [], []
    # 1. plan overlaps (vertical shaft + lower passage sit under A17 on purpose)
    zof = {a[0]: (a[8], a[8] + a[9]) for a in AREAS}
    for c in CORRIDORS: zof[c[0]] = (c[6], c[7])
    for s in SECRET_ROOMS: zof[s[0]] = (s[7], s[7] + s[8])
    EXEMPT = {("ELEV", "A17"), ("PELEV", "A17")}
    items = [(a[0], a[4:8]) for a in AREAS] + [(c[0], c[2:6]) for c in CORRIDORS] \
          + [(s[0], s[3:7]) for s in SECRET_ROOMS]
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            ia, ib = items[i][0], items[j][0]
            if (ia, ib) in EXEMPT or (ib, ia) in EXEMPT:
                continue
            za, zb = zof[ia], zof[ib]
            z_overlap = min(za[1], zb[1]) - max(za[0], zb[0]) > TOL
            if overlap(items[i][1], items[j][1]) and z_overlap:
                issues.append(f"3D overlap: {ia} and {ib}")
    # 2. portals
    for p in PORTALS:
        issues += check_portal(p, idx)
    # 3. graph connectivity
    adj = {}
    for p in PORTALS:
        adj.setdefault(p[2], set()).add(p[3]); adj.setdefault(p[3], set()).add(p[2])
    all_nodes = [a[0] for a in AREAS] + [c[0] for c in CORRIDORS] + [s[0] for s in SECRET_ROOMS]
    seen, stack = set(), ["A01"]
    while stack:
        n = stack.pop()
        if n in seen: continue
        seen.add(n); stack += [m for m in adj.get(n, ()) if m not in seen]
    for n in all_nodes:
        if n not in seen: issues.append(f"disconnected node: {n}")
    for n in all_nodes:
        if n not in adj: issues.append(f"node has no portal: {n}")
    return issues, warnings, sorted(seen)

if __name__ == "__main__":
    issues, warnings, reached = validate()
    # recipes live in area_recipes.py (keeps this file small)
    from area_recipes import build_areas
    areas_out = build_areas()
    layout = {
        "meta": {
            "project": "THE FORGOTTEN", "map": "Complete 24-area world",
            "units_layout": "metres (Blender 1 unit = 1 m)", "units_unreal": "centimetres (m * 100)",
            "axis": "X east, Y north, Z up", "grid_m": 2.0,
            "source_note": "No prior layout file existed in the workspace. This layout is the approved source of truth.",
            "engine_target": "Unreal Engine 5.9, Android", "layout_version": "1.0",
        },
        "areas": areas_out,
        "corridors": [{"id": c[0], "name": c[1], "kind": c[8], "rect_m": list(c[2:6]),
                       "x0": c[2], "y0": c[3], "x1": c[4], "y1": c[5], "z_floor": c[6], "z_ceil": c[7],
                       "height": round(c[7] - c[6], 2)} for c in CORRIDORS],
        "secret_rooms": [{"id": s[0], "name": s[1], "parent_area": s[2], "rect_m": list(s[3:7]),
                          "x0": s[3], "y0": s[4], "x1": s[5], "y1": s[6], "z_floor": s[7], "height": s[8]} for s in SECRET_ROOMS],
        "portals": [portal_world(p) for p in PORTALS],
        "validation": {"issues": issues, "warnings": warnings, "reached_nodes": len(reached),
                       "total_nodes": len(AREAS) + len(CORRIDORS) + len(SECRET_ROOMS), "ok": not issues},
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layout", "world_layout.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(layout, f, indent=1)
    print("areas:", len(areas_out), "corridors:", len(CORRIDORS), "secret:", len(SECRET_ROOMS),
          "portals:", len(PORTALS), "reached:", len(reached), "/", len(all_nodes) if False else layout["validation"]["total_nodes"])
    print("ISSUES:", issues if issues else "none")
    total_tris = sum(a["est_tris"] for a in areas_out)
    print("estimated tris (areas+contents):", total_tris, "props:", sum(len(a["props"]) for a in areas_out))
    if issues:
        sys.exit(1)
