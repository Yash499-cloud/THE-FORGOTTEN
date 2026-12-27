# THE FORGOTTEN - Unity World Structure and Scenes

Generated: 2026-12-22. World layout is **unchanged** (`layout/world_layout.json`, `tools/world_data.py` authoritative).
Counts: 24 areas, 24 corridors, 6 secret rooms, 53 portals, 8 puzzle setups, 67 scenes.

## 1. Coordinate conversion (source -> Unity)

- Source layout: metres, Z-up (Blender / Unreal convention).
- Unity: metres, Y-up, left-handed. The Unity FBX importer flips X for handedness.
- Position: `unity_pos = [-x, z, -y]`. Yaw: `unity_rot_y = -rot_z_deg`.
- Example: A01 centre (0, -30, 0) source -> (0, 0, 30) Unity.
- All manifests (`exports/unity/unity_world_manifest.json`, `unity_world_placement.json`) give both source values and Unity values. Area/corridor/secret FBX and collision FBX already sit in world space, so scene instances use position (0,0,0) and no rotation.

## 2. Proposed scene structure (67 scenes, all in `Assets/THE_FORGOTTEN/Scenes/`)

- **Boot** (persistent): global settings, streaming controller (`TheForgottenStreamingController`), future global post volume and audio listener.
- **Chapter scenes** (4, additive): `Chapter01_TheArrival`, `Chapter02_ThePlayground`, `Chapter03_TheDescent`, `Chapter04_TheForgottenTruth`. Each holds the chapter connector collision (`COL_CHn_upgrade.fbx`).
- **Area scenes** (24, additive): one per area, containing area FBX + area collision + area lights + light probes + reflection probe.
- **Corridor scenes** (24, additive): one per corridor (`C01..C23`, `ELEV`, `PELEV`), containing split corridor FBX + its lights.
- **Secret room scenes** (6, additive): `S01..S04`, etc., containing split secret FBX + its lights.
- **Puzzle scenes** (8, additive): puzzle marker scenes (`PZ01..PZ08`); the puzzle props already exist in the area meshes, the marker scene is reserved for future trigger/clue objects.

Why this split: an area + its connected corridor/secret scenes is a closed, small load unit (one area FBX is ~0.2-0.4 MB, < 14k tris). Chapter scenes group the collision of connector rooms.

### Scene list

