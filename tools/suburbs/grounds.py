#!/usr/bin/env python3
"""Sports fields, running tracks, pools and parking lots of the suburbs, for the view from the air.

  python3 tools/suburbs/grounds.py fetch WORK [KM]      the outlines, from WORK/ny.osm.pbf and, beyond it, from Overpass (kept in WORK/ground-ring/); writes WORK/grounds.pkl
  python3 tools/suburbs/grounds.py pack WORK site/data  after tools/suburbs/streets.py; 3 minutes; writes site/data/w/p_I_J.json and `grounds` in w/index.json

Real (OpenStreetMap, drawn by volunteers from aerial photos): the outline of every field, court, track, pool and parking lot, what is played on a field, and where the aisles of a parking lot run.
Worked out: the lines of a field from its outline and its sport (a soccer field of that size has its boxes there; nobody measured them), that stalls lie on both sides of an aisle.
Made up: the islands with a tree at the ends of the rows of stalls, how wide a stall is (2.7 m), the colours.
The aerial photo below shows all of this already, flat and soft; this draws it sharp on top, only in the squares of the suburbs' streets (w/index.json).

A file w/p_I_J.json holds 6 x 6 squares of 2 km, each the base64 of deflated bytes; whole numbers as in streets.py (7 bits to a byte, sign last), lengths in quarters of a metre from the square's corner:
  areas: how many, then for each its kind (KIND below) and its outline (number of corners, the first corner, then steps)
  rows of stalls: how many, then for each a byte (1 stalls to the left, 2 to the right, 4 an island at the start, 8 at the end) and x, y, then the step to the other end
"""
import base64, collections, json, os, pickle, sys, zlib
import numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'jersey'), os.path.join(HERE, '..', 'metro')]
CELL = 2000; P2 = lambda c: (int(np.floor(c[0] / CELL)), int(np.floor(c[1] / CELL)))
metres = lambda a: np.c_[(np.asarray(a)[:, 0] + 73.95) * 84478, (np.asarray(a)[:, 1] - 40.73) * 111049]
KIND = dict(grass=0, soccer=1, american_football=2, baseball=3, softball=3, tennis=4, basketball=5, track=6, pool=7, lot=8)   # grass: a field of another sport, or of none
STALL = dict(wide=2.7, deep=5.2, lane=3.3)   # a stall; from the middle of the aisle to where the stalls begin


def wanted(t):
    """What an outline is: a name from KIND, or None."""
    if t.get('leisure') == 'swimming_pool': return None if t.get('indoor') == 'yes' or t.get('location') == 'indoor' or t.get('building') else 'pool'
    if t.get('leisure') == 'track': return 'track' if t.get('sport', 'running') in ('running', 'athletics') else None
    if t.get('leisure') == 'pitch':
        if t.get('indoor') == 'yes' or t.get('building'): return None
        s = t.get('sport', '').split(';')[0]; return s if s in KIND else 'grass' if s in ('', 'multi', 'lacrosse', 'field_hockey', 'rugby', 'rugby_union', 'cricket') and t.get('surface', 'grass') in ('grass', 'artificial_turf') else None
    if t.get('amenity') == 'parking': return None if t.get('parking', 'surface') not in ('surface', 'lot', 'yes') or t.get('building') or t.get('layer', '0') not in ('0',) else 'lot'
    return None


