"""Render the upgraded THE FORGOTTEN gallery (previews under exports/upgraded/previews).

Usage (from project root, headless Blender):
  blender -b -P tools/render_upgraded_gallery.py -- --what all
  blender -b -P tools/render_upgraded_gallery.py -- --what areas --only A03,A05 --force
  blender -b -P tools/render_upgraded_gallery.py -- --what corridors,secrets --samples 6
Existing PNGs are skipped unless --force is given, so every stage is resumable.
"""
import bpy, json, math, os, sys, glob
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import upgrade_plans as UP

UPG = os.path.join(ROOT, "exports", "upgraded")
B_AREA = os.path.join(UPG, "blend", "areas")
B_CONN = os.path.join(UPG, "blend", "connectors")
METRICS = os.path.join(UPG, "metrics")
OUT = os.path.join(UPG, "previews")
TEX = os.path.join(ROOT, "textures")
TEX_UPG = os.path.join(TEX, "upgraded")
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))

AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRIDORS = {c["id"]: c for c in LAYOUT["corridors"]}
SECRETS = {s["id"]: s for s in LAYOUT["secret_rooms"]}
PORTALS = LAYOUT["portals"]

AREA_FILE = {}
for _p in glob.glob(os.path.join(B_AREA, "A*.blend")):
    _base = os.path.basename(_p)
    if _base.endswith(".blend1"):
        continue
    AREA_FILE[_base.split("_")[0]] = _p
CONN_FILE = {ch: os.path.join(B_CONN, f"CH{ch}_Connectors_upgraded.blend") for ch in (1, 2, 3, 4)}

CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}

AREA_METRICS = {}
for _p in glob.glob(os.path.join(METRICS, "A*_upgrade.json")):
    _m = json.load(open(_p))
    AREA_METRICS[_m["id"]] = _m

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def argval(name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            return argv[i + 1]
        return True
    return default


WHAT = str(argval("--what", "all"))
WHAT_SET = set(WHAT.split(","))
ONLY = set(str(argval("--only", "")).split(",")) - {""}
FORCE = bool(argval("--force", False))
SAMPLES = int(argval("--samples", 8))

ASPECT = 16.0 / 9.0
RES = (800, 450)
RES_WORLD = (960, 540)


def safe_name(s):
    return "".join(c if (c.isalnum() or c in "_") else "_" for c in s.replace(" ", "_")).strip("_")


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bg_set(scene, color=(0.05, 0.055, 0.07), strength=0.5):
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("GalleryWorld")
        scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
        bg.inputs["Strength"].default_value = strength


def setup_render(scene, path, samples=8, res=RES, exposure=-0.22):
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
    try:
        scene.cycles.adaptive_threshold = 0.03
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 80
    try:
        scene.view_settings.view_transform = "Filmic"
    except Exception:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)


def do_render(scene, path, samples=8, res=RES, exposure=-0.22, force=None):
    if os.path.exists(path) and not (FORCE if force is None else force):
        print("[skip]", path, flush=True)
        return False
    setup_render(scene, path, samples=samples, res=res, exposure=exposure)
    print("[render]", path, flush=True)
    bpy.ops.render.render(write_still=True)
    print("[done]", path, flush=True)
    return True


def fix_images():
    up_files = {os.path.basename(p) for p in glob.glob(os.path.join(TEX_UPG, "*"))}
    for img in bpy.data.images:
        if img.source != "FILE":
            continue
        base = os.path.basename(img.filepath)
        cand = os.path.join(TEX_UPG, base) if base in up_files else os.path.join(TEX, base)
        if os.path.exists(cand):
            img.filepath = cand


def hide_colliders(scene):
    for ob in scene.objects:
        if ob.name.startswith("COL_"):
            ob.hide_render = True


def add_light(scene, name, kind, loc, energy, color=(1.0, 0.86, 0.68), radius=0.3, direction=None, angle=0.12):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "POINT":
        ld.shadow_soft_size = radius
    if kind == "SUN":
        ld.angle = angle
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    if direction is not None:
        ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    return ob


def make_cam(scene, loc, target, lens=17.0, ortho_scale=None, clip_end=5000.0):
    cd = bpy.data.cameras.new("UpgGalleryCam")
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = clip_end
    ob = bpy.data.objects.new("UpgGalleryCam", cd)
    ob.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    scene.camera = ob
    return ob


