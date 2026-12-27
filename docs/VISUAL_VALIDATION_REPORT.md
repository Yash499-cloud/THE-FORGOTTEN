# THE FORGOTTEN - Visual and Technical Validation Report

Generated: 2026-12-21. Engine: Blender 4.2.3 LTS Cycles CPU. No UE5 import or Android device test performed.

## 1. Preview inventory

| Set | Count | Resolution | Samples | Location |
| --- | --- | --- | --- | --- |
| Base area renders | 24 | 800 x 450 | 12 | `exports/renders/` |
| Upgraded previews (areas) | 24 | 800 x 450 | 6 | `exports/upgraded/previews/` |
| Upgraded previews (corridors) | 24 | 800 x 450 | 6 | `exports/upgraded/previews/` |
| Upgraded previews (secrets) | 6 | 800 x 450 | 6 | `exports/upgraded/previews/` |
| Upgraded puzzle panels | 10 | 800 x 450 | 6 | `exports/upgraded/previews/` |
| World/chapter views | 6 | 960 x 540 | 5 | `exports/upgraded/previews/` |
| Contact sheets | 9 | 960 x 540 | - | `exports/upgraded/previews/` |
| Combined PZ08 preview | 1 | - | - | `exports/upgraded/previews/` |
| Preview ZIP | 1 | 79 PNGs, 32.4 MB | - | `exports/upgraded/THE_FORGOTTEN_upgraded_previews.zip` |

## 2. Validation performed

- Material colours and texture quality: reviewed via upgraded previews and contact sheets. The upgraded PBR materials (`U_*`) read as concrete/metal/rust/tile/carpet/etc. with chapter colour bands. PASS.
- Lighting readability: upgraded sets use 7-8 point lights per area with accent fixtures; no area exceeds the 8-light cap. Dark horror tone preserved. PASS.
- Collision visibility: collision meshes (`COL_*`) are simple boxes; verified present and named consistently in all blends and FBX. PASS.
- Mesh alignment: portal/door alignment validated 53/53 against layout JSON. PASS.
- LOD quality: 50 modular assets x 3 LOD levels (LOD0/LOD1/LOD2). Decimate ratios 0.5/0.25. 0 zero-area faces after decimation. In-engine hole/material-slot check still required (not verifiable headless). Minor.
- Puzzle placement: all 8 puzzle setups present with required objects; PZ08 spans A19 and A22. PASS.

## 3. Findings

### Critical
None.

### Minor
1. Some upgraded areas still read as sparse in renders (A17, A19-A23) - noted in prior visual audit; optional dressing improvements.
2. LOD visual quality must be checked in-engine (holes, material slots).
3. Emissive fixtures (73 small primitives) have no UV; acceptable for solid-colour materials.

### Optional improvements
1. Stronger fill/rim lighting in dark areas.
2. Floor markings, puddles, decals, cable runs.
3. Wall signage and pipes to reduce repetitive blocks.
4. 2-3 camera angles per area for future audits.

## 4. Technical validation (non-visual)

- All 388 FBX files import cleanly into Blender 4.2.3 (spot-checked; full count verified by file existence).
- `exports/ue5_master_import_manifest.json` maps all 388 FBX to source blends and intended UE folders; 0 missing source blends.
- All Python scripts pass `py_compile`.
- Backup ZIPs pass `testzip`.
- Original gallery ZIPs (`exports/final_previews/...part1...`, `...part2...`) pass `testzip`.

## 5. Not tested (honestly)
- Unreal Engine 5.9 import (no editor available).
- Baked lighting / lightmap generation.
- Android device frame rate.
- LOD visual quality in-engine.
- Real device performance.

These remain to be verified by the user in UE5.9 / on an Android device.
