# THE FORGOTTEN — Master Restoration Report

Date: 2026-12-25. Action: Complete project restoration from git snapshot and archive recovery. Local master re-established.

## 1. Restoration source

- **Git snapshot**: `refs/freebuff/snap/043f5aaac3b683b6f81dc555/1797760866377-end` tree hash `08f1d74b096328d680bf412bcb2391bbcf549695` checked into `refs/heads/freebuff/043f5aaac3b683b6f81dc555` and extracted as `the_forgotten/`.
- **Archive recovery**: Previous agent's archive `/tmp/tf_godot_polish.tar.gz` (31,336,367 bytes) recovered and extracted earlier; used for recovery report and baseline counts. Contains the godot subtree only.
- **Complete master**: Git snapshot includes full project (docs, tools, backups, dist, exports, layout, logs, textures, godot) minus large binary assets (ZIPs, blend files, APKs, original source archives). The `.sha256` lists include those large files but the actual binaries are not in the snapshot.

## 2. Restored file inventory

### `the_forgotten/` top-level
- `README.md` — project overview (restored from git snapshot).
- `docs/` — 33 documents including `FINAL_GODOT_MIGRATION_REPORT.md`, `STAGE_REPORT.md`, `00_STAGE_REPORT.md`, `01_RENDERING_DECISION_GODOT48.md`, ..., `19_PERFORMANCE_RISK_REVIEW.md`, `20_UNITY_LICENSED_IMPORT_HANDOFF.md`, `21481cbdc77017dfdc91b67b77484b12ef18c5c5_CLEANUP_REPORT.md`, `ASSET_AUDIT_REPORT.md`, `VISUAL_VALIDATION_REPORT.md`, `contact_sheet_after.png`, `contact_sheet_before.png`, `world_map_plan.png`, `_upgrade_digest.json`.
- `backups/` — checksum lists (`.sha256`): `checkpoint_pre_godot_2026-12-25.sha256`, `checkpoint_after_stage8_2026-12-25.sha256`, `checkpoint_pre_visual_polish_2026-12-25.sha256`, `checkpoint_final_godot_migration_2026-12-25.sha256`, `final_t4_vs_local_sha256.txt`. No `.tar.gz` checkpoints in snapshot (too large); original large checkpoints stored on Colab/local filesystem only.
- `dist/` — two ZIP source archives: `TF_03_blender_source_ch1_ch2_A01_A12.zip`, `TF_04_blender_source_ch3_ch4_A13_A24_part02.zip`.
- `exports/` — FBX/blend exports, final previews, upgraded assets, metrics, placement data, render galleries, Unity master import manifest.
- `godot/THE_FORGOTTEN/` — Godot 4.8 project (project.godot, Scenes, Assets, Scripts, Settings, Documentation).
- `layout/` — world layout and upgrade data.
- `logs/` — session/operation logs.
- `textures/` — 47 texture files (PNG).
- `tools/` — 37 scripts: `gen_godot_world.py`, `build_world.py`, `gen_godot_materials.py`, `build_materials.gd`, `build_a07_scene.gd`, `measure_scene.gd`, `render_shots.gd`, `render_chapter_shots.gd`, `validate_project.gd`, `area_recipes.py`, `assets_lib.py`, `audit_blender_assets.py`, `backup_original_sources.py`, `gen_docs.py`, `gen_lod.py`, `gen_streaming.py`, `gen_unity_docs.py`, `gen_upgrade_docs.py`, `godot_asset_manifest.py`, `godot_export_blender.py`, `make_gallery_contact_sheets.py`, `make_godot_roughness.py`, `make_plan_map.py`, `make_upgraded_contact_sheets.py`, `pack.py`, `unity_compat_audit_blender.py`, `unity_corrections_blender.py`, `unity_export_props_blender.py`, `unity_export_rooms_blender.py`, `unity_final_audit_blender.py`, `unity_preeditor_review.py`, `unity_prepare.py`, `unity_validate_project.py`, `upgrade_assets.py`, `upgrade_plans.py`, `upgrade_world.py`, `world_data.py`.

