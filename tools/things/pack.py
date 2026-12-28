"""Packs what stands in the street: hydrants, litter baskets, bus shelters, kiosks, benches, subway stairs, newsstands, and whatever else is handed in.

    pack.py RAW EXTRA site/data          needs numpy and shapely; EXTRA may be - for none

RAW holds, from data.cityofnewyork.us (https://data.cityofnewyork.us/resource/ID.geojson?$limit=600000): 5bgh-vtsn hydrants, 8znf-7b2c litter baskets, t4f2-8md7 bus
shelters, s4kf-3yrf LinkNYC kiosks, esmy-s8q5 benches, w9zq-xm8b newsstands, inkn-q76z streets with their names, and the roadbeds rb0..rb5 (i36f-5ih7, see curbs.py); from
data.ny.gov (.../resource/ID.json) i9wp-a4ja subway entrances and 39hk-dx4f stations; and gtfs_bx, _b, _m, _q, _si, _busco.zip, the MTA's bus timetables, for the
exact place of a bus stop. What is missing is downloaded to $THINGS (a folder for our own copies, by default RAW itself), which also keeps curbs.pkl.
EXTRA is a JSON list of [kind, x, y, angle, variant] in map metres and radians, made by us: lamps, signals, parked cars, mailboxes.

Writes site/data/o/{i // 3}_{j // 3}.json = {"i_j": records} for squares of 2000 m, each the base64 of deflated records of 8 bytes, sorted by kind:
    kind (its place in site/js/thing-shapes.js), variant, x, y (16 bits each, 65536 = 2000 m), angle (256 = a full turn, 0 = the front faces east, growing towards north), 0
stored byte by byte (every record's first byte, then every record's second ...), which makes the files a sixth smaller; and the list `o` of those squares in site/data/index.json. The variant of a signal (kinds 1 and 2) is made here: 128 for one of the crossing's two streets, plus
0 to 127 for when its turn begins. Of a basket it is the make, of a bench 1 = no back, of a subway entrance the colour of its lines. A car's is 0 and left to the page,
which picks the paint by where the car stands.

Measured: where these things are. Worked out here: which way they face (from the nearest curb, along the street the record names) and how far from the curb they stand
when the record puts them in the road. Which way subway stairs run is a guess: along the curb, down towards the middle of the station.
"""
import base64, collections, glob, json, math, os, pickle, re, sys, urllib.request, zipfile, zlib
import numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from curbs import KX, KY, LAT0, LON0, features, roads
RAW, EXTRA, SITE = sys.argv[1:4]; OWN = os.environ.get('THINGS', RAW); CELL = 2000
LAMP, SIGNAL, POST, HYDRANT, BASKET, SHELTER, KIOSK, BENCH, MAILBOX, SEDAN, SUV, VAN, TRUCK, TAXI, ENTRANCE, NEWSSTAND = range(16)


def have(name, url):
    for d in (RAW, OWN):
        if os.path.exists(f'{d}/{name}'): return f'{d}/{name}'
    urllib.request.urlretrieve(url, f'{OWN}/{name}'); return f'{OWN}/{name}'
city = lambda i: [(f['geometry']['coordinates'], f['properties']) for f in features(have(i + '.geojson', f'https://data.cityofnewyork.us/resource/{i}.geojson?$limit=600000')) if f['geometry']]
state = lambda i: json.load(open(have(i + '.json', f'https://data.ny.gov/resource/{i}.json?$limit=50000')))
xy = lambda lon, lat: ((float(lon) - LON0) * KX, (float(lat) - LAT0) * KY)

if not os.path.exists(OWN + '/curbs.pkl'): pickle.dump(roads(RAW), open(OWN + '/curbs.pkl', 'wb'))
ROADS = pickle.load(open(OWN + '/curbs.pkl', 'rb')); ROADS = ROADS[shapely.area(ROADS) > 5]; TREE = shapely.STRtree(ROADS)


