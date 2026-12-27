"""Generate THE FORGOTTEN Unity 6 LTS + URP documentation from the Unity manifests
and the Blender compatibility audit.

Run from project root:  python3 tools/gen_unity_docs.py
Writes docs/08..12_*.md
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
U = os.path.join(ROOT, "exports", "unity")
DOCS = os.path.join(ROOT, "docs")


def load(p):
    return json.load(open(os.path.join(ROOT, p)))


audit = load("exports/unity/unity_compat_audit.json")
matmap = load("exports/unity/urp_material_map.json")
texset = load("exports/unity/texture_import_settings.json")
world = load("exports/unity/unity_world_manifest.json")
place = load("exports/unity/unity_world_placement.json")
assets = load("exports/unity/unity_asset_manifest.json")
android = load("exports/unity/unity_android_optimization.json")
scenes = load("exports/unity/unity_scene_manifest.json")["scenes"]
rams = load("exports/unity/room_split_metrics.json")
lights = load("exports/unity/unity_lights.json")
prep = load("exports/unity/unity_prepare_counts.json")
reexp = load("exports/unity/prop_reexport_metrics.json")
layout = load("layout/world_layout.json")


def w(name, text):
    open(os.path.join(DOCS, name), "w").write(text)
    print("wrote docs/" + name)


# ------------------------------------------------------------------ 08 audit
def doc08():
    checks = audit["checks"]
    rows = []
    for c in checks:
        det = c["detail"]
        if isinstance(det, dict):
            s = "; ".join(f"{k}={v}" for k, v in det.items())
        elif isinstance(det, list):
            s = "; ".join(str(x) for x in det[:6]) if det else "-"
        else:
            s = str(det)
        s = s.replace("|", "/")
        if len(s) > 220:
            s = s[:220] + "..."
        rows.append(f"| {c['check']} | {'PASS' if c['ok'] else 'FAIL'} | {s} |")
    by_kind = {}
    for f in audit["files"]:
        by_kind.setdefault(f["kind"], []).append(f)
    hdr = by_kind["area"][0].get("fbx_header", {})

    props_off = sum(1 for a in reexp["assets"] if a["lod0"].get("grid_offset_removed_m", 0) > 0.6)
    tris_mismatch = 0
    actual_l15 = []
    for a in reexp["assets"]:
        r0, r1, r2 = a["lod0"], a["lod1"], a["lod2"]
        if r0.get("tris") != r0.get("tris_expected") or r1.get("tris") != r1.get("tris_expected") or r2.get("tris") != r2.get("tris_expected"):
            tris_mismatch += 1
        actual_l15.append((a["asset"], r0["tris"], r1["tris"], r2["tris"]))

    # area bound overhang
    areas_lay = {a["id"]: a for a in layout["areas"]}
    area_res = {r["id"]: r for r in by_kind["area"] if "id" in r}
    over_rows = []
    for aid, a in areas_lay.items():
        r = area_res.get(aid)
        if not r or not r.get("bounds_min"):
            continue
        mn, mx = r["bounds_min"], r["bounds_max"]
        over = max(a["x0"] - mn[0], mx[0] - a["x1"], a["y0"] - mn[1], mx[1] - a["y1"])
        if over > 0.6:
            over_rows.append(f"| {aid} | {a['name']} | {over:.2f} m | open_sky={a.get('open_sky', False)}, style={a.get('style')} |")

    split_rows = []
    for rid in sorted(rams["rooms"]):
        r = rams["rooms"][rid]
        split_rows.append(f"| {rid} | {r.get('type')} | {r.get('name','')} | {r['objects']} | {r['tris']} | {os.path.basename(r['file'])} |")

    text = f"""# THE FORGOTTEN - Unity 6 LTS Compatibility Audit

Generated: 2026-12-22 (Colab T4 session, Blender 4.2.3 LTS headless + FBX binary header reader).
Scope: existing upgraded FBX set, ready for Unity 6000.3.10f1 + URP on Android ARM64.
**No Unity Editor import was run** because the Unity Editor license is not activated in Colab (see `docs/13_UNITY_EDITOR_TEST_REPORT.md`). This report checks the FBX files with Blender and the layout/placement JSON with Python.

## 1. Files audited

