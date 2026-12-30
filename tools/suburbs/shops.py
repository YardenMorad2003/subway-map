"""Which houses of the suburbs have a shop downstairs: site/data/w/f_I_J.json, a byte a house as in site/data/fronts-nj.json, read by site/js/street-walls.js through city-worker.js.

usage: python3 tools/suburbs/shops.py fetch WORK [KM]        the shops of OpenStreetMap, from the extract of fetch.py and, farther out, in pieces from an Overpass server (kept in WORK/shop-ring/)
       python3 tools/suburbs/shops.py pack WORK site/data    (after streets.py, which empties w/, and after anything that writes m/ or f/; a minute)
       python3 tools/suburbs/shops.py places WORK            the shops Overture Maps knows (Places, licence CDLA-Permissive-2.0, needs pyarrow; half a minute): only where they are, what kind and how sure, no names
       python3 tools/suburbs/shops.py more WORK site/data    adds those to what pack wrote, always after it; safe to run again

Real (OpenStreetMap): that a house has a shop, a restaurant, a bank or the like in it or at its wall, or is a building or stands on land that volunteers marked as retail. Nothing else is taken: no names.
From Overture a house counts as a shop if a point lies on it and it has two or more, or there are three or more within 50 m: a single one in a street of homes is often a trade run from home. Tried where the state's
tax maps know the shops (Hudson County and Newark): 88 of 100 houses found that way have one on record, where chance would give 11.
Made up: everything about the front, the words on the signs (by trade, drawn by lot in site/js/shops.js), that a low wide store is of blocks and plaster and built after 1946, and a higher one of brick and older.
A byte, as tools/metro/fronts.py writes it: two bits for the wall (1 brick, 3 blocks or plaster), 4 for a shop, two bits for the age (1 before 1946, 2 before 1985). Houses without a shop get 0 and keep the look they
had: each file says `only`, which tells the worker so. Squares without any shop have no entry. w/index.json gets the list of squares, `shops`.
"""
import collections, json, os, pickle, sys, zlib, base64
import numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'metro'), os.path.join(HERE, '..')]
CELL = 2000; FOOD = {'restaurant', 'cafe', 'fast_food', 'bank', 'pharmacy', 'bar', 'pub', 'ice_cream', 'post_office'}; STORE = {'retail', 'commercial', 'supermarket', 'kiosk'}
metres = lambda a: np.c_[(np.asarray(a)[:, 0] + 73.95) * 84478, (np.asarray(a)[:, 1] - 40.73) * 111049]
shop = lambda t: 'shop' in t and t['shop'] not in ('no', 'vacant') or t.get('amenity') in FOOD
area = lambda t: t.get('building') in STORE or t.get('landuse') == 'retail' or 'building' in t and shop(t)