def append_blend(scene, path, skip_cams=True):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for ob in dst.objects:
        if ob is None:
            continue
        if skip_cams and ob.type == "CAMERA":
            continue
        scene.collection.objects.link(ob)


# ---------------------------------------------------------------- areas
def render_area(aid, force=None):
    rec = AREAS[aid]
    fp = AREA_FILE.get(aid)
    if not fp:
        print("[error] missing blend for", aid, flush=True)
        return
    path = os.path.join(OUT, "areas", f"{aid}_{safe_name(rec['name'])}_interior.png")
    if os.path.exists(path) and not (FORCE if force is None else force):
        print("[skip]", path, flush=True)
        return
    bpy.ops.wm.open_mainfile(filepath=fp)
    scene = bpy.context.scene
    fix_images()
    hide_colliders(scene)
    if scene.camera is None:
        cam = AREA_METRICS[aid]["camera"]
        make_cam(scene, cam["loc"], cam["target"], lens=cam.get("lens", 16.0))
    exposure = -0.22
    # a few large halls read too dark with only their room lights; add a soft camera-side fill
    if aid in ("A04", "A08", "A09", "A10", "A13", "A14", "A18"):
        cam_ob = scene.camera
        if cam_ob is not None:
            fwd = cam_ob.matrix_world.to_quaternion() @ Vector((0, 0, -1))
            fl = cam_ob.matrix_world.translation + fwd * 1.6 + Vector((0, 0, 0.7))
            add_light(scene, "GalleryFill", "POINT", tuple(fl), 70.0, (1.0, 0.86, 0.70), 0.6)
        exposure = 0.12
    if rec.get("open_sky"):
        # exterior areas: lift the night scene with cold moonlight so shapes read clearly
        w = scene.world
        if w and w.use_nodes:
            bg = w.node_tree.nodes.get("Background")
            if bg:
                bg.inputs["Strength"].default_value = 1.8
        add_light(scene, "GalleryMoon", "SUN", (0, 0, 40), 2.0, color=(0.55, 0.64, 0.9),
                  direction=(0.35, 0.25, -1.0), angle=0.4)
        exposure = -0.05
    do_render(scene, path, samples=SAMPLES, res=RES, exposure=exposure)
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- corridors / secrets
def corridor_long_x(cid, rec):
    for p in PORTALS:
        if (p["from"] == cid or p["to"] == cid) and p["axis"] in ("x", "y"):
            return p["axis"] == "x"
    return (rec["x1"] - rec["x0"]) > (rec["y1"] - rec["y0"])


def add_portal_spill(scene, cid, rec, chapter):
    x0, y0, x1, y1 = rec["rect_m"]
    zf, zc = rec["z_floor"], rec["z_ceil"]
    for j, p in enumerate([p for p in PORTALS if p["from"] == cid or p["to"] == cid]):
        if p["axis"] not in ("x", "y"):
            continue
        if p["axis"] == "y":
            loc = (p["center_m"], p["plane_m"] - 0.9 * (1 if p["plane_m"] == y1 else -1), min(zc - 0.35, zf + 2.6))
        else:
            loc = (p["plane_m"] - 0.9 * (1 if p["plane_m"] == x1 else -1), p["center_m"], min(zc - 0.35, zf + 2.6))
        add_light(scene, f"GL_{cid}_spill_{j}", "POINT", loc, 26.0, (1.0, 0.86, 0.68), 0.3)


