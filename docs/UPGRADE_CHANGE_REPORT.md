# THE FORGOTTEN - Upgraded World Environment: Change Report

Date: 2026-12-21  
Scope: environment art, lighting, props, puzzle setups, corridor identity, secret rooms, previews and documentation.  
Status: All upgrade outputs are local in the workspace; nothing in the original source trees or original gallery ZIPs was overwritten.

## 1. What was preserved

- The 24-area map layout is unchanged: 24 areas, 24 corridors, 6 secret rooms, 53 portals. `layout/world_layout.json` and `tools/world_data.py` were treated as read-only and authoritative.
- All upgrades are additive and non-destructive: each original `.blend` opens read-only, a new `UPG_*` collection is added, and the result is saved/exported under `exports/upgraded/`.
- Original sources under `exports/blend/`, `exports/fbx/`, `layout/`, `textures/T_*`, and the two original gallery ZIPs under `exports/final_previews/` are preserved. SHA-256 of the preserved ZIPs:
  - `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part1_areas_contact.zip` - 21,802,447 bytes - sha256 `c7930a59739f8290...`
  - `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part2_world_corridors_secrets.zip` - 13,217,318 bytes - sha256 `c1a4502764a514c7...`
- No gameplay, monster AI, combat, player systems, or puzzle logic was added. Puzzle objects are physical set-dressing/clue objects only.

## 2. What changed

### 2.1 Chapter colour identities and architecture dressing

Each room and corridor got a chapter-led palette: a coloured wall band, a thin stripe, upper-wall tint, ceiling coat, and floor finish zone. All overlays are thin quads or slim boxes placed 6-12 mm above the original floor/walls so the original geometry remains intact beneath.

| Chapter | Name | Identity | Band | Stripe | Upper / Ceiling | Areas | Corridors | Secrets |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | The Arrival | faded company blue, dirty concrete, rust, dark green overgrowth | company_blue | rust_orange | concrete_dirty / concrete_dirty | 6 | 6 | 1 |
| 2 | The Playground | faded toy yellow, red, blue and green on dirty walls and concrete | faded_yellow | toy_red | cream / concrete_dirty | 6 | 5 | 1 |
| 3 | The Descent | dark industrial blue, dirty teal, rusty orange, wet corroded metal | dirty_teal | rust_orange | dark_grey / dark_grey | 6 | 8 | 1 |
| 4 | The Forgotten Truth | cold white, faded hospital green, dark grey, selective red emergency light | hospital_green | emergency_red | cold_white / cold_white | 6 | 5 | 3 |

### 2.2 Modular prop kit

- 50 new `SMU_*` modular assets built from a single procedural kit (`tools/upgrade_assets.py`), all PBR materials prefixed `U_*`.
- LOD0 total: 8,628 tris; LOD1: 4,314 tris (-50.0%); LOD2: 2,132 tris (-75.3%).
- Assets are exported individually as FBX LOD0 (`assets_fbx/`), LOD1/LOD2 (`assets_fbx_lod/LOD1|LOD2/`) and a combined library blend (`blend/ModularAssets_upgraded.blend`).
- Categories include: security/workstations (access panel, keycard reader, CRTs, employee boards, cameras, junction boxes), clue boards (sequence, symbols, gauges, switches, experiment), industrial (fuse panel, switchboard, valve manifold, pressure gauge, machine console, lab console, experiment containers, pipe clusters, ceiling fan, emergency lights), warehouse (pallet stacks, boxes, symbol boxes, archive boxes), and environmental storytelling decor (paper scatter, puddles, hidden documents, fuse item, shrine lamp, lab glassware, IV stand, toys, teddy bear).
- Each movable prop carries a simple box collider in `COL_*_upgrade` meshes; wall/ceiling/decor props do not add colliders.
- Legacy instanced props (old `SM_*` and `*_Pillar_*` / `*_Fence_*` meshes) in the upgraded copies were given suitable PBR materials by prop type. Their old meshes had every face on material slot 0, which made them read as pale concrete. No legacy geometry was edited.

### 2.3 Lighting and mood

- Point lights in each area are recoloured to chapter warm/cool values and their wattage is scaled to room area/volume (total 650-5000 W per area), capped at 8 point lights per area for the mobile budget. Sun lights are dimmed for interior areas; world ambient uses per-chapter ambient colour.
- New accent lights (warm/amber/red/blue/cold) support per-room mood and optional flicker flags (`tf_flicker` custom property). If an area already had 8 point lights, the farthest existing point light is repurposed instead of exceeding the budget.
- Corridors have 3 dedicated lights (plus per-room accents) in the upgraded connector blends; secret rooms have a key light and a focal accent light.
- Lighting previews were rendered with Cycles CPU in Blender for preview only; final in-engine lighting is intended to be baked in UE.

### 2.4 Floor/wall overlays, stains and signage

