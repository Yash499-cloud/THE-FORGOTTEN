# THE FORGOTTEN — Final World Production Readiness Report

Date: 2026-12-26. Engine used for validation and rendering: Godot 4.3 stable (project target is Godot 4.8; see "Godot version").

## 1. Scope

This report covers the complete 24-area world map: 24 areas, 24 connectors, 6 secret rooms, 53 portals, 8 puzzle setups, 6 hidden documents, 4 chapters. All existing content was preserved. No scenes, assets, puzzles, portals, checkpoints or APKs were deleted.

Passes completed on the 2026-12-26 T4 session (on top of the 2026-12-25 polish pass):

1. Baseline audit of every room (mesh, triangle, light, material counts).
2. Curated prop/decor pass across all 54 rooms using the existing 92-asset prop library.
3. Material override, visibility range and collision for every placed prop.
4. Runtime measurement of representative rooms and all 4 chapter scenes.
5. Re-validation, re-render of 10 screenshots, new Android APK export.
6. Local master sync and checkpoint.

## 2. T4 GPU session

- Session: tf_godot_t4 (T4 GPU). GPU: NVIDIA Tesla T4, 15360 MiB VRAM, driver 580.82.07. Verified with nvidia-smi at session start and again before transfer.
- Project path on T4: /content/tf_project/the_forgotten/godot.
- Git snapshot `refs/freebuff/snap/043f5aaac3b683b6f81dc555/1797760866377-end` remains the authoritative complete master; no files were deleted.
- An earlier T4 runtime died mid-session (SSH endpoint 404). A new T4 runtime was created, the project was re-transferred (SHA-256 verified) and the remaining work was finished. No work was lost because every stage is synced to the local master.

## 3. Godot version

- Project declares config/features = PackedStringArray("4.8", "Mobile").
- Godot 4.8 is not a public release. Only Godot 4.3 stable was used on the T4 session (binary download from the official GitHub release). No 4.8 binary, template or toolchain archive was found.
- Godot 4.3 loads, imports, validates and renders the project without errors. The 4.8 feature declaration is preserved; no permanent downgrade was applied.
- Version-specific limitations handled: ReflectionProbe.blend_distance absent in 4.3 (removed from build script); polish_materials.gd needs explicit String typing.

## 4. Before / after measurements (whole world, 54 rooms)

| Metric | Before prop pass | After prop pass | Source |
|---|---|---|---|
| Mesh instances | 4445 | 4774 (+329) | validate_project.gd |
| Surfaces | 6142 | 7245 | validate_project.gd |
| Triangles | 209170 | 250442 (+41272) | validate_project.gd |
| Collision shapes | 1244 | 1551 (+307 prop boxes) | validate_project.gd |
| Lights / shadowed | 418 / 126 | 418 / 126 | validate_project.gd |
| Unknown material names | 0 | 0 | validate_project.gd |
| Prop objects | 0 | 329 (across 51/54 rooms) | audit_rooms.gd |

Baseline audit JSON: `godot/THE_FORGOTTEN/Documentation/godot_room_audit.json` (per-room mesh/tri/light counts and the 92-prop inventory with AABB sizes). All 92 prop GLBs resolve to existing polished materials in `Assets/Materials` (0 unresolved, checked by `probe_props.gd`).

## 5. Prop / decor pass (all 54 rooms)

Implemented in `Scripts/Editor/build_world.gd` (`_decorate_room`, `_doorway_rects`, `_prop_aabb`, `_add_prop_collider`) and applied by regenerating the 54 room scenes + 4 chapter scenes from `Settings/world_build.json`.

