# THE FORGOTTEN - Upgraded World Package

All upgrade deliverables are in this folder (`exports/upgraded/`). Original sources and the original gallery ZIPs were not overwritten.

## Quick index

| Deliverable | Path |
| --- | --- |
| Upgraded area blends (24) | `blend/areas/` |
| Upgraded chapter connector blends (4) | `blend/connectors/` |
| Modular asset library blend | `blend/ModularAssets_upgraded.blend` |
| Area visual FBX (24) | `fbx/areas/` |
| Connector visual FBX (4) | `fbx/connectors/` |
| New simple collision FBX | `fbx/collision/` |
| Asset LOD0 FBX (50) | `assets_fbx/` |
| Asset LOD1 / LOD2 FBX (100) | `assets_fbx_lod/LOD1/`, `assets_fbx_lod/LOD2/` |
| Upgraded atlases/textures (3) | `../../textures/upgraded/` |
| Per-area / connector metrics | `metrics/` |
| Per-area / connector prop placements | `placement/` |
| Aggregate world placement + validation JSON | `world_placement_upgraded.json` |
| Preview renders | `previews/areas/`, `previews/corridors/`, `previews/secrets/`, `previews/puzzles/`, `previews/world/` |
| Contact sheets | `previews/contact_sheets/` |
| Complete preview archive | `THE_FORGOTTEN_upgraded_previews.zip` |
| Change report | `../../docs/UPGRADE_CHANGE_REPORT.md` |
| Puzzle setup specification | `../../docs/PUZZLE_SPECIFICATION.md` |
| Room-by-room plan | `../../docs/ROOM_BY_ROOM_PLAN.md` |
| Android/UE performance notes | `../../docs/ANDROID_PERFORMANCE_VALIDATION.md` |

## Scripts (all kept locally in the workspace)

| Script | Purpose |
| --- | --- |
| `tools/world_data.py` | Authoritative original layout (unchanged) |
| `tools/make_upgrade_textures.py` | Generates `textures/upgraded/` atlases (Pillow) |
| `tools/upgrade_assets.py` | 50-asset modular kit, `U_*` PBR materials, FBX + LOD export helpers |
| `tools/upgrade_plans.py` | 24 area plans, 24 corridor plans, 6 secret plans, 8 puzzle specs |
| `tools/upgrade_world.py` | Non-destructive Blender builder for assets, areas, connectors |
| `tools/render_upgraded_gallery.py` | Resumable Cycles preview renderer for the upgraded gallery |
| `tools/make_upgraded_contact_sheets.py` | Builds contact sheets from previews (Pillow) |
| `tools/gen_upgrade_docs.py` | Aggregates metrics/placements, validates and writes docs + JSON |

## Reproduce

```bash
# from project root; Blender 4.2.3 LTS (or newer) with Python 3 + Pillow for atlas/sheets
# In this VM the local Blender wrapper is: /tmp/tf_blender/blender.sh
# Pillow is available in ~/.colab-venv/bin/python; plain python3 is used for docs/plans.
~/.colab-venv/bin/python tools/make_upgrade_textures.py
export TF_TEX_DIR="$PWD/textures" TF_UPG_TEX_DIR="$PWD/textures/upgraded"
blender -b -P tools/upgrade_world.py -- --what all --force
blender -b -P tools/render_upgraded_gallery.py -- --what all --samples 6
~/.colab-venv/bin/python tools/make_upgraded_contact_sheets.py
python3 tools/gen_upgrade_docs.py
```

Existing previews are skipped unless `--force` is passed, so reruns are resumable. Build logs from this run are kept in `/tmp/upgrade_all.log`, `/tmp/gallery_a.log`, `/tmp/gallery_b.log` on the VM.

## Totals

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

## Validation summary

- Checks passed: 31/31; all passed: YES.
- Puzzle setups validated: 8/8.
- Secret rooms with hidden document: 6/6.
- Preview PNGs: {'areas': 24, 'corridors': 24, 'secrets': 6, 'puzzles': 10, 'world': 6, 'contact_sheets': 9}.
- Not tested: UE 5.9 import, UE baked lighting, Android build and Android FPS (see `docs/ANDROID_PERFORMANCE_VALIDATION.md`).

## Notes

- Geometry is additive: the `UPG_*` collection in each blend holds all new visual objects; `COL_*` colliders are hidden from render.
- Legacy prop materials were remapped by prop type in the upgraded copies only (`tools/upgrade_world.py` -> `recolor_existing_props`).
- Six optional decorative props were skipped by the collision rules; no puzzle-required object was skipped.

