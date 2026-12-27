# THE FORGOTTEN - Visual Quality Audit

This audit reviews the updated 24-area renders, before/after state, LOD files and streaming data. No geometry was generated for this audit. No Unreal Engine 5.9 or Android device test was performed.

## 1. Contact sheets

- `docs/contact_sheet_before.png` - 24 original renders, 6 x 4 grid
- `docs/contact_sheet_after.png` - 24 updated renders, 6 x 4 grid

Each thumbnail is 400 x 225 px from the 800 x 450 source render.

## 2. Render review method

Each of the 24 after renders was inspected through automated image descriptions. The descriptions report visible geometry, lighting and composition. The observations below come from those descriptions and from the generation data in `exports/metrics/`.

## 3. General visual state

- All scenes are dark horror interiors. Floors are black or near-black. Ceilings are black with visible beams and light fixtures.
- Lighting is dim and warm in most areas. Industrial areas use cooler light colours.
- The detail pass is visible as extra trim, ducts, vents, cable trays and grating in many areas.
- Props read as simple grey/white blocks. The low-poly style is consistent across areas.
- Camera is placed 2.2 m inside the entry door and aimed toward the area centre, so most renders show depth and a vanishing point.

## 4. Areas that still look empty or repetitive

The following areas still read as sparse or repetitive from the renders:

- A17 Cargo Elevator: large dark shaft space with few objects.
- A19 Research Wing: scattered white/grey blocks in a large dark room.
- A20 Experiment Chambers: repeated vertical block shapes.
- A21 Medical Section: bed/cabinet blocks with large empty floor.
- A22 Memory Archive: repeated shelf blocks with empty aisles.
- A23 Security Control: repeated cabinet blocks.
- A06 Office Wing, A05 Reception and A03 Security Checkpoint: props are present but lighting is dim, so depth is hard to read.

## 5. Areas that read well

- A01 Forgotten Forest Road: trees, fences and lamps line both sides of the road. The road lane stays clear.
- A02 Abandoned Parking Lot: cars, fences, lamps and barrels create a readable lot.
- A08 Assembly Hall: conveyors, machines and overhead beams give scale.
- A13 Power Station: pillars, generators and transformers fill the space.
- A24 The Core: central reactor and surrounding columns give a focal point.

## 6. Factory realism, size and interconnection

- Large industrial areas (A08, A09, A10, A13, A15, A24) feel large because of pillar grids, beams and repeated modules.
- Smaller rooms feel connected through the door frames and portal openings in the walls.
- The renders do not show the next room through the door, so visual interconnection must be checked in-engine.
- Secret rooms are not shown in the main area renders because their doors are hidden.

## 7. LOD check

- 42 modular assets have LOD1 and LOD2 variants: 42 files in `exports/assets_fbx_lod/LOD1/` and 42 in `exports/assets_fbx_lod/LOD2/`.
- LOD1 uses a 0.5 decimate ratio. LOD2 uses a 0.25 decimate ratio.
- Total file size: LOD0 2.34 MB, LOD1 2.53 MB, LOD2 2.52 MB.
- The sample render attempt for LOD assets returned black images because of camera and light framing. The geometry itself was not changed by the render attempt.
- LOD geometry must be checked in-engine for holes, flipped normals and material slot consistency.

## 8. level_streaming.json check

- Area bounds in `exports/placement/level_streaming.json` match `layout/world_layout.json` for all 24 areas: pass.
- Portal IDs match the layout: 53 of 53: pass.
- Chapter groups present: CH1, CH2, CH3, CH4.
- Connected-area lists are derived from portals.

## 9. Original source files

- `tools/world_data.py` was not deleted. It was not regenerated.
- `tools/area_recipes.py` and `tools/build_world.py` were edited for the detail pass.
- `tools/pack.py` was edited to include LOD assets.
- New tools added: `tools/gen_lod.py`, `tools/gen_streaming.py`.
- New docs added: `docs/05_VALIDATION_REPORT.md`, `docs/06_VISUAL_AUDIT.md`.
- Derived outputs (renders, FBX, metrics, blend files, docs) were regenerated.
- Original renders were backed up in `exports/renders/before/` before regeneration.

## 10. Recommended improvements

1. Add stronger fill or rim lighting in dark areas so depth reads better.
2. Add floor markings, puddles, decals and cable runs to break empty floors.
3. Add wall signage, panels and pipes to reduce repetitive vertical blocks.
4. Render 2 or 3 camera angles per area for future audits.
5. Check LOD assets in-engine for holes and material issues.
6. Replace the darkest floor materials with slightly lighter concrete in very dark rooms.

## 11. Not tested

- Unreal Engine 5.9 import.
- Baked lighting.
- Android device frame rate.
- LOD visual quality in-engine.