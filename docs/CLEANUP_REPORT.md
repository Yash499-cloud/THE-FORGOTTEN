# THE FORGOTTEN - Safe Cleanup Report

Generated: 2026-12-21.

## 1. Method
- Compared SHA256 (via md5 for speed) across all project files to find exact duplicates.
- Identified obsolete intermediate files: Blender auto-saves (`.blend1`) and Python bytecode caches (`__pycache__`).
- Verified each candidate had its required content in the latest project before deletion.
- Did not delete any file whose importance was uncertain.

## 2. Files deleted

| Category | Count | Bytes recovered | Reason |
| --- | --- | --- | --- |
| Blender auto-save (`.blend1`) | 6 | 10,552,156 | Redundant previous-version saves; matching `.blend` exists for each |
| Python bytecode cache (`__pycache__`) | 1 dir (9 .pyc) | ~493,568 | Regenerable by Python; not source |
| Total | 7 items | ~11,045,724 | |

Deleted files list:
- `exports/blend/connectors/CH1_Connectors.blend1`
- `exports/blend/connectors/CH2_Connectors.blend1`
- `exports/blend/connectors/CH3_Connectors.blend1`
- `exports/blend/connectors/CH4_Connectors.blend1`
- `exports/upgraded/blend/ModularAssets_upgraded.blend1`
- `exports/upgraded/blend/areas/A03_Checkpoint.blend1`
- `tools/__pycache__/` (9 `.pyc`)

## 3. Duplicate files identified
None. A full hash comparison of all project files (excluding backups) found 0 exact duplicate files. No two files shared the same hash.

## 4. Space recovered
- Before cleanup: 450,593,223 bytes
- After cleanup: 439,553,580 bytes
- Recovered: 11,039,643 bytes (~10.5 MB)

## 5. Files preserved (intentionally)
- All original source ZIP archives in `backups/original_source_archive/` (permanent).
- All 29 base `.blend` and 29 upgraded `.blend` source files.
- All 388 FBX files (base + upgraded, including LODs).
- All textures (original + upgraded atlases).
- All JSON placement/world data.
- All documentation (original 01-07 + new reports).
- All renders and previews.
- All dist/ ZIPs.
- All tools/scripts.
- `exports/renders/before/` (original render backup) - unique, preserved.
- `exports/final_previews/` (original gallery) - unique, preserved.

## 6. Uncertain files intentionally retained
- `exports/renders/before/` (24 PNG) - could be considered redundant with current renders, but it is the only pre-detail-pass render backup. Retained.
- `dist/` (6 ZIPs) - distribution archives; retained as delivery artifacts.
- `exports/final_previews/` (2 ZIPs + 143 files) - original visual gallery; retained.
- No file was deleted merely because its name looked old. Every deletion was verified against a matching source file.

## 7. Verification
- All `.blend1` deletions verified: each had a matching `.blend` present (0 orphans).
- `__pycache__` deletion verified: Python scripts still importable (recreated on demand).
- No source data, documentation, or unique deliverable was lost.
