# THE FORGOTTEN - World Design Document

## 0. Source of truth note

No existing world layout or source coordinate file was found in the workspace. The 24 area names and chapter order come from the brief. All coordinates, sizes, portals and secret rooms in this document were designed here and are defined in `tools/world_data.py`. That file is the single source of truth. Change it, run `tools/gen_layout.py`, and every derivative file updates.

## 1. Coordinate system

- Layout source: metres, Blender 1 unit = 1 m. Unreal Engine: centimetres, `ue_cm = m * 100`.
- Axes: X east, Y north, Z up. Grid: 2 m. Origin: forest road centre at its north gate (0, 0, 0).
- Floor levels: Chapter 1 and 2 at Z = 0 m. Chapter 3 at Z = -9 m (A18 at Z = -21 m, reached by the cargo elevator). Chapter 4 at Z = -21 m.
- Playable path length (gate A01 to The Core A24): about 890 m of centre-line travel, plus vertical drops of 9 m (stairwell C12) and 12 m (cargo elevator A17).

## 2. World structure

Linear, chapter-based chain of 24 areas, 24 connectors, 6 hidden secret rooms and 53 portals. Chapter -> area chain:

- **Chapter 1 - The Arrival**: A01 Forest Road -> C01 -> A02 Parking Lot -> C02 -> A03 Security Checkpoint -> C03 -> A04 Loading Dock -> C04 -> A05 Main Reception -> C05 -> A06 Office Wing -> C06
- **Chapter 2 - The Playground**: A07 Toy Showroom -> C07 -> A08 Assembly Hall -> C08 -> A09 Packaging Hall -> C09 -> A10 Main Warehouse -> C10 -> A11 Toy Testing Arena -> C11 -> A12 Maintenance Workshop -> C12 (stairwell, -9 m)
- **Chapter 3 - The Descent**: A13 Power Station -> C13 -> A14 Pipe Network -> C14 -> A15 Water Treatment Facility -> C15 -> A16 Flooded Tunnels -> C16 -> A17 Cargo Elevator -> ELEV / PELEV (-21 m) -> A18 Underground Storage -> C18
- **Chapter 4 - The Forgotten Truth**: A19 Research Wing -> C19 -> A20 Experiment Chambers -> C20 -> A21 Medical Section -> C21 -> A22 Memory Archive -> C22 -> A23 Security Control Center -> C23 -> A24 The Core

## 3. Area table (24 areas)

| ID | Area | Ch | Size m (W x D x H) | Floor Z m | UE centre cm (X, Y, Z) | Doors | Secret |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A01 | Forgotten Forest Road | 1 | 14 x 60 x 18 | 0 | 0, -3000, 0 | P01 | - |
| A02 | Abandoned Parking Lot | 1 | 50 x 44 x 10 | 0 | 0, 2800, 0 | P02, P03 | - |
| A03 | Security Checkpoint | 1 | 12 x 16 x 4.5 | 0 | 3900, 4400, 0 | P04, P05 | - |
| A04 | Loading Dock | 1 | 44 x 28 x 11 | 0 | 3500, 7400, 0 | P06, P07 | - |
| A05 | Main Reception | 1 | 24 x 22 x 5.5 | 0 | -900, 7500, 0 | P08, P09 | - |
| A06 | Office Wing | 1 | 36 x 26 x 4.2 | 0 | -1900, 10700, 0 | P10, P11, P48 | S01 |
| A07 | Toy Showroom | 2 | 36 x 32 x 6.5 | 0 | -6500, 10800, 0 | P12, P13 | - |
| A08 | Assembly Hall | 2 | 64 x 42 x 12 | 0 | -7300, 15100, 0 | P14, P15 | - |
| A09 | Packaging Hall | 2 | 24 x 56 x 9 | 0 | -12500, 13600, 0 | P16, P17 | - |
| A10 | Main Warehouse | 2 | 68 x 48 x 13 | 0 | -13100, 7600, 0 | P18, P19, P49 | S02 |
| A11 | Toy Testing Arena | 2 | 24 x 34 x 8 | 0 | -18500, 7700, 0 | P20, P21 | - |
| A12 | Maintenance Workshop | 2 | 34 x 28 x 7 | 0 | -20400, 11600, 0 | P22, P23 | - |
| A13 | Power Station | 3 | 44 x 38 x 10 | -9 | -26700, 11700, -900 | P24, P25 | - |
| A14 | Pipe Network | 3 | 60 x 36 x 4.5 | -9 | -27300, 16200, -900 | P26, P27 | - |
| A15 | Water Treatment Facility | 3 | 44 x 44 x 10 | -9 | -33300, 16600, -900 | P28, P29 | - |
| A16 | Flooded Tunnels | 3 | 70 x 28 x 5 | -9 | -34000, 11800, -900 | P30, P31, P50 | S03 |
| A17 | Cargo Elevator | 3 | 16 x 20 x 7 | -9 | -39100, 11800, -900 | P32, P33 | - |
| A18 | Underground Storage | 3 | 48 x 48 x 8 | -21 | -42300, 12000, -2100 | P35, P36 | - |
| A19 | Research Wing | 4 | 50 x 34 x 6 | -21 | -48200, 12300, -2100 | P37, P38, P51 | S04 |
| A20 | Experiment Chambers | 4 | 52 x 38 x 7 | -21 | -48600, 16500, -2100 | P39, P40 | - |
| A21 | Medical Section | 4 | 36 x 28 x 5 | -21 | -53800, 16600, -2100 | P41, P42 | - |
| A22 | Memory Archive | 4 | 44 x 32 x 6 | -21 | -54800, 12600, -2100 | P43, P44, P52 | S05 |
| A23 | Security Control Center | 4 | 34 x 28 x 5.5 | -21 | -59500, 12600, -2100 | P45, P46 | - |
| A24 | The Core | 4 | 60 x 44 x 14 | -21 | -59500, 17400, -2100 | P47, P53 | S06 |

