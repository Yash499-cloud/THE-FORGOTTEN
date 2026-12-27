# THE FORGOTTEN - Unity 6 LTS Editor Test Report (Colab T4)

Generated: 2026-12-22. Session: Google Colab T4 (`tf_unity2`, Tesla T4 15360 MiB, 2 vCPU, 12 GB RAM, Ubuntu 24.04, 113 GB disk).

## 1. Editor installation

| Item | Result |
| --- | --- |
| Editor version | **Unity 6000.3.10f1** (Unity 6.3 LTS, revision e35f0c77bd8e) |
| Source | official Unity Linux archive: `https://download.unity3d.com/download_unity/e35f0c77bd8e/LinuxEditorInstaller/Unity.tar.xz` (4,460,961,204 bytes, no login needed for the archive itself) |
| Extracted | `/opt/unity/Editor/Unity` on the Colab runtime (8.1 GB) |
| Dependencies installed (apt) | `libgtk-3-0t64`, `libglu1-mesa`, `libnss3`, `libasound2t64`, `libxtst6`, `libnotify4`, `libxss1`, `xdg-utils`, `libgbm1`, `libdrm2` |
| `Unity -version` | `6000.3.10f1` |
| Bundled URP package | `17.3.0` (`Editor/Data/Resources/PackageManager/BuiltInPackages/com.unity.render-pipelines.universal`) |
| Headless system requirements | Unity documents a Linux Headless Editor for Ubuntu 24.04 x86_64 (no GPU required); 12 GB RAM meets the 8 GB minimum; disk OK |
| Android Build Support module | **NOT downloaded/installed** (2.09 GB). Needed only for an Android APK build, not for FBX import or scene setup |

## 2. Licensing check (official tools only)

Probe command (no project, no activation):

```bash
/opt/unity/Editor/Unity -batchmode -nographics -quit -logFile /tmp/unity_lic.log -createProject /tmp/unity_probe
```

Result: **exit code 198**, no valid license. Extracts from the editor log (full log: `logs/unity/unity_license_probe.log`):

```
[Licensing::Module] Successfully connected to LicensingClient ...
[Licensing::Module] Error: Access token is unavailable; failed to update
[Licensing::Client] Error: Code 404 while processing request (status: Found 0 entitlement groups and 0 free entitlements matching requested entitlement ids)
[Licensing::Module] Error: 'com.unity.editor.headless' was not found.
No valid Unity Editor license found. Please activate your license.
```

The probe project folder was only partially created (`Logs`, `Temp`, `UserSettings`), as expected when licensing fails.

No password was requested or shared. No licensing bypass or unofficial activation was attempted.

## 3. Official way to activate (user action, one of these)

1. **Easiest (desktop):** install Unity Hub, sign in with your Unity ID, install **Unity 6000.3.10f1** with **Android Build Support**, then open `unity/THE_FORGOTTEN` and run **THE FORGOTTEN > Build All**. Unity Personal licences are activated through Unity Hub.
2. **Headless Linux with your own machine:** on a machine where you are signed in, activate a licence from the command line (Unity docs "Manage your license through the command line"):
   - Unity Hub CLI (experimental): `unity auth login` (opens a browser OAuth page that you complete yourself), then `unity license activate --personal --accept-eula`.
   - Or Pro/serial: `Unity -batchmode -quit -username <you> -password <yours> -serial <KEY>` — run this yourself; do not paste credentials or the serial in chat.
3. Once any machine has an active licence, run the automated import there (project already prepared):

```bash
<UnityEditor>/Unity -batchmode -nographics -quit \
  -projectPath <path>/unity/THE_FORGOTTEN \
  -executeMethod TheForgotten.EditorTools.TheForgottenSetup.BuildAll \
  -logFile <path>/unity_buildall.log
```

## 4. What was NOT tested (and is not claimed)

- No Unity project was created or opened; no FBX was imported by Unity; no material, LOD, collider, scene or bake was checked inside Unity.
- No Android build, no device test, no FPS measurement.
- The Editor script `Assets/THE_FORGOTTEN/Editor/TheForgottenSetup.cs` was written and checked against the URP 17.3.0 package source (asset creation API and serialized property names verified), but it has not been compiled/run by the Unity Editor yet.

## 5. Expected result when the script runs on a licensed machine

- 53 URP/Lit materials in `Assets/THE_FORGOTTEN/Materials`.
- 50 prefabs with LODGroup + BoxCollider/MeshCollider in `Assets/THE_FORGOTTEN/Prefabs/<Category>`.
- 67 scenes in `Assets/THE_FORGOTTEN/Scenes` (Boot, 4 chapters, 24 areas, 24 corridors, 6 secrets, 8 puzzle markers) added to Build Settings.
- URP asset + renderer in `Assets/THE_FORGOTTEN/Settings`.
- Warnings to review: material remap misses, missing collision FBX, LOD bounds pop (3 props), C12 rail offset (source defect), and light colour/intensity tuning.

## 6. Colab environment reuse

The Colab runtime is temporary. All deliverables (Unity project folder, manifests, scripts, docs, audit data, logs) are also in `/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/`, so the work resumes on any machine without the Colab runtime.

## 7. Update 2026-12-22 (second stage)

- Android Build Support is now installed on the Colab runtime: AndroidPlayer payload, Android SDK (build-tools 36.0.0, platform android-36, platform-tools 37.0.3, cmdline-tools 16.0), NDK r27c and OpenJDK 17.0.9. See `docs/15_UNITY_PREIMPORT_VALIDATION.md` section 3 and `exports/unity/unity_android_toolchain.json`.
- The C12 rail offset warning from section 5 is fixed in the Unity-only copies (originals untouched).
- The Editor script compile error (`StaticEditorFlags.Occludestatic`) is fixed to `OccluderStatic`.
- The licence state did not change: the actual Editor import is still blocked until you activate Unity with the official steps in section 3.

## 8. Update 2026-12-23 (pre-Editor readiness stage, T4 session `tf_unity4`)

- The Colab VM was reset before this stage; the session is now `tf_unity4` (Tesla T4), fresh runtime.
  Unity 6000.3.10f1 was installed again from the official Linux archive; `Unity -version` -> `6000.3.10f1`.
  Android Build Support is NOT installed in this session (the earlier install record is `exports/unity/unity_android_toolchain.json`).
- Fresh license probe: exit code **198**, `No valid Unity Editor license found` (log: `logs/unity/unity_license_probe_2026-12-23.log`).
- Editor script and runtime scripts compile offline against the real Unity 6000.3.10f1 assemblies (Roslyn):
  0 errors, 4 obsolete-API warnings (`BuildTargetGroup` overloads). Log: `logs/unity/cs_compile_check.log`.
- `TheForgottenSetup.cs` has new Android settings (IL2CPP Release, target API 36, Vulkan + GLES3, stripping),
  a shadow cap (2 lights per area, 1 per corridor/secret) and per-area ambient + fog. These are compile-checked only;
  the Editor has still not run the project import or `BuildAll`.
- Handoff checklist: `docs/20_UNITY_LICENSED_IMPORT_HANDOFF.md`.
