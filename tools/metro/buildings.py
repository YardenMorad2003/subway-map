"""Packs every building outside the city's own building files into small squares the map can load as you move.

usage: python3 tools/metro/buildings.py SORTED_DIR <data/metro> site/data      (needs numpy and shapely)

SORTED_DIR comes from fetch_buildings.py. Writes site/data/m/{X}_{Y}.json, each 6 x 6 squares of 2 km, and
site/data/f/{X}_{Y}.json, each 12 x 12 squares, with only the large buildings, the city's included, to see from further away.
Both are {"i_j": [boxes, shapes]}, little-endian bytes in base64.
  boxes, 8 bytes each: x, y (uint16, 2000/65535 m from the square's corner), width, depth (0.4 m), angle (180/256 degrees), height (0.25 m)
  shapes: height (uint16, 0.1 m), number of corners (uint16), then x, y per corner (int16, 0.25 m from the square's middle)
It also corrects the city's own files (b/ and tall.json), where newer towers are missing or still have the height of what stood there before.
Heights are published for most buildings. For the rest: floors, or else what buildings of that size usually have in that county.
"""
import base64
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

CELL, BLOCK, FAR_BLOCK, SMALLEST = 2000, 6, 12, 45
TALL, WIDE = 16, 1500   # metres high or square metres of ground: large enough to see from far
SIZES = np.array([80, 120, 180, 300, 600, 1500, 5000])
CITY = {'Bronx', 'Kings', 'New York', 'Queens', 'Richmond'}
# Mapped at full height but still being built in December 2026: 2 World Trade Center, 740 Eighth Avenue, 343 Madison Avenue, 70 Hudson Yards.
UNFINISHED = [(40.71217, -74.01115), (40.75929, -73.98768), (40.75428, -73.97778), (40.75269, -74.00154)]


def outlines(rows):
    """Buildings the map already draws: [height, base, x0, y0, dx, dy, ...] in decimetres."""
    return [shapely.make_valid(shapely.Polygon(np.reshape(b[2:], (-1, 2)).cumsum(0) / 10)) for b in rows if len(b) >= 8]


def drawn_already(site):
    read = lambda f: json.load(open(f'{site}/{f}')); shapes = outlines(read('tall_nj.json') + read('tall_metro.json'))
    for f in glob.glob(f'{site}/b/*.json'):
        for rows in json.load(open(f)).values(): shapes += outlines(rows)
    for m in read('landmarks.json'): shapes.append(shapely.convex_hull(shapely.MultiPoint(np.reshape(m['v'], (-1, 3))[:, :2] / 10 + (m['x'] / 10, m['y'] / 10))))
    return shapes


def correct_city(files, src, site, counties):
    """City towers of 40 m and more that the city's files miss or show far too low. Returns their footprints, and the blocks that make them up."""
    read = lambda f: json.load(open(f'{site}/{f}')); marks = shapely.STRtree([shapely.convex_hull(shapely.MultiPoint(np.reshape(m['v'], (-1, 3))[:, :2] / 10 + (m['x'] / 10, m['y'] / 10))) for m in read('landmarks.json')])
    own = {f: json.load(open(f)) for f in sorted(glob.glob(f'{site}/b/*.json'))}; where = [(f, k, b) for f, cells in own.items() for k, rows in cells.items() for b in rows if len(b) >= 8]
    tree, now = shapely.STRtree(outlines([b for *_, b in where])), np.array([b[0] / 10 for *_, b in where])
    p = np.load(f'{src}/parts.npz', allow_pickle=True); pieces, tops = shapely.from_wkb(p['geom']), p['h']; piece = shapely.STRtree(pieces)
    halted = shapely.MultiPoint([((x + 73.95) * 84478, (y - 40.73) * 111049) for y, x in UNFINISHED]); sites, blocks, heights, gone = [], [], [], set()
    for f in files:
        d = {k: v for k, v in np.load(f, allow_pickle=True).items() if k in ('h', 'ct', 'ds', 'cls', 'geom')}
        for i in np.flatnonzero((d['h'] >= 40) & np.isin(d['ct'], [i for i, n in enumerate(counties) if n in CITY]) & np.char.startswith(d['ds'], 'OpenStreetMap') & ~np.isin(d['cls'], ['bridge_structure'])):
            g, h = shapely.from_wkb(d['geom'][i]), float(d['h'][i]); under = tree.query(g.centroid, predicate='within')
            if under.size and h <= now[under].max() * 1.15 + 5: continue
            if sum(marks.geometries[k].intersection(g).area for k in marks.query(g, predicate='intersects')) > g.area / 2: continue
            if g.intersects(halted.buffer(15)):
                if not under.size: sites.append(g)
                continue
            q = [k for k in piece.query(g.buffer(1), predicate='contains') if tops[k] > 2 and pieces[k].area > 10]; sites.append(g)
            if q and max(tops[k] for k in q) > .8 * h: blocks += [pieces[k] for k in q]; heights += [float(tops[k]) for k in q]
            else: blocks.append(g); heights.append(h)
            gone |= {k for k in tree.query(g, predicate='intersects') if tree.geometries[k].centroid.within(g)}
    for k in gone: f, cell, b = where[k]; own[f][cell].remove(b)
    for f in {where[k][0] for k in gone}: json.dump(own[f], open(f, 'w'), separators=(',', ':'))
    fixed = shapely.STRtree(sites); tall = [b for b, o in zip(read('tall.json'), outlines(read('tall.json'))) if not fixed.query(o.centroid, predicate='within').size]
    for g, h in zip(blocks, heights):
        if h < 60: continue
        for part in shapely.get_parts(shapely.simplify(g, .8)):
            c = np.round(shapely.get_coordinates(part.exterior)[:-1] * 10).astype(int); tall.append([round(h * 10), 0, *c[0].tolist(), *np.diff(c, axis=0).ravel().tolist()])
    json.dump(tall, open(f'{site}/tall.json', 'w'), separators=(',', ':')); print(len(sites), 'city towers added or raised,', len(gone), 'outdated outlines removed'); return sites, blocks, heights


