#!/usr/bin/env python3
"""Squares paved with stone inside the parks, such as those in front of the Metropolitan Museum and of Brooklyn Borough Hall, as ground of the kind PAVED (16) in site/data/l/. The city's map of the parks has only their outlines, lawns and courts, and what is grey and lies in a park was drawn as lawn.

usage: python3 tools/lawns/paved.py WORK site/data      after pack.py and lots.py; what it added before goes first. Needs opencv; about a minute the first time, for its photos in WORK.
       python3 tools/lawns/paved.py WORK site/data --tidy      only takes out pavement that doesn't lie in one of those parks

Parks in Manhattan, and the squares in ALSO. Outlines of the parks: NYC Open Data y6ja-fw4f. Measured in the city's photo of 2016, which shows Manhattan in summer: paved is what is bright, without green or brown, at least 5 m wide and 150 m2 large, and not in any outline that l/ has already. What trees cover stays as it was.
"""
import json
import math
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import shapely
from shapely.geometry import shape

from boards import Text, coarse
from pack import CELL, Trail, number, squeeze
from read import metres

PAVED, PARKLAND, Z = 16, 18, 18
URL = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2016/MapServer/tile/%d/%d/%d'
ALSO = [(-3410, -4100, 60)]   # outside Manhattan the photo is from early spring, and bare woods look like pavement: there only squares looked at one by one, so far that of Borough Hall in Brooklyn
WILD = {'Nature Area', 'Cemetery', 'Undeveloped', 'Lot', 'Parkway', 'Strip', 'Managed Sites', 'Retired N/A', 'Golf Course'}


def pixel(x, y): lon, lat = np.asarray(x) / 84478 - 73.95, np.radians(np.asarray(y) / 111049 + 40.73); n = 2 ** Z * 256; return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * n


def tile(work, i, j):
    f = f'{work}/photo/{Z}_{i}_{j}.jpg'
    for _ in range(3):
        if os.path.exists(f): break
        try: b = urllib.request.urlopen(URL % (Z, j, i), timeout=30).read(); open(f + '.part', 'wb').write(b); os.replace(f + '.part', f)
        except Exception: pass
    im = cv2.imread(f) if os.path.exists(f) else None; return im if im is not None and im.shape == (256, 256, 3) else np.zeros((256, 256, 3), np.uint8)


def read(text):
    """A square of l/ taken apart: grounds, and all the rest as it was."""
    t = Text(text); shapes = [(k, [t.line(t.n(), coarse(k)) for _ in range(t.n())]) for k in (t.n() for _ in range(t.n()))]; lines = [(k, t.n(), t.line(t.n())) for k in (t.n() for _ in range(t.n()))]
    n = t.n(); columns = [[t.n() for _ in range(n)] for _ in range(3)]; spots = t.line(n); marks = [(k, t.line(1), t.n(), t.n(), t.n()) for k in (t.n() for _ in range(t.n()))]; assert t.i == len(t.b)
    return shapes, lines, columns, spots, marks


def write(shapes, lines, columns, spots, marks):
    out = bytearray(); w = Trail(out, 0, 0); number(out, len(shapes))
    for k, rings in shapes:
        number(out, k); number(out, len(rings))
        for r in rings: number(out, len(r)); coarse(k) > 1 and w.rough(); w.go(r, coarse(k))
    number(out, len(lines))
    for k, wide, c in lines: number(out, k); number(out, wide); number(out, len(c)); w.go(c)
    number(out, len(columns[0]))
    for c in columns: [number(out, v) for v in c]
    w.go(spots); number(out, len(marks))
    for k, p, *rest in marks: number(out, k); w.go(p); [number(out, v) for v in rest]
    return squeeze(out)


def stone(im):
    """Which pixels are pavement: bright, and neither green nor brown."""
    b, g, r = (cv2.GaussianBlur(im, (0, 0), 1.1)[..., k].astype(int) for k in range(3)); l = (r * 3 + g * 6 + b) / 10; return (l > 92) & (l < 236) & (g - np.maximum(r, b) < 3) & (r - b < 16) & (r - b > -16) & (g - b < 10)


