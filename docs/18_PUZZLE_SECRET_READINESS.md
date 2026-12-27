# THE FORGOTTEN - Puzzle and Secret-Room Readiness Review

Generated: 2026-12-23. Manifest: `exports/unity/unity_puzzle_room_manifest.json`
(copy inside the Unity project: `unity/THE_FORGOTTEN/Assets/THE_FORGOTTEN/Puzzles/puzzle_room_manifest.json`).
Verification: `tools/unity_preeditor_review.py` scans the real Unity project FBX object names and checks
placement data, the scene manifest and the asset manifest. No gameplay logic, trigger, inventory or code was added.

## 1. Puzzle-to-room reference (8 puzzles, 9 locations)

| Puzzle | Name | Area (scene) | Visual focus (source m) | Required objects: placed count = FBX object count | Preview |
| --- | --- | --- | --- | --- | --- |
| PZ01 | Colour-Coded Security Access | A03 Security Checkpoint | 36.25, 46.25, 0.4 | access_panel 1=1, clue_board_sequence 1=1 | present |
| PZ02 | Missing Fuse / Reception Bus | A05 Main Reception | -9.0, 75.47, 0.4 | fuse_panel 1=1, fuse_item 1=1, clue_board_sequence 1=1 | present |
| PZ03 | Toy Display Sequence | A07 Toy Showroom | -67.32, 108.8, 0.4 | toy_display 1=1, clue_board_sequence 1=1 | present |
| PZ04 | Assembly Machine Sequence | A08 Assembly Hall | -72.95, 151.49, 0.4 | machine_console 3=3, clue_board_sequence 1=1 | present |
| PZ05 | Symbol and Box Matching | A09 Packaging Hall | -125.0, 135.65, 0.4 | clue_board_symbols 1=1, symbol_box_red/blue/yellow/green 1=1 each | present |
| PZ06 | Valve and Pressure Gauge | A12 Maintenance Workshop | -204.58, 116.08, 0.4 | valve_manifold 1=1, pressure_gauge 1=1, clue_board_gauges 1=1 | present |
| PZ07 | Power Switch Arrangement | A13 Power Station | -269.5, 116.6, -8.6 | switchboard 1=1, clue_board_switches 1=1 | present |
| PZ08 | Experiment ID and Archive Access | A19 Research Wing | -482.47, 124.86, -20.6 | lab_console 1=1, clue_board_experiment 1=1, experiment_container 1=1, experiment_container_blue 1=1, experiment_container_red 1=1 | present |
| PZ08 (second step) | Memory archive access | A22 Memory Archive | -548.73, 126.6, -20.6 | memory_archive 1=1, lab_console 1=1, clue_board_experiment 1=1 | present |

How each row was checked (all pass):

- The puzzle marker scene exists in the scene manifest (`type: puzzle`), its name matches the world manifest,
  and its `areas` list equals the puzzle location areas.
- Every required object kind exists in the upgraded placement counts of that area, and the count equals the
  number of `UPG_<area>_<kind>_<n>` objects found in that area FBX inside the Unity project.
- The kind exists in `unity_asset_manifest.json` (a prop prefab exists). Clue boards and the fuse item are
  flagged `is_static: false` (interactive-ready); all six are listed in the manifest.
- The preview PNG exists in `exports/upgraded/previews/puzzles/`.

Notes:

- PZ04 has 3 `machine_console` props in A08 (console, lever station and backup), matching the specification count.
- PZ08 spans two rooms by design: the experiment is identified in A19, then confirmed at the A22 memory archive terminal.
- Clue text, colour order and solution stay in `docs/PUZZLE_SPECIFICATION.md` and `Assets/THE_FORGOTTEN/Puzzles/puzzle_manifest.json`.
  The new manifest adds the verified location data; it does not change any puzzle content.
- Objects are static set-dressing inside the merged area FBX. Interactable trigger volumes and state logic
  are intentionally not implemented yet.

## 2. Secret rooms and hidden documents (6 rooms)

| Secret | Name | Hidden door (portal) | Parent area | Hidden document object (FBX) | Position source m | Preview | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | Office Storage Room | P48 hidden, A06 -> S01 | A06 Office Wing | UPG_S01_hidden_document_0 | -33.0, 124.0, 0.0 | present | OK |
| S02 | Warehouse Vault | P49 hidden, A10 -> S02 | A10 Main Warehouse | UPG_S02_hidden_document_0 | -128.6, 43.6, 0.0 | present | OK |
| S03 | Tunnel Shrine | P50 hidden, A16 -> S03 | A16 Flooded Tunnels | UPG_S03_hidden_document_0 | -350.4, 96.0, -9.0 | present | OK |
| S04 | Research File Room | P51 hidden, A19 -> S04 | A19 Research Wing | UPG_S04_hidden_document_0 | -501.0, 97.0, -21.0 | present | OK |
| S05 | Archive Vault | P52 hidden, A22 -> S05 | A22 Memory Archive | UPG_S05_hidden_document_0 | -562.0, 101.2, -21.0 | present | OK |
| S06 | Core Alcove | P53 hidden, A24 -> S06 | A24 The Core | UPG_S06_hidden_document_0 | -571.2, 147.4, -21.0 | present | OK |

Checks per secret room (all pass):

- Secret scene exists (`type: secret_room`), its `parent_area` equals the layout parent area, the parent area
  lists the secret in its `connected` list (symmetric adjacency), and a `hidden` portal exists from that parent.
- The placement data has exactly one `hidden_document` in the room, and the secret FBX contains exactly one
  `UPG_<id>_hidden_document_0` object.
- The document position matches the room focal point (e.g. S01 focal -33.0, 124.0, 0.25 vs prop at z 0.0, 0.25 m above the floor).
- The room has 2 point lights, a preview image, and a story/theme entry in the upgraded placement data
  (e.g. S01 "Whistleblower's filing cache", S04 "Experiment 07 file room").
- The Unity-world position (x, z, -y) is stored in the manifest for future pickup placement.

No document pickup, readable note UI or unlock logic exists yet. The hidden document is a physical prop with
a readable texture on the mesh; the lore text is in the placement `story` / `reason` fields (copied into the manifest).

## 3. Status

- Prepared: 8-puzzle and 6-secret-room reference manifest, with scene, focus point, FBX object names and positions.
- Tested (static): all 8 puzzles, 9 locations, 6 secret rooms and 6 hidden documents pass; 0 errors in
  `tools/unity_preeditor_review.py`.
- Pending: in-Editor visual confirmation after import (license blocked); gameplay logic (deliberately not implemented).
