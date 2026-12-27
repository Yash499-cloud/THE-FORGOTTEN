"""THE FORGOTTEN - Pre-Editor readiness review (static, no Unity license needed).

Covers:
  A. Android device-test preparation checklist + Editor/URP/player settings audit
  B. Environment quality review of 24 areas + 24 corridors (previews + asset data)
  C. Puzzle (8) and secret-room (6) readiness + puzzle-to-room reference manifest
  D. Android performance risk review (draw calls, materials, textures, meshes,
     colliders, LODs, shadow lights)

No Unity Editor, no APK build and no device test is done here. All checks read
existing project files only. Outputs go to exports/unity/ and the puzzle-room
manifest is also copied into the Unity project (Puzzles/).

Run from project root:  python3 tools/unity_preeditor_review.py
Exit code 0 = all hard checks pass, 1 = a hard check failed.
"""
import json, os, re, glob, struct, math, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
UPROOT = os.path.join(ROOT, "unity", "THE_FORGOTTEN")
ASSETS = os.path.join(UPROOT, "Assets", "THE_FORGOTTEN")
OUT = os.path.join(ROOT, "exports", "unity")
UPG = os.path.join(ROOT, "exports", "upgraded")

GEN = "2026-12-23"
errors = []


def J(p):
    return json.load(open(p, encoding="utf-8"))


world = J(os.path.join(OUT, "unity_world_manifest.json"))
scenes_doc = J(os.path.join(OUT, "unity_scene_manifest.json"))
assets_doc = J(os.path.join(OUT, "unity_asset_manifest.json"))
texs_doc = J(os.path.join(OUT, "texture_import_settings.json"))
mats_doc = J(os.path.join(OUT, "urp_material_map.json"))
lights_doc = J(os.path.join(ASSETS, "Settings", "unity_lights_unity.json"))
toolchain = J(os.path.join(OUT, "unity_android_toolchain.json"))
audit = J(os.path.join(OUT, "unity_final_asset_audit.json"))
layout = J(os.path.join(ROOT, "layout", "world_layout.json"))
upgw = J(os.path.join(UPG, "world_placement_upgraded.json"))
world_places = J(os.path.join(OUT, "unity_world_placement.json"))
SCENE_CS = open(os.path.join(ASSETS, "Editor", "TheForgottenSetup.cs"), encoding="utf-8").read()

scenes = scenes_doc["scenes"]
scene_by_id = {s.get("id"): s for s in scenes if s.get("id")}
scene_names = {s["name"] for s in scenes}
rooms_lights = {r["id"]: r for r in lights_doc["rooms"]}
upg_secrets = {s["id"]: s for s in upgw["secret_rooms"]}
upgw_areas = {a["id"]: a for a in upgw["areas"]}
asset_by_kind = {a["kind"]: a for a in assets_doc["assets"]}
asset_meta = {a["kind"]: a for a in upgw["assets"]} if isinstance(upgw.get("assets"), list) else {}
L = {c["id"]: c for c in layout["corridors"]}
LA = {a["id"]: a for a in layout["areas"]}
LS = {s["id"]: s for s in layout["secret_rooms"]}
audit_files = audit["files"]

prop_counts = {}
doc_pos = {}
for p in sorted(glob.glob(os.path.join(UPG, "placement", "placements_CH*.json"))):
    d = J(p)
    for rid, rec in d.get("rooms", {}).items():
        prop_counts[rid] = {}
        for e in rec.get("placed", []):
            prop_counts[rid][e["kind"]] = prop_counts[rid].get(e["kind"], 0) + 1
            if e["kind"] == "hidden_document":
                doc_pos[rid] = [e["x"], e["y"], e["z"]]


def afile(substr):
    for f in audit_files:
        if substr in f["file"]:
            return f
    return None


def area_audit(aid):
    return afile("/Architecture/%s_" % aid)


def corridor_audit(cid):
    return afile("/Corridors/%s_" % cid)


def secret_audit(sid):
    return afile("/SecretRooms/%s_" % sid)


def lights_of(rid):
    return rooms_lights.get(rid, {}).get("lights", [])


def shadow_count(lights, cap):
    """Number of lights that keep realtime shadows (uniform rule used by the Editor script)."""
    elig = sorted([l for l in lights if l.get("shadow")], key=lambda l: -l.get("power_w", 0))
    return min(len(elig), cap)


def fbx_strings(path):
    b = open(path, "rb").read()
    return set(m.group(0).decode("latin1") for m in re.finditer(rb"[A-Za-z0-9_\.]{3,90}", b))


def placed_in_fbx(strings, room, kind):
    pat = re.compile(r"^UPG_%s_%s_(\d+)$" % (re.escape(room), re.escape(kind)))
    idx = sorted({m.group(1) for m in (pat.match(s) for s in strings) if m}, key=int)
    if idx:
        return ["UPG_%s_%s_%s" % (room, kind, i) for i in idx]
    pat2 = re.compile(r"^SMU_%s(\.\d+)?$" % re.escape(kind))
    return sorted(s for s in strings if pat2.match(s))


# =====================================================================
# A. Android device-test preparation
# =====================================================================
def has(s):
    return s in SCENE_CS


