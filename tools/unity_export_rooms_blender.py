"""THE FORGOTTEN - Unity prep helper (Blender 4.2 headless).

Exports:
  1. Per-room FBX files split from the upgraded chapter connector blends:
       exports/unity/fbx/corridors/<ID>_<Name>_upgraded.fbx   (24 corridors)
       exports/unity/fbx/secrets/<ID>_<Name>_upgraded.fbx     (6 secret rooms)
     Source geometry is reused as-is (same FBX export settings as tools/upgrade_world.py).
  2. Light dump for every upgraded area + connector blend:
       exports/unity/unity_lights.json

Run from project root:
  blender -b -P tools/unity_export_rooms_blender.py -- --what all
"""
import bpy, json, os, re, sys, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default


WHAT = str(arg("--what", "all"))
if arg("--root"):
    ROOT = str(arg("--root"))
OUT = os.path.join(ROOT, "exports", "unity")
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))

CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}

CORR = {c["id"]: c for c in LAYOUT["corridors"]}
SECR = {s["id"]: s for s in LAYOUT["secret_rooms"]}
AREAS = {a["id"]: a for a in LAYOUT["areas"]}
ROOM_RE = re.compile(r"(A\d\d|C\d\d|S\d\d|ELEV|PELEV)")


def sanitize(name):
    s = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    return s


def room_defs():
    rooms = {}
    for cid, c in CORR.items():
        rooms[cid] = {"id": cid, "type": "corridor", "name": c["name"],
                      "rect": (c["x0"], c["y0"], c["x1"], c["y1"]),
                      "zf": c["z_floor"], "zc": c["z_ceil"], "chapter": CONN_CHAPTER[cid]}
    for sid, s in SECR.items():
        rooms[sid] = {"id": sid, "type": "secret", "name": s["name"],
                      "rect": (s["x0"], s["y0"], s["x1"], s["y1"]),
                      "zf": s["z_floor"], "zc": s["z_floor"] + s["height"], "chapter": CONN_CHAPTER[sid]}
    return rooms


