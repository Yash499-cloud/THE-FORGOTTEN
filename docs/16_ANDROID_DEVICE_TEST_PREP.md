# THE FORGOTTEN - Android Device-Test Preparation

Generated: 2026-12-23. Data: `exports/unity/unity_android_device_checklist.json`.
**No APK was built and no Android device was tested.** Every device item below is still pending.
No FPS, memory or compatibility claim is made.

## 1. Player and URP settings (checked against `Editor/TheForgottenSetup.cs`)

| Setting | Value | Status |
| --- | --- | --- |
| Unity Editor | 6000.3.10f1 (e35f0c77bd8e) | project file `ProjectSettings/ProjectVersion.txt` |
| Application id | com.novatoy.theforgotten | set in `ConfigurePlayerSettings` |
| Scripting backend | IL2CPP, Release configuration | set in script (new in this stage) |
| CPU architecture | ARM64 only | set in script |
| Minimum API | 26 (Android 8.0) | set in script |
| Target API | 36 (Android 16) | set in script (new in this stage) |
| Texture compression | ASTC 6x6, per-texture Android override | set in script |
| Graphics API | Vulkan first, OpenGLES3 fallback | set in script (new in this stage) |
| Colour space | Linear | set in script |
| Size / code | strip engine code on, managed stripping Medium | set in script (new in this stage) |
| URP asset | MSAA 2, HDR off, shadow distance 30 m, 1024 maps, 1 cascade, 4 additional lights per object | set in script |
| Realtime shadow lights | at most 2 per area, 1 per corridor/secret room | set in script (new in this stage) |
| Ambient + fog | per-area `ambient_rgb` and `fog.density` from the world manifest | set in script (new in this stage) |

A missing value in the script is a hard failure of `tools/unity_preeditor_review.py`. All 17 items pass.
The script is compiled against Unity 6000.3.10f1 assemblies (see `docs/20_UNITY_LICENSED_IMPORT_HANDOFF.md`),
but it has **not been run inside the Unity Editor** (license blocked).

## 2. Android toolchain state

- `exports/unity/unity_android_toolchain.json` is the record from the `tf_unity2` T4 session (2026-12-22):
  Android Build Support payload (MD5 matches official), OpenJDK 17.0.9+9, NDK r27c (27.2.12479018),
  SDK build-tools 36.0.0, platform android-36, platform-tools 37.0.3, cmdline-tools 16.0, IL2CPP binaries present.
  That session no longer exists.
- The current T4 session (`tf_unity4`) started empty on 2026-12-23. Only the Unity Editor archive was
  re-downloaded there (for the compile check). **Android Build Support is not installed in this session**,
  so the Android binaries were not re-verified in this stage.
- On a normal desktop, Unity Hub installs the same toolchain: modules
  **Android Build Support**, **Android SDK & NDK Tools**, **OpenJDK**.

## 3. Device-test checklist (16 steps)

Full machine-readable list: `device_test_checklist` in
`exports/unity/unity_android_device_checklist.json`. Summary:

| ID | Step | Pass criteria |
| --- | --- | --- |
| DT01 | Build ARM64 APK from the licensed Editor, `adb install -r` | package `com.novatoy.theforgotten` listed |
| DT02 | `adb shell dumpsys package ...` minSdk / targetSdk | min 26, target 36, device API >= 26 |
| DT03 | ABI check (`primaryCpuAbi` or APK lib folders) | `arm64-v8a` present |
| DT04 | `adb logcat` graphics device line | Vulkan used; GLES3 fallback works on devices without Vulkan |
| DT05 | First launch to Boot scene | no crash, no black screen, no FATAL EXCEPTION |
| DT06 | Move A01 -> A02 -> C01 | geometry, collision and materials load; no pink materials |
| DT07 | Record 60 s frame time per area (Profiler or `dumpsys gfxinfo`) | record average and worst FPS; no target claimed before measurement |
| DT08 | `adb shell dumpsys meminfo com.novatoy.theforgotten` after one chapter | record total PSS, native heap, graphics memory |
| DT09 | Inspect a textured material (Frame Debugger / RenderDoc) | ASTC textures sharp; normal maps correct |
| DT10 | Compare 2-3 views with Blender previews | dark horror mood kept; depth readable; no fully black area |
| DT11 | Inspect `THE_FORGOTTEN_URP.asset` and on-device effect | MSAA 2, HDR off, shadows only on key lights |
| DT12 | 10 minutes play, watch thermals | no throttle warning; FPS stays in the recorded range |
| DT13 | Walk area edges, doors, C12 stair | no fall-through; stair rails block the sides |
| DT14 | Visit A03, A05, A07, A08, A09, A12, A13, A19, A22 | clue boards and puzzle props visible and readable |
| DT15 | Find S01..S06 hidden doors (A06, A10, A16, A19, A22, A24) | each secret room opens, is lit and has one hidden document prop |
| DT16 | Record APK/AAB size | record actual size for comparison with later builds |

## 4. Recommended URP settings for realistic horror on mid-range Android

Starting point for a 4 GB RAM class device. These are recommendations, not measured results.

- **Renderer:** Forward+ (URP 17) with automatic fallback to Forward. SRP Batcher on, GPU instancing on.
- **Resolution:** MSAA 2, render scale 0.85 (about 28% fewer shaded pixels than 1.0), HDR off, FXAA. No TAA on the low tier.
- **Shadows:** shadow distance 30 m, one cascade, 1024 px main and additional shadow maps.
  Realtime shadows only on the 2 brightest lights of an area (1 per corridor/secret). Bake the rest.
- **Lighting:** Mixed lights + baked GI (Progressive CPU lightmapper). One baked reflection probe per area (128 px)
  and a 5-8 probe light group. The world data gives 7-8 point lights per area, 3 per corridor, 2 per secret room.
- **Fog and atmosphere:** Exponential Squared fog, colour = area `ambient_rgb`, density 0.016-0.035 (from the world
  manifest, now applied to the area scenes by the Editor script). Optional cheap additive fog cards in A14-A16.
- **Post-processing (low):** Bloom (threshold ~0.8, intensity ~0.4), Vignette (~0.3), Film Grain (~0.15),
  Color Adjustments (cool shadows, saturation -10). No motion blur, depth of field or SSR on Android.
- **Textures:** ASTC 6x6, max size 512 (UI atlas 1024), mipmaps on, normal maps sRGB off.
  Shared set is small: about 5.1 MB with mipmaps for all 30 textures (see `docs/19_PERFORMANCE_RISK_REVIEW.md`).
- **Quality tiers:** low = render scale 0.75, no realtime shadows; mid = 0.85, 2 shadow lights per area;
  high = 1.0, 4 shadow lights per area, MSAA 4.

## 5. Status

- Prepared: settings audit, 16-step device checklist, URP recommendation set, Editor script updates.
- Tested: static checks pass (`tools/unity_preeditor_review.py`), Editor script compiles against Unity 6000.3.10f1 assemblies.
- Pending: licensed Editor import, APK build, all 16 device steps.
- Blocked: Unity license (Editor import and build), and Android module installation in the current T4 session.