## 4. Area landmarks

- **A01 Forgotten Forest Road**: Abandoned forest gate; Roadside warning sign; Wooden fence line; Distant lamp posts
- **A02 Abandoned Parking Lot**: Rusted car cluster; Overgrown perimeter fence; Flickering lot lights; Checkpoint access door
- **A03 Security Checkpoint**: Guard booth console; Monitor wall over desk; Lockers
- **A04 Loading Dock**: Loading bay roller doors; Stacked crate rows; Cargo lane markings
- **A05 Main Reception**: Reception counter; Company sign wall; Waiting chairs
- **A06 Office Wing**: Cubicle grid; Collapsed ceiling panel; Hidden storage door (north wall)
- **A07 Toy Showroom**: Toy display islands; Oversized toy blocks; Ominous showroom sign
- **A08 Assembly Hall**: Twin conveyor lines; Overhead crane beams; Machine row
- **A09 Packaging Hall**: Packaging conveyor; Crate stack wall; Racking rows
- **A10 Main Warehouse**: Tall racking aisles; Vault door (south wall); Crate pyramid
- **A11 Toy Testing Arena**: Testing pods ring; Oversized toy blocks; Observation console
- **A12 Maintenance Workshop**: Workbenches; Pipe manifold wall; Tool shelves
- **A13 Power Station**: Main generators; Transformers; Control desks; Mezzanine catwalk
- **A14 Pipe Network**: Pipe manifold crossroads; Valve wheels; Low ceiling bends
- **A15 Water Treatment Facility**: Treatment tanks; Catwalk ring; Pump row
- **A16 Flooded Tunnels**: Shallow water channel; Pipe clusters; Shrine alcove (south wall)
- **A17 Cargo Elevator**: Cargo elevator car; Shaft warning markings; Call console
- **A18 Underground Storage**: Storage rack rows; Crate stacks; Elevator exit passage
- **A19 Research Wing**: Lab tables; Server racks; File room door (south wall)
- **A20 Experiment Chambers**: Test pods; Observation consoles; Monitor walls
- **A21 Medical Section**: Hospital beds; Gurneys; Medicine cabinets
- **A22 Memory Archive**: Archive shelf maze; Server racks; Vault door (south wall)
- **A23 Security Control Center**: Security desk bank; Monitor wall; Server cabinets
- **A24 The Core**: The Core reactor; Observation ring; Core alcove (south wall)

## 5. Connectors (24)

