"""Makes the close-up surfaces of the ground: site/data/ground.webp, from scans that ambientCG gives away (CC0).

usage: python3 tools/streets/surfaces.py WORK_DIR site/data      (needs numpy, pillow and scipy; downloads about 40 MB into WORK_DIR)

The picture is grey: five squares of 1024 pixels below each other, one per material. The first four have the same middle brightness, so that the shader in streets.js decides the colour,
and large stains are taken out, so that the repeat doesn't show. Light from the side is painted in, from each scan's relief. The fifth holds cracks, drawn here: white is whole, black is open.
"""
import io
import os
import sys
import urllib.request
import zipfile

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

SIDE = 1024
#         material         scan          contrast  light from the side  stains kept
LAYERS = [('asphalt', 'Asphalt031', .15, .5, .2), ('worn asphalt', 'Asphalt026C', .16, .3, 1.), ('concrete', 'Concrete023', .13, .5, .5), ('grass', 'Grass004', .17, .5, .3)]


def scan(work, name):
    f = f'{work}/{name}_1K-JPG.zip'
    if not os.path.exists(f):
        r = urllib.request.Request(f'https://ambientcg.com/get?file={name}_1K-JPG.zip', headers={'User-Agent': 'ground-surfaces/1.0'})
        with urllib.request.urlopen(r) as src, open(f, 'wb') as out: out.write(src.read())
    z = zipfile.ZipFile(f); read = lambda kind: np.asarray(Image.open(io.BytesIO(z.read(f'{name}_1K-JPG_{kind}.jpg'))).convert('RGB'), float) / 255; return read('Color') @ [.3, .59, .11], read('NormalGL')


def cracks():
    """Cracks as streets get them: long ones that wander, short ones across, and a few worn-out places where they meet in a net. Runs over the edges, so it repeats without a seam."""
    r = np.random.default_rng(11); big = SIDE * 2; im = Image.new('L', (big, big), 0); d = ImageDraw.Draw(im)
    def line(x, y, way, steps, wide, deep, bend, fork=0.):
        turn = 0.
        for _ in range(steps):
            turn = turn * .7 + r.normal(0, bend); a = way + turn; u, v = x + np.cos(a) * 9, y + np.sin(a) * 9; w = max(1, round(wide * r.uniform(.5, 1.5)))
            for i in (-big, 0, big):
                for j in (-big, 0, big): d.line((x + i, y + j, u + i, v + j), fill=int(deep * r.uniform(.6, 1)), width=w)
            x, y = u % big, v % big
            if r.random() < fork: line(x, y, way + r.choice([-1, 1]) * r.uniform(.5, 1.4), int(r.integers(5, 26)), max(1, wide * .6), deep * .8, bend, fork * .3)
    for _ in range(7): line(*r.uniform(0, big, 2), r.normal(0, .08), int(r.integers(70, 220)), 3.4, 235, .22, .035)
    for _ in range(8): line(*r.uniform(0, big, 2), np.pi / 2 + r.normal(0, .2), int(r.integers(30, 120)), 3., 215, .28, .04)
    for _ in range(46): line(*r.uniform(0, big, 2), r.uniform(0, 7), int(r.integers(6, 34)), 1.6, 165, .35, .03)
    y, x = np.mgrid[0:big, 0:big].astype(np.float32); net = np.zeros((big, big), np.float32)
    for _ in range(6):
        cx, cy, size = *r.uniform(0, big, 2), r.uniform(130, 260); dx, dy = (x - cx + big / 2) % big - big / 2, (y - cy + big / 2) % big - big / 2; near = np.hypot(dx, dy * 1.5) < size * 1.2; px, py = dx[near], dy[near]
        p = r.uniform(-size * 1.4, size * 1.4, (int(size * size * 7.84 / 900), 2)); at = np.stack([px + 5 * np.sin(py / 13), py + 5 * np.sin(px / 11)], 1); a, i = cKDTree(p).query(at, k=2); gap = (a[:, 1] ** 2 - a[:, 0] ** 2) / 2 / np.hypot(*(p[i[:, 1]] - p[i[:, 0]]).T)   # how far to the middle between two stones
        fade = np.clip((1.1 + .3 * np.sin(px / 23 + size) * np.cos(py / 19) - np.hypot(px, py * 1.5) / size) * 1.6, 0, 1); net[near] = np.maximum(net[near], np.clip((1.9 * fade + .3 - gap) * .8, 0, 1) * np.minimum(1, fade * 2) * .8)
    v = np.maximum(np.asarray(im, np.float32) / 255, net); v = v + .30 * gaussian_filter(v, 5, mode='wrap'); return 1 - np.clip(v.reshape(SIDE, 2, SIDE, 2).mean((1, 3)) * 1.25, 0, 1)


def main(work, site):
    os.makedirs(work, exist_ok=True); out = []
    for _, name, contrast, light, keep in LAYERS:
        grey, normal = scan(work, name); grey = grey - (1 - keep) * (gaussian_filter(grey, 60, mode='wrap') - grey.mean()); side = (normal[..., 0] - normal[..., 0].mean()) + (normal[..., 1] - normal[..., 1].mean())
        v = (grey - grey.mean()) / grey.std() * (1 - light) + side / side.std() * light; out.append(np.clip(.5 + v / v.std() * contrast, .02, .98))
    out.append(cracks()); f = site + '/ground.webp'; Image.fromarray(np.round(np.vstack(out) * 255).astype(np.uint8)).convert('RGB').save(f, quality=46, method=6); print(os.path.getsize(f) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
