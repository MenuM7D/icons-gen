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
