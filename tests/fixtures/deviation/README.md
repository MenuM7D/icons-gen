# Deviation gate fixtures

Real tiles, taken out of the release APKs, kept so the gate can be tested against what actually
shipped rather than against something invented for the test.

| file | where it came from | what is wrong with it |
| --- | --- | --- |
| `bad-v2-192px.png` | V2, drawable `dgajpoft` | still C22's 192 px artwork in a 144 px pack |
| `bad-v3-dfast-clipped.png` | V3, drawable `m7d_dfast` | the mark was rescaled on the rendered tile: blurred, and clipped by the plate edge |
| `bad-v3-instinct-patch.png` | V3, drawable `m7d_instinct` | a light source read as its own mark: the whole tile greyed, with the rectangle it was cut from left as a patch |
| `bad-v4-andcode-frame.png` | V4, drawable `m7d_andcode` | the source's bright halo became part of the mark: a faint rounded-rectangle frame round it |
| `bad-v3-nexora-unchanged.png` | V3, drawable `m7d_nexora` | a tile claimed as changed that was byte-identical to V2's; the byte check is what catches this one, not the tile gate |
| `good-v5-*.png` | V5 | the corrected tiles, which must pass |

The byte-level rule those last two exist for lives in `scripts/tile_diff.py`.

## The frame, and how the rule was calibrated

The frame is a faint axis-aligned line the tile carries round its mark that the artwork never
drew: V4's andcode is the case, where the source's bright halo came through as a rounded
rectangle round the mark.

It cannot be found against the tile's own plate. Measured that way, 14% of healthy tiles carry a
faint straight line of their own, because the lines are the plate's - its rim, its grain - and the
andcode frame measures inside that range. What works is differencing every tile against the
**pack's median plate** (the per-pixel median across a sample of the pack's tiles: the mark sits
somewhere different in every tile, so it is not in the median, while everything the pack draws on
every tile is). Against that plate a tile's own edges are the only thing left.

An edge counts only when it stands alone in the plate (no ink within 3 px, so a stroke of the
artwork is never one), is thin and straight, lies outside the mark's own box, and has its twin
facing it across the mark. One faint line is normal; two facing each other is a frame.

The plate is read at the **80th percentile** of the sample, not the median: a mark only darkens
the plate, and at the pixels where half the pack carries ink a median follows the ink and the
plate comes out dark through the middle of the tile, which turns the boundary of that dark patch
into a frame of its own. Read at the bright side of the spread the plate is the plate everywhere
(249 across the tile, 183 only at the rim).

Measured on the shipped V5 pack, 48,111 tiles, plate luminance 249.1:

| | tiles | frame score |
| --- | --- | --- |
| V4's andcode, in V4's own pack | 1 | 52 px, first of 48,111 |
| V5, tiles the rule names | 7 | 23-122 px |

The seven are aju8750f, iky6pldw, mn2a3kch, mtd96d0w, p3f37ksz, q0qn35cz, ypd01kgp. Six of them
carry a source's filled badge behind the mark, which the pass used to strip to its edge; the pass
now puts the fill back (`with_badge_fill` in `passes/glass_pass.py`) and those tiles are clean
when re-rendered. What is left open is written up with the V6 rebuild.

`deviation-plate.png` is the plate those numbers were taken from, recorded so the fixtures (a
handful of tiles, too few to have a plate of their own) are measured against the pack's own
pixels. Rebuild it with `python scripts/deviation_plate.py <apk>`, and re-record it whenever the
shipped pack changes.
