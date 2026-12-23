# my-styles

The source of truth for our own icons. `styles/` is the engine's style library; this folder is the
other half of the same idea: every icon we build gets a folder named after it, holding everything
that belongs to it, complete enough to rebuild that icon from what is in the repo alone.

It is not only an archive. `iconsgen/ownicons.py` reads these folders, and the pack build and
`rebuild.py` both go through it, so the file that is kept is the file that runs. A built APK does
not live here: a pack is archived as a GitHub Release (see the root README).

Nothing we make should live only in a scratch directory or a chat. If it is not here, it is lost.

## The naming rule

A folder is the icon's name in kebab-case: lowercase, words joined by hyphens, no prefix and no
spaces (`gravity-note`, not `Gravity Note`, not `m7d_gravity`).

The drawable name the pack ships is **not** the folder name. It carries the pack's own prefix and
one drawable can serve two components, so it is recorded in `icon.json` (`"drawable": "m7d_gravity"`)
where it can change without renaming anything.

## What is in a folder

```
my-styles/<name>/
  icon.json      the recipe: source, extraction, framing, tone layers, drawable, components
  source/        the asset exactly as it came from the app, plus any original path data as text,
                 and for a vector source the exact 1024 px raster the drawable was built from
                 (<name>.1024.png)
  renders/       144.png  the size the pack ships
                 132.png  the size a launcher draws
                 432.png  3x nearest neighbour, for reading the edge
  pack/          <drawable>.png, the exact bytes that went into the APK
  docs.md        what the icon is, where the source came from, how it is framed, and any known
                 difference between the source and what shipped
```

`docs.md` is where provenance lives, in words: the repository and path the asset came from, the
licence if it is not ours, and anything we could not reproduce exactly.

## Adding an icon

1. `mkdir my-styles/<name>`, and put the asset in `my-styles/<name>/source/`.
2. Write `icon.json`: `source` (path inside the folder), `raster` (for a vector source: the 1024 px
   raster the drawable is built from), `extraction` (`svg`, `illustration`, `dark`, `bright`),
   `framing` (`adaptive` or `tile`), `layers` (one entry per tone, each with a rule on the source's
   own values), `drawable`, `components`.
   For a vector source, `python my-styles/rebuild.py <name> --rasterise` writes that raster from
   the SVG. It needs a real SVG renderer, so it is a one-time step on a working machine; everything
   after it reads the raster and needs nothing but Python.
3. Write `docs.md`: what it is, where it came from, how it is framed, what is known to differ.
4. `python my-styles/rebuild.py <name>` writes `renders/` and `pack/`.
5. `python my-styles/rebuild.py <name> --check` must print OK. If it does not, the recipe and the
   shipped drawable disagree, and that is a defect to fix rather than a check to skip.

Changing an icon means updating its renders and its `pack/` file in the same commit, so the folder
never describes an icon that no longer exists.

## How it is kept true

`scripts/my_styles_check.py` runs in preflight and in CI. It checks every folder for the files
above and rebuilds each icon from its own folder, byte for byte against `pack/`. An icon whose
recipe no longer reproduces what shipped fails the build.