| Scene | Type | ID | Chapter | Additive | Connected |
| --- | --- | --- | --- | --- | --- |
| Boot | persistent | - | 0 | no | - |
| Chapter01_TheArrival | chapter | - | 1 | no | - |
| Chapter02_ThePlayground | chapter | - | 2 | no | - |
| Chapter03_TheDescent | chapter | - | 3 | no | - |
| Chapter04_TheForgottenTruth | chapter | - | 4 | no | - |
| Area_A01_Forgotten_Forest_Road | area | A01 | 1 | yes | C01 |
| Area_A02_Abandoned_Parking_Lot | area | A02 | 1 | yes | C01, C02 |
| Area_A03_Security_Checkpoint | area | A03 | 1 | yes | C02, C03 |
| Area_A04_Loading_Dock | area | A04 | 1 | yes | C03, C04 |
| Area_A05_Main_Reception | area | A05 | 1 | yes | C04, C05 |
| Area_A06_Office_Wing | area | A06 | 1 | yes | C05, C06, S01 |
| Area_A07_Toy_Showroom | area | A07 | 2 | yes | C06, C07 |
| Area_A08_Assembly_Hall | area | A08 | 2 | yes | C07, C08 |
| Area_A09_Packaging_Hall | area | A09 | 2 | yes | C08, C09 |
| Area_A10_Main_Warehouse | area | A10 | 2 | yes | C09, C10, S02 |
| Area_A11_Toy_Testing_Arena | area | A11 | 2 | yes | C10, C11 |
| Area_A12_Maintenance_Workshop | area | A12 | 2 | yes | C11, C12 |
| Area_A13_Power_Station | area | A13 | 3 | yes | C12, C13 |
| Area_A14_Pipe_Network | area | A14 | 3 | yes | C13, C14 |
| Area_A15_Water_Treatment_Facility | area | A15 | 3 | yes | C14, C15 |
| Area_A16_Flooded_Tunnels | area | A16 | 3 | yes | C15, C16, S03 |
| Area_A17_Cargo_Elevator | area | A17 | 3 | yes | C16, ELEV |
| Area_A18_Underground_Storage | area | A18 | 3 | yes | C18, PELEV |
| Area_A19_Research_Wing | area | A19 | 4 | yes | C18, C19, S04 |
| Area_A20_Experiment_Chambers | area | A20 | 4 | yes | C19, C20 |
| Area_A21_Medical_Section | area | A21 | 4 | yes | C20, C21 |
| Area_A22_Memory_Archive | area | A22 | 4 | yes | C21, C22, S05 |
| Area_A23_Security_Control_Center | area | A23 | 4 | yes | C22, C23 |
| Area_A24_The_Core | area | A24 | 4 | yes | C23, S06 |
| Corridor_C01_Forest_Gate_Path | corridor | C01 | 1 | yes | A01, A02 |
| Corridor_C02_Lot_Service_Passage | corridor | C02 | 1 | yes | A02, A03 |
| Corridor_C03_Checkpoint_Ramp_Hall | corridor | C03 | 1 | yes | A03, A04 |
| Corridor_C04_Dock_Access_Tunnel | corridor | C04 | 1 | yes | A04, A05 |
| Corridor_C05_Reception_Back_Hall | corridor | C05 | 1 | yes | A05, A06 |
| Corridor_C06_Office_Link_Bridge | corridor | C06 | 1 | yes | A06, A07 |
| Corridor_C07_Showroom_Corridor | corridor | C07 | 2 | yes | A07, A08 |
| Corridor_C08_Assembly_Service_Corridor | corridor | C08 | 2 | yes | A08, A09 |
| Corridor_C09_Packaging_Ramp | corridor | C09 | 2 | yes | A09, A10 |
| Corridor_C10_Warehouse_Transfer_Hall | corridor | C10 | 2 | yes | A10, A11 |
| Corridor_C11_Testing_Wing_Corridor | corridor | C11 | 2 | yes | A11, A12 |
| Corridor_C12_Descent_Stairwell | corridor | C12 | 3 | yes | A12, A13 |
| Corridor_C13_Power_Station_Corridor | corridor | C13 | 3 | yes | A13, A14 |
| Corridor_C14_Pipe_Junction | corridor | C14 | 3 | yes | A14, A15 |
| Corridor_C15_Treatment_Access | corridor | C15 | 3 | yes | A15, A16 |
| Corridor_C16_Flooded_Passage | corridor | C16 | 3 | yes | A16, A17 |
| Corridor_ELEV_Cargo_Elevator_Shaft | corridor | ELEV | 3 | yes | A17, PELEV |
| Corridor_PELEV_Elevator_Bottom_Passage | corridor | PELEV | 3 | yes | A18, ELEV |
| Corridor_C18_Storage_Exit_Passage | corridor | C18 | 3 | yes | A18, A19 |
| Corridor_C19_Research_Hallway | corridor | C19 | 4 | yes | A19, A20 |
| Corridor_C20_Chamber_Access | corridor | C20 | 4 | yes | A20, A21 |
| Corridor_C21_Medical_Corridor | corridor | C21 | 4 | yes | A21, A22 |
| Corridor_C22_Archive_Corridor | corridor | C22 | 4 | yes | A22, A23 |
| Corridor_C23_Core_Antechamber | corridor | C23 | 4 | yes | A23, A24 |
| Secret_S01_Office_Storage_Room | secret_room | S01 | 1 | yes | A06 |
| Secret_S02_Warehouse_Vault | secret_room | S02 | 2 | yes | A10 |
| Secret_S03_Tunnel_Shrine | secret_room | S03 | 3 | yes | A16 |
| Secret_S04_Research_File_Room | secret_room | S04 | 4 | yes | A19 |
| Secret_S05_Archive_Vault | secret_room | S05 | 4 | yes | A22 |
| Secret_S06_Core_Alcove | secret_room | S06 | 4 | yes | A24 |
| Puzzle_PZ01_Colour_Coded_Security_Access | puzzle | PZ01 | - | yes | - |
| Puzzle_PZ02_Missing_Fuse_Reception_Bus | puzzle | PZ02 | - | yes | - |
| Puzzle_PZ03_Toy_Display_Sequence | puzzle | PZ03 | - | yes | - |
| Puzzle_PZ04_Assembly_Machine_Sequence | puzzle | PZ04 | - | yes | - |
| Puzzle_PZ05_Symbol_and_Box_Matching | puzzle | PZ05 | - | yes | - |
| Puzzle_PZ06_Valve_and_Pressure_Gauge | puzzle | PZ06 | - | yes | - |
| Puzzle_PZ07_Power_Switch_Arrangement | puzzle | PZ07 | - | yes | - |
| Puzzle_PZ08_Experiment_ID_and_Archive_Access | puzzle | PZ08 | - | yes | - |

