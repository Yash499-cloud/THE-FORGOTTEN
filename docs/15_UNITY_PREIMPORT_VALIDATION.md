# THE FORGOTTEN - Pre-Import Validation and Android Readiness Report

Generated: 2026-12-22. Unity target: **6000.3.10f1** (revision e35f0c77bd8e), URP 17.3.0, Android ARM64.
All Blender checks ran on the Colab T4 runtime (`tf_unity2`, Blender 4.2.3 LTS). Static checks ran locally.
**Unity Editor import was NOT run** (license blocked, see section 5). Nothing in this report claims an in-Editor import or an APK build.

## 1. C12 handrail defect: cause, fix, verification

### 1.1 Cause (found in `tools/build_world.py`, C12 stair section)

```python
for nm, ry in (("C12_Rail_A", 118.6), ("C12_Rail_B", 113.4)):
    add_box_obj(coll, nm, -233.0, ry, -2.75, 16.2, 0.07, 0.07, M_HAZARD)
    bpy.data.objects[nm].rotation_euler = (0, math.atan2(-9.0, 16.0), 0)
```

- `add_box_obj` writes the box vertices in **world coordinates** (centre `-233, ry, -2.75`) and leaves the object at location `(0, 0, 0)`.
- The code then sets `rotation_euler.y = atan2(-9, 16) = -0.5124 rad`, so the rail rotates **around the world origin**, not around the stair.
- Measured original bounds: `x -208.806 .. -194.652`, `z -120.629 .. -112.626` (about 12 m east and 111 m below the stair), `y 118.565..118.635 / 113.365..113.435`.
- The angle sign is also opposite to the stair slope: C12 steps rise from `x = -241, z = -9` to `x = -225, z = 0` (run 16 m, rise 9 m, 16 steps).

### 1.2 Intended placement (references used)

- Stair steps: x -241 .. -225, z -9 .. 0 (rise with +x).
- C12 posts (unchanged): x = -241 / -233 / -225 at y = 118.6 (A side) and y = 113.4 (B side); post tops z = -7.9 / -3.4 / +1.1.
- Rail should connect the post tops on each side, 1.10 m above the stair line.

### 1.3 Exact transformation applied (Unity-only copy, originals untouched)

| Property | Original | Corrected |
| --- | --- | --- |
| Mesh | 16.2 m box, vertices in world coords | 18.3576 m box = sqrt(16^2 + 9^2), cross-section 0.07 x 0.07, local origin at box centre |
| Object location | (0, 0, 0) | (-233.0, 118.6, -3.4) for `C12_Rail_A`; (-233.0, 113.4, -3.4) for `C12_Rail_B` |
| Rotation Y | -0.512389 rad (-29.36 deg) about world origin | +0.512389 rad (+29.3578 deg) = atan2(9, 16) |
| Material | M_hazard (13-slot list kept) | M_hazard (same 13 material slots) |
| Names | C12_Rail_A / C12_Rail_B | unchanged |

Result: rail axis runs from `(-241, y, -7.9)` to `(-225, y, +1.1)` = exact post tops.

### 1.4 Verification in Blender (re-import of the final Unity project FBX)

File: `unity/THE_FORGOTTEN/Assets/THE_FORGOTTEN/Environment/Corridors/C12_Descent_Stairwell_upgraded.fbx`

- `C12_Rail_A` bounds: x -241.017 .. -224.983, y 118.565 .. 118.635, z -7.931 .. 1.131
- `C12_Rail_B` bounds: x -241.017 .. -224.983, y 113.365 .. 113.435, z -7.931 .. 1.131
- Rail axis z at post x vs post top z: -7.921 vs -7.9 (delta -0.021 m), -3.400 vs -3.4 (0.000 m), +1.121 vs +1.1 (+0.021 m). The 2 cm delta is the 0.07 m box corner used for the axis estimate; the centreline matches the post tops.
- Steps: 16, x -240.5 .. -225.5, z range -8.719 .. -4.5 (step centres). Rails now cover the stair and stay inside the corridor.

Files:

- Corrected connector: `unity_work/corrections/connectors/CH3_Connectors_upgraded.fbx`
- Corrected split corridor: `unity_work/corrections/corridors/C12_Descent_Stairwell_upgraded.fbx` (also copied to the Unity project)
- Metrics: `unity_work/corrections/corrections_metrics.json`
- Script: `tools/unity_corrections_blender.py` (never saves or edits original blends/FBX)

## 2. No-UV primitives (73 objects in 26 FBX)

All 73 are 12-triangle solid boxes. Two material groups:

| Group | Objects | Material | Textures on material | Action |
| --- | --- | --- | --- | --- |
| WindowFrame_V/H (24) | A06, A19, A20, A21, A22, A23 (4 each) | U_steel_dark | T_metal_D + T_metal_N | **Fixed**: box-projected UVs |
| AccentHousing (21) | CH1: 5, CH2: 5, CH3: 6, CH4: 5 | U_steel_dark | T_metal_D + T_metal_N | **Fixed**: box-projected UVs |
| AccentFixture (22) | 22 area files | U_em_red/amber/cold/blue | none (flat colour + emission) | Accepted exception |
| KeyFixture (6) | 6 secret-room split files | U_em_red/amber/cold/blue | none (flat colour + emission) | Accepted exception |

