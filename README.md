# THE FORGOTTEN — Playable Horror Game (Godot 4.8 target / Android ARM64)

Complete playable package: the 24-area world plus an original protagonist, first-person POV with arms and flashlight, NOVA TOYS opening cinematic, main menu, HUD, pause menu, settings, touch controls, documents/clues and checkpoint saves. Built in Godot on top of the preserved world package.

**Playable build (2026-12-26):** `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.0_character_ui_opening.apk` — 54,515,635 bytes, sha256 `0ed35b50551d389e6eb41ab50ba999342d25eedcb1d12e40910c3b3bed9f08cf`, debug-signed arm64-v8a, **not tested on a device**. Automated QA: 30/30 checks passed under software Vulkan (menu 7, opening→A01 8, world 15). Report: [docs/FINAL_CHARACTER_POV_UI_REPORT.md](docs/FINAL_CHARACTER_POV_UI_REPORT.md). Screenshots: `godot/THE_FORGOTTEN/Documentation/Screenshots/prod_*.png`; QA logs: `godot/THE_FORGOTTEN/Documentation/qa_logs/`.

Flow: `Boot.tscn` → Main Menu → New Game → Opening Cinematic (NOVA TOYS) → Chapter I at A01. Continue restores the saved checkpoint. `--skip-menu` jumps straight into the world for tests.

> **Engine status (2026-12-25):** The project moved permanently to **Godot 4.8 Stable**. Unity and Unreal are abandoned; their project files were removed. The Godot project lives in `godot/THE_FORGOTTEN/` inside this folder (durable master).
>
> Source content: 24 area names and chapter order come from the brief; coordinates, sizes, doors and secret rooms were designed here and live in `tools/world_data.py` (single source of truth). Original sources are preserved in `backups/original_source_archive/` and in the checkpoints in `backups/checkpoints/`.

## Current state: full world in Godot 4.8

