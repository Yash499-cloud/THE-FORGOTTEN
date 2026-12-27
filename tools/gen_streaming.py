"""Generate level-streaming / occlusion grouping data from world_layout.json."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
LAYOUT = os.path.join(ROOT, "layout", "world_layout.json")
OUT = os.path.join(ROOT, "exports", "placement", "level_streaming.json")

data = json.load(open(LAYOUT))
areas = {a["id"]: a for a in data["areas"]}
portals = data["portals"]

# adjacency from portals
adj = {aid: set() for aid in areas}
for p in portals:
    f, t = p["from"], p["to"]
    if f in adj: adj[f].add(t)
    if t in adj: adj[t].add(f)

groups = []
for ch in (1, 2, 3, 4):
    ids = [a["id"] for a in data["areas"] if a["chapter"] == ch]
    groups.append({"group": f"CH{ch}", "areas": ids, "stream_strategy": "chapter + adjacent portals"})

stream = {
    "meta": {"units": "metres", "coordinate_system": "Z-up, metres", "ue_cm_factor": 100,
             "strategy": "Chapter-based streaming with portal-driven neighbour loading. Load current area + directly connected areas; unload non-visible chapters."},
    "areas": [],
    "portals": [{"id": p["id"], "from": p["from"], "to": p["to"], "axis": p["axis"], "width_m": p["width_m"], "height_m": p["height_m"]} for p in portals],
    "groups": groups,
    "occlusion": {"method": "per-area bounding boxes + portal visibility", "note": "No engine test performed; data for UE import setup."},
}
for a in data["areas"]:
    x0, y0, x1, y1 = a["rect_m"]
    stream["areas"].append({
        "id": a["id"], "name": a["name"], "chapter": a["chapter"], "style": a["style"],
        "bounds_min": [x0, y0, a["floor_z"]],
        "bounds_max": [x1, y1, a["floor_z"] + a["height"]],
        "center": a["center_m"], "floor_z": a["floor_z"], "height": a["height"],
        "connected": sorted(adj.get(a["id"], ())),
        "stream_group": f"CH{a['chapter']}",
    })

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(stream, open(OUT, "w"), indent=1)
print("wrote", OUT, "areas=", len(stream["areas"]), "groups=", len(groups))