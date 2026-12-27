"""Apply the environment art, detail, puzzle and lighting upgrade to THE FORGOTTEN.

Non-destructive: opens the existing per-area / per-chapter blends, adds a new UPG_*
collection, and writes new files under exports/upgraded/. Existing source blends, FBX,
renders and gallery ZIPs are never modified.

Usage (Blender 4.2 headless, from project root):
  blender -b -P tools/upgrade_world.py -- --what all
  blender -b -P tools/upgrade_world.py -- --what areas --only A03 --force
  blender -b -P tools/upgrade_world.py -- --what connectors --only CH1,C12,S01 --force
  blender -b -P tools/upgrade_world.py -- --what assets --force
Options: --what all|assets|areas|connectors  --only id[,id]  --force  --no-export
"""
import bpy, bmesh, json, math, os, sys, glob, time, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import upgrade_assets as UA
import upgrade_plans as UP

TEX_DIR = os.path.join(ROOT, "textures")
UPG_TEX = os.path.join(TEX_DIR, "upgraded")
os.environ.setdefault("TF_TEX_DIR", TEX_DIR)
os.environ.setdefault("TF_UPG_TEX_DIR", UPG_TEX)
OUT = os.path.join(ROOT, "exports", "upgraded")
SRC_AREAS = os.path.join(ROOT, "exports", "blend", "areas")
SRC_CONN = os.path.join(ROOT, "exports", "blend", "connectors")
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))

AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRIDORS = {c["id"]: c for c in LAYOUT["corridors"]}
SECRETS = {s["id"]: s for s in LAYOUT["secret_rooms"]}
PORTALS = LAYOUT["portals"]

CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default


WHAT = str(arg("--what", "all"))
ONLY = set(str(arg("--only", "")).split(",")) - {""}
FORCE = bool(arg("--force", False))
NO_EXPORT = bool(arg("--no-export", False))


# ---------------------------------------------------------------- generic helpers
def hide_colliders(scene):
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("COL_"):
            ob.hide_render = True
            try:
                ob.hide_set(True)
            except Exception:
                pass


def rel_image_paths():
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        base = os.path.basename(img.filepath)
        p1, p2 = os.path.join(TEX_DIR, base), os.path.join(UPG_TEX, base)
        if os.path.exists(p1):
            img.filepath = p1
        elif os.path.exists(p2):
            img.filepath = p2


def ensure_dirs():
    for sub in ("blend/areas", "blend/connectors", "fbx/areas", "fbx/connectors", "fbx/collision",
                "assets_fbx", "assets_fbx_lod/LOD1", "assets_fbx_lod/LOD2", "metrics", "placement",
                "previews/areas", "previews/world", "previews/connectors", "previews/secrets",
                "previews/puzzles", "previews/contact_sheets"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)


