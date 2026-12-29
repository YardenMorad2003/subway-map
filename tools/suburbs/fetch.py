"""Reads what OpenStreetMap knows of the streets around the city, for tools/suburbs/streets.py.

usage: python3 tools/suburbs/fetch.py WORK [KM]     (needs osmium and numpy; downloads 150 MB and some 50 pieces of the ring once, which are kept in WORK)

WORK/osm.pkl: streets, driveways, sidewalks drawn as lines of their own, crossings, signals, stop signs, turning circles and lamps
              (© OpenStreetMap contributors, ODbL): BBBike's extract of New York, which reaches about 25 km around Times Square,
              and from there to KM (40) km what an Overpass server gives.
"""
import collections, os, pickle, sys, urllib.request
import numpy as np, osmium
OSM = 'https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf'; OVERPASS = ['https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.openstreetmap.fr/api/interpreter']   # tried in turn
metres = lambda a: np.c_[(np.asarray(a)[:, 0] + 73.95) * 84478, (np.asarray(a)[:, 1] - 40.73) * 111049]
NODES = {'crossing', 'traffic_signals', 'stop', 'turning_circle', 'turning_loop', 'street_lamp', 'give_way', 'mini_roundabout'}

usable = lambda t: 'highway' in t and t['highway'] not in ('path', 'cycleway', 'steps', 'track', 'bridleway', 'construction', 'proposed', 'platform', 'elevator', 'corridor') and (t['highway'] != 'footway' or t.get('footway') in ('sidewalk', 'crossing'))


class Reader(osmium.SimpleHandler):
    def __init__(self): super().__init__(); self.ways, self.nodes = [], []
    def node(self, n):
        if n.tags and n.tags.get('highway') in NODES: self.nodes.append((n.id, *metres([(n.location.lon, n.location.lat)])[0], {t.k: t.v for t in n.tags}))
    def way(self, w):
        t = w.tags
        if not usable(t): return
        c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
        if len(c) > 1 and len(c) == len(w.nodes): self.ways.append((w.id, [n.ref for n in w.nodes], metres(c).astype(np.float32), {k.k: k.v for k in t}))


def ring(work, far):
    """What lies farther out than the extract, up to `far` km from Times Square: asked from an Overpass server in pieces of a tenth of a degree, each kept in WORK/ring/."""
    import json, time, urllib.parse
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(f'{work}/ring', exist_ok=True); W, S, E, N = BOX; ways, nodes = [], []; cx, cy = -73.9855, 40.758; dx, dy = far / 84.478, far / 111.049; jobs = []
    for i in range(int(np.floor((cx - dx) * 10)), int(np.ceil((cx + dx) * 10))):
        for j in range(int(np.floor((cy - dy) * 10)), int(np.ceil((cy + dy) * 10))):
            w, s, e, n = i / 10, j / 10, (i + 1) / 10, (j + 1) / 10
            if w >= W + .004 and e <= E - .004 and s >= S + .004 and n <= N - .004: continue   # the extract has all of it
            if np.hypot((np.clip(cx, w, e) - cx) * 84.478, (np.clip(cy, s, n) - cy) * 111.049) < far + 1: jobs.append((i, j, f'{s},{w},{n},{e}'))
    def one(job):
        i, j, box = job; f = f'{work}/ring/{i}_{j}.json'
        if not os.path.exists(f):
            q = f'[out:json][timeout:170];(way[highway]({box});node[highway~"^({"|".join(sorted(NODES))})$"]({box}););out body geom qt;'
            for t in range(12):
                try: open(f + '.tmp', 'wb').write(urllib.request.urlopen(urllib.request.Request(OVERPASS[(t + i + j) % len(OVERPASS)], urllib.parse.urlencode(dict(data=q)).encode(), {'User-Agent': 'map-of-streets/1'}), timeout=90).read()); json.load(open(f + '.tmp')); os.rename(f + '.tmp', f); break
                except Exception as err: print(' again', i, j, str(err)[:60], flush=True); time.sleep(5 + 3 * t)
        return json.load(open(f))['elements']
    with ThreadPoolExecutor(2) as pool:
        for part in pool.map(one, jobs):
            for v in part:
                t = v.get('tags', {})
                if v['type'] == 'node': nodes.append((v['id'], *metres([(v['lon'], v['lat'])])[0], t))
                elif usable(t) and len(v.get('geometry', [])) > 1: ways.append((v['id'], v['nodes'], metres([(g['lon'], g['lat']) for g in v['geometry']]).astype(np.float32), t))
    return ways, nodes


if __name__ == '__main__':
    work = sys.argv[1]; far = float(sys.argv[2]) if len(sys.argv) > 2 else 40.; os.makedirs(work, exist_ok=True); file = f'{work}/ny.osm.pbf'
    if not os.path.exists(file): urllib.request.urlretrieve(OSM, file)
    r = Reader(); r.apply_file(file, locations=True); b = osmium.io.Reader(file).header().box(); BOX = (b.bottom_left.lon, b.bottom_left.lat, b.top_right.lon, b.top_right.lat); more = ring(work, far); have = {w[0] for w in r.ways}; seen = {n[0] for n in r.nodes}
    r.ways += [w for w in {w[0]: w for w in more[0]}.values() if w[0] not in have]; r.nodes += [n for n in {n[0]: n for n in more[1]}.values() if n[0] not in seen]; pickle.dump(dict(ways=r.ways, nodes=r.nodes), open(f'{work}/osm.pkl', 'wb'))
    print(len(r.ways), 'ways', collections.Counter(w[3]['highway'] + ('/' + w[3]['service'] if 'service' in w[3] else '') for w in r.ways).most_common(24)); print(len(r.nodes), 'points', collections.Counter(n[3]['highway'] for n in r.nodes))
