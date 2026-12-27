# THE FORGOTTEN - Unity Migration Sync Report (Colab T4 <-> Local VM)

Generated: 2026-12-22. Session: Google Colab T4 `tf_unity2`. Local destination: `/workspace/chats/043f5aaac3b683b6f81dc555/the_forgotten/`.

## 1. Transfer method

- Project tar `the_forgotten.tar` (483,450,880 bytes) streamed over `colab ssh` to the T4 runtime (`/content/the_forgotten`), sha256 verified on both ends: `f38b723b1230262a9cbe0f16ecadb370168ce33b65048b608cfda448eb8c6b39`.
- After verification on T4, the complete project tar was streamed back from T4 to the local VM (`/tmp/from_colab.tar`), extracted to a staging folder, and compared with `diff -rq` against the local project: **no differences**.

## 2. Verification results (snapshot before this report)

| Check | Local VM | Colab T4 | Match |
| --- | --- | --- | --- |
| Files | 1377 | 1377 | yes |
| Size | 461 MB (`du -sh`) | 464 MB (`du -sh`, filesystem blocks) | yes (same tar) |
| Non-ZIP file SHA256 (sorted list) | `485c866d8291c6d31a0c2def5809367c840c84689da38bb24d922e24970496ba` | same | yes |
| ZIP file SHA256 (sorted list) | `9fa85cf80d3aa8eccde56304d107310fc50424728f8f5d7b2ede54b1ff87985f` | same | yes |
| ZIP archives: count / testzip | 11 / all valid | 11 / all valid | yes |
| Project tar SHA256 | `f38b723b…8c6b39` | same | yes |
| `diff -rq` of pulled tar vs local project | - | - | empty (identical) |

Original source ZIP backups in `backups/original_source_archive/` and all previous gallery/preview ZIPs are included and unchanged (same ZIP hash as before this migration).

## 3. What was synchronized

- New Unity project: `unity/THE_FORGOTTEN/` (232 FBX: 24 areas, 24 corridors, 6 secrets, 28 collision, 50 props, 100 LODs; 30 textures; scripts; Editor script; JSON manifests; `Packages/manifest.json`; `ProjectSettings/ProjectVersion.txt`).
- New Unity manifests and reports: `exports/unity/` (audit JSON, world manifest/placement, asset manifest, material map, texture settings, lights dump, room split metrics, prop re-export metrics, Android plan, scene manifest).
- New tools: `tools/unity_export_rooms_blender.py`, `tools/unity_export_props_blender.py`, `tools/unity_compat_audit_blender.py`, `tools/unity_prepare.py`, `tools/gen_unity_docs.py`.
- New docs: `docs/08_UNITY_COMPATIBILITY_REPORT.md` ... `docs/13_UNITY_EDITOR_TEST_REPORT.md` and this report.
- Logs: `logs/unity/` (license probe, Blender rooms/lights, prop re-export, audit).
- All previous project files (Blender sources, upgraded exports, previews, layout, docs, original source ZIP archives) are preserved.

## 4. Cleanup

Only temporary transfer files were removed after the successful verification (`/tmp` tars on local VM and T4, extracted staging copy). No original source, Blender file, FBX, texture, JSON or ZIP archive was deleted.

## 5. Final state

- The report file you are reading is added after the snapshot above; it was pushed to T4 and pulled back with the same verification (files 1378, diff empty, ZIP test 11/11).
- The T4 session `tf_unity2` is kept alive until you confirm; it holds no unique data (all deliverables are in this local folder).
- Unity Editor licence is the only blocker for the actual in-Editor import test (`docs/13_UNITY_EDITOR_TEST_REPORT.md`).

## 6. Second sync (2026-12-22, pre-import validation stage)

