# THE FORGOTTEN - Android / UE 5.9 Performance Validation Notes

Target: Unreal Engine 5.9, Android ARM64, mobile renderer budgets. This document separates **measured/validated facts from this workspace** from **items that still require Unreal Editor and an Android device**.

## 1. What was validated here

- Source layout intact: 24 areas, 24 corridors, 6 secret rooms, 53 portals; `layout/world_layout.json` unchanged.
- Upgraded file set complete: 24 area blends + 4 connector blends, 28 visual FBX, 28 collision FBX, 50 asset FBX + 100 LOD FBX, 3 atlas textures, 24 area previews, 24 corridor previews, 6 secret previews, 10 puzzle previews, 6 world/chapter sheets, 9 contact sheets.
- Automated validation checks: 31/31 passed (see `docs/UPGRADE_CHANGE_REPORT.md` Section 4).
- Point light budget: every area has at most 8 point lights after upgrade; areas over 8: none.
- Modular kit: 50 assets, 8,628 tris at LOD0, 4,314 at LOD1 (-50.0%), 2,132 at LOD2 (-75.3%).
- New colliders are simple boxes: 244 boxes total; collision meshes are hidden from render and separated from visual FBX.

## 2. Per-area triangle and light budget

| Area | Name | Ch | New objects | Upgrade tris | Base tris | Total tris | New colliders | Point lights | New U_* materials |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | Forgotten Forest Road | 1 | 15 | 1,004 | 9,864 | 10,868 | 5 | 6 | 16 |
| A02 | Abandoned Parking Lot | 1 | 18 | 1,114 | 12,472 | 13,586 | 7 | 6 | 20 |
| A03 | Security Checkpoint | 1 | 38 | 1,296 | 1,080 | 2,376 | 5 | 5 | 24 |
| A04 | Loading Dock | 1 | 46 | 2,162 | 3,752 | 5,914 | 7 | 8 | 26 |
| A05 | Main Reception | 1 | 44 | 2,118 | 1,816 | 3,934 | 10 | 7 | 27 |
| A06 | Office Wing | 1 | 58 | 2,626 | 2,832 | 5,458 | 11 | 8 | 25 |
| A07 | Toy Showroom | 2 | 49 | 3,012 | 3,792 | 6,804 | 8 | 8 | 22 |
| A08 | Assembly Hall | 2 | 47 | 2,498 | 3,384 | 5,882 | 10 | 8 | 26 |
| A09 | Packaging Hall | 2 | 48 | 2,494 | 4,748 | 7,242 | 13 | 8 | 25 |
| A10 | Main Warehouse | 2 | 57 | 2,952 | 9,028 | 11,980 | 10 | 8 | 26 |
| A11 | Toy Testing Arena | 2 | 46 | 2,506 | 3,152 | 5,658 | 7 | 7 | 23 |
| A12 | Maintenance Workshop | 2 | 43 | 3,608 | 5,180 | 8,788 | 8 | 8 | 27 |
| A13 | Power Station | 3 | 50 | 3,216 | 4,080 | 7,296 | 7 | 8 | 28 |
| A14 | Pipe Network | 3 | 43 | 2,646 | 6,172 | 8,818 | 4 | 8 | 23 |
| A15 | Water Treatment Facility | 3 | 45 | 2,896 | 6,152 | 9,048 | 5 | 8 | 24 |
| A16 | Flooded Tunnels | 3 | 47 | 2,516 | 4,048 | 6,564 | 4 | 8 | 23 |
| A17 | Cargo Elevator | 3 | 39 | 1,470 | 956 | 2,426 | 3 | 7 | 21 |
| A18 | Underground Storage | 3 | 52 | 2,640 | 6,268 | 8,908 | 10 | 8 | 23 |
| A19 | Research Wing | 4 | 60 | 3,782 | 2,904 | 6,686 | 11 | 8 | 29 |
| A20 | Experiment Chambers | 4 | 56 | 3,032 | 3,916 | 6,948 | 12 | 8 | 30 |
| A21 | Medical Section | 4 | 60 | 2,788 | 3,292 | 6,080 | 8 | 8 | 29 |
| A22 | Memory Archive | 4 | 63 | 3,334 | 9,732 | 13,066 | 10 | 8 | 29 |
| A23 | Security Control Center | 4 | 56 | 2,716 | 2,208 | 4,924 | 9 | 8 | 28 |
| A24 | The Core | 4 | 52 | 3,464 | 5,524 | 8,988 | 9 | 8 | 29 |

## 3. Connector and secret budgets

| Chapter file | Rooms | New objects | Upgrade tris | Total tris | New colliders |
| --- | --- | --- | --- | --- | --- |
| CH1_Connectors_upgraded | 7 | 143 | 2,988 | 5,476 | 13 |
| CH2_Connectors_upgraded | 6 | 127 | 3,530 | 5,690 | 12 |
| CH3_Connectors_upgraded | 9 | 211 | 6,484 | 9,632 | 9 |
| CH4_Connectors_upgraded | 8 | 195 | 7,022 | 10,130 | 17 |

## 4. Budget notes for UE / Android

- **Shared materials:** new props use a small set of shared `U_*` PBR materials; atlases hold signs, stains and colour trims. In UE create shared Material Instances and one master material per surface family (opaque PBR, emissive, masked/decal, glass) to keep draw calls low.
- **Instancing:** repeated props (boxes, pallets, filing cabinets, junction boxes, emergency lights, papers, puddles, symbol boxes) share meshes and should be instanced in UE (ISMs/HISMs); static kit pieces can use standard static mesh actors.
- **LODs:** LOD1/LOD2 exist for all 50 kit assets. Source meshes are already low-poly (kit total 8,628 tris). Original base environment meshes are unchanged and should keep existing LOD settings.
- **Lighting:** point lights are capped at 8 per area and 3 per corridor, and all lighting is static-compatible. Bake lighting in UE for mobile; if baking is not possible, mark only emissive/accent meshes unlit and keep all other lights static/movable-low.
- **No Nanite / no Lumen dependency:** all new assets are simple static meshes; no Nanite meshes, no Lumen-only materials and no virtual shadow map requirements were authored. Disable Nanite and Lumen in the Android target.
- **Collision:** simple per-prop box colliders are exported separately; set them to simple collision (box) and keep complex-as-simple off for movable props. Overlay quads (floor finish, strains, signs, bands) must be set to no-collision and are intended as thin geometry or decals.
- **Texture budget:** generated atlases are 1024x1024 (`T_UI_Atlas`), 512x512 (`T_Stain_Atlas`, `T_ColorTrim_D`). Existing `T_*` textures remain as generated in the original project. Use 1K/512 streaming settings for Android.
- **Transparency:** stain quads use alpha; prefer masked/translucent decals rather than translucent materials on large surfaces to avoid overdraw.
- **Preview-only content:** preview cameras, preview sun/moon lights, world background settings and contact sheet renders are not part of the game export.

## 5. Not validated (must be checked in UE / on device)

- Unreal Engine 5.9 import of FBX assets and upgraded area/connector scenes; material recreation (`U_*` materials must be authored or migrated in UE); static mesh LOD and collision import settings.
- UE baked lighting build and lightmap UV checks; no UE lightmaps were generated here.
- Android ARM64 packaging, shader compilation, memory usage and measured FPS; no Android build or device was available.
- Runtime navigation, collision feel, prop scale in first/third-person camera; previews are static art renders only.
- Performance numbers above are **counts/budgets**, not measured throughput. Claim nothing about FPS until measured on target hardware.

