# THE FORGOTTEN — Character, First-Person POV, Opening Cinematic & UI Report

Date: 2026-12-26
Project: `godot/THE_FORGOTTEN/` (local master). Engine used for import, QA, rendering and export: **Godot 4.3 stable**. The project file still declares the target feature `4.8`; a public Godot 4.8 binary was not available.
QA host: Colab T4 runtime `tf_w2`, rendering with **software Vulkan (llvmpipe under xvfb)**, 1280×720. No hardware GPU rendering and no Android device were available.

## 1. What was added

All existing rooms, chapters, portals, puzzles, props, documents and older APKs were preserved. No original room scene was edited. New content is additive:

- **Original protagonist (Blender-generated)**: `Assets/Characters/Protagonist/protagonist.glb` (2.4 MB, 155 parts, 13,862 vertices, 27,180 triangles, 19 materials, 8 textures, 9 actions: Idle, Walk, Run, Crouch, Turn, LookAround, Interact, DoorOpen, Flashlight) and `fp_arms.glb` (885 KB, 61 parts, 5,274 vertices, 10,368 triangles, 5 actions: FP_Idle, FP_Walk, FP_Run, FP_Interact, FP_Flashlight). Built by `tools/build_protagonist.py`.
- **First-person controller**: `Scripts/World/player.gd` — CharacterBody3D capsule, camera at eye height, generated first-person arms, flashlight SpotLight with battery drain, walk/sprint/crouch, smoothing, head bob, landing dip, footstep events, touch move/sprint input.
- **Opening cinematic**: `Scripts/Cinematic/opening_cinematic.gd` + `Scenes/Cinematic/OpeningCinematic.tscn` — a new dedicated NOVA TOYS exterior set built from primitives plus existing prop scenes (`SM_car`, `SM_tree`, `SM_barrel`, `SM_crate`, `SM_cardboard_box`). 21.75 s sequence: reveal from black, approach, protagonist walks to the staff entrance and opens the door, fade to black, title card "THE FORGOTTEN — CHAPTER I: THE ARRIVAL", then transition into the playable world at A01. Has letterbox, location tag, SKIP button, skip on title-card tap, practical lights with flicker, moon, fog, dust particles, ambience and entrance hum. `qa_freeze_at()` / `qa_resume_free()` are QA-only helpers.
- **Main menu**: `Scenes/UI/MainMenu.tscn` + `Scripts/UI/main_menu.gd` — real opening-set backdrop (`Assets/UI/menu_backdrop.png`), animated logo, fog/dust atmosphere, New Game (with erase-checkpoint confirm when a save exists), Continue (disabled without a save, shows checkpoint info), Settings, Credits, Exit (with confirm). Flags: `--menu-settings`, `--menu-credits`, `--qa-auto-new`, `--skip-menu`.
- **Game world controller**: `Scripts/World/game_world.gd` + `Scenes/Game/GameWorld.tscn` — loads the four existing chapter scenes, places the player, creates three physical cross-chapter doors (`GATE_1_2`, `GATE_2_3`, `GATE_3_4`), exposes 6 hidden documents and 8 clue-board inspectables (inspect/record only; original puzzle setups are untouched), room detection, checkpoint autosave, pause/reader/chapter-intro/game-over blocking, fall recovery. **Safety floors**: neutral `BoxShape3D` floor colliders are created at runtime for each room footprint (from `Settings/world_build.json` bounds) so the physics character cannot fall through gaps in the legacy decorative collision meshes. No room file was changed.
- **HUD**: `Scripts/UI/hud.gd` — area/objective, torch + battery, documents counter, interaction prompt, crosshair, chapter intro card, document/clue reader, game-over screen, toast notifications, brightness overlay.
- **Pause menu**: `Scripts/UI/pause_menu.gd` — Resume, Settings, Restart Checkpoint (confirm), Main Menu (confirm); pauses the tree.
- **Settings**: `Scripts/UI/settings_panel.gd` — master/music/SFX volume, brightness, graphics quality, motion, touch UI mode. Values are applied immediately and saved to `user://settings.cfg`.
- **Touch controls**: `Scripts/UI/touch_controls.gd` — virtual joystick, drag-to-look pad, round USE / LAMP / RUN / LOW buttons; shown only when touch UI is active. `--touch-ui` forces it.
- **Confirm dialog**: `Scripts/UI/confirm_dialog.gd`; **theme kit**: `Scripts/UI/ui_kit.gd`.
- **Autoload**: `Scripts/Game/game.gd` — settings, save file (`user://save_game.json`), audio buses/cache/pool, input map, fades/loading overlay, chapter metadata, area names, scene changes. `project.godot`: main scene `Scenes/Boot/Boot.tscn`, autoload `Game`, version `1.0.0`, `run/max_fps=60`.
- **Boot flow**: `Scripts/World/boot.gd` opens the main menu (or `GameWorld` directly with `--skip-menu`).
- **Original audio**: 23 OGG files in `Assets/Audio/` generated procedurally by `tools/make_audio.py`, with `LICENSE.txt`.
- **Fonts**: Cinzel and Barlow Condensed (Regular / Medium / SemiBold) with SIL OFL license texts in `Assets/UI/Fonts/`.

## 2. Automated QA results

Driver: `Scripts/Editor/qa_flow.gd` (runs real scenes under xvfb + software Vulkan). Logs are in `Documentation/qa_logs/`.

