"""Makes the close-up surfaces of walls: site/data/walls.webp, from scans that ambientCG gives away (CC0).

usage: python3 tools/walls/surfaces.py WORK_DIR site/data      (needs numpy, pillow and scipy; downloads about 150 MB into WORK_DIR)

The picture is grey: nine squares of 512 pixels below each other, one per material, and to the right of each its relief (white sticks out). facade.js says how large each is on a wall.
Every square has the same middle brightness, so that a wall keeps its own colour, and large stains are taken out, so that the repeat doesn't show.
The bricks are cut out of their scan one by one and laid again, eight in a row and 24 rows, in a perfect running bond: the shader can then tell them apart and give each its own shade.
"""
import io
import os
import sys
import urllib.request
import zipfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

SIDE, ACROSS, ROWS = 512, 8, 24
#         material             scan                contrast  relief  stains kept
LAYERS = [('brick', 'Bricks092', .15, 1., 1.), ('limestone', 'Concrete034', .075, .8, .3), ('brownstone', 'Concrete047A', .13, 1., .4), ('concrete', 'Concrete042A', .10, .8, .5),
          ('stucco', 'Plaster001', .06, .8, .3), ('paint on iron', 'PaintedPlaster001', .06, .5, .4), ('granite', 'Granite001A', .16, .2, .5), ('grime', 'Concrete030', .17, .6, 1.), ('rough blocks', 'Bricks076A', .15, 1., .8)]


def scan(work, name):
    """Colour as grey, and height, 0 to 1."""
    f = f'{work}/{name}_1K-JPG.zip'
    if not os.path.exists(f):
        r = urllib.request.Request(f'https://ambientcg.com/get?file={name}_1K-JPG.zip', headers={'User-Agent': 'wall-surfaces/1.0'})
        with urllib.request.urlopen(r) as src, open(f, 'wb') as out: out.write(src.read())
    z = zipfile.ZipFile(f); read = lambda kind: Image.open(io.BytesIO(z.read(f'{name}_1K-JPG_{kind}.jpg')))
    grey = np.asarray(read('Color').convert('RGB'), float) @ [.3, .59, .11] / 255; high = np.asarray(read('Displacement').convert('L'), float) / 255; return grey, high


def even(v, wide, keep):
    """Takes out most of what is wider than `wide` pixels."""
    return v - (1 - keep) * (gaussian_filter(v, wide, mode='wrap') - v.mean())


def spread(v, contrast): return np.clip(.5 + (v - v.mean()) / max(v.std(), 1e-6) * contrast, .02, .98)


def bricks(grey, high):
    """The scan has 18 rows of 5 bricks. Finds the joints, then lays the bricks anew."""
    n = len(grey); smooth = lambda v, s: gaussian_filter(v, s, mode='wrap'); rows = 18; per = n / rows; line = smooth(high.mean(1), 4)
    at = np.array([min((int(round(k * per)) + d for d in range(-14, 15)), key=lambda y: line[y % n]) for k in range(rows)], float); at = np.r_[at, at[0] + n]; found = []
    for k in range(rows):
        y = np.arange(int(at[k]) + 14, int(at[k + 1]) - 13) % n; line2 = smooth(high[y].mean(0), 4); wide = n / 5; start = min(range(int(wide)), key=lambda x: sum(line2[int(x + i * wide) % n] for i in range(5)))
        x = [min((int(start + i * wide) + d for d in range(-14, 15)), key=lambda q: line2[q % n]) for i in range(5)]; x.append(x[0] + n); found += [(at[k], at[k + 1], x[i], x[i + 1]) for i in range(5)]
    w, h = SIDE // ACROSS, SIDE / ROWS; G, H = np.zeros((SIDE, SIDE)), np.zeros((SIDE, SIDE)); rng = np.random.default_rng(3); order = np.concatenate([rng.permutation(len(found)) for _ in range(3)]); mean = grey.mean(); k = 0; Y, X = np.mgrid[0:SIDE, 0:SIDE] + .5
    for r in range(ROWS):
        for c in range(ACROSS):
            y0, y1, x0, x1 = found[order[k]]; k += 1; mine = (np.floor(Y / h) == r) & (np.floor(((X - (r % 2) * w / 2) % SIDE) / w) == c); u = ((X[mine] - (r % 2) * w / 2) % SIDE) / w - c; v = Y[mine] / h - r
            if rng.random() < .5: u = 1 - u
            if rng.random() < .5: v = 1 - v
            # A joint is a centimetre of 21 across and of 6.7 up; in the scan it is thinner, so stretch it to that.
            fit = lambda t, joint, was: np.interp(t, [0, joint / 2, 1 - joint / 2, 1], [0, was / 2, 1 - was / 2, 1]); u, v = fit(u, 1 / 21, .052), fit(v, 1 / 6.7, .20)
            p = np.stack([y0 + v * (y1 - y0), x0 + u * (x1 - x0)]); g = map_coordinates(grey, p, order=1, mode='grid-wrap'); z = map_coordinates(high, p, order=1, mode='grid-wrap'); face = (np.abs(u - .5) < .44) & (np.abs(v - .5) < .36)
            G[mine] = np.where((np.abs(u - .5) < .474) & (np.abs(v - .5) < .40), (g - np.median(g[face])) * 1.6 + .5 + .45 * (np.median(g[face]) - mean), .5 + (g - .62) * .8); H[mine] = z - np.median(z[face])
    H = np.clip(1 + H / -np.percentile(H, 4), 0, 1.25) / 1.25; return np.clip(G, .1, .9), H


def main(work, site):
    os.makedirs(work, exist_ok=True); out = np.zeros((SIDE * len(LAYERS), SIDE * 2))
    for i, (name, of, contrast, relief, keep) in enumerate(LAYERS):
        grey, high = scan(work, of)
        if i == 0: g, z = bricks(grey, high); g = spread(g, contrast)
        else:
            small = lambda v: np.asarray(Image.fromarray(v.astype(np.float32)).resize((SIDE, SIDE * v.shape[0] // v.shape[1]), Image.LANCZOS)); g, z = small(grey), small(high); g, z = (np.vstack([v] * (SIDE // len(v))) for v in (g, z)); g = spread(even(g, 40, keep), contrast); z = spread(even(z, 12, .1) if name != 'rough blocks' else even(z, 60, .3), .16 * relief)
        out[i * SIDE:(i + 1) * SIDE] = np.hstack([g, z])
    f = site + '/walls.webp'; Image.fromarray(np.round(out * 255).astype(np.uint8)).convert('RGB').save(f, quality=72, method=6); print(os.path.getsize(f) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
