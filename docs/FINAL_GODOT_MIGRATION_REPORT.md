# FINAL GODOT MIGRATION REPORT — THE FORGOTTEN

Date: 2026-12-25. Engine: **Godot 4.8.stable.official.6b1d9928d**. Unity and Unreal remain abandoned; no Unity/Unreal project was created.
Durable master: `/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/` — Godot project at `the_forgotten/godot/THE_FORGOTTEN/`.

## 1. World migrated

| Item | Count | Notes |
| --- | --- | --- |
| Areas | **24 / 24** | A01–A24, GLB from upgraded FBX; A07 already had the slice scene, rebuilt by the same world builder |
| Connectors / corridors | **24 / 24** | C01–C23, ELEV, PELEV |
| Secret rooms | **6 / 6** | S01–S06 |
| Portals | **53** | Kept in `Settings/world_build.json`; all `from`/`to` rooms exist |
| Puzzle setups | **8** | PZ01–PZ08 in the puzzle manifest; all location areas exist; hidden documents 6 |
| Chapters | **4** | Chapter01_TheArrival (13 rooms), Chapter02_ThePlayground (12), Chapter03_TheDescent (15), Chapter04_TheForgottenTruth (14) |
| Prop kit + LOD GLBs | 280 | Converted and stored in `Assets/Props/` (not placed as extra dressing yet) |
| FBX converted to GLB | 358 | 233,468 tris total, 12.93 MB |

Original Blender sources, FBX exports, manifests, textures and the original archive are untouched.

## 2. Scenes created

- 54 room scenes (`Scenes/Areas/Area_*`, `Scenes/Corridors/Corridor_*`, `Scenes/SecretRooms/Secret_*`)
- 4 chapter scenes (`Scenes/Chapters/Chapter0X_*`) that instance the room scenes
- `Scenes/Boot/Boot.tscn` (main scene) → `Chapter01_TheArrival.tscn`
- Previous `A07_Toy_Showroom.tscn` slice scene was superseded by `Area_A07_Toy_Showroom.tscn` (its 5 screenshots are kept)
- Total scene files: 59 (54 + 4 + Boot) — same count found inside the world APK

## 3. Godot validation results

`godot --headless --import` on the Colab runtime: exit 0, 0 script/parse/load errors.
`Scripts/Editor/validate_project.gd`: **PASS** on the runtime **and on the local master copy** (Godot 4.8 Linux binary):

- rooms 54/54 loaded, areas 24, corridors 24, secret rooms 6, portals 53, chapters 4
- missing GLB/collision: 0, missing material overrides: 0, missing collision shapes: 0, unknown material names: none, materials on disk: 53
- mesh instances 4,445, surfaces 6,142, triangles 209,170, lights 364 (shadowed 126), collision shapes 1,244
- puzzles 8, hidden documents 6; Boot → Chapter01 reference checked
- Boot/chapter camera present; chapter room lists match

Report: `godot/THE_FORGOTTEN/Documentation/godot_validation_report.json`.

## 4. Screenshots (Godot-rendered, Mobile renderer, Vulkan/llvmpipe, 1280×720)

`godot/THE_FORGOTTEN/Documentation/Screenshots/`:

- Chapter 1: `ch01_a05_main_reception.png`, `ch01_a03_security_checkpoint.png`, `ch01_s01_office_storage.png`
- Chapter 2: `ch02_a07_toy_showroom.png`, `ch02_a11_toy_testing_arena.png`, `ch02_c07_showroom_corridor.png`
- Chapter 3: `ch03_a15_water_treatment.png`, `ch03_a17_cargo_elevator.png`
- Chapter 4: `ch04_a21_medical_section.png`, `ch04_a24_the_core.png`
- Earlier A07 slice renders: `a07_01..05_*.png`

These are software-Vulkan renders on a CPU Colab runtime — not phone GPU results.

## 5. APK status

| APK | Bytes | SHA-256 | Notes |
| --- | --- | --- | --- |
| `builds/android/THE_FORGOTTEN.apk` (A07 slice, preserved) | 36,085,224 | `65d693299cdf3ecf1bdc9bdb238a4859f52738c82451d6956e24866cffa78039` | arm64-v8a, targetSdk 36, debug-signed |
| `builds/android/THE_FORGOTTEN_world_debug.apk` (full world) | 52,043,895 | `be645014d089102a6e9ae54965803648a7cdde968def5918e88f7feec8b62ae1` | arm64-v8a only, package `com.theforgotten.game` v0.1.0, label THE FORGOTTEN, targetSdk 36, 59 scene files inside, debug-signed |

Both hashes match the Colab runtime copies. No APK was installed or run on a phone/emulator; no FPS, memory or thermal figure is claimed.

## 6. Remaining errors and limitations

- No device test of either APK; no full-world draw-call/FPS measurement (only A07 slice: 159 draw calls/frame at 1280×720 in software Vulkan).
- No LightmapGI bake; all lighting is realtime (selective: ≤4 shadowed lights per room).
- No Compatibility (GLES3) render of the new scenes.
- No runtime additive streaming; chapters instance 12–15 rooms at once — main draw-call risk.
- LODs and visibility ranges/occlusion culling not configured per room; prop-kit LOD GLBs exist in `Assets/Props/`.
- 101 meshes have no UVs (untextured emissive/flat pieces) — harmless.
- Visual notes: ch4 A21 and A24 show ceiling light hot-spots; sparse rooms can still use extra prop dressing.
- Work was done on the Colab **CPU** runtime `tf_godot_cpu`: the T4 request failed with HTTP 503 (capacity), so `tf_godot2` was never created; the old T4 session `tf_godot` expired before this stage began (nothing was lost — the stage-8 checkpoint had been synced).
- Render artefact note: the bounds-derived camera for C12 stairwell sits under the stair geometry, so its shot slot uses C07 instead.

## 7. Local save and checksum verification

- Project synced from Colab to local: complete `the_forgotten/godot/THE_FORGOTTEN/` (scenes, GLBs, materials, lighting, textures, scripts, settings, reports) plus tools/docs/checkpoints/APKs under `the_forgotten/`.
- SHA-256 comparison between the Colab runtime and the local master: see `the_forgotten/backups/checkpoints/final_t4_vs_local_sha256.txt` (generated after the final sync).
- ZIP integrity: all `dist/*.zip`, original source archives and the upgraded previews ZIP tested with Python `zipfile.testzip()`; checkpoint `.tar.gz` files tested with `gzip -t`.
- Android APK hash verified locally against the runtime value (table in section 5).
- Local Godot 4.8 headless import + validation ran on the local copy: PASS.
- Final checkpoint: `the_forgotten/backups/checkpoints/checkpoint_final_godot_migration_2026-12-25.tar.gz` (+ `.sha256` file).

## 8. Colab runtime shutdown

The `tf_godot` T4 runtime expired on its own before this stage. The replacement runtime `tf_godot_cpu` was stopped with `colab stop -s tf_godot_cpu` **only after** the local sync, hash comparison and local validation succeeded. Confirmation is recorded in the final message and in `the_forgotten/backups/checkpoints/final_t4_vs_local_sha256.txt` footer.

## 9. Next exact actions

1. Install `THE_FORGOTTEN_world_debug.apk` on an Android phone and run the 16-step plan in `godot/THE_FORGOTTEN/Documentation/04_ANDROID_READINESS_AND_DEVICE_TEST.md`.
2. Add streaming/visibility ranges per chapter and per-room occlusion; then measure real draw calls on a phone.
3. Bake LightmapGI for static areas (needs UV2 + GPU editor).
4. Dress sparse rooms with the converted prop kit; add LOD/visibility ranges.
