"""Takes the trees off the water, across the whole map.

usage: python3 tools/trees/ashore.py site HYDRO.geojson      (needs numpy and shapely; run it after tools/photo, tools/tight.py and tools/lawns)
HYDRO.geojson: the city's own outlines of water, 16 MB: https://data.cityofnewyork.us/resource/pjs3-c3z5.geojson?$limit=20000&$select=name,feat_code,the_geom

1. Small islands with trees that the map's land lacks (Ruffle Bar in Jamaica Bay, those in the lakes of Prospect Park and Central Park) are added to the land, at the end of base.json's list, because piers.json counts through it.
2. A tree up to NEAR metres past the edge of the land moves just inside it: the canopy it comes from hangs over the water, the trunk does not. Those further out go. Trees on the piers of piers.json and on Little Island stay.
3. The version for phones in site/phone knows no piers.json, so the same piers are written as plain land to site/phone/data/piers.json, and its trees are treated the same.
Running it again changes nothing.
"""
import base64, glob, json, os, sys
import numpy as np, shapely
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from tight import felled, loose, trees, unpack

SITE, HYDRO = sys.argv[1:3]; CELL, STEP, NEAR, IN = 2000, 2000 / 4096, 5, 1.2   # metres
own = lambda f: f'{SITE}/data/{f}'


def outlines(list_):
    """The map's shapes, stored as steps of 10 cm."""
    for p in list_:
        rings = [np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10 for r in p]; rings = [r for r in rings if len(r) > 2]
        if rings: yield shapely.make_valid(shapely.Polygon(rings[0], rings[1:]))


def stored(g): return [[int(v) for v in np.diff(np.round(np.array(r.coords)[:-1] * 10), axis=0, prepend=np.zeros((1, 2))).ravel()] for r in (g.exterior, *g.interiors)]


def piers():
    """The first text of piers.json; tools/lawns/pack.py says how it is written."""
    b = unpack(json.load(open(own('piers.json')))[0]); at = x = y = 0

    def n():
        nonlocal at; v, k = 0, 1
        while True:
            c = b[at]; at += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    for _ in range(n()):
        rings = []
        for _ in range(n()):
            r = []
            for _ in range(n()): x += n(); y += n(); r.append((x / 4, y / 4))
            rings.append(r)
        yield shapely.Polygon(rings[0], rings[1:])


def hills():
    """Little Island, which stands on pots over the water: tools/lawns/island.py."""
    if os.path.exists(own('island.json')): d = json.load(open(own('island.json'))); yield shapely.Polygon(np.array(d['edge']).reshape(-1, 2) / 10 + d['at']).buffer(.3)


def pieces(shapes, cells):
    """Cut into small pieces, only where there are trees: that makes looking things up quick."""
    out = []

    def split(p, x0, y0, x1, y1):
        if p.is_empty or not ((cells[:, 0] < x1 + 50) & (cells[:, 0] + CELL + 50 > x0) & (cells[:, 1] < y1 + 50) & (cells[:, 1] + CELL + 50 > y0)).any(): return
        if shapely.get_num_coordinates(p) < 150 or max(x1 - x0, y1 - y0) < 300: out.append(p); return
        m = (x0 + x1) / 2 if x1 - x0 > y1 - y0 else (y0 + y1) / 2
        for q in [(x0, y0, m, y1), (m, y0, x1, y1)] if x1 - x0 > y1 - y0 else [(x0, y0, x1, m), (x0, m, x1, y1)]: split(shapely.clip_by_rect(p, *q), *q)
    for p in shapes: split(p, *p.bounds)
    return shapely.STRtree(out)


def islands(ground, points):
    """Land inside the city's outlines of water, or left between them, that has trees and is not on the map."""
    wet, holes, find = [], [], shapely.STRtree(points); at = lambda r: [((x + 73.95) * 84478, (y - 40.73) * 111049) for x, y in r]
    for f in json.load(open(HYDRO))['features']:
        for p in (f['geometry'] or {'coordinates': []})['coordinates']: wet.append(shapely.make_valid(shapely.Polygon(at(p[0]), [at(h) for h in p[1:]]))); holes += [shapely.make_valid(shapely.Polygon(at(h))) for h in p[1:]]
    dry = lambda g: 1 - sum(shapely.area(shapely.intersection(ground.geometries[i], g)) for i in ground.query(g, 'intersects')) / g.area
    found = list(shapely.get_parts(shapely.union_all([h for h in holes if 40 < h.area < 3e6 and dry(h) > .7])))   # some are in the list more than once
    # Rulers Bar's neighbour in Broad Channel lies between two outlines instead of inside one.
    water = shapely.STRtree(wet); out = points[water.query_nearest(points, return_distance=True, all_matches=False)[1] > 0]; out = out[ground.query_nearest(out, return_distance=True, all_matches=False)[1] > 200]
    if len(out):
        g = shapely.union_all(shapely.buffer(out, 150))
        g = shapely.difference(g, shapely.union_all([wet[i] for i in water.query(g)])); g = shapely.difference(g, shapely.union_all([*ground.geometries[ground.query(g)], *found])); found += [p for p in shapely.get_parts(g) if p.area > 40]
    for g in found:
        if len(find.query(g, 'contains')):
            g = g.simplify(.5); yield from (p for p in shapely.get_parts(g) if p.geom_type == 'Polygon' and p.area > 40)


