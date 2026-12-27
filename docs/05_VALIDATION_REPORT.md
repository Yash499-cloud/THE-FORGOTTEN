# THE FORGOTTEN - Validation Report (Updated Development Pass)

Generated after transferring the existing project to a new Colab T4 session, restoring Blender 4.2.3 LTS, and running a detail pass. No Unreal Engine 5.9 import or test was performed.

## Layout validation

- Areas: 24
- Corridors: 24
- Secret rooms: 6
- Portals: 53
- Graph nodes reached from A01: 54 / 54
- Layout issues: none
- 3D overlap check: pass (elevator shaft ELEV/PELEV under A17 exempt by design)

## Geometry (measured from generated Blender source)

- Area triangles: 116,352
- Connector triangles: 10,904
- Total triangles: 127,256
- Largest area: A02 (12,472 tris)
- Max materials per area: 4
- Max lights per area: 8
- Max props in one area: 78

## Assets

- Modular assets: 42
- LOD1 variants: 42
- LOD2 variants: 42
- Textures: 27 files (13 materials x albedo/normal + 1 trim sheet)

## Rendering

- Preview renders: 24 (800 x 450, Cycles CPU, 12 samples, Filmic, exposure -0.25)
- Before-render backup: exports/renders/before/ (24 PNG)

## Streaming / occlusion data

- exports/placement/level_streaming.json: 24 area bounds, 53 portals, 4 chapter groups

## Files synchronized

- Project restored to /content/THE_FORGOTTEN on Colab T4
- Updated project synchronized back to local workspace
- ZIP archives regenerated in dist/ (6 files, all under 25 MB, testzip pass)

## Not tested

- Unreal Engine 5.9 import
- Baked lighting
- Android device frame rate
"""