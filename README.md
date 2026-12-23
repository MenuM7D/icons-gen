# icons-gen

An icon pack generator: glyphs drawn by code, one plate style, and a signed APK
at the end of one command.

```
iconsgen list
iconsgen render camera --style engraved --size 144 -o camera.png
iconsgen set out/ --style engraved
iconsgen sample -o sample.png --wallpaper wallpaper.jpg
iconsgen pack pack.apk --package dev.iconsgen.pack --keystore ks.jks --ks-pass secret
iconsgen gate pack.apk --package dev.iconsgen.pack
```

## How it is put together

- `iconsgen/glyphlib.py` — a tiny drawing surface in unit space: lines, polylines,
  polygons, circles, rings, rounded rectangles, arcs, curved bands, and an erase
  for holes. Everything is rasterised at 4x and downsampled, so edges stay clean
  at 144 px.
- `iconsgen/glyphs.py` — one function per glyph, built from those primitives. A
  glyph is code and data, never a traced bitmap: adding one is a few lines.
- `iconsgen/styles.py` — a style is a dict: plate radius, grain pitch, grain
  width, carve depth, ring width. A style plus a glyph is an icon.
- `iconsgen/pack.py` — renders a set, writes `res/xml/drawable.xml` and
  `assets/appfilter.xml`, then builds the APK with aapt2, zipalign and apksigner.
- `iconsgen/gates.py` — the ship gates (see below).

The default style, `engraved`, is the treatment this project started from: one
shared plate (wood face `#050506`, coarse diagonal grain, carved border ring),
the glyph in ink `#EDE9E0`, and the glyph carved back to the wood wherever it is
thick enough for the grain to show. `engraved-coarse` is the same plate with a
heavier grain.

## Ship gates

`iconsgen gate` runs the checks that each cost a release at least once:

1. **signature** — apksigner must report v1, v2 and v3 all true, with the
   platform range forced (`--min-sdk-version 21`). Without forcing the range,
   apksigner reports schemes for the manifest's minSdk and hides v1 and v2.
2. **alignment** — `zipalign -c -v 4` must exit 0 with zero BAD entries. An
   unaligned APK is refused by Android 11+ with a bare "App not installed".
3. **resource-table** — every drawable name must be present in `resources.arsc`
   and `resources.arsc` must be stored uncompressed. A drawable that exists only
   as a file, and not in the table, silently never applies.
4. **manifest** — the package name must survive the build and there must be no
   split or derived-APK metadata.

CI runs the same four gates on a real build before anything ships.

## Building

Python 3.9+, Pillow. For the APK path you need an Android SDK: `aapt2`,
`zipalign`, `apksigner` and a platform `android.jar`, found through
`ANDROID_HOME` (or `--sdk`).

```
python -m venv .venv && . .venv/bin/activate
pip install -e .[dev]
pytest
```

## Layout

```
iconsgen/   library, CLI, styles, glyphs, pack builder, gates
tests/      unit tests for glyphs, styles and the pack builder
.github/    CI: tests, then a real APK build through all four gates
```