def fetch(work, far):
    import osmium, time, urllib.parse, urllib.request
    from concurrent.futures import ThreadPoolExecutor
    from fetch import OVERPASS
    spots, rings = [], []
    class Reader(osmium.SimpleHandler):
        def node(self, n):
            if n.tags and shop(n.tags): spots.append(metres([(n.location.lon, n.location.lat)])[0])
        def way(self, w):
            if not area(w.tags): return
            c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(c) > 3 and len(c) == len(w.nodes): rings.append((metres(c).astype(np.float32), w.tags.get('landuse') == 'retail'))
    file = f'{work}/ny.osm.pbf'; Reader().apply_file(file, locations=True); b = osmium.io.Reader(file).header().box(); W, S, E, N = b.bottom_left.lon, b.bottom_left.lat, b.top_right.lon, b.top_right.lat; print(len(spots), 'shops and', len(rings), 'outlines in the extract', flush=True)
    os.makedirs(f'{work}/shop-ring', exist_ok=True); cx, cy = -73.9855, 40.758; dx, dy = far / 84.478, far / 111.049; jobs = []
    for i in range(int(np.floor((cx - dx) * 10)), int(np.ceil((cx + dx) * 10))):
        for j in range(int(np.floor((cy - dy) * 10)), int(np.ceil((cy + dy) * 10))):
            w, s, e, n = i / 10, j / 10, (i + 1) / 10, (j + 1) / 10
            if w >= W + .004 and e <= E - .004 and s >= S + .004 and n <= N - .004: continue   # the extract has all of it
            if np.hypot((np.clip(cx, w, e) - cx) * 84.478, (np.clip(cy, s, n) - cy) * 111.049) < far + 1: jobs.append((i, j, f'{s},{w},{n},{e}'))
    def one(job):
        i, j, box = job; f = f'{work}/shop-ring/{i}_{j}.json'
        if not os.path.exists(f):
            q = f'[out:json][timeout:170];(node[shop]({box});node[amenity~"^({"|".join(sorted(FOOD))})$"]({box});way[building~"^({"|".join(sorted(STORE))})$"]({box});way[landuse=retail]({box});way[building][shop]({box}););out body geom qt;'
            for t in range(12):
                try: open(f + '.tmp', 'wb').write(urllib.request.urlopen(urllib.request.Request(OVERPASS[(t + i + j) % len(OVERPASS)], urllib.parse.urlencode(dict(data=q)).encode(), {'User-Agent': 'map-of-streets/1'}), timeout=90).read()); json.load(open(f + '.tmp')); os.rename(f + '.tmp', f); break
                except Exception as err: print(' again', i, j, str(err)[:60], flush=True); time.sleep(5 + 3 * t)
        return json.load(open(f))['elements'] if os.path.exists(f) else []
    inside = lambda lon, lat: W + .004 <= lon <= E - .004 and S + .004 <= lat <= N - .004
    with ThreadPoolExecutor(2) as pool:
        for part in pool.map(one, jobs):
            for v in part:
                t = v.get('tags', {})
                if v['type'] == 'node' and shop(t) and not inside(v['lon'], v['lat']): spots.append(metres([(v['lon'], v['lat'])])[0])
                elif v['type'] == 'way' and area(t) and len(v.get('geometry', [])) > 3 and not inside(v['geometry'][0]['lon'], v['geometry'][0]['lat']): rings.append((metres([(g['lon'], g['lat']) for g in v['geometry']]).astype(np.float32), t.get('landuse') == 'retail'))
    pickle.dump(dict(spots=np.array(spots, np.float32), rings=rings), open(f'{work}/shops.pkl', 'wb')); print(len(spots), 'shops,', len(rings), 'outlines of stores and retail land')