def fetch(work, far):
    import osmium, time, urllib.parse, urllib.request
    from concurrent.futures import ThreadPoolExecutor
    from fetch import OVERPASS
    out = []
    class Reader(osmium.SimpleHandler):
        def way(self, w):
            k = wanted(w.tags)
            if not k: return
            c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(c) > 3 and len(c) == len(w.nodes): out.append((k, metres(c).astype(np.float32)))
    file = f'{work}/ny.osm.pbf'; Reader().apply_file(file, locations=True); b = osmium.io.Reader(file).header().box(); W, S, E, N = b.bottom_left.lon, b.bottom_left.lat, b.top_right.lon, b.top_right.lat; print(len(out), 'outlines in the extract', flush=True)
    os.makedirs(f'{work}/ground-ring', exist_ok=True); cx, cy = -73.9855, 40.758; dx, dy = far / 84.478, far / 111.049; jobs = []
    for i in range(int(np.floor((cx - dx) * 10)), int(np.ceil((cx + dx) * 10))):
        for j in range(int(np.floor((cy - dy) * 10)), int(np.ceil((cy + dy) * 10))):
            w, s, e, n = i / 10, j / 10, (i + 1) / 10, (j + 1) / 10
            if w >= W + .004 and e <= E - .004 and s >= S + .004 and n <= N - .004: continue   # the extract has all of it
            if np.hypot((np.clip(cx, w, e) - cx) * 84.478, (np.clip(cy, s, n) - cy) * 111.049) < far + 1: jobs.append((i, j, f'{s},{w},{n},{e}'))
    def one(job):
        i, j, box = job; f = f'{work}/ground-ring/{i}_{j}.json'
        if not os.path.exists(f):
            q = f'[out:json][timeout:170];(way[leisure~"^(pitch|track|swimming_pool)$"]({box});way[amenity=parking]({box}););out tags geom qt;'
            for t in range(12):
                try: open(f + '.tmp', 'wb').write(urllib.request.urlopen(urllib.request.Request(OVERPASS[(t + i + j) % len(OVERPASS)], urllib.parse.urlencode(dict(data=q)).encode(), {'User-Agent': 'map-of-streets/1'}), timeout=120).read()); json.load(open(f + '.tmp')); os.rename(f + '.tmp', f); break
                except Exception as err: print(' again', i, j, str(err)[:60], flush=True); time.sleep(5 + 3 * t)
        return json.load(open(f))['elements'] if os.path.exists(f) else []
    inside = lambda lon, lat: W + .004 <= lon <= E - .004 and S + .004 <= lat <= N - .004
    with ThreadPoolExecutor(3) as pool:
        for part in pool.map(one, jobs):
            for v in part:
                k = wanted(v.get('tags', {})); g = v.get('geometry')
                if k and g and len(g) > 3 and g[0] == g[-1] and not inside(g[0]['lon'], g[0]['lat']): out.append((k, metres([(p['lon'], p['lat']) for p in g]).astype(np.float32)))
    missing = [f'{i}_{j}' for i, j, _ in jobs if not os.path.exists(f'{work}/ground-ring/{i}_{j}.json')]
    pickle.dump(out, open(f'{work}/grounds.pkl', 'wb')); print(len(out), 'outlines:', dict(collections.Counter(k for k, _ in out)), '; pieces of the ring that did not come:', missing or 'none')