def new_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def new_mesh_obj(coll, name, verts, faces, mat, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        for li, co in enumerate(uvs):
            uv.data[li].uv = co
    if mat is not None:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def add_quad(coll, name, center, right, up, w, h, mat, uvrect=None, uv_full=False):
    c = Vector(center); r = Vector(right).normalized(); u = Vector(up).normalized()
    verts = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2,
             c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    if uv_full:
        u0, v0, u1, v1 = 0.0, 0.0, 1.0, 1.0
    elif uvrect is not None:
        u0, v0, u1, v1 = uvrect
    else:
        u0, v0, u1, v1 = 0.0, 0.0, 1.0, 1.0
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return new_mesh_obj(coll, name, [tuple(v) for v in verts], [(0, 1, 2, 3)], mat, uvs)


def ui_uv(cell):
    c, r = cell % 4, cell // 4
    u0, u1 = c / 4.0, (c + 1) / 4.0
    v1, v0 = 1.0 - r / 4.0, 1.0 - (r + 1) / 4.0
    return (u0, v0, u1, v1)


def trim_uv(swatch):
    idx = UA.SWATCH_INDEX.get(swatch, 0)
    c, r = idx % 4, idx // 4
    return (c / 4.0, 1.0 - (r + 1) / 4.0, (c + 1) / 4.0, 1.0 - r / 4.0)


def stain_uv(cell):
    c, r = cell % 2, cell // 2
    return (c / 2.0, 1.0 - (r + 1) / 2.0, (c + 1) / 2.0, 1.0 - r / 2.0)


EDGE_VECS = {
    "N": ((1, 0, 0), (0, 0, 1)), "S": ((-1, 0, 0), (0, 0, 1)),
    "W": ((0, 1, 0), (0, 0, 1)), "E": ((0, -1, 0), (0, 0, 1)),
}
WALL_ROT = {"N": 180, "S": 0, "W": 270, "E": 90}       # wall-mounted props (extend +Y)
FLOOR_ROT = {"N": 0, "S": 180, "W": 90, "E": 270}     # floor props (front -Y)
HIGH_ROT = {"N": 0, "S": 0, "W": 90, "E": 90}


def edge_wall_point(rect, edge, t, zf, inset=0.17):
    x0, y0, x1, y1 = rect
    W, D = x1 - x0, y1 - y0
    if edge == "N":
        return x0 + t * W, y1 - inset, zf
    if edge == "S":
        return x0 + t * W, y0 + inset, zf
    if edge == "W":
        return x0 + inset, y0 + t * D, zf
    return x1 - inset, y0 + t * D, zf


def edge_openings(rect, portals, edge):
    x0, y0, x1, y1 = rect
    out = []
    for p in portals:
        ax, plane, center, w = p["axis"], p["plane_m"], p["center_m"], p["width_m"]
        if ax == "z":
            continue
        if edge == "W" and ax == "x" and abs(plane - x0) < 0.05:
            out.append((center - w / 2, center + w / 2))
        elif edge == "E" and ax == "x" and abs(plane - x1) < 0.05:
            out.append((center - w / 2, center + w / 2))
        elif edge == "S" and ax == "y" and abs(plane - y0) < 0.05:
            out.append((center - w / 2, center + w / 2))
        elif edge == "N" and ax == "y" and abs(plane - y1) < 0.05:
            out.append((center - w / 2, center + w / 2))
    return sorted(out)


def clear_intervals(rect, portals, edge, margin=0.45):
    lo, hi = (rect[0], rect[2]) if edge in ("S", "N") else (rect[1], rect[3])
    ops = edge_openings(rect, portals, edge)
    intervals = []
    cur = lo + margin
    for (oa, ob) in ops:
        a, b = oa - margin, ob + margin
        if a - cur > 0.6:
            intervals.append((cur, a))
        cur = max(cur, b)
    if (hi - margin) - cur > 0.6:
        intervals.append((cur, hi - margin))
    return intervals


def t_to_coord(rect, edge, t):
    if edge in ("N", "S"):
        return rect[0] + t * (rect[2] - rect[0])
    return rect[1] + t * (rect[3] - rect[1])


def coord_to_t(rect, edge, c):
    if edge in ("N", "S"):
        return (c - rect[0]) / max(1e-6, rect[2] - rect[0])
    return (c - rect[1]) / max(1e-6, rect[3] - rect[1])


def portal_clear_zones(rect, portals, area=True, hidden_radius=1.2):
    zones = []
    for p in portals:
        if p["axis"] == "z":
            continue
        if p["axis"] == "x":
            gx, gy = p["plane_m"], p["center_m"]
        else:
            gx, gy = p["center_m"], p["plane_m"]
        if p["kind"] == "hidden":
            r = hidden_radius + p["width_m"] / 2.0
        else:
            r = (p["width_m"] / 2.0) + (1.55 if area else 1.05)
        zones.append((gx, gy, r, p["id"], p["kind"]))
    return zones


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def rot_aabb(sx, sy, deg):
    r = math.radians(deg)
    c, s = abs(math.cos(r)), abs(math.sin(r))
    return sx * c + sy * s, sx * s + sy * c


def collides(a, boxes, margin=0.25):
    ax0, ay0, ax1, ay1 = a
    for b in boxes:
        if min(ax1, b[2]) - max(ax0, b[0]) > -margin and min(ay1, b[3]) - max(ay0, b[1]) > -margin:
            return True
    return False


def make_footprint(cx, cy, cbox, rot, scale):
    ox, oy, oz, hx, hy, hz = cbox
    r = math.radians(rot)
    wx = cx + (ox * scale) * math.cos(r) - (oy * scale) * math.sin(r)
    wy = cy + (ox * scale) * math.sin(r) + (oy * scale) * math.cos(r)
    ex, ey = rot_aabb(hx * scale, hy * scale, rot)
    return (wx - ex, wy - ey, wx + ex, wy + ey), (wx, wy, ex, ey)


def spiral_offsets(step=0.6, max_rings=8):
    pts = [(0.0, 0.0)]
    for ring in range(1, max_rings + 1):
        r = ring * step
        for i in range(-ring, ring + 1):
            for j in range(-ring, ring + 1):
                if max(abs(i), abs(j)) == ring:
                    pts.append((i * step, j * step))
    return pts


OLD_REMAP = {
    "crate": "U_wood", "barrel": "U_rust_orange", "rack": "U_steel_dark", "shelf": "U_steel_dark",
    "workbench": "U_wood", "machine": "U_steel_blue", "conveyor": "U_plastic_dark", "tank": "U_teal",
    "pipe_run": "U_rust_orange", "generator": "U_steel_blue", "transformer": "U_steel_dark",
    "pump": "U_teal", "valve": "U_rust_orange", "server_rack": "U_steel_dark", "desk": "U_wood",
    "cubicle": "U_carpet", "cabinet": "U_steel_dark", "locker": "U_steel_blue", "chair": "U_company_blue",
    "bed": "U_cold_white", "gurney": "U_steel_white", "sink": "U_cold_white", "lab_table": "U_cold_white",
    "showroom_shelf": "U_cream", "toy_block": "U_toy_yellow", "toy_animal": "U_cardboard", "car": "U_rust",
    "fence": "U_rust", "tree": "U_nature", "lamp_post": "U_steel_dark", "console": "U_steel_blue",
    "sign": "U_company_blue", "monitor_wall": "U_steel_dark", "security_desk": "U_steel_blue",
    "test_pod": "U_steel_white", "archive_shelf": "U_steel_dark", "cable_tray": "U_steel_dark",
    "catwalk": "U_steel", "railing": "U_hazard", "pillar": "U_concrete", "core_reactor": "U_steel_blue",
    "elevator_car": "U_steel_blue",
}
TOY_CYCLE = ["U_toy_red", "U_toy_blue", "U_toy_yellow", "U_toy_green"]


def recolor_existing_props(scene, chapter=1):
    """Give legacy instanced props their proper material colours (no geometry change).

    Older source meshes used material slot 0 on every face, so the world looked grey.
    In the upgraded copies only, each legacy prop mesh gets one suitable PBR material.
    """
    seen = set()
    count = 0
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        n = ob.name
        if n.startswith("COL_") or n.startswith("UPG_"):
            continue
        kind = None
        if n.startswith("SM_"):
            kind = n[3:].split(".")[0]
        elif "_Pillar_" in n:
            kind = "pillar"
        elif "_Fence_" in n:
            kind = "fence"
        if kind not in OLD_REMAP:
            continue
        me = ob.data
        key = me.name
        if key in seen:
            count += 1
            continue
        mname = OLD_REMAP[kind]
        if kind == "toy_block" and chapter == 2:
            h = sum(ord(c) for c in n) % 4
            mname = TOY_CYCLE[h]
        mat = UA.get_mat(mname)
        me.materials.clear()
        me.materials.append(mat)
        for p in me.polygons:
            p.material_index = 0
        seen.add(key)
        count += 1
    print(f"[recolor] {count} legacy prop meshes", flush=True)


def existing_occupancy(scene):
    occ = []
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        n = ob.name
        if n.startswith("COL_") or n.startswith("UPG_"):
            continue
        if not (n.startswith("SM_") or "_Pillar_" in n or "_Fence_" in n):
            continue
        pts = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        minx, maxx = min(p.x for p in pts), max(p.x for p in pts)
        miny, maxy = min(p.y for p in pts), max(p.y for p in pts)
        occ.append((minx, miny, maxx, maxy))
    return occ


def lane_segments(rect, portals, area=True):
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    segs = []
    if area:
        for p in portals:
            if p["axis"] == "z" or p["kind"] == "hidden":
                continue
            if p["axis"] == "x":
                gx, gy = p["plane_m"], p["center_m"]
            else:
                gx, gy = p["center_m"], p["plane_m"]
            segs.append((gx, gy, cx, cy))
    else:
        if (x1 - x0) >= (y1 - y0):
            segs.append((x0, cy, x1, cy))
        else:
            segs.append((cx, y0, cx, y1))
    return segs


def add_collision_box(boxes, fp):
    boxes.append(fp)


def create_collision_obj(coll, name, boxes):
    bm = bmesh.new()
    for (cx, cy, cz, sx, sy, sz) in boxes:
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((max(sx, 0.02), max(sy, 0.02), max(sz, 0.02), 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def tri_count(objs):
    n = 0
    for ob in objs:
        if ob.type == "MESH":
            me = ob.data
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
    return n


def export_visual_fbx(path, scene):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    for o in meshes:
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", bake_anim=False,
                             mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)


def export_mesh_objs(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
                             axis_forward="-Z", axis_up="Y", bake_anim=False,
                             mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)


def add_small_box(coll, name, cx, cy, cz, sx, sy, sz, mat):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    verts = [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz), (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
             (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz), (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return new_mesh_obj(coll, name, verts, faces, UA.get_mat(mat))


def add_floor_overlay(coll, rid, rect, zf, swatch, inset=1.5, alpha_w=0.62, name="FloorZone"):
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    w = max(0.5, (x1 - x0) * alpha_w - inset)
    d = max(0.5, (y1 - y0) * alpha_w - inset)
    if w < 1.0 or d < 1.0:
        w, d = max(0.5, (x1 - x0) - 2 * inset), max(0.5, (y1 - y0) - 2 * inset)
    return add_quad(coll, f"UPG_{rid}_{name}", (cx, cy, zf + 0.008), (1, 0, 0), (0, 1, 0), w, d,
                    UA.get_mat("U_color_trim"), trim_uv(swatch))


def add_wall_bands(coll, rid, rect, zf, zc, portals, plan, open_sky=False, upper_swatch=None, ceil_swatch=None, chapter=1):
    names = []
    x0, y0, x1, y1 = rect
    W, D, h = x1 - x0, y1 - y0, zc - zf
    if open_sky:
        # road / lot markings instead of wall bands
        add_floor_overlay(coll, rid, rect, zf, plan.get("floor", "wet_floor"), inset=8.0, alpha_w=0.42, name="RoadZone")
        return names
    band_mat = UA.get_mat("U_color_trim")
    ch = UP.CHAPTER[chapter]
    upper_swatch = upper_swatch or ch.get("upper", "concrete_dirty")
    ceil_swatch = ceil_swatch or ch.get("ceil", "concrete_dirty")

    def wall_base(edge, mid, inset):
        if edge in ("N", "S"):
            return (mid, y1 - inset if edge == "N" else y0 + inset, 0)
        return (x1 - inset if edge == "E" else x0 + inset, mid, 0)

    for edge in ("N", "E", "S", "W"):
        right, up = EDGE_VECS[edge]
        for k, (a, b) in enumerate(clear_intervals(rect, portals, edge, margin=0.45)):
            mid = (a + b) / 2.0
            length = b - a
            # upper wall coat from behind the wainscot to the ceiling
            zu0 = zf + min(1.42, h * 0.34)
            zu1 = zc - 0.16
            if zu1 - zu0 > 0.3:
                bx, by, _ = wall_base(edge, mid, 0.155)
                names.append(add_quad(coll, f"UPG_{rid}_Upper_{edge}_{k}", (bx, by, (zu0 + zu1) / 2), right, up,
                                      length, zu1 - zu0, band_mat, trim_uv(upper_swatch)))
            # main painted wainscot
            zc1 = zf + min(1.38, h * 0.36)
            hh = max(0.2, zc1 - (zf + 0.38))
            bx, by, _ = wall_base(edge, mid, 0.18)
            names.append(add_quad(coll, f"UPG_{rid}_Band_{edge}_{k}", (bx, by, zf + 0.38 + hh / 2), right, up,
                                  length, hh, band_mat, trim_uv(plan.get("band", "company_blue"))))
            # upper paint / hazard stripe
            zs = zf + min(2.35, h - 0.55)
            if zs - 0.11 > zc1 + 0.15 and zs + 0.11 < zu1:
                bx, by, _ = wall_base(edge, mid, 0.195)
                names.append(add_quad(coll, f"UPG_{rid}_Stripe_{edge}_{k}", (bx, by, zs), right, up,
                                      length, 0.2, band_mat, trim_uv(plan.get("stripe", "rust_orange"))))
    # ceiling coat so the room is not a black void above the lights
    if W > 3.0 and D > 3.0 and h > 2.0:
        names.append(add_quad(coll, f"UPG_{rid}_CeilCoat", ((x0 + x1) / 2, (y0 + y1) / 2, zc - 0.035),
                              (1, 0, 0), (0, -1, 0), W - 0.35, D - 0.35, band_mat, trim_uv(ceil_swatch)))
    return names


def add_stains(coll, rid, rect, zf, open_sky=False, count=3, seed=None):
    rng = random.Random(seed if seed is not None else sum(ord(c) * (i + 3) for i, c in enumerate(rid)))
    x0, y0, x1, y1 = rect
    W, D = x1 - x0, y1 - y0
    mat = UA.get_mat("U_stain")
    out = []
    for i in range(count):
        c = i % 4
        w = rng.uniform(2.2, min(5.0, max(1.2, min(W, D) * 0.45)))
        d = rng.uniform(1.8, min(4.0, max(1.0, min(W, D) * 0.35)))
        px = x0 + 1.4 + (i + 0.5) * (W - 2.8) / max(1, count) + rng.uniform(-0.8, 0.8)
        py = y1 - 2.0 if i % 2 == 0 else y0 + 2.0
        if W > D:
            px = x0 + 2.0 + (i + 0.5) * (W - 4.0) / max(1, count)
            py = y0 + (0.22 + 0.55 * (i % 2)) * D
        else:
            px = x0 + (0.28 + 0.45 * ((i + 1) % 2)) * W
            py = y0 + 2.0 + (i + 0.5) * (D - 4.0) / max(1, count)
        px = max(x0 + 1.0, min(x1 - 1.0, px))
        py = max(y0 + 1.0, min(y1 - 1.0, py))
        # quad rotated very slightly, UV kept within a stain atlas cell
        ang = rng.uniform(0, 360)
        r = (math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)
        u = (-math.sin(math.radians(ang)), math.cos(math.radians(ang)), 0)
        out.append(add_quad(coll, f"UPG_{rid}_Stain_{i}", (px, py, zf + 0.012), r, u, w, d, mat, stain_uv(c)))
    return out


def nearest_clear_coord(rect, portals, edge, coord, margin=0.45):
    ints = clear_intervals(rect, portals, edge, margin)
    if not ints:
        return None
    for (a, b) in ints:
        if a <= coord <= b:
            return coord
    best = None
    for (a, b) in ints:
        c = max(a, min(b, coord))
        if best is None or abs(c - coord) < abs(best - coord):
            best = c
    return best


def add_signs(coll, rid, rect, zf, portals, signs):
    mat = UA.get_mat("U_atlas_ui")
    placed = []
    for i, s in enumerate(signs):
        if len(s) < 6:
            continue
        edge, t, zoff, cell, w, h = s[:6]
        if edge == "BILL":
            continue
        c = t_to_coord(rect, edge, t)
        cc = nearest_clear_coord(rect, portals, edge, c, margin=0.5)
        if cc is None:
            continue
        tt = coord_to_t(rect, edge, cc)
        x, y, _ = edge_wall_point(rect, edge, tt, zf, inset=0.18)
        right, up = EDGE_VECS[edge]
        add_quad(coll, f"UPG_{rid}_Sign_{i}_{cell}", (x, y, zf + zoff), right, up, w, h, mat, ui_uv(cell))
        placed.append({"cell": cell, "edge": edge, "t": round(tt, 3), "z": zf + zoff, "size": [w, h]})
    return placed


def add_billboard(coll, rid, rect, zf, a, b, scale, cell, occ, zones, lanes, portals):
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    target = (cx + a, cy + b)
    bw = 1.8 * scale
    bh = 1.1 * scale
    half_w = max(1.2, bw * 0.5 + 0.2)
    half_d = 0.35
    best = None
    for (dx, dy) in spiral_offsets(0.6, 9):
        px, py = target[0] + dx, target[1] + dy
        if px - half_w < x0 + 0.7 or px + half_w > x1 - 0.7 or py - half_d < y0 + 0.7 or py + half_d > y1 - 0.7:
            continue
        fp = (px - half_w, py - half_d, px + half_w, py + half_d)
        if any(math.hypot(px - gx, py - gy) < r + half_w for gx, gy, r, _, _ in zones):
            continue
        if any(seg_dist(px, py, ax, ay, bx, by) < half_w + 1.0 for ax, ay, bx, by in lanes):
            continue
        if collides(fp, occ, margin=0.4):
            continue
        best = (px, py, fp)
        break
    if best is None:
        return None
    px, py, fp = best
    base_z = 0.25 + 0.55 * scale
    top_z = base_z + bh * 0.5 + 0.15
    mb = UA.MB()
    for sx in (-half_w + 0.25, half_w - 0.25):
        mb.box(sx, 0, (top_z) / 2, 0.18, 0.18, top_z, "U_rust")
        mb.box(sx, 0, 0.1, 0.55, 0.5, 0.2, "U_steel_dark")
    mb.box(0, 0.0, base_z, bw + 0.2, 0.16, bh + 0.2, "U_steel_dark")
    mb.box(0, -0.1, base_z, bw, 0.05, bh, "U_planelight" if "U_planelight" in UA.MAT_DEFS else "U_cream")
    mb.box(0, -0.13, base_z + bh / 2 - 0.12, bw + 0.3, 0.06, 0.16, "U_rust_orange")
    me = mb.finalize(f"UPG_{rid}_Billboard")
    ob = bpy.data.objects.new(f"UPG_{rid}_Billboard", me)
    ob.location = (px, py, zf)
    coll.objects.link(ob)
    add_quad(coll, f"UPG_{rid}_BillboardSign", (px, py - 0.16, zf + base_z), (1, 0, 0), (0, 0, 1),
             bw * 0.92, bh * 0.86, UA.get_mat("U_atlas_ui"), ui_uv(cell))
    occ.append((px - 0.25, py - 0.25, px + 0.25, py + 0.25))
    return {"x": round(px, 2), "y": round(py, 2), "cell": cell, "w": round(bw, 2), "h": round(bh, 2)}


def pick_wall_side(kind, idx, area, wall_sides, portals, rect, zf):
    if not area:
        return wall_sides[idx % len(wall_sides)]
    if kind in ("keycard_reader", "security_camera"):
        # prefer the wall nearest the first entry portal
        ent = next((p for p in portals if p["kind"] == "walk"), None)
        if ent and ent["axis"] in ("x", "y"):
            x0, y0, x1, y1 = rect
            if ent["axis"] == "x":
                return "W" if abs(ent["plane_m"] - x0) < abs(ent["plane_m"] - x1) else "E"
            return "S" if abs(ent["plane_m"] - y0) < abs(ent["plane_m"] - y1) else "N"
    return ["N", "E", "S", "W"][idx % 4]


def place_plan_prop(coll, rid, idx, entry, rect, zf, zc, portals, occ, zones, lanes, area=True,
                    wall_sides=("N", "E", "S", "W"), placed_log=None, tag=""):
    kind, anchor, a, b, scale, rot_override = entry
    mesh, cbox = UA.get_asset(kind)
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    W, D = x1 - x0, y1 - y0

    def valid_floor(px, py, cbox_, rot_, scale_, probe=True):
        ex, ey = rot_aabb(cbox_[3] * scale_, cbox_[4] * scale_, rot_)
        ox, oy = cbox_[0] * scale_, cbox_[1] * scale_
        r = math.radians(rot_)
        fx = px + ox * math.cos(r) - oy * math.sin(r)
        fy = py + ox * math.sin(r) + oy * math.cos(r)
        if fx - ex < x0 + 0.38 or fx + ex > x1 - 0.38 or fy - ey < y0 + 0.38 or fy + ey > y1 - 0.38:
            return None
        fp = (fx - ex, fy - ey, fx + ex, fy + ey)
        if probe:
            for (gx, gy, zr, _pid, _k) in zones:
                if math.hypot(fx - gx, fy - gy) < zr + max(ex, ey) * 0.8:
                    return None
            for (ax, ay, bx, by) in lanes:
                if seg_dist(fx, fy, ax, ay, bx, by) < 0.78 + min(ex, ey) * 0.4:
                    return None
            if collides(fp, occ, margin=0.26):
                return None
        return fp, (fx, fy, ex, ey)

    if anchor in ("C", "T"):
        z = zf + (0.80 if anchor == "T" else 0.0)
        rot = 0 if rot_override is None else rot_override
        target = (cx + a, cy + b)
        if cbox is None:
            # decor / tabletop: clamp inside room, no collision
            px = max(x0 + 0.5, min(x1 - 0.5, target[0]))
            py = max(y0 + 0.5, min(y1 - 0.5, target[1]))
            ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
            ob.location = (px, py, z); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
            coll.objects.link(ob)
            if placed_log is not None:
                placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(z, 2), "rot": rot, "scale": scale, "col": False, "tag": tag})
            return ob
        found = None
        for (dx, dy) in spiral_offsets(0.55, 6 if kind in PUZZLE_KINDS else 9):
            res = valid_floor(target[0] + dx, target[1] + dy, cbox, rot, scale)
            if res:
                found = (target[0] + dx, target[1] + dy, res[0], res[1])
                break
        if found is None:
            return None
        px, py, fp, info = found
        ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
        ob.location = (px, py, z); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        occ.append(fp)
        if cbox is not None:
            wx, wy, ex, ey = info
            cboxes.append((wx, wy, z + cbox[2] * scale, cbox[3] * scale * 2, cbox[4] * scale * 2, cbox[5] * scale))
        if placed_log is not None:
            placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(z, 2), "rot": rot, "scale": scale, "col": True, "tag": tag})
        return ob
    elif anchor in ("N", "S", "E", "W"):
        rot = FLOOR_ROT[anchor]
        if anchor == "N":
            target = (x0 + a * W, y1 - b)
        elif anchor == "S":
            target = (x0 + a * W, y0 + b)
        elif anchor == "W":
            target = (x0 + b, y0 + a * D)
        else:
            target = (x1 - b, y0 + a * D)
        if cbox is None:
            px = max(x0 + 0.4, min(x1 - 0.4, target[0])); py = max(y0 + 0.4, min(y1 - 0.4, target[1]))
            ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
            ob.location = (px, py, zf); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
            coll.objects.link(ob)
            if placed_log is not None:
                placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(zf, 2), "rot": rot, "scale": scale, "col": False, "tag": tag})
            return ob
        found = None
        for (dx, dy) in spiral_offsets(0.55, 5 if kind in PUZZLE_KINDS else 8):
            res = valid_floor(target[0] + dx, target[1] + dy, cbox, rot, scale)
            if res:
                found = (target[0] + dx, target[1] + dy, res[0], res[1])
                break
        if found is None:
            return None
        px, py, fp, info = found
        ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
        ob.location = (px, py, zf); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        occ.append(fp)
        wx, wy, ex, ey = info
        cboxes.append((wx, wy, zf + cbox[2] * scale, cbox[3] * scale * 2, cbox[4] * scale * 2, cbox[5] * scale))
        if placed_log is not None:
            placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(zf, 2), "rot": rot, "scale": scale, "col": True, "tag": tag})
        return ob
    elif anchor == "HIGH":
        side = wall_sides[idx % len(wall_sides)]
        c = t_to_coord(rect, side, a)
        cc = nearest_clear_coord(rect, portals, side, c, margin=1.6 if area else 0.9)
        if cc is None:
            return None
        tt = coord_to_t(rect, side, cc)
        px, py, _ = edge_wall_point(rect, side, tt, zf, inset=max(0.45, b))
        z = zf + 0.18
        rot = HIGH_ROT[side]
        ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
        ob.location = (px, py, z); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        if placed_log is not None:
            placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(z, 2), "rot": rot, "scale": scale, "col": False, "tag": tag})
        return ob
    elif anchor == "CEIL":
        if W >= D:
            px, py = x0 + a * W, cy + b
        else:
            px, py = cx + b, y0 + a * D
        px = max(x0 + 0.8, min(x1 - 0.8, px)); py = max(y0 + 0.8, min(y1 - 0.8, py))
        ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
        ob.location = (px, py, zc - 0.08); ob.rotation_euler = (0, 0, math.radians(rot_override or 0)); ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        if placed_log is not None:
            placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(zc - 0.08, 2), "rot": rot_override or 0, "scale": scale, "col": False, "tag": tag})
        return ob
    elif anchor == "WALL":
        side = pick_wall_side(kind, idx, area, wall_sides, portals, rect, zf)
        c = t_to_coord(rect, side, a)
        cc = nearest_clear_coord(rect, portals, side, c, margin=0.7 if area else 0.35)
        if cc is None:
            return None
        tt = coord_to_t(rect, side, cc)
        px, py, _ = edge_wall_point(rect, side, tt, zf, inset=0.19)
        z = zf + b
        rot = WALL_ROT[side]
        ob = bpy.data.objects.new(f"UPG_{rid}_{kind}_{idx}", mesh)
        ob.location = (px, py, z); ob.rotation_euler = (0, 0, math.radians(rot)); ob.scale = (scale, scale, scale)
        coll.objects.link(ob)
        if placed_log is not None:
            placed_log.append({"kind": kind, "x": round(px, 2), "y": round(py, 2), "z": round(z, 2), "rot": rot, "scale": scale, "col": False, "tag": tag})
        return ob
    return None


