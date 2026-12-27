"""Render the remaining THE FORGOTTEN final gallery views from existing blend files.

Usage (from project root, headless Blender):
  blender -b -P tools/render_gallery_final.py -- --what all
  blender -b -P tools/render_gallery_final.py -- --what corridors --only C07,S02 --force

Outputs go to exports/final_previews/{world,connectors,secrets}.
Existing PNG files are skipped unless --force is given, so the job is resumable.
"""
import bpy, json, math, os, sys, glob
from mathutils import Vector

ROOT = "/content/THE_FORGOTTEN"
OUT = os.path.join(ROOT, "exports", "final_previews")
TEX = os.path.join(ROOT, "textures")
LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))

AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRIDORS = {c["id"]: c for c in LAYOUT["corridors"]}
SECRETS = {s["id"]: s for s in LAYOUT["secret_rooms"]}
PORTALS = LAYOUT["portals"]

AREA_FILES = {os.path.basename(p).split("_")[0]: p
              for p in glob.glob(os.path.join(ROOT, "exports", "blend", "areas", "A*.blend"))}
CONN_FILE = {ch: os.path.join(ROOT, "exports", "blend", "connectors", f"CH{ch}_Connectors.blend")
             for ch in (1, 2, 3, 4)}
CORR_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}
AREA_NAMES = {a["id"]: a["name"] for a in LAYOUT["areas"]}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def argval(name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            return argv[i + 1]
        return True
    return default
WHAT = str(argval("--what", "all"))
ONLY = set(str(argval("--only", "")).split(",")) - {""}
FORCE = bool(argval("--force", False))

ASPECT = 16.0 / 9.0


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_world(scene, color=(0.05, 0.055, 0.07), strength=0.35):
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("GalleryWorld")
        scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
        bg.inputs["Strength"].default_value = strength


def setup_render(scene, path, samples=12, res=(800, 450)):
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
    scene.render.image_settings.compression = 90
    try:
        scene.view_settings.view_transform = "Filmic"
    except Exception:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.25
    scene.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)


def do_render(scene, path, samples=12, res=(800, 450)):
    if os.path.exists(path) and not FORCE:
        print("[skip]", path, flush=True)
        return False
    setup_render(scene, path, samples=samples, res=res)
    print("[render]", path, flush=True)
    bpy.ops.render.render(write_still=True)
    print("[done]", path, flush=True)
    return True


def add_light(scene, name, kind, loc, energy, color=(1.0, 0.86, 0.68), radius=0.3,
              direction=None, angle=0.12):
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


def make_cam(scene, loc, target, lens=18.0, ortho_scale=None, clip_end=5000.0):
    cd = bpy.data.cameras.new("GalleryCam")
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
        cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = clip_end
    ob = bpy.data.objects.new("GalleryCam", cd)
    ob.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(ob)
    scene.camera = ob
    return ob


def fix_images():
    for img in bpy.data.images:
        if img.source == "FILE":
            img.filepath = os.path.join(TEX, os.path.basename(img.filepath))


def append_blend(scene, path, skip_cams=True):
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for ob in dst.objects:
        if ob is None:
            continue
        if skip_cams and ob.type == "CAMERA":
            continue
        scene.collection.objects.link(ob)


def hide_for_overview(scene, hide_ceil=True):
    for ob in scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
        if ob.type == "MESH":
            n = ob.name
            if n.startswith("COL_"):
                ob.hide_render = True
            elif hide_ceil and any(k in n for k in ("_Ceil", "_Beam_", "_Cove_", "_Duct")):
                ob.hide_render = True


def layout_corners(items, z_floor_key="z_floor", z_ceil_key="z_ceil"):
    pts = []
    for it in items:
        x0, y0, x1, y1 = it["rect_m"]
        zf = it.get(z_floor_key, 0)
        if z_ceil_key in it:
            zc = it[z_ceil_key]
        elif "height" in it:
            zc = zf + it["height"]
        else:
            zc = zf + 5.0
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (zf, zc):
                    pts.append(Vector((x, y, z)))
    return pts


