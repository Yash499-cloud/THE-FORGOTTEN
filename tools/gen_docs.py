"""Generate placement JSON and markdown reports from layout + build metrics."""
import json, os, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
layout = json.load(open(os.path.join(ROOT, "layout", "world_layout.json")))
MET = os.path.join(ROOT, "exports", "metrics")

def load_metrics():
    m = {"areas": {}, "chapters": {}, "assets": []}
    for f in sorted(glob.glob(os.path.join(MET, "A*.json"))):
        d = json.load(open(f)); m["areas"][d["id"]] = d
    for f in sorted(glob.glob(os.path.join(MET, "CH*.json"))):
        d = json.load(open(f)); m["chapters"][d["chapter"]] = d
    ap = os.path.join(MET, "assets_manifest.json")
    if os.path.exists(ap):
        m["assets"] = json.load(open(ap))
    return m

# ------------------------------------------------------------ placement JSON
def write_placement():
    out = {"meta": {"project": "THE FORGOTTEN", "description": "Global coordinates and placement data for Unreal Engine 5.9 (cm, Z up). Blender source is in metres; ue_cm = m * 100.",
                    "units": "centimetres", "axis": "X east, Y north, Z up", "version": "1.0"},
           "areas": [], "corridors": [], "secret_rooms": [], "portals": layout["portals"], "lights": []}
    for a in layout["areas"]:
        cx, cy, cz = a["center_m"]
        doors = []
        for p in layout["portals"]:
            if p["id"] in a["doors"]:
                doors.append({"portal": p["id"], "kind": p["kind"], "to": p["to"] if p["from"] == a["id"] else p["from"],
                              "gap_ue_cm": [round(v * 100) for v in p["gap_m"]] + [round(p["z_m"] * 100)],
                              "size_ue_cm": [round(p["width_m"] * 100), round(p["height_m"] * 100)]})
        props = []
        for i, p in enumerate(a["props"]):
            props.append({"idx": i, "asset": "SM_" + p["type"], "pos_ue_cm": [round((cx + p["x"]) * 100), round((cy + p["y"]) * 100), round((a["floor_z"] + p["z"]) * 100)],
                          "rot_yaw_deg": p["rot"], "scale": p["scale"]})
        lights = []
        for i, L in enumerate(a["lights"]):
            lights.append({"area": a["id"], "idx": i, "type": L["type"], "pos_ue_cm": [round((cx + L["x"]) * 100), round((cy + L["y"]) * 100), round((a["floor_z"] + L["z"]) * 100)],
                           "color": L["color"], "power_w": L["power_w"], "radius_m": L["radius_m"]})
        out["lights"] += lights
        out["areas"].append({"id": a["id"], "name": a["name"], "chapter": a["chapter"], "style": a["style"],
                             "bounds_m": a["rect_m"], "bounds_ue_cm": [round(v * 100) for v in a["rect_m"]],
                             "center_ue_cm": [round(cx * 100), round(cy * 100), round(cz * 100)],
                             "size_ue_cm": a["size_ue_cm"], "floor_z_cm": round(a["floor_z"] * 100), "height_cm": round(a["height"] * 100),
                             "entry": a["entry"], "exit": a["exit"], "doors": doors, "secret_rooms": a["secret_rooms"],
                             "landmarks": a["landmarks"], "props": props, "fog": a["fog"], "ambient_rgb": a["ambient_rgb"]})
    for c in layout["corridors"]:
        out["corridors"].append({"id": c["id"], "name": c["name"], "kind": c["kind"], "bounds_ue_cm": [round(v * 100) for v in c["rect_m"]],
                                 "center_ue_cm": [round((c["x0"] + c["x1"]) * 50), round((c["y0"] + c["y1"]) * 50), round(c["z_floor"] * 100)],
                                 "size_ue_cm": [round((c["x1"] - c["x0"]) * 100), round((c["y1"] - c["y0"]) * 100), round((c["z_ceil"] - c["z_floor"]) * 100)]})
    for s in layout["secret_rooms"]:
        out["secret_rooms"].append({"id": s["id"], "name": s["name"], "parent_area": s["parent_area"], "bounds_ue_cm": [round(v * 100) for v in s["rect_m"]],
                                    "center_ue_cm": [round((s["x0"] + s["x1"]) * 50), round((s["y0"] + s["y1"]) * 50), round(s["z_floor"] * 100)]})
    os.makedirs(os.path.join(ROOT, "exports", "placement"), exist_ok=True)
    p = os.path.join(ROOT, "exports", "placement", "world_placement.json")
    json.dump(out, open(p, "w"), indent=1)
    return p