def edges(p, reach=45):
    """The curbs near a place: both ends of each straight piece, and the way out of the road there."""
    near = ROADS[TREE.query(shapely.Point(p).buffer(reach))]
    if not len(near): return None
    road = shapely.union_all(near); shapely.prepare(road); a, b = [], []
    for line in shapely.get_parts(shapely.boundary(road)): q = shapely.get_coordinates(line); a.append(q[:-1]); b.append(q[1:])
    a, b = np.concatenate(a), np.concatenate(b); long = np.hypot(*(b - a).T); a, b, long = a[long > .05], b[long > .05], long[long > .05]
    t = (b - a) / long[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); mid = (a + b) / 2 + n * .15; n[shapely.contains_xy(road, *mid.T)] *= -1; return a, b, t, n


def beside(p, axis=None, reach=45):
    """The nearest place on a curb, and the way from there to the sidewalk; with `axis`, an angle, only curbs that run about that way."""
    e = edges(p, reach)
    if e is None: return None
    a, b, t, n = e
    if axis is not None:
        ok = np.abs(t @ (math.cos(axis), math.sin(axis))) > math.cos(math.radians(24))
        if ok.any(): a, b, t, n = a[ok], b[ok], t[ok], n[ok]
    s = np.clip(((p - a) * t).sum(1), 0, np.hypot(*(b - a).T)); c = a + t * s[:, None]; i = np.argmin(np.hypot(*(c - p).T)); return c[i], n[i]


# --- names of streets, to know which of two curbs at a corner is meant
WORDS = {'STREET': 'ST', 'AVENUE': 'AV', 'AVE': 'AV', 'ROAD': 'RD', 'BOULEVARD': 'BLVD', 'PLACE': 'PL', 'PARKWAY': 'PKWY', 'DRIVE': 'DR', 'EAST': 'E', 'WEST': 'W', 'NORTH': 'N', 'SOUTH': 'S', 'EXPRESSWAY': 'EXPY', 'TURNPIKE': 'TPKE', 'HIGHWAY': 'HWY', 'LANE': 'LN', 'COURT': 'CT', 'TERRACE': 'TER', 'FT': 'FORT', 'SQUARE': 'SQ'}
plain = lambda s: ' '.join(WORDS.get(w, w) for w in re.sub(r'(\d)(ST|ND|RD|TH)\b', r'\1', re.sub(r'[^A-Z0-9 ]', ' ', (s or '').upper())).split())
named = collections.defaultdict(list)
for shape, about in city('inkn-q76z'):
    for line in shape:
        q = [xy(*c[:2]) for c in line]
        for name in {plain(about.get('full_street_name')), plain(about.get('stname_label'))}: named[name].append(q)
lines = {k: (shapely.linestrings, v) for k, v in named.items()}; found = {}


def axis(name, p, reach=60):
    """Which way the street of that name runs near a place."""
    name = plain(name)
    if name not in named: return None
    if name not in found: g = [shapely.LineString(q) for q in named[name]]; found[name] = (g, shapely.STRtree(g))
    g, tree = found[name]; i = tree.nearest(shapely.Point(p)); line = g[i]
    if line.distance(shapely.Point(p)) > reach: return None
    s = line.project(shapely.Point(p)); a, b = line.interpolate(max(0, s - 8)), line.interpolate(min(line.length, s + 8)); return math.atan2(b.y - a.y, b.x - a.x)


out, told = [], collections.Counter()      # [kind, x, y, angle, variant]
turn = lambda v: math.atan2(v[1], v[0])


def stand(kind, p, name=None, back=.6, most=3.5, variant=0, away=False, along=0., lateral=False, reach=12.):
    """Put a thing beside its curb, at least `back` metres from it and, if it is closer than `reach`, at most `most`; its front faces the road, or the other way if `away`."""
    p = np.array(p, float); near = beside(p, axis(name, p) if name else None)
    if near is None: told[kind, 'no road near'] += 1; return None
    c, n = near; d = float((p - c) @ n); far = np.hypot(*(p - c))
    if far < reach: side = p - c - n * d; q = c + side * (1 if np.hypot(*side) < 6 else 0) + n * min(max(d, back), most); told[kind, 'moved over 1 m'] += np.hypot(*(q - p)) > 1
    else: q = p; n = (p - c) / far if not lateral else n; told[kind, 'far from a road'] += 1
    t = np.array([-n[1], n[0]]); q = q + t * along; i = TREE.query(shapely.Point(q), 'intersects')
    if len(i): told[kind, 'in the road, left out'] += 1; return None
    if lateral: return q, n, t
    out.append((kind, q[0], q[1], turn(n if away else -n), variant)); return q


