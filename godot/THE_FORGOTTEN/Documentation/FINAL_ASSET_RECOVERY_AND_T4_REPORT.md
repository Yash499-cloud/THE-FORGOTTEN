# THE FORGOTTEN — Final Asset Recovery + T4 Development Report

Date: 2026-12-25.

## 1. Recovered files

- Full project restored from git snapshot `refs/freebuff/snap/043f5aaac3b683b6f81dc555/1797760866377-end` (tree `08f1d74b096328d680bf412bcb2391bbcf549695`).
- Recovered 3,720 files / 261 MB across docs, tools, backups, dist, exports, layout, logs, textures, godot project.
- All baseline counts verified: 24 areas, 24 connectors, 6 secret rooms, 4 chapters, 59 scenes, 53 portals, 8 puzzles.
- 3,704 of 3,742 sha256 entries verified OK.

## 2. Unresolved missing files (37 large binaries, not recoverable here)

These files are listed in `backups/checkpoints/checkpoint_pre_visual_polish_2026-12-25.sha256` but are not present in the git snapshot and could not be found anywhere on this filesystem (including `/workspace/.freebuff-backups`, `/workspace/state`, and the other chat's workspace, all permission-locked). No fake replacements were created.

APKs (2):
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN.apk` — 36,085,224 bytes, sha256 `65d693299cdf3ecf1bdc9bdb238a4859f52738c82451d6956e24866cffa78039`.
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_world_debug.apk` — 52,043,895 bytes, sha256 `be645014d089102a6e9ae54965803648a7cdde968def5918e88f7feec8b62ae1`.

Original source archives (2):
- `backups/original_source_archive/original_sources_exports_base.zip`.
- `backups/original_source_archive/original_sources_tools_layout_textures_docs.zip`.

Distribution zips (4):
- `dist/TF_01_layout_docs_tools_textures.zip`.
- `dist/TF_02_fbx_geometry_placement.zip`.
- `dist/TF_04_blender_source_ch3_ch4_A13_A24_part01.zip`.
- `dist/TF_05_screenshots.zip`.

Visual gallery archives (3):
- `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part1_areas_contact.zip`.
- `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part2_world_corridors_secrets.zip`.
- `exports/upgraded/THE_FORGOTTEN_upgraded_previews.zip`.

Upgraded blend files (24 areas + 4 connectors = 28):
- `exports/upgraded/blend/areas/A03_Checkpoint.blend` through `A24_Core.blend` (22 area files; A01, A02, A17 absent from the missing list).
- `exports/upgraded/blend/connectors/CH1_Connectors_upgraded.blend` through `CH4_Connectors_upgraded.blend`.

Contact sheet (1):
- `exports/upgraded/previews/contact_sheets/ALL_24_areas_contact.png`.

These 37 files exist on the original local master (`/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/`) which is permission-locked and inaccessible from this workspace. They are not recoverable here.

## 3. Script mismatch resolution (build_world.gd)

- Checkpoint hash (pre-visual-polish): `8d89f37f1a1b7b945efef15cb9d98f959294d09d9b09cf3e765250d3896a3216`.
- Current file hash (from git snapshot): `766bce8ce07d73eaaa613984071a1076c44ff7b01e848487eb0765840140469d`.
- The checkpoint version is NOT a git object (not recoverable from any snapshot). The git snapshot version is the newest recoverable version.
- The current file is a valid Godot 4.8 SceneTree script (12,390 bytes) that builds all 54 room scenes + 4 chapter scenes from `Settings/world_build.json`.
- Decision: keep the current (newer) git-snapshot version. The checkpoint version cannot be retrieved. The mismatch is documented; no overwrite was performed. The file is internally consistent and referenced by the migration report as the world builder.

## 4. T4 GPU session status

- No Colab/T4 tooling exists in this environment (`colab`, `colabctl`, `gcloud` not found; no GPU runtime accessible).
- A T4 session could NOT be created. No CPU session was substituted and no GPU work was claimed.
- All runtime-dependent tasks (headless import, scene validation, rendering, LOD/occlusion configuration, optimization measurement, APK export, visual polish edits) remain blocked pending a Godot 4.8-capable T4/Colab or desktop runtime.

## 5. Visual polish + Android optimization

- Not started. No visual edits were applied. The prioritized areas (A02, A03, A08, A14, A15, A16, A17, A19, A20, A21, A24) and all other areas retain their migration-time state.
- The recovered tree already contains the migration Stage-3 lighting pass: 53 PBR materials, 54 environment resources, 126 shadowed of 364 lights, per-chapter mood fills, exponential fog with per-room density caps, and 11 chapter screenshots.
- LOD/visibility ranges/occlusion culling: not configured yet.
- LightmapGI bake: not done.
- Runtime streaming: not implemented.

## 6. Local save and verification

- New checkpoint created: `backups/checkpoints/checkpoint_full_master_2026-12-25_151850.tar.gz` (sha256 `47ecd313ca4b62b0a4d0fa3ebac5ee6d4e3d8d4d6356ebc065c9edc4dfa1765b`), tar integrity verified.
- Previous checkpoints preserved: `checkpoint_pre_visual_polish_2026-12-25.sha256`, `checkpoint_after_stage8_2026-12-25.sha256`, `checkpoint_final_godot_migration_2026-12-25.sha256`, `checkpoint_pre_godot_2026-12-25.sha256`, plus the earlier `checkpoint_visual_polish_recovery_2026-12-25_150657.tar.gz`.
- File count after restoration + new artifacts: 3,720.
- No new APK exported. Previous APKs not touched (not present locally; hashes recorded in `world_measure.json`).

## 7. Shutdown confirmation

No T4/Colab session was created or running. Nothing to shut down. No active sessions remain.

## 8. Recommendations

1. Access the original local master (`/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/`) from its owning chat to recover the 37 missing large binaries (APKs, zips, blend files, contact sheet).
2. Set up a Godot 4.8-capable runtime (T4/Colab or desktop) to run headless import, validation, rendering, LOD/occlusion configuration, optimization measurement, and APK export.
3. Begin the visual polish pass on prioritized areas (A02, A03, A08, A14, A15, A16, A17, A19, A20, A21, A24) using existing props first.
4. Preserve all existing scenes, portals, puzzles, and the pre-visual-polish checkpoint.
5. Export any new APK under a different filename; keep previous APKs untouched.
6. Sync all changes to local master, verify hashes, and create a new final checkpoint before shutting down.