Fix method: new UV layer `UVMap`, per-face dominant axis box projection, `uv = (local coord) * 0.5`, identical to the upgraded kit builder (`MB.finalize` in `tools/upgrade_assets.py`). No geometry, material slot or triangle changed.

Corrected copies (in `unity_work/corrections/areas/`, `unity_work/corrections/corridors/` and copied into the Unity project):

- Areas: A06_Office, A19_Research, A20_Chambers, A21_Medical, A22_Archive, A23_Control (4 objects each, 24 total)
- Corridors: C02-C06, C07-C11, C13-C16, PELEV, C18, C19-C23, plus C12 with the rail fix (22 files; 21 AccentHousing fixed)

Accepted exceptions and why they are safe:

- 28 emissive boxes (`U_em_red` 11, `U_em_amber` 7, `U_em_cold` 6, `U_em_blue` 4; ~0.5 m). Their URP/Lit materials have no base or normal texture: only base colour and emission. The shader does not sample any texture on these objects, so UVs have no visual effect. They are flagged in `exports/unity/unity_final_asset_audit.json` under `accepted_exceptions`.
- 28 collision meshes (`COL_*`) also have no UVs and no material. They become MeshCollider only (the Editor script destroys their MeshRenderer), so they are never shaded.

Verification (final Blender audit of the Unity project FBX, `exports/unity/unity_final_asset_audit.json`):

- 232 FBX imported: 24 architecture, 24 corridors, 6 secrets, 28 collision, 50 props, 100 LODs.
- No-UV objects: 56 = 28 accepted emissive + 28 collision. **0 non-exempt no-UV objects** (the 45 U_steel_dark objects now have UVs).
- Unknown material names: 0. Zero-area polygons: 0. Result: **PASS**.

## 3. Android Build Support (Unity 6000.3.10f1, Linux)

### 3.1 Official method used

- Module data: official Unity endpoints `services.api.unity.com/unity/editor/release/v1/releases?version=6000.3.10f1` and `public-cdn.cloud.unity3d.com/hub/prod/releases-linux.json`.
- **Android Build Support** for Linux is distributed as `UnitySetup-Android-Support-for-Editor-6000.3.10f1.pkg` (2,093,119,153 bytes, MD5 `69cb13632b3e5f5ef95a88ec3b670b16`; observed MD5 matches). It is a xar package with a gzip cpio payload (960 entries). Extracted with `bsdtar` (libarchive) into `Editor/Data/PlaybackEngines/AndroidPlayer`.
- **OpenJDK**: Unity OpenJDK archive `jdk17.0.9-9_...zip` → `AndroidPlayer/OpenJDK`.
- **NDK**: Google `android-ndk-r27c-linux.zip` → `AndroidPlayer/NDK`.
- **SDK**: Google cmdline-tools bootstrap → `AndroidPlayer/SDK/cmdline-tools/latest`; then `sdkmanager` (with accepted licences) installed `platform-tools`, `build-tools;36.0.0`, `platforms;android-36`, `cmdline-tools;16.0`.

### 3.2 Verified versions against the Unity 6000.3 documentation table (6000.3.0f1-6000.3.25f1)

| Component | Unity docs requirement | Installed | Check |
| --- | --- | --- | --- |
| JDK | 17 | OpenJDK 17.0.9+9 (Temurin) | `java -version` |
| NDK | r27c (27.2.12479018) | 27.2.12479018 | `NDK/source.properties` |
| SDK build-tools | 36.0.0 | 36.0.0 (aapt2 2.20, apksigner 0.9) | `source.properties`, `aapt2 version` |
| SDK cmdline-tools | 16.0 | 16.0 | `source.properties` |
| SDK platforms | (API 36 used by build-tools 36) | android-36 | `platforms/android-36/source.properties` |
| SDK platform-tools | 36.0.0 listed; docs state no exact SDK version requirement | 37.0.3 (adb 1.0.41) | `adb --version` |
| AndroidPlayer payload | module | `UnityEditor.Android.Extensions.dll`, Gradle templates, bundletool 1.17.2, Variations/il2cpp + mono, Data, Bee, Apk | directory check |
| Linux IL2CPP | Editor feature | `/opt/unity/Editor/Data/il2cpp` present | directory check |

Total AndroidPlayer size: 9.2 GB. Full record: `exports/unity/unity_android_toolchain.json` and `logs/unity/android_toolchain_verify.log`.

### 3.3 Not verified, not claimed

- The Unity Editor did not confirm the module (Editor cannot start without a licence).
- No APK/AAB build, no Gradle/IL2CPP run, no device test, no FPS measurement.
- On a normal desktop, Unity Hub installs the same toolchain automatically ("Android Build Support" + "Android SDK & NDK Tools" + "OpenJDK"). That is the recommended path for the user's own machine. The Colab `/opt/unity` install is temporary.

