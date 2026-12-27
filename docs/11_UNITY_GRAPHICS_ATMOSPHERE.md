# THE FORGOTTEN - Unity URP Graphics and Atmosphere Plan

Generated: 2026-12-22. Goal: keep the realistic dark horror look of the existing areas. No flat or cartoon shading.
No Unity render was performed (editor license not activated); this is the URP setup plan plus the data already extracted from the Blender scenes.

## 1. PBR materials (realistic look)

- 53 URP/Lit materials from `urp_material_map.json` (13 base `M_*`, 40 upgraded `U_*`), all metallic-workflow PBR with albedo + normal maps.
- Surface response: wet floor `U_concrete`/`M_wet` (smoothness 0.25-0.94), water `U_water`/`M_water` (smoothness 0.94, transparent 0.85), dirty glass `U_glass_dirty`, rust `U_rust`/`U_rust_orange` (metallic 0.20-0.25, roughness 0.78-0.82), dark steel `U_steel_dark` (metallic 0.60).
- Emissive fixtures (`U_em_red`, `U_em_amber`, `U_em_cold`, `U_em_green`, screen materials) drive the light sources; keep bloom low so edges stay sharp.
- Swatch trim atlas (`T_ColorTrim_D`) and stain atlas (`T_Stain_Atlas`, alpha) add colour bands, hazard stripes, stains and puddle decals already present in the meshes.

## 2. Lighting data extracted from the upgraded Blender scenes

- 268 lights in 54 rooms (`exports/unity/unity_lights.json`, `Assets/THE_FORGOTTEN/Lighting/unity_lights.json`) with name, type, Blender position, Unity position, colour, watt value and shadow flag.
- Light count per area stays in the existing budget: 7-8 point lights per area, 2-3 per corridor/secret room.
- Initial Unity mapping used by the Editor script: `intensity = clamp(power_w / 60, 0.8, 12)`, `range = clamp(power_w / 40, 8, 18)`, shadow soft only where flagged, mixed bake type. **These are starting values; tune per area in the Editor.** Blender watts are not photometric units.
- Emergency red lights: red-tinted point lights + `U_em_red` / `U_emergency_red` fixtures already present in every area and in corridors.
- Cold laboratory lighting: chapter 4 (A19-A24) cold colour palette (`UPGW.chapters['4'].cool`) + `U_em_cold` fixtures and screen materials.
- Moon directional light in A01/A02 (no shadows).

## 3. Baked global illumination and probes

- Bake mode: Progressive CPU lightmapper (GPU lightmapper is optional), Baked GI + Mixed key lights.
- Lightmap resolution: 2-4 texels/unit for floors/walls, 1 texel/unit props; enable `Generate Lightmap UVs` on environment models (Editor script does this).
- One **Reflection Probe** per area scene (Baked, Box Projection, 128 px, bounds = area geometry bounds); increase to 256 px only where needed.
- One **Light Probe Group** per area (5 probes first pass: 4 corners at floor height, 1 centre); add more near corridors/doors if dynamic objects are added later.
- Lightmap atlas per chapter; budget 128-192 MB lightmap total for Android.

## 4. Soft shadows and post

- URP asset: main shadow map 1024, additional lights shadow 1024, shadow distance 30 m, cascade count 1, MSAA 2, HDR off on mobile tier.
- Shadows: Soft only on the 1-2 key lights per area; most point lights shadow off (current Blender flag is respected in the dump).
- Post volume (global, Boot scene): Bloom (low threshold, low intensity), Vignette, Film Grain, slight Color Adjustments (cool shadows, lower saturation). No motion blur, no depth of field, no SSR on Android.
- FXAA on low tier; TAA only if the device tier is known good.

## 5. Fog and atmosphere (Android-friendly, no volumetric fog)

- URP Fog: Exponential Squared, colour = area `ambient_rgb` from `layout/world_layout.json`, density from area `fog.density` (e.g. A01 0.035). Per-area scenes can override via a local fog/volume override in the future.
- Cheap volumetric look: additive fog card planes / particle mist at floor level in flooded tunnels (A16), water treatment (A15), pipe network (A14), forest road (A01); drifting dust in research/medical rooms.
- Wet surfaces and water: existing `SMU_puddle` props, `U_water` material, `M_wet` base material, smoothness on wet floors; add reflection on puddles only if a cheap planar reflection is affordable (otherwise rely on probe).
- Emergency lights: red emissive fixtures + red point lights (already placed) + flicker (animation) later.

## 6. What is needed in the Editor

1. Open `unity/THE_FORGOTTEN` in Unity 6000.3.10f1, run **THE FORGOTTEN > Build All**.
2. Check the generated URP asset `Settings/THE_FORGOTTEN_URP.asset` and adjust per device tier.
3. Bake lighting per chapter (Open scene + bake; lightmap UVs are generated on import).
4. Bake Reflection Probes and Light Probes, then inspect 2-3 camera angles per area and tune light intensity/range/fog against the existing Blender previews (`exports/upgraded/previews/`).
