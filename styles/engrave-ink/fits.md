# The fits, and why these

A fit is the shape a style draws its tile in. It is a property of the style, not of the pack, and
it is not decoration: it decides where a mark can sit. A mark that reaches the edge of a rounded
square has to come in for a circle, and one drawn for a circle leaves a square looking empty. So
every fit here is a shape a real launcher or a real pack ships, with the geometry taken from the
launcher's own definition and the placement rule taken from what the shape can hold.

The engine's set is `iconsgen/fits.py`; the measurements below are what that file computes.

## The six the engine knows

| fit | geometry | used by | safe box |
| --- | --- | --- | --- |
| `square` | a plain square, no corner | AOSP `config_icon_mask` default path; Nova "Square"; Lawnchair | 1.000 |
| `rounded-square` | corner radius 0.15 of the tile | AOSP `RoundedSquare`; Nova "Rounded square"; Lawnchair; most themed packs | 0.918 |
| `squircle` | four cubic curves, control `r - 0.2r` | AOSP `Squircle`; Samsung One UI's default; Nova; Lawnchair | 0.801 |
| `circle` | radius half the tile | AOSP `Circle`; Nova "Round"; Smart Launcher; Lawnchair; ThemePark | 0.707 |
| `teardrop` | three corners at the full radius, bottom-right at 0.15 | AOSP `TearDrop`; Samsung ThemePark; Nova; Lawnchair | 0.707 |
| `pack` | rounded rectangle at 0.400 | this pack, measured | 0.770 |

The safe box is the largest centred square the shape can hold, measured from the shape's own
coverage, not asserted. It is what the placement uses: a mark wider than its fit's safe box is
shrunk about its own centre by the smallest factor that brings it inside, and a mark that already
fits is not touched. That is the same rule the framing gate enforces, with the fit as the bound
instead of the tile's box.

`pack` is not a launcher shape. It is the tile this pack already ships, and it is in the set so a
rebuilt icon keeps the pack it replaces. It is the one fit whose bound is not enforced, because
the sources were drawn in that shape and nothing can overflow it.

## Where the shapes come from

- Android's adaptive icon masks, and the rule that a mask is an overlayable path:
  https://source.android.com/docs/core/display/adaptive-icons
- Launcher3's own implementations, `IconShape.Circle`, `RoundedSquare`, `TearDrop`, `Squircle`,
  which is where the geometry above is read from:
  https://android.googlesource.com/platform/packages/apps/Launcher3/+/42a9ef0/src/com/android/launcher3/graphics/IconShape.java
- Nova Launcher's twelve shapes (round, squircle, rounded square, square, teardrop, then the
  Pixel Themes set):
  https://www.xda-developers.com/nova-launcher-6-2-13-beta-adds-adaptive-icon-shapes-inspired-android-11/
- Smart Launcher: five basic shapes, twenty more behind its Feature Pack:
  https://docs.smartlauncher.net/products/faq/personalization/glossary
- Samsung Good Lock Theme Park, which is what this pack is applied with: shape, colour and size
  are per-theme choices, and the squircle is the default people keep:
  https://www.makeuseof.com/how-to-change-app-icon-shapes-samsung/
- Lawnchair, which models a fit as four corner arcs with individual scales, the model that
  produces both the squircle and the teardrop from one implementation:
  https://github.com/LawnchairLauncher/lawnchair/blob/c868e32/src/app/lawnchair/icons/shape/IconShape.kt

## Considered and left out

| shape | where it appears | why it is not here |
| --- | --- | --- |
| flower | Nova, Pixel Themes | no themed pack ships it; five petals cut every mark's corners and read as a sticker at 120 px |
| pentagon | Nova, Pixel Themes | an odd number of sides breaks the left-right symmetry every mark is drawn with |
| heptagon | Nova, Pixel Themes | the same, and worse: the angles land on the mark's strokes at 120 px |
| octagon | Nova, Pixel Themes | reads as a stop sign, and clips a mark at eight points instead of four |
| hexagon | common in shape generators | a stop sign at drawer size, and no pack ships it as a mask |
| arch / half-round top | a few OEM skins | no pack ships it, and it pushes every mark down with no symmetry to justify it |
| blob / organic | sold by a few packs as a novelty | not a mask: each icon is redrawn by hand, which is impossible for 48,106 marks we did not draw |
| cylinder / capsule | one or two packs | a mark has to be re-proportioned, not shrunk; the fit cannot be applied without redrawing |
| "samsung squircle" as a separate fit | One UI | it is the squircle above; a second name for the same curve would be a gallery entry, not a shape |

## Could be added later, and what it would take

| shape | what it would take |
| --- | --- |
| Apple's superellipse (`n` around 5) as its own fit | the current `squircle` is Launcher3's Bezier; Apple's is a different curve. Sample the real superellipse, compare against the iOS icons at 120 px, and only then replace or add it. About half a day |
| a per-fit cut edge for the engrave styles | the ragged edge reads as a cut on the shapes with straight runs and as a torn rim on the circle and the teardrop. One more style token (`edge_rough` per fit), measured on a circle at 144 px, is a two-hour change |
| rounded square at 0.20 and 0.25 as named fits | trivial: the fit already takes a radius. Worth it only when a specific pack or launcher is the target |
| flower, pentagon and the rest as opt-in novelty fits | they need a mark redrawn per shape. The pack does not have one, so this is a redraw project, not a mask |
