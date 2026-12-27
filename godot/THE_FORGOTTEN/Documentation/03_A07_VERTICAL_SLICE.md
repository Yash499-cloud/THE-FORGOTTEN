# 03 — A07 Toy Showroom Vertical Slice

Date: 2026-12-25. Scene: `Scenes/Areas/A07_Toy_Showroom.tscn` (142 nodes, built from real project assets).

## 1. What is in the scene

- **Architecture**: `Assets/Architecture/A07_Showroom.glb` (124 meshes, 6,804 tris) with 187 surface material overrides to 35 PBR `.tres` materials.
- **Collision**: `StaticBody3D "Collision"` with the trimesh from `COL_A07.glb`.
- **Lighting** (`Lighting` group):
  - 8 original A07 ceiling fixtures (warm 2700–3300 K, from `unity_lights.json`), energy from fixture power, 4 with realtime shadows.
  - `Fill_Cold_Center`: very low cold fill (0.55, 0.68, 0.9) so shadows keep shape.
  - `Emergency_Red_A/B`: red accents at the emergency light prop and exit side.
  - `DoorSpill_Cold` ×2: cold spill at the two corridor doorways.
- **Environment** (`Assets/Lighting/A07_Environment.tres`): ACES tonemap, exposure 1.38, soft-light glow, exponential depth fog (density 0.009), colour grade contrast 1.08 / saturation 0.9, ambient colour 0.115/0.125/0.155 @ 1.15. SSAO/SSR/SDFGI/volumetric fog deliberately off (not supported on Mobile).
- **Reflection**: box-projected `ReflectionProbe` covering the room (36 × 7.4 × 32 m), `UPDATE_ONCE`, interior, 0.85 intensity.
- **Camera**: `MainCamera` reproduces the upgrade camera (Blender `-48.3, 93.5, 2.25` → `-65.88, 108.3, 1.27`, 16 mm ≈ 64.7° vertical FOV) with subtle far DOF.
- **Physics layers**: world=1 (only collision body). No player, AI, combat or gameplay logic (out of scope).

## 2. How it was built

```
python3 tools/make_godot_roughness.py Assets/Textures Assets/Textures
godot --headless --path . --import
godot --headless --path . -s res://Scripts/Editor/build_materials.gd
godot --headless --path . -s res://Scripts/Editor/build_a07_scene.gd
```

`Scripts/Editor/build_a07_scene.gd` reads the A07 lights list (copied from `exports/unity/unity_lights.json`), applies material overrides by material name, creates collision/env/probe/camera, and saves the `.tscn`. It is repeatable and re-runnable.

## 3. Godot renders (not Blender)

Rendered by Godot 4.8 itself, **Mobile renderer, Vulkan** (llvmpipe software Vulkan on the T4 runtime under Xvfb, 1280×720):

```
xvfb-run -a godot --path . --rendering-method mobile --rendering-driver vulkan \
  --resolution 1280x720 --audio-driver Dummy -s res://Scripts/Editor/render_shots.gd -- <out_dir>
```

Log line at run time: `Vulkan 1.4.318 - Forward Mobile - Using Device #0: llvmpipe`.

| File | Shot |
| --- | --- |
| `Documentation/Screenshots/a07_01_hero_interior.png` | Hero view from the south-east corner (upgrade camera) |
| `a07_02_wide_elevated.png` | Elevated wide view: floor zones, shelves, NOVA TOYS sign, emergency lights |
| `a07_03_toy_display_detail.png` | Toy display, dolls, clue board, paint stripes |
| `a07_04_clue_board.png` | Sequence clue board area |
| `a07_05_exit_emergency.png` | Emergency light / exit side with red glow and wall sign |

## 4. Issues found by inspecting the Godot renders and fixed

| Pass | Observed in Godot render | Fix |
| --- | --- | --- |
| 1 | Materials missing — flat beige scene | GLB instanced child overrides were not saved in `.tscn` (only 2 ext_resources). Called `root.set_editable_instance(arch, true)` before overriding → 28 ext_resources / 187 overrides saved. |
| 1 | Very dark mid/far room, black props | Fixture energy ÷145 W (was ÷260), ambient 0.55 → 1.15, fill raised, exposure 1.12 → 1.38 |
| 1 | Overblown ceiling halos, heavy bloom | Glow intensity 0.7 → 0.5, bloom 0.1 → 0.04, threshold 1.1 → 1.25 |
| 1 | Whole image soft | DOF far distance 17 m → 24 m, amount 0.045 → 0.03 |
| 2 | Blue floor zone too saturated / toy-like | `U_color_trim` albedo tinted down (0.72, 0.76, 0.80), saturation 0.98 → 0.9, contrast 1.08 |
| 2 | Pure black doorway holes | Two cold door-spill lights added at the north wall doors |
| 2 | Collision shapes not saved | `StaticBody3D` added to root before shapes, owners set after → 1 trimesh shape in scene |

## 5. Known visual limits of this slice

- Source albedo textures are 512 px and the source geometry is stylised low-poly (6.8k tris room). The render is clearly a game room, not photoreal: box furniture, repeated shelves, flat paint stripes.
- Ceiling fixtures create soft hot spots on the ceiling (real omni falloff). Could be reduced with a light projector texture or baked lightmap later.
- No baked LightmapGI in this pass; all light is realtime. No baked AO.
- Screenshots come from software Vulkan (llvmpipe) — colours/tonemap are the same code path as a phone, but performance is not measurable this way.
