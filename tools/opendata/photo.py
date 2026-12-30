#!/usr/bin/env python3
"""Looks at the city's own photos from the air (NYC Office of Technology and Innovation, tiles.arcgis.com) under what check.py let through.

usage: python3 tools/opendata/photo.py WORK      (needs numpy, shapely, opencv; about five minutes and 250 MB; the tiles are kept in WORK/tiles until you delete them)

Is there still a pool? Writes WORK/pools.npy, for each of 2022 and 2024 how much the inside differs from the 2 m around it (0 to 441) and the mean colour inside. A pool that was filled in looks like the lawn or the yard about it in both years."""
import math, os, pickle, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2, numpy as np, shapely

URL = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_{}/MapServer/tile/{}/{}/{}'


def pixel(c, z):
    lon, lat = c[:, 0] / 84478 - 73.95, c[:, 1] / 111049 + 40.73; n = 2 ** z * 256
    return np.c_[(lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n]


class Photo:
    """The photo of a year at a zoom of the web map, by rectangles of its pixels."""
    def __init__(self, work, year, z): self.dir = f'{work}/tiles/{year}_{z}'; self.y, self.z = year, z; os.makedirs(self.dir, exist_ok=True)
    def get(self, t):
        f = f'{self.dir}/{t[0]}_{t[1]}.jpg'
        if os.path.exists(f): return
        for _ in range(4):
            try: b = urllib.request.urlopen(URL.format(self.y, self.z, t[1], t[0]), timeout=30).read(); open(f + '.part', 'wb').write(b); os.replace(f + '.part', f); return
            except Exception as e: self.last = e
    def fetch(self, boxes):
        need = {(a, b) for x0, y0, x1, y1 in boxes for a in range(int(x0) // 256, int(x1) // 256 + 1) for b in range(int(y0) // 256, int(y1) // 256 + 1)}; print(self.y, len(need), 'tiles', flush=True)
        with ThreadPoolExecutor(24) as p: list(p.map(self.get, sorted(need)))
    def cut(self, x0, y0, x1, y1):
        a, b, c, d = x0 // 256, y0 // 256, x1 // 256, y1 // 256; im = np.zeros(((d - b + 1) * 256, (c - a + 1) * 256, 3), np.uint8)
        for i in range(a, c + 1):
            for j in range(b, d + 1):
                f = f'{self.dir}/{i}_{j}.jpg'; t = cv2.imread(f) if os.path.exists(f) else None
                if t is not None: im[(j - b) * 256:(j - b + 1) * 256, (i - a) * 256:(i - a + 1) * 256] = t[..., ::-1]
        return im[y0 - b * 256:y1 - b * 256 + 1, x0 - a * 256:x1 - a * 256 + 1]


def mask(g, x0, y0, shape, z):
    m = np.zeros(shape, np.uint8)
    for p in shapely.get_parts(g):
        for k, r in enumerate(shapely.get_rings(p)): cv2.fillPoly(m, [np.round(pixel(shapely.get_coordinates(r), z) - (x0, y0)).astype(np.int32)], 0 if k else 1)
    return m > 0


def main(work):
    l = [g for g, _ in pickle.load(open(f'{work}/checked.pkl', 'rb'))['swimming-pools']]
    z = 19; wide = [shapely.buffer(g, 2.2) for g in l]; box = [(*np.floor(p.min(0)).astype(int), *np.ceil(p.max(0)).astype(int)) for p in (pixel(shapely.get_coordinates(g), z) for g in wide)]; out = np.zeros((len(l), 2, 4), np.float32)
    for k, year in enumerate((2022, 2024)):
        P = Photo(work, year, z); P.fetch(box)
        for n, (g, w, b) in enumerate(zip(l, wide, box)):
            im = P.cut(*b).astype(np.float32); inside = mask(shapely.buffer(g, -.4), b[0], b[1], im.shape[:2], z); ring = mask(w, b[0], b[1], im.shape[:2], z) & ~mask(shapely.buffer(g, .5), b[0], b[1], im.shape[:2], z)
            if inside.sum() > 6 and ring.sum() > 6: a = np.median(im[inside], 0); out[n, k] = [np.linalg.norm(a - np.median(im[ring], 0)), *a]
        print(year, 'done', flush=True)
    np.save(f'{work}/pools.npy', out)


if __name__ == '__main__': main(*sys.argv[1:2])