- Curated palette per area (`AREA_PROPS`), per secret room (`SECRET_PROPS`), corridors (`CORRIDOR_PROPS`) and elevators (`ELEVATOR_PROPS`). Palettes use existing assets only (no new geometry, no placeholder replacement).
- Placement rules: props sit on the room floor and against walls; each wall is split into even slots; a slot is filled only where the prop footprint does not intersect a doorway zone (derived from neighbour room bounds), the camera position, a nested neighbour (elevator shaft) or an already placed prop. Facing: prop +Z turns toward the room centre. Ceiling props only on ceilings of 3–8 m. A room centrepiece (SM_core_reactor) is placed in A24.
- Every prop gets: surface material overrides to the existing polished `Assets/Materials` resources, visibility range culling (same rule as architecture), an editable-instance record so overrides persist in the saved scene, and a box collider (`StaticBody3D` + `BoxShape3D`) for solid floor props (307 boxes).
- Deterministic: the same input always produces the same layout.
- A17 (Cargo Elevator), which had only 78 meshes, now has 9 props (crates, pallets, barrels, elevator car, warning board, switchboard, sign), plus 4 in the elevator shaft.

## 6. Per-room audit table

Columns: prop objects placed / prop colliders / mesh instances after / triangles after. Every row also has the shared pipeline state: lighting (chapter fill + rim + emergency accent, <=4 shadow lights), materials (overrides to 53 polished materials), collision (trimesh + prop boxes), optimization (visibility range + occlusion culling + ETC2/ASTC). "Remaining": noted per row.

| Room | Chapter | Props | Colliders | Meshes | Tris | Remaining |
|---|---|---|---|---|---|---|
| A01 Forgotten Forest Road | 1 | 6 | 5 | 108 | 11064 | outdoor edge dressing only |
| A02 Abandoned Parking Lot | 1 | 8 | 7 | 117 | 14412 | static cars only |
| A03 Security Checkpoint | 1 | 11 | 9 | 80 | 2502 | - |
| A04 Loading Dock | 1 | 8 | 8 | 140 | 6356 | - |
| A05 Main Reception | 1 | 12 | 11 | 114 | 5042 | - |
| A06 Office Wing | 1 | 12 | 11 | 137 | 6200 | - |
| A07 Toy Showroom | 2 | 11 | 11 | 132 | 7762 | - |
| A08 Assembly Hall | 2 | 8 | 8 | 146 | 6200 | - |
| A09 Packaging Hall | 2 | 8 | 8 | 157 | 7500 | - |
| A10 Main Warehouse | 2 | 10 | 9 | 213 | 12714 | - |
| A11 Toy Testing Arena | 2 | 10 | 10 | 123 | 6316 | - |
| A12 Maintenance Workshop | 2 | 12 | 12 | 136 | 9950 | - |
| A13 Power Station | 3 | 9 | 9 | 147 | 8090 | - |
| A14 Pipe Network | 3 | 10 | 9 | 154 | 10820 | - |
| A15 Water Treatment Facility | 3 | 10 | 9 | 158 | 9850 | - |
| A16 Flooded Tunnels | 3 | 10 | 8 | 146 | 7880 | - |
| A17 Cargo Elevator | 3 | 9 | 8 | 87 | 3546 | dark read; see limitations |
| A18 Underground Storage | 3 | 10 | 9 | 176 | 10220 | - |
| A19 Research Wing | 4 | 12 | 10 | 149 | 7490 | - |
| A20 Experiment Chambers | 4 | 12 | 12 | 153 | 8900 | - |
| A21 Medical Section | 4 | 12 | 11 | 146 | 6900 | - |
| A22 Memory Archive | 4 | 10 | 9 | 168 | 13700 | - |
| A23 Security Control Center | 4 | 12 | 11 | 131 | 6000 | - |
| A24 The Core | 4 | 11 | 11 | 158 | 11500 | - |
| C01–C23 corridors | 1–4 | 1–5 each | 1–4 | 35–73 | 640–1780 | C07, C19: 0 props (tight, camera + doors cover the passage) |
| ELEV / PELEV | 3 | 4 / 0 | 4 / 0 | 48 / 33 | 700 / 574 | PELEV: 0 props (too narrow) |
| S01 Office Storage Room | 1 | 6 | 5 | 48 | 1720 | - |
| S02 Warehouse Vault | 2 | 6 | 6 | 48 | 1560 | - |
| S03 Tunnel Shrine | 3 | 6 | 6 | 50 | 1790 | - |
| S04 Research File Room | 4 | 7 | 6 | 51 | 2220 | - |
| S05 Archive Vault | 4 | 5 | 5 | 51 | 2020 | - |
| S06 Core Alcove | 4 | 4 | 4 | 48 | 1680 | - |