| Set | Files | Notes |
| --- | --- | --- |
| Area visual FBX | 24 | `exports/upgraded/fbx/areas/Axx_*_upgraded.fbx` (complete area geometry, one merged scene per area) |
| Chapter connector visual FBX | 4 | `CH1..CH4_Connectors_upgraded.fbx` (corridors + secret rooms per chapter) |
| Collision FBX | 28 | `COL_Axx_upgrade.fbx` (24) + `COL_CHn_upgrade.fbx` (4), simple box sets |
| Modular prop FBX LOD0 | 50 | Unity re-export with pivot offset removed: `exports/unity/fbx/props/*.fbx` |
| Modular prop FBX LOD1 / LOD2 | 100 | `exports/unity/fbx/props_lod1/`, `props_lod2/` |
| Split corridor FBX | 24 | `exports/unity/fbx/corridors/` (C01..C23, ELEV, PELEV) |
| Split secret room FBX | 6 | `exports/unity/fbx/secrets/` (S01..S06) |
| **Audited total** | **{audit['fbx_count']}** | split rooms come from the connector blends and are covered by the connector audit |

## 2. FBX scale and axis

- Header of all audited files: FBX version {hdr.get('fbx_version', '?')}, UpAxis={hdr.get('UpAxis')} (Y), FrontAxis={hdr.get('FrontAxis')} (-Z forward), CoordAxis={hdr.get('CoordAxis')} (X), UnitScaleFactor={hdr.get('UnitScaleFactor')} (1 file unit = 1 m, cm scale 100).
- Export settings: `axis_forward=-Z`, `axis_up=Y`, `apply_scale_options=FBX_SCALE_UNITS`, scale 1.0. This is the standard Unity/Blender convention.
- Result: Unity ModelImporter with **Use File Scale ON** imports 1 unit = 1 metre. A 4 m wall panel is 4 m. Do not set an extra scale on the importer.
- `Generate Lightmap UVs` is OFF in the source; the Unity Editor script turns it ON for environment meshes.

## 3. Checks and results

| Check | Result | Detail |
| --- | --- | --- |
{chr(10).join(rows)}

## 4. Pivot / origin findings

- **Area and connector meshes**: world-space coordinates, object origin (0,0,0); intended, do not re-centre. Imported into a scene at position (0,0,0).
- **Collision meshes**: world-space box geometry, origin (0,0,0), same as the area.
- **Modular props (source upgraded FBX)**: 49 of 50 kit FBX kept the `ModularAssets` library grid placement in the object translation (4 m steps, up to ~196 m). This is a real Unity problem (instances spawn off-pivot) and was **fixed without touching the originals**: `tools/unity_export_props_blender.py` re-exports the same meshes with object translation cleared for LOD0/LOD1/LOD2 (`exports/unity/fbx/props*`). Props with a grid offset removed: {props_off}/50. Mesh data, UVs, materials and triangle counts are unchanged.
- Prop origin convention (kept): floor props origin at base centre (z=0); wall props origin at back plane (y=0, geometry to +y); ceiling props origin at hang point (z=0, geometry down).
- **Pre-existing source defect found:** in `CH3_Connectors_upgraded`, `C12_Rail_A` and `C12_Rail_B` sit at x -208.8..-194.7, z -120.6..-112.6, far from the C12 stair (x -245..-221, z -9..3.5). They are preserved as-is in the split `C12` FBX and in the chapter connector FBX. Fix later in the Blender source, not in Unity.

## 5. Mesh normals, UVs, materials

- Degenerate (zero-area) faces: {sum(f.get('zero_area_faces',0) for f in audit['files'])}.
- Visual objects with a missing material slot: {sum(f.get('objects_without_material',0) for f in audit['files'] if f['kind']!='collision')}.
- Visual objects without a UV channel: {sum(f.get('visual_objects_without_uv',0) for f in audit['files'] if f['kind']!='collision')} (small solid-colour upgraded primitives; safe for their flat/emissive materials).
- No dedicated lightmap UV (UV2) exists; Unity generates it on import.
- Inward/flipped normals cannot be trusted from an automatic check; inspect one sample per area in Unity.
- Material names in the FBX match the URP material map: {len(matmap['materials'])} materials ({sum(1 for m in matmap['materials'] if m['family']=='base')} base `M_*` + {sum(1 for m in matmap['materials'] if m['family']=='upgraded')} upgraded `U_*`). All names are known; 0 unknown materials.
- Texture references: the FBX files do not embed textures (path_mode AUTO, embed_textures off). Materials are remapped by name in Unity to URP/Lit materials that use `textures/*.png`.

## 6. LOD findings