def render_corridor(cid, force=None):
    rec = CORRIDORS[cid]
    ch = CONN_CHAPTER[cid]
    path = os.path.join(OUT, "corridors", f"{cid}_{safe_name(rec['name'])}_interior.png")
    if os.path.exists(path) and not (FORCE if force is None else force):
        print("[skip]", path, flush=True)
        return
    reset()
    scene = bpy.context.scene
    append_blend(scene, CONN_FILE[ch])
    fix_images()
    hide_colliders(scene)
    bg_set(scene, (0.05, 0.055, 0.07), 0.42)
    add_portal_spill(scene, cid, rec, ch)
    x0, y0, x1, y1 = rec["rect_m"]
    zf, zc = rec["z_floor"], rec["z_ceil"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    W, D = x1 - x0, y1 - y0
    if cid == "ELEV":
        loc = (cx, cy, zf + 1.9)
        target = (cx, cy, zc - 1.0)
        lens = 14.0
    elif cid == "C12":
        loc = (-242.2, 116.0, zf + 1.65)
        target = (-225.0, 116.0, 0.4)
        lens = 18.0
    elif cid == "PELEV":
        loc = (cx, y0 + 1.0, zf + 1.65)
        target = (cx, y1 - 0.5, zf + 1.45)
        lens = 16.0
    else:
        if corridor_long_x(cid, rec):
            loc = (x0 + 1.0, cy, zf + 1.65)
            target = (x1 - 0.6, cy, zf + min(1.55, (zc - zf) * 0.38))
        else:
            loc = (cx, y0 + 1.0, zf + 1.65)
            target = (cx, y1 - 0.6, zf + min(1.55, (zc - zf) * 0.38))
        lens = 17.0
    make_cam(scene, loc, target, lens=lens)
    do_render(scene, path, samples=SAMPLES, res=RES, exposure=-0.15)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_secret(sid, force=None):
    rec = SECRETS[sid]
    ch = CONN_CHAPTER[sid]
    path = os.path.join(OUT, "secrets", f"{sid}_{safe_name(rec['name'])}_interior.png")
    if os.path.exists(path) and not (FORCE if force is None else force):
        print("[skip]", path, flush=True)
        return
    reset()
    scene = bpy.context.scene
    append_blend(scene, CONN_FILE[ch])
    fix_images()
    hide_colliders(scene)
    bg_set(scene, (0.045, 0.05, 0.07), 0.45)
    x0, y0, x1, y1 = rec["rect_m"]
    zf, h = rec["z_floor"], rec["height"]
    zc = zf + h
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    W, D = x1 - x0, y1 - y0
    # focal point from the placement file when present (centroid of required props)
    fx, fy, fz = cx, cy, zf + 0.95
    pl = os.path.join(UPG, "placement", f"placements_CH{ch}.json")
    if os.path.exists(pl):
        try:
            foc = json.load(open(pl))["rooms"][sid].get("focal")
            if foc:
                fx, fy, fz = foc
        except Exception:
            pass
    target_z = min(zc - 0.45, max(zf + 0.8, fz + 0.15))
    aim = (fx, fy, target_z)
    dmax = max(1.9, 0.55 * min(W, D))
    dists = tuple(d for d in (dmax, dmax * 0.85, 1.9, 1.45) if d >= 1.3)
    o, t = pick_room_camera(scene, rec["rect_m"], aim, zf, zc, dists=dists, min_margin=0.52,
                            lens_half_w=0.5, aim_half_h=0.35)
    make_cam(scene, o, t, lens=15.0)
    do_render(scene, path, samples=SAMPLES, res=RES, exposure=-0.10)
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---------------------------------------------------------------- puzzles
def line_clear(scene, o, t, ignore_colliders=True):
    """True when the segment o->t is not blocked by rendered geometry (colliders ignored)."""
    dg = bpy.context.evaluated_depsgraph_get()
    d = t - o
    ln = d.length
    if ln < 1e-4:
        return False
    d = d.normalized()
    start = o.copy()
    remain = ln
    for _ in range(8):
        hit, loc, nrm, idx, obj, mat = scene.ray_cast(dg, start, d)
        if not hit:
            return True
        dist = (loc - start).length
        if dist > remain + 0.01:
            return True
        if remain - dist < 0.4:
            # the ray reached the target surface: count it as visible
            return True
        if ignore_colliders and obj is not None and (obj.name.startswith("COL_") or obj.hide_render):
            start = loc + d * 0.03
            remain -= dist + 0.03
            if remain <= 0.05:
                return True
            continue
        return False
    return False


def cam_clear(scene, o, clearance=0.5):
    """Reject camera spots that are inside or touching geometry."""
    for ang in range(0, 360, 45):
        d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.0))
        start = o.copy()
        ok = True
        for _ in range(4):
            hit, loc, nrm, idx, obj, mat = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), start, d)
            if not hit:
                break
            dist = (loc - start).length
            if obj is not None and (obj.name.startswith("COL_") or obj.hide_render) and dist < clearance + 0.5:
                start = loc + d * 0.03
                continue
            if dist < clearance:
                ok = False
            break
        if not ok:
            return False
    return True


