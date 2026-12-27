# PROJECT PROGRESS — THE FORGOTTEN

## Latest stage: v1.2_ROOT_CAUSE_FIX (fresh CPU session, 2026-12-27)

| Phase | Status | Notes |
|---|---|---|
| 0 — Fresh CPU session + recovery | DONE | New Colab CPU session `tf_cpu2`; project restored from local VM master; working checkpoint existed. |
| 1 — Old APK backup + cleanup | DONE | 5 old APKs copied to `backups/apk_backups/` with SHA-256 list; old APKs removed from active `builds/android/`. |
| 2 — Complete source audit | DONE | Main menu, game autoload, opening cinematic, game world, player, QA, export presets, lighting resources audited. |
| 3 — Controlled diagnostic testing | PARTIAL | Software-renderer QA (menu/world/opening) PASS. Minimal-scene and real-device diagnostics NOT TESTABLE here. |
| 4 — Source repair | DONE | See `PROJECT_COMPLETION_REPORT.md`. |
| 5 — Rebuild from repaired source | DONE | `THE_FORGOTTEN_v1.2_ROOT_CAUSE_FIX.apk` freshly exported. |
| 6 — Verify new APK | DONE | Signed, arm64-v8a, embedded project shows gl_compatibility, checksum recorded. |
| 7 — Stability testing | PARTIAL | Automated flow tests PASS; device-only tests NOT TESTABLE. |
| 8 — CPU completion gate | DONE | Reports, logs, checkpoint, checksums saved. |
| 9 — GPU stage | NOT NEEDED | No GPU-only task remains. |
| 10 — Continuous local VM save | DONE | Source, APK, QA evidence, logs, checkpoint saved locally. |
| 11 — Final delivery | DONE | Final report generated. |

## Confirmed root cause (evidence-based)
- On Android, Godot's Mobile (Vulkan) renderer fails to draw the 3D viewport on the
  target device's GPU (black 3D, 2D UI still visible). The project now forces the
  Compatibility (OpenGL ES 3) renderer on Android via
  `renderer/rendering_method.mobile = "gl_compatibility"`.
- Supporting fixes required for Compatibility: OmniLight3D shadow mode changed from
  Dual Paraboloid (unsupported in Compatibility) to Cubemap in all 54 room scenes;
  SSAO disabled in all 54 environment resources.
- Desktop keeps the Mobile renderer.

## New APK
- File: `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.2_ROOT_CAUSE_FIX.apk`
- Size: 54,515,635 bytes
- SHA-256: `2f2a32cfc30944918f1b760fa90fd909073c7c9ea1d384fa65ad9df9bcf10395`
- Preset: "Android ARM64" (debug), Godot 4.3 stable, arm64-v8a.

## Remaining unverified
- Real Android device test (Tecno) — must be done by the user.
- Android emulator test — not practical on the CPU runtime.

---

# v1.3_GAMEFLOW_FIX (2026-12-27) — game flow repair after v1.2 device failure

| Phase | Status | Note |
|---|---|---|
| 1 — Restore + protect project | DONE | Pre-change checkpoint `checkpoint_pre_v1.3_GAMEFLOW_FIX_2026-12-27.tar.gz`; v1.2 APK backed up. |
| 2 — Stop random graphics fixes | DONE | No renderer/light/MSAA changes in v1.3. Renderer stays gl_compatibility on mobile. |
| 3 — Trace complete flow | DONE | Logged every stage to `user://flow_log.txt`. Found engine callback name collision. |
| 4 — Tests A / B / C | DONE | Launch modes `--diag-test=a01|opening_only|full_flow`, QA modes `direct_a01|cinematic_only|full_flow`. |
| 5 — Repair game flow | DONE | Flow state machine, single-flight change_scene, detach-then-swap-then-free, sync scene load, visible error/result cards. |
| 6 — Camera / world visibility | DONE | Camera current after add_child (cinematic + player); checks logged. |
| 7 — Visible + persistent diagnostics | DONE | 2D diag panel (Layer 110), DIAG menu (Test A/B/C, panel toggle, flow log), `user://flow_log.txt`. |
| 8 — Test repaired source | DONE (CPU) | validate PASS; Test A 35/0, Test B 43/0, Test C 78/0; old modes menu 7/0, opening_auto 8/0, world 15/0. No device test. |
| 9 — New APK | DONE | `THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk` freshly exported; signed; arm64-v8a; versionName 1.3.0. |
| 10 — Local VM save | DONE | Source, APK, logs, docs, checkpoint and checksums saved locally. |
| 11 — Honest report | DONE | See `PROJECT_COMPLETION_REPORT.md`. |

## v1.3 root cause (evidence-based)
- `opening_cinematic.gd` had a function `_enter_world()`. Godot 4.3 `Node3D` calls
  `_enter_world()` on scripts on NOTIFICATION_ENTER_WORLD (scene/3d/node_3d.cpp), so the
  cinematic's "load the game world" function ran at t = 0.00 inside `add_child()`, before
  `_ready()` built the camera. The opening jumped to GameWorld 0.15 s after it started while
  its first frames were still fully black.
- Fix: renamed to `_finish_and_go_to_world()`.
- Also fixed: single-flight `change_scene` with timeout/error card, old scene detached before
  new scene is added (no name collision `@Node3D@NNN`), old scene freed only after the swap,
  direct main-thread scene load (threaded loader gave false "Parse Error: Failed."),
  New Game retry when the menu reveal fade is still running, invalid `cam.disabled` removed.

## v1.3 APK
- File: `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN_v1.3_GAMEFLOW_FIX.apk`
- Size: 54,561,015 bytes
- SHA-256: `95babdce80a6693cff9f35ae7c3277063b438373c870f17ab1fd7cc6474620ae`
- Package com.theforgotten.game, versionCode 3, versionName 1.3.0, arm64-v8a, debug-signed.

## On-device diagnostic use (v1.3 debug APK)
- 2D panel on screen: flow state, scene, last OK step, room, player/camera state, viewport,
  meshes, error, time in state. Toggle from main menu `DIAG` -> panel button (or `diag_panel`
  setting; 0 auto = on in debug, 1 on, 2 off; release builds default off unless `--diag`).
- Main menu `DIAG` -> `TEST A`, `TEST B`, `TEST C`, `VIEW FLOW LOG`, `CLEAR FLOW LOG`.
- Log file: `user://flow_log.txt` (= `/data/user/0/com.theforgotten.game/files/flow_log.txt`
  on Android; readable with `adb shell run-as com.theforgotten.game cat files/flow_log.txt`).

- Checkpoint v1.3 SHA-256: `fbac8d3fdd42d6f74e9f6de8225ed5a03e8b8362bcb58a38bad3c663ad592b01` (187,688,200 bytes).