- Godot 4.8 project: `godot/THE_FORGOTTEN/project.godot` (Mobile renderer, Vulkan, Android settings, version 1.0.0, autoload `Game`). Main scene: `Scenes/Boot/Boot.tscn` → Main Menu → Opening Cinematic → `Scenes/Game/GameWorld.tscn` (loads the existing chapter scenes).
- **24 areas, 24 connectors, 6 secret rooms, 53 portals, 8 puzzle setups, 4 chapters** migrated from the existing FBX (358 FBX → GLB conversions via Blender 4.2.3 LTS, 233,468 tris total).
- 54 room scenes + 4 chapter scenes (instanced rooms) + Boot scene; 53 PBR materials, 54 environment resources, 54 reflection probes, 364 lights (126 shadowed, ≤4 per room).
- Godot validation: **PASS** (54/54 rooms, 0 missing materials/collision/GLB) — `godot/THE_FORGOTTEN/Documentation/godot_validation_report.json`.
- Godot-rendered screenshots (Mobile/Vulkan, 1280×720, software llvmpipe): `godot/THE_FORGOTTEN/Documentation/Screenshots/`.
- Debug APKs (both arm64-v8a, targetSdk 36, **not tested on a device**):
  - `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN.apk` — A07 slice, 36,085,224 bytes, sha256 `65d693…a78039`
  - `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_world_debug.apk` — full world, 52,043,895 bytes, sha256 `be6450…b62ae1`
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_world_final.apk` — full world, 47 MB, sha256 `19f3fec4925ec226c1afe2d884db8f51843f801ecae3976366f5ee0a772f1beb` (Godot 4.3 templates, Android ARM64, debug signed)
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_props_final.apk` — full world + prop pass, 49 MB, sha256 `f4c937d01b568d8afe235309c7abcf0207928b5cc79a738bfd2c4c5f1a36cad9` (Godot 4.3 templates, Android ARM64, debug signed)
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.0_character_ui_opening.apk` — playable build with character, POV, opening cinematic, UI and touch controls, 54,515,635 bytes, sha256 `0ed35b50551d389e6eb41ab50ba999342d25eedcb1d12e40910c3b3bed9f08cf` (Godot 4.3 templates, Android ARM64, debug signed, **not tested on a device**). Automated QA 30/30; see `docs/FINAL_CHARACTER_POV_UI_REPORT.md`.
- Prop pass (2026-12-26): 329 curated prop objects + 307 prop box colliders placed across 51/54 rooms from the existing 92-asset prop library; 4774 mesh instances, 250442 triangles, 1551 collision shapes, 418 lights (126 shadowed). Audit: `Documentation/godot_room_audit.json`, runtime measurement: `Documentation/godot_world_perf.json`, report: `docs/FINAL_WORLD_PRODUCTION_READINESS_REPORT.md`.
- Reports: `godot/THE_FORGOTTEN/Documentation/00..05_*.md`, `world_measure.json`, `asset_import_manifest.json`, `conversion_summary.json`, `asset_reports/`; final stage report `docs/FINAL_GODOT_MIGRATION_REPORT.md`.

## What is in the world

- 24 areas in 4 chapters: The Arrival, The Playground, The Descent, The Forgotten Truth.
- 24 connectors: 21 corridors, 1 stairwell (9 m drop), 1 cargo elevator shaft + bottom passage, plus 6 hidden secret rooms. 53 portals total.
- Linear chain A01 -> A24, about 890 m of travel, floor levels Z = 0 / -9 / -21 m.
- Every area: unique ID, bounds, centre, height, entry/exit, doors, vertical links, landmark list, lights, fog, prop placement.
- 8 puzzle setups and 6 hidden documents (data in `exports/unity/unity_puzzle_room_manifest.json`, `docs/PUZZLE_SPECIFICATION.md`).

## Files

| Path | Content |
| --- | --- |
| `godot/THE_FORGOTTEN/` | Godot 4.8 project (scenes, GLBs, materials, textures, lighting, scripts, settings, reports, builds) |
| `layout/world_layout.json` | Layout source: areas, corridors, secret rooms, portals, validation |
| `docs/01_WORLD_DESIGN.md`, `02_CONNECTIONS_AUDIT.md`, `03_ANDROID_OPTIMIZATION_REPORT.md` | World design, portals audit, Android budgets |
| `docs/FINAL_GODOT_MIGRATION_REPORT.md` | Final full-world migration report |
| `docs/PUZZLE_SPECIFICATION.md`, `docs/ROOM_BY_ROOM_PLAN.md` | Puzzle plan and room plan |
| `docs/05..20` | Earlier UE / Unity era reports (historical; Unity and Unreal are abandoned) |
| `exports/fbx/`, `exports/upgraded/fbx/` | Blender FBX exports (areas, connectors, collision, upgraded) |
| `exports/assets_fbx/`, `exports/assets_fbx_lod/`, `exports/upgraded/assets_fbx*/` | Prop kits + LOD1/LOD2 |
| `exports/blend/`, `exports/upgraded/blend/` | Blender sources (never modified by the Godot pipeline) |
| `exports/unity/*.json` | Source data: world manifest, lights, material map, placement, scene/puzzle manifests |
| `textures/`, `textures/upgraded/` | Mobile textures: 13 materials (albedo + normal, 512) + trim sheet + upgraded atlases |
| `exports/renders/`, `exports/final_previews/`, `exports/upgraded/previews/` | Earlier Blender preview renders |
| `tools/` | Generators + Godot pipeline scripts |
| `backups/` | Original source archive + verified checkpoints |
| `dist/` | Zipped packages of the earlier UE-era deliverables |

## Godot pipeline (tools in this folder; project root `godot/THE_FORGOTTEN`)

```bash
# 1. FBX -> GLB with Blender 4.2.3 LTS (never saves over the source .blend/.fbx)
blender -b -P tools/godot_export_blender.py -- --batch jobs.json
# 2. Roughness maps, material table, world build table
python3 tools/make_godot_roughness.py godot/THE_FORGOTTEN/Assets/Textures godot/THE_FORGOTTEN/Assets/Textures
python3 tools/gen_godot_materials.py
python3 tools/gen_godot_world.py
# 3. Inside godot/THE_FORGOTTEN
godot --headless --path . --import
godot --headless --path . -s res://Scripts/Editor/build_materials.gd
godot --headless --path . -s res://Scripts/Editor/build_world.gd
godot --headless --path . -s res://Scripts/Editor/validate_project.gd
# 4. Godot screenshots (needs a rendering driver: xvfb + vulkan on Colab)
xvfb-run -a godot --path . --rendering-method mobile --rendering-driver vulkan --resolution 1280x720 \
  -s res://Scripts/Editor/render_chapter_shots.gd -- <out_dir>
# 5. Android debug APK
godot --headless --path . --export-debug "Android ARM64" builds/android/THE_FORGOTTEN_world_debug.apk
# 6. Manifest
python3 tools/godot_asset_manifest.py
```

## Regenerate world sources (resumable, unchanged)

```bash
python3 tools/gen_layout.py
python3 tools/make_textures.py textures
blender -b -P tools/build_world.py -- --layout layout/world_layout.json --out exports [--only A05 --force] [--no-render]
python3 tools/make_plan_map.py layout/world_layout.json docs/world_map_plan.png
python3 tools/gen_docs.py
```

`build_world.py` saves progress after every area (`exports/metrics/Axx.json`); rerun it and finished areas are skipped.

## Next stages

- Device test of `THE_FORGOTTEN_world_debug.apk` (plan: `godot/THE_FORGOTTEN/Documentation/04_ANDROID_READINESS_AND_DEVICE_TEST.md`); no phone test or FPS figure exists yet.
- Physical Android device test of `THE_FORGOTTEN_props_final.apk`.
- LightmapGI bake (editor-only in Godot 4.3); hardware-GPU render check on a Vulkan display; per-chapter streaming.
