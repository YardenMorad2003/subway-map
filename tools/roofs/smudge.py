"""Roofs whose photo is smeared or blotched get a clean roof of the same tone.

usage: python3 tools/roofs/smudge.py site/data [auto | see X Y]      after tools/photo/newer.py, gone.py and the others that write p/new.json; can be run again. $PHOTO_WORK/smudge keeps the photo (about 25 MB a square). Needs numpy and opencv; about 20 minutes the first time.

Looks at every flat roof of 150 m2 and more in the city's photo of 2016, half a metre to a pixel, in the squares of photos.py, and marks two kinds:
  blotched: a pale roof with many soft-edged patches a little darker than the rest (planters and stains that the photo shows as grey-green smudges, standing water, moss). The deep shade of a machine or a higher wall does not count, and a roof with much of it is left alone.
  smeared: hardly any fine detail on a large roof, as where the photo was stretched over a tall house.
Each goes into site/data/p/new.json with code 93 and its mean colour; earth-worker.js paints the roof in that colour and roof.js lays its made-up wear on it. Measured: where the roofs are and their mean colour. A guess: that the dark patches are faults of the photo and not the roof's own.
As it is, only the roofs named in LIST are written. The rule that should find the others (`auto`) is not good enough yet: at half a metre to a pixel it cannot tell planters and stains from a field of real machines, and marked 10 roofs in the square of Chelsea, most of them wrongly. Don't run `auto` for the public map before the rule is better.
With `see X Y` it prints the numbers of the roofs at that place of the map instead."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import CELL, Roofs  # noqa: E402
import photos  # noqa: E402

WORK = os.environ.get('PHOTO_WORK', '/tmp/w') + '/smudge'; C = 500; CODE = 93
LEAST, DEEP, DARK, SHARE, SOFT, PATCHES, SHADE, PALE, BLUR, LARGE = 250, .5, .8, (.08, .5), .10, 6, .12, 120, .016, 600   # m2 of roof at least; darker than this share of the roof's median is the shade of a wall or a machine, and what lies beside it is left out; darker than this is a blotch; the share of the roof that blotches may take; how hard their edge may be, as a share of the median to a pixel; how many of 1.5 m2 and more, and one to 90 m2 at least; how much shade at most; only pale roofs; fine detail below this is a smear, on roofs of this size

LIST = [(-4304, 1236)]   # roofs named by hand, by a place on them: Chelsea Market's neighbour at Ninth Avenue and 15th Street, whose planters and stains the photo shows as grey-green smudges


def lift(l):
    """The photo's brightness as earth-worker.js shows it (LIFT there)."""
    return l + 62 * (1 - l / 124) ** 2 if l < 124 else 190 + (l - 190) * .8 if l > 190 else l


def picture(i, j, pool):
    """The photo of a square, half a metre to a pixel, row 0 in the south."""
    f = f'{WORK}/{i}_{j}.jpg'
    if not os.path.exists(f): os.makedirs(WORK, exist_ok=True); cv2.imwrite(f, photos.area('16', 18, i * CELL, (j + 1) * CELL, CELL * 2, CELL * 2, .5, pool), [cv2.IMWRITE_JPEG_QUALITY, 93])
    return cv2.imread(f)[::-1]