- Per-room floor finish zones use the generated colour-trim atlas; upper walls and ceilings use tinted chapter materials.
- Procedural stain decals (atlas alpha) are placed on floors/walls via `UPG_*_Stain_*` quads (counts per room in metrics).
- Sign quads use the generated UI atlas: NOVA TOYS, EXIT, WARNING, RESTRICTED, ACCESS, FUSE, SHIFT, EVAC, TOY SAFETY, ASSEMBLY, PACKING, VALVE MAP, POWER, EXPERIMENT 07, MEMORY ARCHIVE, EMPLOYEE NOTICE.
- Exterior area A01 also has a north-gate overhead frame, and interior window-light panels are added in A06, A19, A20, A21, A22, A23 for cold light leaks.
- Total overlay counts: 427 wall band segments in areas; 84 area stain quads; 87 area sign records.

### 2.5 Areas: props, storytelling and puzzle setups

- 450 planned props placed in areas plus 1 billboards; 82 props in corridors; 60 props in secret rooms. Total new placed props: 593.
- Placement uses collision-aware checks: candidate positions respect room bounds, entry/portal clear zones, main walk lanes, existing props and already placed upgrade props. 2 optional decor props were skipped in areas and 5 in corridors (details in Section 5).
- Every area has a theme, story beat, palette description, floor band/stripe, signs, and a camera record in its JSON metrics. See `docs/ROOM_BY_ROOM_PLAN.md`.
- 8 physical puzzle setups were placed with their clue boards, interaction panels/consoles and support pieces; full specification in `docs/PUZZLE_SPECIFICATION.md`. Required object validation passed for all 8 (PZ08 spans A19 + A22).
- 6 secret rooms were dressed with dedicated props, focal light, signs, and a guaranteed `hidden_document` storytelling pickup object. Each secret also gets unique signage and a room identity.
- Corridors each received a floor finish, hazard edge strips, wall bands, 2-3 stains, signs, 2-5 planned props, accent fixture, and dedicated lights; themes and identities are listed in the room-by-room doc.

### 2.6 Upgraded textures, materials and atlas

- Generated under `textures/upgraded/` by `tools/make_upgrade_textures.py`:
  - `T_UI_Atlas.png` - 1024x1024, 4x4 readable UI/sign atlas (16 panels).
  - `T_Stain_Atlas.png` - 512x512 RGBA, 2x2 stain decal atlas.
  - `T_ColorTrim_D.png` - 512x512, 4x4 colour/trim/floor atlas (16 swatches).
- `tools/upgrade_assets.py` defines the `U_*` PBR materials: base textures `T_*` tinted per material via a MixRGB node, plus generated atlases for signs, stains and trim. Emissive materials are used for screens, LEDs, emergency lights and glowing experiment tubes.
- 29 distinct `U_*` materials are used by the asset kit; total unique materials per area are recorded in `world_placement_upgraded.json`.

### 2.7 Export and collision

- Upgraded files: 24 area blends + 4 chapter connector blends, 24 area FBX + 4 connector FBX, 24 area collision FBX + 4 connector collision FBX, 50 asset FBX (LOD0) + 100 LOD FBX (LOD1/LOD2).
- Collision helpers are hidden from render in all upgraded blends (`hide_render=True`), so preview renders and exported visual FBX show only visual geometry.
- Visual FBX exports exclude `COL_*`; collision FBX files contain only the new simple box colliders.

### 2.8 Previews and contact sheets

- Preview PNG counts: {'areas': 24, 'corridors': 24, 'secrets': 6, 'puzzles': 10, 'world': 6, 'contact_sheets': 9}.
- All previews are Cycles CPU renders from the upgraded blends (6 samples with denoising, 800x450 interiors, 960x540 world sheets). They are art-direction previews, not UE screenshots.
- Contact sheets are in `exports/upgraded/previews/contact_sheets/` and a complete preview ZIP is at `exports/upgraded/THE_FORGOTTEN_upgraded_previews.zip`.

## 3. Totals

| Metric | Value |
| --- | --- |
| areas | 24 |
| corridors | 24 |
| secret_rooms | 6 |
| portals | 53 |
| puzzle_setups | 8 |
| puzzle_locations | 9 |
| area_upgrade_objects | 1,132 |
| connector_upgrade_objects | 676 |
| area_upgrade_tris | 61,890 |
| connector_upgrade_tris | 20,024 |
| area_total_tris | 178,242 |
| connector_total_tris | 30,928 |
| area_colliders_added | 193 |
| connector_colliders_added | 51 |
| area_placed_props | 450 |
| area_billboards | 1 |
| corridor_placed_props | 82 |
| secret_placed_props | 60 |
| area_skipped_optional | 2 |
| corridor_skipped_optional | 5 |
| new_props_total | 593 |
| upgrade_objects_total | 1,808 |
| upgrade_tris_total | 81,914 |
| colliders_added_total | 244 |

## 4. Validation

Automated checks passed: **YES** (31/31).

