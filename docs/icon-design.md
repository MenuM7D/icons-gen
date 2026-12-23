# Icon and theme design reference

This is the working reference for the engine, not a summary of one. Every rule below is either
sourced from a published design system or measured from a published icon set, and the numbers in
the tables are measurements this project made on 2026-12-23 against the sets named in
[Sources](#12-sources). Rules the engine can enforce are listed again in
[Rule to gate](#11-rule-to-gate), because a rule nothing checks decays.

Two different canvases appear in this document and they must not be confused:

- the **UI icon grid**, 24 px, where the conventions below were measured;
- the **app icon tile**, 144 px, which is what this pack ships.

The 144 px tile is six times the UI grid. Proportions transfer; absolute pixels do not.

---

## 1. What a set is

A set is not a folder of drawings. It is a rule system that makes the next icon, drawn by someone
who was not in the room, look like the last one. The order is fixed: the grid constrains the
stroke, the stroke constrains the drawing rules, and naming and export only matter once the
drawing rules are settled. Changing the grid after 200 icons exist means redrawing 200 icons.

An icon set fails in three recognisable ways: mixed stroke weights, mixed detail levels, and
optical size drift (each glyph sitting in its own visual weight). All three are measurable, and
section 11 turns each into a gate.

---

## 2. Canvas, live area and keylines

| Property | Value at 24 px | Measured |
| --- | --- | --- |
| Canvas | 24 × 24, square | Lucide 1500/1500 icons, Tabler 1500/1500, Feather 287/287 at `viewBox="0 0 24 24"` |
| Live area | 20 × 20 | — |
| Padding | 2 px on every side, nothing crosses it except deliberate optical overshoot | Lucide states a 1 px minimum safe zone; the live-area convention is 2 px |
| Keyline square | 20 × 20 | — |
| Keyline circle | Ø 22 | — |
| Keyline horizontal | 22 × 16 | — |
| Keyline vertical | 16 × 22 | — |
| Small canvas | 16 × 16 | Bootstrap Icons 1500/1500 at `viewBox="0 0 16 16"` |

The keylines exist because optical size is not geometric size. A circle inscribed in the 20 px
square reads smaller than the square; the 22 px circle keyline compensates, and the 22 × 16
rectangle does the same for wide forms. This is the one place where drawing outside the live area
is correct.

At 144 px the same proportions give: live area 120, padding 12, circle keyline Ø 132.

In this pack the glyph is not drawn on that grid at all: it is extracted from each app's own
artwork, so its extent is whatever that artwork carries, and the engine's job is to keep it
inside the tile rather than to impose a keyline on it. The drawn set (the 40 glyphs in
`newset/`) does sit on the grid, with a glyph box of 0.66 of the tile, which is 95 px. Those two
sources are different by nature and the style must not pretend otherwise: a style may set the
glyph scale for drawn art, but for extracted art it can only set the plate, the ink, the frame
and the accent.

---

## 3. Stroke

| Rule | Value | Measured |
| --- | --- | --- |
| Weight at 24 px | 2 px | Lucide 1500/1500 `stroke-width="2"`, Tabler 1500/1500, Feather 287/287 |
| Weight consistency | one weight for the whole set | none of the three sets varies it per icon |
| Caps | round on open paths | round caps in 100% of all three sets |
| Joins | round | round joins in 100% of all three sets |
| Stroke position | centred on the path | — |
| Alternative idiom | filled silhouette, no strokes | Bootstrap Icons: 0% stroked, 1500/1500 filled at 16 px |

Outline and filled are two idioms, not two weights. A set picks one and, if it ships both, the
transformation rule from outline to filled is written down once.

**Scale.** Stroke weight is a proportion of the canvas, not a constant. 2 px at 24 px is
8.3% of the canvas. Applied to a 144 px tile that is 12 px, which is why a UI-grid stroke cannot
be copied into an app icon unchanged. The Blush style draws 3.2 px at 144, which is 2.2% of the
canvas: a much lighter line, chosen because an app tile is read as a picture at arm's length,
not as a glyph at 24 px. The rule this reference sets is not "2 px"; it is: **one stroke ratio
per style, declared once, identical on every icon of that style.**

---

## 4. Corners

| Rule | Value | Measured |
| --- | --- | --- |
| Radius for shapes ≥ 8 px | 2 px at 24 px canvas | Lucide: 1908 arcs at rx 2, the single most common radius |
| Radius for shapes < 8 px | 1 px | Lucide: 932 arcs at rx 1, second most common |
| Diagonal right angles | 2.41 px (1 + √2) to stay on the grid | published in the Lucide rules |
| Where more than two lines meet | keep sharp | published in the Lucide rules |
| Filled 16 px idiom | half-pixel radii | Bootstrap: 5983 arcs at rx 0.5, then 1, then 2 |

Corner radius is a *language*, not a preference. The measured sets cluster on a tiny set of
values (0.5, 1, 2, 3, 4) and never improvise. A style declares its radius as a fraction of the
tile, so it scales with the canvas: Blush declares 0.235 of the tile, which is 33.8 px at 144.

The tile radius and the frame ring interact. The engine's frame constant sits at 0.237 of the
tile; a style radius at or below that leaves the ring visible as a separate line, and a radius
above it swallows the ring into the tile edge. Blush's 0.235 sits just inside the constant, so
the ring lands on the edge and reads as no ring at all. That is a decision the style makes
explicitly, not a side effect to discover later.

---

## 5. Optical correction

- Circles and diagonals overshoot the live area so they do not read lighter than squares.
- Triangles and other pointed forms are optically centred, not geometrically centred: their
  visual mass sits lower than their bounding box suggests.
- The test is not arithmetic. Place the glyphs side by side at the target size and nudge until
  none looks heavier than its neighbours. Repeat at the smallest size the set ships.

Optical correction is where amateur sets give themselves away: a set built only on coordinates
has a gear that looks smaller than its camera, and no amount of alignment fixes it.

---

## 6. Legibility from 24 to 144 px

| Size | What survives | What to change |
| --- | --- | --- |
| 24 px | Silhouette only, 2 px gaps, no interior detail below 2 px | The reference size; everything above is a superset |
| 48 px | One interior detail | — |
| 96 px | Two or three interior details | — |
| 144 px | Interior texture, but only if it stays below the glyph's contrast | App-icon tile |

Rules:

1. **Never scale 24 px art up or down.** Redraw for the size band. A 24 px mark scaled to 16 px
   goes muddy; a 144 px tile that is a scaled 24 px glyph looks empty.
2. **Minimum gap of 2 px at the reference size**, including gaps inside shapes. Test with a
   2 px circle: if it fits between two strokes without touching, the gap is legal.
3. **One detail level for the whole set.** A detailed glyph next to a minimal one reads as two
   sets, even when the stroke weight matches.
4. **The blur test.** Downsample the glyph to the smallest shipped size, then check that the
   silhouette still identifies the app without colour or text. If it does not, simplify the
   silhouette rather than adding detail back.

---

## 7. Colour, plate and contrast

A tile has two colour decisions and one accent budget:

| Element | Rule | Blush |
| --- | --- | --- |
| Plate | One colour, one alpha, for the whole set | `#FED2DE` at 98% |
| Ink | One colour for the whole set, contrast against the plate ≥ 4.5:1 (Carbon: icons pass the same ratio as text) | `#100304`, **14.94:1** against the plate |
| Accent | One accent, one position, one size, on every tile or on none | `#B90513` dot, **5.01:1** against the plate |
| Frame | The engine's constant; a style may set its colour only | `#100304`, 2 px at 0.237 |

Measured contrast, Blush palette:

| Pair | Ratio | Reading |
| --- | --- | --- |
| ink on plate | 14.94:1 | far past the 4.5:1 floor; the mark is unambiguous |
| accent dot on plate | 5.01:1 | passes, and stays subordinate to the mark |
| plate on the bright wallpaper (`#FED8E7`) | **1.05:1** | the tile edge disappears against the pale part of the wallpaper |
| plate on the mid wallpaper (`#EB7BA0`) | 1.97:1 | the tile reads, but softly |

The last two rows are a real property of this palette, not a bug: a pale tile on a pale
background has almost no edge contrast. A style that will sit on a busy or bright background
needs one of three things, chosen deliberately: a hairline on the tile edge, a plate tone that
separates from the background, or an accepted soft edge. Blush currently takes the third, which
is why its tiles look like printed cards on the pink wallpaper and nearly vanish on the brightest
part of it.

Alpha matters for the same reason. A plate below about 90% opacity lets the wallpaper's own
detail through, which reads as texture on a calm background and as noise on a busy one.

---

## 8. Theme coherence across thousands of icons

The unit of design is the **style**, and the style is one readable file. Everything that can
differ between two icons is a bug; everything that differs between two styles is a token.

A style declares, and nothing else:

```
name, plate (rgb), plate_alpha, ink (rgb), accent (rgb), accent_geometry,
tile_radius, glyph_scale, stroke_ratio, grain (on/off), frame_colour
```

Propagation rule, which is what makes 48,106 icons one design rather than 48,106 decisions:

1. the **glyph** comes from each app's own artwork, extracted by the engine's art pass;
2. the **style** comes from the tokens above, applied identically to every icon;
3. the **frame** is a constant in the engine, not in the style.

Failure modes to watch for, all of which look fine in a preview and wrong at scale:

- a per-icon override, which is how a set acquires a second dialect;
- a style that changes the geometry of the plate (radius, padding) between icons;
- an accent that only some icons carry, which reads as a status badge;
- a glyph scale that is tuned per icon to "look right", which destroys the optical parity the
  grid exists to create.

Coherence at scale is therefore a build property: if the pass renders every icon from the same
tokens and the same frame, the set cannot drift. If any icon is special-cased, the set will drift
and no review will catch it.

---

## 9. Versioning

Published sets evolve in three documented ways, and all three are worth copying:

| Practice | Example |
| --- | --- |
| A design axis becomes a parameter instead of a new set | Material Symbols ships weight, grade, optical size and fill as variable axes, so one font covers what used to be several sets |
| A major version may redraw everything, and is announced as such | Font Awesome's v4 → v5 → v6 generations changed style and naming, not just added icons |
| Old names keep working through aliases | Lucide maintains aliases so a rename does not break consumers |

For this project:

- **Style version** (`blush@1`): a token change that alters how every icon looks is a major bump.
  Adding a style is a new name, never a mutation of an existing one.
- **Pack version** (`v3.1.0`): the APK's own version. Adding icons is a minor bump; changing the
  engine's frame constant or the art pass is a major bump.
- Every release records: style name and version, engine commit, source pack hash, icon count,
  and the gates that ran. The build log in `STATE.md` is that record today.

---

## 10. Amateur and professional

| Amateur | Professional |
| --- | --- |
| Stroke widths vary between icons | One stroke ratio, declared once |
| Corners rounded by eye, differently each time | A radius scale of two or three values, applied by rule |
| Glyphs sized by bounding box | Glyphs sized optically, with overshoot for circles and diagonals |
| Details added until it "looks like" the thing | Detail level chosen for the smallest shipped size |
| Each icon drawn alone | Each icon drawn against the grid and checked beside its neighbours |
| Colour chosen per icon | Palette declared once, contrast measured |
| Adding a new style by editing old icons | A new style is a new file; the old one stays reproducible |
| Scaling one drawing to every size | Redrawing per size band |
| No record of what changed | Every release names style, engine, source and gates |

---

## 11. Rule to gate

| Rule | Gate |
| --- | --- |
| One style, all icons | The pass takes a style name; a build fails if any icon was rendered without one |
| Style completeness | Validator rejects a style missing any token, or with a token out of range |
| Plate, ink, accent, frame are exact | Sample the rendered PNGs: the plate colour, ink colour and accent must match the style within 1/255 |
| Glyph inside the live area | Ink bounding box inside the live area, allowing the declared overshoot |
| One accent, always present | The accent must be present on every tile, in the declared position |
| Frame constant | The frame ring's radius and width are asserted against the engine constant, not the style |
| Palette storage | Every shipped PNG is palette mode with a transparent entry, so the APK stays inside its size budget |
| Package integrity | v1+v2+v3 signatures, zipalign 0 BAD, `resources.arsc` parses, all drawables and both XMLs present |
| Preview before a full pass | A style renders a handful of icons first; the full pass only starts after that preview is accepted |

---

## 13. The engraving, for the 0637 wallpaper

A third style beside Blush and iOS, cut for one specific image: the 0637 wallpaper, a
black-and-white engraving (heavy cross-hatching, fine line work, distressed carved type, hard
black on paper, no colour). The rule for it is that the surface has to belong to that print, so
every value below was measured off the image rather than chosen.

Palette, measured on the 720x1600 file (`#` bins are 16-wide quantised bins, share of pixels):

| Bin | Share | Taken as |
| --- | --- | --- |
| `#080808` | 51.7% | ink |
| `#E8E8E8` | 7.9% | paper (plate) |
| `#F8F8F8` | 6.7% | the paper's highlight; not used for the plate, it glares |
| `#181818` | 4.4% | the ink's second tone |
| `#D8D8D8`–`#888888` | 3.2–2.2% each | the hatch's mid-tones, reproduced by the plate's own line coverage |

There is **no warm off-white in this image**: its bright pixels (>200) average R−B = −0.3, i.e.
neutral to a hair cool. Nothing warm is invented to match an assumption about paper.

| Property | Measured on the wallpaper | Style token |
| --- | --- | --- |
| Line angle | 132 deg (gradient normal 42 deg), consistent across the image | `hatch_angle = 132` |
| Line spacing | 13 px on a 720-wide image = 0.018 of its width | `hatch_period = 0.042` — see below |
| Line weight | ~1 px at that spacing | `hatch_width = 0.0105` |
| Edge | the print has no clean rectangles anywhere in it | `edge_rough = 0.010`, cut in steps, with a broken printed contour |
| Ink on paper | `#080808` on `#E8E8E8` | 16.35:1, far past the 4.5:1 floor |

**Why the spacing is not the image's own number.** 0.018 of the canvas at a 120 px drawer icon is
2.2 px, and the 2 px minimum gap rule in section 6 says a period that tight aliases into a flat
grey wash - the hatch would cost legibility and buy nothing. The angle is kept, because that is
what the eye reads as "the same hand"; the spacing is a declared token at 0.042, which is 5 px at
120 px and 6 px at 144 px.

**The engraver's cut.** Where a stroke of the glyph is thicker than 0.018 of the canvas, the hatch
is cut back through it in paper, the way the wallpaper's black masses are drawn (the astronaut's
suit is black cut with white lines, not grey). Thin strokes stay solid, so nothing turns to lace.

**What this style does not do.** The engine's glyphs are line art. The wallpaper's marks are tonal
engravings - dense hatching that builds grey. At 120 px a tonal treatment of a line glyph fills
it in, so the glyphs stay line glyphs and only the surface is engraved. That is the ceiling, and
it is visible: the tile, the hatch, the cut edge and the cut lines through the glyph all speak the
print's language; the shapes themselves are still the engine's.

Six treatments ship from the same measurements, because the wallpaper is 54% solid black and half
its area is paper, and because the owner picks the style rather than the plate: `engrave` (paper
tile, ink glyph), `engrave-ink` (black tile, paper glyph), `engrave-bare` (no tile at all: the mark
is paper with an ink contour, cut straight onto the wallpaper), `engrave-hatch` (a cross-hatched
ink field with the mark knocked out in paper), `engrave-tonal` (the mark itself drawn in hatching
rather than filled) and `engrave-torn` (paper tile with a fibrous torn edge and no printed
contour). Each is a different mechanism, not a recolour, and each is a `Style`, so the pass reads
nothing but the style.

**Framing: a mark keeps its own.** The first cut of this style normalised every mark to a fixed
share of the tile (`0.66 x k`, `k` 0.90-1.10 by ink density) and then moved it so the ink centroid
sat on the tile centre. That is a global re-normalisation, and it threw away what every source
icon had already decided. Measured against the pack's own artwork on the phone icon it left the
handset at 0.81 of its source size (bounding box 0.573 -> 0.464 of the tile) and at 53% of its
ink area (0.133 -> 0.070). Across the twelve sampled drawables the scale ran 0.78-1.06, and each
mark was re-centred on its own ink instead of staying where its source put it.

The rule now, and the only thing the engine may do to a mark:

- the mark goes into the tile at 1:1, in its own source-tile coordinates. Its scale, position and
  symmetry are the source's, not the style's;
- two corrections are allowed, each the smallest that fixes a real problem: shrink about its own
  centre if the box would cross the safe edge (`SAFE = 0.02` of the tile), and enlarge to
  `MIN_FILL = 0.30` if the mark is a speck with no presence at drawer size. Then the minimum shift
  that keeps the box inside the safe area, and nothing else. No centroid pull, no target size.

`iconsgen/framing.py` measures it. `allowed()` compares the mark's box in the source with its box
in the rendered tile and refuses a fill change larger than `TOLERANCE = 0.02` that no bound
justifies, and any centre movement. Both masks are despeckled first: three of the pack's own
drawables carry 1 px debris in a corner, and a speck that a rounded tile then cuts away is not the
mark shrinking. `passes/engrave_pass.py` exposes `framing_of` and
`gate_framing`; `scripts/framing_gate.py <style> <artwork-dir> [count]` runs it over a directory of
source artwork; `scripts/preflight.sh` runs it whenever an artwork directory is given; and
`.github/workflows/ci.yml` runs it on synthetic fixtures from `tests/make_fixtures.py` in its own
"framing gate" step. The rule is carried by the pass, the gate, preflight and CI, not by this
paragraph.

Measured on the pack's own artwork: all 13 sampled drawables and the five custom tiles come out at
scale 1.000 with a centre shift of 0.000.

**The tile's own corner.** The pack's tiles are rounded rectangles at radius 0.400: the best fit
over five tiles at their own sizes is 0.400, IoU 0.986 against the pack's own alpha, where 0.20
scores 0.887. The style uses 0.400 so a new tile has the same corner as the tile it replaces. (An
earlier measurement in this project said 0.41-0.43, read off the top row's chord; the fit is the
better measure.)

Measured on real source artwork rather than on drawn glyphs, at the pack's own sizes (144 and 192):
render 0.009-0.011 s per icon, which is about 7 minutes single-core for 48,106; PNG at
`compress_level=6` is 12.0 KB per icon as RGBA (593 MB for the set) and 2.8-3.4 KB at 8-32
colours (135-167 MB), against the current pack's 145 MB. The cross-hatched treatment is the
expensive one: 16.9 KB RGBA, 5.2-7.3 KB quantised.

---

## 14. Styles as folders, and fits as shapes

A style used to be a literal in `iconsgen/style.py`. It is now a folder, because a style carries
more than tokens: the shape it draws in, the samples that show it on real artwork, the reasoning
behind its numbers and, for the engraving, the fit research. Everything about a style lives in
`styles/<name>/`, and the registry in `styles/__init__.py` reads the folders rather than a list,
so a style that exists is registered and one that does not cannot be referenced. Adding a style
is adding a folder; nothing else has to be kept in step.

A **fit** is the shape the tile is drawn in. It is a property of the style, and it is not
decoration: it decides where a mark can sit. Seventeen shapes ship, each taken from a launcher's
own definition rather than drawn by eye, and each with the cost it puts on a mark:

| fit | geometry | used by | safe box |
| --- | --- | --- | --- |
| `square` | a plain square | AOSP default mask; Nova; Lawnchair | 1.000 |
| `rounded-square` | corner 0.15 of the tile | AOSP `RoundedSquare`; most themed packs | 0.918 |
| `squircle` | four cubic curves, control `r - 0.2r` | AOSP `Squircle`; Samsung One UI default | 0.801 |
| `circle` | radius half the tile | AOSP `Circle`; Nova; Smart Launcher; ThemePark | 0.707 |
| `teardrop` | three corners full, bottom-right 0.15 | AOSP `TearDrop`; ThemePark; Nova | 0.707 |
| `octagon` | eight sides | Pixel Themes; Nova | 0.707 |
| `heptagon` | seven sides | Pixel Themes; Nova | 0.668 |
| `hexagon` | six sides, vertices top and bottom | Pixel Themes; Nova | 0.637 |
| `pentagon` | five sides | Pixel Themes; Nova | 0.566 |
| `flower` | five lobes | Pixel Themes; Nova | 0.426 |
| `arch` | a dome on straight sides | the engine's own; nearest relative Nova "Vessel" | 0.715 |
| `capsule` | a vertical capsule, 0.60 wide | the engine's own | 0.574 |
| `blob` | an organic outline | the engine's own; nearest relative Nova "Pebble" | 0.637 |
| `ios-superellipse` | the superellipse at n = 5, sampled from the curve | Apple, iOS 7 and later | 0.871 |
| `rounded-square-020` | corner 0.20 of the tile | packs that round harder than AOSP | 0.887 |
| `rounded-square-025` | corner 0.25 of the tile | the last radius before it reads as a squircle | 0.855 |
| `pack` | rounded rectangle at 0.400 | this pack, measured | 0.770 |

The safe box is the largest centred square the shape can hold, measured from the shape's own
coverage. It is what the placement uses: a mark wider than its fit's safe box is shrunk about its
own centre by the smallest factor that brings it inside, and a mark that already fits is not
touched. `pack` is the one fit whose bound is not enforced, because it is the shape the sources
were drawn in and nothing can overflow it. The geometry comes from Launcher3's `IconShape`
(`Circle`, `RoundedSquare`, `TearDrop`, `Squircle`) and from the Pixel Themes set that Nova carries
over. The sources, the three shapes that are the engine's own, what is still out and what it would
take are in `styles/engrave-ink/fits.md`.

The engraving's cut edge is a token that knows the shape: `edge_rough` on the shapes with straight
runs, `edge_rough_curved` on the ones whose boundary is mostly curve, chosen from each fit's own
measured straight-run fraction. A cut is a step on an edge and a scallop on an arc, and the pack's
own tile keeps its amplitude so the shipped icons do not change.

A style declares the fits it suits, and `gate_style_fit` refuses a style that claims a fit it does
not declare. The shapes only a theme picker ships (flower, pentagon, hexagon, heptagon, octagon) were
left out first and then came in at the owner's request, after he saw them rendered; each carries
its measured cost in the table, and the flower is the expensive one.

---

## 12. Sources

Published guidance:

- Lucide design language: https://lucide.dev/guide/design/icon-design-guide — 24 px canvas, 1 px
  safe zone, 2 px strokes, round caps and joins, centred strokes, 2 px / 1 px / 2.41 px corner
  radii, 2 px minimum spacing.
- Material Design 3, designing icons: https://m3.material.io/styles/icons/designing-icons — 24 dp
  baseline, simplification, one visual style per set.
- Carbon Design System, icons usage: https://carbondesignsystem.com/elements/icons/usage/ —
  16 px artboards in product, 44 px touch targets, monochrome icons at 4.5:1 contrast.
- Icon system rules (vendored, MIT): `skills/icon-system/SKILL.md` — grid, keylines, optical
  sizing, naming and export.
- Design tokens and theming (vendored, MIT): `skills/design-system-patterns/references/`.

Measured on 2026-12-23 by this project:

| Set | Version | Sample | Findings |
| --- | --- | --- | --- |
| Lucide | HEAD 2026-12-23 | 1500 of 2212 | 24×24, stroke 2, round caps and joins on 100%, arcs on 71% of icons, radii 2 (1908) then 1 (932) |
| Tabler | HEAD 2026-12-23 | 1500 of 5654 | 24×24, stroke 2, round caps and joins on 100%, arcs on 84%, radii 2 (1886) then 1 (1099) |
| Feather | HEAD 2026-12-23 | all 287 | 24×24, stroke 2, round caps and joins on 100%, arcs on 51%, radius 2 dominant |
| Bootstrap Icons | HEAD 2026-12-23 | 1500 of 2078 | 16×16, filled idiom (0% stroked), radii 0.5 (5983) then 1 then 2 |

Contrast figures were computed with the WCAG 2.1 relative-luminance formula.
