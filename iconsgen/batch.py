"""Engrave a whole directory of icons in one run (the 48k case).

Parallel, resumable, and it reports what it did: processed, skipped because the
output already exists, and failed with the reason.
"""
import os
import time
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

from . import engrave as engrave_mod


def _one(args):
    src, dst, style = args
    try:
        im = Image.open(src)
        engrave_mod.engrave(im, style).save(dst, compress_level=6)
        return (src, None)
    except Exception as e:  # noqa: BLE001 - reported, never swallowed silently
        return (src, str(e))


def engrave_dir(src_dir, out_dir, style='engraved', workers=None, resume=True, limit=None,
                extensions=('.png', '.webp')):
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(f for f in os.listdir(src_dir) if f.lower().endswith(extensions))
    if limit:
        files = files[:limit]
    todo, skipped = [], 0
    for f in files:
        dst = os.path.join(out_dir, f)
        if resume and os.path.exists(dst):
            skipped += 1
            continue
        todo.append((os.path.join(src_dir, f), dst, style))

    t0 = time.time()
    done = 0
    failures = []
    workers = workers or max(1, (os.cpu_count() or 2))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for src, err in ex.map(_one, todo, chunksize=64):
            if err:
                failures.append((src, err))
            else:
                done += 1
    secs = time.time() - t0
    return dict(total=len(files), processed=done, skipped=skipped, failed=len(failures),
                seconds=round(secs, 1),
                per_second=round(done / secs, 1) if secs else None,
                failures=failures[:20])
