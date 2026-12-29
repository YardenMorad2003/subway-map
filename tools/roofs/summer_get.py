"""Downloads the federal government's summer photo of 30 August 2019 (USDA NAIP, 60 cm, with near infrared; free of rights) as tiles of 1 km, two pixels to a metre.

usage: python3 tools/roofs/summer_get.py [all]     writes $PHOTO_WORK/naip/{x}_{y}.npz: rgb and ir as jpg; without "all" only the squares of photos.py; run again to go on after a stop
"""
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import urllib3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from photos import CORE

OUT = os.environ.get('PHOTO_WORK', '/tmp/w') + '/naip'; os.makedirs(OUT, exist_ok=True)
URL = 'https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage'
pool = urllib3.PoolManager(maxsize=12, timeout=150, retries=urllib3.Retry(5, backoff_factor=1, status_forcelist=[500, 502, 503, 504]))
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'


def one(q):
    x, y = q; name = f'{OUT}/{x}_{y}.npz'
    if os.path.exists(name): return 0
    lon = lambda v: v / 84478 - 73.95
    lat = lambda v: v / 111049 + 40.73
    for go in range(4):
        r = pool.request('GET', URL, fields=dict(bbox=f'{lon(x * 1000)},{lat(y * 1000)},{lon(x * 1000 + 1000)},{lat(y * 1000 + 1000)}', bboxSR='4326', imageSR='4326', size='2000,2000', format='tiff', compression='LZ77', pixelType='U8', interpolation='RSP_BilinearInterpolation', f='image'))
        im = cv2.imdecode(np.frombuffer(r.data, np.uint8), cv2.IMREAD_UNCHANGED) if r.status == 200 else None
        if im is not None and im.shape == (2000, 2000, 4): break
        time.sleep(3)
    else: print('no answer', x, y, r.status, r.data[:200], flush=True); return 0
    part = lambda a: np.frombuffer(cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, 94])[1], np.uint8)
    np.savez(name + '.part.npz', rgb=part(im[..., :3].copy()), ir=part(im[..., 3].copy())); os.rename(name + '.part.npz', name); return 1


if __name__ == '__main__':
    squares = list(CORE)
    if 'all' in sys.argv: import glob; squares += sorted({tuple(map(int, os.path.basename(f)[:-5].split('_'))) for f in glob.glob('site/data/d/*_*.json')} - set(CORE))
    todo = [(i * 2 + a, j * 2 + b) for i, j in squares for a in (0, 1) for b in (0, 1)]; t = time.time()
    with ThreadPoolExecutor(8) as own:
        for n, _ in enumerate(own.map(one, todo)):
            if n % 20 == 19: print(n + 1, len(todo), round(time.time() - t), 's', flush=True)
    print('done')
