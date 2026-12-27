# THE FORGOTTEN - Licensed Unity Import Handoff

Generated: 2026-12-23. This document is the short handoff for opening the project in Unity and running
the real import with an official Unity Personal license.

## 1. Verified project configuration

| Item | Value | Evidence |
| --- | --- | --- |
| Unity Editor | 6000.3.10f1, revision e35f0c77bd8e | `ProjectSettings/ProjectVersion.txt`; `Unity -version` on the T4 runtime printed `6000.3.10f1` |
| URP | 17.3.0 (built-in package in the editor) | `Packages/manifest.json`; `UniversalRenderPipelineAsset.cs` line 715 |
| Other packages | Addressables 2.10.4, uGUI 2.0.0, 14 built-in modules | `Packages/manifest.json` |
| Project path | `unity/THE_FORGOTTEN` | 232 FBX, 30 textures, 67 planned scenes |
| Entry point | `TheForgotten.EditorTools.TheForgottenSetup.BuildAll` | `Assets/THE_FORGOTTEN/Editor/TheForgottenSetup.cs` |
| Menu item | THE FORGOTTEN > Build All (URP + materials + prefabs + scenes) | same file |

`BuildAll` runs: EnsureFolders -> BuildUrpAssets -> BuildMaterials -> ApplyTextureSettings ->
ApplyModelImportSettings -> BuildPrefabs -> BuildScenes -> ConfigurePlayerSettings -> save/refresh.
It logs `[THE FORGOTTEN] BuildAll DONE` on success and `BuildAll FAILED` + exit code 1 on error in batch mode.

Changes made in this stage (all inside the Editor script):

- `ConfigurePlayerSettings`: IL2CPP (Release), target API 36, Vulkan + GLES3 fallback, engine code stripping,
  managed stripping Medium, vSync off (A0-11 min 26, ARM64 and ASTC were already set).
- `AddLights(parent, rl, maxShadowLights)`: realtime shadows only on the 2 brightest shadow-flagged lights per
  area and 1 per corridor/secret room.
- `ApplyAtmosphere`: area scenes get ambient colour and Exponential Squared fog colour/density from
  `Resources/world_manifest.json`.

## 2. Compile verification done without a license (2026-12-23, T4 session `tf_unity4`)

Unity Editor 6000.3.10f1 was installed from the official Linux archive on the fresh T4 runtime.
Logs: `logs/unity/cs_compile_check.log`, `logs/unity/unity_license_probe_2026-12-23.log`.

- Runtime scripts (`TheForgottenStreamingController.cs`, `TheForgottenAreaTrigger.cs`) compiled with Unity's
  Roslyn compiler against the real `UnityEngine.*` modules: **0 errors**.
- `TheForgottenSetup.cs` compiled against the real `UnityEditor.*` / `UnityEngine.*` modules and a minimal
  URP 17.3.0 API stub (the raw editor archive has no prebuilt URP DLL; the stub's `Create`, `UniversalRendererData`
  and all 9 serialized field names were checked against the real URP 17.3.0 package source): **0 errors**,
  4 warnings (CS0618: `BuildTargetGroup` overloads are obsolete in favour of `NamedBuildTarget`; they still work).
- Compiling the whole URP package source offline failed only because registry packages (Unity.Mathematics,
  uGUI) are not part of the raw archive. This is not a project error.
- This is a compiler check, **not** a Unity Editor import. No asset, scene, material or prefab was created by Unity.

## 3. License state (unchanged)

- Fresh probe on `tf_unity4`: `/opt/unity/Editor/Unity -batchmode -nographics -quit -logFile <log> -createProject /tmp/unity_probe2`
  -> **exit code 198**, log line `No valid Unity Editor license found. Please activate your license.`
- No password, serial or bypass was requested or attempted.

## 4. User checklist: open the project and activate the official Personal license

1. Install **Unity Hub** from unity.com and sign in with your Unity ID.
2. In Hub: **Installs -> Install Editor -> 6000.3.10f1**. Add modules **Android Build Support**,
   **Android SDK & NDK Tools** and **OpenJDK** (only needed for an APK build).
3. **Licenses -> Add -> Get a free personal license** (activate through Hub; accept the Personal terms).
4. In Hub: **Projects -> Add -> Add project from disk** and select the folder `unity/THE_FORGOTTEN`
   (the folder that contains `Assets`, `Packages`, `ProjectSettings`). Use editor 6000.3.10f1.
5. First open will import ~232 FBX and 30 textures (several minutes). Let it finish; do not close the Editor.
6. Run menu **THE FORGOTTEN > Build All (URP + materials + prefabs + scenes)**. Wait for
   `[THE FORGOTTEN] BuildAll DONE` in the Console. Save the project (Ctrl+S / File > Save Project).
7. Open **File > Build Profiles > Android** and switch the active target to Android, then build the APK
   (or run the batch command below with the Editor closed).
8. Send back: the Console log (or `unity_buildall.log`), the first Editor log, and any warning lines
   `[THE FORGOTTEN] ...`.

Headless Linux alternative (your own machine with Hub CLI): `unity auth login` (browser sign-in), then
`unity license activate --personal --accept-eula`, then the batch command below.

Batch command after activation (one line):

```bash
<UnityEditor>/Unity -batchmode -nographics -quit \
  -projectPath <path>/unity/THE_FORGOTTEN \
  -executeMethod TheForgotten.EditorTools.TheForgottenSetup.BuildAll \
  -logFile <path>/unity_buildall.log
```

Success check: exit code 0 and `[THE FORGOTTEN] BuildAll DONE` in the log, plus `materials ready: 53`,
`prefabs created: 50`, `scenes saved: 67`, `texture settings applied: 30`, `model importers updated: 232`.
Expected warnings to review: material remap misses, `ReflectionProbe` bounds, light intensity/colour tuning.

## 5. Status

- Prepared and verified: project configuration, Editor script API + compile check, handoff checklist, fresh
  license probe log.
- Pending: real Unity Editor import (`BuildAll`), first Editor compile in-project, Android target switch and APK build.
- Blocked: Unity license (exit 198). The current T4 session `tf_unity4` has the Editor only, not the Android module.
- Do not treat any in-Editor result as verified until the real `unity_buildall.log` shows `BuildAll DONE`.