def find(work, park, taken, corner):
    """The paved squares of one piece of parkland, as rings in metres from the corner of its square of the map."""
    x0, y0, x1, y1 = park.bounds; (u0, v0), (u1, v1) = (tuple(map(float, pixel(x0, y1))), tuple(map(float, pixel(x1, y0)))); a, b, c, d = (int(math.floor(v / 256)) for v in (u0, v0, u1, v1)); W, H = (c - a + 1) * 256, (d - b + 1) * 256
    if W * H > 9e7: return []
    big = np.zeros((H, W, 3), np.uint8); mask = np.zeros((H, W), np.uint8)
    def put(g, v):
        for p in shapely.get_parts(g):
            if p.geom_type != 'Polygon': continue
            rings = []
            for r in (p.exterior, *p.interiors): q = np.asarray(r.coords); u, w = pixel(q[:, 0], q[:, 1]); rings.append(np.round(np.c_[u - a * 256, w - b * 256]).astype(np.int32))
            cv2.fillPoly(mask, rings, v)
    put(park, 1); need = mask.reshape(d - b + 1, 256, c - a + 1, 256).max((1, 3))
    for t in taken: put(t, 0)
    for j, i in zip(*np.nonzero(need)): big[j * 256:j * 256 + 256, i * 256:i * 256 + 256] = tile(work, a + i, b + j)
    m = (stone(big) & (mask > 0)).astype(np.uint8); disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, disc(3)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, disc(5)); m &= cv2.dilate(mask, disc(1))   # 2 m of people and shadows filled, 5 m wide at least
    step = 1 / (2 ** Z * 256 / 360 / 84478); contours, order = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    if order is None: return out
    def ring(k): q = contours[k][:, 0].astype(float) + .5; lon = (q[:, 0] + a * 256) / (2 ** Z * 256) * 360 - 180; lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (q[:, 1] + b * 256) / (2 ** Z * 256))))); return np.c_[(lon + 73.95) * 84478, (lat - 40.73) * 111049]
    for k, (_, _, inner, outer) in enumerate(order[0]):
        if outer >= 0 or len(contours[k]) < 12 or cv2.contourArea(contours[k]) * step * step < 150: continue
        holes = []; h = inner
        while h >= 0:
            if cv2.contourArea(contours[h]) * step * step > 14 and len(contours[h]) > 5: holes.append(ring(h))
            h = order[0][h][0]
        g = shapely.make_valid(shapely.Polygon(ring(k), holes)).buffer(.5).simplify(.55)
        for p in shapely.get_parts(g):
            if p.geom_type == 'Polygon' and p.area > 150 and p.area > 1.6 * p.length: out.append([np.asarray(r.coords)[:-1] - corner for r in (p.exterior, *p.interiors)])
    return out


def tidy(site, parks):
    """Takes out what an earlier version of this tool found in the bare spring photo of the other boroughs: marshes, meadows and the floor of woods."""
    all_ = shapely.union_all(parks).buffer(3); shapely.prepare(all_); n = area = 0
    for f in sorted(os.listdir(f'{site}/l')):
        v = json.load(open(f'{site}/l/{f}')); new = False
        for k in v:
            corner = np.array(k.split('_'), int) * CELL; shapes, *rest = read(v[k]); keep = [s for s in shapes if s[0] != PAVED or len(s[1][0]) > 2 and all_.intersects(shapely.Point(shapely.make_valid(shapely.Polygon(s[1][0] + corner)).representative_point()))]
            if len(keep) == len(shapes): continue
            n += len(shapes) - len(keep); area += sum(shapely.Polygon(r[0], [q for q in r[1:] if len(q) > 2]).area for kind, r in shapes if kind == PAVED and len(r[0]) > 2) - sum(shapely.Polygon(r[0], [q for q in r[1:] if len(q) > 2]).area for kind, r in keep if kind == PAVED); v[k] = write(keep, *rest); new = True
        if new: open(f'{site}/l/{f}', 'w').write(json.dumps(v, separators=(',', ':')))
    print(n, 'pieces of pavement outside the chosen parks gone,', round(area / 1e4, 1), 'hectares')


if __name__ == '__main__':
    work, site = sys.argv[1:3]; os.makedirs(f'{work}/photo', exist_ok=True); os.makedirs(f'{work}/raw', exist_ok=True); raw = f'{work}/raw/parks.geojson'
    if not os.path.exists(raw): urllib.request.urlretrieve('https://data.cityofnewyork.us/resource/y6ja-fw4f.geojson?$limit=20000', raw)
    parks = [(shapely.make_valid(shapely.transform(shape(f['geometry']), metres)), f['properties']) for f in json.load(open(raw))['features'] if f['geometry']]; parks = [g for g, p in parks if p.get('landuse') not in WILD and ((p.get('parknum') or '?')[0] == 'M' or any(g.intersects(shapely.Point(x, y).buffer(r)) for x, y, r in ALSO))]; tree = shapely.STRtree(parks); n = area = 0
    if '--tidy' in sys.argv: tidy(site, parks); sys.exit()
    for f in sorted(os.listdir(f'{site}/l')):
        v = json.load(open(f'{site}/l/{f}')); new = False
        for k in v:
            i, j = map(int, k.split('_')); corner = np.array([i, j]) * CELL; square = shapely.box(*corner, *(corner + CELL)); at = tree.query(square, 'intersects')
            if not len(at): continue
            shapes, *rest = read(v[k]); had = len(shapes); shapes = [s for s in shapes if s[0] != PAVED]; taken = [shapely.make_valid(shapely.Polygon(r[0] + corner, [q + corner for q in r[1:] if len(q) > 2])) for kind, r in shapes if kind != PARKLAND and len(r[0]) > 2]; own = shapely.STRtree(taken)
            jobs = [p for q in at for p in shapely.get_parts(parks[q].intersection(square)) if p.geom_type == 'Polygon' and p.area > 200]
            with ThreadPoolExecutor(6) as pool: found = [r for l in pool.map(lambda p: find(work, p, [taken[t] for t in own.query(p, 'intersects')], corner), jobs) for r in l]
            if not found and had == len(shapes): continue
            shapes += [(PAVED, r) for r in found]; v[k] = write(shapes, *rest); new = True; n += len(found); area += sum(shapely.Polygon(r[0], r[1:]).area for r in found)
        if new: open(f'{site}/l/{f}', 'w').write(json.dumps(v, separators=(',', ':')))
        print(f, n, 'squares,', round(area / 1e4, 1), 'hectares', flush=True)
