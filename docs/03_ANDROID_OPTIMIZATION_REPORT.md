# THE FORGOTTEN - Android Optimization Report

Target device class: low and mid-range Android first (4 GB RAM, mid-tier mobile GPU). Target engine: Unreal Engine 5.9, mobile renderer. **No Lumen, no Nanite, no virtual shadow maps.**

All numbers below are **design targets** and **measured geometry counts from the generated Blender source**. They are **not measured frame times on a phone** - no Android device test was run.

## 1. Budgets (target) vs generated content (measured)

| Item | Android target | Generated in this project |
| --- | --- | --- |
| Triangles per area | <= 60,000 | max 12,472 (all 24 areas), total 127,256 incl. connectors |
| Draw calls per area | <= 120 | <= 8 material batches per area when merged; ~70-110 instanced objects before merge |
| Texture tiles | 512 x 512, 1 trim sheet 1024 x 512 | 13 tileable materials x (albedo + normal) + 1 trim sheet |
| Texture memory (runtime) | <= 40 MB | ~27 PNG files, 7.65 MB on disk (compressed); ~36 MB GPU if all loaded uncompressed RGB8+mips, ~9-10 MB with ASTC/ETC2 4 bpp |
| Materials per area | <= 8 | max 4 |
| Lights per area | <= 8 | 4-8 point lights per area (max 8); one moon directional light in A01 and A02, no shadows |
| Collision | simple boxes / convex only | box colliders only, see table |
| LOD | 2 LODs for reusable props | LOD0 only in greybox (LOD plan in section 4) |
| Streaming unit | 1 chapter + neighbour areas | 4 chapters, 24 area sublevels, 4 connector groups |
| Environment asset footprint | <= 60 MB packaged | FBX visual 8777.2 KB + modular asset FBX 2394.2 KB + textures 7.65 MB |

## 2. Area-wise geometry and collision table

| ID | Area | Tris | Collision tris | Collider boxes | Objects | Materials | Lights | Visual FBX | Collision FBX |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | Forgotten Forest Road | 9864 | 972 | 81 | 91 | 4 | 5 | 214.5 KB | 18.8 KB |
| A02 | Abandoned Parking Lot | 12472 | 996 | 83 | 91 | 2 | 5 | 207.8 KB | 18.6 KB |
| A03 | Security Checkpoint | 1080 | 240 | 20 | 38 | 3 | 4 | 173.2 KB | 13.1 KB |
| A04 | Loading Dock | 3752 | 660 | 55 | 91 | 2 | 8 | 279.7 KB | 16.2 KB |
| A05 | Main Reception | 1816 | 456 | 38 | 58 | 3 | 6 | 203.8 KB | 14.8 KB |
| A06 | Office Wing | 2832 | 600 | 50 | 75 | 3 | 8 | 236.9 KB | 15.9 KB |
| A07 | Toy Showroom | 3792 | 588 | 49 | 75 | 3 | 8 | 233.3 KB | 15.7 KB |
| A08 | Assembly Hall | 3384 | 648 | 54 | 96 | 2 | 8 | 296.6 KB | 16.2 KB |
| A09 | Packaging Hall | 4748 | 852 | 71 | 107 | 2 | 8 | 300.7 KB | 17.6 KB |
| A10 | Main Warehouse | 9028 | 1260 | 105 | 151 | 2 | 8 | 379.0 KB | 20.5 KB |
| A11 | Toy Testing Arena | 3152 | 576 | 48 | 72 | 3 | 6 | 231.2 KB | 15.6 KB |
| A12 | Maintenance Workshop | 5180 | 660 | 55 | 87 | 2 | 8 | 272.3 KB | 16.2 KB |
| A13 | Power Station | 4080 | 636 | 53 | 92 | 2 | 8 | 291.1 KB | 16.0 KB |
| A14 | Pipe Network | 6172 | 828 | 69 | 101 | 2 | 8 | 282.9 KB | 17.4 KB |
| A15 | Water Treatment Facility | 6152 | 840 | 70 | 107 | 3 | 8 | 308.6 KB | 17.5 KB |
| A16 | Flooded Tunnels | 4048 | 696 | 58 | 94 | 4 | 8 | 284.9 KB | 16.3 KB |
| A17 | Cargo Elevator | 956 | 240 | 20 | 39 | 2 | 6 | 174.8 KB | 13.0 KB |
| A18 | Underground Storage | 6268 | 960 | 80 | 115 | 2 | 8 | 305.2 KB | 18.3 KB |
| A19 | Research Wing | 2904 | 516 | 43 | 84 | 3 | 8 | 284.4 KB | 15.1 KB |
| A20 | Experiment Chambers | 3916 | 600 | 50 | 88 | 3 | 8 | 284.6 KB | 15.7 KB |
| A21 | Medical Section | 3292 | 600 | 50 | 78 | 3 | 8 | 246.5 KB | 15.8 KB |
| A22 | Memory Archive | 9732 | 780 | 65 | 102 | 3 | 8 | 298.6 KB | 17.1 KB |
| A23 | Security Control Center | 2208 | 432 | 36 | 66 | 3 | 8 | 234.6 KB | 14.5 KB |
| A24 | The Core | 5524 | 624 | 52 | 95 | 2 | 8 | 309.6 KB | 16.0 KB |