def open_tracks(metro):
    """Strips along the railroads where they run in the open, so nothing stands on them."""
    lines = [t['line'] for t in json.load(open(f'{metro}/tracks.json'))['tracks'] if t.get('tunnel') in (None, 'no') and len(t['line']) > 1]
    return [shapely.LineString([((x + 73.95) * 84478, (y - 40.73) * 111049) for x, y in l]).buffer(3.5, cap_style='flat') for l in lines]


def usual_heights(files):
    """The middle published height for each county and size of building."""
    h, county, area = (np.concatenate([np.load(f, allow_pickle=True)[k] for f in files]) for k in ('h', 'ct', 'area'))
    ok = np.isfinite(h) & (h > 2) & (h < 60); size = np.digitize(area, SIZES); table = np.full((county.max() + 1, len(SIZES) + 1), 5.)
    for s in range(len(SIZES) + 1):
        table[:, s] = np.median(h[ok & (size == s)])
        for c in range(len(table)):
            some = ok & (size == s) & (county == c)
            if some.sum() > 30: table[c, s] = np.median(h[some])
    print('published heights:', round(np.isfinite(h).mean() * 100), '%'); return table


def setup(site, metro, table, counties, sites):
    global seen, tracks, usual, city
    seen, tracks, usual, city = shapely.STRtree(drawn_already(site) + sites), shapely.STRtree(open_tracks(metro)), table, np.array([n in CITY for n in counties])


def boxes(g, area):
    """Centre, sides, angle and how much of the box each building fills."""
    c = shapely.get_coordinates(shapely.oriented_envelope(g)).reshape(-1, 5, 2); a, b = c[:, 1] - c[:, 0], c[:, 2] - c[:, 1]
    w, d = np.hypot(*a.T), np.hypot(*b.T); return (c[:, 0] + c[:, 2]) / 2, w, d, np.arctan2(a[:, 1], a[:, 0]) % np.pi, area / np.maximum(w * d, 1)


def pack(f):
    d = np.load(f, allow_pickle=True); g, area, county = shapely.from_wkb(d['geom']), d['area'], d['ct']
    if not len(g): return {}, {}, 0, 0
    middle = shapely.centroid(g); drop = area < SMALLEST; drop[seen.query(middle, predicate='within')[0]] = True; drop[tracks.query(g, predicate='intersects')[0]] = True
    drop |= np.nan_to_num(d['mh']) > 3
    guess = np.where(d['fl'] > 0, d['fl'] * 3.1 + 1, usual[county, np.digitize(area, SIZES)]); h = d['h']; h = np.where(np.isfinite(h) & (h > 2), h, guess)
    # Outside the city, towers were checked one by one and are in tall_metro.json; other great heights are mistakes, often feet written as metres.
    wrong = ~city[county] & ((h > 35) | (h > 15) & (area < 250)); h = np.where(wrong, usual[county, np.digitize(area, SIZES)], h)
    keep = ~drop; g, area, h, county = g[keep], area[keep], h[keep], county[keep]
    if not len(g): return {}, {}, 0, 0
    return encode(g, area, h)