def pack(work, site):
    from fronts import houses   # tools/metro: the houses of a square in the order of blocks() in shapes.js
    d = pickle.load(open(f'{work}/shops.pkl', 'rb')); index = json.load(open(f'{site}/w/index.json')); cells = {tuple(map(int, k.split('_'))) for k in index['cells']}
    spots = shapely.points(d['spots'].astype(float)); nodes = shapely.STRtree(spots); land = [shapely.make_valid(shapely.Polygon(c.astype(float))) for c, _ in d['rings']]; lands = shapely.STRtree(land); retail = np.array([r for _, r in d['rings']]); out = collections.defaultdict(dict); told = collections.Counter(); have = []
    for kind, side in (('m', 6), ('f', 12)):
        for f in sorted({(i // side, j // side) for i, j in cells}):
            name = f'{site}/{kind}/{f[0]}_{f[1]}.json'
            if not os.path.exists(name): continue
            for key, text in json.load(open(name)).items():
                if not isinstance(text, str) or '_' not in key: continue
                i, j = map(int, key.split('_'))
                if (i, j) not in cells or -13 <= i <= -2 and -5 <= j <= 5: continue   # known() in site/js/street-walls.js: the state's tax maps say it there
                boxes, shapes = houses(text); o = (i * CELL, j * CELL); rings = []
                for b in boxes: x, y, w, h, a = b[:5]; c, s = np.cos(a), np.sin(a); rings.append(shapely.Polygon([(x + u * w * c - v * h * s + o[0], y + u * w * s + v * h * c + o[1]) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
                for s in shapes: rings.append(shapely.make_valid(shapely.Polygon(np.array(s) + o)) if len(s) > 2 else shapely.Point(np.array(s[0]) + o))
                rings = np.array(rings, object); facts = np.zeros(len(rings), np.uint8)
                if not len(rings): continue
                a, _ = nodes.query(rings, predicate='dwithin', distance=2.5); hit = np.zeros(len(rings), bool); hit[a] = True; mid = shapely.point_on_surface(rings); a, b = lands.query(mid, predicate='within'); store = np.zeros(len(rings), bool); store[a] = True; size = shapely.area(rings)
                on = (hit | store) & (size > 30); facts[on] = 4 | np.where(size[on] > 420, 3 | 2 << 3, 1 | 1 << 3)
                if on.any(): z = zlib.compressobj(9, zlib.DEFLATED, -15); out[i // 6, j // 6][key + ('f' if kind == 'f' else '')] = base64.b64encode(z.compress(facts.tobytes()) + z.flush()).decode(); told[kind] += int(on.sum()); told[kind + ' with a shop on the map'] += int(hit[on].sum()); have.append(key)
    total = 0
    for (i, j), v in out.items(): v['only'] = True; t = json.dumps(v, separators=(',', ':')); open(f'{site}/w/f_{i}_{j}.json', 'w').write(t); total += len(t)
    index['shops'] = sorted(set(have)); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':')); print(dict(told), 'in', len(index['shops']), 'squares,', len(out), 'files,', total // 1024, 'KB')


KINDS = """restaurant casual_eatery fast_food_restaurant coffee_shop cafe bar smoothie_juice_bar fashion_and_apparel_store food_and_beverage_store hardware_home_and_garden_store electronics_store laundry_service bank_or_credit_union
pharmacy_and_drug_store flowers_and_gifts_store convenience_store specialty_store personal_care_and_beauty_store second_hand_store arts_crafts_and_hobby_store books_music_and_video_store sporting_goods_store discount_store vehicle_parts_store
animal_and_pet_store department_store office_supply_store toys_and_games_store personal_or_beauty_service vision_or_eye_care_clinic warehouse_club_store""".split()


def places(work, release='2026-12-16.0', box=(-74.75, 40.35, -72.95, 41.45)):
    import pyarrow as pa, pyarrow.fs as fs, pyarrow.parquet as pq
    cert = os.environ.get('SSL_CERT_FILE') or os.environ.get('CURL_CA_BUNDLE'); s3 = fs.S3FileSystem(anonymous=True, region='us-west-2', **({'proxy_options': os.environ['HTTPS_PROXY']} if os.environ.get('HTTPS_PROXY') else {}), **({'tls_ca_file_path': cert} if cert else {})); W, S, E, N = box; out = []
    for f in s3.get_file_info(fs.FileSelector(f'overturemaps-us-west-2/release/{release}/theme=places/type=place/')):
        p = pq.ParquetFile(f.path, filesystem=s3); m = p.metadata; names = [m.row_group(0).column(i).path_in_schema for i in range(m.num_columns)]; at = [names.index('bbox.' + k) for k in ('xmin', 'xmax', 'ymin', 'ymax')]; hit = []
        for g in range(m.num_row_groups):
            x0, x1, y0, y1 = (m.row_group(g).column(i).statistics for i in at)
            if x0.min <= E and x1.max >= W and y0.min <= N and y1.max >= S: hit.append(g)
        if hit: t = p.read_row_groups(hit, columns=['bbox', 'confidence', 'basic_category']); b = t['bbox'].combine_chunks(); ll = np.c_[np.array(b.field('xmin')), np.array(b.field('ymin'))]; k = (ll[:, 0] > W) & (ll[:, 0] < E) & (ll[:, 1] > S) & (ll[:, 1] < N) & (np.array(t['confidence']) > .6) & np.isin(np.array([c or '' for c in t['basic_category'].to_pylist()]), KINDS); out.append(metres(ll[k]))
    out = np.concatenate(out); os.makedirs(work, exist_ok=True); np.save(f'{work}/places.npy', out.astype(np.float32)); print(len(out), 'shops')


def outlines(text, i, j):
    from fronts import houses   # tools/metro: the houses of a square in the order of blocks() in shapes.js
    boxes, shapes = houses(text); o = (i * CELL, j * CELL); rings = []
    for b in boxes: x, y, w, h, a = b[:5]; c, s = np.cos(a), np.sin(a); rings.append(shapely.Polygon([(x + u * w * c - v * h * s + o[0], y + u * w * s + v * h * c + o[1]) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    for s in shapes: rings.append(shapely.make_valid(shapely.Polygon(np.array(s) + o)) if len(s) > 2 else shapely.Point(np.array(s[0]) + o))
    return np.array(rings, object)


def more(work, site):
    spots = shapely.points(np.load(f'{work}/places.npy').astype(float)); tree = shapely.STRtree(spots); index = json.load(open(f'{site}/w/index.json')); cells = {tuple(map(int, k.split('_'))) for k in index['cells']}; have = set(index['shops']); told = collections.Counter(); files = {}
    for kind, side, tail in (('m', 6, ''), ('f', 12, 'f')):
        for f in sorted({(i // side, j // side) for i, j in cells}):
            name = f'{site}/{kind}/{f[0]}_{f[1]}.json'
            if not os.path.exists(name): continue
            for key, text in json.load(open(name)).items():
                if not isinstance(text, str) or '_' not in key: continue
                i, j = map(int, key.split('_'))
                if (i, j) not in cells or -13 <= i <= -2 and -5 <= j <= 5: continue
                rings = outlines(text, i, j)
                if not len(rings): continue
                at = f'{site}/w/f_{i // 6}_{j // 6}.json'; own = files.setdefault(at, json.load(open(at)) if os.path.exists(at) else {}); facts = np.frombuffer(zlib.decompress(base64.b64decode(own[key + tail]), -15), np.uint8).copy() if key + tail in own else np.zeros(len(rings), np.uint8)
                if len(facts) != len(rings): told['squares with other houses than pack knew, now with these alone'] += 1; facts = np.zeros(len(rings), np.uint8)   # the page leaves such a list aside
                a, _ = tree.query(rings, predicate='dwithin', distance=1.5); n = np.bincount(a, minlength=len(rings)); a, _ = tree.query(shapely.centroid(rings), predicate='dwithin', distance=50); near = np.bincount(a, minlength=len(rings)); size = shapely.area(rings); on = (n > 0) & (size > 60) & ((n > 1) | (near > 2)); new = on & (facts == 0); told[kind] += int((facts > 0).sum()); told[kind + ' new'] += int(new.sum())
                if new.any(): facts[new] = 4 | np.where(size[new] > 420, 3 | 2 << 3, 1 | 1 << 3); z = zlib.compressobj(9, zlib.DEFLATED, -15); own[key + tail] = base64.b64encode(z.compress(facts.tobytes()) + z.flush()).decode(); have.add(key)
    for at, own in files.items():
        if own: own['only'] = True; open(at, 'w').write(json.dumps(own, separators=(',', ':')))
    index['shops'] = sorted(have); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':')); print(dict(told), 'in', len(have), 'squares')


if __name__ == '__main__':
    if sys.argv[1] == 'fetch': fetch(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 40.)
    else: dict(pack=pack, places=places, more=more)[sys.argv[1]](*sys.argv[2:])