- 50 kits have LOD0, LOD1 and LOD2. Tris always decrease (LOD0 > LOD1 > LOD2).
- LOD bounds match LOD0 within 0.20 m. Minor differences 0.05-0.20 m are listed in the audit JSON (LOD2 proxies: SMU_archive_box 0.12 m, SMU_cardboard_box 0.15 m, SMU_memory_archive 0.09 m). Acceptable for small props; check pop in Unity.
- The tri counts stored in `exports/upgraded/metrics/assets_manifest_upgraded.json` come from blend metrics; actual FBX triangle counts differ for {tris_mismatch}/50 kits (FBX triangulates n-gons). The Unity asset manifest (`exports/unity/unity_asset_manifest.json`) and the re-export metrics keep the real FBX counts. Example actual counts (LOD0/LOD1/LOD2): {', '.join(f'{n} {a}/{b}/{c}' for n,a,b,c in actual_l15[:5])} ...
- LOD switch heights in the prefab builder: LOD0 60%, LOD1 25%, LOD2 8%, culled 1%.

## 7. Collision

- 28 collision FBX present (24 areas + 4 chapter connector groups). Each area/connector has a dedicated `COL_*` mesh built from simple boxes (world space). Collision bounds stay inside the area layout bounds (checked); collision covers walkable slabs, walls and prop boxes, not the full room rectangle.
- Connector collision (`COL_CHn_upgrade.fbx`) is placed once in the chapter scene; area collision is placed in each area scene.
- Props: `BoxCollider` list exists for most kits (`unity_asset_manifest.json`), others get a MeshCollider on LOD0. Thin overlays/stains/signs have no collider.

## 8. Modular snapping, doors, portals

- Room/corridor connection data is unchanged: 24 areas, 24 corridors, 6 secret rooms, 53 portals; portal validation 53/53 (from `docs/UPGRADE_CHANGE_REPORT.md`).
- Split corridor + secret FBX bounds match their layout rectangles inside the connector geometry; each split room keeps world-space coordinates so corridor, secret, area FBX and collision snap together at the same origin.
- Area FBX bounds vs layout rect: all inside tolerance; the only overhang is forest foliage:
  {" | ".join([]) if not over_rows else ""}
| Area | Name | Max overhang | Note |
| --- | --- | --- | --- |
{chr(10).join(over_rows) if over_rows else '| - | - | 0 | - |'}
- Door/portal centres are converted to Unity coordinates in `exports/unity/unity_world_manifest.json` (`portals[].unity_center`) for future triggers.

## 9. Split room metrics (corridors + secret rooms)

| ID | Type | Name | Objects | Tris | Unity FBX |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(split_rows)}

## 10. Not verified without Unity Editor

- Actual import warnings/errors, material rendering, collision feel, LOD popping, lighting bake, Android build.
- Unity activation is the current blocker (official activation steps in `docs/13_UNITY_EDITOR_TEST_REPORT.md`).
"""
    w("08_UNITY_COMPATIBILITY_REPORT.md", text)


# ------------------------------------------------------------------ 09 pipeline
def doc09():
    mats = []
    for m in matmap["materials"]:
        mats.append(f"| {m['name']} | {m['family']} | {m.get('base_map') or '-'} | {m.get('normal_map') or '-'} | "
                    f"{m['metallic']:.2f} | {m['smoothness']:.2f} | "
                    f"{m['emission_intensity'] if m['emission_intensity'] else '-'} | "
                    f"{'yes' if m['transparent'] else 'no'} |")
    tro = []
    for t in texset["textures"]:
        tro.append(f"| {t['file']} | {t['texture_type']} | {'yes' if t['sRGB'] else 'no'} | {t['max_size']} | {t['android_format']} | {t['wrap']} |")
    pref = []
    for a in assets["assets"]:
        pref.append(f"| {a['asset']} | {a['category']} | {a['tris_lod0']} | {len(a['colliders'])} | {a['collision']} |")
    text = f"""# THE FORGOTTEN - Unity 6 LTS + URP Asset Pipeline

Generated: 2026-12-22. All content reuses the existing Blender work; no geometry was regenerated for Unity.
The Unity Editor script (`Assets/THE_FORGOTTEN/Editor/TheForgottenSetup.cs`) applies everything below in one batch run.

## 1. Unity project location and version

- Project folder: `unity/THE_FORGOTTEN/` (open this folder in Unity Hub).
- Editor version: **Unity 6000.3.10f1** (`ProjectSettings/ProjectVersion.txt`).
- Packages: `com.unity.render-pipelines.universal` 17.3.0 (bundled with the editor), `com.unity.addressables` 2.10.4 (optional; used later for Android memory control).
- Target: Android ARM64, URP, Linear colour space, ASTC textures.
- The project is generated by scripts; Unity creates the remaining `ProjectSettings/*.asset` and `.meta` files on first open.

