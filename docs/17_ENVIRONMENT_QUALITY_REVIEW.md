# THE FORGOTTEN - Environment Quality Review (24 Areas + 24 Corridors)

Generated: 2026-12-23. Data: `exports/unity/unity_environment_quality_review.json`.
Method: review of the existing previews (`exports/final_previews/contact_sheets/CH3_contact.png`,
`CH4_contact.png`, `CORRIDORS_contact.png` and the area/corridor/secret preview folders) plus the upgraded
placement data and the FBX audit counts. **No geometry was added or changed.**

## 1. What the previews show

- Chapter 3 sheet (A13-A18): A13/A14/A15/A18 read well with beams, pillars and equipment rows.
  A16 has a wet reflective floor but the far end is dark. **A17 Cargo Elevator** is dominated by one large
  flat door/wall panel with a few boxes around it; the floor is nearly black.
- Chapter 4 sheet (A19-A24): all rooms are dark grey/blue with rows of similar box-like props.
  A19, A20, A21, A23 show long rows of repeated blocks and large dark floor areas. A22 has the most shelves.
  A24 reads well (central columns, vertical light strips).
- Corridor sheet (24 views): every corridor is the same beige concrete tube with a hazard stripe down the
  centre and a door at the end. C12 is a stair (correct after the rail fix), C16 has water on the floor,
  ELEV is a vertical shaft with a lit panel, PELEV is a dark passage. The repetition gives orientation but
  makes 21 of 24 corridors look nearly identical.

## 2. Area table (sorted by emptiness score)

Score = low prop density + low prop count + low geometry (0 = dense, 1.5+ = sparse).

| Area | Floor m2 | Tris | Objects | Material batches | Props | Prop kinds | Props/100 m2 | Lights | Hue count | Sparse score | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A02 Parking Lot | 2200 | 13586 | 109 | 33 | 12 | 9 | 0.55 | 7 | 3 | 1.23 | low props, low density, repetitive, single route |
| A03 Checkpoint | 192 | 2376 | 76 | 38 | 11 | 11 | 5.73 | 5 | 2 | 1.21 | low geometry, low props, repetitive, low hue variety, single route |
| A17 Cargo Elevator | 320 | 2426 | 78 | 35 | 13 | 12 | 4.06 | 7 | 3 | 1.13 | low geometry, low props, repetitive, single route |
| A14 Pipe Network | 2160 | 8818 | 144 | 37 | 15 | 12 | 0.69 | 8 | 3 | 1.03 | low props, low density, repetitive, single route |
| A16 Flooded Tunnels | 1960 | 6564 | 141 | 38 | 16 | 13 | 0.82 | 8 | 3 | 0.92 | low props, low density |
| A15 Water Treatment | 1936 | 9048 | 152 | 39 | 16 | 13 | 0.83 | 8 | 3 | 0.91 | low props, low density, single route |
| A08 Assembly Hall | 2688 | 5882 | 143 | 40 | 19 | 15 | 0.71 | 8 | 2 | 0.90 | low props, low density, low hue variety, single route |
| A01 Forest Road | 840 | 10868 | 106 | 33 | 11 | 9 | 1.31 | 7 | 3 | 0.79 | low props, repetitive, single route |
| A05 Reception | 528 | 3934 | 102 | 40 | 16 | 14 | 3.03 | 7 | 2 | 0.77 | low props, low hue variety, single route |
| A24 Core | 2640 | 8988 | 147 | 44 | 23 | 17 | 0.87 | 8 | 3 | 0.63 | low density |
| A20 Experiment Chambers | 1976 | 6948 | 144 | 45 | 21 | 16 | 1.06 | 8 | 3 | 0.59 | low density, single route |
| A10 Warehouse | 3264 | 11980 | 208 | 40 | 26 | 16 | 0.80 | 8 | 2 | 0.57 | low density, low hue variety |
| A18 Underground Storage | 2304 | 8908 | 167 | 37 | 23 | 15 | 1.00 | 8 | 3 | 0.55 | low density, single route |
| A04 Loading Dock | 1232 | 5914 | 137 | 40 | 18 | 15 | 1.46 | 8 | 2 | 0.46 | low props, low hue variety, single route |
| A13 Power Station | 1672 | 7296 | 142 | 43 | 21 | 16 | 1.26 | 8 | 3 | 0.46 | single route |
| A23 Security Control | 952 | 4924 | 122 | 41 | 21 | 15 | 2.21 | 8 | 3 | 0.43 | single route |
| A11 Toy Testing Arena | 816 | 5658 | 118 | 37 | 18 | 14 | 2.21 | 7 | 2 | 0.41 | low props, low hue variety, single route |
| A19 Research Wing | 1700 | 6686 | 144 | 43 | 22 | 19 | 1.29 | 8 | 3 | 0.41 | none |
| A06 Office Wing | 936 | 5458 | 133 | 39 | 20 | 13 | 2.14 | 8 | 2 | 0.38 | low hue variety |
| A12 Workshop | 952 | 8788 | 130 | 41 | 18 | 17 | 1.89 | 8 | 2 | 0.36 | low props, low hue variety, single route |
| A09 Packaging Hall | 1344 | 7242 | 155 | 39 | 20 | 16 | 1.49 | 8 | 2 | 0.35 | low hue variety, single route |
| A07 Toy Showroom | 1152 | 6804 | 124 | 35 | 20 | 14 | 1.74 | 8 | 2 | 0.29 | low hue variety, single route |
| A21 Medical Section | 1008 | 6080 | 138 | 43 | 25 | 16 | 2.48 | 8 | 3 | 0.11 | single route |
| A22 Memory Archive | 1408 | 13066 | 165 | 43 | 25 | 17 | 1.78 | 8 | 3 | 0.11 | none |

