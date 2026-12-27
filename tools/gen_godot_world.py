"""Generate the Godot 4.8 world build table (54 rooms) from the existing manifests.

Inputs (all existing project data, never modified):
  layout/world_layout.json
  exports/unity/unity_world_manifest.json
  exports/unity/unity_lights.json
  exports/upgraded/metrics/<ID>_upgrade.json
Output:
  godot/THE_FORGOTTEN/Settings/world_build.json
"""
import glob
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "godot", "THE_FORGOTTEN")
OUT = os.path.join(G, "Settings", "world_build.json")

CHAPTER_NAMES = {1: "Chapter01_TheArrival", 2: "Chapter02_ThePlayground",
                 3: "Chapter03_TheDescent", 4: "Chapter04_TheForgottenTruth"}
# Chapter lighting moods (ambient rgb, fog density) used where a room has no own values.
CHAPTER_MOOD = {
    1: {"ambient": [0.105, 0.10, 0.10], "fog_density": 0.014, "label": "warm industrial arrival"},
    2: {"ambient": [0.115, 0.105, 0.095], "fog_density": 0.010, "label": "warm showroom / playground"},
    3: {"ambient": [0.085, 0.10, 0.12], "fog_density": 0.016, "label": "cold power and water"},
    4: {"ambient": [0.08, 0.095, 0.12], "fog_density": 0.014, "label": "cold lab with emergency red"},
}


def glb_name(path):
    base = os.path.basename(path)
    return re.sub(r"_upgraded\.fbx$", "", base) + ".glb"


def to_godot(pos):
    # Blender metres (x, y, z) -> Godot (x, z, -y)
    return [round(float(pos[0]), 3), round(float(pos[2]), 3), round(-float(pos[1]), 3)]


def fov_from_lens(lens_mm):
    # 36 mm sensor width, 16:9 output -> vertical FOV
    h = (36.0 * 9.0 / 16.0) / 2.0
    return round(math.degrees(2.0 * math.atan(h / float(lens_mm))), 2)


def default_camera(bmin, bmax):
    cx = (bmin[0] + bmax[0]) / 2.0
    cz = (bmin[2] + bmax[2]) / 2.0
    dx = bmax[0] - bmin[0]
    dz = bmax[2] - bmin[2]
    fy = bmin[1]
    if dx >= dz:
        pos = [round(bmin[0] + dx * 0.22, 2), round(fy + 1.65, 2), round(cz, 2)]
        tgt = [round(bmin[0] + dx * 0.78, 2), round(fy + 1.2, 2), round(cz, 2)]
    else:
        pos = [round(cx, 2), round(fy + 1.65, 2), round(bmax[2] - dz * 0.22, 2)]
        tgt = [round(cx, 2), round(fy + 1.2, 2), round(bmax[2] - dz * 0.78, 2)]
    return {"pos": pos, "target": tgt, "fov": 66.0}