- The updated project was pushed to Colab `tf_unity2` in 12 chunks of 40 MiB (`cat > part; wc -c` check per chunk; all OK) and reassembled as `/tmp/tf_v2.tar` (sha256 `0ec258f6915f08391ad9cac677e2c35c63e7b87ded854f6c681bccd88d08dabf`, 495,134,720 bytes, 1,417 files).
- Delta files added after that tar (docs 13 update and 15, `exports/unity/unity_android_toolchain.json`, `exports/unity/unity_final_asset_audit.json`, `logs/unity/android_toolchain_verify.log`) were pushed with a base64 tar pipe; hashes matched.
- Final round trip: remote tar `/tmp/tf_final3.tar` (sha256 `d23652db844baf1be5c59d52da6b7d4decccd03bb05f4d2f8db79f5bb57cf0ba`, 495,349,760 bytes) pulled to the local VM, extracted to a staging folder and compared with `diff -rq`: **empty (identical)**.
- Snapshot of the pulled copy:

| Check | Value |
| --- | --- |
| Files | 1,421 |
| Size | 471.2 MB |
| Aggregate SHA256 of all files (sorted `sha256  path` lines) | `bc428efdf765267428d31f5f0d0a2d83094ce6e480512d04b8d82736d6eb0871` |
| ZIP archives | 11, all valid (`zipfile.testzip`), ZIP aggregate SHA256 `0620dd5dd03c108e625edbd2d0373f4c6cfe6d4809898650f005a8f9a5845753` |
| `backups/original_source_archive/` | 3 files present (manifest + 2 original-source ZIPs), untouched |
| `unity_work/corrections/` | 33 files (metrics JSON, 6 areas, 4 connectors, 22 corridors) |
| `diff -rq` pulled tar vs local project | empty |

- This section was added to the already-synced report; the changed file was pushed to Colab and its SHA256 was compared on both sides (equal). No file count change.
- Temporary transfer files (`/tmp/tfv2_part_*`, `/tmp/tf_v2.tar`, `/tmp/chunk*.bin` locally; `/tmp/tf_final3.tar`, `/tmp/tfparts` on Colab) are removed after verification. The T4 session `tf_unity2` stays alive.

## 7. Third sync - 2026-12-23 (Pre-Editor readiness stage, T4 session `tf_unity4`)

The Colab VM was reset before this stage (old `tf_unity2` session and `/opt/unity` were gone). A fresh
T4 session `tf_unity4` was created; all work was done on the local VM copy and synced there for verification.

- Snapshot: `/tmp/tf_preeditor.tar` = 495,411,200 bytes, **1,431 files**, 473 MB,
  SHA256 `f7c0265bed121625a6d45f0b0a42f34d684b35c25c0df0eb017651482e31bab4`.
- Pushed to the T4 session in 12 chunks of 40 MiB (byte count checked after every chunk).
  Remote tar SHA256, file count 1,431 and per-file manifest SHA256
  (`e17939e535db5ed41a16b8dcafa8252e079a881f006aaf48cba48d68edc2d40c`, sha256 of the sorted `sha256sum` list)
  all equal the local values.
- Tar pulled back to the local VM: SHA256 equal; extracted to `/tmp/tfsync_verify`; `diff -rq` against the
  project folder is empty (exit 0).
- Original backups unchanged: `backups/original_source_archive` (2 ZIP + manifest), all 11 ZIP archives in the
  project pass `testzip`; ZIP aggregate SHA256 `0620dd5dd03c108e625edbd2d0373f4c6cfe6d4809898650f005a8f9a5845753`,
  identical to section 6. Backup hashes: exports_base `2a443b462a2541e0...`, tools_layout_textures_docs `7878dcafed40c5db...`.
- After the snapshot, `docs/14_UNITY_SYNC_REPORT.md` (this section) and `exports/unity/unity_preeditor_sync_report.json`
  were added and pushed to the T4 session separately with matching SHA256 (final local tree: 1,432 files).
- Remote copy kept at `/content/tf_preeditor.tar`; extracted copy and temp chunks removed.
  Session `tf_unity4` is alive at the end of the sync. Full data: `exports/unity/unity_preeditor_sync_report.json`.
