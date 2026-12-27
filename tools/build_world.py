"""Build THE FORGOTTEN world greybox in Blender 4.2 (headless, resumable).

Usage:
  blender -b -P build_world.py -- --layout layout/world_layout.json --out exports [--only A01,A02] [--force] [--no-render]
Writes per-area .blend, FBX, collision FBX and metrics JSON. Progress is saved after each area.
"""
import bpy, bmesh, json, math, os, sys, time, random
from mathutils import Matrix, Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assets_lib as AL

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default
LAYOUT = arg("--layout", os.path.join(HERE, "..", "layout", "world_layout.json"))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "..", "exports")))
ONLY = arg("--only", "")
FORCE = bool(arg("--force", False))
NO_RENDER = bool(arg("--no-render", False))
os.environ.setdefault("TF_TEX_DIR", os.path.abspath(os.path.join(HERE, "..", "textures")))

WALL_T = 0.25
DOOR_FRAME_T = 0.34
LAYOUT_DATA = json.load(open(LAYOUT))
AREAS = {a["id"]: a for a in LAYOUT_DATA["areas"]}
CORRIDORS = {c["id"]: c for c in LAYOUT_DATA["corridors"]}
SECRETS = {s["id"]: s for s in LAYOUT_DATA["secret_rooms"]}
PORTALS = LAYOUT_DATA["portals"]
AREAS_BY_UF = {}

# ---------------------------------------------------------------- blender helpers
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    return sc

def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c

def box_mesh(name, cx, cy, cz, sx, sy, sz, mat_idx, uv_scale=0.5):
    bm = bmesh.new()
    AL._box(bm, cx, cy, cz, sx, sy, sz, mat_idx)
    bm.normal_update()
    ml = bm.faces.layers.int.get("mat")
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.material_index = f[ml] if ml else 0
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 0: u, v = c.y, c.z
            elif ax == 1: u, v = c.x, c.z
            else: u, v = c.x, c.y
            l[uv].uv = (u * uv_scale, v * uv_scale)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in AL.MAT_ORDER:
        me.materials.append(AL.get_material(m))
    ob = bpy.data.objects.new(name, me)
    return ob

def add_box_obj(coll, name, cx, cy, cz, sx, sy, sz, mat, collide=True, col_boxes=None):
    ob = box_mesh(name, cx, cy, cz, sx, sy, sz, mat)
    coll.objects.link(ob)
    if collide and col_boxes is not None:
        col_boxes.append((cx, cy, cz, sx, sy, sz))
    return ob

def inst_prop(coll, kind, x, y, z, rot_deg, scale, col_boxes=None, name=None):
    me, cbox = AL.get_prop(kind)
    ob = bpy.data.objects.new(name or ("SM_%s" % kind), me)
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot_deg))
    ob.scale = (scale, scale, scale)
    coll.objects.link(ob)
    if col_boxes is not None:
        cx, cy, cz, sx, sy, sz = cbox
        cx *= scale; cy *= scale; cz *= scale; sx *= scale; sy *= scale; sz *= scale
        if kind == "pillar":
            pass
        r = math.radians(rot_deg)
        # world position of collider centre
        wx = x + cx * math.cos(r) - cy * math.sin(r)
        wy = y + cx * math.sin(r) + cy * math.cos(r)
        # AABB of rotated footprint
        ex = abs(sx * math.cos(r)) + abs(sy * math.sin(r))
        ey = abs(sx * math.sin(r)) + abs(sy * math.cos(r))
        col_boxes.append((wx, wy, z + cz, ex, ey, sz))
    return ob

# ---------------------------------------------------------------- wall building
def edge_openings(rect, portals, edge):
    """Return openings on one edge of rect. edge in ('W','E','S','N')."""
    x0, y0, x1, y1 = rect
    out = []
    for p in portals:
        ax, plane, center, z, w, h = p["axis"], p["plane_m"], p["center_m"], p["z_m"], p["width_m"], p["height_m"]
        if ax == "z":
            continue
        if edge == "W" and ax == "x" and abs(plane - x0) < 0.01: out.append((center - w / 2, center + w / 2, z, z + h, p["id"]))
        if edge == "E" and ax == "x" and abs(plane - x1) < 0.01: out.append((center - w / 2, center + w / 2, z, z + h, p["id"]))
        if edge == "S" and ax == "y" and abs(plane - y0) < 0.01: out.append((center - w / 2, center + w / 2, z, z + h, p["id"]))
        if edge == "N" and ax == "y" and abs(plane - y1) < 0.01: out.append((center - w / 2, center + w / 2, z, z + h, p["id"]))
    return sorted(out)

