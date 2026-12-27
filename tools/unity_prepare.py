"""THE FORGOTTEN - Unity 6 LTS + URP asset preparation.

Uses only the existing Blender exports and layout JSON. Does NOT regenerate geometry.
Builds:
  unity/THE_FORGOTTEN/            Unity project (Assets/THE_FORGOTTEN/*, Packages, ProjectSettings)
  exports/unity/                  Unity manifests, material map, lights, audit inputs, reports data

Run from project root:
  python3 tools/unity_prepare.py
"""
import json, os, shutil, re, glob, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
UPG = os.path.join(ROOT, "exports", "upgraded")
UROOT = os.path.join(ROOT, "unity", "THE_FORGOTTEN")
ASSETS = os.path.join(UROOT, "Assets", "THE_FORGOTTEN")
OUT = os.path.join(ROOT, "exports", "unity")
UNITY_VERSION = os.environ.get("TF_UNITY_VERSION", "6000.3.10f1")
UNITY_REVISION = os.environ.get("TF_UNITY_REVISION", "e35f0c77bd8e")
URP_PKG = os.environ.get("TF_URP_PKG", "17.3.0")
ADDR_PKG = os.environ.get("TF_ADDR_PKG", "2.10.4")

LAYOUT = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
STREAM = json.load(open(os.path.join(ROOT, "exports", "placement", "level_streaming.json")))
PLACE = json.load(open(os.path.join(ROOT, "exports", "placement", "world_placement.json")))
UPGW = json.load(open(os.path.join(UPG, "world_placement_upgraded.json")))
ASSETS_MAN = json.load(open(os.path.join(UPG, "metrics", "assets_manifest_upgraded.json")))

AREAS = {a["id"]: a for a in LAYOUT["areas"]}
CORRS = {c["id"]: c for c in LAYOUT["corridors"]}
SECR = {s["id"]: s for s in LAYOUT["secret_rooms"]}
PORTALS = LAYOUT["portals"]

CHAPTER_NAMES = {1: "Chapter01_TheArrival", 2: "Chapter02_ThePlayground",
                 3: "Chapter03_TheDescent", 4: "Chapter04_TheForgottenTruth"}
CONN_CHAPTER = {"C01": 1, "C02": 1, "C03": 1, "C04": 1, "C05": 1, "C06": 1,
                "C07": 2, "C08": 2, "C09": 2, "C10": 2, "C11": 2,
                "C12": 3, "C13": 3, "C14": 3, "C15": 3, "C16": 3, "ELEV": 3, "PELEV": 3, "C18": 3,
                "C19": 4, "C20": 4, "C21": 4, "C22": 4, "C23": 4,
                "S01": 1, "S02": 2, "S03": 3, "S04": 4, "S05": 4, "S06": 4}

# Props folder assignment for the 50 upgraded kit assets.
PROP_CATEGORY = {
    # Toys (9)
    "teddy_bear": "Toys", "toy_doll": "Toys", "toy_display": "Toys", "toy_parts": "Toys",
    "showroom_display": "Toys", "symbol_box_blue": "Toys", "symbol_box_green": "Toys",
    "symbol_box_red": "Toys", "symbol_box_yellow": "Toys",
    # Medical (8)
    "iv_stand": "Medical", "medical_monitor": "Medical", "lab_glassware": "Medical",
    "lab_console": "Medical", "experiment_container": "Medical", "experiment_container_blue": "Medical",
    "experiment_container_red": "Medical", "memory_archive": "Medical",
    # Electrical (13)
    "access_panel": "Electrical", "ceiling_fan": "Electrical", "emergency_light": "Electrical",
    "fuse_item": "Electrical", "fuse_panel": "Electrical", "junction_box": "Electrical",
    "keycard_reader": "Electrical", "machine_console": "Electrical", "pressure_gauge": "Electrical",
    "security_camera": "Electrical", "switchboard": "Electrical", "valve_manifold": "Electrical",
    "hanging_cables": "Electrical",
    # Industrial (20)
    "archive_box": "Industrial", "broken_chair": "Industrial", "cardboard_box": "Industrial",
    "clue_board_experiment": "Industrial", "clue_board_gauges": "Industrial",
    "clue_board_sequence": "Industrial", "clue_board_switches": "Industrial",
    "clue_board_symbols": "Industrial", "computer_workstation": "Industrial",
    "crt_monitor": "Industrial", "employee_board": "Industrial", "filing_cabinet": "Industrial",
    "fire_extinguisher": "Industrial", "glass_partition": "Industrial", "hidden_document": "Industrial",
    "pallet_stack": "Industrial", "paper_scatter": "Industrial", "puddle": "Industrial",
    "shrine_lamp": "Industrial", "warning_board": "Industrial",
}

