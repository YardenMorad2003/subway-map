"""Adds the towns of Fairfield, New Haven, Orange and Dutchess counties to site/data/people_metro.json, for home prices.

usage: python3 tools/metro/beyond.py <data/metro> site/data      (needs numpy, pyarrow and shapely)

They lie outside the Census Bureau's metro area, so they carry no census figures. Town shapes: Overture Maps. Run it after tools/census/export.py.
"""
import collections, io, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pyarrow.parquet as pq
import shapely
from fetch_buildings import HOST, RELEASE, Remote, metres

METRO, OUT = sys.argv[1:3]
BOX = -74.8, 40.95, -72.5, 42.1       # west, south, east, north
TOWNS, KIND = ('Fairfield', 'New Haven', 'Orange', 'Dutchess'), 'beyond'


def places():
    """Every town and village near the four counties, as (name, shape in metres)."""
    listing = urllib.request.urlopen(f'{HOST}?list-type=2&prefix=release/{RELEASE}/theme=divisions/type=division_area/', timeout=30).read().decode()
    def look(file):
        p = pq.ParquetFile(io.BufferedReader(Remote(file[0], int(file[1])), 1 << 20)); m = p.metadata; at = {m.row_group(0).column(i).path_in_schema: i for i in range(m.num_columns)}; out = []
        for g in range(m.num_row_groups):
            edge = lambda c: m.row_group(g).column(at['bbox.' + c]).statistics
            if edge('xmin').min > BOX[2] or edge('xmax').max < BOX[0] or edge('ymin').min > BOX[3] or edge('ymax').max < BOX[1]: continue
            out += [(r['names']['primary'], r['geometry']) for r in p.read_row_group(g, columns=['names', 'subtype', 'region', 'geometry']).to_pylist() if r['region'] in ('US-CT', 'US-NY') and r['subtype'] == 'locality']
        return out
    with ThreadPoolExecutor(8) as pool: found = [t for r in pool.map(look, re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>', listing)) for t in r]
    return list(zip([n for n, _ in found], shapely.make_valid(metres([g for _, g in found]))))


def packed(shape):
    """Rings as a first point and steps from there, in whole metres."""
    out = []
    for poly in shapely.get_parts(shape):
        if poly.geom_type != 'Polygon' or poly.area < 20000: continue
        rings = []
        for ring in [poly.exterior, *poly.interiors]:
            p = np.round(np.array(ring.coords)[:-1]).astype(int)
            if len(p) > 2: rings.append(p[:1].ravel().tolist() + np.diff(p, axis=0).ravel().tolist())
        out.append(rings)
    return out


def main():
    d = json.load(open(f'{METRO}/counties.json')); county = {}
    for r in d['rows']:
        rings = lambda p: [np.reshape(q, (-1, 2)).cumsum(0) / 10 for q in p]
        if r[1] in TOWNS: county[r[1]] = shapely.make_valid(shapely.MultiPolygon([shapely.Polygon(q[0], q[1:]) for q in map(rings, r[7])]))
    raw = json.load(open(f'{OUT}/people_metro.json')); old = {i for i, h in enumerate(raw['hoods']) if h[2] == KIND}; figures = len(raw['places'][0][2])
    raw['hoods'] = [h for h in raw['hoods'] if h[2] != KIND]; raw['tracts'] = [t for t in raw['tracts'] if t[0] not in old]; raw['places'] = [p for p in raw['places'] if p[1] is not None]
    rows = []
    towns = [(name, g) for name, g in places() if any(g.intersection(county[c]).area > g.area * .4 for c in TOWNS)]; towns.sort(key=lambda t: t[1].area)
    keep = [(name, g) for i, (name, g) in enumerate(towns) if not shapely.union_all([b.intersection(g) for _, b in towns[i + 1:]]).area > g.area * .6]     # not the villages inside a town
    slim = shapely.coverage_simplify([g for _, g in keep], 40)
    for c in TOWNS: rows += [(name, c, g.intersection(county[c])) for (name, _), g in sorted(zip(keep, slim), key=lambda t: t[0][0]) if g.intersection(county[c]).area > g.area * .4]
    names = collections.Counter((name, c) for name, c, _ in rows); most = {(name, c): max(g.area for n, d, g in rows if (n, d) == (name, c)) for name, c in names}
    rows = [(f"{name} {'town' if g.area == most[name, c] else 'city'}" if names[name, c] > 1 else name, c, g) for name, c, g in rows]     # Newburgh and Poughkeepsie: the city is the smaller one
    first = 6 + len(raw['places']); order = TOWNS
    for name, c, g in rows:
        i, spot, shape = len(raw['hoods']), shapely.point_on_surface(g), packed(g)
        raw['hoods'].append([name, first + order.index(c), KIND, 0, round(spot.x), round(spot.y), None, None, None, shape]); raw['tracts'].append([i, 0, None, None, None, shape])
    raw['places'] += [[c + ' County', None, [None] * figures, None] for c in order]
    json.dump(raw, open(f'{OUT}/people_metro.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(rows), 'areas', [r[0] for r in rows], round(sum(r[2].area for r in rows) / 1e6), 'km2 of towns, counties', round(sum(county[c].area for c in TOWNS) / 1e6))


if __name__ == '__main__': main()
