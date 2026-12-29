"""Reads what OpenStreetMap knows of the streets around the city, for tools/suburbs/streets.py.

usage: python3 tools/suburbs/fetch.py WORK      (needs osmium and numpy; downloads 150 MB once, three minutes)

WORK/osm.pkl: streets, driveways, sidewalks drawn as lines of their own, crossings, signals, stop signs, turning circles and lamps
              (© OpenStreetMap contributors, ODbL), cut out of BBBike's extract of New York, which reaches about 25 km around Times Square.
"""
import collections, os, pickle, sys, urllib.request
import numpy as np, osmium
OSM = 'https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf'
metres = lambda a: np.c_[(np.asarray(a)[:, 0] + 73.95) * 84478, (np.asarray(a)[:, 1] - 40.73) * 111049]
NODES = {'crossing', 'traffic_signals', 'stop', 'turning_circle', 'turning_loop', 'street_lamp', 'give_way', 'mini_roundabout'}


class Reader(osmium.SimpleHandler):
    def __init__(self): super().__init__(); self.ways, self.nodes = [], []
    def node(self, n):
        if n.tags and n.tags.get('highway') in NODES: self.nodes.append((n.id, *metres([(n.location.lon, n.location.lat)])[0], {t.k: t.v for t in n.tags}))
    def way(self, w):
        t = w.tags
        if 'highway' not in t or t['highway'] in ('path', 'cycleway', 'steps', 'track', 'bridleway', 'construction', 'proposed', 'platform', 'elevator', 'corridor') or t['highway'] == 'footway' and t.get('footway') not in ('sidewalk', 'crossing'): return
        c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
        if len(c) > 1 and len(c) == len(w.nodes): self.ways.append((w.id, [n.ref for n in w.nodes], metres(c).astype(np.float32), {k.k: k.v for k in t}))


if __name__ == '__main__':
    work = sys.argv[1]; os.makedirs(work, exist_ok=True); file = f'{work}/ny.osm.pbf'
    if not os.path.exists(file): urllib.request.urlretrieve(OSM, file)
    r = Reader(); r.apply_file(file, locations=True); pickle.dump(dict(ways=r.ways, nodes=r.nodes), open(f'{work}/osm.pkl', 'wb'))
    print(len(r.ways), 'ways', collections.Counter(w[3]['highway'] + ('/' + w[3]['service'] if 'service' in w[3] else '') for w in r.ways).most_common(24)); print(len(r.nodes), 'points', collections.Counter(n[3]['highway'] for n in r.nodes))