## 4. Unity project preparation validation

Script: `tools/unity_validate_project.py` (no Unity needed). Result: **PASS, 0 errors, 4 warnings**. Full output: `exports/unity/unity_prevalidation_report.json`.

| Check | Items | Result |
| --- | --- | --- |
| In-project manifests equal `exports/unity` copies | 5 + world_manifest | OK |
| 67-scene structure and 5 main scenes | 67 | OK |
| Scene references: FBX, collision, lights, adjacency symmetry | 54 | OK |
| World manifest consistency: counts, scene names, portals | 54 | OK |
| Asset manifest: FBX, LOD1/LOD2, colliders, material names, folder counts | 50 | OK |
| Material map (53) and texture settings (30) | 53 | OK |
| Editor script paths, JSON contract, runtime script, project version, packages | 18 | OK |
| Corrected FBX present in Unity project and equal to corrections | 28 | OK |
| Preparation counts | 9 | OK |

- 67 scenes = 1 Boot + 4 chapter main scenes (`Chapter01_TheArrival`, `Chapter02_ThePlayground`, `Chapter03_TheDescent`, `Chapter04_TheForgottenTruth`) + 24 Area + 24 Corridor + 6 Secret + 8 Puzzle marker scenes. The five main scenes are first in the manifest and in Build Settings order.
- Chapter scene lists equal the world layout chapters; scene chapter numbers match; every `connected` link is symmetric and every portal endpoint is a real room.
- Fixed during this stage:
  - `Editor/TheForgottenSetup.cs`: `StaticEditorFlags.Occludestatic` (does not exist in Unity 6000.3.10f1 DLLs) → `StaticEditorFlags.OccluderStatic`. `ContributeGI` exists and is kept.
  - `tools/unity_prepare.py`: both copies of `unity_asset_manifest.json` are now identical (same note field); `render_queue: 0` is always present in material definitions; corrected FBX from `unity_work/corrections/` now override the generic exports on every prepare run.
- Remaining warnings (harmless, by design): optional JSON fields not present in every record (`SceneDef.areas`, `SceneDef.parent_area`, `LightDef.size_m`, base-material `render_queue`). C# `JsonUtility` uses the default values; the fields are only read where present.
- 232 FBX in the Unity project (24 + 24 + 6 + 28 + 50 + 100), 30 textures, 53 material definitions. 28 of the FBX are the corrected copies.

## 5. License handoff (still the only blocker for the Editor import)

- Same state as `docs/13_UNITY_EDITOR_TEST_REPORT.md`: headless probe exits with code **198**, log says `No valid Unity Editor license found`.
- No password, serial or bypass was requested or attempted.
- Exact user steps for the official activation are in `docs/13_UNITY_EDITOR_TEST_REPORT.md` section 3 (Unity Hub sign-in on a desktop is the easiest; Hub CLI `unity auth login` + `unity license activate --personal --accept-eula` for headless Linux).
- When the Editor is licensed, the import test is one command (project already prepared):

```bash
<UnityEditor>/Unity -batchmode -nographics -quit \
  -projectPath <path>/unity/THE_FORGOTTEN \
  -executeMethod TheForgotten.EditorTools.TheForgottenSetup.BuildAll \
  -logFile <path>/unity_buildall.log
```

- The Unity project content (manifests, scripts, FBX, materials) was validated outside Unity only. Editor compile/import results are still untested.
- The Colab runtime holds Unity 6000.3.10f1 + the Android toolchain, but it stays unlicensed; the local project folder is complete and independent of the runtime.

## 6. Status summary

### Completed

- C12 rail root cause found; corrected Unity-only copy built, exported and verified in Blender (posts and steps alignment within 2 cm).
- 73 no-UV objects analysed; 45 U_steel_dark objects fixed with box-projected UVs; 28 emissive objects + 28 collision meshes documented as accepted exceptions.
- 28 corrected FBX copied into the Unity project; originals untouched.
- Unity 6000.3.10f1 Android Build Support, SDK (build-tools 36.0.0, platform android-36, platform-tools 37.0.3, cmdline-tools 16.0), NDK r27c and OpenJDK 17.0.9 installed on the Colab runtime by official archives; binaries verified.
- Editor script compile error fixed; manifest copy mismatch fixed.
- 67-scene structure and 5 main scenes validated; 9 static checks pass; final Blender audit of all 232 project FBX passes.

### Tested

- Blender: corrected C12 rail placement, UV presence on all 45 fixed objects, full re-audit of the Unity project FBX (0 non-exempt no-UV, 0 unknown materials, 0 zero-area faces).
- Binaries: `java -version`, NDK `source.properties`, `aapt2 version`, `apksigner --version`, `adb --version`, SDK package versions.
- Static project validation script: PASS.

### Pending

- Unity Editor compile and import (`TheForgottenSetup.BuildAll`) on a licensed machine.
- Android APK build and device test (needs licence + real Android work).

### Blocked

- Unity Editor import and any Android build from the Editor: **Unity licence** (exit 198). Official activation by the user is required.