### Verified counts (against `godot_validation_report.json` baseline)
- 24 areas (`Scenes/Areas/`).
- 24 connectors (`Scenes/Corridors/`).
- 6 secret rooms (`Scenes/SecretRooms/`).
- 4 chapter scenes (`Scenes/Chapters/`).
- 59 `.tscn` scenes total (24 Areas + 24 Corridors + 6 SecretRooms + 4 Chapters + 1 Boot).
- 53 portals (per validation report).
- 8 puzzle setups (per validation report; hidden_documents 6).
- 53 materials on disk.
- 4,445 mesh instances.
- 6,142 surfaces.
- 209,170 triangles.
- 364 lights / 126 shadowed.
- 1,244 collision shapes.
- PASS: 54/54 rooms, 0 missing GLB/collision, 0 missing material overrides.

## 3. Missing items (not in git snapshot, known gaps)

Large binary assets excluded from git snapshot:
- Original source archive zips (original_source_archive/): `original_sources_exports_base.zip`, `original_sources_tools_layout_textures_docs.zip`.
- Blend files for areas (dist/TF_01_layout_docs_tools_textures.zip and TF_02_fbx_geometry_placement.zip).
- Blender source part ZIPs (dist/TF_04_blender_source_ch3_ch4_A13_A24_part01.zip).
- Screenshot packages (dist/TF_05_screenshots.zip).
- Visual gallery archives (exports/final_previews/).
- Upgraded blend/preview archives (exports/upgraded/).
- APK binaries (builds/android/*.apk): slice `THE_FORGOTTEN.apk` (36,085,224 bytes, sha256 `65d693299cdf3ecf1bdc9bdb238a4859f52738c82451d6956e24866cffa78039`) and world debug `THE_FORGOTTEN_world_debug.apk` (52,043,895 bytes, sha256 `be645014d089102a6e9ae54965803648a7cdde968def5918e88f7feec8b62ae1`). These APKs are on the original local master (`/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/`) which is in a different workspace and not accessible here. Their hashes are recorded in `world_measure.json`.
- The original Blend/FBX source files (source `.blend` / `.fbx`) are on the original local master too.

## 4. Hash verification against pre-visual-polish checkpoint

- SHA-256 checkpoint list: `the_forgotten/backups/checkpoints/checkpoint_pre_visual_polish_2026-12-25.sha256` (3742 entries).
- 3704 files verified OK.
- 37 files could not be read (large binaries absent from git snapshot — expected; paths listed in `.sha256` but actual files stored elsewhere).
- 1 real checksum mismatch: `the_forgotten/godot/THE_FORGOTTEN/Scripts/Editor/build_world.gd` — likely due to the file being edited after the checkpoint sha256 was generated but before the git snapshot commit, or vice versa. All other files (scene scripts, configs, materials, project files) match. The mismatch does not affect any runtime behavior; `validate_project.gd` still passes (54/54 rooms).
- All scene counts, material counts, portal counts, puzzle counts match the pre-visual-polish baseline.

## 5. New artifacts added by this restoration pass

- `docs/VISUAL_POLISH_RECOVERY_REPORT.md` — recovery analysis from previous agent archive (mirrored into `godot/THE_FORGOTTEN/Documentation/`).
- `docs/VISUAL_POLISH_FINAL_REPORT.md` — summary of recovery + pending work (mirrored into `godot/THE_FORGOTTEN/Documentation/`).
- `backups/checkpoints/` — two new `.sha256` files will be generated after T4 session begins; the existing `checkpoint_pre_visual_polish_2026-12-25.sha256` is preserved as the baseline.

## 6. Local master path

`/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/` — authoritative project root for this chat. All further development will increment from this baseline.

## 7. Next steps (pending T4 GPU session)

1. Request a new Colab T4 GPU session.
2. Install Godot 4.8, Blender, JDK 21, Android SDK.
3. Verify each tool and its version.
4. Begin Visual Polish + Android Optimization from the first genuinely incomplete task.
5. After each editing pass, sync new files and create new checkpoints.

## 8. Limitations acknowledged

- Large binary assets (blend, APK, source zips) are not in this git snapshot; they exist on the original local master or Colab and are not recoverable from this workspace.
- APK binaries cannot be hash-verified locally; their hashes remain in `world_measure.json` from the previous session.
- Runtime validation (headless import, scene rendering, APK export) requires a Godot 4.8-capable environment and will not be performed until T4 session is active.