def main():
    layout = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
    wm = json.load(open(os.path.join(ROOT, "exports", "unity", "unity_world_manifest.json")))
    lights = json.load(open(os.path.join(ROOT, "exports", "unity", "unity_lights.json")))["rooms"]

    lm_areas = {a["id"]: a for a in wm["areas"]}
    lm_corr = {c["id"]: c for c in wm["corridors"]}
    lm_sec = {s["id"]: s for s in wm["secret_rooms"]}

    area_glb = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "upgraded", "fbx", "areas", "*_upgraded.fbx"))):
        area_glb[os.path.basename(p).split("_")[0]] = glb_name(p)
    corr_glb = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "unity", "fbx", "corridors", "*_upgraded.fbx"))):
        corr_glb[os.path.basename(p).split("_")[0]] = glb_name(p)
    sec_glb = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "exports", "unity", "fbx", "secrets", "*_upgraded.fbx"))):
        sec_glb[os.path.basename(p).split("_")[0]] = glb_name(p)

    floors = {}
    for a in layout["areas"]:
        fz = float(a.get("floor_z") or 0.0)
        floors[a["id"]] = (fz, fz + float(a.get("height") or 4.0))
    for c in layout["corridors"]:
        fz = float(c.get("z_floor") or 0.0)
        cz = c.get("z_ceil")
        floors[c["id"]] = (fz, float(cz) if cz is not None else fz + float(c.get("height") or 4.0))
    for s in layout["secret_rooms"]:
        fz = float(s.get("z_floor") or 0.0)
        floors[s["id"]] = (fz, fz + float(s.get("height") or 3.5))

    def room_common(rid, kind, name, chapter, scene, glb_dir, glb, col_dir, col, bounds_m, ambient, fog_d, floor_z=0.0, ceil_z=4.0):
        # bounds_m = manifest bounds_source_m = [xmin, ymin, xmax, ymax] (Blender XY)
        xmin, ymin, xmax, ymax = bounds_m
        bmin = [round(xmin, 3), floor_z, round(-ymax, 3)]
        bmax = [round(xmax, 3), ceil_z, round(-ymin, 3)]
        rlights = []
        for l in lights.get(rid, {}).get("lights", []):
            p = l.get("pos_m")
            rlights.append({
                "name": l["name"], "pos": to_godot(p),
                "color": [round(c, 3) for c in l["color"]],
                "power": float(l.get("power_w", 100.0)),
                "shadow": bool(l.get("shadow", False)),
            })
        # shadow cap: up to 4 highest-power shadow-flagged lights per room
        flagged = sorted([l for l in rlights if l["shadow"]], key=lambda x: -x["power"])
        keep = {l["name"] for l in flagged[:4]}
        for l in rlights:
            l["shadow"] = l["name"] in keep
        return {
            "id": rid, "kind": kind, "name": name, "chapter": chapter,
            "scene_name": scene,
            "scene_path": "res://Scenes/%s/%s.tscn" % ({"area": "Areas", "corridor": "Corridors", "secret": "SecretRooms"}[kind], scene),
            "glb": "res://%s/%s" % (glb_dir, glb),
            "collision_glb": ("res://%s/%s" % (col_dir, col)) if col else "",
            "bounds_min": bmin, "bounds_max": bmax,
            "height_m": float(lm_areas.get(rid, lm_corr.get(rid, lm_sec.get(rid, {})).get("height_m", 0.0)) or 4.0) if False else None,
            "ambient": [round(float(c), 3) for c in (ambient or CHAPTER_MOOD[chapter]["ambient"])],
            "fog_density": float(fog_d or CHAPTER_MOOD[chapter]["fog_density"]),
            "lights": rlights,
        }

    rooms = []
    for a in layout["areas"]:
        aid = a["id"]
        m = lm_areas[aid]
        b = m["bounds_source_m"]
        amb = m.get("ambient_rgb")
        fog = (m.get("fog") or {}).get("density") if m.get("fog") else None
        fz, cz = floors[aid]
        rec = room_common(aid, "area", a["name"], int(m["chapter"]), m["scene"],
                          "Assets/Architecture", area_glb[aid], "Assets/Architecture", "COL_%s.glb" % aid,
                          b, amb, fog, fz, cz)
        rec["height_m"] = round(cz - fz, 3)
        metrics_path = os.path.join(ROOT, "exports", "upgraded", "metrics", "%s_upgrade.json" % aid)
        cam = None
        if os.path.exists(metrics_path):
            cm = json.load(open(metrics_path)).get("camera")
            if cm:
                cam = {"pos": to_godot(cm["loc"]), "target": to_godot(cm["target"]), "fov": fov_from_lens(cm["lens"])}
        rec["camera"] = cam or default_camera(rec["bounds_min"], rec["bounds_max"])
        rooms.append(rec)

    for c in layout["corridors"]:
        cid = c["id"]
        m = lm_corr.get(cid, {})
        fz, cz = floors[cid]
        rec = room_common(cid, "corridor", c["name"], int(m.get("chapter", 1)),
                          m.get("scene", "Corridor_%s" % cid),
                          "Assets/Corridors", corr_glb[cid], "", "", m["bounds_source_m"],
                          None, None, fz, cz)
        rec["height_m"] = round(cz - fz, 3)
        rec["camera"] = default_camera(rec["bounds_min"], rec["bounds_max"])
        rooms.append(rec)

    for s in layout["secret_rooms"]:
        sid = s["id"]
        m = lm_sec[sid]
        fz, cz = floors[sid]
        rec = room_common(sid, "secret", m["name"], int(m["chapter"]), m["scene"],
                          "Assets/SecretRooms", sec_glb[sid], "", "", m["bounds_source_m"], None, None, fz, cz)
        rec["height_m"] = round(cz - fz, 3)
        rec["camera"] = default_camera(rec["bounds_min"], rec["bounds_max"])
        rooms.append(rec)

    portals = layout["portals"]
    chapters = []
    for ch in (1, 2, 3, 4):
        cr = [r for r in rooms if r["chapter"] == ch]
        chapters.append({
            "chapter": ch, "name": CHAPTER_NAMES[ch],
            "scene_name": CHAPTER_NAMES[ch],
            "scene_path": "res://Scenes/Chapters/%s.tscn" % CHAPTER_NAMES[ch],
            "mood": CHAPTER_MOOD[ch],
            "areas": [r["id"] for r in cr if r["kind"] == "area"],
            "corridors": [r["id"] for r in cr if r["kind"] == "corridor"],
            "secret_rooms": [r["id"] for r in cr if r["kind"] == "secret"],
            "rooms": [r["scene_name"] for r in cr],
        })

    out = {
        "project": "THE FORGOTTEN",
        "engine": "Godot 4.8.stable",
        "renderer": "Mobile (Vulkan)",
        "coordinate_rule": "Blender metres (x, y, z) -> Godot (x, z, -y)",
        "counts": {"areas": sum(1 for r in rooms if r["kind"] == "area"),
                   "corridors": sum(1 for r in rooms if r["kind"] == "corridor"),
                   "secret_rooms": sum(1 for r in rooms if r["kind"] == "secret"),
                   "rooms": len(rooms), "portals": len(portals),
                   "chapters": len(chapters)},
        "portals": [{"id": p["id"], "from": p["from"], "to": p["to"], "kind": p.get("kind", "walk")} for p in portals],
        "chapters": chapters,
        "rooms": rooms,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    print("wrote", OUT, out["counts"])
    missing = [r["id"] for r in rooms if not r["glb"]]
    print("missing glb mapping:", missing)


if __name__ == "__main__":
    main()