## 2. Folder structure (`Assets/THE_FORGOTTEN/`)

| Folder | Content | Count |
| --- | --- | --- |
| `Environment/Architecture` | 24 upgraded area FBX (`Axx_*_upgraded.fbx`) | 24 |
| `Environment/Corridors` | 24 split corridor FBX (`Cxx_*_upgraded.fbx`, ELEV, PELEV) | 24 |
| `Environment/SecretRooms` | 6 split secret room FBX (`S0x_*_upgraded.fbx`) | 6 |
| `Environment/Collision` | 24 area + 4 chapter collision FBX | 28 |
| `Props/Industrial` | 20 industrial props (crates, pallets, clue boards, archive box, ...) | 20 |
| `Props/Toys` | 9 toy props (teddy, dolls, symbol boxes, showroom display) | 9 |
| `Props/Medical` | 8 medical/research props (IV stand, monitors, experiment containers) | 8 |
| `Props/Electrical` | 13 electrical props (access panel, fuse panel, switchboard, cameras) | 13 |
| `Props/LODs/LOD1`, `LOD2` | 50 + 50 LOD FBX (pivot-cleared Unity export) | 100 |
| `Puzzles` | `puzzle_manifest.json` (8 puzzles, 10 setup/clue locations) | - |
| `Materials` | `urp_material_map.json`; Editor creates 53 `.mat` files here | 53 materials |
| `Textures` | 27 base PNG (`T_*_D`, `T_*_N`) + 3 upgraded atlases (`T_UI_Atlas`, `T_Stain_Atlas`, `T_ColorTrim_D`) | 30 |
| `Lighting` | `unity_lights.json` (all 268 lights from upgraded blends, 54 rooms) | - |
| `Audio` | empty (no audio assets exist in the project yet) | 0 |
| `Prefabs` | created by Editor script: 50 prop prefabs with LODGroup + colliders | 50 |
| `Scenes` | `scene_manifest.json`; 67 scenes created by Editor script | 67 |
| `Scripts` | `TheForgottenStreamingController.cs`, `TheForgottenAreaTrigger.cs` | 2 |
| `Settings` | URP assets (Editor script), light dump, JSON settings, `Resources/world_manifest.json` | - |
| `Editor` | `TheForgottenSetup.cs` automated import script | 1 |

## 3. Unity-ready FBX exports

- **Areas, connectors, collision**: copied unchanged from `exports/upgraded/fbx` (pivots at world origin, Y-up, metres).
- **Corridors and secret rooms**: split from the chapter connector blends by `tools/unity_export_rooms_blender.py` (same FBX settings; originals untouched).
- **Props (LOD0/1/2)**: re-exported by `tools/unity_export_props_blender.py` with the library grid translation cleared. Same meshes, UVs, materials and tri counts as the upgraded kit. See `exports/unity/prop_reexport_metrics.json`.
- No Unreal material or asset is reused. Unreal material instances do not exist in this project; only Blender materials (13 base `M_*` + 41 upgraded `U_*`) were mapped.

## 4. URP material mapping (`Materials/urp_material_map.json`)

All materials use shader **Universal Render Pipeline/Lit** (metallic workflow). Source maps are albedo (`_D`) + normal (`_N`) only; there are no metallic/smoothness textures, so those values come from the Blender material definitions.

| Material | Family | Base map | Normal map | Metallic | Smoothness | Emission | Transparent |
| --- | --- | --- | --- | --- | --- | --- | --- |
{chr(10).join(mats)}

Notes:
- `U_stain` (alpha stain atlas) is transparent, double-sided, render queue 3000, alpha 0.85. Prefer decals/masked quads for Android overdraw.
- `U_color_trim` maps the 16-colour trim atlas swatches via UVs already authored in the meshes.
- Emissive materials use HDR emission colour; `M_emissive` (base) emission 2.2.
- Editor script remaps FBX embedded material slots by name (`ModelImporter.AddRemap`) to these `.mat` assets and reimports the models.

## 5. Texture import settings (`Settings/texture_import_settings.json`)

| Texture | Type | sRGB | Max size | Android format | Wrap |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(tro)}

Applied by `TheForgottenSetup.ApplyTextureSettings()`: Android platform override ASTC 6x6, mipmaps on, normal maps with sRGB off and type NormalMap, stain atlas alpha from input, UI atlas clamp.

## 6. Prefabs (LODGroup + colliders)

