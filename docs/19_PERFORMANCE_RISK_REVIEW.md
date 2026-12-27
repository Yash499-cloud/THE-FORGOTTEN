# THE FORGOTTEN - Android Performance Risk Review

Generated: 2026-12-23. Data: `exports/unity/unity_performance_risk_review.json`.
All numbers are static counts from the project FBX and manifests. **No APK build, no Frame Debugger,
no profiler run and no on-device FPS or memory measurement was done.** Nothing here is a measured FPS.

## 1. Totals

| Metric | Value |
| --- | --- |
| Area triangles (24 area FBX, visual) | 178,242 (max A22 13,066; A02 13,586) |
| Corridor triangles (24 corridor FBX) | 20,738 (max C14 1,710) |
| Prop kit (50 prefabs) | LOD0 8,628 tris, LOD1 4,314 (-50.0%), LOD2 2,132 (-75.3%) |
| Objects in area FBX | 3,225 |
| Material definitions / used in FBX | 53 / 51 |
| Transparent materials | M_glass, M_water, U_glass, U_stain, U_water |
| Lights (54 rooms) | 268; shadow-flagged 214; after shadow cap 78 |
| Colliders | 1,355 area boxes + 332 corridor boxes + 33 prop box colliders + 17 prop MeshColliders (static) |
| Textures | 30 files, 7.84 MB on disk |
| Texture memory at import settings | 5.11 MB ASTC 6x6 with mipmaps (45.33 MB if RGBA32) |
| Heaviest texture | T_UI_Atlas 1024x1024 -> 609 KB, T_TrimSheet_D 1024x512 -> 306 KB |

## 2. Highest-risk areas (static score)

Score = tris/1000 + objects x 0.15 + material batches x 0.5 + shadow lights x 1.5 + placed props x 0.1.
Material batches = distinct materials in the area FBX, an upper-bound draw-call proxy (one submesh per material
per merged mesh, before static batching of repeated props).

| Rank | Area | Score | Level | Tris | Objects | Material batches | Shadow lights now -> capped |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A10 Main Warehouse | 77.8 | high | 11980 | 208 | 40 | 8 -> 2 |
| 2 | A22 Memory Archive | 73.8 | high | 13066 | 165 | 43 | 8 -> 2 |
| 3 | A24 The Core | 67.3 | high | 8988 | 147 | 44 | 8 -> 2 |
| 4 | A18 Underground Storage | 66.8 | high | 8908 | 167 | 37 | 8 -> 2 |
| 5 | A20 Experiment Chambers | 65.1 | high | 6948 | 144 | 45 | 8 -> 2 |
| 6 | A15 Water Treatment | 64.9 | medium | 9048 | 152 | 39 | 8 -> 2 |
| 7 | A13 Power Station | 64.2 | medium | 7296 | 142 | 43 | 8 -> 2 |
| 8 | A09 Packaging Hall | 64.0 | medium | 7242 | 155 | 39 | 8 -> 2 |
| 9 | A19 Research Wing | 64.0 | medium | 6686 | 144 | 43 | 8 -> 2 |
| 10 | A21 Medical Section | 62.8 | medium | 6080 | 138 | 43 | 8 -> 2 |

Profile order on device: **A10, A22, A24, A18, A20**. The remaining areas are low risk by this score.

## 3. Risks and mitigations

1. **Realtime shadow cost (highest).** 214 of 268 lights are shadow-flagged. With soft point shadows each
   light renders 6 shadow faces: up to 48 faces in one area scene before culling. That is the main GPU risk on
   mid-range phones. Mitigation implemented: `AddLights` keeps shadows only on the 2 brightest shadow-flagged
   lights per area and 1 per corridor/secret room (78 lights with shadows in total), and shadows are soft only
   on those. The other lights still bake into lightmaps (lightmapBakeType Mixed).
2. **Draw calls in material-heavy areas.** A22 (43 batches, 165 objects), A10 (208 objects), A20/A24 (44-45 batches).
   Mitigation: static batching and ContributeGI are set on architecture; SRP Batcher on; bake occlusion culling;
   use GPU instancing or BatchRendererGroup for repeated kit props if the Frame Debugger shows too many calls.
   No draw-call target is claimed as met until measured.
3. **Transparent overdraw.** Water, glass and the stain atlas are transparent (5 materials). Keep water and glass
   surfaces small, avoid overlapping stain quads, prefer alpha testing for stains if needed.
4. **Loaded-set memory after baking.** Shared textures are small (5.11 MB ASTC). The real memory driver will be
   baked lightmaps (budget 128-192 MB per chapter) and additive scene working set. Use chapter streaming and the
   Addressables groups described in `docs/10_UNITY_WORLD_SCENES.md`.
5. **Collider count.** 1,720 static primitives plus 17 prop MeshColliders. All are static with no rigidbodies.
   Keep thin overlay geometry (stains, signs, bands, floor zones) out of collision; the collision FBX are separate.
6. **LOD setup.** All 50 kit props have LOD1 and LOD2 (50% and 75% triangle reduction); transition heights are
   LOD0 0.60, LOD1 0.25, LOD2 0.08, culled 0.01. Cull distances per prop size are not set yet (suggested OPT08).
7. **Corridor cost.** Low: 574-1710 tris each, 19-31 material batches, 3 lights. C14 and C16 are the heaviest.

## 4. Optimization actions

| ID | Change | Expected effect | Status |
| --- | --- | --- | --- |
| OPT01 | Shadow cap 2 per area, 1 per corridor/secret (brightest lights keep shadows) | Shadow lights 214 -> 78; shadow faces per area up to 48 -> 12 | Implemented in Editor script; compiled, not yet run in Editor |
| OPT02 | Per-area ambient colour + fog from world manifest | Better depth reading without geometry; no extra draw calls | Implemented in Editor script |
| OPT03 | IL2CPP Release, engine code stripping, managed stripping Medium, Vulkan + GLES3 | Lower CPU overhead, smaller native libs | Implemented in Editor script |
| OPT04 | URP render scale 0.85 on mid tier | About 28% fewer shaded pixels | Suggested after first device measurement |
| OPT05 | Bake occlusion culling and lighting per chapter | Hidden rooms and shelves culled; baked lights replace realtime | Suggested in Editor |
| OPT06 | GPU instancing / BatchRendererGroup for repeated kit props | Draw calls independent of instance count | Suggested in Editor |
| OPT07 | Fixed 1024 additional-light shadow atlas, 30 m shadow distance, 1 cascade | Bounded shadow memory | Already in URP asset setup |
| OPT08 | Per-prefab LOD cull distances (small 35 m, large 45-70 m) | Props past range cost no draw calls | Suggested in prefab builder |

No visual quality was lowered in this stage: materials, textures, meshes and LODs are unchanged.

## 5. Status

- Measured (static): all counts above come from the final FBX audit and manifests; script reproduced by
  `tools/unity_preeditor_review.py` (exit 0).
- Implemented: OPT01, OPT02, OPT03, OPT07 in the Editor script (compiled against Unity 6000.3.10f1 assemblies).
- Pending: Editor import, Frame Debugger, Profiler, on-device FPS/memory/thermal measurement (license blocked).
