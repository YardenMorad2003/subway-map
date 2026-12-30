#!/usr/bin/env python3
"""How good the asphalt of each street is, from the city's newest marks (NYC Street Assessment, 1 the worst to 10 new), as a picture: site/data/y/pavement.webp, read by site/js/streets.js on computers.

usage: python3 tools/opendata/pavement.py CITY site/data      (CITY: the folder with pavement-condition.geojson.gz; needs numpy, scipy, shapely, pillow; a minute)

Each pixel is 16 m wide and holds the mark of the nearest block, times 25; 0 where none lies within 120 m. The first row is the northernmost; the place of its corner and its size are in y/pavement.json."""
import gzip, json, sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SIDE = 16
city, site = sys.argv[1:3]; f = json.load(gzip.open(f'{city}/pavement-condition.geojson.gz'))['features']; L = []
for x in f:
    r = x['properties']['rating']
    for l in x['geometry']['coordinates'] if x['geometry']['type'] == 'MultiLineString' else [x['geometry']['coordinates']]:
        p = np.array(l, float)[:, :2]; L.append((r, np.c_[(p[:, 0] + 73.95) * 84478, (p[:, 1] - 40.73) * 111049]))
all_ = np.concatenate([p for _, p in L]); x0, y0 = np.floor(all_.min(0) / SIDE - 8) * SIDE; x1, y1 = np.ceil(all_.max(0) / SIDE + 8) * SIDE; w, h = int((x1 - x0) / SIDE), int((y1 - y0) / SIDE); im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
for r, p in sorted(L, key=lambda v: v[0] > 5): d.line([((x - x0) / SIDE, (y1 - y) / SIDE) for x, y in p], fill=max(1, round(r * 25)))
a = np.asarray(im); far, (j, i) = ndimage.distance_transform_edt(a == 0, return_indices=True); b = np.where(far * SIDE < 120, a[j, i], 0).astype(np.uint8)
Image.fromarray(b).save(f'{site}/y/pavement.webp', lossless=True, quality=100, method=6); json.dump([x0, y0, x1, y1], open(f'{site}/y/pavement.json', 'w'))
r = np.array([v for v, _ in L]); print(len(L), 'lines', w, 'x', h, 'marks', np.percentile(r, [1, 5, 10, 25, 50, 75, 90, 99]))