def roofs(R, i, j, pool):
    """[corners, mean colour, share that is dark, patches, softness of their edge, fine detail, area, which kind or None] for the flat roofs of a square."""
    L = R.all(i, j); own = R.square(i, j)[0]; im = picture(i, j, pool); grey = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); out = []
    if not im.any(): return out
    gx = cv2.Sobel(grey, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(grey, cv2.CV_32F, 0, 1, ksize=3) / 8; slope = np.hypot(gx, gy); fine = np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 1.2))
    for k, r in enumerate(L):
        if not r[2] or r[1] < 4: continue
        a, b, c, d = (int(max(0, min(CELL * 2, round((v - o) * 2)))) for v, o in zip(r[4:8], (i * CELL, j * CELL, i * CELL, j * CELL))); a, b, c, d = a, b, c + 1, d + 1
        if c - a < 12 or d - b < 12: continue
        m = (own[b:d, a:c] == k + 1).astype(np.uint8); m = cv2.erode(m, np.ones((5, 5), np.uint8)); n = int(m.sum())
        if n < LEAST * 4 * .7: continue
        g = grey[b:d, a:c]; on = m > 0; med = float(np.median(g[on]))
        if med < 25: continue
        deep = ((g < DEEP * med) & on).astype(np.uint8); dark = ((g < DARK * med) & on).astype(np.uint8) & (1 - cv2.dilate(deep, np.ones((5, 5), np.uint8))); share = dark.sum() / n; shade = deep.sum() / n
        count, _, stats, _ = cv2.connectedComponentsWithStats(dark, connectivity=8); patches = int((stats[1:, cv2.CC_STAT_AREA] >= 6).sum())
        rim = (cv2.dilate(dark, np.ones((3, 3), np.uint8)) - cv2.erode(dark, np.ones((3, 3), np.uint8))) & m; soft = float(slope[b:d, a:c][rim > 0].mean() / med) if rim.any() else 1.
        detail = float(fine[b:d, a:c][on].mean() / med); mean = im[b:d, a:c][on].mean(0)[::-1]
        kind = 'blotched' if SHARE[0] < share < SHARE[1] and patches >= PATCHES and patches > n / 4 / 90 and soft < SOFT and shade < SHADE and med > PALE else 'smeared' if detail < BLUR and n > LARGE * 4 and share < .02 and shade < .02 else None
        out.append((r[0], mean, share, patches, soft, detail, n / 4, kind))
    return out


if __name__ == '__main__':
    site = sys.argv[1]; R = Roofs(site); pool = ThreadPoolExecutor(48)
    if len(sys.argv) > 3 and sys.argv[2] == 'see':
        x, y = float(sys.argv[3]), float(sys.argv[4]); i, j = int(x // CELL), int(y // CELL); all_ = roofs(R, i, j, pool)
        for p, mean, share, patches, soft, detail, size, kind in all_:
            if cv2.pointPolygonTest(p.astype(np.float32), (x, y), True) > -30: print(f'{p.mean(0).round()} {size:.0f} m2  dark {share:.2f} in {patches}, edge {soft:.3f}, detail {detail:.3f}  {kind}')
        v = np.array([[r[2], r[4], r[5]] for r in all_]); print(len(all_), 'roofs; dark share, edge, detail at 10, 50, 90 of 100:', np.percentile(v, [10, 50, 90], 0).round(3).tolist(), {k: sum(r[7] == k for r in all_) for k in ('blotched', 'smeared')}); sys.exit()
    file = f'{site}/p/new.json'; new = {k: [s for s in v if s[0] != CODE] for k, v in json.load(open(file)).items()}; n = {}; auto = 'auto' in sys.argv; squares = photos.CORE if auto else sorted({(int(x // CELL), int(y // CELL)) for x, y in LIST})
    for i, j in squares:
        for p, mean, *_, kind in roofs(R, i, j, pool):
            named = any(cv2.pointPolygonTest(p.astype(np.float32), q, False) >= 0 for q in LIST)
            if not (named or auto and kind): continue
            kind = 'named' if named else kind; n[kind] = n.get(kind, 0) + 1; L = float(mean @ (.3, .59, .11)); mean = mean * lift(L) / max(L, 1); tone = int(min(255, mean[0])) << 16 | int(min(255, mean[1])) << 8 | int(min(255, mean[2]))
            for u in range(int(p[:, 0].min() // C), int(p[:, 0].max() // C) + 1):
                for v in range(int(p[:, 1].min() // C), int(p[:, 1].max() // C) + 1): new.setdefault(f'{u}_{-v - 1}', []).append([CODE, tone, *(int(round(w)) for q in p for w in (q[0] - u * C, (v + 1) * C - q[1]))])
        print(i, j, n, flush=True)
    json.dump({k: v for k, v in new.items() if v}, open(file, 'w'), separators=(',', ':')); print(n)
