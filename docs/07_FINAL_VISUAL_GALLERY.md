# THE FORGOTTEN - Final Visual Gallery

This gallery contains renders taken from the existing Blender source files.
No geometry was changed. The renders use Cycles CPU, 800x450 PNG, 12 samples.

## Rendered views (141 PNG files)

- Area views: 96 PNG files (4 per area).
  - 01 entrance, 02 interior, 03 elevated, 04 detail.
- World overviews: 6 PNG files.
  - `world_overview.png` - full 24-area world, 3/4 orthographic view.
  - `world_topdown.png` - full 24-area world, top-down orthographic view.
  - `CH1_overview.png`, `CH2_overview.png`, `CH3_overview.png`, `CH4_overview.png`.
- Connector views: 25 PNG files.
  - `CH1_Connectors_overview.png`.
  - All 24 corridor interiors: C01-C16, C18-C23, ELEV, PELEV.
- Secret room interiors: 6 PNG files (S01-S06).
- Contact sheets: 8 PNG files.
  - Chapter sheets: `CH1_contact.png`, `CH2_contact.png`, `CH3_contact.png`, `CH4_contact.png`.
  - Full area sheet: `ALL_24_contact.png`.
  - New preview sheets: `WORLD_contact.png`, `CORRIDORS_contact.png`, `SECRETS_contact.png`.

The early dark corridor previews C01-C06 were replaced with correctly lit renders.
Corridor interiors load the chapter areas so open doorways show the connected space.

## Gallery archives

- `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part1_areas_contact.zip`
  - Size: 20.79 MB, 102 files, `testzip()` pass.
  - Contents: 96 area views, connector overview, 5 chapter/area contact sheets.
- `exports/final_previews/THE_FORGOTTEN_VISUAL_GALLERY_part2_world_corridors_secrets.zip`
  - Size: 12.61 MB, 39 files, `testzip()` pass.
  - Contents: 6 world/chapter overviews, 24 corridor interiors, 6 secret rooms,
    3 new contact sheets.

## Scripts used

- `tools/render_gallery_final.py` - resumable Blender render script.
  - `blender -b -P tools/render_gallery_final.py -- --what all`
  - Supports `--what world|chapters|corridors|secrets|all`, `--only ID`, `--force`.
- `tools/make_gallery_contact_sheets.py` - builds the new contact sheets.

## Scope note

These are Blender preview renders only. Unreal Engine 5.9 import and Android
device testing are still not performed.