# URP material definitions. (kind, base_texture_or_colour, tint, roughness, metallic, emission_strength)
MAT_DEFS = {
    "U_steel": ("pbr", "metal", (0.80, 0.84, 0.88), 0.45, 0.65, 0),
    "U_steel_dark": ("pbr", "metal", (0.36, 0.40, 0.44), 0.50, 0.60, 0),
    "U_steel_blue": ("pbr", "metal", (0.36, 0.54, 0.70), 0.52, 0.45, 0),
    "U_steel_white": ("pbr", "metal", (0.90, 0.92, 0.88), 0.52, 0.35, 0),
    "U_rust": ("pbr", "rust", (1.0, 0.92, 0.85), 0.82, 0.25, 0),
    "U_rust_orange": ("pbr", "rust", (1.0, 0.72, 0.48), 0.78, 0.20, 0),
    "U_company_blue": ("pbr", "concrete", (0.34, 0.53, 0.70), 0.72, 0.05, 0),
    "U_teal": ("pbr", "metal", (0.26, 0.64, 0.66), 0.58, 0.35, 0),
    "U_toy_red": ("pbr", "metal", (0.80, 0.26, 0.22), 0.50, 0.08, 0),
    "U_toy_blue": ("pbr", "metal", (0.28, 0.48, 0.74), 0.50, 0.08, 0),
    "U_toy_yellow": ("pbr", "metal", (0.88, 0.72, 0.28), 0.52, 0.05, 0),
    "U_toy_green": ("pbr", "metal", (0.32, 0.60, 0.38), 0.52, 0.05, 0),
    "U_emergency_red": ("pbr", "metal", (0.64, 0.12, 0.10), 0.55, 0.20, 0),
    "U_cold_white": ("pbr", "concrete", (0.84, 0.88, 0.86), 0.72, 0.02, 0),
    "U_hosp_green": ("pbr", "concrete", (0.50, 0.68, 0.56), 0.74, 0.02, 0),
    "U_dark_grey": ("pbr", "concrete", (0.34, 0.36, 0.39), 0.76, 0.04, 0),
    "U_cream": ("pbr", "concrete", (0.74, 0.70, 0.60), 0.74, 0.02, 0),
    "U_cardboard": ("pbr", "wood", (1.0, 0.84, 0.62), 0.90, 0.0, 0),
    "U_paper": ("pbr", "tile", (0.95, 0.93, 0.86), 0.92, 0.0, 0),
    "U_plastic_dark": ("pbr", "rubber", (0.34, 0.36, 0.39), 0.46, 0.05, 0),
    "U_rubber": ("pbr", "rubber", (1.0, 1.0, 1.0), 0.70, 0.0, 0),
    "U_wood": ("pbr", "wood", (1.0, 1.0, 1.0), 0.80, 0.0, 0),
    "U_glass": ("pbr", "glass", (0.72, 0.88, 0.94), 0.08, 0.05, 0),
    "U_glass_dirty": ("pbr", "wet", (0.62, 0.78, 0.80), 0.24, 0.05, 0),
    "U_water": ("pbr", "water", (0.65, 0.92, 0.95), 0.06, 0.0, 0),
    "U_nature": ("pbr", "nature", (0.55, 0.80, 0.50), 0.86, 0.0, 0),
    "U_concrete": ("pbr", "concrete", (0.58, 0.58, 0.56), 0.82, 0.02, 0),
    "U_carpet": ("pbr", "carpet", (0.55, 0.48, 0.58), 0.90, 0.0, 0),
    "U_hazard": ("pbr", "hazard", (0.90, 0.80, 0.50), 0.62, 0.25, 0),
    "U_screen_blue": ("emissive", (0.22, 0.62, 1.0), None, 0.25, 0, 2.2),
    "U_screen_green": ("emissive", (0.22, 1.0, 0.52), None, 0.25, 0, 2.0),
    "U_screen_red": ("emissive", (1.0, 0.20, 0.14), None, 0.25, 0, 2.4),
    "U_em_red": ("emissive", (1.0, 0.09, 0.05), None, 0.30, 0, 6.0),
    "U_em_blue": ("emissive", (0.14, 0.46, 1.0), None, 0.30, 0, 4.5),
    "U_em_cold": ("emissive", (0.86, 0.93, 1.0), None, 0.30, 0, 4.0),
    "U_em_green": ("emissive", (0.24, 1.0, 0.46), None, 0.30, 0, 4.0),
    "U_em_amber": ("emissive", (1.0, 0.55, 0.18), None, 0.30, 0, 4.5),
    "U_atlas_ui": ("atlas", "T_UI_Atlas.png", None, 0.85, 0, 0),
    "U_stain": ("stain", "T_Stain_Atlas.png", None, 0.90, 0, 0),
    "U_color_trim": ("trim", "T_ColorTrim_D.png", None, 0.72, 0.12, 0),
}
# Base (original) materials from tools/assets_lib.py
BASE_MATS = {
    "concrete": (0.75, 0.0), "metal": (0.75, 0.7), "rust": (0.75, 0.7), "tile": (0.75, 0.15),
    "carpet": (0.75, 0.0), "rubber": (0.75, 0.0), "wet": (0.75, 0.15), "nature": (0.75, 0.0),
    "hazard": (0.75, 0.0), "wood": (0.75, 0.0), "water": (0.15, 0.15), "glass": (0.15, 0.15),
}


def sanitize(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)
    return p


def copy_file(src, dst):
    ensure_dir(os.path.dirname(dst))
    if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src):
        return False
    shutil.copy2(src, dst)
    return True


def to_unity_pos(x, y, z):
    """Blender/UE layout Z-up metres -> Unity Y-up left-handed metres."""
    return [round(-x, 3), round(z, 3), round(-y, 3)]