| Check | Result | Detail |
| --- | --- | --- |
| original 24 areas present in layout | PASS | 24 areas |
| original 24 corridors present in layout | PASS | 24 corridors |
| original 6 secret rooms present in layout | PASS | 6 secret rooms |
| portal count unchanged | PASS | 53 portals |
| upgraded area metrics complete | PASS | 24/24 |
| upgraded connector metrics complete | PASS | 4/4 |
| upgraded area blends complete | PASS |  |
| upgraded connector blends complete | PASS |  |
| area FBX exports complete | PASS | 24 files |
| connector FBX exports complete | PASS |  |
| 50 modular assets in manifest | PASS | 50 assets |
| all asset LOD0/LOD1/LOD2 FBX files exist | PASS | all present |
| PZ01 requirements present in A03 | PASS | 2 objects found |
| PZ02 requirements present in A05 | PASS | 3 objects found |
| PZ03 requirements present in A07 | PASS | 2 objects found |
| PZ04 requirements present in A08 | PASS | 4 objects found |
| PZ05 requirements present in A09 | PASS | 5 objects found |
| PZ06 requirements present in A12 | PASS | 3 objects found |
| PZ07 requirements present in A13 | PASS | 2 objects found |
| PZ08 requirements present in A19 | PASS | 5 objects found |
| PZ08 requirements present in A22 | PASS | 3 objects found |
| all 8 puzzle setups present with required objects | PASS | PZ01-PZ08 OK |
| 8 physical puzzle previews rendered | PASS | 10 puzzle PNGs (PZ08 has two panels) |
| S01 hidden_document placed | PASS | 1 present |
| S02 hidden_document placed | PASS | 1 present |
| S03 hidden_document placed | PASS | 1 present |
| S04 hidden_document placed | PASS | 1 present |
| S05 hidden_document placed | PASS | 1 present |
| S06 hidden_document placed | PASS | 1 present |
| point light budget <= 8 per area | PASS | all areas <= 8 |
| optional decor skips accounted for (no puzzle props skipped) | PASS | area skips 2, corridor skips 5 |

### Puzzle requirement matrix

| Puzzle | Area | Role | Required objects | Missing |
| --- | --- | --- | --- | --- |
| PZ01 | A03 | Puzzle setup | access_panel, clue_board_sequence | none |
| PZ02 | A05 | Puzzle setup | fuse_panel, fuse_item, clue_board_sequence | none |
| PZ03 | A07 | Puzzle setup | toy_display, clue_board_sequence | none |
| PZ04 | A08 | Puzzle setup | machine_console, clue_board_sequence | none |
| PZ05 | A09 | Puzzle setup | clue_board_symbols, symbol_box_red, symbol_box_blue, symbol_box_yellow, symbol_box_green | none |
| PZ06 | A12 | Puzzle setup | valve_manifold, pressure_gauge, clue_board_gauges | none |
| PZ07 | A13 | Puzzle setup | switchboard, clue_board_switches | none |
| PZ08 | A19 | Experiment identification | lab_console, clue_board_experiment, experiment_container, experiment_container_blue, experiment_container_red | none |
| PZ08 | A22 | Memory archive access | memory_archive, lab_console, clue_board_experiment | none |

### Secret room storytelling validation

| Secret | Parent area | Hidden document | Placed props | Skipped |
| --- | --- | --- | --- | --- |
| S01 | A06 | yes | 8 | 0 |
| S02 | A10 | yes | 9 | 0 |
| S03 | A16 | yes | 11 | 0 |
| S04 | A19 | yes | 11 | 0 |
| S05 | A22 | yes | 12 | 0 |
| S06 | A24 | yes | 9 | 0 |

## 5. Optional skips and known limits

Optional decor props skipped because no collision-free spot was found inside the clear-zone rules (none are puzzle-required):
- [warn] A01 skipped fire_extinguisher anchor=E a=0.3 b=0.9
- [warn] C01 skipped warning_board
- [warn] C06 skipped broken_chair
- [warn] C13 skipped warning_board
- [warn] C19 skipped glass_partition
- [warn] C23 skipped warning_board

Known limits and untested items:
- **Unreal Engine 5.9 import was not run.** Unreal Editor is not available in this environment. The FBX/UE material hookup, Nanite-off settings, LOD import, static-mesh collision setup and baked lighting must be validated in UE.
- **Android build and Android FPS were not measured.** No device or Android toolchain was available. Performance notes are design budgets and triangle/light counts only, not measured frame rates.
- **Baked lighting not built.** Preview lighting is Cycles CPU. For mobile, bake the upgraded lights per area in UE and keep only dynamic emissive/accent lights where needed.
- **Puzzle setups are art only.** No interaction logic, triggers, inventory or UI code is included by design.
- Preview renders use a simplified denoised 6-sample Cycles pass; minor noise/dark corners in previews are renderer artefacts, not final UE lighting.
- Optional signs/materials use simple quads; text readability in UE depends on texture streaming and mip bias settings.
