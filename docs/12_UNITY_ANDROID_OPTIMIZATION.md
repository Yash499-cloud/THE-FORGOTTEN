# THE FORGOTTEN - Unity Android ARM64 (URP) Optimization Plan

Generated: 2026-12-22. **No Android build and no device test were run. No FPS is claimed.** All numbers are geometry counts and target budgets; measure on a real ARM64 device before release.

## 1. Target and geometry budget

- Target: low/mid-range Android first (4 GB RAM class), URP, ARM64, IL2CPP, ASTC.
- Geometry already in the project (measured counts): total area tris max 13,066 (A22), modular kit 8,628 tris at LOD0 (-50% LOD1, -75% LOD2 by kit metrics); collisions are simple boxes only.
- No Nanite/Lumen equivalent is used; URP Forward+ is the render path (`Forward+ (falls back to Forward if unsupported)`).

## 2. URP renderer settings

| Setting | Value |
| --- | --- |
| Rendering path | Forward+ (falls back to Forward if unsupported) |
| MSAA | 2x |
| Render scale | 1.0 |
| HDR | off |
| Main light shadow map | 1024 |
| Additional lights shadow map | 1024 |
| Max additional lights per object | 4 |
| Shadow distance | 30 m |
| Shadow cascades | 1 |
| Soft shadows | Quality: low/medium soft shadows on 2 key lights per area; most lights shadow off |
| Post processing | Bloom low, Vignette, Film grain; no motion blur, no depth of field, no SSR |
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