### Areas

| ID | Name | Ch | Scene | Unity centre (m) | Floor Y | Height | Connected |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | Forgotten Forest Road | 1 | Area_A01_Forgotten_Forest_Road | [-0.0, 0, 30.0] | 0 | 18 | C01 |
| A02 | Abandoned Parking Lot | 1 | Area_A02_Abandoned_Parking_Lot | [-0.0, 0, -28.0] | 0 | 10 | C01, C02 |
| A03 | Security Checkpoint | 1 | Area_A03_Security_Checkpoint | [-39.0, 0, -44.0] | 0 | 4.5 | C02, C03 |
| A04 | Loading Dock | 1 | Area_A04_Loading_Dock | [-35.0, 0, -74.0] | 0 | 11 | C03, C04 |
| A05 | Main Reception | 1 | Area_A05_Main_Reception | [9.0, 0, -75.0] | 0 | 5.5 | C04, C05 |
| A06 | Office Wing | 1 | Area_A06_Office_Wing | [19.0, 0, -107.0] | 0 | 4.2 | C05, C06, S01 |
| A07 | Toy Showroom | 2 | Area_A07_Toy_Showroom | [65.0, 0, -108.0] | 0 | 6.5 | C06, C07 |
| A08 | Assembly Hall | 2 | Area_A08_Assembly_Hall | [73.0, 0, -151.0] | 0 | 12 | C07, C08 |
| A09 | Packaging Hall | 2 | Area_A09_Packaging_Hall | [125.0, 0, -136.0] | 0 | 9 | C08, C09 |
| A10 | Main Warehouse | 2 | Area_A10_Main_Warehouse | [131.0, 0, -76.0] | 0 | 13 | C09, C10, S02 |
| A11 | Toy Testing Arena | 2 | Area_A11_Toy_Testing_Arena | [185.0, 0, -77.0] | 0 | 8 | C10, C11 |
| A12 | Maintenance Workshop | 2 | Area_A12_Maintenance_Workshop | [204.0, 0, -116.0] | 0 | 7 | C11, C12 |
| A13 | Power Station | 3 | Area_A13_Power_Station | [267.0, -9, -117.0] | -9 | 10 | C12, C13 |
| A14 | Pipe Network | 3 | Area_A14_Pipe_Network | [273.0, -9, -162.0] | -9 | 4.5 | C13, C14 |
| A15 | Water Treatment Facility | 3 | Area_A15_Water_Treatment_Facility | [333.0, -9, -166.0] | -9 | 10 | C14, C15 |
| A16 | Flooded Tunnels | 3 | Area_A16_Flooded_Tunnels | [340.0, -9, -118.0] | -9 | 5 | C15, C16, S03 |
| A17 | Cargo Elevator | 3 | Area_A17_Cargo_Elevator | [391.0, -9, -118.0] | -9 | 7 | C16, ELEV |
| A18 | Underground Storage | 3 | Area_A18_Underground_Storage | [423.0, -21, -120.0] | -21 | 8 | C18, PELEV |
| A19 | Research Wing | 4 | Area_A19_Research_Wing | [482.0, -21, -123.0] | -21 | 6 | C18, C19, S04 |
| A20 | Experiment Chambers | 4 | Area_A20_Experiment_Chambers | [486.0, -21, -165.0] | -21 | 7 | C19, C20 |
| A21 | Medical Section | 4 | Area_A21_Medical_Section | [538.0, -21, -166.0] | -21 | 5 | C20, C21 |
| A22 | Memory Archive | 4 | Area_A22_Memory_Archive | [548.0, -21, -126.0] | -21 | 6 | C21, C22, S05 |
| A23 | Security Control Center | 4 | Area_A23_Security_Control_Center | [595.0, -21, -126.0] | -21 | 5.5 | C22, C23 |
| A24 | The Core | 4 | Area_A24_The_Core | [595.0, -21, -174.0] | -21 | 14 | C23, S06 |

