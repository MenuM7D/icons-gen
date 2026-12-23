# The releases: what each build is

Every built pack is archived as a GitHub Release on this repo, one per build. This is the record of
what each one is. **Dark Space Icon starts at C22**: C22 is the first approved pack and the reference
every later pack is measured against. Everything before it was made while the engine was still
changing, so it is development history, kept rather than approved.

Sizes and counts below are measured from the archived APK itself, not from build notes.

| build | release title | size | drawables | ours | PNG storage | status |
| --- | --- | --- | --- | --- | --- | --- |
| first | First Woodcut | 182.0 MB | 48,110 | 4 | full colour | development |
| C | Clean Rebuild | 182.0 MB | 48,110 | 4 | full colour | development |
| C4 | Rebuild Two | 182.0 MB | 48,110 | 4 | full colour | development |
| C5 | Rebuild Three | 182.0 MB | 48,110 | 4 | full colour | development |
| C6 | All Five In | 182.0 MB | 48,111 | 5 | full colour | development |
| C7 | Five In, Repacked | 182.0 MB | 48,111 | 5 | full colour | development |
| C8 | Five In, Repacked Two | 182.0 MB | 48,111 | 5 | full colour | development |
| C9 | Five In, Repacked Three | 182.0 MB | 48,111 | 5 | full colour | development |
| C10 | Slim Full Colour | 175.3 MB | 48,111 | 5 | full colour | development |
| C11 | Large Full Colour | 182.6 MB | 48,111 | 5 | full colour | development |
| C12 | Source Pack - First Palette | 146.1 MB | 48,111 | 5 | palette | source |
| C14 | Source Pack - Palette Two | 146.2 MB | 48,111 | 5 | palette | source |
| C15 | Full Colour Again | 178.2 MB | 48,111 | 5 | full colour | development |
| C16 | Full Colour, Lighter | 166.6 MB | 48,111 | 5 | full colour | development |
| C17 | The Shipped Check | 155.7 MB | 48,111 | 5 | full colour | development |
| C18 | Oversized Trial | 372.9 MB | 48,111 | 5 | full colour | development |
| C19 | Mixed Storage | 248.7 MB | 48,111 | 5 | mixed | development |
| C20 | Palette Three | 146.6 MB | 48,111 | 5 | palette | development |
| C21 | Palette Four | 146.6 MB | 48,111 | 5 | palette | development |
| C22 | **Dark Space Icon v1** | 142.8 MB | 48,111 | 5 | palette | **approved** |
| V2 | **Shadow Glass** | 147.1 MB | 48,111 | 5 | palette | **approved** |

**V2 is the first build under the new naming.** Builds numbered C are the woodcut line; V numbers
are the glass line, so the build after V2 is V3, not C23. V2 keeps C22's structure - the same
48,111 drawables, the same five of ours - and changes the art: every tile is a Shadow Glass render,
a translucent plate the wallpaper reads through, with the mark as a shadow under the glass. Four
sources have no mark to draw and keep C22's drawable. Tiles are quantised to a 64-colour palette
with alpha, which is why 147.1 MB is only 3% over C22's 142.8 MB while the plate is translucent.
The fit is squircle; its safe box is 0.801 against the pack's 0.770, and the difference is 3 px at
each corner of a 144 px tile, so it does not show at drawer size.

V2 is also the first build signed with the current release key; see `signing/README.md`. C22 and
everything before it were signed with an earlier key that no longer exists, so V2 does not install
over C22 - the old pack has to be uninstalled first.

Three builds are gone and cannot be archived: C2, C3 and C13.

C12 and C14 sit with the source rather than with our builds: they are the Glassify Dark 3.1.0
artwork itself, kept as the reference the source set is read from.

Where two builds measure identically (C7/C8/C9, C20/C21) their names carry the build number,
because there is no record of what changed between them. The notes on each release carry the exact
size, md5 and counts, so nothing rests on a name alone.

The next build is V3. Archive it with:

```
python scripts/release_pack.py --tag V3 --pack out/V3.apk --notes notes.md --name "Shadow Glass v2"
```