def world_bbox(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    return mn, mx


def tri_count(objs):
    n = 0
    for o in objs:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            n += len(o.data.loop_triangles)
    return n


def match_room_by_name(name, room_ids):
    for rid in sorted(room_ids, key=len, reverse=True):
        if name.startswith("UPG_" + rid + "_") or name.startswith(rid + "_") or ("_" + rid + "_") in name:
            return rid
    m = ROOM_RE.search(name)
    if m and m.group(1) in room_ids:
        return m.group(1)
    return None


def assign_object(ob, rooms, chapter):
    """Return room id for an object in a connector blend."""
    rid = match_room_by_name(ob.name, rooms)
    if rid:
        return rid
    mn, mx = world_bbox(ob)
    c = [(mn[i] + mx[i]) / 2.0 for i in range(3)]
    best = None
    for rid, rm in rooms.items():
        x0, y0, x1, y1 = rm["rect"]
        zlo, zhi = min(rm["zf"], rm["zc"]), max(rm["zf"], rm["zc"])
        if (x0 - 0.75 <= c[0] <= x1 + 0.75 and y0 - 0.75 <= c[1] <= y1 + 0.75
                and zlo - 1.0 <= c[2] <= zhi + 1.0):
            # prefer smallest room that contains the centre
            vol = (x1 - x0) * (y1 - y0)
            if best is None or vol < best[1]:
                best = (rid, vol)
    if best:
        return best[0]
    return "CH%d" % chapter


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


def do_rooms():
    rooms = room_defs()
    out_metrics = {}
    for ch in (1, 2, 3, 4):
        src = os.path.join(ROOT, "exports", "upgraded", "blend", "connectors", f"CH{ch}_Connectors_upgraded.blend")
        bpy.ops.wm.open_mainfile(filepath=src)
        scene = bpy.context.scene
        ch_room_ids = {rid for rid, rm in rooms.items() if rm["chapter"] == ch}
        buckets = {rid: [] for rid in ch_room_ids}
        buckets[f"CH{ch}"] = []
        for ob in list(scene.objects):
            if ob.type != "MESH" or ob.name.startswith("COL_"):
                continue
            rid = assign_object(ob, ch_room_ids, ch)
            buckets.setdefault(rid, []).append(ob)
        print(f"[rooms] CH{ch}: " + ", ".join(f"{k}={len(v)}" for k, v in buckets.items()), flush=True)
        for rid, objs in buckets.items():
            if not objs:
                continue
            if rid.startswith("CH"):
                outdir = os.path.join(OUT, "fbx", "connectors_extra")
                fname = f"{rid}_Unassigned_upgraded.fbx"
            else:
                rm = rooms[rid]
                outdir = os.path.join(OUT, "fbx", "secrets" if rm["type"] == "secret" else "corridors")
                fname = f"{rid}_{sanitize(rm['name'])}_upgraded.fbx"
            path = os.path.join(outdir, fname)
            export_objs(path, objs)
            mn, mx = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
            for o in objs:
                if o.type != "MESH":
                    continue
                a, b = world_bbox(o)
                for i in range(3):
                    mn[i] = min(mn[i], a[i]); mx[i] = max(mx[i], b[i])
            rec = {"id": rid, "chapter": ch, "file": os.path.relpath(path, ROOT),
                   "objects": len(objs), "tris": tri_count(objs),
                   "bounds_min": [round(v, 2) for v in mn], "bounds_max": [round(v, 2) for v in mx]}
            if rid in rooms:
                rec["name"] = rooms[rid]["name"]
                rec["type"] = rooms[rid]["type"]
                rec["rect"] = list(rooms[rid]["rect"])
            out_metrics[rid] = rec
            print(f"[rooms] wrote {os.path.relpath(path, ROOT)} objs={rec['objects']} tris={rec['tris']}", flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"meta": {"source": "exports/upgraded/blend/connectors/CHn_Connectors_upgraded.blend",
                        "method": "objects grouped by room id prefix or bounding-box centre; same FBX settings as upgraded export"},
               "rooms": out_metrics}, open(os.path.join(OUT, "room_split_metrics.json"), "w"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("[rooms] DONE", len(out_metrics), flush=True)


def light_rec(ob, room, chapter):
    loc = ob.matrix_world.translation
    d = ob.data
    r = {
        "name": ob.name, "type": d.type, "room": room, "chapter": chapter,
        "pos_m": [round(loc.x, 3), round(loc.y, 3), round(loc.z, 3)],
        "unity_pos": [round(-loc.x, 3), round(loc.z, 3), round(-loc.y, 3)],
        "color": [round(c, 4) for c in d.color[:3]],
        "power_w": round(float(d.energy), 2),
        "shadow": bool(d.use_shadow),
        "radius_m": round(float(getattr(d, "shadow_soft_size", 0.25)), 3),
    }
    if d.type == "SPOT":
        r["spot_size_deg"] = round(math.degrees(d.spot_size), 1)
    if d.type == "AREA":
        r["size_m"] = round(float(getattr(d, "size", 1.0)), 2)
    return r


def do_lights():
    rooms = room_defs()
    out = {}
    # areas
    for aid in sorted(AREAS):
        src = os.path.join(ROOT, "exports", "upgraded", "blend", "areas", AREAS[aid].get("blend_file", "")) if False else None
        # upgraded area blends are named Axx_<Slug>.blend under exports/upgraded/blend/areas
        cand = [f for f in os.listdir(os.path.join(ROOT, "exports", "upgraded", "blend", "areas")) if f.startswith(aid + "_")]
        if not cand:
            print("[lights] missing blend for", aid, flush=True)
            continue
        src = os.path.join(ROOT, "exports", "upgraded", "blend", "areas", cand[0])
        bpy.ops.wm.open_mainfile(filepath=src)
        ch = AREAS[aid]["chapter"]
        ls = [light_rec(o, aid, ch) for o in bpy.context.scene.objects if o.type == "LIGHT"]
        out[aid] = {"id": aid, "type": "area", "chapter": ch, "name": AREAS[aid]["name"], "lights": ls}
        print(f"[lights] {aid}: {len(ls)} lights", flush=True)
    # connectors
    for ch in (1, 2, 3, 4):
        src = os.path.join(ROOT, "exports", "upgraded", "blend", "connectors", f"CH{ch}_Connectors_upgraded.blend")
        bpy.ops.wm.open_mainfile(filepath=src)
        ch_room_ids = {rid for rid, rm in rooms.items() if rm["chapter"] == ch}
        buckets = {}
        for o in list(bpy.context.scene.objects):
            if o.type != "LIGHT":
                continue
            rid = match_room_by_name(o.name, ch_room_ids)
            if not rid:
                mn, mx = world_bbox(o)
                c = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2
                for k, rm in rooms.items():
                    if k not in ch_room_ids:
                        continue
                    x0, y0, x1, y1 = rm["rect"]
                    if x0 - 0.75 <= c[0] <= x1 + 0.75 and y0 - 0.75 <= c[1] <= y1 + 0.75:
                        rid = k
                        break
            rid = rid or f"CH{ch}"
            buckets.setdefault(rid, []).append(light_rec(o, rid, ch))
        for rid, ls in buckets.items():
            meta = rooms.get(rid)
            out[rid] = {"id": rid, "type": meta["type"] if meta else "connector_group",
                        "chapter": ch, "name": meta["name"] if meta else f"CH{ch} connectors",
                        "lights": ls}
            print(f"[lights] {rid}: {len(ls)} lights", flush=True)
    os.makedirs(OUT, exist_ok=True)
    total = sum(len(v["lights"]) for v in out.values())
    json.dump({"meta": {"source": "exports/upgraded/blend/areas + connectors (lights only)",
                        "units": "pos_m in Blender metres Z-up; unity_pos = [-x, z, -y]",
                        "intensity_note": "power_w is Blender watt value; tune Unity light intensity in editor. Not a photometric conversion."},
               "counts": {"rooms": len(out), "lights": total},
               "rooms": out}, open(os.path.join(OUT, "unity_lights.json"), "w"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    print("[lights] DONE rooms=%d lights=%d" % (len(out), total), flush=True)


if WHAT in ("all", "rooms"):
    do_rooms()
if WHAT in ("all", "lights"):
    do_lights()
print("[unity_export_rooms_blender] ALL_DONE", flush=True)
