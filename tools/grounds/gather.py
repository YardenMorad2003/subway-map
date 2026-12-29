#!/usr/bin/env python3
"""Collects outlines.json for stadiums.py and parks.py.

usage: python3 tools/grounds/gather.py WORK site      (needs numpy and shapely; `site` to keep masts off buildings)
WORK/*.osm are pieces of OpenStreetMap from https://api.openstreetmap.org/api/0.6/map?bbox=west,south,east,north, no larger than 0.0004 square degrees or so: Central Park in three, Prospect Park in two, and one each for the
Battery, Bryant Park, Washington Square, Governors Island, Randall's Island, Flushing Meadows and Willets Point, Van Cortlandt Park, Pelham Bay, Coney Island, Yankee Stadium, Barclays Center, the Meadowlands, Harrison's arena and the tennis club in Forest Hills.
WORK/sport.json is the city's list of fields and courts: https://data.cityofnewyork.us/resource/qnem-b8re.json?field_lighted=true&$limit=2000
"""
import glob, json, os, sys
import numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm import everything

HERE = os.path.dirname(os.path.abspath(__file__))
ONE = {'metlife': 'w24221553', 'grandstand': 'r16271597', 'court 17': 'r3687244', 'barclays': 'r8610205', 'red bull arena': 'r3481739', 'belvedere': 'w278363023', 'belvedere pavilion': 'w1317000449', 'belvedere hut': 'w1317000450', 'delacorte': 'w278363024', 'bandshell': 'w265347581',
       'carousel': 'w585788256', 'wollman': 'w136507647', 'davis center': 'w1380881625', 'gottesman pool': 'w1380881626', 'bow bridge': 'w580516390', 'gapstow': 'w546663191', 'oak bridge': 'w580520662', 'meer walk': 'w1384126014', 'lullwater': 'w1420960683', 'terrace bridge': 'w1420960680',
       'boathouse': 'w241846597', 'prospect bandshell': 'w241846605', 'prospect carousel': 'w241846598', 'concert pavilion': 'w241846601', 'peristyle': 'w241846610', 'lakeside round rink': 'w408659589', 'icahn stand': 'w284865687', 'lakeside roof': 'w704974539', 'aviary': 'w284860837', 'amphitheater': 'w518329921', 'forest hills': 'w250538373', 'bubble 1': 'w250538368', 'bubble 2': 'w1536871919', 'bubble 3': 'w200955546', 'sportime': 'w284865839', 'sea lions': 'w108111423', 'baker west': 'r3677903', 'baker east': 'w118529224'}
STANDS = 'w255340212 w277447823 w277447826 w663795042 w663795043 w663795044 w663795045 w663795051 w663795053 w663795055 w663795069 w663795078'.split()
JETS = {'w575210133': (3, 24), 'w552699591': (3, 24), 'w552699597': (3, 24), 'w1384430553': (2, 12), 'w25339473': (3, 20), 'w25339475': (3, 24), 'w25339483': (3, 24), 'w255346554': (5, 16), 'w255349223': (3, 12), 'w255349224': (3, 12), 'w1106386258': (2, 6), 'w959940641': (1.5, 6), 'w377509712': (2, 10), 'w510028682': (1.5, 8), 'w510028683': (1.5, 8), 'w510028684': (1.5, 8)}   # fountains not in squares.json: how high and how many jets, made up
short = lambda g, x=0., y=0.: np.round(shapely.get_coordinates(g)[:-1] - (x, y), 1).tolist()
largest = lambda g: max(shapely.get_parts(g), key=lambda q: q.area)


def on_roofs(site, points):
    """Which points lie on a building of d/ higher than 2.5 m."""
    sys.path[:0] = [HERE + '/../icons', HERE + '/..']; from clear import CELL, houses, unpack; tree = shapely.STRtree(shapely.points(points)); bad = set()
    for f in glob.glob(f'{site}/data/d/*.json'):
        for k, v in json.load(open(f)).items():
            at = np.array([int(q) for q in k.split('_')]) * CELL
            if not len(tree.query(shapely.box(*(at - 100), *(at + CELL + 100)))): continue
            h, rings = houses(np.frombuffer(unpack(v), np.uint8)); g = shapely.make_valid(np.array([shapely.Polygon(r / 10 + at) if len(r) > 2 else shapely.Point(0, 0) for r in rings], object)); bad |= {int(b) for a, b in zip(*tree.query(shapely.buffer(g, .5), 'contains')) if h['high'][a] > 2.5}
    return bad