def ortho_frame(points, direction, margin=1.08):
    """Return (cam_loc, cam_target, ortho_scale) for an orthographic camera."""
    direction = Vector(direction).normalized()  # target -> camera
    quat = (-direction).to_track_quat("-Z", "Y")
    right = quat @ Vector((1, 0, 0))
    up = quat @ Vector((0, 1, 0))
    xs = [p.dot(right) for p in points]
    ys = [p.dot(up) for p in points]
    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    # center in view plane using a point near the middle depth
    base = sum(points, Vector((0, 0, 0))) / len(points)
    base = base + right * (cx - base.dot(right)) + up * (cy - base.dot(up))
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)
    scale = max(width, height * ASPECT) * margin
    return base + direction * 900.0, base, scale


def render_overview(path, area_ids, conn_chapters, direction, margin=1.08, samples=12, name="overview"):
    reset()
    scene = bpy.context.scene
    for aid in area_ids:
        fp = AREA_FILES.get(aid)
        if fp:
            append_blend(scene, fp)
    for ch in conn_chapters:
        fp = CONN_FILE.get(ch)
        if fp and os.path.exists(fp):
            append_blend(scene, fp)
    fix_images()
    hide_for_overview(scene, hide_ceil=True)
    set_world(scene, color=(0.035, 0.04, 0.055), strength=0.55)
    direction = Vector(direction).normalized()
    items = [AREAS[a] for a in area_ids]
    for ch in conn_chapters:
        items += [c for c in LAYOUT["corridors"] if CORR_CHAPTER.get(c["id"]) == ch]
        items += [s for s in LAYOUT["secret_rooms"] if CORR_CHAPTER.get(s["id"]) == ch]
    points = layout_corners(items)
    loc, target, scale = ortho_frame(points, direction, margin=margin)
    make_cam(scene, loc, target, ortho_scale=scale)
    add_light(scene, "OverviewSun", "SUN", (0, 0, 50), 3.2, color=(1.0, 0.97, 0.9),
              direction=(-direction), angle=0.18)
    add_light(scene, "OverviewFill", "SUN", (0, 0, 60), 0.8, color=(0.55, 0.65, 0.9),
              direction=(-direction + Vector((0.3, 0.3, 0))), angle=0.5)
    do_render(scene, path, samples=samples)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_world_overview():
    render_overview(os.path.join(OUT, "world", "world_overview.png"),
                    list(AREAS.keys()), [1, 2, 3, 4], (0.0, -0.65, 0.95),
                    margin=1.12, name="world_overview")


def render_world_topdown():
    render_overview(os.path.join(OUT, "world", "world_topdown.png"),
                    list(AREAS.keys()), [1, 2, 3, 4], (0.0, -0.001, 1.0),
                    margin=1.06, name="world_topdown")


def render_chapters():
    for ch in (1, 2, 3, 4):
        if ONLY and (f"CH{ch}" not in ONLY):
            continue
        aids = [a["id"] for a in LAYOUT["areas"] if a["chapter"] == ch]
        render_overview(os.path.join(OUT, "world", f"CH{ch}_overview.png"),
                        aids, [ch], (0.0, -0.65, 0.95), margin=1.12, name=f"CH{ch}_overview")


def corridor_long_x(cid, rec):
    for p in PORTALS:
        if (p["from"] == cid or p["to"] == cid) and p["axis"] in ("x", "y"):
            return p["axis"] == "x"
    return (rec["x1"] - rec["x0"]) > (rec["y1"] - rec["y0"])


