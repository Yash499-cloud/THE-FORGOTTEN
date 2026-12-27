# THE FORGOTTEN - Unity 6 LTS Compatibility Audit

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
| **Audited total** | **206** | split rooms come from the connector blends and are covered by the connector audit |

## 2. FBX scale and axis

- Header of all audited files: FBX version 7400, UpAxis=1 (Y), FrontAxis=2 (-Z forward), CoordAxis=0 (X), UnitScaleFactor=100.0 (1 file unit = 1 m, cm scale 100).
- Export settings: `axis_forward=-Z`, `axis_up=Y`, `apply_scale_options=FBX_SCALE_UNITS`, scale 1.0. This is the standard Unity/Blender convention.
- Result: Unity ModelImporter with **Use File Scale ON** imports 1 unit = 1 metre. A 4 m wall panel is 4 m. Do not set an extra scale on the importer.
- `Generate Lightmap UVs` is OFF in the source; the Unity Editor script turns it ON for environment meshes.

## 3. Checks and results

| Check | Result | Detail |
| --- | --- | --- |
| FBX axis (Y-up, -Z front, X coord) on all files | PASS | 206/206; UnitScaleFactor counts={'100.0': 206} |
| 24 area FBX bounds match authoritative layout rect/floor/height (<=2m tol; 5m for open-sky/forest foliage) | PASS | - |
| 28 collision FBX present; collision bounds inside area bounds (collision covers walkable slabs/walls/props, not the full rect) | PASS | {'count': 28} |
| 50 asset kits have LOD0/LOD1/LOD2 with matching bounds (<=0.20m) and reduced tris | PASS | fail=[]; minor_0.05_0.20m=[['SMU_archive_box', 'LOD2', 0.12], ['SMU_cardboard_box', 'LOD2', 0.15], ['SMU_memory_archive', 'LOD2', 0.087]] |
| Unity prop FBX pivots have no library grid offset (centre within 0.6m of origin) and size matches manifest | PASS | props_source=unity_reexport; fail=[]; largest_xy_centres=[['SMU_security_camera', 0.0, 0.335, -0.07], ['SMU_junction_box', 0.0, 0.184, -0.85], ['SMU_hanging_cables', -0.068, 0.022, -1.29], ['SMU_warning_board', 0.0, 0.09... |
| no non-uniform / unapplied scale on imported objects | PASS | objects=0 |
| no degenerate (zero-area) faces | PASS | faces=0 |
| all visual objects have material slots | PASS | objects=0 |
| all visual objects have UV channel | FAIL | objects_without_uv=73; note=known: small solid-colour upgraded primitives have no UV; emit as solid colour / unlit-friendly in Unity |
| material names known to the Unity URP material map | PASS |  |

## 4. Pivot / origin findings

- **Area and connector meshes**: world-space coordinates, object origin (0,0,0); intended, do not re-centre. Imported into a scene at position (0,0,0).
- **Collision meshes**: world-space box geometry, origin (0,0,0), same as the area.
- **Modular props (source upgraded FBX)**: 49 of 50 kit FBX kept the `ModularAssets` library grid placement in the object translation (4 m steps, up to ~196 m). This is a real Unity problem (instances spawn off-pivot) and was **fixed without touching the originals**: `tools/unity_export_props_blender.py` re-exports the same meshes with object translation cleared for LOD0/LOD1/LOD2 (`exports/unity/fbx/props*`). Props with a grid offset removed: 49/50. Mesh data, UVs, materials and triangle counts are unchanged.
- Prop origin convention (kept): floor props origin at base centre (z=0); wall props origin at back plane (y=0, geometry to +y); ceiling props origin at hang point (z=0, geometry down).
- **Pre-existing source defect found:** in `CH3_Connectors_upgraded`, `C12_Rail_A` and `C12_Rail_B` sit at x -208.8..-194.7, z -120.6..-112.6, far from the C12 stair (x -245..-221, z -9..3.5). They are preserved as-is in the split `C12` FBX and in the chapter connector FBX. Fix later in the Blender source, not in Unity.

## 5. Mesh normals, UVs, materials

- Degenerate (zero-area) faces: 0.
- Visual objects with a missing material slot: 0.
- Visual objects without a UV channel: 73 (small solid-colour upgraded primitives; safe for their flat/emissive materials).
- No dedicated lightmap UV (UV2) exists; Unity generates it on import.
- Inward/flipped normals cannot be trusted from an automatic check; inspect one sample per area in Unity.
- Material names in the FBX match the URP material map: 53 materials (13 base `M_*` + 40 upgraded `U_*`). All names are known; 0 unknown materials.
- Texture references: the FBX files do not embed textures (path_mode AUTO, embed_textures off). Materials are remapped by name in Unity to URP/Lit materials that use `textures/*.png`.

## 6. LOD findings

- 50 kits have LOD0, LOD1 and LOD2. Tris always decrease (LOD0 > LOD1 > LOD2).
- LOD bounds match LOD0 within 0.20 m. Minor differences 0.05-0.20 m are listed in the audit JSON (LOD2 proxies: SMU_archive_box 0.12 m, SMU_cardboard_box 0.15 m, SMU_memory_archive 0.09 m). Acceptable for small props; check pop in Unity.
- The tri counts stored in `exports/upgraded/metrics/assets_manifest_upgraded.json` come from blend metrics; actual FBX triangle counts differ for 50/50 kits (FBX triangulates n-gons). The Unity asset manifest (`exports/unity/unity_asset_manifest.json`) and the re-export metrics keep the real FBX counts. Example actual counts (LOD0/LOD1/LOD2): SMU_access_panel 120/47/19, SMU_archive_box 48/18/6, SMU_broken_chair 60/24/7, SMU_cardboard_box 60/24/7, SMU_ceiling_fan 200/78/34 ...
- LOD switch heights in the prefab builder: LOD0 60%, LOD1 25%, LOD2 8%, culled 1%.

## 7. Collision

- 28 collision FBX present (24 areas + 4 chapter connector groups). Each area/connector has a dedicated `COL_*` mesh built from simple boxes (world space). Collision bounds stay inside the area layout bounds (checked); collision covers walkable slabs, walls and prop boxes, not the full room rectangle.
- Connector collision (`COL_CHn_upgrade.fbx`) is placed once in the chapter scene; area collision is placed in each area scene.
- Props: `BoxCollider` list exists for most kits (`unity_asset_manifest.json`), others get a MeshCollider on LOD0. Thin overlays/stains/signs have no collider.

## 8. Modular snapping, doors, portals

- Room/corridor connection data is unchanged: 24 areas, 24 corridors, 6 secret rooms, 53 portals; portal validation 53/53 (from `docs/UPGRADE_CHANGE_REPORT.md`).
- Split corridor + secret FBX bounds match their layout rectangles inside the connector geometry; each split room keeps world-space coordinates so corridor, secret, area FBX and collision snap together at the same origin.
- Area FBX bounds vs layout rect: all inside tolerance; the only overhang is forest foliage:
  
| Area | Name | Max overhang | Note |
| --- | --- | --- | --- |
| A01 | Forgotten Forest Road | 3.74 m | open_sky=True, style=forest |
- Door/portal centres are converted to Unity coordinates in `exports/unity/unity_world_manifest.json` (`portals[].unity_center`) for future triggers.

## 9. Split room metrics (corridors + secret rooms)

| ID | Type | Name | Objects | Tris | Unity FBX |
| --- | --- | --- | --- | --- | --- |
| C01 | corridor | Forest Gate Path | 35 | 640 | C01_Forest_Gate_Path_upgraded.fbx |
| C02 | corridor | Lot Service Passage | 37 | 598 | C02_Lot_Service_Passage_upgraded.fbx |
| C03 | corridor | Checkpoint Ramp Hall | 35 | 586 | C03_Checkpoint_Ramp_Hall_upgraded.fbx |
| C04 | corridor | Dock Access Tunnel | 39 | 958 | C04_Dock_Access_Tunnel_upgraded.fbx |
| C05 | corridor | Reception Back Hall | 37 | 694 | C05_Reception_Back_Hall_upgraded.fbx |
| C06 | corridor | Office Link Bridge | 36 | 670 | C06_Office_Link_Bridge_upgraded.fbx |
| C07 | corridor | Showroom Corridor | 35 | 838 | C07_Showroom_Corridor_upgraded.fbx |
| C08 | corridor | Assembly Service Corridor | 38 | 950 | C08_Assembly_Service_Corridor_upgraded.fbx |
| C09 | corridor | Packaging Ramp | 38 | 818 | C09_Packaging_Ramp_upgraded.fbx |
| C10 | corridor | Warehouse Transfer Hall | 38 | 754 | C10_Warehouse_Transfer_Hall_upgraded.fbx |
| C11 | corridor | Testing Wing Corridor | 36 | 826 | C11_Testing_Wing_Corridor_upgraded.fbx |
| C12 | corridor | Descent Stairwell | 69 | 912 | C12_Descent_Stairwell_upgraded.fbx |
| C13 | corridor | Power Station Corridor | 35 | 866 | C13_Power_Station_Corridor_upgraded.fbx |
| C14 | corridor | Pipe Junction | 38 | 1710 | C14_Pipe_Junction_upgraded.fbx |
| C15 | corridor | Treatment Access | 39 | 998 | C15_Treatment_Access_upgraded.fbx |
| C16 | corridor | Flooded Passage | 39 | 1518 | C16_Flooded_Passage_upgraded.fbx |
| C18 | corridor | Storage Exit Passage | 37 | 682 | C18_Storage_Exit_Passage_upgraded.fbx |
| C19 | corridor | Research Hallway | 35 | 798 | C19_Research_Hallway_upgraded.fbx |
| C20 | corridor | Chamber Access | 38 | 830 | C20_Chamber_Access_upgraded.fbx |
| C21 | corridor | Medical Corridor | 38 | 846 | C21_Medical_Corridor_upgraded.fbx |
| C22 | corridor | Archive Corridor | 38 | 874 | C22_Archive_Corridor_upgraded.fbx |
| C23 | corridor | Core Antechamber | 36 | 1142 | C23_Core_Antechamber_upgraded.fbx |
| ELEV | corridor | Cargo Elevator Shaft | 33 | 656 | ELEV_Cargo_Elevator_Shaft_upgraded.fbx |
| PELEV | corridor | Elevator Bottom Passage | 48 | 574 | PELEV_Elevator_Bottom_Passage_upgraded.fbx |
| S01 | secret | Office Storage Room | 46 | 1330 | S01_Office_Storage_Room_upgraded.fbx |
| S02 | secret | Warehouse Vault | 48 | 1504 | S02_Warehouse_Vault_upgraded.fbx |
| S03 | secret | Tunnel Shrine | 50 | 1716 | S03_Tunnel_Shrine_upgraded.fbx |
| S04 | secret | Research File Room | 50 | 2092 | S04_Research_File_Room_upgraded.fbx |
| S05 | secret | Archive Vault | 51 | 1944 | S05_Archive_Vault_upgraded.fbx |
| S06 | secret | Core Alcove | 48 | 1604 | S06_Core_Alcove_upgraded.fbx |

## 10. Not verified without Unity Editor

- Actual import warnings/errors, material rendering, collision feel, LOD popping, lighting bake, Android build.
- Unity activation is the current blocker (official activation steps in `docs/13_UNITY_EDITOR_TEST_REPORT.md`).
