"""Makes the close-up surfaces of the ground: site/data/ground.webp, from scans that ambientCG gives away (CC0).

usage: python3 tools/streets/surfaces.py WORK_DIR site/data      (needs numpy, pillow and scipy; downloads about 40 MB into WORK_DIR)

The picture is grey: four squares of 1024 pixels below each other, one per material. Every square has the same middle brightness, so that the shader in streets.js decides the colour,
and large stains are taken out, so that the repeat doesn't show. Light from the side is painted in, from each scan's relief.
"""
import io
import os
import sys
import urllib.request
import zipfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SIDE = 1024
#         material         scan          contrast  light from the side  stains kept
LAYERS = [('asphalt', 'Asphalt031', .15, .5, .2), ('worn asphalt', 'Asphalt026C', .16, .3, 1.), ('concrete', 'Concrete023', .13, .5, .5), ('grass', 'Grass004', .17, .5, .3)]


def scan(work, name):
    f = f'{work}/{name}_1K-JPG.zip'
    if not os.path.exists(f):
        r = urllib.request.Request(f'https://ambientcg.com/get?file={name}_1K-JPG.zip', headers={'User-Agent': 'ground-surfaces/1.0'})
        with urllib.request.urlopen(r) as src, open(f, 'wb') as out: out.write(src.read())
    z = zipfile.ZipFile(f); read = lambda kind: np.asarray(Image.open(io.BytesIO(z.read(f'{name}_1K-JPG_{kind}.jpg'))).convert('RGB'), float) / 255; return read('Color') @ [.3, .59, .11], read('NormalGL')


def main(work, site):
    os.makedirs(work, exist_ok=True); out = []
    for _, name, contrast, light, keep in LAYERS:
        grey, normal = scan(work, name); grey = grey - (1 - keep) * (gaussian_filter(grey, 60, mode='wrap') - grey.mean()); side = (normal[..., 0] - normal[..., 0].mean()) + (normal[..., 1] - normal[..., 1].mean())
        v = (grey - grey.mean()) / grey.std() * (1 - light) + side / side.std() * light; out.append(np.clip(.5 + v / v.std() * contrast, .02, .98))
    f = site + '/ground.webp'; Image.fromarray(np.round(np.vstack(out) * 255).astype(np.uint8)).convert('RGB').save(f, quality=46, method=6); print(os.path.getsize(f) // 1000, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
