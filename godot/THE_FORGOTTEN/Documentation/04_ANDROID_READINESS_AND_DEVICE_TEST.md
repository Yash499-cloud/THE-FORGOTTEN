# 04 — Android Readiness, APK Test Build and Device Test Plan

Date: 2026-12-25. Host: Colab T4 runtime `tf_godot` (2 vCPU, 12 GB RAM, Tesla T4). All paths verified on that host.

## 1. Installed toolchain (verified)

| Tool | Version / path | Evidence |
| --- | --- | --- |
| Godot | 4.8.stable.official.6b1d9928d, `/opt/godot/Godot_v4.8-stable_linux.x86_64` (PATH: `godot`) | `godot --version` |
| Export templates | 4.8.stable, `/root/.local/share/godot/export_templates/4.8.stable/` (36 files, incl. `android_debug.apk` 121 MB, `android_release.apk` 103 MB), `version.txt` = 4.8.stable | unzip of official `Godot_v4.8-stable_export_templates.tpz` (1,351,038,273 bytes) |
| JDK | OpenJDK 21.0.13.1 (apt `openjdk-17-jdk-headless` meta resolved to 21), `/usr/lib/jvm/java-21-openjdk-amd64`, `java`, `javac`, `keytool` | `java -version` |
| Android SDK root | `/opt/android-sdk` (set in Godot editor settings) | `editor_settings-4.8.tres` |
| cmdline-tools | `/opt/android-sdk/cmdline-tools/latest` (rev 11076708 zip) | `ls` |
| Platform | `platforms;android-36` | `ls /opt/android-sdk/platforms` |
| Build-tools | `36.0.0` and `36.1.0` (Godot 4.8 requires 36.1.0) | `ls /opt/android-sdk/build-tools`; first export failed on missing 36.1.0, then passed |
| platform-tools / adb | r37.0.3, `/opt/android-sdk/platform-tools/adb` | installed by sdkmanager |
| Licenses | accepted (`/opt/android-sdk/licenses`) | `yes | sdkmanager --licenses` |

NDK was **not** installed: the non-gradle template export does not need it. A gradle build or native plugin work would need NDK + Android Build Template (`android_source.zip` is in the templates).

## 2. APK test build (debug, non-gradle template)

```
godot --headless --path /content/godot/THE_FORGOTTEN --export-debug "Android ARM64" /content/build/THE_FORGOTTEN.apk
```

Result — **export succeeded** (log ended with `[ DONE ] export`, `Signed`):

| Item | Value |
| --- | --- |
| File | `godot/THE_FORGOTTEN/builds/android/THE_FORGOTTEN.apk` |
| Size | 36,085,224 bytes |
| SHA-256 | `65d693299cdf3ecf1bdc9bdb238a4859f52738c82451d6956e24866cffa78039` |
| Package | `com.theforgotten.game`, versionCode 1, versionName 0.1.0 |
| Label | THE FORGOTTEN |
| Target SDK / compile SDK | 36 / 36 |
| Native ABI | `arm64-v8a` only (`lib/arm64-v8a/libgodot_android.so`, `libc++_shared.so`) |
| Signing | debug keystore `androiddebugkey` (apksigner, auto-created) |
| Preset | `Android ARM64` in `export_presets.cfg`, `arm64-v8a=true`, other ABIs false, `texture_format/etc2_astc=true`, non-gradle build, `Documentation/*` excluded |
| Contents check | `.glb` imported scenes, `.tres` materials/env, pck embedded in assets/ (`unzip -l`, `aapt2 dump badging`) |

**Not claimed:** the APK was not installed or run on a phone or emulator. No on-device FPS, memory or stability figure exists. The debug APK is a test build only.

## 3. Static measurements (T4, software Vulkan, 1280×720)

`Scripts/Editor/measure_scene.gd` under `xvfb-run` + Mobile/Vulkan (llvmpipe):

| Metric | Value |
| --- | --- |
| Triangles (A07 scene) | 6,804 |
| Mesh instances / surfaces | 124 / 187 |
| Unique materials in scene | 26 (of 35 mapped names; some only on rare surfaces of the GLB) |
| Lights / shadowed | 13 / 4 |
| Draw calls in frame (includes probe render) | 159 |
| Primitives in frame | 26,720 |
| Objects in frame | 159 |
| In-engine scene load time | ~1.45 s (T4 CPU, software Vulkan) |
| Static memory | ~74 MB |
| Video memory (llvmpipe) | ~346 MB — **not** a phone figure |
| Import errors | none in the final import/build/render runs (earlier script parse/owner errors were fixed) |
| Rendering errors | none printed by Godot in the final A07 render run |

## 4. Android device test plan (to run when a device is available)

1. Phone: Android 12+ (API 31+), arm64, Vulkan 1.1+; enable Developer options + USB debugging.
2. `adb install -r builds/android/THE_FORGOTTEN.apk` (allow install from unknown source if needed).
3. Launch THE FORGOTTEN; expect A07 Toy Showroom as the first scene (logo splash is off, black background).
4. Confirm Mobile/Vulkan is used: `adb logcat -s godot` should show `Vulkan 1.x ... Forward Mobile` and the device GPU name.
5. Check visual parity with the 5 reference shots in `Documentation/Screenshots/`: warm fixtures, red emergency accents, blue floor zone, NOVA TOYS sign, fog, reflection on floor.
6. Walk the room collision: floor, walls, shelves, display counter — no falling through, no stuck spots (collision is the 96-triangle trimesh from `COL_A07.glb`).
7. Rotate portrait ↔ landscape; check scaling/black bars.
8. Background/foreground the app; confirm the scene reloads cleanly.
9. Measure with Godot's on-screen monitor (debug build) or `adb shell dumpsys gfxinfo com.theforgotten.game`: FPS, frame time, draw calls.
10. Monitor memory: `adb shell dumpsys meminfo com.theforgotten.game`; record PSS and GPU memory.
11. Thermal: run 10 minutes, note throttling and FPS drop.
12. Check GPU compatibility: Mali, Adreno and PowerVR at least one device each.
13. Texture formats: confirm ASTC is used (no ETC2 fallback warning in logcat); record load time on device.
14. Test Compatibility fallback: export with `rendering_method` changed to `gl_compatibility` (or force with `--rendering-method gl_compatibility`), document visual differences and FPS.
15. Capture screenshots from the device and compare with T4 renders.
16. Record every result in a device test table; no FPS numbers before this step.