## 3. Connector geometry

| Chapter | Connectors | Tris | Collision tris | Collider boxes | Objects | Visual FBX |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | C01, C02, C03, C04, C05, C06, S01 | 2488 | 852 | 71 | 122 | 451.9 KB |
| 2 | C07, C08, C09, C10, C11, S02 | 2160 | 756 | 63 | 106 | 401.1 KB |
| 3 | C12, C13, C14, C15, C16, ELEV, PELEV, C18, S03 | 3148 | 1308 | 109 | 177 | 637.3 KB |
| 4 | C19, C20, C21, C22, C23, S04, S05, S06 | 3108 | 1068 | 89 | 139 | 487.5 KB |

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

| Modular asset | Tris | FBX size |
| --- | --- | --- |
| SM_archive_shelf | 324 | 59.4 KB |
| SM_barrel | 112 | 56.8 KB |
| SM_bed | 96 | 56.8 KB |
| SM_cabinet | 36 | 55.9 KB |
| SM_cable_tray | 72 | 56.4 KB |
| SM_car | 172 | 58.2 KB |
| SM_catwalk | 60 | 56.3 KB |
| SM_chair | 48 | 56.0 KB |
| SM_console | 60 | 56.4 KB |
| SM_conveyor | 72 | 56.4 KB |
| SM_core_reactor | 468 | 62.0 KB |
| SM_crate | 36 | 55.9 KB |
| SM_cubicle | 84 | 56.5 KB |
| SM_desk | 48 | 56.1 KB |
| SM_elevator_car | 84 | 56.5 KB |
| SM_fence | 180 | 57.9 KB |
| SM_generator | 76 | 56.7 KB |
| SM_gurney | 112 | 57.2 KB |
| SM_lab_table | 96 | 56.8 KB |
| SM_lamp_post | 44 | 56.1 KB |
| SM_locker | 108 | 56.9 KB |
| SM_machine | 76 | 56.6 KB |
| SM_monitor_wall | 84 | 56.5 KB |
| SM_pillar | 36 | 55.8 KB |
| SM_pipe_run | 148 | 57.8 KB |
| SM_pump | 80 | 56.8 KB |
| SM_rack | 240 | 58.7 KB |
| SM_railing | 60 | 56.3 KB |
| SM_security_desk | 96 | 56.8 KB |
| SM_server_rack | 84 | 56.6 KB |
| SM_shelf | 156 | 57.6 KB |
| SM_showroom_shelf | 192 | 58.3 KB |
| SM_sign | 48 | 56.1 KB |
| SM_sink | 52 | 56.2 KB |
| SM_tank | 260 | 59.0 KB |
| SM_test_pod | 184 | 58.2 KB |
| SM_toy_animal | 72 | 56.4 KB |
| SM_toy_block | 36 | 55.9 KB |
| SM_transformer | 120 | 57.2 KB |
| SM_tree | 108 | 57.0 KB |
| SM_valve | 96 | 56.9 KB |
| SM_workbench | 84 | 56.5 KB |

Total modular assets: 42, 2394.2 KB of FBX, 4,700 triangles across all unique modules.

## 9. Size estimate for the Android package

- FBX (areas + collision + connectors): 8777.2 KB
- Modular assets FBX: 2394.2 KB
- Textures (PNG, compressed on disk): 7.65 MB; in an Android package with ETC2/ASTC compression the same set is about 3-5 MB.
- JSON, scripts and docs: < 1 MB.
- **Expected additional download size for the environment: about 10-20 MB** before engine code and base APK. This is an estimate, not a packaged build measurement (no UE build was produced here).
