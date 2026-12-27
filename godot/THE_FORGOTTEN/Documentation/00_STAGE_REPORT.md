# THE FORGOTTEN — Godot 4.8 Migration Stage Report

Date: 2026-12-25. Engine: Godot 4.8.stable. Unity and Unreal are abandoned; no Unity/Unreal project was created or restored.

## 1. Implemented

- **Stage 1 — inspect + backup + README**: project inspected; `backups/checkpoints/checkpoint_pre_godot_2026-12-25.tar.gz` (311.7 MB, 1,182 entries) + `.sha256` list (1,120 files) created before any edit; original archive untouched; `the_forgotten/README.md` rewritten for Godot 4.8.
  - Unity folders `unity/`, `unity_work/` and `Unity_v6000.3.10f1.alf` were removed when switching engines (already done earlier). Kept all source assets, FBX exports, manifests, layouts, textures, tools, dist.
  - `exports/unity/` kept: its FBX + JSON are source data (lights, materials, world manifests).
- **Stage 2 — research**: `Documentation/01_RENDERING_DECISION_GODOT48.md` (official 4.8 docs): Mobile chosen, Compatibility fallback, verified limits (no volumetric fog, no SSAO/SSR/SDFGI/SSIL, no TAA, 8 lights/mesh, 8 probes/mesh, LightmapGI supported).
- **Stage 3 — project**: `godot/THE_FORGOTTEN/` with `project.godot` (Mobile renderer, Android settings), Scenes/{Boot,Chapters,Areas,Corridors,SecretRooms}, Assets/{Architecture,Props,Textures,Materials,Lighting,Puzzles}, Scripts/{Editor,World}, Settings, Documentation, builds/android.
- **Stage 4 — pipeline**: `the_forgotten/tools/godot_export_blender.py` (FBX → GLB + JSON report), A07 + collision exported; `tools/make_godot_roughness.py` (17 roughness maps); 53 PBR materials generated (`tools/gen_godot_materials.py` + `Scripts/Editor/build_materials.gd`); manifest `Documentation/asset_import_manifest.json` (0 missing materials, 0 missing textures, 1 explained missing reference: `UPG_A07_AccentFixture` has no UV and uses an untextured emissive material).
- **Stage 5 — graphics**: 53 `.tres` PBR materials (albedo + normal + derived roughness, calibrated metallic/roughness, emission, transparency/culling), `A07_Environment.tres` (ACES tonemap, glow, exponential depth fog, colour grade, cool ambient), box-projected ReflectionProbe, 8 fixture lights (4 shadowed) + cold fill + 2 red emergency lights + 2 cold door-spill lights, subtle far DOF.
- **Stage 6 — vertical slice**: `Scenes/Areas/A07_Toy_Showroom.tscn` (142 nodes) from real project assets, collision trimesh, built with `Scripts/Editor/build_a07_scene.gd`; rendered by Godot itself with `Scripts/Editor/render_shots.gd` → 5 screenshots in `Documentation/Screenshots/`; 3 inspect-and-fix passes documented in `03_A07_VERTICAL_SLICE.md`.
- **Stage 7 — Android**: Godot 4.8 export templates, JDK 21, Android SDK (platform 36, build-tools 36.0.0 + 36.1.0, platform-tools, cmdline-tools, licenses accepted) installed and verified; **debug APK export succeeded** (`builds/android/THE_FORGOTTEN.apk`, 36,085,224 bytes, sha256 `65d693299cdf3ecf1bdc9bdb238a4859f52738c82451d6956e24866cffa78039`, arm64-v8a, targetSdk 36, signed debug). See `04_ANDROID_READINESS_AND_DEVICE_TEST.md`.
- **Stage 8 — measurement**: `Scripts/Editor/measure_scene.gd` → `Documentation/a07_measure.json` (6,804 tris, 187 surfaces, 26 materials, 13 lights / 4 shadowed, 159 draw calls, 26,720 primitives/frame, load ~1.45 s on T4 software Vulkan). Device test plan written (16 steps).
- **Stage 10 — sync**: local `the_forgotten/` and `godot/THE_FORGOTTEN/` are the durable master; T4 copies synced back (tar → local extract). Checkpoints: `backups/checkpoints/checkpoint_pre_godot_2026-12-25.tar.gz`, `checkpoint_after_stage8_2026-12-25.tar.gz` (+ `.sha256` lists).

## 2. Actually tested

- `godot --headless --import` on the A07 project — completed; final runs had no script errors.
- `build_materials.gd` → 53 materials; `build_a07_scene.gd` → scene saved, `surfaces=187 materials_loaded=53`.
- Godot Mobile/Vulkan render of the A07 scene at 1280×720 (5 shots, logs: `Forward Mobile`, `llvmpipe`); screenshots inspected visually.
- Headless APK export with template + Android SDK; APK inspected with `unzip -l`, `aapt2 dump badging`, `sha256sum`; downloaded to local with matching hash.
- Scene measurement run using Godot Performance monitors.

## 3. Not tested

- APK install/launch on a real Android device or emulator; any on-device FPS, memory, thermal or touch result.
- Compatibility (GLES3) render of the A07 scene.
- LightmapGI bake; LOD/visibility ranges/occlusion culling in a built scene.
- Full 24-area world migration, connectors, secret rooms, puzzles in Godot.

## 4. Blocked

- Nothing hard-blocked for the milestone. Real-device testing needs a physical Android phone (not available here).

## 5. Next exact action

1. Open `godot/THE_FORGOTTEN` in Godot 4.8 editor on a desktop (or continue on T4) and install the APK on an Android phone; run the 16-step plan in `Documentation/04_ANDROID_READINESS_AND_DEVICE_TEST.md`.
2. After slice approval: export remaining 23 area FBX, 24 connector FBX, 6 secret rooms and prop-kit GLBs with `tools/godot_export_blender.py`, build per-area scenes with a generalized builder, and add chapter scenes + additive streaming (Stage 9).