| Mode | Result | Checks covered |
|---|---|---|
| `menu` | **7 / 7 PASS** | MainMenu loads; Continue disabled with no save; backdrop texture is the real opening render; Settings opens; Credits opens; New Game enters `OpeningCinematic`; opening is playing |
| `opening_auto` | **8 / 8 PASS** | Opening scene loads; accelerated ending (`--skip-cine`) enters `GameWorld` through `_enter_world`; chapter 1 / A01 state; not game over; player on floor (y ≈ 0.0175); stays alive after 20 frames; A01 autosave created; HUD and player nodes exist |
| `world` | **15 / 15 PASS** | World loads; chapter 1 state with 4 interactables; player on floor; forward movement; crouch toggle; flashlight toggle; document reader (`DOC_S01`, reader overlay open/closed); gate aim + cross-chapter transition (chapter 1 C06 → chapter 2 A07, save saved at A07); pause opens; settings opens inside pause; pause closes; game over opens; retry recovers with controls active; touch overlay visible when touch UI is enabled |

Total: **30 PASS, 0 FAIL**. `Documentation/qa_logs/qa_world.log` also shows the save/checkpoint path moving to chapter 2. Import log (`import4.log`) contains no script or parse errors. Project validator (`validate_project.gd`):

`[GODOT_VALIDATE] PASS` — 54/54 rooms, 24 areas, 24 corridors, 6 secret rooms, 53 portals, 4774 mesh instances, 250,442 triangles, 1551 collision shapes, 418 lights (126 shadowed), 0 missing GLB/collision/material.

### Bug found and fixed during QA
- Player fell through the A01 spawn because the legacy area meshes have only partial collision geometry. Added runtime safety floor colliders per room in `game_world.gd` (see §1). After the fix, A01, C06/A07 and retry positions all hold the player at floor height.

### Not yet verified (honest gaps)
- **No Android device test.** The new APK was not installed or launched on a phone/tablet; touch controls were checked only for visibility on desktop rendering, not with real multi-touch input.
- **No hardware GPU rendering.** All visuals, screenshots and QA ran on software Vulkan (llvmpipe). Frame rate and thermals on a real T4/Adreno device are not measured.
- **Opening full real-time playback not watched end to end.** Stills were rendered at fixed times (5.2 s, 8.6 s, 11.6 s, 14.2 s, 19.2 s) and the ending was exercised with `--skip-cine`; the 21.75 s real-time run was not played through in one session.
- Only `GATE_1_2` was clicked in automation. `GATE_2_3` and `GATE_3_4` share the same code and data path but were not separately triggered. Only one of six documents (`DOC_S01`) was collected; the other documents and the 8 clue-board inspectables were not individually opened in QA.
- Main-menu **Continue with an existing save**, credits scrolling, confirm dialogs (erase checkpoint, restart, main menu), the full Settings slider/option interactions and the automatic chapter intro timeout were not all exercised end to end. Settings persistence and pause/reader overlays were exercised in code paths shown above.
- Import/export used Godot 4.3 stable; Godot 4.8 itself was not available to test.

## 3. Screenshots (real renders, 1280×720, software Vulkan)

All in `godot/THE_FORGOTTEN/Documentation/Screenshots/`:

- Menu / UI: `prod_ui_01_main_menu.png`, `prod_ui_02_settings.png`, `prod_ui_03_credits.png`, `prod_ui_04_opening.png`
- Opening cinematic stills: `prod_menu_backdrop.png`, `prod_cine_01_reveal.png`, `prod_cine_02_push_in.png`, `prod_cine_03_protagonist.png`, `prod_cine_04_entrance.png`, `prod_cine_05_title_card.png`
- Gameplay / world: `prod_world_01_a01_start.png`, `prod_flow_a01_from_opening.png`, `prod_world_02_reader_document.png`, `prod_world_03_gate_ch1.png`, `prod_world_04_chapter_after_gate.png`, `prod_world_05_pause.png`, `prod_world_06_pause_settings.png`, `prod_world_07_game_over.png`, `prod_world_08_touch_controls.png`

## 4. Android build

- APK: `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.0_character_ui_opening.apk`
- Size: 54,515,635 bytes (about 52 MB); SHA-256: `0ed35b50551d389e6eb41ab50ba999342d25eedcb1d12e40910c3b3bed9f08cf` (sidecar `.sha256` next to the APK).
- Package: `com.theforgotten.game`; versionCode 1, versionName 0.1.0 (value from the existing export preset; project version is 1.0.0); minSdk 21, targetSdk/compileSdk 34; debug-signed; contains `lib/arm64-v8a/libgodot_android.so` and `libc++_shared.so`.
- `apksigner verify --verbose`: verified with v1 (JAR), v2 and v3 schemes.
- Export mode: `godot --headless --path . --export-debug "Android ARM64" …` with Godot 4.3 templates. Log: `Documentation/qa_logs/export.log`.
- Earlier APKs (`THE_FORGOTTEN_props_final.apk`, `THE_FORGOTTEN_world_final.apk`) are preserved in the same folder.

**This APK is debug-signed and untested on a physical Android device.** Treat it as a QA build, not a store-ready release.

## 5. Checkpoint

Local checkpoint: `backups/checkpoints/checkpoint_character_pov_ui_opening_2026-12-26.tar.gz` (250 MB, SHA-256 `10f1d02679b8f3d5f794848873ea6806a17872a6a49d3837e265dcf825a26d24`, sidecar `.sha256` next to it). It contains the complete `the_forgotten/` source tree, this APK, all earlier APKs, reports, QA logs and screenshots. It excludes only `.godot` (rebuildable cache) and the `backups/checkpoints/` folder itself; earlier checkpoints remain in place.