def kb(n):
    return f"{n/1024:.1f} KB"

def mb(n):
    return f"{n/1048576:.2f} MB"

def table(headers, rows):
    out = "| " + " | ".join(headers) + " |\n| " + " | ".join(["---"] * len(headers)) + " |\n"
    for r in rows:
        out += "| " + " | ".join(str(x) for x in r) + " |\n"
    return out

def write_world_design(M):
    L = layout
    rows = []
    for a in L["areas"]:
        rows.append([a["id"], a["name"], a["chapter"], f'{a["size_m"][0]:g} x {a["size_m"][1]:g} x {a["height"]:g}', a["floor_z"],
                     f'{a["center_ue_cm"][0]}, {a["center_ue_cm"][1]}, {a["center_ue_cm"][2]}', ", ".join(a["doors"]), ", ".join(a["secret_rooms"]) or "-"])
    t_areas = table(["ID", "Area", "Ch", "Size m (W x D x H)", "Floor Z m", "UE centre cm (X, Y, Z)", "Doors", "Secret"], rows)
    lm = "\n".join(f'- **{a["id"]} {a["name"]}**: ' + "; ".join(a["landmarks"]) for a in L["areas"])
    cor = table(["ID", "Name", "Kind", "Bounds m (x0,y0,x1,y1)", "Floor Z", "Ceil Z"],
                [[c["id"], c["name"], c["kind"], ", ".join(str(v) for v in c["rect_m"]), c["z_floor"], c["z_ceil"]] for c in L["corridors"]])
    sec = table(["ID", "Name", "Parent area", "Bounds m (x0,y0,x1,y1)", "Floor Z", "Height"],
                [[s["id"], s["name"], s["parent_area"], ", ".join(str(v) for v in s["rect_m"]), s["z_floor"], s["height"]] for s in L["secret_rooms"]])
    txt = f'''# THE FORGOTTEN - World Design Document

## 0. Source of truth note

No existing world layout or source coordinate file was found in the workspace. The 24 area names and chapter order come from the brief. All coordinates, sizes, portals and secret rooms in this document were designed here and are defined in `tools/world_data.py`. That file is the single source of truth. Change it, run `tools/gen_layout.py`, and every derivative file updates.

## 1. Coordinate system

- Layout source: metres, Blender 1 unit = 1 m. Unreal Engine: centimetres, `ue_cm = m * 100`.
- Axes: X east, Y north, Z up. Grid: 2 m. Origin: forest road centre at its north gate (0, 0, 0).
- Floor levels: Chapter 1 and 2 at Z = 0 m. Chapter 3 at Z = -9 m (A18 at Z = -21 m, reached by the cargo elevator). Chapter 4 at Z = -21 m.
- Playable path length (gate A01 to The Core A24): about 890 m of centre-line travel, plus vertical drops of 9 m (stairwell C12) and 12 m (cargo elevator A17).

## 2. World structure

Linear, chapter-based chain of 24 areas, 24 connectors, 6 hidden secret rooms and 53 portals. Chapter -> area chain:

- **Chapter 1 - The Arrival**: A01 Forest Road -> C01 -> A02 Parking Lot -> C02 -> A03 Security Checkpoint -> C03 -> A04 Loading Dock -> C04 -> A05 Main Reception -> C05 -> A06 Office Wing -> C06
- **Chapter 2 - The Playground**: A07 Toy Showroom -> C07 -> A08 Assembly Hall -> C08 -> A09 Packaging Hall -> C09 -> A10 Main Warehouse -> C10 -> A11 Toy Testing Arena -> C11 -> A12 Maintenance Workshop -> C12 (stairwell, -9 m)
- **Chapter 3 - The Descent**: A13 Power Station -> C13 -> A14 Pipe Network -> C14 -> A15 Water Treatment Facility -> C15 -> A16 Flooded Tunnels -> C16 -> A17 Cargo Elevator -> ELEV / PELEV (-21 m) -> A18 Underground Storage -> C18
- **Chapter 4 - The Forgotten Truth**: A19 Research Wing -> C19 -> A20 Experiment Chambers -> C20 -> A21 Medical Section -> C21 -> A22 Memory Archive -> C22 -> A23 Security Control Center -> C23 -> A24 The Core

## 3. Area table (24 areas)

{t_areas}
## 4. Area landmarks

{lm}

## 5. Connectors (24)

{cor}
## 6. Secret rooms (6, hidden doors)

{sec}
## 7. Atmosphere per area

Every area has an ambient colour, optional fog density and 4-8 point lights in `layout/world_layout.json` (field `lights`, `fog`, `ambient_rgb`). Open-sky areas: A01, A02. Fog is defined for all areas except A05 and A06. Use exponential height fog in UE with the per-area density as a starting value.

## 8. Validation

- Areas: {len(L['areas'])}, connectors: {len(L['corridors'])}, secret rooms: {len(L['secret_rooms'])}, portals: {len(L['portals'])}.
- Graph nodes reached from A01: {L['validation']['reached_nodes']} of {L['validation']['total_nodes']}.
- Layout issues: {L['validation']['issues'] if L['validation']['issues'] else 'none'}.
- 3D overlap check: every pair of rectangles tested for plan overlap inside a shared Z range. Exempt: the elevator shaft ELEV and its bottom passage PELEV sit under A17 on purpose.
'''
    open(os.path.join(ROOT, "docs", "01_WORLD_DESIGN.md"), "w").write(txt)

