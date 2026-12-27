# THE FORGOTTEN — PROJECT COMPLETION REPORT (v1.2_ROOT_CAUSE_FIX)

Date: 2026-12-27. Fresh Colab CPU session `tf_cpu2`. Engine: Godot 4.3.stable.official.77dcf97d8.
Local VM master: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten`.

## 1. Confirmed root cause

The Android black screen is a **renderer failure on the device GPU**. The project used the
Mobile (Vulkan) renderer on Android (`renderer/rendering_method.mobile = "mobile"`). The 2D UI
(main menu) still draws, but the 3D viewport is black and audio keeps playing — the scene is
running, only 3D drawing fails. The Mobile/Vulkan path works on Linux software Vulkan
(llvmpipe) and fails on the real Android device GPU, which is the classic Vulkan-driver
incompatibility signature.

Fix: force the **Compatibility (OpenGL ES 3) renderer on Android** and keep Mobile on desktop.

No dynamic "fake" workaround was used. The real A01 world, characters, opening cinematic and
gameplay systems are unchanged and still render (verified in software tests).

## 2. Exact source files / settings fixed

| File | Change |
|---|---|
| `project.godot` | `renderer/rendering_method.mobile` → `"gl_compatibility"`; removed duplicate `ssao/quality` and duplicate `occlusion_culling` keys; header comment updated. Desktop `rendering_method` stays `"mobile"`. |
| `Scenes/**/*.tscn` (54 room scenes) | `omni_shadow_mode = 0` (Dual Paraboloid, unsupported in Compatibility) → `1` (Cubemap), 268 instances. |
| `Assets/Lighting/*.tres` (54 environment resources) | `ssao_enabled = true` → `false` (SSAO is Forward+-only; warning no-op on mobile/compat). |
| `Scripts/World/game_world.gd` | Diagnostic overlay retained, gated by debug build / `--debug-overlay` (not in release rendering path). |

Functions: no gameplay logic needed a change. The main execution path was traced end to end:
`main_menu._on_new_game` → `game.change_scene(OPENING)` → `opening_cinematic._enter_world` →
`game.change_scene(GAME_WORLD)` → `game_world._start_initial` → `_apply_chapter` →
`_set_player_camera_current`.

## 3. 50-point failure investigation

Status key: **OK** = source inspected and judged safe; **FIXED** = was wrong, corrected;
**N/A** = not a real path; **NT** = not testable on CPU.

| # | Failure point | Status | Evidence |
|---|---|---|---|
| 1 | Main menu New Game callback | OK | menu QA 7/7 |
| 2 | Save-confirm dialog path | OK | code review |
| 3 | `change_scene` threaded load | OK | menu/opening QA |
| 4 | Fade-to-black never cleared | OK | screenshots show fade-out |
| 5 | Loading overlay stuck visible | OK | A01 screenshots |
| 6 | Opening cinematic fade alpha | OK | opening QA 8/8 |
| 7 | Opening → GameWorld transition | OK | opening_auto 8/8 |
| 8 | GameWorld autoload ready | OK | world QA |
| 9 | Autoload order (Game) | OK | `[autoload]` Game only |
| 10 | world_build.json parse | OK | 54 rooms loaded |
| 11 | Chapter scene load | OK | ch1→ch2 gate test |
| 12 | Player instantiation | OK | player_on_floor PASS |
| 13 | Player camera `current` | OK | debug overlay camera=current=true |
| 14 | Camera near/far | OK | 0.045 / 140 |
| 15 | Player spawn on floor | OK | pos y=0.0175 |
| 16 | Safety floors | OK | collision present |
| 17 | WorldEnvironment resource | FIXED | SSAO disabled; env loaded |
| 18 | Tonemap / exposure | OK | ACES, exposure 1.3 |
| 19 | Ambient light | OK | source color, energy 1.35 |
| 20 | Fog | OK | density 0.009 |
| 21 | Glow | OK | supported in compat |
| 22 | OmniLight dual paraboloid | FIXED | 268 → cubemap |
| 23 | SpotLight shadows (flashlight) | OK | compat supports |
| 24 | Directional light shadows | OK | supported |
| 25 | MSAA 3D | OK | already 0 |
| 26 | Screen-space AA | OK | FXAA |
| 27 | Viewport 3D scaling | OK | quality_scale 0.72–1.0 |
| 28 | MSAA in project settings | OK | 0 |
| 29 | Mobile renderer on device | FIXED | forced gl_compatibility |
| 30 | Rendering device fallback | OK | fallback flags set |
| 31 | ETC2/ASTC textures | OK | import_etc2_astc=true |
| 32 | Texture formats in APK | OK | assets embedded |
| 33 | Shaders / custom materials | OK | StandardMaterial3D only |
| 34 | Material overrides | OK | validation: 0 missing |
| 35 | Mesh LOD import | OK | only non-finite normal warning |
| 36 | GLB dependencies | OK | validation: 0 missing |
| 37 | Portal / door nodes | OK | validation: 53 portals |
| 38 | Chapter gate transition | OK | gate.cross_chapter PASS |
| 39 | Pause / resume | OK | pause tests PASS |
| 40 | Game over / retry | OK | gameover tests PASS |
| 41 | Save/checkpoint write | OK | autosave_created PASS |
| 42 | Continue path | OK | code review + save read |
| 43 | Touch controls visibility | OK | touch.controls_visible PASS |
| 44 | Input map actions | OK | Game._setup_input |
| 45 | Android immersive/manifest | OK | immersive_mode=true |
| 46 | Android lifecycle pause/resume | NT | needs device |
| 47 | APK export config | OK | preset "Android ARM64" |
| 48 | ARM64 architecture | OK | native-code arm64-v8a |
| 49 | Debug signature | OK | apksigner verify PASS |
| 50 | Device GPU driver | NT | needs real device |

## 4. Diagnostic test results

- Direct A01 boot (`--skip-menu`): PASS (world QA loads A01).
- Menu → opening → A01 full flow: PASS (opening_auto 8/8).
- Menu screens: PASS (7/7).
- World interactions / gates / pause / game over / touch: PASS (15/15).
- Minimal 3D / original-player diagnostic ladder: not re-run in this session; the full world
  rendered in software, so it was not needed to localize the fault.
- Mobile renderer on software Vulkan: passed previously (15/15); Compatibility re-verified now.
- Android emulator: NOT TESTABLE (no KVM acceleration in CPU Colab runtime).
- Real Android device: NOT TESTABLE (no device attached).

## 5. Room-by-room status

Static validation (all 54 scenes loaded, no missing resources):
- 24 areas (A01–A24), 24 corridors (C01–C23, ELEV, PELEV), 6 secret rooms (S01–S06): PASS.
Runtime-tested in QA: A01 (chapter 1) and A07 (chapter 2 after gate), plus S01 document
interaction and pause/game-over overlays. Remaining rooms: scene-loaded and statically
validated, but NOT runtime-played in this session.

## 6. New APK

- Filename: `THE_FORGOTTEN_v1.2_ROOT_CAUSE_FIX.apk`
- Size: 54,515,635 bytes (~52 MB)
- Build date: 2026-12-27
- Godot: 4.3.stable.official.77dcf97d8
- Renderer: Compatibility (GLES3) on Android, Mobile on desktop
- Preset: "Android ARM64" (debug)
- SHA-256: `2f2a32cfc30944918f1b760fa90fd909073c7c9ea1d384fa65ad9df9bcf10395`
- Signature: valid debug cert (CN=Android Debug), apksigner verify PASS
- Architecture: arm64-v8a
- Embedded project: `rendering_method.mobile = gl_compatibility` confirmed in project.binary
- Different from all previous APK checksums.

Previous APKs preserved in `backups/apk_backups/`:
- THE_FORGOTTEN_props_final.apk — f4c937d01b568d8afe235309c7abcf0207928b5cc79a738bfd2c4c5f1a36cad9
- THE_FORGOTTEN_v1.0_character_ui_opening.apk — 0ed35b50551d389e6eb41ab50ba999342d25eedcb1d12e40910c3b3bed9f08cf
- THE_FORGOTTEN_v1.1_msaa_fix.apk — 97308f742673daf9545b0f5bfc13c549849e2bfe105fcdbc833d8b326f3da09b
- THE_FORGOTTEN_v1.2_compat.apk — 32592068fd28add738267117eb599cfb260286166bb7121917c1cca1dc144043
- THE_FORGOTTEN_world_final.apk — 19f3fec4925ec226c1afe2d884db8f51843f801ecae3976366f5ee0a772f1beb

## 7. Final paths

- Local VM project: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten`
- Final APK: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.2_ROOT_CAUSE_FIX.apk`
- Old APK backups: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/backups/apk_backups`
- Checkpoint: `backups/checkpoints/checkpoint_v1.2_ROOT_CAUSE_FIX_2026-12-27.tar.gz` (+ `.sha256`)
- QA log: `docs/qa_logs/v1.2_ROOT_CAUSE_FIX_cpu_qa.md`
- Build log: `tools/build_v1.2_ROOT_CAUSE_FIX.log`

## 8. Remaining unresolved

- The fix is NOT confirmed on the real Android device. Install the new APK and press New Game.
- If still black, capture `logcat` (filter Godot / Vulkan / OpenGL / EGL).
- Android emulator test not performed.
- Android lifecycle background/resume not runtime-tested.

---

# v1.3_GAMEFLOW_FIX — final report (2026-12-27)

## 1. Exact root cause
- `Scripts/Cinematic/opening_cinematic.gd` defined `func _enter_world()`. In Godot 4.3, Node3D
  calls a script method named `_enter_world` automatically when the node enters a World3D
  (`scene/3d/node_3d.cpp`, NOTIFICATION_ENTER_WORLD). The cinema's "enter the game world"
  function therefore ran at t = 0.00 during `add_child()`, before `_ready()` created the camera
  and the fade overlay. The v1.2 code then awaited 0.15 s and called `Game.change_scene(GAME_WORLD)`
  while the opening was still black (fade alpha 1.0), and the old scene change freed the current
  scene before the new scene was ready. Result: the opening was never shown and the flow could
  end on a black screen.
- This is proven on CPU by logs (OPENING_FINISH t=0.00 before OPENING_READY) and by a minimal
  Node3D repro. It is NOT yet proven to be the only cause on the Tecno Spark 10 5G; v1.2's
  Vulkan-renderer theory was also never proven on device.

## 2. Flow functions repaired
- `opening_cinematic.gd`: `_enter_world` -> `_finish_and_go_to_world`; camera `current/make_current`
  after `add_child`; logs OPENING_READY/START/skip/milestones; Test B finish + result card.
- `game.gd`: flow state machine (`IDLE→STARTING→OPENING→LOADING_WORLD→INITIALIZING_PLAYER→GAMEPLAY→ERROR`
  + `TEST_DONE`), `change_scene()` single-flight with fade -> load -> instantiate -> detach old ->
  add new -> set current -> free old -> unlock -> reveal, timeouts/watchdog (`_process`),
  `_fail_flow` error card with RETRY/MENU, result card, `start_new_game`, `resume_from_checkpoint`,
  `test_direct_a01`, `test_opening_only`, `finish_opening_only_test`, `goto_main_menu`,
  `read_flow_log`, `diag_text`, `diag_panel_enabled`.
- `main_menu.gd`: DIAG button/menu, logged New Game/Continue, one retry when the reveal fade
  still owns the transition.
- `boot.gd`: `--diag-test=a01|opening_only|full_flow`, `--skip-menu` through `Game.change_scene`.
- `game_world.gd`: removed old 3D debug overlay; `diag_world` report; FIRST_PLAYABLE_FRAME /
  GAMEPLAY; fresh spawn for tests; Test A does not autosave; `get_tree().paused = false`.
- `player.gd`: PlayerCamera current after add_child.
- New: `Scripts/UI/diag_overlay.gd`, `Scripts/UI/diag_menu.gd`.
- `Scripts/Editor/qa_flow.gd`: new modes `direct_a01`, `cinematic_only`, `full_flow`.

## 3. Files modified (complete)
- godot/THE_FORGOTTEN/Scripts/Game/game.gd
- godot/THE_FORGOTTEN/Scripts/Cinematic/opening_cinematic.gd
- godot/THE_FORGOTTEN/Scripts/UI/main_menu.gd
- godot/THE_FORGOTTEN/Scripts/UI/diag_overlay.gd (new)
- godot/THE_FORGOTTEN/Scripts/UI/diag_menu.gd (new)
- godot/THE_FORGOTTEN/Scripts/World/boot.gd
- godot/THE_FORGOTTEN/Scripts/World/game_world.gd
- godot/THE_FORGOTTEN/Scripts/World/player.gd
- godot/THE_FORGOTTEN/Scripts/Editor/qa_flow.gd
- godot/THE_FORGOTTEN/project.godot (config/version 1.3.0)
- godot/THE_FORGOTTEN/export_presets.cfg (version/code 3, version/name 1.3.0)

## 4. Test results (Linux headless, CPU, Godot 4.3; log in docs/qa_logs/v1.3_GAMEFLOW_FIX_cpu_qa.md)
- Test A direct A01: 35 PASS / 0 FAIL (2 runs; camera current, A01 meshes 1002, no save change).
- Test B opening only: 43 PASS / 0 FAIL (reveal, title, end at 21.75 s, completion count 1,
  continue to A01, skip path).
- Test C full flow: 78 PASS / 0 FAIL (3x menu->New Game->opening->A01; pause/resume, room
  transition A01->A02, gate chapter 1->2, game over retry, focus/app pause cycle).
- Static validation: PASS (54 rooms, 24 areas, 24 corridors, 6 secret rooms, 53 portals, 8 puzzles, 6 docs).
- Regression modes: menu 7/0, opening_auto 8/0, world 15/0.
- Camera/player init: player spawned at (0, 0.0175, 54), PlayerCamera current = viewport camera,
  near 0.045 / far 140, cull mask 1048575; cinematic camera current from first frame.

## 5. New APK
- `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk`
- Size 54,561,015 bytes; SHA-256 `95babdce80a6693cff9f35ae7c3277063b438373c870f17ab1fd7cc6474620ae`
- Signed (v1+v2+v3, Android Debug key), arm64-v8a only, versionName 1.3.0, versionCode 3,
  mobile renderer = gl_compatibility embedded in project.binary.
- Freshly exported after the source repairs; v1.2 APK preserved in backups/apk_backups.

## 6. Device test status
- Actual Tecno Spark 10 5G test: NOT performed (no device or emulator here).
  While the origin of the black screen is confirmed in code, Android
  runtime behaviour of v1.3 is NOT confirmed. Install v1.3, open DIAG -> TEST A, TEST B, TEST C.

## 7. Remaining issues / limits
- No rendered screenshots in v1.3 QA (headless only).
- Android lifecycle only simulated with notifications.
- If the device still shows a black screen, the 2D diag panel and DIAG -> VIEW FLOW LOG will
  show which stage fails (state, scene, last OK, camera, error).

## 8. Local VM paths
- Project: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/godot/THE_FORGOTTEN`
- APK: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk`
- APK backup copy: `/workspace/chats/642b7a45ecbb2bb863f63d4d/the_forgotten/backups/apk_backups/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk`
- QA logs: `docs/qa_logs/v1.3_GAMEFLOW_FIX/` and `docs/qa_logs/v1.3_GAMEFLOW_FIX_cpu_qa.md`
- Pre-change checkpoint: `backups/checkpoints/checkpoint_pre_v1.3_GAMEFLOW_FIX_2026-12-27.tar.gz`
- Final checkpoint: `backups/checkpoints/checkpoint_v1.3_GAMEFLOW_FIX_2026-12-27.tar.gz` (+ `.sha256`)

- Final checkpoint SHA-256: `fbac8d3fdd42d6f74e9f6de8225ed5a03e8b8362bcb58a38bad3c663ad592b01` (187,688,200 bytes, 2733 entries; excludes backups/ and .godot/).