def pick_room_camera(scene, rect, aim, zf, zc, dists=(3.0, 2.5, 3.5, 2.0), min_margin=0.5, lens_half_w=0.62, aim_half_h=0.42):
    """Pick an interior camera with free space around it and a clear view of the focus."""
    x0, y0, x1, y1 = rect
    fx, fy, fz = aim
    t = Vector((fx, fy, fz))
    pz = zf + min(1.66, (zc - zf) * 0.55)
    best = None
    for dist in dists:
        for k in range(16):
            ang = math.radians(k * 22.5 + 11.25)
            px = fx + math.cos(ang) * dist
            py = fy + math.sin(ang) * dist
            if not (x0 + min_margin < px < x1 - min_margin and y0 + min_margin < py < y1 - min_margin):
                continue
            o = Vector((px, py, pz))
            if (t - o).length < 0.55:
                continue
            if not cam_clear(scene, o, 0.5):
                continue
            fwd = (t - o).normalized()
            right = fwd.cross(Vector((0, 0, 1)))
            if right.length < 1e-4:
                continue
            right.normalize()
            up = Vector((0, 0, 1))
            targets = [t,
                       t + right * lens_half_w, t - right * lens_half_w,
                       t + up * aim_half_h, t - up * (aim_half_h * 1.15)]
            score = 0
            for q in targets:
                if line_clear(scene, o, q):
                    score += 10
            # prefer a full clear view, then the closest comfortable distance
            if not line_clear(scene, o, t):
                continue
            total = score * 10 - dist
            if best is None or total > best[0]:
                best = (total, o.copy(), t.copy())
        if best is not None and best[0] >= 400:
            break
    if best is None:
        o = Vector((x0 + min_margin + 0.15, y0 + min_margin + 0.15, pz))
        return o, t
    return best[1], best[2]


def pick_puzzle_camera(scene, rect, aim, zf, zc, front_deg=None):
    """Frame the puzzle cluster from the front side of its interaction prop."""
    if front_deg is None:
        return pick_room_camera(scene, rect, aim, zf, zc, dists=(4.0, 3.4, 2.8, 2.3), min_margin=0.5)
    x0, y0, x1, y1 = rect
    fx, fy, fz = aim
    t = Vector((fx, fy, fz))
    pz = zf + min(1.66, (zc - zf) * 0.55)
    best = None
    for dist in (4.0, 3.4, 2.8, 2.3):
        for off in (0, -18, 18, -36, 36, -54, 54, -72, 72):
            ang = math.radians(front_deg + off)
            px = fx + math.cos(ang) * dist
            py = fy + math.sin(ang) * dist
            if not (x0 + 0.5 < px < x1 - 0.5 and y0 + 0.5 < py < y1 - 0.5):
                continue
            o = Vector((px, py, pz))
            if (t - o).length < 0.6 or not cam_clear(scene, o, 0.5):
                continue
            if not line_clear(scene, o, t):
                continue
            fwd = (t - o).normalized()
            right = fwd.cross(Vector((0, 0, 1)))
            if right.length < 1e-4:
                continue
            right.normalize()
            up = Vector((0, 0, 1))
            targets = [t, t + right * 0.7, t - right * 0.7, t + up * 0.45, t - up * 0.5,
                       t + right * 1.15, t - right * 1.15]
            score = sum(10 for q in targets if line_clear(scene, o, q))
            total = score * 10 - dist - abs(off) * 0.05
            if best is None or total > best[0]:
                best = (total, o.copy(), t.copy())
        if best is not None and best[0] >= 690:
            break
    if best is None:
        return pick_room_camera(scene, rect, aim, zf, zc, dists=(4.0, 3.4, 2.8, 2.3), min_margin=0.5)
    return best[1], best[2]


def puzzle_locations(pz):
    if "locations" in pz:
        return pz["locations"]
    return [{"area": pz["area"], "role": "", "required": pz.get("required", [])}]