def pack_city(f):
    """The large buildings of one of the city's own files."""
    rows = [b for cell in json.load(open(f)).values() for b in cell if len(b) >= 8]; g = np.array(outlines(rows)); area, h = shapely.area(g), np.array([b[0] / 10 for b in rows])
    big = (h >= TALL) | (area >= WIDE); return encode(g[big], area[big], h[big]) if big.any() else ({}, {}, 0, 0)


def encode(g, area, h):
    """Bytes for each square: all these buildings, and the large ones alone."""
    at, w, dep, turn, fill = boxes(g, area); cell = np.floor(shapely.get_coordinates(shapely.centroid(g)) / CELL).astype(int); out, far = {}, {}
    shaped = ((fill < .8) & (area > 180) | (np.maximum(w, dep) > 100) | (h > 63)); shrink = np.sqrt(np.clip(fill, .5, 1)); w, dep = w * shrink, dep * shrink
    corner = cell * CELL; rec = np.zeros(len(g), [('x', '<u2'), ('y', '<u2'), ('w', 'u1'), ('d', 'u1'), ('a', 'u1'), ('h', 'u1')])
    p = np.clip((at - corner) / CELL * 65535, 0, 65535).round(); rec['x'], rec['y'] = p.T; rec['w'], rec['d'] = np.clip(np.round(w / .4), 1, 255), np.clip(np.round(dep / .4), 1, 255)
    rec['a'] = np.round(turn / np.pi * 256).astype(int) % 256; rec['h'] = np.clip(np.round(h / .25), 8, 255)
    simple = shapely.simplify(g, .8)
    for i in range(len(g)):
        k = int(cell[i, 0]), int(cell[i, 1]); into = [o.setdefault(k, (bytearray(), bytearray())) for o in ((out, far) if h[i] >= TALL or area[i] >= WIDE else (out,))]
        if not shaped[i]:
            for box, _ in into: box += rec[i].tobytes()
            continue
        s = simple[i]; s = max(s.geoms, key=lambda q: q.area) if s.geom_type == 'MultiPolygon' else s
        c = shapely.get_coordinates(s.exterior)[:-1]
        coded = np.array([round(h[i] * 10), len(c)], '<u2').tobytes() + np.clip(np.round((c - corner[i] - CELL / 2) * 4), -32768, 32767).astype('<i2').tobytes()
        for _, shape in into: shape += coded
    return out, far, len(g), int(shaped.sum())


if __name__ == '__main__':
    src, metro, site = sys.argv[1:4]; files = sorted(glob.glob(f'{src}/[0-9]*.npz')); counties = [r[1] for r in json.load(open(f'{metro}/counties.json'))['rows']]
    cells, large, total, shapes = {}, {}, 0, 0
    def add(to, part):
        for k, (b, p) in part.items(): a = to.setdefault(k, (bytearray(), bytearray())); a[0].extend(b); a[1].extend(p)
    sites, blocks, heights = correct_city(files, src, site, counties)
    with ProcessPoolExecutor(4, initializer=setup, initargs=(site, metro, usual_heights(files), counties, sites)) as pool:
        town = pool.map(pack_city, glob.glob(f'{site}/b/*.json'))
        for part, far, n, s in pool.map(pack, files): total += n; shapes += s; add(cells, part); add(large, far)
        for _, far, _, _ in town: add(large, far)
        towers = np.array(blocks); part, far, *_ = encode(towers, shapely.area(towers), np.array(heights)); add(cells, part); add(large, far)
    index = json.load(open(f'{site}/index.json'))
    for folder, squares, side in (('m', cells, BLOCK), ('f', large, FAR_BLOCK)):
        blocks = {}
        for (x, y), v in sorted(squares.items()): blocks.setdefault(f'{x // side}_{y // side}', {})[f'{x}_{y}'] = [base64.b64encode(part).decode() for part in v]
        os.makedirs(f'{site}/{folder}', exist_ok=True)
        for f in glob.glob(f'{site}/{folder}/*.json'): os.remove(f)
        for name, v in blocks.items(): json.dump(v, open(f'{site}/{folder}/{name}.json', 'w'), separators=(',', ':'))
        index[folder] = sorted(blocks); sizes = sorted(os.path.getsize(f'{site}/{folder}/{n}.json') for n in blocks)
        print(folder, len(blocks), 'files,', round(sum(sizes) / 1e6, 1), 'MB, largest', round(sizes[-1] / 1e6, 1))
    json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':')); print(total, 'buildings,', shapes, 'with their own shape')
