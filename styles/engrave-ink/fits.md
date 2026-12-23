# The fits, and why these fourteen

A fit is the shape a style draws its tile in. It is a property of the style, not of the pack, and
it is not decoration: it decides where a mark can sit. A mark that reaches the edge of a rounded
square has to come in for a circle, and one drawn for a circle leaves a square looking empty. So
every fit here is a shape a real launcher ships, with the geometry taken from the launcher's own
definition and the placement rule taken from what the shape can hold.

The engine's set is `iconsgen/fits.py`; the safe boxes below are what that file measures.

## The fourteen the engine knows

| fit | geometry | used by | safe box |
| --- | --- | --- | --- |
| `square` | a plain square | AOSP default `config_icon_mask`; Nova; Lawnchair | 1.000 |
| `rounded-square` | corner 0.15 of the tile | AOSP `RoundedSquare`; most themed packs | 0.918 |
| `squircle` | four cubic curves, control `r - 0.2r` | AOSP `Squircle`; Samsung One UI default | 0.801 |
| `circle` | radius half the tile | AOSP `Circle`; Nova; Smart Launcher; ThemePark | 0.707 |
| `teardrop` | three corners at the full radius, bottom-right 0.15 | AOSP `TearDrop`; ThemePark; Nova | 0.707 |
| `octagon` | eight sides | Pixel Themes; Nova "Octagon" | 0.707 |
| `heptagon` | seven sides | Pixel Themes; Nova "Heptagon" | 0.668 |
| `hexagon` | six sides, vertices top and bottom | Pixel Themes; Nova "Hexagon" | 0.637 |
| `pentagon` | five sides | Pixel Themes; Nova "Pentagon" | 0.566 |
| `flower` | five lobes | Pixel Themes; Nova "Flower" | 0.426 |
| `arch` | a dome on straight sides | the engine's own; nearest launcher relative is Nova "Vessel" | 0.715 |
| `capsule` | a vertical capsule, 0.60 wide | the engine's own; novelty packs sell the idea | 0.574 |
| `blob` | an organic outline | the engine's own; nearest launcher relative is Nova "Pebble" | 0.637 |
| `pack` | rounded rectangle at 0.400 | this pack, measured | 0.770 |

The safe box is the largest centred square the shape can hold, measured from the shape's own
coverage, not asserted. It is what the placement uses: a mark wider than its fit's safe box is
shrunk about its own centre by the smallest factor that brings it inside, and a mark that already
fits is not touched. `pack` is the one fit whose bound is not enforced, because it is the shape
the sources were drawn in and nothing can overflow it.

Polygons, the flower and the blob are normalised to fill their own box before they are used: a
pentagon inscribed in the tile's circle is 0.95 wide and 0.91 tall, which reads as sitting high,
and launchers draw these shapes to fill the box. The box is what is normalised, not the shape.

## Where the shapes come from

- Android's adaptive icon masks, and the rule that a mask is an overlayable path:
  https://source.android.com/docs/core/display/adaptive-icons
- Launcher3's own implementations, `IconShape.Circle`, `RoundedSquare`, `TearDrop`, `Squircle`,
  which is where the first five geometries are read from:
  https://android.googlesource.com/platform/packages/apps/Launcher3/+/42a9ef0/src/com/android/launcher3/graphics/IconShape.java
- The Pixel Themes set, and Nova carrying it over: Nova 6.2.13 brought Flower, Pebble, Pentagon,
  two Hexagon orientations, Heptagon and Octagon; 6.2.14 added Vessel and Cropped. Android 11 DP4
  is where the hexagon and the quatrefoil first appeared:
  https://www.androidpolice.com/2020/09/03/nova-launcher-beta-adds-android-11s-quirky-flower-and-hexagon-icon-shapes-apk-download/
  https://9to5google.com/2020/05/06/android-11-dp4-icon-shapes-launcher/
  https://www.xda-developers.com/nova-launcher-6-2-13-beta-adds-adaptive-icon-shapes-inspired-android-11/
- Smart Launcher: five basic shapes, twenty more behind its Feature Pack:
  https://docs.smartlauncher.net/products/faq/personalization/glossary
- Samsung Good Lock Theme Park, which is what this pack is applied with: shape, colour and size
  are per-theme choices, and the squircle is the default people keep:
  https://www.makeuseof.com/how-to-change-app-icon-shapes-samsung/
- Lawnchair, which models a fit as four corner arcs with individual scales, the model that
  produces both the squircle and the teardrop from one implementation:
  https://github.com/LawnchairLauncher/lawnchair/blob/c868e32/src/app/lawnchair/icons/shape/IconShape.kt

## The three that are the engine's own

`arch`, `capsule` and `blob` are not in the Pixel Themes or Nova sets under those names. Their
nearest documented relatives are Vessel (a pot), Pebble (an organic stone) and Cropped (a
gemstone). They are in the set because the owner looked at them rendered and asked for all eight
of the shapes that were left out; each one carries its measured cost in the table above, and the
capsule and the flower take the most from a mark.

## What is still out

Nothing that was rendered is out any more: the eight shapes in the rejected sheet are all in the
engine, so the set is the fourteen above. What is still out is listed below with what it would
take, and none of it has been rendered yet, because each one is a shape the owner has not asked
for and a picture of it would promise work that has not been done.

## Could be added later, and what it would take

| shape | what it would take |
| --- | --- |
| quatrefoil (Pixel Themes, Android 11 DP4) | four joined circles. Render it and measure: the four waists force a mark down to roughly 0.35 of the tile to clear them, which is below the legibility floor at 120 px. A day to build and decide |
| cropped / gemstone (Nova 6.2.14) | 45 degree chamfers across a mark's corners; at drawer size it reads as a square that has been damaged. Half a day |
| vessel (Nova 6.2.14) and pebble (Nova 6.2.13) | the nearest launcher relatives of the engine's own `arch` and `blob`. Adding them means reading their exact paths and rendering both to see whether the difference is worth a fifteenth and sixteenth fit. A day |
| Apple's superellipse (`n` around 5) as its own fit | the shipped `squircle` is Launcher3's Bezier; Apple's is a different curve. Sample the real superellipse and compare at 120 px, then replace or add it. Half a day |
| a per-fit cut edge for the engrave styles | the ragged edge reads as a cut on the shapes with straight runs and as a torn rim on the circle, the flower and the blob. One more style token (`edge_rough` per fit), measured at 144 px. Two hours |
| rounded square at 0.20 and 0.25 as named fits | trivial, the fit already takes a radius. Worth it only for a named target pack |
| quatrefoil, cropped, vessel as exact launcher paths | each needs its path read from the launcher and rendered, then a decision about whether the mark can live in it at all. A day each |
