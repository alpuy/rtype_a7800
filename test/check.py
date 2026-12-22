"""Compares MAME screenshots of every level with the picture expected from the extracted map.
  python3 test/check.py R-Type_C64_EN.zip viewer.a78       (needs mame, numpy and pillow)
"""
import glob, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'tool'))
import levels, unpack
from viewer7800 import LEVELS
TOP = 12                        # first map line in a MAME screenshot
FRAMES = (200, 430, 660, 890)      # before the end of the shortest level at full speed


def shots(k, d):
    # SELECT k times, then hold the button (fast scroll)
    s = ''.join('%d:S,%d:-,' % (20 + i * 12, 26 + i * 12) for i in range(k)) + '130:F-'
    subprocess.run([os.path.join(H, 'run.sh'), sys.argv[2], '25', 'l%d' % k], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   env=dict(os.environ, OUTDIR=os.path.join(d, str(k)), SCRIPT=s, SNAPS=','.join(map(str, FRAMES))))
    return sorted(glob.glob(os.path.join(d, str(k), 'l%d_*.png' % k)))


def expected(lv):
    """colour index per pixel: 0 background, 1-2 common, 3+k third colour"""
    ch = np.array([[[b >> (6 - 2 * q) & 3 for q in range(4)] for b in c] for c in lv['chars']], np.uint8)
    m = np.frombuffer(bytes(lv['map']), np.uint8).reshape(levels.ROWS, levels.COLS)
    pal = np.zeros(m.shape, np.uint8)
    for y, r in enumerate(lv['rows']):
        x = 0
        for w, q in r:
            pal[y, x:x + w] = q
            x += w
    p = ch[m].transpose(0, 2, 1, 3).reshape(152, -1)
    q = pal.repeat(8, 0).repeat(4, 1)
    return np.where(p == 3, 3 + q, p)


files = unpack.load(sys.argv[1])
base = unpack.main_image(files)
bad = 0
with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(4) as ex:
    jobs = list(ex.map(lambda k: shots(k, d), range(len(LEVELS))))
    for k, n in enumerate(LEVELS):
        lv = levels.convert_level(base, unpack.level_image(files, n, base)[0], n)
        e = expected(lv)
        assert len(jobs[k]) == len(FRAMES), 'no screenshots for level %d' % n
        for f, fn in zip(FRAMES, jobs[k]):
            im = np.array(Image.open(fn).convert('RGB')).astype(int)[:, ::2]
            im = (im[..., 0] << 16 | im[..., 1] << 8 | im[..., 2])[TOP:TOP + 152]
            ok = np.ones((152, 160), bool)
            ok[56:88, 56:76] = False            # the ship
            fg = im != 0
            diff = [((e[:, x:x + 160] != 0) != fg)[ok].sum() for x in range(e.shape[1] - 160)]
            results = []
            for x in [x for x, v in enumerate(diff) if v == min(diff)]:     # repeated patterns give ties
                w, wrong = e[:, x:x + 160], 0
                for v in np.unique(w[ok]):      # every index must be a single colour
                    _, cnt = np.unique(im[ok & (w == v)], return_counts=True)
                    wrong += cnt.sum() - cnt.max()
                results.append((wrong, x))
            wrong, x = min(results)
            bad += wrong
            print('level %d frame %4d: position %4d px, %d wrong pixels' % (n, f, x, wrong))
print('TOTAL wrong pixels:', bad)
sys.exit(bad != 0)
