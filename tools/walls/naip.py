"""The federal farm photos (USDA NAIP), which lean: walls show in them, unlike in the city's own.

usage: python3 tools/walls/naip.py PART PARTS      downloads part PART of PARTS; needs rasterio, opencv-python-headless and numpy

Public domain, read without a key from Microsoft's Planetary Computer. Writes $PHOTO_WORK/walls/n/{key}/{i}_{j}.jpg for every square kilometre with buildings: 0.5 m to a pixel, north up,
in the map's metres. A key is a state and a year: ny2019.
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

RAW = os.environ.get('PHOTO_WORK', '/tmp/w'); W = RAW + '/walls'; KEYS = ('ny2015', 'ny2019', 'ny2021', 'ny2022', 'ny2024', 'nj2022', 'nj2023', 'nj2025'); KX, KY = 84478, 111049; HOST = 'https://planetarycomputer.microsoft.com/api/'
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MULTIPLEX='YES', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MAX_RETRY='5', GDAL_HTTP_RETRY_DELAY='1')


def sheets():
    """Every photo sheet over the city: {key: [(west, south, east, north, address)]}."""
    ask = dict(collections=['naip'], bbox=[-74.27, 40.48, -73.68, 40.93], limit=1000, query={'naip:year': {'in': sorted({k[2:] for k in KEYS})}}); out = {k: [] for k in KEYS}
    found = json.load(urllib.request.urlopen(urllib.request.Request(HOST + 'stac/v1/search', json.dumps(ask).encode(), {'Content-Type': 'application/json'}), timeout=60))['features']
    for f in found:
        k = f['id'][:2] + str(f['properties']['naip:year'])
        if k in out: out[k].append((*f['bbox'], f['assets']['image']['href']))
    return out


PASS = [None, 0]
def token():
    if time.time() > PASS[1]: PASS[:] = [json.load(urllib.request.urlopen(HOST + 'sas/v1/token/naip', timeout=60))['token'], time.time() + 1500]
    return PASS[0]


def read(sheet, i, j):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    place = rasterio.Affine(.5 / KX, 0, i * 1000 / KX - 73.95, 0, -.5 / KY, (j + 1) * 1000 / KY + 40.73)
    with rasterio.open('/vsicurl/' + sheet[4] + '?' + token()) as r, WarpedVRT(r, crs='EPSG:4326', transform=place, width=2000, height=2000, resampling=Resampling.cubic, nodata=None, src_nodata=None) as v: return np.moveaxis(v.read([3, 2, 1]), 0, -1)


def grab(job):
    key, i, j = job; f = f'{W}/n/{key}/{i}_{j}.jpg'
    if os.path.exists(f): return
    x, y = (i + .5) * 1000 / KX - 73.95, (j + .5) * 1000 / KY + 40.73; half = .5 * 1000 / KX, .5 * 1000 / KY; S = [s for s in SHEETS[key] if s[0] < x + half[0] and s[2] > x - half[0] and s[1] < y + half[1] and s[3] > y - half[1]]
    S.sort(key=lambda s: -min((x - s[0]) * KX, (s[2] - x) * KX, (y - s[1]) * KY, (s[3] - y) * KY)); im = np.zeros((2000, 2000, 3), np.uint8)
    for s in S:
        gap = (im == 0).all(-1)
        if gap.mean() < .002: break
        for t in range(4):
            try: im[gap] = read(s, i, j)[gap]; break
            except Exception as e: error = e; time.sleep(2 * t + 1)
        else: raise error
    if (im == 0).all(-1).mean() > .9: return
    os.makedirs(os.path.dirname(f), exist_ok=True); ok, data = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 93, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); open(f + '.part', 'wb').write(data.tobytes()); os.replace(f + '.part', f)


def squares():
    """The square kilometres with buildings in them."""
    return np.unique(np.floor(np.load(f'{RAW}/shapes/tidy_xy.npy', mmap_mode='r')[::3] / 10000).astype(int), axis=0)


if __name__ == '__main__':
    part, parts = map(int, sys.argv[1:3]); cv2.setNumThreads(1); SHEETS = sheets(); jobs = [(k, int(i), int(j)) for k in KEYS for i, j in squares()][part::parts]
    with ThreadPoolExecutor(8) as pool:
        for n, _ in enumerate(pool.map(grab, jobs)):
            if n % 200 == 0: print(n, 'of', len(jobs), flush=True)