def build_walls(coll, prefix, rect, z_floor, z_ceil, portals, mat_wall, mat_frame, col_boxes, frames=True):
    """Build 4 perimeter walls with door openings + frames. Returns count of boxes."""
    x0, y0, x1, y1 = rect
    t = WALL_T
    nbox = 0
    for edge in ("W", "E", "S", "N"):
        ops = edge_openings(rect, portals, edge)
        horiz = edge in ("S", "N")  # wall runs along X
        lo, hi = (x0, x1) if horiz else (y0, y1)
        fixed = {"S": y0, "N": y1, "W": x0, "E": x1}[edge]
        cur = lo
        def wall_seg(a, b, zb, zt, suffix=""):
            nonlocal nbox
            if b - a < 0.02 or zt - zb < 0.02:
                return
            if horiz:
                add_box_obj(coll, f"{prefix}_W_{edge}{suffix}_{nbox}", (a + b) / 2, fixed, (zb + zt) / 2, b - a, t, zt - zb, mat_wall, True, col_boxes)
            else:
                add_box_obj(coll, f"{prefix}_W_{edge}{suffix}_{nbox}", fixed, (a + b) / 2, (zb + zt) / 2, t, b - a, zt - zb, mat_wall, True, col_boxes)
            nbox += 1
        for (oa, ob, odz0, odz1, pid) in ops:
            wall_seg(cur, oa, z_floor, z_ceil)
            # below opening (stairwell doors) and lintel above
            wall_seg(oa, ob, z_floor, odz0, "_below")
            wall_seg(oa, ob, odz1, z_ceil, "_lintel")
            if frames:
                ft = DOOR_FRAME_T
                top = min(odz1 + 0.18, z_ceil)
                if horiz:
                    add_box_obj(coll, f"{prefix}_DF_{pid}_L", oa - 0.06, fixed, (odz0 + top) / 2, 0.12, ft, top - odz0, mat_frame)
                    add_box_obj(coll, f"{prefix}_DF_{pid}_R", ob + 0.06, fixed, (odz0 + top) / 2, 0.12, ft, top - odz0, mat_frame)
                    add_box_obj(coll, f"{prefix}_DF_{pid}_T", (oa + ob) / 2, fixed, top, ob - oa + 0.24, ft, 0.16, mat_frame)
                else:
                    add_box_obj(coll, f"{prefix}_DF_{pid}_L", fixed, oa - 0.06, (odz0 + top) / 2, ft, 0.12, top - odz0, mat_frame)
                    add_box_obj(coll, f"{prefix}_DF_{pid}_R", fixed, ob + 0.06, (odz0 + top) / 2, ft, 0.12, top - odz0, mat_frame)
                    add_box_obj(coll, f"{prefix}_DF_{pid}_T", fixed, (oa + ob) / 2, top, ft, ob - oa + 0.24, 0.16, mat_frame)
            cur = ob
        wall_seg(cur, hi, z_floor, z_ceil)
    return nbox

M_CONCRETE, M_METAL, M_RUST, M_TILE, M_CARPET, M_RUBBER, M_WET, M_NATURE, M_HAZARD, M_WOOD, M_WATER, M_GLASS, M_EMISSIVE = range(13)
SETS = {
    "concrete": (M_CONCRETE, M_CONCRETE, M_CONCRETE),
    "tile": (M_TILE, M_TILE, M_CONCRETE),
    "metal": (M_METAL, M_METAL, M_METAL),
    "carpet": (M_CONCRETE, M_CARPET, M_CONCRETE),
    "rubber": (M_CONCRETE, M_RUBBER, M_CONCRETE),
    "wet": (M_WET, M_WET, M_CONCRETE),
    "nature": (M_NATURE, M_NATURE, M_NATURE),
}

def full_reset():
    AL.ASSET_CACHE.clear()
    return reset_scene()