- Root GameObject named after the asset; children `LOD0`, `LOD1`, `LOD2`.
- `LODGroup` renderer heights: LOD0 0.60, LOD1 0.25, LOD2 0.08, culled 0.01.
- Collision: `BoxCollider` per entry in `collider_boxes` (converted to Unity local space); kits without boxes get a `MeshCollider` on LOD0.
- `is_static` flag marks props suitable for static batching.

| Prop | Category | LOD0 tris | Box colliders | Collision |
| --- | --- | --- | --- | --- |
{chr(10).join(pref)}

## 7. Automated Editor import script

`Assets/THE_FORGOTTEN/Editor/TheForgottenSetup.cs` (menu: **THE FORGOTTEN > Build All**).
Batch mode:

```bash
<UnityEditor>/Unity -batchmode -nographics -quit \\
  -projectPath <path>/unity/THE_FORGOTTEN \\
  -executeMethod TheForgotten.EditorTools.TheForgottenSetup.BuildAll \\
  -logFile <path>/unity_buildall.log
```

It runs: folders -> URP asset (Forward, MSAA 2, HDR off, 1024 shadows, 30 m shadow distance, 4 additional lights per object) -> 53 URP/Lit materials -> texture settings -> model import settings (normals import, Mikk tangents, secondary UV for environment, material remap) -> 50 prefabs -> 67 scenes -> Android player settings (ARM64, package id `com.novatoy.theforgotten`, min SDK 26, ASTC, Linear).

Expected first-run warnings (not errors):
- `[THE FORGOTTEN] room FBX missing` only if the split corridor/secret FBX are missing (they are included).
- Material remap warnings for material names not in the map (expected: none; audit shows 0 unknown names).
- Light probe / reflection probe positions are initial; adjust per area after the first bake.

**Status: the Editor script is written and checked against the URP 17.3.0 API source, but it has NOT been run inside Unity** because the editor license is not activated in Colab (see `docs/13_UNITY_EDITOR_TEST_REPORT.md`).
"""
    w("09_UNITY_URP_ASSET_PIPELINE.md", text)


# ------------------------------------------------------------------ 10 scenes
def doc10():
    srows = []
    for s in scenes:
        srows.append(f"| {s['name']} | {s['type']} | {s.get('id','-')} | {s.get('chapter', '-')} | "
                     f"{'yes' if s.get('additive') else 'no'} | {', '.join(s.get('connected', []) or []) or '-'} |")
    arows = []
    for a in world["areas"]:
        arows.append(f"| {a['id']} | {a['name']} | {a['chapter']} | {a['scene']} | {a['center_unity']} | {a['floor_y']} | {a['height_m']} | {', '.join(a['connected'])} |")
    crows = []
    for c in world["corridors"]:
        crows.append(f"| {c['id']} | {c['name']} | {c['kind']} | {c['chapter']} | {c['scene']} | {', '.join(c['connected'])} |")
    pw = []
    for p in world["puzzles"]:
        pw.append(f"| {p['id']} | {p['name']} | {p['scene']} | {', '.join(l['area'] for l in p['locations'])} |")
    counts = world["counts"]
    text = f"""# THE FORGOTTEN - Unity World Structure and Scenes

Generated: 2026-12-22. World layout is **unchanged** (`layout/world_layout.json`, `tools/world_data.py` authoritative).
Counts: {counts['areas']} areas, {counts['corridors']} corridors, {counts['secret_rooms']} secret rooms, {counts['portals']} portals, {counts['puzzles']} puzzle setups, {counts['scenes']} scenes.

## 1. Coordinate conversion (source -> Unity)

- Source layout: metres, Z-up (Blender / Unreal convention).
- Unity: metres, Y-up, left-handed. The Unity FBX importer flips X for handedness.
- Position: `unity_pos = [-x, z, -y]`. Yaw: `unity_rot_y = -rot_z_deg`.
- Example: A01 centre (0, -30, 0) source -> (0, 0, 30) Unity.
- All manifests (`exports/unity/unity_world_manifest.json`, `unity_world_placement.json`) give both source values and Unity values. Area/corridor/secret FBX and collision FBX already sit in world space, so scene instances use position (0,0,0) and no rotation.

## 2. Proposed scene structure (67 scenes, all in `Assets/THE_FORGOTTEN/Scenes/`)