def write_connections(M):
    rows = []
    for p in layout["portals"]:
        rows.append([p["id"], p["kind"], p["from"], p["to"], p["axis"], p["plane_m"], p["center_m"], p["z_m"], p["width_m"], p["height_m"], f'{p["ue_cm"]["gap"][0]}, {p["ue_cm"]["gap"][1]}, {p["ue_cm"]["gap"][2]}'])
    t = table(["Portal", "Kind", "From", "To", "Axis", "Plane m", "Centre m", "Z m", "Width m", "Height m", "UE gap cm (X, Y, Z)"], rows)
    txt = f'''# THE FORGOTTEN - Portal and Connection Audit

All 53 portals are defined in `tools/world_data.py` (`PORTALS`). Each portal was checked by `tools/gen_layout.py`:

1. The portal plane lies on the boundary wall of BOTH connected nodes.
2. The opening span lies fully inside the wall span (no door cut through a corner).
3. The portal floor Z equals the floor Z of both nodes (stairwell C12 allows its upper landing Z = 0).
4. Door height fits inside the node height.
5. No 3D overlap between any two nodes (except the elevator shaft under A17, by design).
6. BFS from A01 reaches every node: {layout['validation']['reached_nodes']} / {layout['validation']['total_nodes']}. Result: {'PASS' if layout['validation']['ok'] else 'FAIL'}.

## Door / portal table

{t}
## Vertical connections

- **C12 Descent Stairwell** (P23 upper at Z = 0 m, P24 lower at Z = -9 m): 16 solid steps, 16 m run, 9 m drop, top landing and bottom landing, handrails.
- **A17 Cargo Elevator** (P33 vertical link A17 -> ELEV, P34 ELEV -> PELEV, P35 PELEV -> A18): elevator car inside the shaft; A17 floor has a real opening (4-piece floor slab); shaft runs Z = -21 m to -5.8 m.

## Hidden doors (secret rooms)

P48-P53 are 1.6 m x 2.4 m hidden portals connecting A06->S01, A10->S02, A16->S03, A19->S04, A22->S05, A24->S06. Each secret room is fully enclosed except for its hidden door.
'''
    open(os.path.join(ROOT, "docs", "02_CONNECTIONS_AUDIT.md"), "w").write(txt)

