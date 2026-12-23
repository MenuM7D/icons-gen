# Gravity Note

The note card of the Gravity Note app.

- **Source** `source/gravity_foreground.png`, the app's own adaptive foreground at 432 px
  (`mipmap-xxxhdpi/ic_launcher_foreground.png` in the app's repository). It is an illustration, not
  a flat mark: the card and its lines are what stands out from the card's own background, so the
  extraction takes the bright body plus anything that departs from its own blur.
- **Framing** adaptive (the centre 72 of 108), then the pack's own tile.
- **Pack output** `pack/m7d_gravity.png`, registered against
  `com.gravitynote.app/com.gravitynote.app.MainActivity`.

Rebuild: `python my-styles/rebuild.py gravity-note`.
