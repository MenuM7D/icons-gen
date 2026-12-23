"""Run the chosen style over the whole source set: every drawable in the pack, engraved."""
import io, os, sys, time, zipfile
sys.path.insert(0, '/tmp/ig2')
from PIL import Image
from iconsgen import style as S
from passes import engrave_pass as E

SRC = '/downloads/Glassify-Dark-v3.1.0.apk'
OUT = '/downloads/work/engrave_ink'
os.makedirs(OUT, exist_ok=True)
st = S.get('engrave-ink')

t0 = time.time()
done = skipped = 0
fails = []
with zipfile.ZipFile(SRC) as z:
    names = [n for n in z.namelist()
             if n.startswith('res/drawable-nodpi-v4/') and n.endswith('.png')]
    total = len(names)
    print('total %d' % total, flush=True)
    for name in names:
        dst = os.path.join(OUT, os.path.basename(name))
        if os.path.exists(dst):
            skipped += 1
            continue
        im = Image.open(io.BytesIO(z.read(name)))
        tile = E.render_art(im, st, max(im.size))
        if tile is None:
            fails.append(name)
            continue
        tile.save(dst, 'PNG', compress_level=6)
        done += 1
        if done % 2000 == 0:
            el = time.time() - t0
            rate = el / done
            print('%d/%d  %.1f min  %.1f ms/icon  eta %.1f min'
                  % (done, total, el / 60, rate * 1000, (total - done - skipped) * rate / 60),
                  flush=True)
print('DONE rendered %d skipped %d failed %d in %.1f min'
      % (done, skipped, len(fails), (time.time() - t0) / 60), flush=True)
if fails:
    print('FAILED: ' + ' '.join(fails[:50]), flush=True)