Note: "props" counts placed upgraded kit props; base environment geometry (cars, shelves, machines)
is in the tris/objects columns only. A02 has 13586 tris but only 12 kit props over 2200 m2, so it scores
sparse by prop density. A19-A23 are no longer the lowest-density rooms after the upgrade pass; they are
still on the watch list because of the visual repetition seen in the CH4 previews.

## 3. Priority list (A17 and A19-A23)

| Area | Visual problem (preview) | Safe improvement with existing assets |
| --- | --- | --- |
| A17 Cargo Elevator | One large flat panel, 13 props, lowest full-FBX tris (2426), black floor | Add 3-4 existing kit props at the shaft sides: `pallet_stack`, `cardboard_box`, `warning_board`, `puddle`; keep the lift door clear; the new per-area fog + ambient lifts the floor |
| A19 Research Wing | Long rows of grey blocks, dark gaps | Add `lab_glassware`, `paper_scatter`, `computer_workstation` near the experiment station; aim one cold key light (`L_A19_0`, already blue) at the clue board |
| A20 Experiment Chambers | Repeated vertical blocks | Add `lab_glassware`, `medical_monitor`, `glass_partition` between chambers; vary chamber fill with `paper_scatter` |
| A21 Medical Section | Large empty floor, bed/cabinet blocks | Add `iv_stand`, `glass_partition`, `broken_chair` near beds; keep the walk lane to the C21 door open |
| A22 Memory Archive | 25 shelf/box props, repeated aisles, most tris (13066) | Story first, not more props: `paper_scatter`, `archive_box` at aisle ends; `crt_monitor` + `computer_workstation` at the memory archive terminal (PZ08). Do not add more shelves (draw-call risk) |
| A23 Security Control | Repeated cabinet blocks | Add `crt_monitor`, `computer_workstation`, `security_camera` at the console wall; `fire_extinguisher` by the door |

These are suggestions. None of these props was placed in this stage: the area meshes are exported Blender
files and would need a Blender re-export, which is out of scope here (no geometry change requested).
The suggested kinds are all existing kit assets in `unity_asset_manifest.json`.

## 4. Corridors

- All 24 corridors use 3 point lights, a hazard floor stripe and the same concrete wall kit
  (`same_3_light_pattern` flag on 24/24). C12 is 31.2 m long (the stair); most others are 7.2-12.6 m.
- Heaviest corridors: C14 (1710 tris), C16 (1518), C23 (1142); lightest: PELEV (574), C03 (586), C02 (598).
- Safe improvements without new geometry: keep the hazard stripe and 3-light pattern for orientation; vary
  one corridor per chapter with an existing prop at the entry or midpoint (e.g. `puddle` in C16 already present
  as wet floor, `broken_chair` + `paper_scatter` in C19/C21, `pallet_stack` in C09/C18).
- ELEV and PELEV already have a distinct identity (shaft panel and bottom passage) and do not need changes.

## 5. Implemented in this stage (Editor script, no geometry change)

1. `ApplyAtmosphere`: each area scene gets its ambient colour and Exponential Squared fog colour/density from
   the world manifest (previously the scenes had Unity default lighting).
2. `AddLights` shadow cap: realtime shadows only on the 2 brightest shadow-flagged lights per area,
   1 per corridor and 1 per secret room (was 7-8 per area). This removes black floor areas caused by
   unshadowed point lights only indirectly, and mainly cuts shadow cost. See `docs/19_PERFORMANCE_RISK_REVIEW.md`.
3. The shadow cap also improves readability: fewer hard shadow blobs on the floor, more of the ambient/fog tone.

## 6. Not done / pending

- No new props or geometry were placed; all prop suggestions wait for a Blender re-export or Editor-time
  prefab placement.
- No in-Unity render was made (license). The visual result of fog, ambient and the shadow cap is unverified.