def build_material_map():
    mats = []
    for name, (rough, metal) in BASE_MATS.items():
        mats.append({
            "name": "M_" + name, "family": "base", "shader": "Universal Render Pipeline/Lit",
            "base_map": f"T_{name}_D.png", "normal_map": f"T_{name}_N.png",
            "base_color": [1.0, 1.0, 1.0, 1.0], "metallic": metal, "smoothness": round(1.0 - rough, 3),
            "emission_color": [0.0, 0.0, 0.0], "emission_intensity": 0.0,
            "transparent": name in ("water", "glass"), "alpha": 0.85 if name == "water" else 1.0,
            "double_sided": name in ("nature", "glass"),
        })
    mats.append({
        "name": "M_emissive", "family": "base", "shader": "Universal Render Pipeline/Lit",
        "base_map": "T_emissive_D.png", "normal_map": "T_emissive_N.png",
        "base_color": [1.0, 0.72, 0.35, 1.0], "metallic": 0.0, "smoothness": 0.25,
        "emission_color": [1.0, 0.72, 0.35], "emission_intensity": 2.2,
        "transparent": False, "alpha": 1.0, "double_sided": False,
    })
    for name, d in MAT_DEFS.items():
        kind, base, tint, rough, metal, emit_s = d
        m = {"name": name, "family": "upgraded", "shader": "Universal Render Pipeline/Lit",
             "base_map": None, "normal_map": None, "base_color": [1.0, 1.0, 1.0, 1.0],
             "metallic": metal, "smoothness": round(1.0 - rough, 3), "emission_color": [0.0, 0.0, 0.0],
             "emission_intensity": 0.0, "transparent": False, "alpha": 1.0, "double_sided": False, "render_queue": 0}
        if kind == "pbr":
            m["base_map"] = f"T_{base}_D.png"; m["normal_map"] = f"T_{base}_N.png"
            m["base_color"] = [tint[0], tint[1], tint[2], 1.0]
            if base in ("glass", "wet", "water"):
                m["transparent"] = base in ("glass", "water")
                m["smoothness"] = round(1.0 - rough, 3)
        elif kind == "emissive":
            col = base
            m["base_color"] = [round(col[0] * 0.4, 3), round(col[1] * 0.4, 3), round(col[2] * 0.4, 3), 1.0]
            m["emission_color"] = [col[0], col[1], col[2]]
            m["emission_intensity"] = emit_s
        elif kind in ("atlas", "stain", "trim"):
            m["base_map"] = base
            m["transparent"] = kind == "stain"
            m["double_sided"] = kind in ("stain", "trim")
            if kind == "stain":
                m["alpha"] = 0.85
                m["render_queue"] = 3000
        mats.append(m)
    return {"project": "THE FORGOTTEN", "unity": UNITY_VERSION, "pipeline": "URP",
            "note": "Blender PBR material set mapped to URP/Lit. Not an Unreal material conversion. "
                    "All maps are albedo + normal only; no metallic/smoothness maps exist.",
            "materials": mats}


def texture_settings():
    tex_dir = os.path.join(ROOT, "textures")
    files = sorted(glob.glob(os.path.join(tex_dir, "*.png"))) + sorted(glob.glob(os.path.join(tex_dir, "upgraded", "*.png")))
    recs = []
    for p in files:
        name = os.path.basename(p)
        rec = {"file": name, "sRGB": True, "texture_type": "Default", "alpha_source": "None",
               "max_size": 512, "mipmap": True, "filter": "Bilinear", "aniso": 2,
               "android_format": "ASTC_6x6", "wrap": "Repeat"}
        if name.endswith("_N.png"):
            rec.update({"sRGB": False, "texture_type": "NormalMap", "android_format": "ASTC_6x6"})
        if name.startswith("T_Stain_Atlas"):
            rec.update({"alpha_source": "FromInput", "android_format": "ASTC_6x6", "max_size": 512})
        if name.startswith("T_UI_Atlas"):
            rec.update({"max_size": 1024, "android_format": "ASTC_6x6", "wrap": "Clamp"})
        if name.startswith("T_ColorTrim_D"):
            rec.update({"max_size": 512, "wrap": "Clamp"})
        if name.startswith("T_TrimSheet_D"):
            rec.update({"max_size": 1024, "android_format": "ASTC_6x6"})
        recs.append(rec)
    return {"project": "THE FORGOTTEN", "target": "Android ARM64 / URP",
            "note": "Apply with the Editor script (TheForgottenSetup.ApplyTextureSettings).",
            "textures": recs}