def build_floor_ceil(coll, prefix, rect, z_floor, z_ceil, mat_floor, mat_ceil, col_boxes, open_sky=False, hole=None, ceil_box=True):
    x0, y0, x1, y1 = rect
    ex = WALL_T / 2  # extend under walls so no gaps
    if hole is None:
        add_box_obj(coll, prefix + "_Floor", (x0 + x1) / 2, (y0 + y1) / 2, z_floor - 0.15, (x1 - x0) + 2 * ex, (y1 - y0) + 2 * ex, 0.3, mat_floor, True, col_boxes)
    else:
        hx0, hy0, hx1, hy1 = hole
        xs = [x0 - ex, hx0, hx1, x1 + ex]
        ys = [y0 - ex, hy0, hy1, y1 + ex]
        # 4 slabs around hole
        add_box_obj(coll, prefix + "_Floor_W", (xs[0] + xs[1]) / 2, (ys[0] + ys[3]) / 2, z_floor - 0.15, xs[1] - xs[0], ys[3] - ys[0], 0.3, mat_floor, True, col_boxes)
        add_box_obj(coll, prefix + "_Floor_E", (xs[2] + xs[3]) / 2, (ys[0] + ys[3]) / 2, z_floor - 0.15, xs[3] - xs[2], ys[3] - ys[0], 0.3, mat_floor, True, col_boxes)
        add_box_obj(coll, prefix + "_Floor_S", (xs[1] + xs[2]) / 2, (ys[0] + ys[1]) / 2, z_floor - 0.15, xs[2] - xs[1], ys[1] - ys[0], 0.3, mat_floor, True, col_boxes)
        add_box_obj(coll, prefix + "_Floor_N", (xs[1] + xs[2]) / 2, (ys[2] + ys[3]) / 2, z_floor - 0.15, xs[2] - xs[1], ys[3] - ys[2], 0.3, mat_floor, True, col_boxes)
    if not open_sky and ceil_box:
        add_box_obj(coll, prefix + "_Ceil", (x0 + x1) / 2, (y0 + y1) / 2, z_ceil + 0.12, (x1 - x0) + 2 * ex, (y1 - y0) + 2 * ex, 0.24, mat_ceil, True, col_boxes)

def build_beams(coll, prefix, rect, z_ceil, mat, col_boxes, spacing=6.0):
    x0, y0, x1, y1 = rect
    W, D = x1 - x0, y1 - y0
    n = 0
    if D >= W:
        y = y0 + spacing
        while y < y1 - 1.0:
            add_box_obj(coll, f"{prefix}_Beam_{n}", (x0 + x1) / 2, y, z_ceil - 0.24, W - 0.1, 0.28, 0.48, mat)
            n += 1; y += spacing
    else:
        x = x0 + spacing
        while x < x1 - 1.0:
            add_box_obj(coll, f"{prefix}_Beam_{n}", x, (y0 + y1) / 2, z_ceil - 0.24, 0.28, D - 0.1, 0.48, mat)
            n += 1; x += spacing
    return n

def build_pillars(coll, prefix, area, portals, col_boxes):
    """Grid pillars for large halls; keeps door lanes and the Core centre clear."""
    x0, y0, x1, y1 = area["rect_m"]
    W, D, h = x1 - x0, y1 - y0, area["height"]
    PILLAR_STYLES = {"dock", "assembly", "packaging", "warehouse", "arena", "workshop", "power",
                     "pipes", "water", "flooded", "storage", "chambers", "core"}
    if W * D < 600 or area.get("open_sky") or area["style"] not in PILLAR_STYLES:
        return 0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    lane = None
    for p in portals:
        if p["to"] == area["id"]:
            lane = (p["gap_m"][0], p["gap_m"][1])
            break
    gates = []
    for p in portals:
        if p["id"] in area.get("doors", []):
            gx, gy = p["gap_m"][0], p["gap_m"][1]
            gates.append((gx, gy))
    n, sp = 0, 8.0
    xs = [cx + i * sp for i in range(-3, 4) if x0 + 3.2 < cx + i * sp < x1 - 3.2]
    ys = [cy + i * sp for i in range(-4, 5) if y0 + 3.2 < cy + i * sp < y1 - 3.2]
    if area["id"] == "A24":
        xs = [cx - 10, cx + 10]; ys = [cy - 10, cy, cy + 10]
    if area["id"] == "A08":
        xs = [cx - 16, cx, cx + 16]; ys = [cy - 10, cy + 10]
    for px in xs:
        for py in ys:
            if area["id"] == "A24" and abs(px - cx) < 6 and abs(py - cy) < 6:
                continue
            if any(math.hypot(px - gx, py - gy) < 3.6 for gx, gy in gates):
                continue
            if lane is not None:
                # keep the entry -> centre sightline free of pillars
                lx, ly = cx - lane[0], cy - lane[1]
                l2 = lx * lx + ly * ly or 1.0
                t = max(0.0, min(1.0, ((px - lane[0]) * lx + (py - lane[1]) * ly) / l2))
                if math.hypot(px - (lane[0] + t * lx), py - (lane[1] + t * ly)) < 3.2:
                    continue
            sc = max(0.2, (h - 0.15) / 4.0)
            inst_prop(coll, "pillar", px, py, area["floor_z"], 0, sc, col_boxes, name=f"{prefix}_Pillar_{n}")
            n += 1
    return n