PUZZLE_KINDS = {"access_panel", "fuse_panel", "toy_display", "machine_console", "clue_board_sequence", "clue_board_symbols",
                "clue_board_gauges", "clue_board_switches", "clue_board_experiment", "valve_manifold", "pressure_gauge",
                "switchboard", "lab_console", "memory_archive", "experiment_container", "experiment_container_blue",
                "experiment_container_red", "symbol_box_red", "symbol_box_blue", "symbol_box_yellow", "symbol_box_green", "fuse_item"}

# collision boxes for the room currently being built (filled by place_plan_prop)
cboxes = []


def upgrade_lighting(scene, coll, rid, plan, chapter, rect, zf, zc, cx, cy, open_sky=False):
    ch = UP.CHAPTER[chapter]
    points = sorted([o for o in scene.objects if o.type == "LIGHT" and o.data.type == "POINT"], key=lambda o: o.name)
    info = {"existing_point_lights": len(points), "accent_light": None, "flicker": bool(plan.get("flicker")), "mood": plan.get("theme", "")}
    x0, y0, x1, y1 = rect
    room_area = max(1.0, (x1 - x0) * (y1 - y0))
    total_w = max(650.0, min(5000.0, room_area * 4.0 + room_area * (zc - zf) * 0.5))
    if open_sky:
        total_w = max(1800.0, min(4600.0, total_w))
    per_w = total_w / max(1, len(points))
    for i, ob in enumerate(points):
        if chapter == 1:
            col = ch["cool"] if rid in ("A03", "A06", "S01") else ch["warm"]
        elif chapter == 2:
            col = ch["warm"]
        elif chapter == 3:
            col = ch["warm"] if i % 2 == 0 else ch["cool"]
        else:
            col = ch["cool"] if i % 2 == 0 else ch["warm"]
        ob.data.color = col
        ob.data.energy = per_w * (0.92 + 0.12 * (i % 2))
        ob.data.use_shadow = True
        ob.data.shadow_soft_size = 0.34
        ob["tf_base_color"] = "chapter_mood"
    for ob in [o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"]:
        ob.data.energy = max(0.06, float(ob.data.energy))
        ob.data.color = (0.45, 0.6, 0.9)
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new(rid + "_UpgradeWorld")
        scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        amb = ch["ambient"]
        bg.inputs["Color"].default_value = (amb[0], amb[1], amb[2], 1.0)
        bg.inputs["Strength"].default_value = 0.85 if open_sky else 0.50
    accent = plan.get("accent")
    if accent:
        aname, rel, apower = accent
        tx, ty, tz = cx + rel[0], cy + rel[1], zf + rel[2]
        col = UP.ACCENT.get(aname, ch["warm"])
        target = Vector((tx, ty, tz))
        if len(points) < 8:
            ld = bpy.data.lights.new(f"UPG_{rid}_Accent", type="POINT")
            ld.energy = min(650.0, float(apower) * 0.75)
            ld.color = col
            ld.shadow_soft_size = 0.22
            ld.use_shadow = True
            ob = bpy.data.objects.new(f"UPG_{rid}_Accent", ld)
            ob.location = (tx, ty, tz)
            coll.objects.link(ob)
            ob["tf_flicker"] = bool(plan.get("flicker"))
            info["accent_light"] = ob.name
        elif points:
            # keep the 8-light mobile budget: repurpose the farthest existing point light
            far = max(points, key=lambda o: (o.location - target).length)
            far.location = (tx, ty, tz)
            far.data.color = col
            far.data.energy = max(float(far.data.energy), min(750.0, float(apower) * 0.90))
            far.data.shadow_soft_size = 0.22
            far["tf_flicker"] = bool(plan.get("flicker"))
            far["tf_accent"] = aname
            info["accent_light"] = far.name
            info["reused_existing"] = True
        emap = {"red": "U_em_red", "blue": "U_em_blue", "cold": "U_em_cold", "green": "U_em_green", "amber": "U_em_amber", "warm": "U_em_amber"}
        if not open_sky:
            add_small_box(coll, f"UPG_{rid}_AccentFixture", tx, ty, min(zc - 0.18, tz + 0.18), 0.55, 0.16, 0.08, emap.get(aname, "U_em_amber"))
    info["point_lights_after"] = len([o for o in scene.objects if o.type == "LIGHT" and o.data.type == "POINT"])
    return info


def frame_area_camera(scene, rec, focus=None):
    cam = scene.camera
    if cam is None or cam.type != "CAMERA":
        cam = next((o for o in scene.objects if o.type == "CAMERA"), None)
    if cam is None:
        return None
    x0, y0, x1, y1 = rec["rect_m"]
    zf = rec["floor_z"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    ent = rec.get("entry") or {}
    ex, ey = ent.get("x", cx), ent.get("y", cy - (y1 - y0) * 0.3)
    W, D, H = x1 - x0, y1 - y0, rec.get("height", 5.0)
    if rec.get("open_sky"):
        dx, dy = cx - ex, cy - ey
        ln = math.hypot(dx, dy) or 1.0
        push = 2.8
        px, py = ex + dx / ln * push, ey + dy / ln * push
        cam.location = (max(x0 + 0.9, min(x1 - 0.9, px)), max(y0 + 0.9, min(y1 - 0.9, py)), zf + 3.2)
        lens = 19.0
        target = Vector((cx, cy, zf + 2.2))
    else:
        # interior overview from a corner on the entry side, high enough for a clear view
        cands = []
        if ent.get("axis") == "x":
            side_x = x0 + 1.3 if abs(ent.get("x", x0) - x0) < abs(ent.get("x", x1) - x1) else x1 - 1.3
            cands = [(side_x, y0 + 1.5), (side_x, y1 - 1.5)]
        elif ent.get("axis") == "y":
            side_y = y0 + 1.3 if abs(ent.get("y", y0) - y0) < abs(ent.get("y", y1) - y1) else y1 - 1.3
            cands = [(x0 + 1.5, side_y), (x1 - 1.5, side_y)]
        else:
            cands = [(x0 + 1.5, y0 + 1.5), (x1 - 1.5, y1 - 1.5)]
        if W < 8 or D < 8:
            cands = [(x0 + 1.0, y0 + 1.0), (x1 - 1.0, y1 - 1.0)]
        cam_z = zf + min(4.2, max(2.25, H * 0.30))
        # choose a candidate that is not inside a tall prop
        occ = existing_occupancy(scene)
        px, py = cands[0]
        for (qx, qy) in cands:
            if not collides((qx - 0.45, qy - 0.45, qx + 0.45, qy + 0.45), occ, margin=0.05):
                px, py = qx, qy
                break
        cam.location = (px, py, cam_z)
        lens = 16.0
        target = Vector((cx, cy, zf + min(1.8, H * 0.30)))
    if focus is not None:
        target = target * 0.62 + Vector(focus) * 0.38
    cam.data.lens = lens
    cam.data.sensor_width = 36.0
    cam.data.clip_end = 600.0
    d = target - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return {"loc": [round(v, 2) for v in cam.location], "target": [round(v, 2) for v in target], "lens": lens}


# ---------------------------------------------------------------- asset library build
def build_assets():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    coll = new_collection("UpgradeKit")
    lib = UA.build_library()
    manifest = []
    for kind, ob, me, cbox, tris in lib:
        coll.objects.link(ob)
    # save source blend with the kit laid out in a grid
    kit_blend = os.path.join(OUT, "blend", "ModularAssets_upgraded.blend")
    bpy.ops.wm.save_as_mainfile(filepath=kit_blend, copy=True)
    for kind, ob, me, cbox, tris in lib:
        base = f"SMU_{kind}"
        fbx_path = os.path.join(OUT, "assets_fbx", base + ".fbx")
        export_mesh_objs(fbx_path, [ob])
        lod_tris = {1: None, 2: None}
        for lod, ratio in ((1, 0.5), (2, 0.25)):
            bpy.ops.object.select_all(action="DESELECT")
            lo = ob.copy(); lo.data = ob.data.copy(); lo.name = base + f"_LOD{lod}"
            coll.objects.link(lo)
            lo.hide_render = True
            lo.select_set(True); bpy.context.view_layer.objects.active = lo
            mod = lo.modifiers.new("Decimate", "DECIMATE"); mod.ratio = ratio; mod.use_symmetry = False
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception:
                pass
            lo.data.calc_loop_triangles()
            lod_tris[lod] = len(lo.data.loop_triangles)
            outp = os.path.join(OUT, "assets_fbx_lod", f"LOD{lod}", base + f"_LOD{lod}.fbx")
            export_mesh_objs(outp, [lo])
            mesh = lo.data
            bpy.data.objects.remove(lo, do_unlink=True)
            try:
                bpy.data.meshes.remove(mesh)
            except Exception:
                pass
        verts = [v.co for v in me.vertices]
        size = [round(max(v[i] for v in verts) - min(v[i] for v in verts), 2) for i in range(3)]
        mats = [m.name for m in me.materials if m]
        manifest.append({"asset": base, "kind": kind, "fbx": f"assets_fbx/{base}.fbx",
                         "lod1": f"assets_fbx_lod/LOD1/{base}_LOD1.fbx", "lod2": f"assets_fbx_lod/LOD2/{base}_LOD2.fbx",
                         "tris_lod0": tris, "tris_lod1": lod_tris[1], "tris_lod2": lod_tris[2],
                         "bytes": os.path.getsize(fbx_path), "size_m": size, "materials": mats,
                         "collider_boxes": [list(cbox)] if cbox else [], "category": "decor" if cbox is None else "collidable"})
    out = os.path.join(OUT, "metrics", "assets_manifest_upgraded.json")
    json.dump(manifest, open(out, "w"), indent=1)
    print(f"[assets] {len(manifest)} SMU assets, tris_total={sum(m['tris_lod0'] for m in manifest)}, {time.time()-t0:.1f}s", flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return manifest


# ---------------------------------------------------------------- area build
def build_area(aid, force=False):
    plan = UP.AREA_PLANS[aid]
    rec = AREAS[aid]
    mpath = os.path.join(OUT, "metrics", f"{aid}_upgrade.json")
    if os.path.exists(mpath) and not force:
        print("[skip]", aid, flush=True)
        return json.load(open(mpath))
    t0 = time.time()
    src = glob.glob(os.path.join(SRC_AREAS, aid + "_*.blend"))
    if not src:
        raise RuntimeError("missing source blend for " + aid)
    src = src[0]
    bpy.ops.wm.open_mainfile(filepath=src)
    rel_image_paths()
    scene = bpy.context.scene
    hide_colliders(scene)
    coll = new_collection("UPG_" + aid)
    recolor_existing_props(scene, rec["chapter"])
    base_cam = scene.camera
    rect = rec["rect_m"]; x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    zf, zc, h = rec["floor_z"], rec["floor_z"] + rec["height"], rec["height"]
    open_sky = bool(rec.get("open_sky"))
    portals = [p for p in PORTALS if p["from"] == aid or p["to"] == aid]
    occ = existing_occupancy(scene)
    zones = portal_clear_zones(rect, portals, area=True)
    lanes = lane_segments(rect, portals, area=True)
    cboxes.clear()

    bands = add_wall_bands(coll, aid, rect, zf, zc, portals, plan, open_sky=open_sky, chapter=rec["chapter"])
    floor_zone = None
    if not open_sky:
        floor_zone = add_floor_overlay(coll, aid, rect, zf, plan.get("floor", "dark_grey"), inset=0.8, alpha_w=0.72)
    stains = add_stains(coll, aid, rect, zf, open_sky=open_sky, count=4 if rec["chapter"] >= 3 else 3)
    sign_records = add_signs(coll, aid, rect, zf, portals, plan.get("signs", []))

    placed = []
    skipped = 0
    billboards = []
    bill_cell = next((s[3] for s in plan.get("signs", []) if s[0] == "BILL"), 0)
    for entry in plan.get("props", []):
        if entry[0] == "BILLBOARD":
            bb = add_billboard(coll, aid, rect, zf, entry[2], entry[3], entry[4], bill_cell, occ, zones, lanes, portals)
            if bb:
                billboards.append(bb)
            else:
                skipped += 1
            continue
    entries = [e for e in plan.get("props", []) if e[0] != "BILLBOARD"]
    entries = sorted(enumerate(entries), key=lambda t: (0 if t[1][0] in PUZZLE_KINDS else 1, t[0]))
    for ord_i, (idx, entry) in enumerate(entries):
        ob = place_plan_prop(coll, aid, ord_i, entry, rect, zf, zc, portals, occ, zones, lanes, area=True,
                             wall_sides=("N", "E", "S", "W"), placed_log=placed, tag="area")
        if ob is None:
            skipped += 1
            print(f"[warn] {aid} skipped {entry[0]} anchor={entry[1]} a={entry[2]} b={entry[3]}", flush=True)

    # simulated window light panels (cold light leaking into selected interiors)
    if aid in ("A06", "A19", "A20", "A21", "A22", "A23"):
        for wi, edge in enumerate(("E", "W") if aid in ("A06", "A19", "A20") else ("N", "E")):
            ints = clear_intervals(rect, portals, edge, margin=0.8)
            if not ints:
                continue
            a, b = max(ints, key=lambda q: q[1] - q[0])
            c = (a + b) / 2.0
            tt = coord_to_t(rect, edge, c)
            px, py, _ = edge_wall_point(rect, edge, tt, zf, inset=0.14)
            right, up = EDGE_VECS[edge]
            add_quad(coll, f"UPG_{aid}_WindowGlow_{wi}", (px, py, zf + min(2.95, h - 0.7)), right, up, 1.7, 1.15,
                     UA.get_mat("U_em_cold"))
            # frame bars
            if edge in ("N", "S"):
                add_small_box(coll, f"UPG_{aid}_WindowFrame_{wi}_V", px, py + (0.02 if edge == "N" else -0.02),
                              zf + min(2.95, h - 0.7), 0.06, 0.05, 1.25, "U_steel_dark")
                add_small_box(coll, f"UPG_{aid}_WindowFrame_{wi}_H", px, py + (0.02 if edge == "N" else -0.02),
                              zf + min(2.95, h - 0.7), 1.8, 0.05, 0.06, "U_steel_dark")
            else:
                add_small_box(coll, f"UPG_{aid}_WindowFrame_{wi}_V", px + (0.02 if edge == "E" else -0.02), py,
                              zf + min(2.95, h - 0.7), 0.05, 0.06, 1.25, "U_steel_dark")
                add_small_box(coll, f"UPG_{aid}_WindowFrame_{wi}_H", px + (0.02 if edge == "E" else -0.02), py,
                              zf + min(2.95, h - 0.7), 0.05, 1.8, 0.06, "U_steel_dark")

    light_info = upgrade_lighting(scene, coll, aid, plan, rec["chapter"], rect, zf, zc, cx, cy, open_sky=open_sky)

    # puzzle focus: actual centroid of placed required objects per puzzle in this area
    puzzle_focus = {}
    for pz in UP.PUZZLES:
        locs = pz.get("locations") or [pz]
        for loc in locs:
            if loc["area"] != aid:
                continue
            pts = []
            for req in loc.get("required", []):
                for po in coll.objects:
                    if po.type == "MESH" and po.name.startswith(f"UPG_{aid}_{req}_"):
                        pts.append(po.location + Vector((0, 0, 0.4)))
            if pts:
                v = sum(pts, Vector((0, 0, 0))) / len(pts)
                puzzle_focus[pz["id"]] = [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    focus = next(iter(puzzle_focus.values()), None)
    cam_info = frame_area_camera(scene, rec, focus)

    # collision for new floor props only
    col_ob = None
    if cboxes:
        col_ob = create_collision_obj(coll, f"COL_{aid}_upgrade", cboxes)
        col_ob.hide_render = True

    # exports
    src_base = os.path.splitext(os.path.basename(src))[0]
    blend_path = os.path.join(OUT, "blend", "areas", src_base + ".blend")
    preview_path = os.path.join(OUT, "previews", "areas", f"{aid}_{rec['style'].title()}_upgraded.png")
    fbx_path = os.path.join(OUT, "fbx", "areas", src_base + "_upgraded.fbx")
    col_path = os.path.join(OUT, "fbx", "collision", f"COL_{aid}_upgrade.fbx")
    upgrade_objs = [o for o in coll.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    total_objs = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    up_tris = tri_count(upgrade_objs)
    total_tris = tri_count(total_objs)
    up_names = {o.name for o in coll.objects}
    base_tris = tri_count([o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_") and o.name not in up_names])
    col_tris = tri_count([col_ob]) if col_ob else 0
    used_mats = sorted({m.name for o in upgrade_objs for m in o.data.materials if m})
    if not NO_EXPORT:
        export_visual_fbx(fbx_path, scene)
        if col_ob is not None:
            export_mesh_objs(col_path, [col_ob])
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    m = {"id": aid, "name": rec["name"], "chapter": rec["chapter"], "style": rec["style"], "theme": plan["theme"],
         "story": plan["story"], "palette": {"band": plan.get("band"), "stripe": plan.get("stripe"), "floor": plan.get("floor")},
         "upgrade_objects": len(upgrade_objs), "upgrade_tris": up_tris, "base_tris": base_tris, "total_tris": total_tris,
         "base_objects": len([o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]) - len(upgrade_objs),
         "colliders_added": len(cboxes), "collision_tris_added": col_tris, "materials": used_mats, "material_count": len(used_mats),
         "signs": len(sign_records), "placed_count": len(placed), "skipped": skipped, "billboards": billboards,
         "bands": len(bands), "stains": len(stains), "lights": light_info, "camera": cam_info, "puzzle_focus": puzzle_focus,
         "flicker": bool(plan.get("flicker")), "fbx": os.path.relpath(fbx_path, OUT) if not NO_EXPORT else None,
         "blend": os.path.relpath(blend_path, OUT), "preview": os.path.relpath(preview_path, OUT),
         "collision_fbx": os.path.relpath(col_path, OUT) if (col_ob is not None and not NO_EXPORT) else None,
         "build_s": round(time.time() - t0, 1)}
    json.dump(m, open(mpath, "w"), indent=1)
    json.dump({"id": aid, "theme": plan["theme"], "placed": placed, "billboards": billboards, "signs": sign_records,
               "band_names": [o.name for o in bands], "stain_names": [o.name for o in stains]},
              open(os.path.join(OUT, "placement", f"placements_{aid}.json"), "w"), indent=1)
    print(f"[area] {aid} placed={len(placed)} skipped={skipped} up_tris={up_tris} total_tris={total_tris} lights={light_info['point_lights_after']} t={m['build_s']}s", flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return m


# ---------------------------------------------------------------- connector build
def add_corridor_lights(coll, cid, rec, plan, chapter):
    ch = UP.CHAPTER[chapter]
    accent = UP.ACCENT.get(plan.get("accent", "warm"), ch["warm"])
    rect = rec["rect_m"]; x0, y0, x1, y1 = rect
    zf, zc = rec["z_floor"], rec["z_ceil"]
    W, D = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    specs = []
    if cid == "ELEV":
        for i, z in enumerate((zf + 2.0, zf + 8.0, zf + 13.0)):
            specs.append((f"UPG_L_{cid}_{i}", (cx, cy, z), 44.0 if i == 0 else 28.0, accent if i != 1 else ch["warm"], i == 0))
    elif cid == "C12":
        for i, x in enumerate((-240.0, -233.0, -226.0)):
            t = (x + 241.0) / 16.0
            specs.append((f"UPG_L_{cid}_{i}", (x, 116.0, -9.0 + t * 9.0 + 2.15), 58.0 if i != 1 else 36.0,
                          accent if i == 1 else ch["warm"], i == 0))
    else:
        long_x = W >= D
        if long_x:
            p0 = (x0 + W * 0.22, cy, min(zc - 0.35, zf + 2.8))
            p1 = (x0 + W * 0.55, cy, min(zc - 0.35, zf + 2.8))
            p2 = (x0 + W * 0.82, cy, min(zc - 0.35, zf + 2.6))
        else:
            p0 = (cx, y0 + D * 0.22, min(zc - 0.35, zf + 2.8))
            p1 = (cx, y0 + D * 0.55, min(zc - 0.35, zf + 2.8))
            p2 = (cx, y0 + D * 0.82, min(zc - 0.35, zf + 2.6))
        specs = [(f"UPG_L_{cid}_0", p0, 60.0, ch["warm"], True),
                 (f"UPG_L_{cid}_1", p1, 44.0, accent, False),
                 (f"UPG_L_{cid}_2", p2, 52.0, ch["cool"] if chapter >= 3 else ch["warm"], False)]
    names = []
    for nm, loc, energy, col, shadow in specs:
        ld = bpy.data.lights.new(nm, type="POINT")
        ld.energy = energy; ld.color = col; ld.shadow_soft_size = 0.24; ld.use_shadow = shadow
        ob = bpy.data.objects.new(nm, ld); ob.location = loc; coll.objects.link(ob)
        ob["tf_flicker"] = bool(plan.get("flicker")) and nm.endswith("_1")
        names.append(nm)
    # visible accent fixture on a clear wall span for normal corridors
    if cid not in ("ELEV", "C12"):
        edge = "N" if W >= D else "W"
        ints = clear_intervals(rect, [p for p in PORTALS if cid in (p["from"], p["to"])], edge, margin=0.6)
        if ints:
            a, b = ints[0]
            c = (a + b) / 2.0
            tt = coord_to_t(rect, edge, c)
            px, py, _ = edge_wall_point(rect, edge, tt, zf, inset=0.15)
            z = min(zc - 0.35, zf + 2.85)
            add_small_box(coll, f"UPG_{cid}_AccentHousing", px, py, z, 0.5, 0.14, 0.22, "U_steel_dark")
            right, up = EDGE_VECS[edge]
            add_quad(coll, f"UPG_{cid}_AccentGlow", (px, py, z), right, up, 0.38, 0.12, UA.get_mat("U_em_amber" if plan.get("accent") == "warm" else "U_em_red" if plan.get("accent") == "red" else "U_em_cold"))
    return names


def build_connectors(ch, force=False):
    mpath = os.path.join(OUT, "metrics", f"CH{ch}_connectors_upgrade.json")
    if os.path.exists(mpath) and not force:
        print("[skip] CH%d connectors" % ch, flush=True)
        return json.load(open(mpath))
    t0 = time.time()
    src = os.path.join(SRC_CONN, f"CH{ch}_Connectors.blend")
    if not os.path.exists(src):
        raise RuntimeError("missing connector blend " + src)
    bpy.ops.wm.open_mainfile(filepath=src)
    rel_image_paths()
    scene = bpy.context.scene
    hide_colliders(scene)
    coll = new_collection(f"UPG_CH{ch}")
    recolor_existing_props(scene, ch)
    cboxes.clear()
    placed_all = {}
    rooms = []
    cids = [cid for cid in CORRIDORS if CONN_CHAPTER.get(cid) == ch]
    sids = [sid for sid in SECRETS if CONN_CHAPTER.get(sid) == ch]
    only_room = bool(ONLY) and (f"CH{ch}" not in ONLY)
    for cid in cids:
        if only_room and cid not in ONLY:
            continue
        rec = CORRIDORS[cid]; plan = UP.CORRIDOR_PLANS[cid]
        rect = rec["rect_m"]; x0, y0, x1, y1 = rect
        zf, zc = rec["z_floor"], rec["z_ceil"]
        W, D = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        portals = [p for p in PORTALS if p["from"] == cid or p["to"] == cid]
        occ = existing_occupancy(scene)
        zones = portal_clear_zones(rect, portals, area=False)
        lanes = lane_segments(rect, portals, area=False)
        wall_sides = ("N", "S") if W >= D else ("W", "E")
        # floor finish overlay + hazard edge strips
        if cid not in ("C12", "ELEV"):
            add_quad(coll, f"UPG_{cid}_FloorFinish", (cx, cy, zf + 0.006), (1, 0, 0), (0, 1, 0),
                     W - 0.55, D - 0.55, UA.get_mat("U_color_trim"), trim_uv(plan.get("floor", "dark_grey")))
            long_x = W >= D
            for k, pos in enumerate((0.25, 0.75)):
                if long_x:
                    add_quad(coll, f"UPG_{cid}_HazardEnd_{k}", (x0 + W * pos, cy, zf + 0.012), (1, 0, 0), (0, 1, 0),
                             0.34, D - 0.9, UA.get_mat("U_color_trim"), trim_uv("warning_yellow"))
                else:
                    add_quad(coll, f"UPG_{cid}_HazardEnd_{k}", (cx, y0 + D * pos, zf + 0.012), (1, 0, 0), (0, 1, 0),
                             W - 0.9, 0.34, UA.get_mat("U_color_trim"), trim_uv("warning_yellow"))
        bands = add_wall_bands(coll, cid, rect, zf, zc, portals, plan, open_sky=False, chapter=ch)
        stains = [] if cid == "ELEV" else add_stains(coll, cid, rect, zf, open_sky=False, count=2 if cid != "C12" else 3)
        signs = add_signs(coll, cid, rect, zf, portals, plan.get("signs", []))
        placed = []
        skipped = 0
        for ord_i, entry in enumerate(plan.get("props", [])):
            if cid == "C12" and entry[1] in ("WALL", "HIGH", "CEIL"):
                pass
            ob = place_plan_prop(coll, cid, ord_i, entry, rect, zf, zc, portals, occ, zones, lanes, area=False,
                                 wall_sides=wall_sides, placed_log=placed, tag=cid)
            if ob is None:
                skipped += 1
                print(f"[warn] {cid} skipped {entry[0]}", flush=True)
        # shaft specials: long corner cables and two emergency lights
        if cid == "ELEV":
            mb = UA.MB()
            for sx, sy in ((x0 + 0.35, y0 + 0.35), (x1 - 0.35, y1 - 0.35), (x0 + 0.5, y1 - 0.5)):
                mb.tube((sx, sy, zf + 0.2), (sx, sy, zc - 0.2), 0.045, "U_rubber", 6)
            mb.tube((x0 + 0.35, y0 + 0.35, zc - 1.0), (cx, cy, zf + 3.0), 0.04, "U_rust_orange", 6)
            me = mb.finalize("UPG_ELEV_ShaftCables")
            ob = bpy.data.objects.new("UPG_ELEV_ShaftCables", me); ob.location = (0, 0, 0); coll.objects.link(ob)
            for k, z in enumerate((zf + 5.0, zf + 11.0)):
                mesh_e, _ = UA.get_asset("emergency_light")
                em = bpy.data.objects.new(f"UPG_ELEV_EmergencyLight_{k}", mesh_e)
                em.location = (x0 + 0.19, cy, z); em.rotation_euler = (0, 0, math.radians(270)); coll.objects.link(em)
        light_names = add_corridor_lights(coll, cid, rec, plan, ch)
        placed_all[cid] = {"placed": placed, "signs": signs, "skipped": skipped, "theme": plan["theme"], "lights": light_names}
        rooms.append({"id": cid, "name": rec["name"], "type": "corridor", "theme": plan["theme"], "band": plan.get("band"),
                      "stripe": plan.get("stripe"), "floor": plan.get("floor"), "placed": len(placed), "skipped": skipped,
                      "signs": len(signs), "lights": len(light_names), "flicker": bool(plan.get("flicker")), "rect": rect,
                      "z_floor": zf, "z_ceil": zc})

    for sid in sids:
        if only_room and sid not in ONLY:
            continue
        rec = SECRETS[sid]; plan = UP.SECRET_PLANS[sid]
        rect = rec["rect_m"]; x0, y0, x1, y1 = rect
        zf, zc = rec["z_floor"], rec["z_floor"] + rec["height"]
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        portals = [p for p in PORTALS if p["from"] == sid or p["to"] == sid]
        occ = existing_occupancy(scene)
        zones = portal_clear_zones(rect, portals, area=True, hidden_radius=1.0)
        lanes = []
        for p in portals:
            if p["axis"] == "x":
                lanes.append((p["plane_m"], p["center_m"], cx, cy))
            elif p["axis"] == "y":
                lanes.append((p["center_m"], p["plane_m"], cx, cy))
        add_wall_bands(coll, sid, rect, zf, zc, portals, plan, open_sky=False, chapter=ch)
        add_floor_overlay(coll, sid, rect, zf, plan.get("floor", "dark_grey"), inset=0.45, alpha_w=0.82)
        stains = add_stains(coll, sid, rect, zf, open_sky=False, count=2)
        signs = add_signs(coll, sid, rect, zf, portals, plan.get("signs", []))
        placed = []
        skipped = 0
        entries = sorted(enumerate(plan.get("props", [])), key=lambda t: (0 if t[1][0] == "hidden_document" else 1, t[0]))
        for ord_i, (idx, entry) in enumerate(entries):
            ob = place_plan_prop(coll, sid, ord_i, entry, rect, zf, zc, portals, occ, zones, lanes, area=True,
                                 wall_sides=("N", "E", "S", "W"), placed_log=placed, tag=sid)
            if ob is None:
                skipped += 1
                print(f"[warn] {sid} skipped {entry[0]}", flush=True)
        # dedicated key and accent lights
        accent = UP.ACCENT.get(plan.get("accent", "warm"), (1.0, 0.84, 0.64))
        focal_rel = plan.get("focal", [0, 0, 0.8])
        fx, fy, fz = cx + focal_rel[0], cy + focal_rel[1], zf + focal_rel[2]
        area_m2 = max(16.0, (x1 - x0) * (y1 - y0))
        key_e = max(110.0, min(320.0, area_m2 * 1.20))
        specs = [(f"UPG_L_{sid}_Key", (cx, cy - min(1.2, (y1 - y0) * 0.15), min(zc - 0.3, zf + 2.65)), key_e, (1.0, 0.9, 0.74), True),
                 (f"UPG_L_{sid}_Accent", (fx, fy, min(zc - 0.3, zf + 2.1)), key_e * 0.55, accent, False)]
        ln = []
        for nm, loc, energy, col, sh in specs:
            ld = bpy.data.lights.new(nm, type="POINT"); ld.energy = energy; ld.color = col; ld.shadow_soft_size = 0.26; ld.use_shadow = sh
            ob = bpy.data.objects.new(nm, ld); ob.location = loc; coll.objects.link(ob); ln.append(nm)
        add_small_box(coll, f"UPG_{sid}_KeyFixture", cx, cy - min(1.2, (y1 - y0) * 0.15), min(zc - 0.18, zf + 2.75), 0.5, 0.16, 0.07,
                      "U_em_red" if plan.get("accent") == "red" else "U_em_cold")
        focal_world = [round(fx, 2), round(fy, 2), round(fz, 2)]
        placed_all[sid] = {"placed": placed, "signs": signs, "skipped": skipped, "theme": plan["theme"], "lights": ln, "focal": focal_world}
        rooms.append({"id": sid, "name": rec["name"], "type": "secret", "theme": plan["theme"], "reason": plan["reason"],
                      "story": plan["story"], "band": plan.get("band"), "stripe": plan.get("stripe"), "floor": plan.get("floor"),
                      "placed": len(placed), "skipped": skipped, "signs": len(signs), "lights": len(ln),
                      "flicker": bool(plan.get("flicker")), "rect": rect, "z_floor": zf, "z_ceil": zc,
                      "focal": focal_world, "parent_area": rec["parent_area"], "portal": next((p for p in portals if p["kind"] == "hidden"), None)})

    col_ob = None
    if cboxes:
        col_ob = create_collision_obj(coll, f"COL_CH{ch}_upgrade", cboxes)
        col_ob.hide_render = True
    blend_path = os.path.join(OUT, "blend", "connectors", f"CH{ch}_Connectors_upgraded.blend")
    fbx_path = os.path.join(OUT, "fbx", "connectors", f"CH{ch}_Connectors_upgraded.fbx")
    col_path = os.path.join(OUT, "fbx", "collision", f"COL_CH{ch}_upgrade.fbx")
    upgrade_objs = [o for o in coll.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    total_objs = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("COL_")]
    if not NO_EXPORT:
        export_visual_fbx(fbx_path, scene)
        if col_ob is not None:
            export_mesh_objs(col_path, [col_ob])
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    m = {"chapter": ch, "rooms": rooms, "upgrade_objects": len(upgrade_objs), "upgrade_tris": tri_count(upgrade_objs),
         "total_tris": tri_count(total_objs), "colliders_added": len(cboxes), "collision_tris_added": tri_count([col_ob]) if col_ob else 0,
         "materials": sorted({m.name for o in upgrade_objs for m in o.data.materials if m}),
         "fbx": os.path.relpath(fbx_path, OUT) if not NO_EXPORT else None, "blend": os.path.relpath(blend_path, OUT),
         "collision_fbx": os.path.relpath(col_path, OUT) if (col_ob is not None and not NO_EXPORT) else None,
         "build_s": round(time.time() - t0, 1)}
    json.dump(m, open(mpath, "w"), indent=1)
    json.dump({"chapter": ch, "rooms": placed_all}, open(os.path.join(OUT, "placement", f"placements_CH{ch}.json"), "w"), indent=1)
    print(f"[connectors] CH{ch} rooms={len(rooms)} up_tris={m['upgrade_tris']} total_tris={m['total_tris']} t={m['build_s']}s", flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return m


# ---------------------------------------------------------------- main
def main():
    ensure_dirs()
    print(f"[upgrade] what={WHAT} only={sorted(ONLY)} force={FORCE}", flush=True)
    if WHAT in ("all", "assets"):
        build_assets()
    if WHAT in ("all", "areas"):
        for aid in AREAS:
            if ONLY and aid not in ONLY and ("CH%d" % AREAS[aid]["chapter"]) not in ONLY:
                continue
            build_area(aid, force=FORCE)
    if WHAT in ("all", "connectors"):
        for ch in (1, 2, 3, 4):
            if ONLY and (f"CH{ch}" not in ONLY) and not any(i in ONLY and CONN_CHAPTER.get(i) == ch for i in ONLY):
                continue
            build_connectors(ch, force=FORCE)
    print("[upgrade] ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
