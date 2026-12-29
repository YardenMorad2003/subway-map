"""Downloads what is known of New Jersey's streets across from Manhattan, for tools/jersey/streets.py.

usage: python3 tools/jersey/fetch.py WORK      (needs osmium, numpy and shapely; about 200 MB, five minutes)

WORK/osm.pkl    the streets, crossings, signals, trees and small things of OpenStreetMap (© OpenStreetMap contributors, ODbL), cut out of BBBike's extract of New York.
WORK/state.json the state's outline (NJ Office of GIS).
WORK/lots.pkl   the outlines of the tax lots from the state's open parcel map (NJ Office of GIS): what lies between them is the street, from house line to house line.
                Only the shapes and the numbers of the blocks are asked for; the names of owners, which that file also holds, are never downloaded.
"""
import collections, concurrent.futures, json, os, pickle, sys, time, urllib.parse, urllib.request
import numpy as np, osmium, shapely
WEST, SOUTH, EAST, NORTH = -74.225, 40.625, -73.915, 40.875
OSM = 'https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf'; LOTS = 'https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/Parcels_Composite_NJ_WM/FeatureServer/0/query'
STATE = 'https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/NJ_State_Boundary/FeatureServer/0/query?where=1%3D1&outSR=4326&geometryPrecision=5&f=json'
metres = lambda a: np.c_[(np.asarray(a)[:, 0] + 73.95) * 84478, (np.asarray(a)[:, 1] - 40.73) * 111049]
work = sys.argv[1]; os.makedirs(work, exist_ok=True)


def ask(**k):
    for t in range(6):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(LOTS, urllib.parse.urlencode(k).encode()), timeout=120))
            if 'error' in r: raise ValueError(r['error'])
            return r
        except Exception as e: last = e; time.sleep(2 * t + 1)
    raise last


def lots():
    ids = sorted(ask(where='1=1', geometry=f'{WEST},{SOUTH},{EAST},{NORTH}', geometryType='esriGeometryEnvelope', inSR=4326, returnIdsOnly='true', f='json')['objectIds']); parts = [ids[i:i + 1000] for i in range(0, len(ids), 1000)]
    def part(p):
        r = ask(objectIds=','.join(map(str, p)), outFields='PCLBLOCK,PCL_MUN,PROP_CLASS', outSR=4326, geometryPrecision=6, f='json'); out = []
        for f in r['features']:
            rings = [metres(c) for c in (f.get('geometry') or {}).get('rings', []) if len(c) > 3]
            if rings: out.append((shapely.to_wkb(shapely.make_valid(shapely.union_all([shapely.Polygon(rings[0])]) if len(rings) == 1 else shapely.build_area(shapely.MultiLineString([shapely.LineString(c) for c in rings])))), (f['attributes']['PCL_MUN'], f['attributes']['PCLBLOCK'], f['attributes']['PROP_CLASS'])))
        return out
    with concurrent.futures.ThreadPoolExecutor(8) as pool: rows = [r for p in pool.map(part, parts) for r in p]
    pickle.dump(([a for a, _ in rows], [b for _, b in rows]), open(f'{work}/lots.pkl', 'wb')); print(len(rows), 'lots')


class Reader(osmium.SimpleHandler):
    NODES = {'highway': {'crossing', 'traffic_signals', 'stop', 'street_lamp', 'bus_stop', 'give_way'}, 'emergency': {'fire_hydrant'}, 'natural': {'tree'}, 'amenity': {'bench', 'waste_basket', 'post_box', 'bicycle_parking'}}
    def __init__(self): super().__init__(); self.ways, self.nodes, self.areas = [], [], []
    def node(self, n):
        if n.tags and WEST < n.location.lon < EAST and SOUTH < n.location.lat < NORTH and any(n.tags.get(k) in v for k, v in self.NODES.items()): self.nodes.append((n.id, *metres([(n.location.lon, n.location.lat)])[0], {t.k: t.v for t in n.tags}))
    def way(self, w):
        t = w.tags
        if not ('highway' in t or t.get('natural') == 'tree_row' or 'area:highway' in t): return
        c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
        if len(c) > 1 and len(c) == len(w.nodes) and any(WEST < x < EAST and SOUTH < y < NORTH for x, y in c): self.ways.append((w.id, [n.ref for n in w.nodes], metres(c), {k.k: k.v for k in t}))


def streets():
    file = f'{work}/ny.osm.pbf'
    if not os.path.exists(file): urllib.request.urlretrieve(OSM, file)
    r = Reader(); r.apply_file(file, locations=True); pickle.dump(dict(ways=r.ways, nodes=r.nodes), open(f'{work}/osm.pkl', 'wb'))
    print(len(r.ways), 'ways,', collections.Counter(w[3].get('highway') for w in r.ways).most_common(30)); print(len(r.nodes), 'points,', collections.Counter(n[3].get('highway') or n[3].get('emergency') or n[3].get('natural') or n[3].get('amenity') for n in r.nodes))


if __name__ == '__main__':
    if not os.path.exists(f'{work}/state.json'): urllib.request.urlretrieve(STATE, f'{work}/state.json')
    if not os.path.exists(f'{work}/osm.pkl'): streets()
    if not os.path.exists(f'{work}/lots.pkl'): lots()