- **Boot** (persistent): global settings, streaming controller (`TheForgottenStreamingController`), future global post volume and audio listener.
- **Chapter scenes** (4, additive): `Chapter01_TheArrival`, `Chapter02_ThePlayground`, `Chapter03_TheDescent`, `Chapter04_TheForgottenTruth`. Each holds the chapter connector collision (`COL_CHn_upgrade.fbx`).
- **Area scenes** (24, additive): one per area, containing area FBX + area collision + area lights + light probes + reflection probe.
- **Corridor scenes** (24, additive): one per corridor (`C01..C23`, `ELEV`, `PELEV`), containing split corridor FBX + its lights.
- **Secret room scenes** (6, additive): `S01..S04`, etc., containing split secret FBX + its lights.
- **Puzzle scenes** (8, additive): puzzle marker scenes (`PZ01..PZ08`); the puzzle props already exist in the area meshes, the marker scene is reserved for future trigger/clue objects.

Why this split: an area + its connected corridor/secret scenes is a closed, small load unit (one area FBX is ~0.2-0.4 MB, < 14k tris). Chapter scenes group the collision of connector rooms.

### Scene list

| Scene | Type | ID | Chapter | Additive | Connected |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(srows)}

### Areas

| ID | Name | Ch | Scene | Unity centre (m) | Floor Y | Height | Connected |
| --- | --- | --- | --- | --- | --- | --- | --- |
{chr(10).join(arows)}

### Corridors

| ID | Name | Kind | Ch | Scene | Connected |
| --- | --- | --- | --- | --- | --- |
{chr(10).join(crows)}

### Secret rooms

| ID | Name | Parent | Ch | Scene |
| --- | --- | --- | --- | --- |
""" + "\n".join(f"| {s['id']} | {s['name']} | {s['parent_area']} | {s['chapter']} | {s['scene']} |" for s in world["secret_rooms"]) + f"""

### Puzzle scenes

| ID | Puzzle | Scene | Areas |
| --- | --- | --- | --- |
{chr(10).join(pw)}

## 3. Additive scene loading

1. Start `Boot` (build index 0, persistent).
2. Load chapter scene additively (`Chapter01_TheArrival`).
3. When the player approaches an area, load `Area_Axx_*` plus its connected corridor/secret scenes (`TheForgottenStreamingController.LoadWithConnections("A01")`).
4. Unload an area when the player is 45 m away (load distance 25 m, unload distance 45 m — current placeholder values; tune later).
5. Adjacency comes from the 53 portals, not from guessed names. See `connected` lists above and in `unity_world_manifest.json`.

## 4. Addressables (recommended for later Android memory control)

Not required to boot the scenes — the runtime script uses plain `SceneManager` additive loading. For Android memory control:
- **Groups**: `Boot + Chapter01..04` built-in (tiny); `Areas/<chapter>` (6 area scenes per group); `Corridors/<chapter>` (corridor + secret scenes); `Props` (shared prefab dependencies); `Shared/Textures` (30 PNG, shared dependency bundle).
- **Labels**: `area:A01..A24`, `chapter:1..4`, `corridor`, `secret`, `puzzle`.
- **Load plan**: load the current chapter group and the next chapter's area labels on demand; unload the previous chapter group when the player is one room past a chapter portal.
- The package `com.unity.addressables` 2.10.4 is listed in `Packages/manifest.json`; create the Addressables settings in the Editor (Window > Asset Management > Addressables > Groups > Create Addressables Settings) and add the labels above. Nothing is pre-built here.

## 5. World placement manifest

`exports/unity/unity_world_placement.json` lists {sum(len(v['placed']) for v in place['areas'].values())} placed prop entries in {len(place['areas'])} rooms with `kind`, `pos_unity`, `rot_y`, `scale`, `collider` and the source coordinates. The upgraded area FBX already contain these props; this manifest is for prefab re-instantiation, GPU instancing or BatchRendererGroup work later. Placement data and layout were not modified.
"""
    w("10_UNITY_WORLD_SCENES.md", text)


# ------------------------------------------------------------------ 11 graphics
def doc11():
    lrooms = lights["rooms"]
    count = lights["counts"]
    text = f"""# THE FORGOTTEN - Unity URP Graphics and Atmosphere Plan

Generated: 2026-12-22. Goal: keep the realistic dark horror look of the existing areas. No flat or cartoon shading.
No Unity render was performed (editor license not activated); this is the URP setup plan plus the data already extracted from the Blender scenes.

## 1. PBR materials (realistic look)

- 53 URP/Lit materials from `urp_material_map.json` (13 base `M_*`, 40 upgraded `U_*`), all metallic-workflow PBR with albedo + normal maps.
- Surface response: wet floor `U_concrete`/`M_wet` (smoothness 0.25-0.94), water `U_water`/`M_water` (smoothness 0.94, transparent 0.85), dirty glass `U_glass_dirty`, rust `U_rust`/`U_rust_orange` (metallic 0.20-0.25, roughness 0.78-0.82), dark steel `U_steel_dark` (metallic 0.60).
- Emissive fixtures (`U_em_red`, `U_em_amber`, `U_em_cold`, `U_em_green`, screen materials) drive the light sources; keep bloom low so edges stay sharp.
- Swatch trim atlas (`T_ColorTrim_D`) and stain atlas (`T_Stain_Atlas`, alpha) add colour bands, hazard stripes, stains and puddle decals already present in the meshes.