def build():
    # ---------- folder skeleton
    folders = [
        "Environment/Architecture", "Environment/Corridors", "Environment/SecretRooms",
        "Environment/Collision", "Props/Industrial", "Props/Toys", "Props/Medical",
        "Props/Electrical", "Props/LODs/LOD1", "Props/LODs/LOD2", "Puzzles", "Materials",
        "Textures", "Lighting", "Audio", "Prefabs", "Scenes", "Scripts", "Settings", "Editor",
    ]
    for f in folders:
        ensure_dir(os.path.join(ASSETS, f))
    ensure_dir(OUT)

    # ---------- FBX copies
    # Corrected Unity-only copies (C12 rails, box-projected UVs) override the
    # matching generic exports. Originals in exports/upgraded are never changed.
    CORR = os.path.join(ROOT, "unity_work", "corrections")
    asset_manifest = []
    area_files = {}
    for p in sorted(glob.glob(os.path.join(UPG, "fbx", "areas", "*.fbx"))):
        aid = os.path.basename(p)[:3]
        cp = os.path.join(CORR, "areas", os.path.basename(p))
        if os.path.exists(cp):
            p = cp
        dst = os.path.join(ASSETS, "Environment", "Architecture", os.path.basename(p))
        copy_file(p, dst)
        area_files[aid] = "Assets/THE_FORGOTTEN/Environment/Architecture/" + os.path.basename(p)
    for p in sorted(glob.glob(os.path.join(UPG, "fbx", "collision", "*.fbx"))):
        copy_file(p, os.path.join(ASSETS, "Environment", "Collision", os.path.basename(p)))
    corridor_files = {}
    for p in sorted(glob.glob(os.path.join(OUT, "fbx", "corridors", "*.fbx"))):
        cp = os.path.join(CORR, "corridors", os.path.basename(p))
        if os.path.exists(cp):
            p = cp
        copy_file(p, os.path.join(ASSETS, "Environment", "Corridors", os.path.basename(p)))
        cid = os.path.basename(p).split("_")[0]
        corridor_files[cid] = "Assets/THE_FORGOTTEN/Environment/Corridors/" + os.path.basename(p)
    secret_files = {}
    for p in sorted(glob.glob(os.path.join(OUT, "fbx", "secrets", "*.fbx"))):
        copy_file(p, os.path.join(ASSETS, "Environment", "SecretRooms", os.path.basename(p)))
        sid = os.path.basename(p).split("_")[0]
        secret_files[sid] = "Assets/THE_FORGOTTEN/Environment/SecretRooms/" + os.path.basename(p)
    # modular props + LODs
    for a in ASSETS_MAN:
        name = a["asset"]; kind = a["kind"]
        cat = PROP_CATEGORY.get(kind, "Industrial")
        # Prefer Unity-ready prop FBX (library grid offset removed); fall back to upgraded source FBX
        if os.path.exists(os.path.join(OUT, "fbx", "props", name + ".fbx")):
            fbx = os.path.join(OUT, "fbx", "props", name + ".fbx")
            l1 = os.path.join(OUT, "fbx", "props_lod1", name + "_LOD1.fbx")
            l2 = os.path.join(OUT, "fbx", "props_lod2", name + "_LOD2.fbx")
        else:
            fbx = os.path.join(UPG, "assets_fbx", name + ".fbx")
            l1 = os.path.join(UPG, "assets_fbx_lod", "LOD1", name + "_LOD1.fbx")
            l2 = os.path.join(UPG, "assets_fbx_lod", "LOD2", name + "_LOD2.fbx")
        dst = os.path.join(ASSETS, "Props", cat, name + ".fbx")
        copy_file(fbx, dst)
        copy_file(l1, os.path.join(ASSETS, "Props", "LODs", "LOD1", name + "_LOD1.fbx"))
        copy_file(l2, os.path.join(ASSETS, "Props", "LODs", "LOD2", name + "_LOD2.fbx"))
        boxes = []
        for b in a.get("collider_boxes", []):
            cx, cy, cz, sx, sy, sz = b
            boxes.append({"center": to_unity_pos(cx, cy, cz), "size": [round(sx, 3), round(sz, 3), round(sy, 3)]})
        asset_manifest.append({
            "asset": name, "kind": kind, "category": cat,
            "fbx": f"Assets/THE_FORGOTTEN/Props/{cat}/{name}.fbx",
            "lod1": f"Assets/THE_FORGOTTEN/Props/LODs/LOD1/{name}_LOD1.fbx",
            "lod2": f"Assets/THE_FORGOTTEN/Props/LODs/LOD2/{name}_LOD2.fbx",
            "tris_lod0": a["tris_lod0"], "tris_lod1": a["tris_lod1"], "tris_lod2": a["tris_lod2"],
            "size_m": a["size_m"], "materials": a["materials"],
            "colliders": boxes,
            "collision": "BoxColliders from collider_boxes" if boxes else "MeshCollider on LOD0",
            "lodgroup_heights": {"lod0": 0.60, "lod1": 0.25, "lod2": 0.08, "culled": 0.01},
            "is_static": kind not in ("clue_board_experiment", "clue_board_gauges", "clue_board_sequence",
                                      "clue_board_switches", "clue_board_symbols", "fuse_item"),
        })
    # textures
    for p in sorted(glob.glob(os.path.join(ROOT, "textures", "*.png"))) + sorted(glob.glob(os.path.join(ROOT, "textures", "upgraded", "*.png"))):
        copy_file(p, os.path.join(ASSETS, "Textures", os.path.basename(p)))

    # ---------- placements from chapter placement json (Unity coords)
    placements = {}
    for p in sorted(glob.glob(os.path.join(UPG, "placement", "placements_CH*.json"))):
        d = json.load(open(p))
        for rid, rec in d.get("rooms", {}).items():
            pl = []
            for e in rec.get("placed", []):
                pl.append({"kind": e["kind"], "pos_unity": to_unity_pos(e["x"], e["y"], e["z"]),
                           "rot_y": round(-float(e.get("rot", 0)), 1), "scale": e.get("scale", 1.0),
                           "collider": bool(e.get("col")), "tag": e.get("tag", rid),
                           "pos_source": [e["x"], e["y"], e["z"]]})
            placements[rid] = {"id": rid, "placed": pl, "signs": rec.get("signs", []),
                               "stains": rec.get("stain_names", []), "billboards": rec.get("billboards", [])}

    # ---------- names
    area_scene = {aid: f"Area_{aid}_{sanitize(AREAS[aid]['name'])}" for aid in AREAS}
    corr_scene = {cid: f"Corridor_{cid}_{sanitize(CORRS[cid]['name'])}" for cid in CORRS}
    secr_scene = {sid: f"Secret_{sid}_{sanitize(SECR[sid]['name'])}" for sid in SECR}
    puzzle_scene = {p["id"]: f"Puzzle_{p['id']}_{sanitize(p['name'])}" for p in UPGW["puzzles"]}

    # ---------- adjacency from portals
    adj = {k: set() for k in list(AREAS) + list(CORRS) + list(SECR)}
    for pt in PORTALS:
        a, b = pt["from"], pt["to"]
        if a in adj and b in adj:
            adj[a].add(b); adj[b].add(a)
    adjacency = {k: sorted(v) for k, v in adj.items()}

    # ---------- scenes
    scenes = [{"name": "Boot", "type": "persistent", "path": "Assets/THE_FORGOTTEN/Scenes/Boot.unity",
               "chapter": 0, "role": "Global scene: lighting settings, post volume, streaming controller, audio listener placeholders"}]
    for ch in (1, 2, 3, 4):
        scenes.append({"name": CHAPTER_NAMES[ch], "type": "chapter", "chapter": ch,
                       "path": f"Assets/THE_FORGOTTEN/Scenes/{CHAPTER_NAMES[ch]}.unity",
                       "collision_fbx": f"Assets/THE_FORGOTTEN/Environment/Collision/COL_CH{ch}_upgrade.fbx",
                       "areas": UPGW["chapters"][str(ch)]["areas"],
                       "corridors": UPGW["chapters"][str(ch)]["corridors"],
                       "secrets": UPGW["chapters"][str(ch)]["secret_rooms"],
                       "role": "Chapter root; holds corridor collision mesh CH" + str(ch) + " and chapter atmosphere anchors"})
    for aid in AREAS:
        scenes.append({"name": area_scene[aid], "type": "area", "id": aid, "chapter": AREAS[aid]["chapter"],
                       "path": f"Assets/THE_FORGOTTEN/Scenes/{area_scene[aid]}.unity",
                       "fbx": area_files.get(aid),
                       "collision_fbx": f"Assets/THE_FORGOTTEN/Environment/Collision/COL_{aid}_upgrade.fbx",
                       "lights_key": aid, "additive": True,
                       "connected": adjacency.get(aid, []), "stream_group": "CH%d" % AREAS[aid]["chapter"]})
    for cid in CORRS:
        scenes.append({"name": corr_scene[cid], "type": "corridor", "id": cid, "chapter": CONN_CHAPTER[cid],
                       "path": f"Assets/THE_FORGOTTEN/Scenes/{corr_scene[cid]}.unity",
                       "fbx": corridor_files.get(cid), "lights_key": cid, "additive": True,
                       "connected": adjacency.get(cid, [])})
    for sid in SECR:
        scenes.append({"name": secr_scene[sid], "type": "secret_room", "id": sid, "chapter": CONN_CHAPTER[sid],
                       "path": f"Assets/THE_FORGOTTEN/Scenes/{secr_scene[sid]}.unity",
                       "fbx": secret_files.get(sid), "lights_key": sid, "additive": True,
                       "connected": adjacency.get(sid, []), "parent_area": SECR[sid]["parent_area"]})
    for pz in UPGW["puzzles"]:
        scenes.append({"name": puzzle_scene[pz["id"]], "type": "puzzle", "id": pz["id"],
                       "path": f"Assets/THE_FORGOTTEN/Scenes/{puzzle_scene[pz['id']]}.unity",
                       "areas": [l["area"] for l in pz.get("locations", [])], "additive": True,
                       "role": "Puzzle marker scene; props are already in the area meshes, markers show setup/clue points"})

    # ---------- world manifest
    stream_areas = {a["id"]: a for a in STREAM["areas"]}
    world = {
        "project": "THE FORGOTTEN", "engine": "Unity 6 LTS", "unity_version": UNITY_VERSION,
        "pipeline": "URP", "target": "Android ARM64", "generated": "2026-12-22",
        "source": "layout/world_layout.json + exports/placement + exports/upgraded (unchanged geometry)",
        "coordinate_conversion": {
            "source": "Z-up metres (Blender / UE layout)",
            "unity": "Y-up left-handed metres",
            "position": "unity_pos = [-x, z, -y]",
            "yaw": "unity_rot_y = -rot_z_deg",
            "note": "Unity FBX importer flips X for handedness, so imported FBX bounds already follow this rule.",
        },
        "counts": {"areas": len(AREAS), "corridors": len(CORRS), "secret_rooms": len(SECR),
                   "portals": len(PORTALS), "puzzles": len(UPGW["puzzles"]), "scenes": len(scenes)},
        "scene_names": {"boot": "Boot", "chapters": CHAPTER_NAMES, "areas": area_scene,
                        "corridors": corr_scene, "secret_rooms": secr_scene, "puzzles": puzzle_scene},
        "scenes": scenes,
        "chapters": UPGW["chapters"],
        "areas": [], "corridors": [], "secret_rooms": [], "portals": [],
        "streaming": {
            "strategy": "Additive scene loading. Keep the current area + connected corridor/secret scenes + next area loaded. Unload at distance.",
            "load_distance_m": 25, "unload_distance_m": 45,
            "chapter_groups": STREAM["groups"],
            "addressables": {
                "recommended": True,
                "groups": ["Boot (built-in)", "Chapter01..04 (built-in)", "Area scenes (Addressable: Areas/<chapter>)",
                           "Corridor/secret scenes (Addressable: Corridors/<chapter>)", "Props (Addressable: Props, shared dependency)",
                           "Textures (Addressable: Shared/Textures, shared dependency)"],
                "labels": ["area:A01..A24", "chapter:1..4", "corridor", "secret", "puzzle"],
                "note": "Additive SceneManager loading works without Addressables. Use Addressables for future Android memory control (per-chapter bundles, shared texture bundle). See docs/10_UNITY_WORLD_SCENES.md.",
            },
        },
        "puzzles": [],
    }
    for aid, a in AREAS.items():
        sa = stream_areas.get(aid, {})
        world["areas"].append({
            "id": aid, "name": a["name"], "chapter": a["chapter"], "style": a["style"],
            "scene": area_scene[aid],
            "bounds_source_m": [a["x0"], a["y0"], a["x1"], a["y1"]],
            "bounds_unity_min": to_unity_pos(a["x0"], a["y0"], a["floor_z"]),
            "bounds_unity_max": to_unity_pos(a["x1"], a["y1"], a["floor_z"] + a["height"]),
            "center_unity": to_unity_pos((a["x0"] + a["x1"]) / 2, (a["y0"] + a["y1"]) / 2, a["floor_z"]),
            "floor_y": a["floor_z"], "height_m": a["height"],
            "open_sky": a.get("open_sky", False),
            "ambient_rgb": a.get("ambient_rgb"), "fog": a.get("fog"),
            "connected": adjacency.get(aid, []),
            "stream_group": sa.get("stream_group", "CH%d" % a["chapter"]),
            "fbx": area_files.get(aid),
            "collision_fbx": f"Assets/THE_FORGOTTEN/Environment/Collision/COL_{aid}_upgrade.fbx",
            "placed_props": len(placements.get(aid, {}).get("placed", [])),
        })
    for cid, c in CORRS.items():
        world["corridors"].append({
            "id": cid, "name": c["name"], "kind": c["kind"], "chapter": CONN_CHAPTER[cid],
            "scene": corr_scene[cid],
            "bounds_source_m": [c["x0"], c["y0"], c["x1"], c["y1"]],
            "bounds_unity_min": to_unity_pos(c["x0"], c["y0"], c["z_floor"]),
            "bounds_unity_max": to_unity_pos(c["x1"], c["y1"], c["z_ceil"]),
            "center_unity": to_unity_pos((c["x0"] + c["x1"]) / 2, (c["y0"] + c["y1"]) / 2, c["z_floor"]),
            "floor_y": c["z_floor"], "ceil_y": c["z_ceil"],
            "connected": adjacency.get(cid, []),
            "fbx": corridor_files.get(cid),
        })
    for sid, s in SECR.items():
        world["secret_rooms"].append({
            "id": sid, "name": s["name"], "parent_area": s["parent_area"], "chapter": CONN_CHAPTER[sid],
            "scene": secr_scene[sid],
            "bounds_source_m": [s["x0"], s["y0"], s["x1"], s["y1"]],
            "bounds_unity_min": to_unity_pos(s["x0"], s["y0"], s["z_floor"]),
            "bounds_unity_max": to_unity_pos(s["x1"], s["y1"], s["z_floor"] + s["height"]),
            "center_unity": to_unity_pos((s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s["z_floor"]),
            "floor_y": s["z_floor"], "height_m": s["height"],
            "connected": adjacency.get(sid, []),
            "fbx": secret_files.get(sid),
        })
    for pt in PORTALS:
        world["portals"].append({
            "id": pt["id"], "kind": pt["kind"], "from": pt["from"], "to": pt["to"],
            "axis": pt["axis"], "plane_m": pt["plane_m"], "center_m": pt["center_m"],
            "gap_m": pt["gap_m"], "z_m": pt["z_m"], "width_m": pt["width_m"], "height_m": pt["height_m"],
            "unity_center": to_unity_pos(pt["center_m"] if pt["axis"] == "x" else pt["center_m"],
                                         pt["center_m"] if pt["axis"] == "y" else pt["plane_m"],
                                         pt["z_m"]) if pt["axis"] in ("x", "y") else to_unity_pos(pt["center_m"], pt["center_m"], pt["z_m"]),
            "note": "axis/plane/center stay in source layout metres for validation; unity_center is the door midpoint.",
        })
    for pz in UPGW["puzzles"]:
        world["puzzles"].append({
            "id": pz["id"], "name": pz["name"], "concept": pz["concept"], "clue": pz["clue"],
            "clue_text": pz.get("clue_text"), "interaction": pz.get("interaction"),
            "solution": pz.get("solution"), "scene": puzzle_scene[pz["id"]],
            "locations": [{"area": l["area"], "area_name": l.get("area_name"), "role": l.get("role"),
                           "required": l.get("required", [])} for l in pz.get("locations", [])],
            "preview": pz.get("preview"),
        })

    # ---------- placements export
    world_placement = {
        "project": "THE FORGOTTEN", "engine": "Unity 6 LTS (URP)", "generated": "2026-12-22",
        "note": "Positions for optional prop re-instantiation / prefab placement. The upgraded area FBX meshes already contain these props. unity_pos = [-x, z, -y], rot_y = -rot.",
        "source": "exports/upgraded/placement/placements_CH*.json",
        "areas": placements,
    }

    # ---------- android optimisation plan
    android = {
        "project": "THE FORGOTTEN", "target": "Android ARM64 (low/mid-range first, 4 GB RAM class), URP",
        "note": "All numbers are targets/budgets from geometry counts. No Android device test was run. No FPS is claimed.",
        "urp_renderer": {
            "pipeline": "Universal Render Pipeline (URP) asset created by Editor script",
            "rendering_path": "Forward+ (falls back to Forward if unsupported)",
            "msaa": 2, "render_scale": 1.0, "hdr": False, "shadow_distance_m": 30,
            "main_light_shadow_res": 1024, "additional_light_shadow_res": 1024,
            "additional_lights_per_object": 4, "shadow_cascades": 1,
            "soft_shadows": "Quality: low/medium soft shadows on 2 key lights per area; most lights shadow off",
            "post_processing": "Bloom low, Vignette, Film grain; no motion blur, no depth of field, no SSR",
            "srp_batcher": True,
        },
        "quality": {"texture_quality": "half res for Android tier", "v_sync": 0, "anti_aliasing": "FXAA (no TAA on low tier)"},
        "textures": {"format": "ASTC 6x6 (4x4 for trim/UI if sharper needed)", "max_size": 512,
                     "normal_maps": "ASTC 6x6, sRGB off", "mipmaps": True, "streaming": "optional; total is < 12 MB"},
        "lod": {"transition_heights": {"lod0": 0.60, "lod1": 0.25, "lod2": 0.08, "culled": 0.01},
                "cull_distance_m": {"large_architecture": "always", "props": "45-70", "small_props": "35"},
                "lod1_reduction": UPGW["assets"].get("tri_reduction_lod1_pct"),
                "lod2_reduction": UPGW["assets"].get("tri_reduction_lod2_pct")},
        "batching": {"gpu_instancing": True, "static_batching": True,
                     "static_flags": "BatchingStatic + OccludeeStatic + ReflectionProbeStatic on architecture and fixed props; ContributeGI for bake",
                     "instanced_props": "repeated kit props (boxes, pallets, papers, puddles, symbol boxes) via GPU instancing or BatchRendererGroup later"},
        "occlusion": {"occlusion_culling": True, "bake": "Occlusion Culling bake in Unity after scene import",
                      "data_source": "per-area bounds + portal visibility (exports/placement/level_streaming.json)"},
        "streaming": {"method": "additive SceneManager loading + optional Addressables",
                      "load_distance_m": 25, "unload_distance_m": 45,
                      "loaded_set": "current area + connected corridors/secrets + next area",
                      "memory_budget_mb": {"area_scene_meshes": 24, "textures_shared": 12, "materials": 2,
                                            "lightmaps_per_chapter": "128-192 (1024-2048 lightmap atlas)", "total_scene_target": 64}},
        "lighting": {"mode": "Baked GI (Progressive CPU lightmapper) + Mixed lights; realtime shadows only on 1-2 key lights",
                     "lightmap_resolution": "2-4 texels/unit floors/walls, 1 texel/unit props",
                     "light_probes": "one LightProbeGroup per area (8-16 probes)",
                     "reflection_probes": "one Box/Sphere ReflectionProbe per area (128-256 px, realtime off)",
                     "fog": "Use URP fog (Fog Mode Exponential Squared, density per area fog.density) + additive fog cards/particles; no volumetric fog",
                     "lights": "176 base lights + upgraded lights; cap 8 active per area"},
        "collision": {"area": "COL_Axx_upgrade.fbx as MeshCollider (static, non-convex)", "corridors": "COL_CHn_upgrade.fbx in chapter scene",
                      "props": "BoxCollider from collider_boxes; thin overlays (floor finish, stains, signs) no collider",
                      "layer_matrix": "Environment=Default; props on layer 8 (Props) for future physics/gameplay"},
        "draw_calls": {"target": "<= 60 per area after static batching (area FBX is merged per area; <= 33 material batches max)",
                       "materials": "33 upgraded + 13 base + 1 emissive shared URP materials; SRP Batcher on"},
    }

    # ---------- write manifests
    matmap = build_material_map()
    texset = texture_settings()
    files = {
        os.path.join(OUT, "urp_material_map.json"): matmap,
        os.path.join(OUT, "texture_import_settings.json"): texset,
        os.path.join(OUT, "unity_world_manifest.json"): world,
        os.path.join(OUT, "unity_world_placement.json"): world_placement,
        os.path.join(OUT, "unity_asset_manifest.json"): {
            "project": "THE FORGOTTEN", "generated": "2026-12-22", "count": len(asset_manifest),
            "note": "Unity paths are relative to the Unity project root. Colliders are in Unity local space (metres).",
            "assets": asset_manifest},
        os.path.join(OUT, "unity_android_optimization.json"): android,
        os.path.join(OUT, "unity_scene_manifest.json"): {"project": "THE FORGOTTEN", "scenes": scenes},
        # copies inside the Unity project for the Editor script
        os.path.join(ASSETS, "Materials", "urp_material_map.json"): matmap,
        os.path.join(ASSETS, "Settings", "texture_import_settings.json"): texset,
        os.path.join(ASSETS, "Settings", "unity_world_manifest.json"): world,
        os.path.join(ASSETS, "Settings", "unity_asset_manifest.json"): {
            "project": "THE FORGOTTEN", "generated": "2026-12-22", "count": len(asset_manifest),
            "note": "Unity paths are relative to the Unity project root. Colliders are in Unity local space (metres).",
            "assets": asset_manifest},
        os.path.join(ASSETS, "Settings", "unity_android_optimization.json"): android,
        os.path.join(ASSETS, "Scenes", "scene_manifest.json"): {"project": "THE FORGOTTEN", "scenes": scenes},
        os.path.join(ASSETS, "Puzzles", "puzzle_manifest.json"): {"project": "THE FORGOTTEN", "puzzles": world["puzzles"]},
        os.path.join(ASSETS, "Resources", "world_manifest.json"): world,
    }
    for path, obj in files.items():
        ensure_dir(os.path.dirname(path))
        json.dump(obj, open(path, "w"), indent=1)
    # copy lights if the Blender export exists (dict form + list form for JsonUtility)
    lights_src = os.path.join(OUT, "unity_lights.json")
    if os.path.exists(lights_src):
        copy_file(lights_src, os.path.join(ASSETS, "Lighting", "unity_lights.json"))
        lj = json.load(open(lights_src))
        rooms_list = []
        for rid in sorted(lj.get("rooms", {})):
            rl = dict(lj["rooms"][rid])
            rooms_list.append({"id": rid, "type": rl.get("type"), "name": rl.get("name"), "lights": rl.get("lights", [])})
        json.dump({"project": "THE FORGOTTEN", "rooms": rooms_list},
                  open(os.path.join(ASSETS, "Settings", "unity_lights_unity.json"), "w"), indent=1)
    # audit copy
    audit_src = os.path.join(OUT, "unity_compat_audit.json")
    if os.path.exists(audit_src):
        copy_file(audit_src, os.path.join(OUT, "unity_compat_audit.json"))

    # ---------- Unity project files
    ensure_dir(os.path.join(UROOT, "Packages"))
    ensure_dir(os.path.join(UROOT, "ProjectSettings"))
    manifest = {
        "dependencies": {
            "com.unity.render-pipelines.universal": URP_PKG,
            "com.unity.addressables": ADDR_PKG,
            "com.unity.ugui": "2.0.0",
            "com.unity.modules.androidjni": "1.0.0",
            "com.unity.modules.animation": "1.0.0",
            "com.unity.modules.assetbundle": "1.0.0",
            "com.unity.modules.audio": "1.0.0",
            "com.unity.modules.imageconversion": "1.0.0",
            "com.unity.modules.imgui": "1.0.0",
            "com.unity.modules.jsonserialize": "1.0.0",
            "com.unity.modules.physics": "1.0.0",
            "com.unity.modules.screencapture": "1.0.0",
            "com.unity.modules.ui": "1.0.0",
            "com.unity.modules.uielements": "1.0.0",
            "com.unity.modules.umbra": "1.0.0",
            "com.unity.modules.unitywebrequest": "1.0.0",
            "com.unity.modules.video": "1.0.0",
        }
    }
    json.dump(manifest, open(os.path.join(UROOT, "Packages", "manifest.json"), "w"), indent=1)
    with open(os.path.join(UROOT, "ProjectSettings", "ProjectVersion.txt"), "w") as f:
        f.write(f"m_EditorVersion: {UNITY_VERSION}\nm_EditorVersionWithRevision: {UNITY_VERSION} ({UNITY_REVISION})\n")

    counts = {
        "area_fbx": len(area_files), "corridor_fbx": len(corridor_files), "secret_fbx": len(secret_files),
        "collision_fbx": len(glob.glob(os.path.join(ASSETS, "Environment", "Collision", "*.fbx"))),
        "prop_fbx": len(asset_manifest), "lod_fbx": 2 * len(asset_manifest),
        "textures": len(glob.glob(os.path.join(ASSETS, "Textures", "*.png"))),
        "materials_defined": len(matmap["materials"]), "scenes_planned": len(scenes),
    }
    json.dump(counts, open(os.path.join(OUT, "unity_prepare_counts.json"), "w"), indent=1)
    print("[unity_prepare] counts:", counts)
    print("[unity_prepare] DONE")


if __name__ == "__main__":
    build()