(Mesh and triangle numbers are from `godot_room_audit.json`; prop and collider counts are from the saved scene files and match the build log: 329 props, 307 prop colliders.)

## 7. Visual improvements already applied on 2026-12-25 (still active)

- Lighting: chapter-mood fill +12% energy, cool rim/back light per room, shadow-casting light cap 4 per room, emergency red accent in corridors/secret rooms/chapter 3-4.
- Environment: SSAO on (radius 1.0, intensity 0.9), contrast 1.08, low glow (bloom 0.02), fog reduced, ACES tonemap; SSR/SDFGI/volumetric fog stay off (mobile).
- Materials: 26 of 53 materials tweaked in `polish_materials.gd` (metals, glass, water, rust, wood, emissives, concrete).
- Optimization: visibility-range culling on every mesh, occlusion culling on, ETC2/ASTC texture compression, anisotropic level 2, reflection probes (box projection, interior, once), DOF camera attributes.

## 8. Runtime measurements (rendered, mobile renderer, lavapipe software Vulkan)

Script: `Scripts/Editor/measure_world.gd`; output: `Documentation/godot_world_perf.json`. These are real in-engine measurements on software Vulkan, not estimates. Frame rate is NOT measured (software renderer).

| Scene | Load ms | Draw calls | Primitives | Meshes | Tris | Lights / shadowed |
|---|---|---|---|---|---|---|
| A05 Main Reception | 229.3 | 132 | 20144 | 114 | 5042 | 9 / 4 |
| A17 Cargo Elevator | 81.5 | 107 | 13678 | 87 | 3546 | 10 / 4 |
| A24 The Core | 242.9 | 202 | 32830 | 158 | 11412 | 11 / 4 |
| C07 Showroom Corridor | 32.4 | 43 | 1470 | 35 | 838 | 6 / 1 |
| Chapter 1 The Arrival | 619.0 | 153 | 46536 | 1002 | 54044 | 95 / 31 |
| Chapter 2 The Playground | 635.5 | 579 | 141226 | 1184 | 61228 | 94 / 30 |
| Chapter 3 The Descent | 830.1 | 523 | 118524 | 1297 | 64932 | 118 / 33 |
| Chapter 4 The Forgotten Truth | 873.9 | 507 | 108364 | 1291 | 70238 | 111 / 32 |

Draw calls in the chapter scenes are lower than the mesh totals because of visibility range + frustum culling (the chapter camera only sees part of the chapter).

## 9. Validation results

Command: Godot 4.3 headless, `res://Scripts/Editor/validate_project.gd`. Result: PASS (`Documentation/godot_validation_report.json`).

- Areas 24/24, corridors 24/24, secret rooms 6/6, chapters 4/4, rooms loaded 54/54, portals 53/53, puzzles 8/8, hidden documents 6/6.
- Mesh instances 4774, surfaces 7245, triangles 250442, lights 418 (126 shadowed), collision shapes 1551.
- Missing GLB/collision 0, missing collision shapes 0, missing material overrides 0, unknown material names none.

## 10. Rendering results

- Software Vulkan (mesa lavapipe ICD + xvfb) renders the Mobile renderer at 1280x720. 10 screenshots re-rendered from the final scenes and saved to `Documentation/Screenshots/`:
  ch01_a05_main_reception, ch01_a03_security_checkpoint, ch01_s01_office_storage, ch02_a07_toy_showroom, ch02_a11_toy_testing_arena, ch03_a15_water_treatment, ch03_a17_cargo_elevator, ch02_c07_showroom_corridor, ch04_a21_medical_section, ch04_a24_the_core.
