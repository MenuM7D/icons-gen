# icons-gen

An icon pack generator: glyphs drawn by code, one plate style, and a signed APK
at the end of one command.

```
iconsgen list
iconsgen render camera --style engraved --size 144 -o camera.png
iconsgen set out/ --style engraved
iconsgen sample -o sample.png --wallpaper wallpaper.jpg
iconsgen engrave in/*.png --out out/ --style engraved
iconsgen batch in/ out/ --style engraved --workers 8
iconsgen pack pack.apk --package dev.iconsgen.pack --keystore ks.jks --ks-pass secret
iconsgen update-pack pack.apk pack-v2.apk --icon newicon=newicon.png \
    --component com.example.app/com.example.app.MainActivity=newicon \
    --keystore ks.jks --ks-pass secret
iconsgen gate pack.apk --package dev.iconsgen.pack
iconsgen verify-rebuild original.apk rebuilt.apk
```

`batch` engraves a whole directory in parallel and is resumable: a file whose
output already exists is skipped and failures come back with the reason. That is
the 48k path, about 160 icons a second on four workers.

`update-pack` adds icons to an existing pack without repacking it. The original
zip is copied entry by entry, keeping order, compression method, flags,
timestamps and extra fields; the new files are appended; the appfilter lines go
in before `</resources>` using the file's own line endings. Then it zipaligns and
signs. Everything else stays byte-identical, which is what makes the result
install where a full repack would not.

## Where a built pack lives

A finished pack never enters git. It is archived as a GitHub Release on this repo, one release per
build, tagged with the build's number and titled with that build's own name.

**Dark Space Icon starts at C22.** C22 is the first approved pack and the reference every later pack
is measured against. The nineteen builds before it are development history: they were made while the
engine was still changing, and their releases say so in their notes. Two of them, C12 and C14, are
not ours at all: they are the source artwork itself, and they are grouped with the source.

Each release carries the signed APK, and its notes carry the name, the byte size, the md5, the
drawable count, the PNG storage and the source set. `python scripts/release_pack.py --tag C23
--pack out/C23.apk --notes notes.md` creates the next one; re-running a tag that exists adds the
asset instead of failing, so a retry is safe.

The release is the **output**: the exact APK that installs, kept forever, with the repo staying
light. `my-styles/` is the **input** for the icons we build ourselves and `styles/` is the style
library. They are different jobs and none of them is a copy of another: a release cannot rebuild an
icon, and a folder in `my-styles/` is not a pack.

`docs/releases.md` is the record: every build, its release title, its measured size and counts, and
whether it is approved, development, or the source.

The source set these packs are drawn from is Glassify Dark 3.1.0. That is the upstream app, not one
of our packs, and its name is not used for any build of ours.

## Signing

The pack is signed with `shadow-glass-release.jks`. The owner holds that key, and its store and key
password are the same secret, kept in the vault and not in this repository. **V2 is the first build
signed with it.** C22 and everything before it were signed with an earlier key that no longer
exists, so a build signed with the current key does not install over C22; the old pack has to be
uninstalled first.

Nothing about the key goes in git: no keystore, no password, no copy. A build signs with
`apksigner sign --ks <keystore> --ks-pass env:... --min-sdk-version 21`.

## Two kinds of style

`styles/` holds the engine's style library: one folder per style, each with the code and the tokens
that draw it. `my-styles/` holds the icons we build ourselves: one folder per icon, each with the
source asset, the recipe that turns it into a drawable, the renders, the exact pack file that
shipped, and a doc. A folder in `my-styles/` is both the record for that icon and the input the build reads:
`iconsgen/ownicons.py` turns a folder into its drawable, and the pack build and
`my-styles/rebuild.py` both go through it, so there is one code path and nothing to drift.
`scripts/my_styles_check.py` proves on every run that each folder still reproduces its shipped
drawable byte for byte. See `my-styles/README.md` for the convention.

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
- `iconsgen/engrave.py` — the woodcut pipeline for artwork that already exists:
  take a source icon, pull its art mask, drop it on the shared plate and carve the
  grain back through wherever the art is thick enough. This is the exact treatment
  that ran over the 48,106 Glassify Dark icons, and it reproduces those output
  files byte for byte (checked against the shipped C17 renders).
- `iconsgen/rebuild.py` — the rebuild checks: entry order, per-entry compression
  and flags, ZIP64 and data descriptors, duplicate names, `resources.arsc` stored
  uncompressed, manifest and dex untouched, and every drawable an appfilter names
  actually present in the APK.
- `iconsgen/gates.py` — the ship gates (see below).

## The frame is a constant

The frame is not part of a style and it is never read from the artwork. It is one
layer the engine stamps on every icon after the glyph pass: `styles.FRAME`, a
single 2 px ink ring at radius `0.237` of the tile, drawn at the tile bounds. The
number came from measuring 283 icons of the Glassify Dark pack, not from any one
icon. `styles.stamp_frame()` draws it last, so whatever the glyph does under it,
the ring is the same pixels on every icon in a set.

A style is the plate and the glyph treatment only: plate radius, grain pitch,
grain width, carve depth. Change the style and the frame does not move.

One consequence worth knowing: artwork that already carries a tile rim of its own
takes that rim through the art mask as a second ring. The glass originals in the
Glassify pack do exactly that, at radius `0.379`, which is why the art pass
ignores a 5 px band along that path (`styles.rim_band()`). The band is wide enough
to swallow the rim whole: at 3 px it left a dotted arc behind.

`tests/test_frame.py` holds all of it: the same frame pixels on different glyphs,
the frame drawn over artwork that covers the tile, and no second ring from a
source that has its own rim.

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

CI runs the same four gates on a real build before anything ships, and the test
suite carries a negative test per gate: an unsigned APK must fail the signature
gate, an unaligned zip must fail the alignment gate, an unregistered drawable
name must fail the resource-table gate, a wrong package must fail the manifest
gate. A gate that only ever passes is a comment with extra steps.

## Building

Python 3.9+, Pillow. For the APK path you need an Android SDK: `aapt2`,
`zipalign`, `apksigner` and a platform `android.jar`, found through
`ANDROID_HOME` (or `--sdk`).

```
python -m venv .venv && . .venv/bin/activate
pip install -e .[dev]
pytest
```

## Pushing this repo

```
cd icons-gen
git init                       # already done here
git add -A && git commit -m "icons-gen"
git remote add origin git@github.com:<you>/icons-gen.git
git push -u origin main
```
Or over HTTPS with a token:

```
git remote add origin https://github.com/<you>/icons-gen.git
git push -u origin main
```

Nothing in the tree needs a secret: no keystore, no APK, no SDK is committed.

## Layout

```
iconsgen/   library, CLI, glyphs, pack builder, engrave, rebuild, gates
styles/     one folder per style: tokens, fit, docs, sample icons
passes/     the passes that turn real artwork into a style
scripts/    preflight, the framing gate, the fits gate, sample and sheet renders
tests/      unit tests for glyphs, styles, fits and the pack builder
.github/    CI: tests, the style and fit gates, then a real APK build through all four gates
```

A style is a folder, not a literal in a module: `styles/<name>/style.py` holds its tokens and the
fit it draws in, `docs.md` says why it looks the way it does, `icons/` holds a sample of real
icons in that style, and the engrave styles keep their fit research beside them. The registry in
`styles/__init__.py` reads the folders, so adding a style is adding a folder and nothing else has
to be kept in step. `python -m iconsgen.cli styles` lists what is there, with each style's fit and
the fits it suits.