### Corridors

| ID | Name | Kind | Ch | Scene | Connected |
| --- | --- | --- | --- | --- | --- |
| C01 | Forest Gate Path | corridor | 1 | Corridor_C01_Forest_Gate_Path | A01, A02 |
| C02 | Lot Service Passage | corridor | 1 | Corridor_C02_Lot_Service_Passage | A02, A03 |
| C03 | Checkpoint Ramp Hall | corridor | 1 | Corridor_C03_Checkpoint_Ramp_Hall | A03, A04 |
| C04 | Dock Access Tunnel | corridor | 1 | Corridor_C04_Dock_Access_Tunnel | A04, A05 |
| C05 | Reception Back Hall | corridor | 1 | Corridor_C05_Reception_Back_Hall | A05, A06 |
| C06 | Office Link Bridge | corridor | 1 | Corridor_C06_Office_Link_Bridge | A06, A07 |
| C07 | Showroom Corridor | corridor | 2 | Corridor_C07_Showroom_Corridor | A07, A08 |
| C08 | Assembly Service Corridor | corridor | 2 | Corridor_C08_Assembly_Service_Corridor | A08, A09 |
| C09 | Packaging Ramp | corridor | 2 | Corridor_C09_Packaging_Ramp | A09, A10 |
| C10 | Warehouse Transfer Hall | corridor | 2 | Corridor_C10_Warehouse_Transfer_Hall | A10, A11 |
| C11 | Testing Wing Corridor | corridor | 2 | Corridor_C11_Testing_Wing_Corridor | A11, A12 |
| C12 | Descent Stairwell | stair | 3 | Corridor_C12_Descent_Stairwell | A12, A13 |
| C13 | Power Station Corridor | corridor | 3 | Corridor_C13_Power_Station_Corridor | A13, A14 |
| C14 | Pipe Junction | corridor | 3 | Corridor_C14_Pipe_Junction | A14, A15 |
| C15 | Treatment Access | corridor | 3 | Corridor_C15_Treatment_Access | A15, A16 |
| C16 | Flooded Passage | corridor | 3 | Corridor_C16_Flooded_Passage | A16, A17 |
| ELEV | Cargo Elevator Shaft | shaft | 3 | Corridor_ELEV_Cargo_Elevator_Shaft | A17, PELEV |
| PELEV | Elevator Bottom Passage | passage | 3 | Corridor_PELEV_Elevator_Bottom_Passage | A18, ELEV |
| C18 | Storage Exit Passage | corridor | 3 | Corridor_C18_Storage_Exit_Passage | A18, A19 |
| C19 | Research Hallway | corridor | 4 | Corridor_C19_Research_Hallway | A19, A20 |
| C20 | Chamber Access | corridor | 4 | Corridor_C20_Chamber_Access | A20, A21 |
| C21 | Medical Corridor | corridor | 4 | Corridor_C21_Medical_Corridor | A21, A22 |
| C22 | Archive Corridor | corridor | 4 | Corridor_C22_Archive_Corridor | A22, A23 |
| C23 | Core Antechamber | corridor | 4 | Corridor_C23_Core_Antechamber | A23, A24 |