- Hardware GPU rendering on the T4 was NOT achieved: the NVIDIA Vulkan driver in the Colab runtime did not expose VK_KHR_surface under xvfb. Documented limitation, not faked.
- LightmapGI baking: not done. Godot 4.3 only runs the LightmapGI bake inside the editor (no headless/CLI bake path), and the project uses a mobile realtime light setup with a 4-shadow cap. Documented as pending.

## 11. Android export

- Toolchain installed on the T4 session: Android command-line tools, platform-tools, platforms;android-34, build-tools;34.0.0, JDK 21, Godot 4.3 export templates, generated debug keystore. Editor settings: Java SDK path, Android SDK path, debug keystore.
- NEW APK exported after the prop pass: `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_props_final.apk` — 49 MB, Android ARM64 (arm64-v8a), debug signed, SHA-256 `f4c937d01b568d8afe235309c7abcf0207928b5cc79a738bfd2c4c5f1a36cad9`. Verified with apksigner (Signer #1 CN=Android Debug) and unzip (lib/arm64-v8a/libgodot_android.so, assets, classes.dex).
- Previous APKs unchanged: THE_FORGOTTEN.apk, THE_FORGOTTEN_world_debug.apk, THE_FORGOTTEN_world_final.apk.
- Note: exported with Godot 4.3 templates (project target 4.8); not tested on a physical device.

## 12. Remaining issues / not done

- Physical Android device test (frame rate, touch, thermals): no device available.
- Hardware GPU render on T4 (Vulkan surface limit) and LightmapGI bake (editor-only): documented above.
- Godot 4.8 exact binary: not publicly released; validated under 4.3 only.
- Three very small spaces have no props: C07, C19, PELEV (footprint + camera cover the whole passage).
- Blender not installed on the T4 runtime: no new geometry was made; the prop pass uses the existing 92-asset library.
- A03, A17 and other chapter 3 areas read dark in software screenshots; real device brightness check is still pending.

## 13. Local master sync verification

- Local master: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/`.
- Synced after the prop pass (SHA-256 verified tarball `a50311a9fc4da5ff3a9e7301326945c5cdc3dd32143974f449b24d05269b60e7`) and after the measurement/APK stage (`1542cef05734fb899c02b036844711a8043dd9216dbe5d1053d6d18032aa649b`).
- New APK downloaded to local master with SHA-256 `f4c937d01b568d8afe235309c7abcf0207928b5cc79a738bfd2c4c5f1a36cad9` (matches T4).
- Checkpoints (all preserved):
  - `backups/checkpoints/checkpoint_final_with_apk_2026-12-25.tar.gz` (previous state, 46548d7f...)
  - `backups/checkpoints/checkpoint_props_pass_2026-12-26.tar.gz` (prop pass, SHA-256 455eb598211f424ed93c3e20d3d444ed14742a95b1d3dd92df34704405dc1db0, gzip test PASS)
  - Final checkpoint of this pass: see section 15.

## 14. Godot project documentation updates

- README.md: added the prop pass summary and the new APK entry.
- New editor scripts: `audit_rooms.gd` (room + prop inventory audit), `probe_props.gd` (prop material resolution), `measure_world.gd` (runtime measurement).
- JSON artefacts in `godot/THE_FORGOTTEN/Documentation/`: `godot_room_audit.json`, `godot_validation_report.json`, `godot_world_perf.json`.

## 15. Final checkpoint and T4 shutdown

- Final checkpoint: `backups/checkpoints/checkpoint_final_props_world_2026-12-26.tar.gz` — SHA-256 `f3d55befb2cbac63c6fd658f71449e2c043279e2fa77b6d89b999c0d62b577c2`, 201 MB, gzip integrity PASS, 2605 entries. Sidecar file `checkpoint_final_props_world_2026-12-26.tar.gz.sha256` written.
- Local master verification: tar archive readable, 329 prop objects in the scene files, new APK hash matches T4. A local Godot binary is not installed in the local workspace, so the last Godot validation run was on the T4 session (PASS) against exactly the synced files (SHA-256 verified tarball).
- T4 session tf_godot_t4 stopped after the local sync and verification succeeded (colab sessions: no active sessions).
