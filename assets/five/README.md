# The five custom tiles

One PNG per app, 144 px, ink on the Blush plate with the accent dot and the soft edge.

They are generated, not drawn: `passes/five_tiles.py` documents the source and the extraction
for each app. Nothing here is redrawn by hand, and none of it comes from a screenshot.

| tile | source |
| --- | --- |
| dfast | MenuM7D/dfast, drawable/ic_launcher_foreground.xml (vector, two paths) |
| gravity | MenuM7D/Gravity-note (private), mipmap-xxxhdpi/ic_launcher_foreground.png, 432 px |
| instinct | Play listing co.instinct.mobile, 512 px store icon |
| andcode | yuga-hashimoto/and-code, brand/andcode_icon_master_1024.png |
| nexora | the NEXORA APK's adaptive icon foreground vector (108x108, three paths) |

DFast is the one tile with two tones: its second chevron keeps the 0.72 alpha the app gives it,
because flattening it merges the double chevron into one arrow.