def add_detail_pass(coll, prefix, rect, zf, zc, style, mat_wall, col_boxes):
    """Low-cost architectural detail pass: baseboards, ceiling coves, ducts, vents."""
    x0, y0, x1, y1 = rect
    W, D = x1 - x0, y1 - y0
    h = zc - zf
    # baseboard + ceiling cove around perimeter (decorative, no collision)
    t = 0.08
    # south/north
    for fy in (y0 + 0.04, y1 - 0.04):
        add_box_obj(coll, f"{prefix}_Base_S" if fy < (y0 + y1) / 2 else f"{prefix}_Base_N", (x0 + x1) / 2, fy, zf + 0.06, W - 0.1, t, 0.12, mat_wall, False, None)
        add_box_obj(coll, f"{prefix}_Cove_S" if fy < (y0 + y1) / 2 else f"{prefix}_Cove_N", (x0 + x1) / 2, fy, zc - 0.06, W - 0.1, t, 0.12, M_METAL, False, None)
    for fx in (x0 + 0.04, x1 - 0.04):
        add_box_obj(coll, f"{prefix}_Base_W" if fx < (x0 + x1) / 2 else f"{prefix}_Base_E", fx, (y0 + y1) / 2, zf + 0.06, t, D - 0.1, 0.12, mat_wall, False, None)
        add_box_obj(coll, f"{prefix}_Cove_W" if fx < (x0 + x1) / 2 else f"{prefix}_Cove_E", fx, (y0 + y1) / 2, zc - 0.06, t, D - 0.1, 0.12, M_METAL, False, None)
    industrial = style in ("assembly", "packaging", "warehouse", "workshop", "power", "pipes", "water", "flooded", "storage", "research", "chambers", "medical", "archive", "control", "core", "dock")
    if industrial:
        # ceiling ducts
        n = max(1, int(W // 8))
        for i in range(n):
            add_box_obj(coll, f"{prefix}_Duct_{i}", x0 + (i + 0.5) * (W / n), (y0 + y1) / 2 + (D * 0.15 if i % 2 == 0 else -D * 0.15), zc - 0.45, W / n * 0.6, 0.5, 0.35, M_METAL, False, None)
        # wall vents
        for i in range(2):
            add_box_obj(coll, f"{prefix}_Vent_{i}", x0 + 0.02 if i == 0 else x1 - 0.02, y0 + (i + 1) * D / 3, zf + h * 0.55, 0.08, 0.7, 0.35, M_METAL, False, None)
    if style in ("research", "chambers", "control", "core", "power"):
        # cable trays along two walls
        for fy in (y0 + 0.6, y1 - 0.6):
            add_box_obj(coll, f"{prefix}_Cable_{fy}", (x0 + x1) / 2, fy, zc - 0.85, W - 1.2, 0.35, 0.08, M_METAL, False, None)
    if style in ("power", "pipes", "water", "core"):
        # floor gratings / platforms
        add_box_obj(coll, f"{prefix}_Grate", (x0 + x1) / 2, (y0 + y1) / 2 + D * 0.18, zf + 0.02, W * 0.35, D * 0.12, 0.04, M_METAL, False, None)
    return None

def add_lights(coll, area):
    zf = area["floor_z"]
    for i, L in enumerate(area.get("lights", [])):
        wx = area["center_m"][0] + L["x"]
        wy = area["center_m"][1] + L["y"]
        ld = bpy.data.lights.new(f"{area['id']}_Light_{i}", type="POINT")
        ld.energy = L.get("power_w", 450) * (0.9 if area.get("open_sky") else 1.3)
        ld.color = L.get("color", [1.0, 0.86, 0.68])
        ld.shadow_soft_size = 0.25
        ld.use_shadow = True
        if area["style"] in ("forest", "parking"):
            ld.use_shadow = False
        ob = bpy.data.objects.new(f"L_{area['id']}_{i}", ld)
        ob.location = (wx, wy, zf + L["z"])
        coll.objects.link(ob)
        if not area.get("open_sky"):
            # visible emissive lamp fixture above each light so the source reads in renders
            fx = box_mesh(f"{area['id']}_Fixture_{i}", wx, wy, zf + L["z"] + 0.12, 0.8, 0.22, 0.08, M_EMISSIVE)
            fx.data.materials.clear()
            fx.data.materials.append(AL.get_material("emissive"))
            coll.objects.link(fx)
    if area.get("open_sky"):
        sd = bpy.data.lights.new(f"{area['id']}_Moon", type="SUN")
        sd.energy = 0.05; sd.color = (0.50, 0.62, 0.9); sd.angle = 0.06
        so = bpy.data.objects.new(f"L_{area['id']}_Moon", sd)
        so.rotation_euler = (math.radians(52), 0, math.radians(35))
        coll.objects.link(so)

def set_world(scene, area):
    w = bpy.data.worlds.new(area["id"] + "_World")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    amb = area.get("ambient_rgb", [0.05, 0.06, 0.07])
    bg.inputs["Color"].default_value = (amb[0], amb[1], amb[2], 1.0)
    bg.inputs["Strength"].default_value = 0.35 if area.get("open_sky") else 0.45
    scene.world = w

def add_camera(scene, area, rect, z_floor, z_ceil):
    x0, y0, x1, y1 = rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    e = area.get("entry") or {}
    ex, ey = e.get("x", cx), e.get("y", cy - (y1 - y0) * 0.3)
    # push camera 3.0 m inside from the entry toward the centre
    dx, dy = cx - ex, cy - ey
    ln = math.hypot(dx, dy) or 1.0
    px = ex + dx / ln * min(2.2, ln * 0.2)
    py = ey + dy / ln * min(2.2, ln * 0.2)
    cam = bpy.data.cameras.new("PreviewCam")
    cam.lens = 18.0
    cam.sensor_width = 36.0
    cam.clip_end = 400.0
    ob = bpy.data.objects.new("PreviewCam", cam)
    ob.location = (px, py, z_floor + 1.7)
    target = Vector((cx, cy, z_floor + min(1.6, area.get("height", 5) * 0.32)))
    d = target - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    scene.camera = ob
    return ob

def tri_count(objs):
    n = 0
    for ob in objs:
        if ob.type == "MESH":
            me = ob.data
            me.calc_loop_triangles()
            n += len(me.loop_triangles)
    return n

def make_collision_obj(coll, prefix, col_boxes):
    bm = bmesh.new()
    for (cx, cy, cz, sx, sy, sz) in col_boxes:
        AL._box(bm, cx, cy, cz, max(sx, 0.02), max(sy, 0.02), max(sz, 0.02), 0)
    bm.normal_update()
    me = bpy.data.meshes.new("COL_" + prefix)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("COL_" + prefix, me)
    coll.objects.link(ob)
    return ob

CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
    "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
    "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
    "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
    "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}

def export_fbx_mesh_objs(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in objs if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0, axis_forward="-Z", axis_up="Y",
        bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, path_mode="AUTO", embed_textures=False)

# ---------------------------------------------------------------- area builder
def build_area(a, scene):
    t0 = time.time()
    aid = a["id"]
    coll = new_collection(f"{aid}_{a['style'].title()}")
    col_boxes = []
    rect = a["rect_m"]; x0, y0, x1, y1 = rect
    zf, zc, h, style = a["floor_z"], a["floor_z"] + a["height"], a["height"], a["style"]
    mat_wall, mat_floor, mat_ceil = SETS[a["material_set"]]
    myp = [p for p in PORTALS if p["from"] == aid or p["to"] == aid]
    hole = (-395, 114, -389, 122) if aid == "A17" else None
    build_floor_ceil(coll, aid, rect, zf, zc, mat_floor, mat_ceil, col_boxes, open_sky=a.get("open_sky", False), hole=hole)
    if not a.get("open_sky"):
        build_walls(coll, aid, rect, zf, zc, myp, mat_wall, M_METAL, col_boxes)
    else:
        # open-sky areas still get low boundary kerbs + fences on the built edges
        if style == "forest":
            for sx in (x0 + 0.5, x1 - 0.5):
                add_box_obj(coll, f"{aid}_Kerb_{sx}", sx, (y0 + y1) / 2, zf + 0.12, 0.4, (y1 - y0), 0.24, M_NATURE, True, col_boxes)
            # fences along road beside trees are props; add road edge strips
            for sx in (-4.6, 4.6):
                add_box_obj(coll, f"{aid}_RoadEdge_{sx}", sx, (y0 + y1) / 2, zf + 0.02, 0.25, (y1 - y0) - 8, 0.04, M_WET)
        else:
            fence_rect_edges(coll, aid, rect, zf, col_boxes, gates=[(p["gap_m"][0], p["gap_m"][1]) for p in myp])
    if a["height"] >= 6 and not a.get("open_sky") and style not in ("pipes",):
        build_beams(coll, aid, rect, zc, M_METAL if a["material_set"] == "metal" else M_CONCRETE, col_boxes,
                    spacing=6.0 if a["height"] >= 9 else 8.0)
    npillars = build_pillars(coll, aid, a, myp, col_boxes)
    add_detail_pass(coll, aid, rect, zf, zc, style, mat_wall, col_boxes)
    cx, cy = a["center_m"][0], a["center_m"][1]
    for i, p in enumerate(a["props"]):
        inst_prop(coll, p["type"], cx + p["x"], cy + p["y"], zf + p.get("z", 0.0), p.get("rot", 0), p.get("scale", 1.0), col_boxes)
    # water plane for flooded tunnels
    if style == "flooded":
        add_box_obj(coll, aid + "_Water", cx, cy, zf + 0.24, (x1 - x0) - 0.6, (y1 - y0) - 0.6, 0.05, M_WATER)
    add_lights(coll, a)
    set_world(scene, a)
    cam = add_camera(scene, a, rect, zf, zc)
    col_ob = make_collision_obj(coll, aid, col_boxes)
    # ---- exports
    fbx_path = os.path.join(OUT, "fbx", "areas", f"{aid}_{a['style'].title()}.fbx")
    col_path = os.path.join(OUT, "fbx", "collision", f"COL_{aid}.fbx")
    blend_path = os.path.join(OUT, "blend", "areas", f"{aid}_{a['style'].title()}.blend")
    render_path = os.path.join(OUT, "renders", f"{aid}_{a['style'].title()}.png")
    export_fbx_mesh_objs(list(coll.objects), fbx_path)
    export_fbx_mesh_objs([col_ob], col_path)
    # metrics (before render so render time is separate)
    visual_objs = [o for o in coll.objects if o.type == "MESH" and o is not col_ob]
    tris = tri_count(visual_objs)
    col_tris = tri_count([col_ob])
    used_mats = sorted({AL.MAT_ORDER[f.material_index] for o in visual_objs for f in o.data.polygons})
    # ---- render preview
    render_ms = 0
    if not NO_RENDER:
        r0 = time.time()
        setup_render(scene, render_path)
        render_ms = int((time.time() - r0) * 1000)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
    m = {"id": aid, "name": a["name"], "chapter": a["chapter"], "style": style,
         "tris": tris, "collision_tris": col_tris, "collision_boxes": len(col_boxes), "objects": len(visual_objs),
         "pillars": npillars, "props": len(a["props"]), "lights": len(a.get("lights", [])),
         "materials": used_mats, "material_count": len(used_mats),
         "fbx_bytes": os.path.getsize(fbx_path), "collision_fbx_bytes": os.path.getsize(col_path),
         "blend_bytes": os.path.getsize(blend_path), "render_ms": render_ms,
         "render_exists": os.path.exists(render_path), "build_s": round(time.time() - t0, 1)}
    os.makedirs(os.path.join(OUT, "metrics"), exist_ok=True)
    json.dump(m, open(os.path.join(OUT, "metrics", f"{aid}.json"), "w"), indent=1)
    return m

def fence_rect_edges(coll, prefix, rect, zf, col_boxes, gates=()):
    """Fence perimeter for the open parking lot, leaving door zones open."""
    x0, y0, x1, y1 = rect
    n = 0
    for (ax0, ay0, ax1, ay1) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        ln = math.hypot(ax1 - ax0, ay1 - ay0)
        segs = max(1, int(round(ln / 4.0)))
        for i in range(segs):
            t0_, t1_ = i / segs, (i + 1) / segs
            px = ax0 + (ax1 - ax0) * (t0_ + t1_) / 2
            py = ay0 + (ay1 - ay0) * (t0_ + t1_) / 2
            if any(math.hypot(px - gx, py - gy) < 3.0 for gx, gy in gates):
                continue
            ang = math.degrees(math.atan2(ay1 - ay0, ax1 - ax0))
            inst_prop(coll, "fence", px, py, zf, ang, ln / segs / 4.0, col_boxes, f"{prefix}_Fence_{n}")
            n += 1
    return n

def setup_render(scene, path, res=(800, 450), samples=12):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 1
    scene.cycles.use_adaptive_sampling = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Filmic" if "Filmic" in [v.name for v in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25
    scene.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------- asset library export
def export_asset_library():
    full_reset()
    scene = bpy.context.scene
    coll = new_collection("ModularAssets")
    kinds = sorted({p["type"] for a in LAYOUT_DATA["areas"] for p in a["props"]} | {"elevator_car", "pillar", "core_reactor", "fence"})
    cols = max(1, int(math.ceil(math.sqrt(len(kinds)))))
    manifest = []
    for i, kind in enumerate(kinds):
        me, cbox = AL.get_prop(kind)
        ob = bpy.data.objects.new("SM_" + kind, me)
        ob.location = ((i % cols) * 5.0, (i // cols) * 5.0, 0)
        coll.objects.link(ob)
        p = os.path.join(OUT, "assets_fbx", f"SM_{kind}.fbx")
        export_fbx_mesh_objs([ob], p)
        me.calc_loop_triangles()
        manifest.append({"asset": "SM_" + kind, "fbx": f"assets_fbx/SM_{kind}.fbx", "tris": len(me.loop_triangles),
                         "bytes": os.path.getsize(p), "collider_boxes": [list(cbox)], "size_m": [round(cbox[3] * 2, 2), round(cbox[4] * 2, 2), round(cbox[5] * 2, 2)]})
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", "ModularAssets.blend"), copy=True)
    json.dump(manifest, open(os.path.join(OUT, "metrics", "assets_manifest.json"), "w"), indent=1)
    return manifest

# ---------------------------------------------------------------- main
def main():
    for sub in ("fbx/areas", "fbx/collision", "fbx/connectors", "blend/areas", "blend/connectors", "metrics", "renders", "assets_fbx"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    only = set(x.strip() for x in ONLY.split(",")) if ONLY else None
    if not only or "ASSETS" in only:
        if FORCE or not os.path.exists(os.path.join(OUT, "metrics", "assets_manifest.json")):
            export_asset_library()
    summary = []
    for a in LAYOUT_DATA["areas"]:
        aid = a["id"]
        if only and aid not in only and ("CH%d" % a["chapter"]) not in only:
            continue
        mp = os.path.join(OUT, "metrics", f"{aid}.json")
        if os.path.exists(mp) and not FORCE:
            print("[skip]", aid)
            continue
        full_reset()
        scene = bpy.context.scene
        m = build_area(a, scene)
        summary.append(m)
        print("[area]", aid, a["name"], "tris=", m["tris"], "col=", m["collision_tris"], "render_ms=", m["render_ms"], flush=True)
    # connectors per chapter
    for ch in (1, 2, 3, 4):
        if only and ("CH%d" % ch) not in only and not any(x in AREAS and AREAS[x]["chapter"] == ch for x in only):
            continue
        mp = os.path.join(OUT, "metrics", f"CH{ch}_connectors.json")
        if os.path.exists(mp) and not FORCE:
            continue
        full_reset()
        scene = bpy.context.scene
        items = [("corridor", CORRIDORS[cid]) for cid, c in CONN_CHAPTER.items() if c == ch and cid in CORRIDORS] \
              + [("secret", SECRETS[sid]) for sid, c in CONN_CHAPTER.items() if c == ch and sid in SECRETS]
        coll = new_collection(f"CH{ch}_Connectors")
        col_boxes = []
        for kind, rec in items:
            cid = rec["id"]
            rect = [rec["x0"], rec["y0"], rec["x1"], rec["y1"]]
            zf = rec["z_floor"]
            if kind == "corridor":
                zc = rec["z_ceil"]
                myp = [p for p in PORTALS if p["from"] == cid or p["to"] == cid]
                mat_wall, mat_floor, mat_ceil = (M_CONCRETE, M_CONCRETE, M_CONCRETE)
                if cid == "C12":
                    mat_wall = M_CONCRETE
                if cid in ("C16", "C15", "C14"):
                    mat_floor = M_WET if cid == "C16" else M_METAL
                if cid in ("ELEV", "PELEV", "C18", "C13", "C16"):
                    mat_wall = M_METAL
                build_floor_ceil(coll, cid, rect, zf, zc, mat_floor, mat_ceil, col_boxes)
                build_walls(coll, cid, rect, zf, zc, myp, mat_wall, M_METAL, col_boxes)
                x0, y0, x1, y1 = rect
                W, D = x1 - x0, y1 - y0
                if rec["kind"] == "corridor" and (zc - zf) >= 4.0:
                    long_x = W >= D
                    n = int((W if long_x else D) // 6)
                    for i in range(n):
                        if long_x:
                            ob = inst_prop(coll, "pipe_run", x0 + 3 + i * 6, (y0 + y1) / 2 + (0.6 if D > 4 else 0), 0, 0, 1.0, None, f"{cid}_Pipe_{i}")
                        else:
                            ob = inst_prop(coll, "pipe_run", (x0 + x1) / 2 - (0.6 if W > 4 else 0), y0 + 3 + i * 6, 0, 90, 1.0, None, f"{cid}_Pipe_{i}")
                        ob.location.z = zc - 0.72
                    add_box_obj(coll, cid + "_Strip", (x0 + x1) / 2, (y0 + y1) / 2, zf + 0.012, (W - 0.6) if long_x else 0.5, 0.5 if long_x else (D - 0.6), 0.02, M_HAZARD)
                if cid == "C16":
                    add_box_obj(coll, cid + "_Water", (x0 + x1) / 2, (y0 + y1) / 2, zf + 0.22, W - 0.5, D - 0.5, 0.06, M_WATER)
                if cid == "C12":
                    add_box_obj(coll, "C12_TopLanding", -223.0, 116.0, -0.15, 4.0, 10.0, 0.3, M_CONCRETE, True, col_boxes)
                    steps = 16; run = 16.0 / steps; rise = 9.0 / steps
                    for i in range(steps):
                        sx0 = -241 + i * run
                        hh = (i + 1) * rise
                        add_box_obj(coll, f"C12_Step_{i:02d}", sx0 + run / 2, 116.0, -9 + hh / 2, run + 0.02, 5.0, hh, M_CONCRETE, True, col_boxes)
                    for nm, ry in (("C12_Rail_A", 118.6), ("C12_Rail_B", 113.4)):
                        add_box_obj(coll, nm, -233.0, ry, -2.75, 16.2, 0.07, 0.07, M_HAZARD)
                        bpy.data.objects[nm].rotation_euler = (0, math.atan2(-9.0, 16.0), 0)
                    for i, (tx, tz) in enumerate(((-241.0, -9.0), (-233.0, -4.5), (-225.0, 0.0))):
                        for ry in (118.6, 113.4):
                            add_box_obj(coll, f"C12_Post_{i}_{'A' if ry > 116 else 'B'}", tx, ry, tz + 0.55, 0.07, 0.07, 1.1, M_METAL)
            else:
                zc = zf + rec["height"]
                myp = [p for p in PORTALS if p["from"] == cid or p["to"] == cid]
                build_floor_ceil(coll, cid, rect, zf, zc, M_CONCRETE, M_CONCRETE, col_boxes)
                build_walls(coll, cid, rect, zf, zc, myp, M_CONCRETE, M_METAL, col_boxes)
                cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
                rng = random.Random(sum(ord(ch) for ch in cid))
                kinds = ["crate", "barrel", "cabinet", "crate"]
                for i in range(4):
                    inst_prop(coll, kinds[i], cx + rng.uniform(-2, 2), cy - 1.5 + rng.uniform(-1.5, 1.5), zf, rng.choice([0, 90, 180, 270]), 1.0, col_boxes, f"{cid}_Prop_{i}")
                inst_prop(coll, "sign", cx, cy + 1.5, zf, 0, 1.0, col_boxes, f"{cid}_Sign")
        col_ob = make_collision_obj(coll, f"CH{ch}_Connectors", col_boxes)
        fbx_path = os.path.join(OUT, "fbx", "connectors", f"CH{ch}_Connectors.fbx")
        col_path = os.path.join(OUT, "fbx", "collision", f"COL_CH{ch}_Connectors.fbx")
        blend_path = os.path.join(OUT, "blend", "connectors", f"CH{ch}_Connectors.blend")
        export_fbx_mesh_objs(list(coll.objects), fbx_path)
        export_fbx_mesh_objs([col_ob], col_path)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path, copy=True)
        visual = [o for o in coll.objects if o.type == "MESH" and o is not col_ob]
        m = {"chapter": ch, "connectors": [r["id"] for _, r in items], "tris": tri_count(visual),
             "collision_tris": tri_count([col_ob]), "collision_boxes": len(col_boxes), "objects": len(visual),
             "fbx_bytes": os.path.getsize(fbx_path), "collision_fbx_bytes": os.path.getsize(col_path),
             "blend_bytes": os.path.getsize(blend_path)}
        json.dump(m, open(mp, "w"), indent=1)
        print("[connectors] CH%d" % ch, "tris=", m["tris"], flush=True)
    print("ALL_DONE")

if __name__ == "__main__":
    main()