for (lon, lat), _ in city('5bgh-vtsn'): stand(HYDRANT, xy(lon, lat), back=.55)
MAKE = lambda s: 1 if re.search('High-end|Compactor|Citi Bin', s or '') else 2 if re.search('Better Bin', s or '') else 0
for (lon, lat), a in city('8znf-7b2c'):
    if 'Compactor' not in (a.get('baskettype') or ''): stand(BASKET, xy(lon, lat), back=.60, most=.95, reach=3. if 'Parks' in (a.get('baskettype') or '') else 18., variant=MAKE(a.get('baskettype')))   # the list has most of them at the corner of the building
stops = {}
for b in ('bx', 'b', 'm', 'q', 'si', 'busco'):
    with zipfile.ZipFile(have(f'gtfs_{b}.zip', f'https://rrgtfsfeeds.s3.amazonaws.com/gtfs_{b}.zip')) as z:
        for row in z.read('stops.txt').decode('utf-8-sig').splitlines()[1:]:
            m = re.match(r'(\d+),.*?,\s*(-?\d+\.\d+),\s*(-?\d+\.\d+)', row)
            if m: stops[m[1]] = xy(m[3], m[2])
used = collections.Counter()
for (lon, lat), a in city('t4f2-8md7'):
    p = xy(lon, lat); q = stops.get(a.get('busstopid')); told['shelter', 'bus stop known'] += q is not None and math.dist(p, q) < 60
    if q and math.dist(p, q) < 60: p = q
    k = tuple(np.round(p)); stand(SHELTER, p, a.get('on_street'), back=1.35, most=1.35, variant=(len(out) * 37) % 256, along=5.4 * used[k] - 3.); used[k] += 1      # the stop's sign stands at its front end
for (lon, lat), a in city('s4kf-3yrf'):
    if a.get('planned_kiosk_type', '').lower() == 'link1.0': stand(KIOSK, xy(lon, lat), back=.85, variant=(len(out) * 37) % 256)
for (lon, lat), a in city('esmy-s8q5'):
    make = a.get('asset_subtype') or ''; p = xy(lon, lat); k = ('bench', *np.round(p))
    if make != 'LEANING BAR' and used[k] < 4: stand(BENCH, p, a.get('on_street'), back=.75, variant=int('BACKLESS' in make), along=2.5 * used[k]); used[k] += 1
for (lon, lat), a in city('w9zq-xm8b'): stand(NEWSSTAND, xy(lon, lat), a.get('street_on'), back=1.45, most=1.6, away=True, variant=(len(out) * 37) % 256)   # they sell to the sidewalk and show posters to the road

COLOUR = {**dict.fromkeys('123', 0), **dict.fromkeys('456', 1), '7': 2, **dict.fromkeys('ACE', 3), **dict.fromkeys('BDFM', 4), 'G': 5, **dict.fromkeys('NQRW', 6), **dict.fromkeys('JZ', 7), 'L': 8, 'S': 8}
below = {s['station_id'] for s in state('39hk-dx4f') if s['structure'] == 'Subway'}; doors = [e for e in state('i9wp-a4ja') if e.get('entrance_longitude')]; middle = collections.defaultdict(list)
for e in doors: middle[e['station_id']].append(xy(e['entrance_longitude'], e['entrance_latitude']))
for e in doors:
    if e['entrance_type'] != 'Stair' or e['station_id'] not in below: continue
    p = xy(e['entrance_longitude'], e['entrance_latitude']); spot = stand(ENTRANCE, p, back=1.65, most=4, lateral=True)
    if not spot: continue
    q, n, t = spot; down = t if (np.mean(middle[e['station_id']], 0) - q) @ t > 0 else -t; q = q - down * 2.3; ends = [q + down * s for s in (0, 2.3, 4.8)]
    if any(len(TREE.query(shapely.Point(v), 'intersects')) for v in ends): q = q + down * 2.3 - down * 0; down = -down; ends = [q, q + down * 4.8]
    if any(len(TREE.query(shapely.Point(v), 'intersects')) for v in ends): told[ENTRANCE, 'in the road, left out'] += 1; continue
    out.append((ENTRANCE, q[0], q[1], turn(-down), COLOUR.get((e.get('daytime_routes') or 'S').split()[0][0], 8)))