def number(out, v):
    v = int(v); v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def pack(work, site):
    import importlib.util; spec = importlib.util.spec_from_file_location('suburb_streets', os.path.join(HERE, 'streets.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
    index = json.load(open(f'{site}/w/index.json')); cells = {tuple(map(int, k.split('_'))) for k in index['cells']}; d = pickle.load(open(f'{work}/grounds.pkl', 'rb'))
    areas = collections.defaultdict(list); lots = []; count = collections.Counter()
    for k, c in d:
        g = shapely.Polygon(c.astype(float))
        if not g.is_valid or g.area < (12 if k == 'pool' else 60) or g.area > (60000 if k == 'lot' else 30000): continue
        m = shapely.get_coordinates(g.centroid)[0]; cell = P2(m)
        if cell not in cells: continue
        if k == 'lot': lots.append(g); continue   # a lot itself is not drawn: the photo has its asphalt
        g = shapely.simplify(g, .3 if k == 'pool' else .5); c = shapely.get_coordinates(g)[:-1]
        if len(c) < 3 or len(c) > 250: continue
        if not shapely.is_ccw(g.exterior): c = c[::-1]
        areas[cell].append((KIND[k], c)); count[k] += 1
    # rows of stalls: along the aisles of the map, where a row of stalls on that side lies in a lot and clear of houses
    segs = [s for s in pickle.load(open(f'{work}/osm.pkl', 'rb'))['ways'] if s[3].get('service') == 'parking_aisle']; print(len(segs), 'aisles,', len(lots), 'lots', flush=True)
    lt = shapely.STRtree(lots); own = {P2(shapely.get_coordinates(g.centroid)[0]) for g in lots}; shapes = shapely.polygons([shapely.LinearRing(h) for h in S.houses(site, own)]); shapes = shapes[shapely.is_valid(shapes)]; ht = shapely.STRtree(shapes); rows = collections.defaultdict(list); lines = shapely.STRtree([shapely.LineString(s[2].astype(float)) for s in segs]); aisle = [shapely.LineString(s[2].astype(float)) for s in segs]
    off = STALL['lane'] + STALL['deep'] / 2
    for q, s in enumerate(segs):
        c = s[2].astype(float)
        for a, b in zip(c[:-1], c[1:]):
            l = np.hypot(*(b - a))
            if l < 8: continue
            u = (b - a) / l; n = np.array([-u[1], u[0]]); a2, b2 = a + u * 3.2, b - u * 3.2; mid = (a2 + b2) / 2; near = lt.query(shapely.Point(mid), predicate='intersects')
            if not len(near): continue
            lot = lots[near[0]]; bits = 0
            for bit, sign in ((1, 1), (2, -1)):   # left of the way it runs, right
                row = shapely.LineString([a2 + n * sign * off, b2 + n * sign * off]); band = row.buffer(STALL['deep'] / 2 - .3, cap_style='flat')
                if not lot.contains(row) or len(ht.query(band, predicate='intersects')): continue
                if any(k != q and aisle[k].intersection(band).length > 2.5 for k in lines.query(band)): continue   # another aisle runs through
                bits |= bit
            if not bits: continue
            n_ = int(round(np.hypot(*(b2 - a2)) / STALL['wide']))
            if n_ < 3: continue
            b2 = a2 + u * n_ * STALL['wide']; bits |= (4 if S.chance(*a2, 3) < .45 else 0) | (8 if S.chance(*b2, 3) < .45 else 0); rows[P2(mid)].append((bits, a2, b2)); count['rows of stalls'] += 1; count['stalls'] += n_ * (1 + (bits & 3 == 3))
    files = collections.defaultdict(dict); size = 0
    for cell in set(areas) | set(rows):
        if cell not in cells: continue
        o = np.array(cell) * CELL; b = bytearray(); number(b, len(areas[cell]))
        for kind, c in areas[cell]:
            q = np.round((c - o) * 4).astype(int); b.append(kind); number(b, len(q)); number(b, q[0][0]); number(b, q[0][1])
            for step in np.diff(q, axis=0): number(b, step[0]); number(b, step[1])
        number(b, len(rows[cell]))
        for bits, p, r in rows[cell]: p = np.round((p - o) * 4).astype(int); r = np.round((r - o) * 4).astype(int); b.append(bits); number(b, p[0]); number(b, p[1]); number(b, r[0] - p[0]); number(b, r[1] - p[1])
        z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); files[cell[0] // 6, cell[1] // 6][f'{cell[0]}_{cell[1]}'] = base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()
    for old in [f for f in os.listdir(f'{site}/w') if f.startswith('p_')]: os.remove(f'{site}/w/{old}')
    for (i, j), v in files.items(): text = json.dumps(v, separators=(',', ':')); size += len(text); open(f'{site}/w/p_{i}_{j}.json', 'w').write(text)
    index['grounds'] = sorted(f'{i}_{j}' for i, j in files); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':')); print(dict(count), len(files), 'files,', round(size / 1e6, 2), 'MB')


if __name__ == '__main__':
    if sys.argv[1] == 'fetch': fetch(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 40.)
    elif sys.argv[1] == 'list': site = sys.argv[2]; index = json.load(open(f'{site}/w/index.json')); index['grounds'] = sorted(f[2:-5] for f in os.listdir(f'{site}/w') if f.startswith('p_')); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':')); print(len(index['grounds']), 'files of grounds')
    else: pack(*sys.argv[2:4])