def write_android(M):
    areas = M["areas"]
    rows = []
    for a in layout["areas"]:
        m = areas.get(a["id"], {})
        rows.append([a["id"], a["name"], m.get("tris", "-"), m.get("collision_tris", "-"), m.get("collision_boxes", "-"), m.get("objects", "-"), m.get("material_count", "-"), m.get("lights", "-"), kb(m.get("fbx_bytes", 0)), kb(m.get("collision_fbx_bytes", 0))])
    t_areas = table(["ID", "Area", "Tris", "Collision tris", "Collider boxes", "Objects", "Materials", "Lights", "Visual FBX", "Collision FBX"], rows)
    total_tris = sum(areas[a["id"]]["tris"] for a in layout["areas"] if a["id"] in areas) + sum(c["tris"] for c in M["chapters"].values())
    total_fbx = sum(areas[a["id"]]["fbx_bytes"] + areas[a["id"]]["collision_fbx_bytes"] for a in layout["areas"] if a["id"] in areas) + sum(c["fbx_bytes"] + c["collision_fbx_bytes"] for c in M["chapters"].values())
    assets = M["assets"]
    asset_rows = [[x["asset"], x["tris"], kb(x["bytes"])] for x in assets]
    t_assets = table(["Modular asset", "Tris", "FBX size"], asset_rows)
    asset_bytes = sum(x["bytes"] for x in assets)
    tex_dir = os.path.join(ROOT, "textures")
    tex_files = sorted(os.listdir(tex_dir)) if os.path.isdir(tex_dir) else []
    tex_bytes = sum(os.path.getsize(os.path.join(tex_dir, f)) for f in tex_files)
    max_tris = max((areas[a["id"]]["tris"] for a in layout["areas"] if a["id"] in areas), default=0)
    txt = f'''# THE FORGOTTEN - Android Optimization Report

Target device class: low and mid-range Android first (4 GB RAM, mid-tier mobile GPU). Target engine: Unreal Engine 5.9, mobile renderer. **No Lumen, no Nanite, no virtual shadow maps.**

All numbers below are **design targets** and **measured geometry counts from the generated Blender source**. They are **not measured frame times on a phone** - no Android device test was run.

## 1. Budgets (target) vs generated content (measured)

| Item | Android target | Generated in this project |
| --- | --- | --- |
| Triangles per area | <= 60,000 | max {max_tris:,} (all 24 areas), total {total_tris:,} incl. connectors |
| Draw calls per area | <= 120 | <= 8 material batches per area when merged; ~70-110 instanced objects before merge |
| Texture tiles | 512 x 512, 1 trim sheet 1024 x 512 | 13 tileable materials x (albedo + normal) + 1 trim sheet |
| Texture memory (runtime) | <= 40 MB | ~{len(tex_files)} PNG files, {mb(tex_bytes)} on disk (compressed); ~36 MB GPU if all loaded uncompressed RGB8+mips, ~9-10 MB with ASTC/ETC2 4 bpp |
| Materials per area | <= 8 | max {max((m.get('material_count', 0) for m in areas.values()), default=0)} |
| Lights per area | <= 8 | 4-8 point lights per area (max 8); one moon directional light in A01 and A02, no shadows |
| Collision | simple boxes / convex only | box colliders only, see table |
| LOD | 2 LODs for reusable props | LOD0 only in greybox (LOD plan in section 4) |
| Streaming unit | 1 chapter + neighbour areas | 4 chapters, 24 area sublevels, 4 connector groups |
| Environment asset footprint | <= 60 MB packaged | FBX visual {kb(total_fbx)} + modular asset FBX {kb(asset_bytes)} + textures {mb(tex_bytes)} |

## 2. Area-wise geometry and collision table

{t_areas}
## 3. Connector geometry

{table(['Chapter', 'Connectors', 'Tris', 'Collision tris', 'Collider boxes', 'Objects', 'Visual FBX'], [[c['chapter'], ', '.join(c['connectors']), c['tris'], c['collision_tris'], c['collision_boxes'], c['objects'], kb(c['fbx_bytes'])] for c in M['chapters'].values()])}
## 4. LOD strategy

- **LOD0** (0-25 m): current modular asset (12-700 tris).
- **LOD1** (25-60 m): simplified proxy (box + 1-2 details), about 30% of LOD0 tris. Enable Auto LOD in UE or create in Blender before production art.
- **Cull distance**: props 45-70 m, small props (crate, barrel, chair, toy_block) 35 m. Large architectural walls and floors stay.
- Use **Hierarchical Instanced Static Mesh** for repeated modules (wall segments, pillars, crates, barrels, racks, pipes) to cut draw calls. Placement data for HISM is in `exports/placement/world_placement.json`.

## 5. Collision strategy

- Dedicated collision meshes: `exports/fbx/collision/COL_<area>.fbx` and `COL_CH<n>_Connectors.fbx`.
- Collision is built from simple boxes only (floor slabs, wall panels, prop AABBs). No per-poly collision. Stairs C12 have solid step boxes (walkable ramp alternative: replace with a single sloped box collider in UE if needed).
- Import collision with "One Convex Hull Per UCX" or use the provided `COL_` meshes as simple collision; set "Complex as simple" only if walking on exact props is required.

## 6. Streaming boundaries

- Persistent level: global lighting, fog, post process, world settings.
- Sublevels: `A01` ... `A24` (one per area) + `CH1..CH4_Connectors` (4 groups) + `L_Elevator` (A17 shaft + passage).
- Keep the current area + all connectors adjacent to it + the next area loaded. Unload previous area when the player is 1 room away.
- Suggested streaming volumes at every portal (loading distance 25 m, unload distance 45 m).

## 7. Lighting budget

- Mobile renderer: movable directional light off except A01/A02 moon (no shadows). Point lights: max 8 active per area, no shadows on mobile except max 2 key lights. Everything else: **baked static lighting** (Lightmass, low quality, 512-1024 lightmap resolution for floors/walls, lightmap atlas shared).
- Emissive fixture meshes mark each light source (generated above every interior light).
- Use exponential height fog (per-area density in layout JSON) and a simple post process (vignette, low bloom, grain) instead of volumetric fog.

## 8. Modular asset library

{t_assets}
Total modular assets: {len(assets)}, {kb(asset_bytes)} of FBX, {sum(x['tris'] for x in assets):,} triangles across all unique modules.

## 9. Size estimate for the Android package

- FBX (areas + collision + connectors): {kb(total_fbx)}
- Modular assets FBX: {kb(asset_bytes)}
- Textures (PNG, compressed on disk): {mb(tex_bytes)}; in an Android package with ETC2/ASTC compression the same set is about 3-5 MB.
- JSON, scripts and docs: < 1 MB.
- **Expected additional download size for the environment: about 10-20 MB** before engine code and base APK. This is an estimate, not a packaged build measurement (no UE build was produced here).
'''
    open(os.path.join(ROOT, "docs", "03_ANDROID_OPTIMIZATION_REPORT.md"), "w").write(txt)