def pools(site):
    """The outdoor pools that the city has drawn from the air, out of site/data/l/ (tools/lawns)."""
    sys.path.append(HERE + '/../lawns'); from shores import Reader; from pack import CELL as C; found = []
    for f in glob.glob(f'{site}/data/l/*.json'):
        for name, text in json.load(open(f)).items():
            r = Reader(text)
            for _ in range(r.next()):
                k = r.next(); c = [r.line(r.next(), k < 3 or k == 18) + np.array([int(q) for q in name.split('_')]) * C for _ in range(r.next())]
                if k == 15 and len(c[0]) > 2: found.append(shapely.make_valid(shapely.Polygon(c[0])))
    return [q for q in shapely.get_parts(shapely.union_all(found, grid_size=.05)) if q.geom_type == 'Polygon' and q.area > 80]


def main(work, site):
    A = everything(work); out = {}
    for name, i in ONE.items():
        g = largest(A[i][1]); c = g.centroid; x, y = round(c.x, 1), round(c.y, 1); out[name] = dict(x=x, y=y, ring=short(shapely.simplify(shapely.Polygon(g.exterior), .4 if g.area > 1000 else .05), x, y), holes=[short(r, x, y) for r in g.interiors if shapely.Polygon(r).area > 20])
    box = shapely.box(8480, 1950, 9000, 2480); spot = lambda g: [round(v, 1) for v in g.centroid.coords[0]]; masts = [g for t, g in A.values() if t.get('tower:type') == 'lighting' and g.geom_type == 'Point']; pitch = [(t, g) for t, g in A.values() if t.get('leisure') == 'pitch' and g.geom_type == 'Polygon']; stadium = shapely.union_all([shapely.convex_hull(A[i][1]) for i in ('w604023701', 'w24221553', 'r3481739')])
    out['tennis center'] = dict(stands=[short(A[i][1]) for i in STANDS], courts=[spot(g) for t, g in pitch if t.get('sport') == 'tennis' and box.contains(g)], masts=[spot(g) for g in masts if box.contains(g)])
    out['fountains'] = [dict(ring=short(shapely.simplify(shapely.convex_hull(A[i][1]) if i in ('w575210133',) else largest(A[i][1]), .25)), high=h, jets=n) for i, (h, n) in JETS.items()]
    # the four hills of Governors Island: what lies between the roads round them, and where there is brush or a path on them
    park = A['w1389283505'][1]; near = [(t, g) for t, g in A.values() if g.geom_type != 'Point' and shapely.intersects(g, park)]; road = shapely.union_all([g if g.geom_type != 'LineString' else shapely.buffer(g, 2.2) for t, g in near if t.get('highway') == 'pedestrian']); pieces = [q for q in shapely.get_parts(shapely.difference(park, road)) if q.area > 1500]
    out['hills'] = [dict(ring=short(shapely.simplify(shapely.Polygon(q.exterior), .6)), brush=[short(shapely.simplify(r, 1.)) for t, g in near if t.get('natural') in ('wood', 'scrub') for r in shapely.get_parts(shapely.intersection(g, q)) if r.geom_type == 'Polygon' and r.area > 60], paths=[np.round(shapely.get_coordinates(r), 1).tolist() for t, g in near if t.get('highway') in ('footway', 'steps') and g.geom_type == 'LineString' for r in shapely.get_parts(shapely.intersection(g, q)) if r.geom_type == 'LineString' and r.length > 6]) for q in pieces]; print([(round(q.centroid.x), round(q.centroid.y), round(q.area)) for q in pieces])
    old = shapely.STRtree([shapely.Polygon(f['ring']) for f in out['fountains']] + [shapely.buffer(A[ONE['gottesman pool']][1], 40)]); out['pools'] = [short(shapely.simplify(q, .3)) for q in pools(site) if not len(old.query(q, 'intersects'))]; print(len(out['pools']), 'pools')
    # flower beds and hedges
    beds = []
    for t, g in A.values():
        kind = 0 if t.get('landuse') == 'flowerbed' else 1 if t.get('barrier') == 'hedge' else 2 if t.get('natural') == 'shrubbery' else None
        if kind is None: continue
        if g.geom_type == 'LineString': g = shapely.buffer(g, .5, cap_style='flat', join_style='mitre')
        for q in shapely.get_parts(shapely.simplify(shapely.make_valid(g), .25)):
            if q.geom_type == 'Polygon' and 2 < q.area < 1500 and len(q.interiors) == 0: beds.append([kind, short(q)])
    out['beds'] = beds
    # benches in rows, each looking at the nearest field or court; and light masts: where OpenStreetMap has them, and round every field that the city calls lighted
    tree = shapely.STRtree([g for _, g in pitch]); rows = []
    for t, g in A.values():
        if t.get('leisure') != 'bleachers' or box.contains(g): continue
        if g.geom_type == 'LineString': g = shapely.buffer(g, 1.4, cap_style='flat')
        if g.geom_type != 'Polygon' or g.area < 8 or stadium.contains(g.centroid): continue
        k = tree.query_nearest(g, max_distance=60); p = pitch[k[0]][1] if len(k) else None; near = shapely.ops.nearest_points(p.centroid, g)[0] if p is not None else None
        if near is not None: rows.append([short(shapely.oriented_envelope(g)), [round(near.x, 1), round(near.y, 1)]])
    out['rows'] = rows; put = []
    for g in masts:
        if box.contains(g) or stadium.contains(g): continue
        k = tree.query_nearest(g, max_distance=80)
        if len(k): c = pitch[k[0]][1].centroid; put.append([round(g.x, 1), round(g.y, 1), round(c.x, 1), round(c.y, 1), 20 if pitch[k[0]][1].area > 1500 else 11])
    real = shapely.STRtree(masts); made = 0; known = [p[:2] for p in put]
    for r in json.load(open(work + '/sport.json')):
        g = largest(shapely.make_valid(shapely.transform(shapely.geometry.shape(r['multipolygon']), lambda p: (p - (-73.95, 40.73)) * (84478, 111049)))); wide = shapely.buffer(shapely.oriented_envelope(g), 2.5, join_style='mitre')
        if len(real.query(shapely.buffer(g, 14), 'intersects')): continue
        c = shapely.get_coordinates(wide)[:-1]; big = g.area > 1500; m = g.centroid; made += 1; a, b = (c[1] - c[0]), (c[2] - c[1])
        if np.hypot(*a) < np.hypot(*b): c = np.roll(c, -1, 0)
        side = [(c[i] + (c[j] - c[i]) * f) for i, j in ((0, 1), (2, 3)) for f in ((.12, .5, .88) if big and np.hypot(*(c[1] - c[0])) > 85 else (.15, .85))]; put += [[round(float(p[0]), 1), round(float(p[1]), 1), round(m.x, 1), round(m.y, 1), 20 if big else 9] for p in side]
    keep = []; [keep.append(p) for p in put if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 9 for q in keep)]; made_up = [p for p in keep if p[:2] not in known]; bad = {tuple(made_up[i][:2]) for i in on_roofs(site, [p[:2] for p in made_up])}; keep = [p for p in keep if tuple(p[:2]) not in bad]; out['masts'] = keep; print(len(bad), 'masts would stand on a roof: left out')
    json.dump(out, open(HERE + '/outlines.json', 'w'), separators=(',', ':')); print(len(rows), 'rows of benches,', len(keep), 'masts, made up round', made, 'lighted fields;', os.path.getsize(HERE + '/outlines.json') // 1000, 'KB')


if __name__ == '__main__': import shapely.geometry, shapely.ops; main(*sys.argv[1:3])
