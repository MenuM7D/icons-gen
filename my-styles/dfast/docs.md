# DFast

The double chevron of the DFast app, and the one two-tone mark in the set.

- **Source** `source/dfast.svg`, written from the app's own vector,
  `app/src/main/res/drawable/ic_launcher_foreground.xml` in MenuM7D/dfast. The paths are already in
  the 108x108 adaptive viewport.
- **Archived raster** `source/dfast.1024.png`, the exact 1024 px raster the drawable was built
  from. The drawable comes from this raster, not from rasterising the SVG on the fly: SVG
  rasterisation differs between renderers, and the shipped bytes should not depend on which one a
  machine happens to have. `rebuild.py dfast --rasterise` re-renders it from the SVG when the
  vector changes.
- **Two tones.** The second chevron is `fillAlpha 0.72` in the app's own vector, so it is carried as
  its own art layer at 0.72 of the way from the plate to the paper. Flattening it merges the double
  arrow into one shape, which is the mistake this folder exists to prevent.
- **Framing** adaptive (the centre 72 of 108), then the pack's own tile.
- **Pack output** `pack/m7d_dfast.png`, the drawable that ships, registered against two components:
  `dfast.app/dfast.app.Default` and `dfast.app/dfast.app.MainActivity`.

Rebuild: `python my-styles/rebuild.py dfast`.
