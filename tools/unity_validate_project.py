"""THE FORGOTTEN - Unity project pre-import validation (no Unity license needed).

Checks that the prepared Unity project, manifests, Editor script paths and
material/LOD/collision references agree with the 4-chapter world layout.
Writes exports/unity/unity_prevalidation_report.json.
Exit code 0 = no errors, 1 = errors found.

Run from project root:  python3 tools/unity_validate_project.py
"""
import json, os, sys, glob, re, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
UPROOT = os.path.join(ROOT, "unity", "THE_FORGOTTEN")
ASSETS = os.path.join(UPROOT, "Assets", "THE_FORGOTTEN")
OUT = os.path.join(ROOT, "exports", "unity")
CORR = os.path.join(ROOT, "unity_work", "corrections")

errors, warnings, checks = [], [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def J(rel):
    p = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
    return json.load(open(p))


def asset_path(rel):
    """'Assets/THE_FORGOTTEN/...' -> absolute path inside the Unity project."""
    return os.path.join(UPROOT, rel.replace("/", os.sep))


def need_asset(rel, label):
    if not rel:
        err(f"{label}: empty path")
        return None
    p = asset_path(rel)
    if not os.path.exists(p):
        err(f"{label}: missing file {rel}")
        return None
    return p


def check(name, fn):
    before = len(errors)
    try:
        n = fn()
    except Exception as e:
        err(f"{name}: exception {type(e).__name__}: {e}")
        n = 0
    checks.append({"check": name, "ok": len(errors) == before, "items": n, "new_errors": len(errors) - before})


world = J(os.path.join(OUT, "unity_world_manifest.json"))
scenes_doc = J(os.path.join(OUT, "unity_scene_manifest.json"))
assets_doc = J(os.path.join(OUT, "unity_asset_manifest.json"))
mats_doc = J(os.path.join(OUT, "urp_material_map.json"))
texs_doc = J(os.path.join(OUT, "texture_import_settings.json"))
lights_doc = J(os.path.join(ASSETS, "Settings", "unity_lights_unity.json"))
layout = J(os.path.join(ROOT, "layout", "world_layout.json"))
counts_prev = J(os.path.join(OUT, "unity_prepare_counts.json"))

scenes = scenes_doc["scenes"]
by_name = {s["name"]: s for s in scenes}
mat_names = {m["name"]: m for m in mats_doc["materials"]}
tex_files = {t["file"] for t in texs_doc["textures"]}
CS = os.path.join(ASSETS, "Editor", "TheForgottenSetup.cs")


# 1. copies of manifests inside the Unity project match exports/unity
def c_manifest_copies():
    pairs = [
        ("urp_material_map.json", os.path.join(ASSETS, "Materials", "urp_material_map.json")),
        ("unity_world_manifest.json", os.path.join(ASSETS, "Settings", "unity_world_manifest.json")),
        ("unity_asset_manifest.json", os.path.join(ASSETS, "Settings", "unity_asset_manifest.json")),
        ("texture_import_settings.json", os.path.join(ASSETS, "Settings", "texture_import_settings.json")),
        ("unity_scene_manifest.json", os.path.join(ASSETS, "Scenes", "scene_manifest.json")),
    ]
    n = 0
    for a, b in pairs:
        pa = os.path.join(OUT, a)
        if not os.path.exists(b):
            err(f"missing in-project manifest {os.path.relpath(b, ROOT)}")
            continue
        if open(pa, "rb").read() != open(b, "rb").read():
            err(f"in-project manifest differs from exports/unity: {os.path.basename(b)}")
        n += 1
    w2 = os.path.join(ASSETS, "Resources", "world_manifest.json")
    if not os.path.exists(w2) or open(w2, "rb").read() != open(os.path.join(OUT, "unity_world_manifest.json"), "rb").read():
        err("Resources/world_manifest.json differs from unity_world_manifest.json")
    return n


# 2. 67-scene structure and 5 main scenes
EXPECT_TYPES = {"persistent": 1, "chapter": 4, "area": 24, "corridor": 24, "secret_room": 6, "puzzle": 8}
MAIN = ["Boot", "Chapter01_TheArrival", "Chapter02_ThePlayground", "Chapter03_TheDescent", "Chapter04_TheForgottenTruth"]


def c_scene_structure():
    if len(scenes) != 67:
        err(f"scene count is {len(scenes)}, expected 67")
    names = [s["name"] for s in scenes]
    if len(set(names)) != len(names):
        err("duplicate scene names")
    paths = [s["path"] for s in scenes]
    if len(set(paths)) != len(paths):
        err("duplicate scene paths")
    tc = {k: 0 for k in EXPECT_TYPES}
    for s in scenes:
        t = s.get("type")
        if t not in EXPECT_TYPES:
            err(f"scene {s.get('name')}: unknown type {t}")
            continue
        tc[t] += 1
        if not s.get("path", "").startswith("Assets/THE_FORGOTTEN/Scenes/") or not s["path"].endswith(".unity"):
            err(f"scene {s['name']}: bad path {s.get('path')}")
    for t, exp in EXPECT_TYPES.items():
        if tc[t] != exp:
            err(f"scene type {t}: {tc[t]} scenes, expected {exp}")
    for m in MAIN:
        if m not in by_name:
            err(f"main scene missing: {m}")
    order = [s["name"] for s in scenes[:5]]
    if order != MAIN:
        err(f"first five scenes are {order}, expected {MAIN}")
    if by_name.get("Boot", {}).get("type") != "persistent":
        err("Boot is not type persistent")
    for i, m in enumerate(MAIN[1:], start=1):
        s = by_name.get(m, {})
        if s.get("type") != "chapter" or s.get("chapter") != i:
            err(f"{m}: expected type chapter, chapter {i}")
        need_asset(s.get("collision_fbx"), f"scene {m} collision_fbx")
        if not (s.get("areas") and s.get("corridors") and s.get("secrets")):
            err(f"{m}: empty areas/corridors/secrets list")
    return len(scenes)


# 3. geometry / collision / lights / adjacency references of every scene
def c_scene_refs():
    areas = {a["id"]: a for a in layout["areas"]}
    corrs = {c["id"]: c for c in layout["corridors"]}
    secrs = {s["id"]: s for s in layout["secret_rooms"]}
    rooms = {r["id"]: r for r in lights_doc["rooms"]}
    ch_areas = {int(k): set(v["areas"]) for k, v in world["chapters"].items()}
    ch_corrs = {int(k): set(v["corridors"]) for k, v in world["chapters"].items()}
    ch_secrs = {int(k): set(v["secret_rooms"]) for k, v in world["chapters"].items()}
    seen = {"area": set(), "corridor": set(), "secret_room": set(), "puzzle": set()}
    n = 0
    for s in scenes:
        t = s["type"]
        sid = s.get("id")
        if t in ("area", "corridor", "secret_room", "puzzle"):
            if not sid:
                err(f"scene {s['name']}: no id")
            if sid in seen[t]:
                err(f"duplicate {t} id {sid}")
            seen[t].add(sid)
        if t == "area":
            if sid not in areas:
                err(f"area scene {sid} not in layout")
                continue
            if s.get("chapter") != areas[sid]["chapter"]:
                err(f"area {sid}: scene chapter {s.get('chapter')} != layout {areas[sid]['chapter']}")
            if sid not in ch_areas.get(s["chapter"], set()):
                err(f"area {sid}: not listed in chapter {s['chapter']} areas")
            p = need_asset(s.get("fbx"), f"area {sid} fbx"); n += 1 if p else 0
            if p and os.path.dirname(p) != os.path.join(ASSETS, "Environment", "Architecture"):
                err(f"area {sid}: FBX not in Environment/Architecture")
            need_asset(s.get("collision_fbx"), f"area {sid} collision_fbx")
            if s.get("lights_key") not in rooms:
                err(f"area {sid}: lights_key {s.get('lights_key')} not in lights")
        elif t == "corridor":
            if sid not in corrs:
                err(f"corridor scene {sid} not in layout")
                continue
            if sid not in ch_corrs.get(s["chapter"], set()):
                err(f"corridor {sid}: not listed in chapter {s['chapter']} corridors")
            p = need_asset(s.get("fbx"), f"corridor {sid} fbx"); n += 1 if p else 0
            if p and os.path.dirname(p) != os.path.join(ASSETS, "Environment", "Corridors"):
                err(f"corridor {sid}: FBX not in Environment/Corridors")
            if s.get("lights_key") not in rooms:
                err(f"corridor {sid}: lights_key not in lights")
        elif t == "secret_room":
            if sid not in secrs:
                err(f"secret scene {sid} not in layout")
                continue
            if sid not in ch_secrs.get(s["chapter"], set()):
                err(f"secret {sid}: not listed in chapter {s['chapter']} secret_rooms")
            if s.get("parent_area") not in areas:
                err(f"secret {sid}: parent_area {s.get('parent_area')} unknown")
            if s.get("parent_area") and secrs[sid]["parent_area"] != s.get("parent_area"):
                err(f"secret {sid}: parent_area differs from layout")
            p = need_asset(s.get("fbx"), f"secret {sid} fbx"); n += 1 if p else 0
            if p and os.path.dirname(p) != os.path.join(ASSETS, "Environment", "SecretRooms"):
                err(f"secret {sid}: FBX not in Environment/SecretRooms")
            if s.get("lights_key") not in rooms:
                err(f"secret {sid}: lights_key not in lights")
        elif t == "puzzle":
            for a in s.get("areas", []):
                if a not in areas:
                    err(f"puzzle {sid}: area {a} unknown")
        # adjacency
        allrooms = set(areas) | set(corrs) | set(secrs)
        for c in s.get("connected", []):
            if c not in allrooms:
                err(f"scene {s['name']}: connected id {c} unknown")
            elif sid in allrooms:
                other = next((x for x in scenes if x.get("id") == c), None)
                if other and sid not in other.get("connected", []):
                    err(f"adjacency not symmetric: {sid} -> {c}")
    for t, exp in (("area", 24), ("corridor", 24), ("secret_room", 6), ("puzzle", 8)):
        if len(seen[t]) != exp:
            err(f"{t}: {len(seen[t])} distinct ids, expected {exp}")
    # chapter scene lists equal layout chapter assignment
    expected_corr = {int(k): set(v["corridors"]) for k, v in world["chapters"].items()}
    for s in scenes:
        if s["type"] == "corridor" and s.get("id"):
            want = next((ch for ch, ids in expected_corr.items() if s["id"] in ids), None)
            if want != s.get("chapter"):
                err(f"corridor {s['id']}: chapter {s.get('chapter')} but listed in chapters {[ch for ch, ids in expected_corr.items() if s['id'] in ids]}")
    return n


# 4. world manifest counts and names vs scene manifest
def c_world_manifest():
    c = world["counts"]
    for k, exp in (("areas", 24), ("corridors", 24), ("secret_rooms", 6), ("portals", None), ("puzzles", 8), ("scenes", 67)):
        if exp is not None and c.get(k) != exp:
            err(f"world counts.{k}={c.get(k)}, expected {exp}")
    sn = world["scene_names"]
    for a in world["areas"]:
        if a["scene"] != sn["areas"].get(a["id"]) or a["scene"] not in by_name:
            err(f"world area {a['id']}: scene name mismatch")
        need_asset(a.get("fbx"), f"world area {a['id']}")
        need_asset(a.get("collision_fbx"), f"world area {a['id']} collision")
    for c_ in world["corridors"]:
        if c_["scene"] != sn["corridors"].get(c_["id"]) or c_["scene"] not in by_name:
            err(f"world corridor {c_['id']}: scene name mismatch")
        need_asset(c_.get("fbx"), f"world corridor {c_['id']}")
    for s_ in world["secret_rooms"]:
        if s_["scene"] != sn["secret_rooms"].get(s_["id"]) or s_["scene"] not in by_name:
            err(f"world secret {s_['id']}: scene name mismatch")
        need_asset(s_.get("fbx"), f"world secret {s_['id']}")
    for p in world["puzzles"]:
        if p["scene"] != sn["puzzles"].get(p["id"]) or p["scene"] not in by_name:
            err(f"world puzzle {p['id']}: scene name mismatch")
    # portals reference valid rooms
    valid = {a["id"] for a in layout["areas"]} | {c_["id"] for c_ in layout["corridors"]} | {s_["id"] for s_ in layout["secret_rooms"]}
    for pt in world["portals"]:
        if pt["from"] not in valid or pt["to"] not in valid:
            err(f"portal {pt.get('id')}: unknown room {pt['from']} -> {pt['to']}")
    return len(world["areas"]) + len(world["corridors"]) + len(world["secret_rooms"])


# 5. asset manifest: FBX, LOD, collision, material refs
def c_assets():
    n = 0
    if len(assets_doc["assets"]) != 50:
        err(f"asset manifest has {len(assets_doc['assets'])} assets, expected 50")
    for a in assets_doc["assets"]:
        nm = a["asset"]
        for key, label in (("fbx", "fbx"), ("lod1", "lod1"), ("lod2", "lod2")):
            p = need_asset(a.get(key), f"asset {nm} {label}")
            if p and a.get(key) and os.path.basename(p) != (nm + ".fbx" if key == "fbx" else nm + "_" + {"lod1": "LOD1", "lod2": "LOD2"}[key] + ".fbx"):
                err(f"asset {nm}: {label} filename mismatch {os.path.basename(p)}")
        for m in a.get("materials", []):
            if m not in mat_names and m not in ("M_emissive",):
                err(f"asset {nm}: material {m} not defined in material map")
        for i, b in enumerate(a.get("colliders", [])):
            if len(b.get("center", [])) != 3 or len(b.get("size", [])) != 3:
                err(f"asset {nm}: collider {i} malformed")
            elif any(v <= 0 for v in b["size"]):
                err(f"asset {nm}: collider {i} has non-positive size {b['size']}")
        if a["kind"] == "clue_board_experiment":
            cols = path = None
            if a["kind"] in ("clue_board_experiment", "clue_board_gauges", "clue_board_sequence", "clue_board_switches", "clue_board_symbols", "fuse_item") and a.get("is_static"):
                err(f"asset {nm}: interactive asset marked static")
        cat = a.get("category")
        if f"/Props/{cat}/" not in a.get("fbx", ""):
            err(f"asset {nm}: fbx category {cat} path mismatch {a.get('fbx')}")
        n += 1
    prop_fbx = [p for p in glob.glob(os.path.join(ASSETS, "Props", "*", "*.fbx"))]
    if len(prop_fbx) != 50:
        err(f"folder Props/<category>: {len(prop_fbx)} FBX, expected 50")
    for a in assets_doc["assets"]:
        if a.get("category") not in ("Industrial", "Toys", "Medical", "Electrical"):
            err(f"asset {a['asset']}: bad category {a.get('category')}")
    for folder, exp in (("Props/LODs/LOD1", 50), ("Props/LODs/LOD2", 50),
                        ("Environment/Architecture", 24), ("Environment/Corridors", 24),
                        ("Environment/SecretRooms", 6), ("Environment/Collision", 28), ("Textures", 30)):
        c = len(glob.glob(os.path.join(ASSETS, folder, "*.*")))
        if c != exp:
            err(f"folder {folder}: {c} files, expected {exp}")
    for p in glob.glob(os.path.join(ASSETS, "Props", "*", "*.meta")) + glob.glob(os.path.join(ASSETS, "Props", "*", "*")):
        pass
    return n


# 6. material map and textures
def c_materials():
    n = 0
    for m in mats_doc["materials"]:
        if m.get("shader") != "Universal Render Pipeline/Lit":
            err(f"material {m.get('name')}: shader {m.get('shader')}")
        for k in ("base_map", "normal_map"):
            if m.get(k) and m[k] not in tex_files:
                err(f"material {m.get('name')}: {k} {m[k]} not in texture settings")
            if m.get(k) and not os.path.exists(os.path.join(ASSETS, "Textures", m[k])):
                err(f"material {m.get('name')}: {k} texture file missing {m[k]}")
        for k in ("base_color",):
            if len(m.get(k, [])) != 4:
                err(f"material {m.get('name')}: {k} not RGBA")
        n += 1
    for t in texs_doc["textures"]:
        if not os.path.exists(os.path.join(ASSETS, "Textures", t["file"])):
            err(f"texture setting for missing file {t['file']}")
        if t.get("android_format") not in ("ASTC_6x6", "ASTC_4x4"):
            err(f"texture {t['file']}: android_format {t.get('android_format')}")
    if len(mats_doc["materials"]) != 53:
        err(f"material map has {len(mats_doc['materials'])} materials, expected 53")
    return n


# 7. Editor script: paths, JSON contract, known bad symbols
def c_editor_script():
    if not os.path.exists(CS):
        err("Editor/TheForgottenSetup.cs missing")
        return 0
    src = open(CS).read()
    n = 0
    # paths loaded by the script
    refs = {
        'MATERIALS + "/urp_material_map.json"': os.path.join(ASSETS, "Materials", "urp_material_map.json"),
        'SETTINGS + "/texture_import_settings.json"': os.path.join(ASSETS, "Settings", "texture_import_settings.json"),
        'SETTINGS + "/unity_asset_manifest.json"': os.path.join(ASSETS, "Settings", "unity_asset_manifest.json"),
        'SETTINGS + "/unity_lights_unity.json"': os.path.join(ASSETS, "Settings", "unity_lights_unity.json"),
        'SCENES + "/scene_manifest.json"': os.path.join(ASSETS, "Scenes", "scene_manifest.json"),
        'ROOT + "/Resources/world_manifest.json"': os.path.join(ASSETS, "Resources", "world_manifest.json"),
    }
    for lit, path in refs.items():
        if lit not in src:
            err(f"Editor script: expected literal {lit} not found")
        if not os.path.exists(path):
            err(f"Editor script path missing on disk: {os.path.relpath(path, ROOT)}")
        n += 1
    # C# classes used with JsonUtility must have matching JSON keys
    def fields(cls):
        m = re.search(r"class\s+" + cls + r"\s*\{([^}]*)\}", src, re.S)
        if not m:
            err(f"Editor script: class {cls} not found")
            return []
        return re.findall(r"public\s+[\w\[\]<>\.]+\s+(\w+)\s*;", m.group(1))

    def keys(obj):
        if isinstance(obj, dict):
            return set(obj.keys())
        return set()

    contract = [
        ("MatDef", keys(mats_doc["materials"][0]), mats_doc["materials"]),
        ("AssetManifest", {"assets"}, [assets_doc]),
        ("SceneManifest", {"scenes"}, [scenes_doc]),
        ("LightRooms", {"rooms"}, [lights_doc]),
        ("TextureSettingsSet", {"textures"}, [texs_doc]),
    ]
    for cls, jkeys, sample_objs in contract:
        f = set(fields(cls))
        miss = f - jkeys
        if miss:
            warn(f"Editor {cls}: JSON key(s) not present at top level: {sorted(miss)}")
        n += 1
    # inner JSON object keys vs fields
    inner = [
        ("MatDef", fields("MatDef"), mats_doc["materials"][0]),
        ("AssetDef", fields("AssetDef"), assets_doc["assets"][0]),
        ("SceneDef", fields("SceneDef"), next(s for s in scenes if s["type"] == "area")),
        ("RoomLights", fields("RoomLights"), lights_doc["rooms"][0]),
        ("LightDef", fields("LightDef"), next(r for r in lights_doc["rooms"] if r["lights"])["lights"][0]),
        ("TexDef", fields("TexDef"), texs_doc["textures"][0]),
    ]
    for cls, f, obj in inner:
        missing = [x for x in f if x not in obj]
        if missing:
            warn(f"Editor {cls}: JSON object lacks field(s) {missing} (JsonUtility default; check if used)")
        n += 1
    # bad symbols checked against Unity 6000.3.10f1 managed DLLs
    if re.search(r"\bOccludestatic\b", src):
        err("Editor script: invalid symbol StaticEditorFlags.Occludestatic")
    for good in ("OccluderStatic", "OccludeeStatic", "ContributeGI", "ReflectionProbeStatic"):
        if good not in src:
            warn(f"Editor script: expected static flag {good} not used")
    if "public static void BuildAll()" not in src or 'namespace TheForgotten.EditorTools' not in src:
        err("Editor script: BuildAll entry point / namespace missing")
    if "UnityEngine.Rendering.Universal" not in src:
        err("Editor script: URP namespace missing")
    # runtime scripts exist and StreamingController class is present
    sc = os.path.join(ASSETS, "Scripts", "TheForgottenStreamingController.cs")
    if not os.path.exists(sc):
        err("runtime script TheForgottenStreamingController.cs missing")
    elif "class TheForgottenStreamingController" not in open(sc).read():
        err("runtime class TheForgottenStreamingController not found")
    else:
        n += 1
    # project settings
    pv = open(os.path.join(UPROOT, "ProjectSettings", "ProjectVersion.txt")).read()
    if "6000.3.10f1" not in pv or "e35f0c77bd8e" not in pv:
        err(f"ProjectVersion.txt unexpected: {pv.strip()}")
    man = json.load(open(os.path.join(UPROOT, "Packages", "manifest.json")))
    deps = man["dependencies"]
    for p in ("com.unity.render-pipelines.universal", "com.unity.addressables", "com.unity.modules.androidjni"):
        if p not in deps:
            err(f"Packages/manifest.json missing {p}")
    return n


# 8. corrected Unity-only assets present and distinct from generic exports
def c_corrections():
    n = 0
    for sub, folder in (("areas", "Environment/Architecture"), ("corridors", "Environment/Corridors")):
        for p in sorted(glob.glob(os.path.join(CORR, sub, "*.fbx"))):
            q = os.path.join(ASSETS, folder, os.path.basename(p))
            if not os.path.exists(q):
                err(f"corrected FBX not copied into Unity project: {folder}/{os.path.basename(p)}")
                continue
            if hashlib.sha256(open(p, "rb").read()).digest() != hashlib.sha256(open(q, "rb").read()).digest():
                err(f"Unity project copy differs from correction: {folder}/{os.path.basename(p)}")
            n += 1
    if n != 28:
        err(f"expected 28 corrected FBX in Unity project (6 areas + 22 corridors), found {n}")
    return n


# 9. counts file vs actual
def c_counts():
    expected = {"area_fbx": 24, "corridor_fbx": 24, "secret_fbx": 6, "collision_fbx": 28, "prop_fbx": 50,
                "lod_fbx": 100, "textures": 30, "materials_defined": 53, "scenes_planned": 67}
    for k, v in expected.items():
        if counts_prev.get(k) != v:
            err(f"unity_prepare_counts.{k}={counts_prev.get(k)}, expected {v}")
    return len(expected)


for nm, fn in (("manifest copies", c_manifest_copies), ("67-scene structure and 5 main scenes", c_scene_structure),
               ("scene references (FBX, collision, lights, adjacency)", c_scene_refs),
               ("world manifest consistency", c_world_manifest), ("asset manifest (FBX, LOD, colliders, materials)", c_assets),
               ("material map and texture settings", c_materials), ("Editor script and project settings", c_editor_script),
               ("corrected FBX in Unity project", c_corrections), ("preparation counts", c_counts)):
    check(nm, fn)

report = {
    "project": "THE FORGOTTEN", "unity_version": "6000.3.10f1", "unity_run": False,
    "note": "Static pre-import validation only. Unity Editor import itself was NOT run (no valid Unity license).",
    "errors": errors, "warnings": warnings, "checks": checks,
    "result": "PASS" if not errors else "FAIL",
}
json.dump(report, open(os.path.join(OUT, "unity_prevalidation_report.json"), "w"), indent=1)
print("[validate] checks:", len(checks), "errors:", len(errors), "warnings:", len(warnings), "=>", report["result"])
for c in checks:
    print("  %-6s %-55s items=%d new_errors=%d" % ("OK" if c["ok"] else "FAIL", c["check"], c["items"], c["new_errors"]))
for e in errors:
    print("  ERROR:", e)
for w in warnings[:20]:
    print("  WARN:", w)
sys.exit(1 if errors else 0)
