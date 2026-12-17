# Minimap overlays

Use PNG or JPEG radar images extracted from your own game assets. No game artwork is distributed here. Put images and calibration JSON in a local directory, outside Git. Each map needs a JSON named after its internal map name, e.g. `mp_terminal.json`.

The JSON contains `image`, `width`, `height` (actual image pixels), and `world_to_pixel`: six coefficients `[a,b,c,d,e,f]` mapping world XY to image pixels as `u=a*x+b*y+c`, `v=d*x+e*y+f`. Image Y increases downward. Use three non-collinear known world/image landmarks to solve the two affine equations; verify with additional landmarks. Do not use observed movement bounds as radar bounds. Example coefficients are not supplied because they depend on the actual image and map. Without a calibration file the report uses a world-coordinate grid. Multi-floor maps still overlap.

Run `python tools/telemetry/visualize.py dataset analytics.html --minimaps minimaps`. Optional `--before` and `--after` accept separate dataset directories. The report embeds images and works offline. Do not publish reports containing private gameplay or game artwork without permission.

## Automatic provisional calibration

Install Pillow (`python -m pip install pillow`). Run `python tools/telemetry/extract_calibration.py --entities PATH_TO_DUMP/maps/mp --minimaps minimaps`. The extractor projects the two minimap corners onto the north/west axes, expands symmetrically to the required aspect ratio (default 1), and writes affine coefficients. Missing north yaw defaults to 0 degrees (unverified engine default). Use `--default-yaw` or `--aspect` to override. Existing JSON is preserved unless `--overwrite` is supplied. Map-specific script overrides and mismatched asset versions are not automatically resolved.

Inspect cyan waypoint previews in `minimaps/previews/` against walkable geometry and independent landmarks. In-bounds counts alone do not prove alignment. Set `validated` to true in each JSON only after checking alignment. Missing calibration now shows the image without occupancy; provisional transforms show occupancy with a warning. Maps without images retain the coordinate grid.
