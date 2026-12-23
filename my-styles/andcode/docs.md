# ANDCODE

The `NC</>` mark of the ANDCODE app.

- **Source** `source/andcode.png`, the upstream 1024 px master from yuga-hashimoto/andcode. It is a
  full-bleed navy tile, so the mark is its bright pixels, and the tile's own lit edge is excluded by
  insetting the frame, the same move the pack rebuild makes with `rim_band`; otherwise the plate's
  outline comes through as a second frame inside ours.
- **Framing** tile (the source's own framing), then the pack's own tile.
- **Pack output** `pack/m7d_andcode.png`, registered against
  `com.yugahashimoto.andcode/com.yugahashimoto.andcode.MainActivity`.
- **Third party.** The artwork is the upstream app's own icon, kept here as the source for a
  rebuilt drawable. See THIRD_PARTY.md at the root of the project.

Rebuild: `python my-styles/rebuild.py andcode`.
