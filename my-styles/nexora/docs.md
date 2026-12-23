# NEXORA

The shield of the NEXORA firewall app.

- **Source** `source/nexora.svg`, written from the app's own vector `res/Gl.xml` in the released
  APK. That file is binary Android XML; `source/Gl.paths.txt` holds its path data and vector
  attributes as text, straight from it, so the original survives even though the APK does not live
  in this repo.
- **Correction.** An earlier version of this note said the chevron differed from the app by 0.3
  units. It does not. Reading the path data back out of `res/Gl.xml` gives
  `M8.7,8.8 L12,14.1 L15.3,8.8` and the dot at `M12,16.9` with radius 1.15, which is exactly what
  the SVG draws. The claim came from a mis-transcription, not from the artwork, and it is corrected
  here rather than left standing.
- **Archived raster** `source/nexora.1024.png`, the exact 1024 px raster the drawable was built
  from, so the shipped bytes do not depend on which SVG renderer a machine has. `rebuild.py
  nexora --rasterise` re-renders it from the SVG when the vector changes.
- **Framing** adaptive (the centre 72 of 108), then the pack's own tile.
- **Pack output** `pack/m7d_nexora.png`, registered against
  `com.nexora.firewall/com.nexora.firewall.MainActivity`.

Rebuild: `python my-styles/rebuild.py nexora`.