def render_puzzle_location(pz, loc, out_path, force=None):
    aid = loc["area"]
    fp = AREA_FILE.get(aid)
    if not fp:
        print("[error] missing blend for puzzle area", aid, flush=True)
        return
    if os.path.exists(out_path) and not (FORCE if force is None else force):
        print("[skip]", out_path, flush=True)
        return
    bpy.ops.wm.open_mainfile(filepath=fp)
    scene = bpy.context.scene
    fix_images()
    hide_colliders(scene)
    # puzzle previews isolate the puzzle setup: hide legacy furniture that can block the view
    for ob in scene.objects:
        if ob.type == "MESH" and ob.name.startswith("SM_"):
            ob.hide_render = True
    rec = AREAS[aid]
    x0, y0, x1, y1 = rec["rect_m"]
    zf = rec["floor_z"]
    zc = zf + rec["height"]
    focus = AREA_METRICS[aid].get("puzzle_focus", {}).get(pz["id"])
    if not focus:
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rel = pz.get("anchor_rel", [0, 0])
        focus = [cx + rel[0], cy + rel[1], zf + 0.9]
    aim_z = min(zf + 1.25, max(zf + 0.9, focus[2] + 0.35))
    aim = (focus[0], focus[1], aim_z)
    # camera comes from the front of the interaction prop (looked up in the placement log)
    front_deg = None
    pl = os.path.join(UPG, "placement", f"placements_{aid}.json")
    if os.path.exists(pl) and loc.get("required"):
        placed = json.load(open(pl)).get("placed", [])
        inter = next((e for e in placed if e["kind"] == loc["required"][0]), None)
        if inter is not None:
            r = math.radians(inter.get("rot", 0))
            front_deg = math.degrees(math.atan2(-math.cos(r), math.sin(r)))
    o, t = pick_puzzle_camera(scene, rec["rect_m"], aim, zf, zc, front_deg=front_deg)
    if (t - o).length < 2.9 and inter is not None:
        # tight room / clutter: frame the interaction prop itself from its front side
        aim2 = (inter["x"], inter["y"], zf + 0.95)
        o2, t2 = pick_puzzle_camera(scene, rec["rect_m"], aim2, zf, zc, front_deg=front_deg)
        if (t2 - o2).length > (t - o).length:
            o, t = o2, t2
    print(f"[cam] {pz['id']} {aid} front={front_deg} cam={[round(v, 2) for v in o]} aim={[round(v, 2) for v in t]}", flush=True)
    make_cam(scene, o, t, lens=20.0)
    # add a soft camera-side fill so the puzzle reads clearly
    mid = o.lerp(t, 0.25)
    add_light(scene, "PZ_Fill", "POINT", (mid.x, mid.y, min(zc - 0.3, zf + 2.25)), 26.0, (0.9, 0.94, 1.0), 0.35)
    do_render(scene, out_path, samples=SAMPLES, res=RES, exposure=-0.16)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_puzzle(pz, force=None):
    pid = pz["id"]
    locs = puzzle_locations(pz)
    if len(locs) == 1:
        out = os.path.join(OUT, "puzzles", f"{pid}_{safe_name(pz['name'])}.png")
        render_puzzle_location(pz, locs[0], out, force=force)
    else:
        for loc in locs:
            out = os.path.join(OUT, "puzzles", f"{pid}_{loc['area']}_{safe_name(loc.get('role', loc['area']))}.png")
            render_puzzle_location(pz, loc, out, force=force)


# ---------------------------------------------------------------- world overviews
def hide_for_overview(scene, hide_ceil=True):
    for ob in scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
        if ob.type == "MESH":
            n = ob.name
            if n.startswith("COL_"):
                ob.hide_render = True
            elif hide_ceil and any(k in n for k in ("_Ceil", "_Cove_", "_Beam_", "_Duct", "_Upper_", "_Hanging")):
                ob.hide_render = True


def layout_corners(items):
    pts = []
    for it in items:
        x0, y0, x1, y1 = it["rect_m"]
        zf = it.get("z_floor", it.get("floor_z", 0))
        zc = it.get("z_ceil", zf + it.get("height", 5.0))
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (zf, zc):
                    pts.append(Vector((x, y, z)))
    return pts