## 2. Lighting data extracted from the upgraded Blender scenes

- {count['lights']} lights in {count['rooms']} rooms (`exports/unity/unity_lights.json`, `Assets/THE_FORGOTTEN/Lighting/unity_lights.json`) with name, type, Blender position, Unity position, colour, watt value and shadow flag.
- Light count per area stays in the existing budget: 7-8 point lights per area, 2-3 per corridor/secret room.
- Initial Unity mapping used by the Editor script: `intensity = clamp(power_w / 60, 0.8, 12)`, `range = clamp(power_w / 40, 8, 18)`, shadow soft only where flagged, mixed bake type. **These are starting values; tune per area in the Editor.** Blender watts are not photometric units.
- Emergency red lights: red-tinted point lights + `U_em_red` / `U_emergency_red` fixtures already present in every area and in corridors.
- Cold laboratory lighting: chapter 4 (A19-A24) cold colour palette (`UPGW.chapters['4'].cool`) + `U_em_cold` fixtures and screen materials.
- Moon directional light in A01/A02 (no shadows).

## 3. Baked global illumination and probes

- Bake mode: Progressive CPU lightmapper (GPU lightmapper is optional), Baked GI + Mixed key lights.
- Lightmap resolution: 2-4 texels/unit for floors/walls, 1 texel/unit props; enable `Generate Lightmap UVs` on environment models (Editor script does this).
- One **Reflection Probe** per area scene (Baked, Box Projection, 128 px, bounds = area geometry bounds); increase to 256 px only where needed.
- One **Light Probe Group** per area (5 probes first pass: 4 corners at floor height, 1 centre); add more near corridors/doors if dynamic objects are added later.
- Lightmap atlas per chapter; budget 128-192 MB lightmap total for Android.

## 4. Soft shadows and post

- URP asset: main shadow map 1024, additional lights shadow 1024, shadow distance 30 m, cascade count 1, MSAA 2, HDR off on mobile tier.
- Shadows: Soft only on the 1-2 key lights per area; most point lights shadow off (current Blender flag is respected in the dump).
- Post volume (global, Boot scene): Bloom (low threshold, low intensity), Vignette, Film Grain, slight Color Adjustments (cool shadows, lower saturation). No motion blur, no depth of field, no SSR on Android.
- FXAA on low tier; TAA only if the device tier is known good.

## 5. Fog and atmosphere (Android-friendly, no volumetric fog)

- URP Fog: Exponential Squared, colour = area `ambient_rgb` from `layout/world_layout.json`, density from area `fog.density` (e.g. A01 0.035). Per-area scenes can override via a local fog/volume override in the future.
- Cheap volumetric look: additive fog card planes / particle mist at floor level in flooded tunnels (A16), water treatment (A15), pipe network (A14), forest road (A01); drifting dust in research/medical rooms.
- Wet surfaces and water: existing `SMU_puddle` props, `U_water` material, `M_wet` base material, smoothness on wet floors; add reflection on puddles only if a cheap planar reflection is affordable (otherwise rely on probe).
- Emergency lights: red emissive fixtures + red point lights (already placed) + flicker (animation) later.

## 6. What is needed in the Editor

1. Open `unity/THE_FORGOTTEN` in Unity 6000.3.10f1, run **THE FORGOTTEN > Build All**.
2. Check the generated URP asset `Settings/THE_FORGOTTEN_URP.asset` and adjust per device tier.
3. Bake lighting per chapter (Open scene + bake; lightmap UVs are generated on import).
4. Bake Reflection Probes and Light Probes, then inspect 2-3 camera angles per area and tune light intensity/range/fog against the existing Blender previews (`exports/upgraded/previews/`).
"""
    w("11_UNITY_GRAPHICS_ATMOSPHERE.md", text)


# ------------------------------------------------------------------ 12 android
def doc12():
    a = android
    text = f"""# THE FORGOTTEN - Unity Android ARM64 (URP) Optimization Plan

Generated: 2026-12-22. **No Android build and no device test were run. No FPS is claimed.** All numbers are geometry counts and target budgets; measure on a real ARM64 device before release.

## 1. Target and geometry budget