| ID | Name | Kind | Bounds m (x0,y0,x1,y1) | Floor Z | Ceil Z |
| --- | --- | --- | --- | --- | --- |
| C01 | Forest Gate Path | corridor | -3, 0, 3, 6 | 0 | 5.0 |
| C02 | Lot Service Passage | corridor | 25, 42, 33, 46 | 0 | 4.0 |
| C03 | Checkpoint Ramp Hall | corridor | 37, 52, 41, 60 | 0 | 4.5 |
| C04 | Dock Access Tunnel | corridor | 3, 72, 13, 76 | 0 | 4.5 |
| C05 | Reception Back Hall | corridor | -11, 86, -7, 94 | 0 | 4.5 |
| C06 | Office Link Bridge | corridor | -47, 106, -37, 110 | 0 | 4.5 |
| C07 | Showroom Corridor | corridor | -67, 124, -63, 130 | 0 | 4.5 |
| C08 | Assembly Service Corridor | corridor | -113, 148, -105, 152 | 0 | 5.0 |
| C09 | Packaging Ramp | corridor | -127, 100, -123, 108 | 0 | 5.0 |
| C10 | Warehouse Transfer Hall | corridor | -173, 74, -165, 78 | 0 | 5.0 |
| C11 | Testing Wing Corridor | corridor | -191, 94, -187, 102 | 0 | 4.5 |
| C12 | Descent Stairwell | stair | -245, 107, -221, 127 | -9 | 3.5 |
| C13 | Power Station Corridor | corridor | -269, 136, -265, 144 | -9 | 4.5 |
| C14 | Pipe Junction | corridor | -311, 160, -303, 164 | -9 | 4.2 |
| C15 | Treatment Access | corridor | -335, 132, -331, 144 | -9 | 4.5 |
| C16 | Flooded Passage | corridor | -383, 116, -375, 120 | -9 | 4.2 |
| ELEV | Cargo Elevator Shaft | shaft | -395, 114, -389, 122 | -21 | -5.8 |
| PELEV | Elevator Bottom Passage | passage | -399, 114, -395, 122 | -21 | -17.8 |
| C18 | Storage Exit Passage | corridor | -457, 118, -447, 122 | -21 | -16.5 |
| C19 | Research Hallway | corridor | -492, 140, -488, 146 | -21 | -16.5 |
| C20 | Chamber Access | corridor | -520, 163, -512, 167 | -21 | -16.5 |
| C21 | Medical Corridor | corridor | -540, 142, -536, 152 | -21 | -16.5 |
| C22 | Archive Corridor | corridor | -578, 124, -570, 128 | -21 | -16.5 |
| C23 | Core Antechamber | corridor | -597, 140, -593, 152 | -21 | -16.5 |

## 6. Secret rooms (6, hidden doors)

| ID | Name | Parent area | Bounds m (x0,y0,x1,y1) | Floor Z | Height |
| --- | --- | --- | --- | --- | --- |
| S01 | Office Storage Room | A06 | -37, 120, -29, 128 | 0 | 3.5 |
| S02 | Warehouse Vault | A10 | -137, 38, -121, 52 | 0 | 4.5 |
| S03 | Tunnel Shrine | A16 | -359, 86, -345, 104 | -9 | 4.0 |
| S04 | Research File Room | A19 | -507, 88, -495, 106 | -21 | 3.5 |
| S05 | Archive Vault | A22 | -570, 84, -554, 110 | -21 | 4.0 |
| S06 | Core Alcove | A24 | -578, 142, -566, 152 | -21 | 4.0 |

## 7. Atmosphere per area

Every area has an ambient colour, optional fog density and 4-8 point lights in `layout/world_layout.json` (field `lights`, `fog`, `ambient_rgb`). Open-sky areas: A01, A02. Fog is defined for all areas except A05 and A06. Use exponential height fog in UE with the per-area density as a starting value.

## 8. Validation

- Areas: 24, connectors: 24, secret rooms: 6, portals: 53.
- Graph nodes reached from A01: 54 of 54.
- Layout issues: none.
- 3D overlap check: every pair of rectangles tested for plan overlap inside a shared Z range. Exempt: the elevator shaft ELEV and its bottom passage PELEV sit under A17 on purpose.