def ortho_frame(points, direction, margin=1.08):
    direction = Vector(direction).normalized()
    quat = (-direction).to_track_quat("-Z", "Y")
    right = quat @ Vector((1, 0, 0))
    up = quat @ Vector((0, 1, 0))
    xs = [p.dot(right) for p in points]
    ys = [p.dot(up) for p in points]
    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    base = sum(points, Vector((0, 0, 0))) / len(points)
    base = base + right * (cx - base.dot(right)) + up * (cy - base.dot(up))
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    scale = max(width, height * ASPECT) * margin
    return base + direction * 900.0, base, scale


def render_overview(path, area_ids, conn_chapters, direction, margin=1.08, samples=6, force=None):
    if os.path.exists(path) and not (FORCE if force is None else force):
        print("[skip]", path, flush=True)
        return
    reset()
    scene = bpy.context.scene
    for aid in area_ids:
        fp = AREA_FILE.get(aid)
        if fp:
            append_blend(scene, fp)
    for ch in conn_chapters:
        fp = CONN_FILE.get(ch)
        if fp and os.path.exists(fp):
            append_blend(scene, fp)
    fix_images()
    hide_for_overview(scene, hide_ceil=True)
    bg_set(scene, (0.03, 0.034, 0.05), 0.45)
    items = [AREAS[a] for a in area_ids]
    for ch in conn_chapters:
        items += [c for c in LAYOUT["corridors"] if CONN_CHAPTER.get(c["id"]) == ch]
        items += [s for s in LAYOUT["secret_rooms"] if CONN_CHAPTER.get(s["id"]) == ch]
    points = layout_corners(items)
    loc, target, scale = ortho_frame(points, direction, margin=margin)
    make_cam(scene, loc, target, ortho_scale=scale)
    add_light(scene, "OverviewSun", "SUN", (0, 0, 50), 3.6, color=(1.0, 0.97, 0.9),
              direction=(-Vector(direction)), angle=0.18)
    add_light(scene, "OverviewFill", "SUN", (0, 0, 60), 0.9, color=(0.55, 0.65, 0.9),
              direction=(-Vector(direction) + Vector((0.3, 0.3, 0))), angle=0.5)
    do_render(scene, path, samples=samples, res=RES_WORLD, exposure=-0.22)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_world_overview():
    render_overview(os.path.join(OUT, "world", "world_overview.png"),
                    list(AREAS.keys()), [1, 2, 3, 4], (0.0, -0.65, 0.95), margin=1.12)


def render_world_topdown():
    render_overview(os.path.join(OUT, "world", "world_topdown.png"),
                    list(AREAS.keys()), [1, 2, 3, 4], (0.0, -0.001, 1.0), margin=1.06)


def render_chapters():
    for ch in (1, 2, 3, 4):
        if ONLY and f"CH{ch}" not in ONLY:
            continue
        aids = [a["id"] for a in LAYOUT["areas"] if a["chapter"] == ch]
        render_overview(os.path.join(OUT, "world", f"CH{ch}_overview.png"),
                        aids, [ch], (0.0, -0.65, 0.95), margin=1.12)


# ---------------------------------------------------------------- main
def main():
    print(f"[upg-gallery] what={WHAT} only={sorted(ONLY)} force={FORCE} samples={SAMPLES}", flush=True)
    if "all" in WHAT_SET or "areas" in WHAT_SET:
        for aid in AREAS:
            if ONLY and aid not in ONLY:
                continue
            render_area(aid)
    if "all" in WHAT_SET or "corridors" in WHAT_SET:
        for cid in CORRIDORS:
            if ONLY and cid not in ONLY:
                continue
            render_corridor(cid)
    if "all" in WHAT_SET or "secrets" in WHAT_SET:
        for sid in SECRETS:
            if ONLY and sid not in ONLY:
                continue
            render_secret(sid)
    if "all" in WHAT_SET or "puzzles" in WHAT_SET:
        for pz in UP.PUZZLES:
            if ONLY and pz["id"] not in ONLY:
                continue
            render_puzzle(pz)
    if "all" in WHAT_SET or "world" in WHAT_SET or "chapters" in WHAT_SET:
        if "all" in WHAT_SET or "world" in WHAT_SET:
            if not ONLY or "world_overview" in ONLY:
                render_world_overview()
            if not ONLY or "world_topdown" in ONLY:
                render_world_topdown()
        if "all" in WHAT_SET or "chapters" in WHAT_SET:
            render_chapters()
    print("[upg-gallery] ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