own = len(out)

if EXTRA != '-':
    keep = np.array([v[1:3] for v in out if v[0] in (HYDRANT, SHELTER)]); gap = np.array([5.5 if v[0] == HYDRANT else 9 for v in out if v[0] in (HYDRANT, SHELTER)]); near = shapely.STRtree(shapely.points(keep)); more = [v for v in json.load(open(EXTRA)) if len(v) >= 5]
    cars = [i for i, v in enumerate(more) if SEDAN <= v[0] <= TAXI]; at = shapely.points([more[i][1:3] for i in cars]) if cars else []; a, b = near.query(at, 'dwithin', 9.0) if cars else ([], []); drop = {cars[i] for i, j in zip(a, b) if math.dist(more[cars[i]][1:3], keep[j]) < gap[j]}   # nobody parks at a hydrant or a bus stop
    told['cars', 'left out at hydrants and bus stops'] = len(drop); out += [tuple(v[:5]) for i, v in enumerate(more) if i not in drop]
kind, x, y, angle, variant = (np.array(v) for v in zip(*out)); kind = kind.astype(int); variant = variant.astype(int) % 256

# Signals: which of a crossing's two streets, and when its turn begins (a wave that runs down the avenues at 11 m/s).
s = np.flatnonzero((kind == SIGNAL) | (kind == POST))
if len(s):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    pts = shapely.points(x[s], y[s]); a, b = shapely.STRtree(pts).query(pts, 'dwithin', 34.); _, group = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (len(s), len(s)))); AV = math.radians(60.76)
    for g in np.split(np.argsort(group, kind='stable'), np.cumsum(np.bincount(group))[:-1]):
        i = s[g]; off = (angle[i] - AV + math.pi / 4) % (math.pi / 2) - math.pi / 4; first = angle[i[np.argmin(np.abs(off))]]; way = np.abs(np.sin(angle[i] - first)) > .7071; way ^= abs(math.sin(first - AV)) > .7071
        start = int((-(x[i].mean() * math.cos(AV) + y[i].mean() * math.sin(AV)) / 726) % 1 * 128); variant[i] = way * 128 + start
variant[(kind >= SEDAN) & (kind <= TAXI)] = 0
i, j = np.floor(x / CELL).astype(int), np.floor(y / CELL).astype(int); rec = np.zeros(len(x), [('kind', 'u1'), ('variant', 'u1'), ('x', '<u2'), ('y', '<u2'), ('angle', 'u1'), ('spare', 'u1')])
rec['kind'], rec['variant'] = kind, variant; rec['x'], rec['y'] = ((v / CELL - w) * 65536 // 4 * 4 + 2 for v, w in ((x, i), (y, j))); rec['angle'] = np.round(angle / (2 * math.pi) * 256).astype(int) % 256   # to 12 cm, which makes the files a tenth smaller
os.makedirs(SITE + '/o', exist_ok=True); files = collections.defaultdict(dict)
for f in glob.glob(SITE + '/o/*.json'): os.remove(f)
order = np.lexsort((rec['y'], rec['x'] >> 11, kind, j, i)); cells = {}
for k in np.split(order, np.flatnonzero(np.diff(i[order] * 100000 + j[order])) + 1):
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9); a, b = int(i[k[0]]), int(j[k[0]]); files[f'{a // 3}_{b // 3}'][f'{a}_{b}'] = base64.b64encode(c.compress(np.frombuffer(rec[k].tobytes(), 'u1').reshape(-1, 8).T.tobytes()) + c.flush()).decode()
size = 0
for name, v in files.items():
    text = json.dumps(v, separators=(',', ':')); size += len(text); open(f'{SITE}/o/{name}.json', 'w').write(text)
index = json.load(open(SITE + '/index.json')); index['o'] = sorted(k for v in files.values() for k in v); json.dump(index, open(SITE + '/index.json', 'w'), separators=(',', ':'))
for k, n in sorted(collections.Counter(kind.tolist()).items()): print(f'kind {k:2}: {n:6}', {b: v for (a, b), v in told.items() if a == k and v})
print({k: v for k, v in told.items() if isinstance(k[0], str)}); print(own, 'from public records,', len(x) - own, 'made by us;', len(files), 'files,', round(size / 1e6, 2), 'MB')