script_items = [
    ("unity_editor", "Unity Editor version", "6000.3.10f1 (revision e35f0c77bd8e)",
     open(os.path.join(UPROOT, "ProjectSettings", "ProjectVersion.txt")).read().strip().replace("\n", "; "),
     "ProjectSettings/ProjectVersion.txt", "configured"),
    ("package_id", "Application id", "com.novatoy.theforgotten",
     "com.novatoy.theforgotten" if has('"com.novatoy.theforgotten"') else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("scripting_backend", "Scripting backend", "IL2CPP",
     "IL2CPP" if has("ScriptingImplementation.IL2CPP") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("il2cpp_config", "IL2CPP compiler configuration", "Release",
     "Release" if has("Il2CppCompilerConfiguration.Release") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("arch", "CPU architecture", "ARM64 only", "ARM64" if has("AndroidArchitecture.ARM64") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("min_sdk", "Minimum Android API", "26 (Android 8.0)", "26" if has("AndroidApiLevel26") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("target_sdk", "Target Android API", "36 (Android 16)",
     "36" if has("AndroidApiLevel36") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("texture_compression", "Texture compression", "ASTC 6x6 (per-texture override)",
     "ASTC" if has("MobileTextureSubtarget.ASTC") and has("TextureImporterFormat.ASTC_6x6") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings + ApplyTextureSettings", "configured_in_script"),
    ("graphics_api", "Graphics API", "Vulkan first, OpenGLES3 fallback",
     "Vulkan + OpenGLES3" if has("GraphicsDeviceType.Vulkan") and has("GraphicsDeviceType.OpenGLES3") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("color_space", "Colour space", "Linear", "Linear" if has("ColorSpace.Linear") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("strip", "Engine code stripping", "On; managed stripping Medium",
     "On / Medium" if has("stripEngineCode = true") and has("ManagedStrippingLevel.Medium") else "missing",
     "TheForgottenSetup.ConfigurePlayerSettings", "configured_in_script"),
    ("shadow_budget", "Realtime shadow lights", "<= 2 per area, <= 1 per corridor/secret",
     "cap %d / %d" % (2, 1) if has("AreaShadowLights") and has("CorridorShadowLights") else "missing",
     "TheForgottenSetup.AddLights", "configured_in_script"),
    ("atmosphere", "Per-area ambient + fog", "From world manifest (ambient_rgb, fog.density)",
     "applied" if has("ApplyAtmosphere") and has("RenderSettings.fogDensity") else "missing",
     "TheForgottenSetup.ApplyAtmosphere", "configured_in_script"),
    ("urp_msaa", "URP MSAA", "2x", "2" if has('"m_MSAA", 2') else "missing",
     "TheForgottenSetup.BuildUrpAssets", "configured_in_script"),
    ("urp_hdr", "URP HDR", "Off on mobile tier", "off" if has('"m_SupportsHDR", false') else "missing",
     "TheForgottenSetup.BuildUrpAssets", "configured_in_script"),
    ("urp_shadows", "URP shadow settings", "1024 maps, 30 m distance, 1 cascade",
     "1024 / 30 m / 1" if has('"m_MainLightShadowmapResolution", 1024') and has('"m_ShadowDistance", 30f') else "missing",
     "TheForgottenSetup.BuildUrpAssets", "configured_in_script"),
    ("android_module", "Android Build Support module", "Installed and binaries verified",
     "installed + verified on Colab T4 (see unity_android_toolchain.json)" if toolchain.get("installed_and_verified") else "not verified",
     "exports/unity/unity_android_toolchain.json", "verified_outside_editor"),
]
items = [dict(id=a, group="player_or_urp", setting=b, expected=c, actual=d, evidence=e, status=f)
         for a, b, c, d, e, f in script_items]
for it in items:
    if it["actual"] == "missing":
        errors.append("Android setting missing in Editor script: %s (%s)" % (it["setting"], it["id"]))

# device-test checklist (to be executed by a person with a build and a device)
device_steps = [
    ("DT01", "Build install", "Build the ARM64 APK from the licensed Editor (TheForgottenSetup.BuildAll, then Android build). Install with `adb install -r <apk>`.", "Install completes; package com.novatoy.theforgotten appears in `adb shell pm list packages`."),
    ("DT02", "API level", "Run `adb shell getprop ro.build.version.sdk` and `adb shell dumpsys package com.novatoy.theforgotten | grep -E 'minSdk|targetSdk'`.", "minSdk 26, targetSdk 36, device API >= 26."),
    ("DT03", "ABI", "Run `adb shell dumpsys package com.novatoy.theforgotten | grep primaryCpuAbi` (or check lib/arm64-v8a in the APK).", "arm64-v8a present; no x86 or armeabi-v7a native lib required."),
    ("DT04", "Graphics API", "Check `adb logcat` at launch for the Unity graphics device line.", "Vulkan device reported; if the device lacks Vulkan, OpenGLES3 is used without a crash."),
    ("DT05", "First launch", "Launch from the home screen; wait for Boot scene.", "No crash or black screen; logcat has no FATAL EXCEPTION."),
    ("DT06", "Scene load", "Use the streaming controller or move through A01 -> A02 -> C01.", "Area, corridor and collision geometry appear; no missing pink materials."),
    ("DT07", "Frame time (baseline)", "Record 60 s in one area with the Unity Profiler attached or `adb shell dumpsys gfxinfo`.", "Record measured average FPS and worst frame; compare after optimizations. No FPS is claimed until measured."),
    ("DT08", "Memory", "Record `adb shell dumpsys meminfo com.novatoy.theforgotten` after one chapter load.", "Record total PSS, native heap and graphics memory; watch for growth while changing rooms."),
    ("DT09", "Textures", "Check a material on device (Frame Debugger or RenderDoc).", "ASTC textures show sharp, correct colours; normal maps not washed out."),
    ("DT10", "Lighting and fog", "Compare 2-3 views with the Blender previews in exports/upgraded/previews/areas.", "Dark horror mood kept; depth readable; no area is fully black."),
    ("DT11", "Urp settings", "Open Settings/THE_FORGOTTEN_URP.asset in the Editor and inspect on device.", "MSAA 2, HDR off, shadow distance 30 m, no additional-light shadows beyond the 2 key lights per area."),
    ("DT12", "Thermals", "Play 10 minutes across one chapter; watch `adb shell dumpsys thermalservice` or device temperature.", "No thermal throttling warning; FPS stays within the recorded range."),
    ("DT13", "Collision", "Walk the area edges, doors and C12 stair rails.", "Player does not fall through floors or walls; rail blocks the stair sides."),
    ("DT14", "Puzzle props", "Visit A03, A05, A07, A08, A09, A12, A13, A19, A22.", "Clue boards and puzzle props are visible and readable; no puzzle logic is expected yet."),
    ("DT15", "Secrets", "Find S01..S06 hidden doors from A06, A10, A16, A19, A22, A24.", "Each secret room opens, is lit and contains one hidden_document prop."),
    ("DT16", "Build size", "Record APK/AAB size and `adb shell dumpsys package` code path size.", "Record actual size; compare with next build (no size claim before the build)."),
]
device_checklist = [{"id": a, "step": b, "action": c, "pass_criteria": d, "status": "pending_build_and_device"}
                    for a, b, c, d in device_steps]

urp_recommended = {
    "target": "mid-range Android (4 GB RAM class), URP, 60 fps goal, dark realistic horror",
    "renderer": {
        "rendering_path": "Forward+ (URP 17); falls back to Forward when unsupported",
        "msaa": 2, "render_scale": 0.85,
        "render_scale_note": "0.85 is a safe starting value for mid-range; raise to 1.0 only if the measured frame time allows.",
        "hdr": False, "srp_batcher": True, "gpu_instancing": True,
        "shadow_distance_m": 30, "main_light_shadowmap": 1024, "additional_light_shadowmap": 1024,
        "additional_lights_per_object": 4, "shadow_cascades": 1,
        "realtime_shadow_lights": "at most 2 per area and 1 per corridor/secret room (Editor script cap)",
        "post_processing": "Bloom low (threshold ~0.8, intensity ~0.4), Vignette (~0.3), Film Grain (~0.15), Color Adjustments (cool shadows, saturation -10). No motion blur, DoF or SSR on Android.",
        "lighting_mode": "Mixed lights + baked GI (Progressive CPU); baked reflection probe per area (128 px); 5-8 probe light group per area",
        "fog": "RenderSettings fog from world manifest: Exponential Squared, colour = area ambient_rgb, density 0.016-0.035",
        "anti_aliasing": "FXAA (no TAA on low tier)",
    },
    "textures": {"format": "ASTC 6x6", "max_size": 512, "ui_atlas": 1024, "normal_maps_srgb": False, "mipmaps": True,
                 "aniso": 2, "note": "ASTC 4x4 only for the UI atlas or if text becomes unreadable."},
    "quality_tiers": {"low": "render_scale 0.75, no realtime shadows, FXAA only",
                      "mid": "render_scale 0.85, 2 realtime shadow lights per area, FXAA",
                      "high": "render_scale 1.0, 4 realtime shadow lights per area, MSAA 4"},
}

android_out = {
    "project": "THE FORGOTTEN", "generated": GEN, "unity_version": "6000.3.10f1",
    "target": "Android ARM64, IL2CPP, ASTC, Vulkan + GLES3 fallback",
    "note": "Settings are checked against the Editor script source and toolchain record. No APK was built and no device test was run. Do not treat any device item as passed until it is measured.",
    "settings": items, "device_test_checklist": device_checklist, "recommended_urp_settings": urp_recommended,
    "toolchain_record": {
        "status": toolchain.get("status"),
        "verified_at": toolchain.get("generated"),
        "target_sdk_note": "Editor script sets targetSdk 36; project docs 12 named 34+ as minimum; 36 meets Google Play requirements.",
    },
}

# =====================================================================
# B. Environment quality review
# =====================================================================
SUGGEST = [
    (("elevator", "shaft"), ["warning_board", "cardboard_box", "pallet_stack", "junction_box", "hanging_cables", "puddle", "emergency_light", "fire_extinguisher"]),
    (("research", "experiment"), ["lab_glassware", "paper_scatter", "computer_workstation", "filing_cabinet", "ceiling_fan", "experiment_container", "emergency_light"]),
    (("chamber", "observation"), ["lab_glassware", "medical_monitor", "glass_partition", "paper_scatter", "computer_workstation", "junction_box"]),
    (("medical", "hospital", "clinic"), ["iv_stand", "medical_monitor", "filing_cabinet", "paper_scatter", "glass_partition", "emergency_light", "broken_chair"]),
    (("archive", "record", "vault", "memory"), ["archive_box", "filing_cabinet", "paper_scatter", "ceiling_fan", "hanging_cables", "emergency_light", "broken_chair"]),
    (("control", "cctv", "security"), ["computer_workstation", "crt_monitor", "security_camera", "junction_box", "filing_cabinet", "fire_extinguisher", "emergency_light"]),
    (("workshop", "maintenance"), ["valve_manifold", "pressure_gauge", "junction_box", "hanging_cables", "puddle", "broken_chair", "warning_board"]),
]
WATCH = {"A17", "A19", "A20", "A21", "A22", "A23"}


def suggest_for(aid, placed, theme):
    low = (theme + " " + LA[aid]["style"] + " " + LA[aid]["name"]).lower()
    order = []
    for keys, kinds in SUGGEST:
        if any(k in low for k in keys):
            order += kinds
    if not order:
        order = ["warning_board", "paper_scatter", "emergency_light", "junction_box"]
    out = []
    for k in order:
        if k in placed or k not in asset_by_kind:
            continue
        out.append({"kind": k, "prop_fbx": asset_by_kind[k]["fbx"], "use": "existing kit prop"})
        if len(out) >= 3:
            break
    return out


area_rows = []
for a in world["areas"]:
    aid = a["id"]
    x0, y0, x1, y1 = a["bounds_source_m"]
    floor_m2 = max(1.0, abs((x1 - x0) * (y1 - y0)))
    af = area_audit(aid) or {"tris": 0, "objects": 0, "materials": []}
    up = upgw_areas.get(aid, {})
    placed = up.get("placed_prop_counts", {})
    placed_n = sum(placed.values())
    lts = lights_of(aid)
    hues = sorted({tuple(round(c, 2) for c in l["color"]) for l in lts})
    kinds_n = len(placed)
    top_share = round(max(placed.values()) / placed_n, 2) if placed_n else 0.0
    props_100 = round(placed_n / floor_m2 * 100, 2)
    tris_m2 = round(af["tris"] / floor_m2, 1)
    sparse = round((1 - min(1.0, props_100 / 1.6)) + (1 - min(1.0, placed_n / 28.0)) + (1 - min(1.0, af["tris"] / 6000.0)), 2)
    flags = []
    if af["tris"] < 3000:
        flags.append("low_geometry")
    if placed_n < 20:
        flags.append("low_prop_count")
    if props_100 < 1.2:
        flags.append("low_prop_density")
    if kinds_n <= 12 or top_share >= 0.25:
        flags.append("repetitive_props")
    if len(hues) <= 2:
        flags.append("low_light_colour_variety")
    if len(a["connected"]) <= 2 and not any(c.startswith("S") for c in a["connected"]):
        flags.append("single_route")
    sug = suggest_for(aid, placed, up.get("theme", "")) if (sparse >= 0.8 or aid in WATCH) else []
    area_rows.append({
        "id": aid, "name": a["name"], "chapter": a["chapter"], "style": a["style"],
        "floor_m2": round(floor_m2, 1), "tris": af["tris"], "objects": af["objects"],
        "material_batches": len(af["materials"]), "props_placed": placed_n, "prop_kinds": kinds_n,
        "props_per_100m2": props_100, "tris_per_m2": tris_m2, "lights": len(lts),
        "light_hue_count": len(hues), "shadow_lights_now": sum(1 for l in lts if l.get("shadow")),
        "shadow_lights_capped": shadow_count(lts, 2),
        "connected": a["connected"], "puzzles": up.get("puzzle_ids", []),
        "sparse_score": sparse, "flags": flags, "watch_from_previous_audit": aid in WATCH,
        "suggested_additions": sug,
    })
area_rows.sort(key=lambda r: -r["sparse_score"])
for i, r in enumerate(area_rows, 1):
    r["sparse_rank"] = i

corridor_rows = []
for c in world["corridors"]:
    cid = c["id"]
    cf = corridor_audit(cid) or {"tris": 0, "objects": 0, "materials": []}
    x0, y0, x1, y1 = c["bounds_source_m"]
    length = round(math.hypot(x1 - x0, y1 - y0), 1)
    lts = lights_of(cid)
    flags = []
    if len(lts) <= 3:
        flags.append("same_3_light_pattern")
    if len(c["connected"]) != 2:
        flags.append("special_connection_count")
    corridor_rows.append({
        "id": cid, "name": c["name"], "chapter": c["chapter"], "kind": c["kind"],
        "length_m": length, "tris": cf["tris"], "objects": cf["objects"],
        "material_batches": len(cf["materials"]), "lights": len(lts),
        "shadow_lights_now": sum(1 for l in lts if l.get("shadow")),
        "shadow_lights_capped": shadow_count(lts, 1),
        "connected": c["connected"], "flags": flags,
    })

# =====================================================================
# C. Puzzle and secret-room readiness
# =====================================================================
puzzles_out = []
for p in world["puzzles"]:
    pid = p["id"]
    sc = scene_by_id.get(pid)
    entry = {"id": pid, "name": p["name"], "scene": p["scene"], "preview": p.get("preview", []),
             "locations": [], "checks": {}, "ok": True}
    def fail(key, msg):
        entry["ok"] = False
        errors.append("%s: %s" % (pid, msg))
        entry["checks"].setdefault("failed", []).append(msg)
    if not sc or sc.get("type") != "puzzle":
        fail("scene", "puzzle scene missing in scene manifest")
    elif sc.get("name") != p["scene"] or p["scene"] not in scene_names:
        fail("scene", "scene name mismatch")
    manif_areas = sorted(l["area"] for l in p.get("locations", []))
    if sc and sorted(sc.get("areas", [])) != manif_areas:
        fail("scene_areas", "scene areas %s != locations %s" % (sc.get("areas"), manif_areas))
    for pv in p.get("preview", []):
        cand = [os.path.join(UPG, "previews", "puzzles", pv), os.path.join(ROOT, "exports", "final_previews", pv)]
        if not any(os.path.exists(c) for c in cand):
            fail("preview", "preview image missing: " + pv)
    for loc in p.get("locations", []):
        aid = loc["area"]
        af = area_audit(aid)
        wrec = next(a for a in world["areas"] if a["id"] == aid)
        strings = fbx_strings(os.path.join(UPROOT, wrec["fbx"])) if af else set()
        placed = upgw_areas.get(aid, {}).get("placed_prop_counts", {})
        reqs = []
        for kind in loc.get("required", []):
            fbx_names = placed_in_fbx(strings, aid, kind)
            placed_n = placed.get(kind, 0)
            asset = asset_by_kind.get(kind)
            ok = bool(fbx_names) and placed_n > 0 and asset is not None
            if not ok:
                fail("object", "%s missing in %s FBX (fbx=%d, placed=%d, asset=%s)" % (kind, aid, len(fbx_names), placed_n, bool(asset)))
            reqs.append({"kind": kind, "placed_count": placed_n, "fbx_objects": fbx_names[:6],
                         "fbx_object_count": len(fbx_names), "asset": asset["asset"] if asset else None,
                         "interactive": (not asset.get("is_static", True)) if asset else None, "ok": ok})
        focus = upgw_areas.get(aid, {}).get("puzzle_focus", {}).get(pid)
        entry["locations"].append({
            "area": aid, "area_name": loc.get("area_name"), "role": loc.get("role"),
            "area_scene": scene_by_id.get(aid, {}).get("name"), "fbx": wrec.get("fbx") if af else None,
            "puzzle_focus_source_m": focus, "required": reqs,
        })
    puzzles_out.append(entry)

secrets_out = []
hidden_portals = {pt["to"]: pt for pt in layout["portals"] if pt.get("kind") == "hidden"}
for s in world["secret_rooms"]:
    sid = s["id"]
    sc = scene_by_id.get(sid)
    us = upg_secrets.get(sid, {})
    af = secret_audit(sid)
    strings = fbx_strings(os.path.join(UPROOT, s["fbx"])) if os.path.exists(os.path.join(UPROOT, s["fbx"])) else set()
    docs = placed_in_fbx(strings, sid, "hidden_document")
    pos = doc_pos.get(sid)
    pt = hidden_portals.get(sid)
    e = {
        "id": sid, "name": s["name"], "parent_area": s["parent_area"], "parent_area_name": LA.get(s["parent_area"], {}).get("name"),
        "chapter": s["chapter"], "scene": s["scene"], "theme": us.get("theme"), "story": us.get("story"),
        "preview": "exports/upgraded/previews/secrets/%s_interior.png" % us.get("preview", "").split("/")[-1].replace("_interior.png", "") if us.get("preview") else None,
        "fbx": s["fbx"], "hidden_document": {
            "placed_count": prop_counts.get(sid, {}).get("hidden_document", 0),
            "fbx_objects": docs, "position_source_m": pos,
            "position_unity": [round(-pos[0], 3), round(pos[2], 3), round(-pos[1], 3)] if pos else None,
            "focal_source_m": us.get("focal"),
        },
        "portal": {"id": pt["id"], "kind": pt["kind"], "from": pt["from"], "to": pt["to"]} if pt else None,
        "lights": len(lights_of(sid)), "props_placed": sum(prop_counts.get(sid, {}).values()),
        "parent_connected": s["parent_area"] in (sc or {}).get("connected", []),
        "checks": {}, "ok": True,
    }
    def sfail(msg):
        e["ok"] = False
        errors.append("%s: %s" % (sid, msg))
        e["checks"].setdefault("failed", []).append(msg)
    if not sc or sc.get("type") != "secret_room" or sc.get("parent_area") != s["parent_area"]:
        sfail("secret scene missing or parent_area mismatch")
    if s["parent_area"] not in s["connected"]:
        sfail("parent area not in connected list")
    if pt is None or pt.get("from") != s["parent_area"]:
        sfail("hidden portal missing or wrong parent")
    if e["hidden_document"]["placed_count"] != 1:
        sfail("hidden_document placed count is %d, expected 1" % e["hidden_document"]["placed_count"])
    if not docs:
        sfail("hidden_document object not found in secret FBX")
    if not pos:
        sfail("hidden_document position missing in placement data")
    pv = os.path.join(ROOT, "exports", "upgraded", "previews", "secrets", os.path.basename(us.get("preview", "x")))
    if not os.path.exists(pv):
        sfail("secret preview missing")
    secrets_out.append(e)

puzzle_room_manifest = {
    "project": "THE FORGOTTEN", "generated": GEN,
    "note": "Reference manifest only. Puzzle objects are physical set-dressing inside the area FBX; no gameplay logic, triggers or inventory code exists. FBX object names were verified by scanning the Unity project FBX files.",
    "counts": {"puzzles": len(puzzles_out), "puzzle_locations": sum(len(p["locations"]) for p in puzzles_out),
               "secret_rooms": len(secrets_out), "hidden_documents": sum(1 for s in secrets_out if s["hidden_document"]["fbx_objects"])},
    "puzzles": puzzles_out, "secret_rooms": secrets_out,
}

# =====================================================================
# D. Performance risk review
# =====================================================================
prop_tris = {"lod0": 0, "lod1": 0, "lod2": 0}
colliders_total = 0
for a in assets_doc["assets"]:
    prop_tris["lod0"] += a["tris_lod0"]; prop_tris["lod1"] += a["tris_lod1"]; prop_tris["lod2"] += a["tris_lod2"]
    colliders_total += len(a.get("colliders", []))

used_mats = set()
for f in audit_files:
    used_mats.update(f.get("materials", []))
mat_map = {m["name"]: m for m in mats_doc["materials"]}
transparent_mats = sorted(n for n, m in mat_map.items() if m.get("transparent"))


def tex_dims(p):
    b = open(p, "rb").read(32)
    return struct.unpack(">II", b[16:24])


def astc_bytes(w, h, bw, bh):
    return math.ceil(w / bw) * math.ceil(h / bh) * 16


textures = []
for t in texs_doc["textures"]:
    p = os.path.join(ASSETS, "Textures", t["file"])
    w0, h0 = tex_dims(p)
    w, h = min(w0, t["max_size"]), min(h0, t["max_size"])
    bw = 4 if t["android_format"] == "ASTC_4x4" else 6
    raw = astc_bytes(w, h, bw, bw)
    mem = raw * 4 / 3  # mip chain
    textures.append({"file": t["file"], "source_px": [w0, h0], "import_max": t["max_size"],
                     "android_format": t["android_format"], "mipmaps": t["mipmap"],
                     "astc_mip_kb": round(mem / 1024, 1), "rgba32_mip_kb": round(w * h * 4 * 4 / 3 / 1024, 1),
                     "disk_kb": round(os.path.getsize(p) / 1024, 1), "normal_map": t.get("texture_type") == "NormalMap"})
tex_astc_kb = sum(t["astc_mip_kb"] for t in textures)
tex_rgba_kb = sum(t["rgba32_mip_kb"] for t in textures)

perf_rows = []
for a in world["areas"]:
    aid = a["id"]
    x0, y0, x1, y1 = a["bounds_source_m"]
    floor_m2 = max(1.0, abs((x1 - x0) * (y1 - y0)))
    af = area_audit(aid) or {"tris": 0, "objects": 0, "materials": []}
    up = upgw_areas.get(aid, {})
    placed_n = sum(up.get("placed_prop_counts", {}).values())
    lts = lights_of(aid)
    sh_now = sum(1 for l in lts if l.get("shadow"))
    sh_cap = shadow_count(lts, 2)
    cf = afile("COL_%s" % aid) or {"tris": 0, "objects": 0}
    met = J(os.path.join(ROOT, "exports", "metrics", aid + ".json"))
    score = round(af["tris"] / 1000 * 1.0 + af["objects"] * 0.15 + len(af["materials"]) * 0.5 + sh_now * 1.5 + placed_n * 0.1, 1)
    perf_rows.append({
        "id": aid, "name": a["name"], "chapter": a["chapter"], "tris": af["tris"], "objects": af["objects"],
        "material_batches": len(af["materials"]), "floor_m2": round(floor_m2, 1), "tris_per_m2": round(af["tris"] / floor_m2, 1),
        "props_placed": placed_n, "lights": len(lts), "shadow_lights_now": sh_now, "shadow_lights_capped": sh_cap,
        "shadow_faces_now": sh_now * 6, "shadow_faces_capped": sh_cap * 6,
        "collision_boxes": met.get("collision_boxes", 0), "collision_tris": cf.get("tris", 0),
        "risk_score": score,
    })
perf_rows.sort(key=lambda r: -r["risk_score"])
for i, r in enumerate(perf_rows, 1):
    r["risk_rank"] = i
    r["risk_level"] = "high" if i <= 5 else ("medium" if i <= 12 else "low")

corridor_max = sorted(corridor_rows, key=lambda r: -r["tris"])[:3]
total_tris_areas = sum(r["tris"] for r in perf_rows)
total_tris_corr = sum(r["tris"] for r in corridor_rows)
total_tris_props = prop_tris["lod0"]
total_coll_boxes_area = sum(r["collision_boxes"] for r in perf_rows)
corr_coll = sum(J(os.path.join(ROOT, "exports", "metrics", "CH%d_connectors.json" % ch)).get("collision_boxes", 0) for ch in (1, 2, 3, 4))
total_objects_area = sum(r["objects"] for r in perf_rows)

actions = [
    {"id": "OPT01", "change": "Cap realtime shadow lights: 2 per area, 1 per corridor/secret room (Editor script picks the brightest shadow-flagged lights)",
     "effect": "Shadow light count per area drops from %d-%d to <= 2; shadow faces per area drop from up to %d to <= 12. Static baking still uses all lights."
               % (min(r["shadow_lights_now"] for r in perf_rows), max(r["shadow_lights_now"] for r in perf_rows), max(r["shadow_faces_now"] for r in perf_rows)),
     "status": "implemented_in_editor_script", "verified": "Roslyn compile against Unity 6000.3.10f1 assemblies (see docs/20)"},
    {"id": "OPT02", "change": "Apply per-area ambient colour and fog from the world manifest in area scenes",
     "effect": "Removes flat black rooms without extra geometry; fog density 0.016-0.035 per area", "status": "implemented_in_editor_script"},
    {"id": "OPT03", "change": "IL2CPP Release, engine code stripping, Medium managed stripping, Vulkan + GLES3 fallback",
     "effect": "Lower CPU overhead and smaller native libraries; Vulkan is the primary path on Android 8+", "status": "implemented_in_editor_script"},
    {"id": "OPT04", "change": "Set URP render scale 0.85 on the mid tier (Editor BuildAll writes 1.0; change after first device measurement)",
     "effect": "About 28% fewer fragment shader pixels (0.85^2 = 0.7225)", "status": "suggested_after_measurement"},
    {"id": "OPT05", "change": "Bake occlusion culling and lighting per chapter (Umbra + Progressive CPU lightmapper) with portal data",
     "effect": "Hidden rooms and shelves are culled; lightmaps replace realtime point lights in the dark rooms", "status": "suggested_in_editor"},
    {"id": "OPT06", "change": "Enable GPU instancing on repeated kit props / BatchRendererGroup for static props if draw calls exceed the target",
     "effect": "Draw calls for kit props become independent of instance count", "status": "suggested_in_editor"},
    {"id": "OPT07", "change": "Keep shadowmap resolution 1024 for the main light only and set additional-light shadow atlas to 1024 (current script value)",
     "effect": "Fixed 1024 shadow atlas regardless of shadow light count", "status": "implemented_in_editor_script"},
    {"id": "OPT08", "change": "Assign LODGroup cull distances by prop size in the prefab builder (small props 35 m, large 45-70 m)",
     "effect": "Props past cull distance cost no draw calls", "status": "suggested"},
]

perf_out = {
    "project": "THE FORGOTTEN", "generated": GEN,
    "note": "All numbers are static counts from the project FBX and manifests. No APK build, no Frame Debugger, no on-device FPS or memory measurement was done. Material batches are an upper-bound draw-call proxy: one submesh per material per merged environment mesh, before static batching of repeated props.",
    "totals": {
        "area_tris": total_tris_areas, "corridor_tris": total_tris_corr, "prop_kit_tris_lod0": total_tris_props,
        "prop_kit_tris_lod1": prop_tris["lod1"], "prop_kit_tris_lod2": prop_tris["lod2"],
        "lod1_reduction_pct": round(100 - prop_tris["lod1"] / prop_tris["lod0"] * 100, 1),
        "lod2_reduction_pct": round(100 - prop_tris["lod2"] / prop_tris["lod0"] * 100, 1),
        "area_objects": total_objects_area, "area_collision_boxes": total_coll_boxes_area, "corridor_collision_boxes": corr_coll,
        "prop_box_colliders": colliders_total, "materials_defined": len(mats_doc["materials"]),
        "materials_used_in_fbx": len(used_mats), "transparent_materials": transparent_mats,
        "textures": len(textures), "texture_memory_astc_mip_kb": round(tex_astc_kb, 1),
        "texture_memory_astc_mip_mb": round(tex_astc_kb / 1024, 2),
        "texture_memory_rgba32_mip_mb": round(tex_rgba_kb / 1024, 2),
        "texture_disk_mb": round(sum(t["disk_kb"] for t in textures) / 1024, 2),
        "lights_total": sum(len(lights_of(r)) for r in rooms_lights),
        "shadow_lights_source_total": sum(1 for r in rooms_lights.values() for l in r["lights"] if l.get("shadow")),
        "shadow_lights_after_cap_total": sum(shadow_count(r["lights"], 2 if r["id"].startswith("A") else 1) for r in rooms_lights.values()),
    },
    "areas_ranked": perf_rows,
    "corridors": sorted(corridor_rows, key=lambda r: -r["tris"]),
    "heaviest_corridors": [c["id"] for c in corridor_max],
    "textures_by_memory": sorted(textures, key=lambda t: -t["astc_mip_kb"])[:8],
    "highest_risks": [
        {"rank": 1, "risk": "Realtime shadow cost", "detail": "%d source lights are flagged shadow=true; with soft point shadows that is up to 6 shadow faces per light per area (up to %d faces in one area)." % (sum(1 for r in rooms_lights.values() for l in r["lights"] if l.get("shadow")), max(r["shadow_faces_now"] for r in perf_rows)),
         "mitigation": "OPT01 shadow cap (implemented in Editor script); verify in the Frame Debugger after import."},
        {"rank": 2, "risk": "Draw-call proxy in the most material-heavy areas", "detail": "A22 has %d material batches and %d objects; A10 has %d objects and %d tris; A19 has %d material batches." % (
            next(r["material_batches"] for r in perf_rows if r["id"] == "A22"), next(r["objects"] for r in perf_rows if r["id"] == "A22"),
            next(r["objects"] for r in perf_rows if r["id"] == "A10"), next(r["tris"] for r in perf_rows if r["id"] == "A10"),
            next(r["material_batches"] for r in perf_rows if r["id"] == "A19")),
         "mitigation": "Static batching is on for architecture; bake occlusion culling; profile A22/A10/A19 first."},
        {"rank": 3, "risk": "Transparent overdraw", "detail": "Transparent materials: %s (water, glass, stain atlas, wet glass). Large water/glass surfaces can double shading cost." % ", ".join(transparent_mats),
         "mitigation": "Keep water/glass surfaces small; use the stain atlas with alpha test where possible; avoid overlapping transparent quads."},
        {"rank": 4, "risk": "Memory of the loaded set", "detail": "Shared textures are small: %.2f MB ASTC with mips (vs %.2f MB RGBA32). Props are 50 prefabs with 100 LOD FBX; total LOD0 kit = %d tris. Risk is scene/lightmap memory after baking, not textures." % (tex_astc_kb / 1024, tex_rgba_kb / 1024, total_tris_props),
         "mitigation": "Bake lightmaps per chapter (budget 128-192 MB), unload chapter groups, keep additive streaming."},
        {"rank": 5, "risk": "Collider count", "detail": "%d area collision boxes + %d corridor boxes + %d prop box colliders (%d prop MeshColliders for collider-less kit assets); static only." % (total_coll_boxes_area, corr_coll, colliders_total, sum(1 for a in assets_doc["assets"] if not a.get("colliders"))),
         "mitigation": "All colliders are static; keep physics layer matrix minimal and no rigidbodies on environment."},
    ],
    "risk_areas": [{"rank": r["risk_rank"], "id": r["id"], "name": r["name"], "risk_level": r["risk_level"], "risk_score": r["risk_score"]} for r in perf_rows[:8]],
    "optimization_actions": actions,
}

# =====================================================================
# write outputs
# =====================================================================
def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w", encoding="utf-8"), indent=1)


dump(os.path.join(OUT, "unity_android_device_checklist.json"), android_out)
dump(os.path.join(OUT, "unity_environment_quality_review.json"), {
    "project": "THE FORGOTTEN", "generated": GEN,
    "note": "Static review from the existing previews (exports/final_previews areas/contact_sheets and exports/upgraded/previews), upgraded placement data and FBX audit counts. No geometry was changed.",
    "areas_ranked_by_sparseness": area_rows,
    "corridors": corridor_rows,
    "summary": {
        "areas": len(area_rows), "corridors": len(corridor_rows),
        "watch_list_previous_audit": sorted(WATCH),
        "most_sparse": [r["id"] for r in area_rows[:8]],
        "rooms_without_flags": [r["id"] for r in area_rows if not r["flags"]],
        "implemented_now": ["per-area ambient + fog from world manifest (Editor script ApplyAtmosphere)",
                            "shadow cap 2 per area / 1 per corridor-secret (Editor script AddLights)"],
    },
})
dump(os.path.join(OUT, "unity_puzzle_room_manifest.json"), puzzle_room_manifest)
pp = os.path.join(ASSETS, "Puzzles", "puzzle_room_manifest.json")
os.makedirs(os.path.dirname(pp), exist_ok=True)
json.dump(puzzle_room_manifest, open(pp, "w", encoding="utf-8"), indent=1)
dump(os.path.join(OUT, "unity_performance_risk_review.json"), perf_out)

# =====================================================================
# summary
# =====================================================================
print("[review] Android settings: %d items, missing: %d" % (len(items), sum(1 for i in items if i["actual"] == "missing")))
print("[review] Environment: most sparse areas:", [(r["id"], r["sparse_score"]) for r in area_rows[:8]])
print("[review] Corridors flagged same 3-light pattern:", sum(1 for c in corridor_rows if "same_3_light_pattern" in c["flags"]), "of", len(corridor_rows))
print("[review] Puzzles: %d, all ok: %s, locations: %d" % (len(puzzles_out), all(p["ok"] for p in puzzles_out), sum(len(p["locations"]) for p in puzzles_out)))
print("[review] Secrets: %d, all ok: %s, hidden documents found: %d" % (len(secrets_out), all(s["ok"] for s in secrets_out), sum(1 for s in secrets_out if s["hidden_document"]["fbx_objects"])))
print("[review] Performance: area tris %d, corridor tris %d, material batches max %d (area), ASTC mip total %.2f MB, shadow lights %d -> %d" % (
    total_tris_areas, total_tris_corr, max(r["material_batches"] for r in perf_rows), tex_astc_kb / 1024,
    perf_out["totals"]["shadow_lights_source_total"], perf_out["totals"]["shadow_lights_after_cap_total"]))
print("[review] Risk areas:", [(r["id"], r["risk_score"]) for r in perf_rows[:8]])
print("[review] errors:", len(errors))
for e in errors:
    print("  ERROR:", e)
sys.exit(1 if errors else 0)
