# THE FORGOTTEN - Unreal Engine 5.9 Import Manifest

## Status (read first)

Unreal Editor is **not available in this environment**. The package was generated and checked in Blender 4.2.3 LTS (headless), validated with Python, and rendered with Cycles for previews. **Nothing in this package was imported or tested inside Unreal Engine 5.9.** The steps below are the intended import procedure and must be verified in the editor.

## 1. Package contents

| Folder | Files | Purpose |
| --- | --- | --- |
| `fbx/areas/` | 24 FBX | Merged visual geometry per area, one mesh object per module/prop, named `Axx_*` |
| `fbx/connectors/` | 4 FBX | Corridors, stairwell, elevator shaft and secret rooms per chapter (`CH1..CH4_Connectors.fbx`) |
| `fbx/collision/` | 28 FBX | Simple box collision meshes (`COL_Axx.fbx`, `COL_CHn_Connectors.fbx`) |
| `assets_fbx/` | 42 FBX | Modular reusable environment assets (`SM_*.fbx`), origin at base centre |
| `assets_fbx_lod/` | 84 FBX | LOD1 and LOD2 variants of the modular assets (42 each) |
| `placement/level_streaming.json` | 1 JSON | Area bounds, portals and chapter streaming groups |
| `blend/` | .blend | Blender source: `ModularAssets.blend`, per-area and connector `.blend` files |
| `renders/` | 24 PNG | Preview renders of all 24 areas (Cycles, 800 x 450) |
| `placement/world_placement.json` | 1 JSON | Global coordinates (cm), props, lights, doors and portals for HISM / Blueprint placement |
| `../layout/world_layout.json` | 1 JSON | Layout source (metres + UE cm) incl. validation |
| `../textures/` | 27 PNG | Mobile textures: `T_<material>_D.png`, `T_<material>_N.png` (512) and `T_TrimSheet_D.png` (1024 x 512) |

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