def add_corridor_lights(scene, cid, rec):
    x0, y0, x1, y1 = rec["rect_m"]
    zf, zc = rec["z_floor"], rec["z_ceil"]
    W, D = x1 - x0, y1 - y0
    warm = (1.0, 0.84, 0.64)
    if cid == "ELEV":
        for i, z in enumerate((-18.5, -15.5, -12.5, -9.5, -7.0)):
            add_light(scene, f"L_{cid}_{i}", "POINT", ((x0 + x1) / 2, (y0 + y1) / 2, z), 42, warm, 0.25)
        return
    long_x = corridor_long_x(cid, rec)
    length = W if long_x else D
    n = max(3, int(round(length / 4.0)))
    for i in range(n):
        t = (i + 0.5) / n
        if cid == "C12":
            x = -241.0 + t * 16.0
            y = 116.0
            z = min(zc - 0.3, -9.0 + t * 9.0 + 3.0)
        else:
            x = x0 + W * t if long_x else (x0 + x1) / 2
            y = (y0 + y1) / 2 if long_x else y0 + D * t
            z = min(zc - 0.3, zf + 3.0)
        energy = 78 if cid == "C12" else 48
        add_light(scene, f"L_{cid}_{i}", "POINT", (x, y, z), energy, warm, 0.28)
    # soft spill at both door openings so the connected area is readable
    for j, p in enumerate([p for p in PORTALS if p["from"] == cid or p["to"] == cid]):
        other_id = p["to"] if p["from"] == cid else p["from"]
        other = AREAS.get(other_id) or CORRIDORS.get(other_id) or SECRETS.get(other_id)
        if other is None:
            continue
        ox, oy = other.get("center_m", [None, None])[:2] if "center_m" in other else ((other["x0"] + other["x1"]) / 2, (other["y0"] + other["y1"]) / 2)
        if p["axis"] == "y":
            sy = 1.0 if oy >= p["plane_m"] else -1.0
            loc = (p["center_m"], p["plane_m"] + sy * 2.2, min(zc - 0.3, p["z_m"] + 2.3))
        elif p["axis"] == "x":
            sx = 1.0 if ox >= p["plane_m"] else -1.0
            loc = (p["plane_m"] + sx * 2.2, p["center_m"], min(zc - 0.3, p["z_m"] + 2.3))
        else:
            continue
        add_light(scene, f"L_{cid}_spill_{j}", "POINT", loc, 105, (0.9, 0.9, 1.0), 0.4)


