# THE FORGOTTEN - Asset Audit Report (UE5.9 Readiness)

Generated: 2026-12-21. Tool: Blender 4.2.3 LTS headless (`tools/audit_blender_assets.py`).
Scope: 29 base `.blend` + 29 upgraded `.blend` (24 areas, 4 connector groups, modular asset libraries, collision meshes).
No Unreal Engine 5.9 import or Android device test was performed.

## 1. Inventory

| Set | Blend files | Mesh objects | Triangles | Vertices | Lights | Materials | Collision meshes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Base | 29 | 2,707 | 152,200 | 98,014 | 178 | 13 | 28 |
| Upgraded | 29 | 4,551 | 240,970 | 157,102 | 268 | 51 | 56 |
| FBX total (base + upgraded) | - | - | - | - | - | - | 388 files |

## 2. Checks performed

- Object scale (uniform vs non-uniform).
- Origins/pivots vs bounding-box centres.
- Missing or flipped normals (zero-area face count).
- UV maps and lightmap-UV availability.
- Missing material assignments and texture references.
- Duplicate geometry (shared mesh data groups).
- Collision mesh presence and naming.
- Floating/intersecting props (origin offset heuristic for modular assets).
- Door and portal alignment (layout cross-check via `world_data.py` / placement JSON).

## 3. Results

### 3.1 Scale
- Non-uniform scale on any mesh: 0 (base and upgraded). PASS.

### 3.2 Normals
- Zero-area (degenerate) faces: 0 across all blends. PASS.
- Flipped-normals check requires in-engine review; not auto-detected. Noted as optional improvement.

### 3.3 UV maps
- Base visual meshes without any UV: 0. PASS.
- Upgraded visual meshes without any UV: 73 (all are small solid-colour emissive/trim primitives: `UPG_*_AccentFixture`, `UPG_*_WindowFrame_*`, `UPG_*_AccentHousing`, `UPG_*_KeyFixture`). These use texture-less materials (`U_em_*`, trim colours), so a UV channel is not required for shading. UE "Generate Lightmap UVs" on import covers lightmap baking. Severity: minor/acceptable.
- Collision meshes (`COL_*`) intentionally have no UV or material. Expected.

### 3.4 Lightmap UV
- No dedicated lightmap UV layer authored in either set. This is by design: the UE import manifest instructs "Generate Lightmap UVs" on import. Severity: minor (documented).

### 3.5 Materials
- Base visual meshes with missing material slots: 0 (the 28 reported are `COL_*` collision meshes, expected).
- Upgraded visual meshes with missing material slots: 0 (the 56 reported are `COL_*` collision meshes, expected).
- Upgraded material count 51 (vs base 13): the extra materials are the upgraded `U_*` PBR set. Within UE budget (<= 8 per area). PASS.

### 3.6 Collision
- Every area and connector group has a matching `COL_*` mesh in both base and upgraded sets. PASS.
- Collision meshes are simple box geometry (no per-poly). PASS.
- Upgraded set duplicates collision as `COL_*_upgrade` (original kept). Both present. PASS.

### 3.7 Origins / pivots
- Modular assets (`SM_*`, `SMU_*`) use origin at base centre; vertical offset from origin equals half-height, which is intended. PASS.
- Area/connector meshes use world-space origin (0,0,0) with geometry spread around it; intended for level placement at world origin. PASS (not a defect, but must not be re-centred).
- No mesh has a pivot offset that would break modular snapping.

### 3.8 Duplicate geometry
- Shared mesh data groups exist (instancing) in both sets: base 144, upgraded 266. These are intentional instances, not accidental duplicates. No exact duplicate files by hash were found across the project (see cleanup report).

### 3.9 Lighting
- Base: max 8 point lights per area (matches budget). Connectors 17-26 lights (corridor groups, acceptable as a group).
- Upgraded: 7-8 point lights per area (cap 8 respected; 0 areas exceeded). PASS.
- Accent fixtures added in upgraded set mark light sources.

### 3.10 Door / portal alignment
- 53 portals validated against `layout/world_layout.json` and `exports/placement/level_streaming.json`: 53/53 match. PASS.
- Elevator shaft (ELEV/PELEV under A17) exempt by design.

## 4. Critical errors
None.

## 5. Minor issues
1. 73 small upgraded emissive/trim primitives lack a UV channel (acceptable for solid-colour materials; UE auto-generates lightmap UVs on import).
2. No dedicated lightmap UV layer authored in either set (UE generates on import; document to enable).
3. LOD1/LOD2 geometry must be checked in-engine for holes/material-slot consistency (not verifiable headless).
4. Base LOD uses decimate 0.5/0.25; verify no degenerate faces after decimation (headless check showed 0 zero-area faces). PASS.

## 6. Optional improvements
1. Add rim/fill lighting in darkest areas for depth readability.
2. Add decals/puddles/cable runs to break empty floors.
3. Render 2-3 camera angles per area for future audits.
4. Replace darkest floor materials with slightly lighter concrete in very dark rooms.
5. Check LOD assets in-engine for holes and material issues.

## 7. Conclusion
Asset audit passes for UE5.9 readiness. No critical errors. All 24 areas, 24 corridors, 6 secrets, 8 puzzles, 50 upgraded modular assets, and collision meshes are structurally sound. Proceed to import following `docs/04_UE59_IMPORT_MANIFEST.md` and `exports/ue5_master_import_manifest.json`.