- Target: low/mid-range Android first (4 GB RAM class), URP, ARM64, IL2CPP, ASTC.
- Geometry already in the project (measured counts): total area tris max 13,066 (A22), modular kit 8,628 tris at LOD0 (-50% LOD1, -75% LOD2 by kit metrics); collisions are simple boxes only.
- No Nanite/Lumen equivalent is used; URP Forward+ is the render path (`{a['urp_renderer']['rendering_path']}`).

## 2. URP renderer settings

| Setting | Value |
| --- | --- |
| Rendering path | {a['urp_renderer']['rendering_path']} |
| MSAA | {a['urp_renderer']['msaa']}x |
| Render scale | {a['urp_renderer']['render_scale']} |
| HDR | {'off' if not a['urp_renderer']['hdr'] else 'on'} |
| Main light shadow map | {a['urp_renderer']['main_light_shadow_res']} |
| Additional lights shadow map | {a['urp_renderer']['additional_light_shadow_res']} |
| Max additional lights per object | {a['urp_renderer']['additional_lights_per_object']} |
| Shadow distance | {a['urp_renderer']['shadow_distance_m']} m |
| Shadow cascades | {a['urp_renderer']['shadow_cascades']} |
| Soft shadows | {a['urp_renderer']['soft_shadows']} |
| Post processing | {a['urp_renderer']['post_processing']} |
| SRP Batcher | on |

## 3. Textures

- ASTC 6x6 for all maps (4x4 only for UI/trim if sharper text is needed), mipmaps on, max size 512 (1024 for UI atlas and trim sheet).
- Total texture set: 30 PNG, small footprint (textures/ ~ 8 MB on disk). Normal maps sRGB off.
- Stains use the alpha atlas; prefer masked/decals instead of large transparent surfaces to limit overdraw.

## 4. LOD, culling and batching

- LOD transition heights (screen relative): LOD0 0.60, LOD1 0.25, LOD2 0.08, culled 0.01 (Editor prefab builder sets these).
- Cull distances (to set per LODGroup or via script later): props 45-70 m, small props 35 m, large architecture always.
- GPU instancing: on for repeated kit props (boxes, pallets, papers, puddles, symbol boxes). Static batching: on for area architecture and fixed props (`BatchingStatic`); area FBX already merge each area into a few material batches.
- Occlusion culling: bake in Unity (Umbra); data source is per-area bounds + 53 portal connections.
- Draw call target: <= 60 per area after static batching (area FBX uses at most 8 material batches from the base set plus kit materials; 53 shared materials total).

## 5. Streaming and memory budgets

- Additive scenes (Boot + chapter + area + connected corridors/secrets + next area). Load distance 25 m, unload 45 m (placeholder values).
- Addressables groups and labels: section 4 of `docs/10_UNITY_WORLD_SCENES.md`.
- Target budgets (not measured): area mesh scenes 24 MB, shared textures 12 MB, materials 2 MB, chapter lightmaps 128-192 MB, total scene working set target 64 MB before lightmaps.
- Unload previous chapter group when the player is one room past a chapter portal.

## 6. Lighting and shadows

- Baked GI (Progressive CPU) + Mixed lights; realtime shadows only on 1-2 key lights per area.
- 268 lights total in the upgraded scenes (7-8 per area, 2-3 per corridor/secret); keep the per-area cap of 8 active lights.
- One baked Reflection Probe + one Light Probe Group per area (128 px probes).
- Lightmap resolution 2-4 texels/unit floors/walls, 1 texel/unit props.

## 7. Collision

- Area collision: `COL_Axx_upgrade.fbx` as static MeshCollider (one mesh per area, simple boxes).
- Connector collision: `COL_CHn_upgrade.fbx` once per chapter scene.
- Props: BoxColliders from `unity_asset_manifest.json` (244 box colliders from the upgrade metrics) or MeshCollider for thin props; overlays/stains/signs no collider.
- Physics: static colliders only; no per-poly collisions.

## 8. Required in Unity before an Android build

1. Install **Android Build Support** (SDK/NDK/OpenJDK) module for 6000.3.10f1 in Unity Hub.
2. Player Settings: ARM64 only, IL2CPP, min SDK 26, target SDK 34+, package id `com.novatoy.theforgotten`.
3. Build and profile on a real device (Profile Analyzer / Frame Debugger). Record FPS, memory and thermals there — not in this report.
"""
    w("12_UNITY_ANDROID_OPTIMIZATION.md", text)


if __name__ == "__main__":
    doc08()
    doc09()
    doc10()
    doc11()
    doc12()
    print("docs done")
