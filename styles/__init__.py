"""Every style in one place, one folder each.

A style is a folder named after it, holding everything that belongs to it:

    styles/<name>/style.py    the tokens, the fit it draws in, and the fits it suits
    styles/<name>/docs.md     why it looks the way it does, and where its numbers come from
    styles/<name>/icons/      a sample of real icons in that style, rendered by the pass
    styles/<name>/fits.md     (engrave-ink) the fit research: what is used, where, and why

Adding a style means adding a folder. Nothing here is a list to keep in step: the registry reads
the folders, so a style cannot be half-registered, and removing a folder removes the style and
nothing else.

Folder names carry hyphens (`engrave-ink`), which Python cannot import as a package name, so the
modules are loaded from their file paths.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def folders():
    """Every style folder, by name, in alphabetical order."""
    return sorted(p.name for p in ROOT.iterdir()
                  if p.is_dir() and (p / 'style.py').exists())


def module(folder):
    key = 'styles_' + folder.replace('-', '_')
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, ROOT / folder / 'style.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def all():
    """Every style, by name, including any a folder declares as extras (ios-<app>)."""
    out = {}
    for f in folders():
        m = module(f)
        out[m.STYLE.name] = m.STYLE
        out.update(getattr(m, 'EXTRA_STYLES', {}) or {})
    return out


def get(name):
    return all()[name]


def names():
    return sorted(all())


def suited(folder):
    """The fits this style is right for, with the reason for each."""
    return dict(getattr(module(folder), 'FITS_SUITED', {}) or {})
