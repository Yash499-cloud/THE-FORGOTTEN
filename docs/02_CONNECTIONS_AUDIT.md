# THE FORGOTTEN - Portal and Connection Audit

All 53 portals are defined in `tools/world_data.py` (`PORTALS`). Each portal was checked by `tools/gen_layout.py`:

1. The portal plane lies on the boundary wall of BOTH connected nodes.
2. The opening span lies fully inside the wall span (no door cut through a corner).
3. The portal floor Z equals the floor Z of both nodes (stairwell C12 allows its upper landing Z = 0).
4. Door height fits inside the node height.
5. No 3D overlap between any two nodes (except the elevator shaft under A17, by design).
6. BFS from A01 reaches every node: 54 / 54. Result: PASS.

## Door / portal table

| Portal | Kind | From | To | Axis | Plane m | Centre m | Z m | Width m | Height m | UE gap cm (X, Y, Z) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P01 | walk | A01 | C01 | y | 0 | 0 | 0 | 5.0 | 4.5 | 0, 0, 0 |
| P02 | walk | C01 | A02 | y | 6 | 0 | 0 | 5.0 | 4.5 | 0, 600, 0 |
| P03 | walk | A02 | C02 | x | 25 | 44 | 0 | 2.4 | 3.0 | 2500, 4400, 0 |
| P04 | walk | C02 | A03 | x | 33 | 44 | 0 | 2.4 | 3.0 | 3300, 4400, 0 |
| P05 | walk | A03 | C03 | y | 52 | 39 | 0 | 2.4 | 3.0 | 3900, 5200, 0 |
| P06 | walk | C03 | A04 | y | 60 | 39 | 0 | 4.0 | 4.0 | 3900, 6000, 0 |
| P07 | walk | A04 | C04 | x | 13 | 74 | 0 | 2.4 | 3.0 | 1300, 7400, 0 |
| P08 | walk | C04 | A05 | x | 3 | 74 | 0 | 2.4 | 3.0 | 300, 7400, 0 |
| P09 | walk | A05 | C05 | y | 86 | -9 | 0 | 2.4 | 3.0 | -900, 8600, 0 |
| P10 | walk | C05 | A06 | y | 94 | -9 | 0 | 2.4 | 3.0 | -900, 9400, 0 |
| P11 | walk | A06 | C06 | x | -37 | 108 | 0 | 2.4 | 3.0 | -3700, 10800, 0 |
| P12 | walk | C06 | A07 | x | -47 | 108 | 0 | 2.4 | 3.0 | -4700, 10800, 0 |
| P13 | walk | A07 | C07 | y | 124 | -65 | 0 | 2.4 | 3.0 | -6500, 12400, 0 |
| P14 | walk | C07 | A08 | y | 130 | -65 | 0 | 2.4 | 3.0 | -6500, 13000, 0 |
| P15 | walk | A08 | C08 | x | -105 | 150 | 0 | 2.4 | 3.0 | -10500, 15000, 0 |
| P16 | walk | C08 | A09 | x | -113 | 150 | 0 | 2.4 | 3.0 | -11300, 15000, 0 |
| P17 | walk | A09 | C09 | y | 108 | -125 | 0 | 2.4 | 3.0 | -12500, 10800, 0 |
| P18 | walk | C09 | A10 | y | 100 | -125 | 0 | 2.4 | 3.0 | -12500, 10000, 0 |
| P19 | walk | A10 | C10 | x | -165 | 76 | 0 | 2.4 | 3.0 | -16500, 7600, 0 |
| P20 | walk | C10 | A11 | x | -173 | 76 | 0 | 2.4 | 3.0 | -17300, 7600, 0 |
| P21 | walk | A11 | C11 | y | 94 | -189 | 0 | 2.4 | 3.0 | -18900, 9400, 0 |
| P22 | walk | C11 | A12 | y | 102 | -189 | 0 | 2.4 | 3.0 | -18900, 10200, 0 |
| P23 | walk | A12 | C12 | x | -221 | 116 | 0 | 2.4 | 3.0 | -22100, 11600, 0 |
| P24 | walk | C12 | A13 | x | -245 | 116 | -9 | 2.4 | 3.0 | -24500, 11600, -900 |
| P25 | walk | A13 | C13 | y | 136 | -267 | -9 | 2.4 | 3.0 | -26700, 13600, -900 |
| P26 | walk | C13 | A14 | y | 144 | -267 | -9 | 2.4 | 3.0 | -26700, 14400, -900 |
| P27 | walk | A14 | C14 | x | -303 | 162 | -9 | 2.4 | 3.0 | -30300, 16200, -900 |
| P28 | walk | C14 | A15 | x | -311 | 162 | -9 | 2.4 | 3.0 | -31100, 16200, -900 |
| P29 | walk | A15 | C15 | y | 144 | -333 | -9 | 2.4 | 3.0 | -33300, 14400, -900 |
| P30 | walk | C15 | A16 | y | 132 | -333 | -9 | 2.4 | 3.0 | -33300, 13200, -900 |
| P31 | walk | A16 | C16 | x | -375 | 118 | -9 | 2.4 | 3.0 | -37500, 11800, -900 |
| P32 | walk | C16 | A17 | x | -383 | 118 | -9 | 2.4 | 3.0 | -38300, 11800, -900 |
| P33 | elevator | A17 | ELEV | z | -9 | 118 | -9 | 3.0 | 3.0 | 11800, -900, -900 |
| P34 | elevator | ELEV | PELEV | x | -395 | 118 | -21 | 2.4 | 3.0 | -39500, 11800, -2100 |
| P35 | walk | PELEV | A18 | x | -399 | 118 | -21 | 2.4 | 3.0 | -39900, 11800, -2100 |
| P36 | walk | A18 | C18 | x | -447 | 120 | -21 | 2.4 | 3.0 | -44700, 12000, -2100 |
| P37 | walk | C18 | A19 | x | -457 | 120 | -21 | 2.4 | 3.0 | -45700, 12000, -2100 |
| P38 | walk | A19 | C19 | y | 140 | -490 | -21 | 2.4 | 3.0 | -49000, 14000, -2100 |
| P39 | walk | C19 | A20 | y | 146 | -490 | -21 | 2.4 | 3.0 | -49000, 14600, -2100 |
| P40 | walk | A20 | C20 | x | -512 | 165 | -21 | 2.4 | 3.0 | -51200, 16500, -2100 |
| P41 | walk | C20 | A21 | x | -520 | 165 | -21 | 2.4 | 3.0 | -52000, 16500, -2100 |
| P42 | walk | A21 | C21 | y | 152 | -538 | -21 | 2.4 | 3.0 | -53800, 15200, -2100 |
| P43 | walk | C21 | A22 | y | 142 | -538 | -21 | 2.4 | 3.0 | -53800, 14200, -2100 |
| P44 | walk | A22 | C22 | x | -570 | 126 | -21 | 2.4 | 3.0 | -57000, 12600, -2100 |
| P45 | walk | C22 | A23 | x | -578 | 126 | -21 | 2.4 | 3.0 | -57800, 12600, -2100 |
| P46 | walk | A23 | C23 | y | 140 | -595 | -21 | 2.4 | 3.0 | -59500, 14000, -2100 |
| P47 | walk | C23 | A24 | y | 152 | -595 | -21 | 2.4 | 3.0 | -59500, 15200, -2100 |
| P48 | hidden | A06 | S01 | y | 120 | -33 | 0 | 1.6 | 2.4 | -3300, 12000, 0 |
| P49 | hidden | A10 | S02 | y | 52 | -129 | 0 | 1.6 | 2.4 | -12900, 5200, 0 |
| P50 | hidden | A16 | S03 | y | 104 | -352 | -9 | 1.6 | 2.4 | -35200, 10400, -900 |
| P51 | hidden | A19 | S04 | y | 106 | -501 | -21 | 1.6 | 2.4 | -50100, 10600, -2100 |
| P52 | hidden | A22 | S05 | y | 110 | -562 | -21 | 1.6 | 2.4 | -56200, 11000, -2100 |
| P53 | hidden | A24 | S06 | y | 152 | -572 | -21 | 1.6 | 2.4 | -57200, 15200, -2100 |

## Vertical connections

- **C12 Descent Stairwell** (P23 upper at Z = 0 m, P24 lower at Z = -9 m): 16 solid steps, 16 m run, 9 m drop, top landing and bottom landing, handrails.
- **A17 Cargo Elevator** (P33 vertical link A17 -> ELEV, P34 ELEV -> PELEV, P35 PELEV -> A18): elevator car inside the shaft; A17 floor has a real opening (4-piece floor slab); shaft runs Z = -21 m to -5.8 m.

## Hidden doors (secret rooms)

P48-P53 are 1.6 m x 2.4 m hidden portals connecting A06->S01, A10->S02, A16->S03, A19->S04, A22->S05, A24->S06. Each secret room is fully enclosed except for its hidden door.