def write_ue(M):
    fbx_areas = sorted(f for f in os.listdir(os.path.join(ROOT, "exports", "fbx", "areas")) if f.endswith(".fbx"))
    fbx_conn = sorted(f for f in os.listdir(os.path.join(ROOT, "exports", "fbx", "connectors")) if f.endswith(".fbx"))
    fbx_col = sorted(f for f in os.listdir(os.path.join(ROOT, "exports", "fbx", "collision")) if f.endswith(".fbx"))
    fbx_assets = sorted(f for f in os.listdir(os.path.join(ROOT, "exports", "assets_fbx")) if f.endswith(".fbx"))
    txt = f'''# THE FORGOTTEN - Unreal Engine 5.9 Import Manifest

## Status (read first)

Unreal Editor is **not available in this environment**. The package was generated and checked in Blender 4.2.3 LTS (headless), validated with Python, and rendered with Cycles for previews. **Nothing in this package was imported or tested inside Unreal Engine 5.9.** The steps below are the intended import procedure and must be verified in the editor.

## 1. Package contents

| Folder | Files | Purpose |
| --- | --- | --- |
| `fbx/areas/` | {len(fbx_areas)} FBX | Merged visual geometry per area, one mesh object per module/prop, named `Axx_*` |
| `fbx/connectors/` | {len(fbx_conn)} FBX | Corridors, stairwell, elevator shaft and secret rooms per chapter (`CH1..CH4_Connectors.fbx`) |
| `fbx/collision/` | {len(fbx_col)} FBX | Simple box collision meshes (`COL_Axx.fbx`, `COL_CHn_Connectors.fbx`) |
| `assets_fbx/` | {len(fbx_assets)} FBX | Modular reusable environment assets (`SM_*.fbx`), origin at base centre |
| `blend/` | .blend | Blender source: `ModularAssets.blend`, per-area and connector `.blend` files |
| `renders/` | 24 PNG | Preview renders of all 24 areas (Cycles, 800 x 450) |
| `placement/world_placement.json` | 1 JSON | Global coordinates (cm), props, lights, doors and portals for HISM / Blueprint placement |
| `../layout/world_layout.json` | 1 JSON | Layout source (metres + UE cm) incl. validation |
| `../textures/` | {len([f for f in os.listdir(os.path.join(ROOT, 'textures'))]) if os.path.isdir(os.path.join(ROOT, 'textures')) else 0} PNG | Mobile textures: `T_<material>_D.png`, `T_<material>_N.png` (512) and `T_TrimSheet_D.png` (1024 x 512) |

## 2. Units and axes

- Blender FBX export used: `axis_forward=-Z`, `axis_up=Y`, `apply_scale_options=FBX_SCALE_UNITS`, scale 1.0. Source is in metres; UE expects centimetres.
- In the UE FBX importer keep **Convert Scene Unit** ON and **Import Uniform Scale 1.0**. Expected result: a 4 m wall panel is 400 cm. If a mesh imports 100x too large or too small, set Import Uniform Scale to 0.01 or 100 respectively (check one area before batch import).
- All geometry is Z-up in UE after conversion. Door gaps in `world_placement.json` and `layout/world_layout.json` are already in centimetres.

## 3. Recommended import order

1. Content Browser: create folders `/Game/TheForgotten/Areas`, `/Game/TheForgotten/Connectors`, `/Game/TheForgotten/Collision`, `/Game/TheForgotten/Assets`, `/Game/TheForgotten/Textures`.
2. Import `textures/*.png` first (Compression: Default for `_D`, Normalmap for `_N`; uncheck sRGB for `_N`). Texture group World, max size 512 (1024 for trim sheet).
3. Import `assets_fbx/*.fbx` (Static Mesh, Combine Meshes ON, Generate Lightmap UVs OFF, Auto Generate Collision OFF unless wanted).
4. For each area: import `fbx/areas/Axx_*.fbx` into `/Game/TheForgotten/Areas/Axx`; import `fbx/collision/COL_Axx.fbx` as static mesh with **Collision Complexity = Use Simple Collision as Complex** or add it as a separate collision mesh in the area Blueprint.
5. Import `fbx/connectors/CHn_Connectors.fbx` + `fbx/collision/COL_CHn_Connectors.fbx`.
6. Create one sublevel per area (`A01` ... `A24`) and four connector sublevels. Add a `LevelStreamingVolume` around each area; load current + next area + adjacent connectors (see Android report section 6).
7. Place lights from `placement/world_placement.json` (`lights` array, already in cm). Use movable or stationary point lights; bake static lighting for mobile.
8. Optional: use `props` / `corridors` in `world_placement.json` to place HISM instances of the modular `SM_*` assets instead of the merged area FBX meshes (best draw-call result on Android).

## 4. Materials

The FBX files reference materials by name: `M_concrete`, `M_metal`, `M_rust`, `M_tile`, `M_carpet`, `M_rubber`, `M_wet`, `M_nature`, `M_hazard`, `M_wood`, `M_water`, `M_glass`, `M_emissive`. After import, assign UE Material Instances that use `T_<name>_D` and `T_<name>_N`. Blender source files reference `../textures/` (set `TF_TEX_DIR` if you move the folder and rebuild).

## 5. Streaming / chapter layout

- Chapter 1: A01-A06 + CH1_Connectors
- Chapter 2: A07-A12 + CH2_Connectors
- Chapter 3: A13-A18 + CH3_Connectors (includes C12 stairwell, ELEV shaft, PELEV passage)
- Chapter 4: A19-A24 + CH4_Connectors

## 6. Known limitations / to verify in UE

- No UE import test was done (editor not available here). Check scale, material slots, collision and lightmap UVs on one area first.
- Lightmap UVs are not authored; enable Generate Lightmap UVs on import or build them in Blender for baked lighting.
- Props are low-poly greybox quality by design (Android budget first). Replace hero landmark props with final art later.
- Stairs C12 use solid step boxes for collision; swap for a ramp collider if the character controller sticks.
'''
    open(os.path.join(ROOT, "docs", "04_UE59_IMPORT_MANIFEST.md"), "w").write(txt)

if __name__ == "__main__":
    p = write_placement()
    M = load_metrics()
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    write_world_design(M); write_connections(M); write_android(M); write_ue(M)
    print("placement:", p, os.path.getsize(p), "bytes")
    print("docs written; areas with metrics:", len(M["areas"]), "chapters:", len(M["chapters"]), "assets:", len(M["assets"]))