def scattered(x, y, kind):
    """As tools/photo writes them, four bytes to a tree: the form that the version for phones reads."""
    return base64.b64encode(np.stack([x & 255, x >> 8 | (y & 15) << 4, y >> 4, kind], 1).astype(np.uint8).tobytes()).decode()


def ashore(folder, ground):
    read, write = (felled, trees) if 't' in json.load(open(f'{folder}/index.json')).get('tight', []) else (loose, scattered)
    moved = gone = total = 0
    for f in sorted(glob.glob(f'{folder}/t/*.json')):
        square = json.load(open(f)); new = {}
        for k, text in square.items():
            i, j = (int(v) * CELL for v in k.split('_')); x, y, kind = read(text); total += len(x); p = shapely.points(i + x * STEP, j + y * STEP); wet = np.ones(len(x), bool); wet[ground.query(p, 'intersects')[0]] = False; wet = np.flatnonzero(wet)
            if not len(wet): continue
            p = p[wet]; (_, which), far = ground.query_nearest(p, return_distance=True, all_matches=False); edge = shapely.get_point(shapely.shortest_line(p, ground.geometries[which]), 1); X, Y = shapely.get_x(p), shapely.get_y(p); k1 = (far + IN) / np.maximum(far, .01)
            u = np.clip(np.round((X + (shapely.get_x(edge) - X) * k1 - i) / STEP), 0, 4095).astype(int); v = np.clip(np.round((Y + (shapely.get_y(edge) - Y) * k1 - j) / STEP), 0, 4095).astype(int)
            dry = np.zeros(len(wet), bool); dry[ground.query(shapely.points(i + u * STEP, j + v * STEP), 'intersects')[0]] = True; dry &= far <= NEAR; x[wet[dry]] = u[dry]; y[wet[dry]] = v[dry]; keep = np.ones(len(x), bool); keep[wet[~dry]] = False; moved += dry.sum(); gone += (~dry).sum(); new[k] = write(x[keep], y[keep], kind[keep])
        if new: square.update(new); json.dump(square, open(f, 'w'), separators=(',', ':'))
    print(folder, total, 'trees:', moved, 'moved ashore,', gone, 'taken away')


if __name__ == '__main__':
    base = json.load(open(own('base.json'))); land = [*outlines(base['land']), *outlines(base['parks']), *outlines(json.load(open(own('wide.json')))['land']), *piers(), *hills()]; places = [], []
    for f in glob.glob(own('t/*.json')):
        for k, text in json.load(open(f)).items(): i, j = (int(v) * CELL for v in k.split('_')); x, y, _ = felled(text); places[0].append((i, j)); places[1].append(shapely.points(i + x * STEP, j + y * STEP))
    cells, points = np.array(places[0]), np.concatenate(places[1]); ground = pieces(land, cells); wet = np.ones(len(points), bool); wet[ground.query(points, 'intersects')[0]] = False
    new = list(islands(ground, points[wet])); print(len(new), 'islands,', round(sum(g.area for g in new) / 1e4), 'hectares:', [tuple(round(v) for v in g.centroid.coords[0]) for g in new])
    if new: base['land'] += [stored(shapely.set_precision(g, .1)) for g in new]; json.dump(base, open(own('base.json'), 'w'), separators=(',', ':')); ground = pieces(land + new, cells)
    ashore(own('')[:-1], ground)
    if os.path.isdir(f'{SITE}/phone/data'): json.dump({'land': [stored(g.simplify(.4)) for g in piers()], 'parks': []}, open(f'{SITE}/phone/data/piers.json', 'w'), separators=(',', ':')); ashore(f'{SITE}/phone/data', ground)
