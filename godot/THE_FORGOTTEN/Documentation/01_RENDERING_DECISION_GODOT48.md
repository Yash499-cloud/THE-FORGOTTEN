# 01 — Godot 4.8 Rendering Decision (Android ARM64)

Date: 2026-12-25. Engine: **Godot 4.8.stable.official.6b1d9928d** (installed on Colab T4 runtime `tf_godot`, `/opt/godot/`, also on PATH as `godot`).
Sources: official Godot 4.8 docs — renderers overview, list of features, reflection probes, LightmapGI, Environment class, occlusion culling, 3D optimization, Android export.

## 1. Decision

| Item | Chosen | Why |
| --- | --- | --- |
| Renderer | **Mobile** (primary) | Vulkan via RenderingDevice. Keeps glow, fog, decals, reflection probes, LightmapGI reading, MSAA/FXAA, PCSS for omni/spot. Forward+ is desktop-only in practice. |
| Fallback renderer | **Compatibility** (GLES 3 / OpenGL) | For Vulkan-less devices. `rendering_device/fallback_to_opengl3=true` lets the engine drop to Compatibility automatically. Visual result will differ (no reflection probe >2 per mesh, no FXAA/SMAA, no debanding, no depth of field). |
| Rendering driver | Vulkan (Android), OpenGL3 fallback | Mobile renderer needs RenderingDevice. |
| Project setting | `renderer/rendering_method="mobile"` | Set in `project.godot`. |
| Texture compression | ASTC (`textures/vram_compression/import_etc2_astc=true`) | Godot imports for Android with ETC2/ASTC when the project flag is on. Desktop runs (T4 screenshot pass) use the desktop format of the same source PNG. |
| MSAA 3D | 2x (`msaa_3d=1`) | Cheap AA on tile GPUs; FXAA also on (`screen_space_aa=1`). TAA is not available on Mobile. |
| Shadow atlas | 2048, soft shadow filter quality medium | Only 4 shadowed omni lights in A07 (shadow atlas 4 quadrants). |

## 2. Verified capabilities and limits of Mobile (Godot 4.8 docs)

| Feature | Mobile | Note for THE FORGOTTEN |
| --- | --- | --- |
| OmniLight per mesh / per view | 8 / 256 | A07 has 8 fixtures + 5 accent lights; keep ≤ 8 significant lights per mesh. |
| SpotLight per mesh / per view | 8 / 256 | Same budget. |
| PCSS (soft shadows) omni/spot | Yes | Directional PCSS: no. |
| Light projector textures | Yes | Unused for now. |
| Contact shadows | No | Use bias tuning + shadow blur. |
| ReflectionProbe | Yes, 8 per mesh | A07: one box-projected interior probe (UPDATE_ONCE). |
| LightmapGI | Supported (bake needs RenderingDevice hardware; rendering of baked lightmaps works on Compatibility too) | Planned for static architecture; not baked in this milestone (see 04). |
| VoxelGI, SDFGI, SSIL | No | Do not plan around them. |
| Fog (depth and height) | Yes | A07 uses exponential depth fog. |
| **Volumetric fog** | **No** | Do not design light shafts with volumetric fog. |
| Screen-space reflections | No | Reflections come from ReflectionProbe + emissive/specular. |
| SSAO | No (only Compatibility/Forward+) | Do not depend on SSAO. Bake AO into texture or use vertex colours later. |
| Glow, tonemap, adjustments (colour grading) | Yes | ACES tonemap, soft-light glow, contrast/saturation adjustments. |
| Decals | Yes, 8 per surface | Optional later: grime, decals on floor. |
| Depth of field blur | Yes | Subtle far blur in `CameraAttributesPractical`. |
| TAA / FSR2 | No | FXAA + MSAA only. |
| MSAA/FXAA/SMAA | Yes | MSAA 2x + FXAA. |
| Screen texture / depth texture in shaders | Yes | Available for custom shaders. |
| Normal/roughness buffer in shaders | No | Do not write shaders that read the rough buffer. |
| HDR colour | RGB10A2 (RGBA16F if HDR 2D enabled) | Bloom threshold 1.25 used on already bright emissives. |
| Occlusion culling | Yes (biggest benefit on Mobile because it has no depth prepass) | Project setting enabled; OccluderInstance3D for BSP rooms: later stage. |
| Mesh LOD (auto import) | Yes | `mesh_lod/lod_change/threshold_pixels=1.5`. Visibility ranges (HLOD) planned per room. |

## 3. Consequence for the art direction

- Realism comes from PBR materials (albedo + normal + derived roughness), calibrated light colour/energy, fog, probe reflections, glow and colour grading — not from very dark colours.
- No volumetric fog, so atmosphere is layered: depth fog + emissive fixture glow + cold door spill + red emergency accents.
- Shadows are selective: only the 4 brightest A07 fixtures cast shadows; the rest are unshadowed fills (mobile fill-rate friendly).
- PSSM/contact shadows are not used for omni lights.

## 4. Open items (honest)

- **LightmapGI bake** was not run in this milestone. It needs a GPU editor session (RenderingDevice) and lightmap UV2 on the meshes. The current slice is fully realtime (8 omni lights + 5 accents). A bake pass is the next graphics-quality step.
- **Compatibility fallback** was not rendered or tested. Only the Mobile renderer output was captured.
- T4 (llvmpipe software Vulkan under Xvfb) was used to render screenshots. It is not an Android GPU and says nothing about phone FPS.