def render_corridor(cid, force=False):
    rec = CORRIDORS[cid]
    ch = CORR_CHAPTER[cid]
    path = os.path.join(OUT, "connectors", f"CH{ch}_Connectors_{cid}_interior.png")
    if os.path.exists(path) and not force:
        print("[skip]", path, flush=True)
        return
    reset()
    scene = bpy.context.scene
    # load the whole chapter (areas + connectors) so door openings show real space
    for aid in [a["id"] for a in LAYOUT["areas"] if a["chapter"] == ch]:
        append_blend(scene, AREA_FILES[aid])
    append_blend(scene, CONN_FILE[ch])
    for ob in list(bpy.data.objects):
        if ob.name.startswith("COL_") or ob.type == "LIGHT":
            bpy.data.objects.remove(ob, do_unlink=True)
    fix_images()
    # keep ceilings here: interior views look along the corridor
    set_world(scene, color=(0.05, 0.055, 0.07), strength=0.5)
    add_corridor_lights(scene, cid, rec)
    x0, y0, x1, y1 = rec["rect_m"]
    zf, zc = rec["z_floor"], rec["z_ceil"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if cid == "ELEV":
        loc = (cx, cy, zf + 1.9)
        target = (cx, cy, zc - 1.0)
        lens = 14.0
    elif cid == "C12":
        loc = (-242.2, 116.0, zf + 1.65)
        target = (-225.0, 116.0, 0.6)
        lens = 18.0
    elif cid == "PELEV":
        loc = (cx, y0 + 1.0, zf + 1.65)
        target = (cx, y1 - 0.5, zf + 1.45)
        lens = 16.0
    else:
        W, D = x1 - x0, y1 - y0
        if corridor_long_x(cid, rec):
            loc = (x0 + 1.0, cy, zf + 1.65)
            target = (x1 - 0.6, cy, zf + min(1.55, (zc - zf) * 0.38))
        else:
            loc = (cx, y0 + 1.0, zf + 1.65)
            target = (cx, y1 - 0.6, zf + min(1.55, (zc - zf) * 0.38))
        lens = 17.0
    make_cam(scene, loc, target, lens=lens)
    do_render(scene, path, samples=12)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def render_secret(sid, force=False):
    rec = SECRETS[sid]
    ch = CORR_CHAPTER[sid]
    safe = rec["name"].replace(" ", "_")
    path = os.path.join(OUT, "secrets", f"{sid}_{safe}_interior.png")
    if os.path.exists(path) and not force:
        print("[skip]", path, flush=True)
        return
    reset()
    scene = bpy.context.scene
    for aid in [a["id"] for a in LAYOUT["areas"] if a["chapter"] == ch]:
        append_blend(scene, AREA_FILES[aid])
    append_blend(scene, CONN_FILE[ch])
    for ob in list(bpy.data.objects):
        if ob.name.startswith("COL_") or ob.type == "LIGHT":
            bpy.data.objects.remove(ob, do_unlink=True)
    fix_images()
    set_world(scene, color=(0.05, 0.055, 0.07), strength=0.58)
    x0, y0, x1, y1 = rec["rect_m"]
    zf, h = rec["z_floor"], rec["height"]
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    area = max(16.0, (x1 - x0) * (y1 - y0))
    key = max(130.0, min(380.0, area * 1.5))
    # warm key + cool fill inside the small room
    add_light(scene, f"L_{sid}_key", "POINT", (cx, cy, min(zf + h - 0.35, zf + 2.8)), key,
              (1.0, 0.86, 0.68), 0.3)
    add_light(scene, f"L_{sid}_fill", "POINT", (cx, cy - min(1.8, (y1 - y0) * 0.25), zf + 2.1), key * 0.38,
              (0.72, 0.82, 1.0), 0.35)
    p = next((p for p in PORTALS if p["to"] == sid and p["kind"] == "hidden"), None)
    if sid == "S01":
        # doorway is partly blocked by a tall prop; view from the room centre instead
        loc = (cx, cy, zf + 1.62)
        target = (x0 + 0.7, cy - 0.4, zf + 1.35)
    elif p is not None and p["axis"] == "y":
        px, py = p["center_m"], p["plane_m"]
        inside = 1.0 if cy >= py else -1.0
        cam_y = py + inside * 1.15
        cam_z = zf + 1.65
        # pick a doorway position with the most clearance from props
        boxes = []
        for o in scene.objects:
            if o.type == "MESH" and o.name.startswith(sid + "_Prop"):
                pts = [o.matrix_world @ Vector(v) for v in o.bound_box]
                boxes.append((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts),
                              max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
        best_x, best_d = px, -1.0
        for off in (0.0, 0.3, -0.3, 0.55, -0.55, 0.72, -0.72):
            x = px + off
            dmin = 99.0
            for b in boxes:
                dx = max(b[0] - x, 0.0, x - b[3])
                dy = max(b[1] - cam_y, 0.0, cam_y - b[4])
                dz = max(b[2] - cam_z, 0.0, cam_z - b[5])
                dmin = min(dmin, math.sqrt(dx * dx + dy * dy + dz * dz))
            if dmin > best_d:
                best_x, best_d = x, dmin
        loc = (best_x, cam_y, cam_z)
    else:
        loc = (cx + 0.7, y0 + 1.15, zf + 1.65)
        target = (cx, cy, zf + min(1.55, h * 0.42))
    if sid != "S01":
        target = (cx, cy, zf + min(1.55, h * 0.42))
    make_cam(scene, loc, target, lens=15.0)
    do_render(scene, path, samples=12)
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main():
    print(f"[gallery] what={WHAT} only={sorted(ONLY)} force={FORCE}", flush=True)
    if WHAT in ("all", "world"):
        if not ONLY or "world_overview" in ONLY:
            render_world_overview()
        if not ONLY or "world_topdown" in ONLY:
            render_world_topdown()
    if WHAT in ("all", "chapters"):
        render_chapters()
    if WHAT in ("all", "corridors"):
        for cid in CORRIDORS:
            if ONLY and cid not in ONLY:
                continue
            render_corridor(cid, force=FORCE)
    if WHAT in ("all", "secrets"):
        for sid in SECRETS:
            if ONLY and sid not in ONLY:
                continue
            render_secret(sid, force=FORCE)
    print("[gallery] ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