### Secret rooms

| ID | Name | Parent | Ch | Scene |
| --- | --- | --- | --- | --- |
| S01 | Office Storage Room | A06 | 1 | Secret_S01_Office_Storage_Room |
| S02 | Warehouse Vault | A10 | 2 | Secret_S02_Warehouse_Vault |
| S03 | Tunnel Shrine | A16 | 3 | Secret_S03_Tunnel_Shrine |
| S04 | Research File Room | A19 | 4 | Secret_S04_Research_File_Room |
| S05 | Archive Vault | A22 | 4 | Secret_S05_Archive_Vault |
| S06 | Core Alcove | A24 | 4 | Secret_S06_Core_Alcove |

### Puzzle scenes

| ID | Puzzle | Scene | Areas |
| --- | --- | --- | --- |
| PZ01 | Colour-Coded Security Access | Puzzle_PZ01_Colour_Coded_Security_Access | A03 |
| PZ02 | Missing Fuse / Reception Bus | Puzzle_PZ02_Missing_Fuse_Reception_Bus | A05 |
| PZ03 | Toy Display Sequence | Puzzle_PZ03_Toy_Display_Sequence | A07 |
| PZ04 | Assembly Machine Sequence | Puzzle_PZ04_Assembly_Machine_Sequence | A08 |
| PZ05 | Symbol and Box Matching | Puzzle_PZ05_Symbol_and_Box_Matching | A09 |
| PZ06 | Valve and Pressure Gauge | Puzzle_PZ06_Valve_and_Pressure_Gauge | A12 |
| PZ07 | Power Switch Arrangement | Puzzle_PZ07_Power_Switch_Arrangement | A13 |
| PZ08 | Experiment ID and Archive Access | Puzzle_PZ08_Experiment_ID_and_Archive_Access | A19, A22 |

## 3. Additive scene loading

1. Start `Boot` (build index 0, persistent).
2. Load chapter scene additively (`Chapter01_TheArrival`).
3. When the player approaches an area, load `Area_Axx_*` plus its connected corridor/secret scenes (`TheForgottenStreamingController.LoadWithConnections("A01")`).
4. Unload an area when the player is 45 m away (load distance 25 m, unload distance 45 m — current placeholder values; tune later).
5. Adjacency comes from the 53 portals, not from guessed names. See `connected` lists above and in `unity_world_manifest.json`.

## 4. Addressables (recommended for later Android memory control)

Not required to boot the scenes — the runtime script uses plain `SceneManager` additive loading. For Android memory control:
- **Groups**: `Boot + Chapter01..04` built-in (tiny); `Areas/<chapter>` (6 area scenes per group); `Corridors/<chapter>` (corridor + secret scenes); `Props` (shared prefab dependencies); `Shared/Textures` (30 PNG, shared dependency bundle).
- **Labels**: `area:A01..A24`, `chapter:1..4`, `corridor`, `secret`, `puzzle`.
- **Load plan**: load the current chapter group and the next chapter's area labels on demand; unload the previous chapter group when the player is one room past a chapter portal.
- The package `com.unity.addressables` 2.10.4 is listed in `Packages/manifest.json`; create the Addressables settings in the Editor (Window > Asset Management > Addressables > Groups > Create Addressables Settings) and add the labels above. Nothing is pre-built here.

## 5. World placement manifest

`exports/unity/unity_world_placement.json` lists 142 placed prop entries in 30 rooms with `kind`, `pos_unity`, `rot_y`, `scale`, `collider` and the source coordinates. The upgraded area FBX already contain these props; this manifest is for prefab re-instantiation, GPU instancing or BatchRendererGroup work later. Placement data and layout were not modified.
