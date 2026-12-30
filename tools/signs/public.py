"""Public buildings say what they are: the official name of a school, library, fire house, police station, city hospital, courthouse, museum or post office over its door,
and the name of a church, synagogue or mosque that the map draws one by one (the name its entry in icons.json carries: from landmark lists or from memory, not checked against a register).

usage: python3 tools/signs/public.py site/data            reads d/, s/, icons.json and tools/signs/public_list.json, writes site/data/public.json and takes out of s/ the shop signs that named such a building
       python3 tools/signs/public.py --fetch              renews tools/signs/public_list.json from the city's Facilities Database (NYC Open Data, set ji82-xba5)
       python3 tools/signs/public.py --list               prints what each sign will say

Run it after everything that changes d/, s/ or icons.json (after tools/signs/move.py); safe to run again. Needs numpy and shapely.

Real: the name (the city's list, shortened by the rules in `said`), the kind of building, the building it is on (the list's place, at most 30 m away).
Made up: which wall and where on it (the middle of its longest street wall), the height, the size, the typeface, the tablet behind the words, the door, the lamps and the flag.
site/js/public.js draws it.
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../icons', HERE + '/../windows', HERE + '/..']
LIST = HERE + '/public_list.json'
KINDS = ['school', 'library', 'fire', 'police', 'hospital', 'court', 'museum', 'post', 'worship', 'stage', 'home']   # the order public.js knows
TYPES = {'ELEMENTARY SCHOOL - PUBLIC': 0, 'HIGH SCHOOL - PUBLIC': 0, 'JUNIOR HIGH-INTERMEDIATE-MIDDLE SCHOOL - PUBLIC': 0, 'K-8 SCHOOL - PUBLIC': 0, 'SECONDARY SCHOOL - PUBLIC': 0, 'K-12 ALL GRADES SCHOOL - PUBLIC': 0,
         'PUBLIC LIBRARY': 1, 'FIREHOUSE': 2, 'POLICE STATION': 3, 'HOSPITAL': 4, 'COURTHOUSE': 5, 'MUSEUM': 6, 'PUBLIC MUSEUMS AND SITES': 6}
CELL, SHOP = 2000, 3.2   # metres: a square of the data; half the room a shop's sign is given along a wall
# Where people look most: the skylines' feet, the squares, the downtowns. A sign's rank is its distance to the nearest of them.
SEEN = [(40.7580, -73.9855), (40.7536, -73.9832), (40.7411, -73.9897), (40.7359, -73.9911), (40.7681, -73.9819), (40.7033, -74.0170), (40.7128, -74.0060), (40.7308, -73.9973), (40.7505, -73.9934), (40.7527, -73.9772),
        (40.7794, -73.9632), (40.7870, -73.9754), (40.8075, -73.9626), (40.8090, -73.9482), (40.7180, -73.9960), (40.7265, -73.9815), (40.6928, -73.9903), (40.7033, -73.9881), (40.7170, -73.9570), (40.6782, -73.9700),
        (40.7447, -73.9485), (40.7498, -73.8700), (40.7590, -73.8300), (40.8296, -73.9262), (40.8160, -73.9170), (40.8620, -73.8900), (40.6437, -74.0736)]
ALREADY = ('GUGGENHEIM', 'MODERN ART', 'BROOKLYN MUSEUM', 'METROPOLITAN MUSEUM', 'NATURAL HISTORY', 'WHITNEY', 'INTREPID')   # written or drawn by other files


def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049


def nth(n): n = int(n); return f"{n}{'TH' if 10 <= n % 100 <= 20 else {1: 'ST', 2: 'ND', 3: 'RD'}.get(n % 10, 'TH')}"


def said(name, kind, boro):
    """What the sign says, and a smaller second line or ''. None: this entry gets no sign."""
    t = re.sub(r'\s+', ' ', name.upper().replace('–', '-')).strip().replace('ADLEPHI', 'ADELPHI')   # the city's list has a slip there
    if kind == 0:
        t = re.sub(r'\b(P\.S\.|I\.S\.|J\.H\.S\.|M\.S\.|P\.S\./I\.S\.|P\.S\./M\.S\.) ?[KMQXR]?0*(\d+)[KMQXR]?\b', r'\1 \2', t); t = re.split(r' ?[:(]| - ', t)[0].strip(' -,')
        if 'HOME INSTRUCTION' in t or len(t) < 4: return None
        return (t if len(t) <= 44 else t[:44].rsplit(' ', 1)[0]), ''
    if kind == 1:
        t = re.split(r' ?[(/,]', t)[0].strip(); t = t if re.search(r'LIBRARY|CENTER|HISTORY', t) else t + ' LIBRARY'
        return t, {'QUEENS': 'QUEENS PUBLIC LIBRARY', 'BROOKLYN': 'BROOKLYN PUBLIC LIBRARY'}.get(boro, 'THE NEW YORK PUBLIC LIBRARY')
    if kind == 2:
        if 'PRECINCT' in t or not re.search(r'ENGINE|LADDER|RESCUE|SQUAD', t): return None
        units = [u.strip() for u in re.split(r'[/,]', t) if re.match(r' *(ENGINE|LADDER|RESCUE|SQUAD|MARINE) \d+ *$', u)]
        return ('   '.join(units[:3]), 'FIRE DEPARTMENT  CITY OF NEW YORK') if units else None
    if kind == 3:
        m = re.search(r'\b(\d+)(ST|ND|RD|TH)? (POLICE )?PRECI?NCT', t)
        if 'ENG' in t and 'NYPD' not in t or 'FUTURE' in t or 'JUVENILE' in t: return None
        if m: return nth(m.group(1)) + ' PRECINCT', 'POLICE DEPARTMENT  CITY OF NEW YORK'
        m = re.search(r'(MIDTO?WN (NORTH|SOUTH)|CENTRAL PARK)', t); return (m.group(1).replace('MIDTWN', 'MIDTOWN') + ' PRECINCT', 'POLICE DEPARTMENT  CITY OF NEW YORK') if m else None
    if kind == 4: return t.replace(' & ', ' AND '), ''
    if kind == 5:
        if '/' in t or 'PLOTS' in t or 'BOROUGH HALL' in t: return None
        return re.split(r' ?\(', t)[0].strip(), ''
    if kind == 7: return 'UNITED STATES POST OFFICE', t
    if 'MUSEUM' not in t or re.search(r'INC\.|FOUNDATION|ASSOCIATION|FRIENDS|CORP', t) or any(a in t for a in ALREADY): return None
    return re.split(r' ?[(,]| - | AT THE ', t)[0].strip().replace(' & ', ' AND '), ''


def fetch():
    import urllib.parse, urllib.request
    q = "factype in(" + ','.join(f"'{t}'" for t in TYPES) + ")"; url = 'https://data.cityofnewyork.us/resource/ji82-xba5.json?' + urllib.parse.urlencode({'$select': 'facname,factype,boro,latitude,longitude,bin,optype', '$where': q, '$limit': 9000, '$order': 'bin,facname'})
    rows = json.load(urllib.request.urlopen(url, timeout=120)); out = []
    for r in rows:
        k = TYPES[r['factype']]
        if 'latitude' not in r or not 40.4 < float(r['latitude']) < 41 or k == 4 and r.get('optype') != 'Public': continue   # hospitals: only the city's own
        out.append([r['facname'], k, round(float(r['latitude']), 5), round(float(r['longitude']), 5), r.get('boro', ''), int(float(r.get('bin', 0) or 0))])
    post = json.load(urllib.request.urlopen('https://data.cityofnewyork.us/resource/bdha-6eqy.json?$limit=2000', timeout=120))   # the city's list of post offices, set bdha-6eqy
    for r in post: lon, lat = r['the_geom']['coordinates']; out.append([r['name'], 7, round(lat, 5), round(lon, 5), '', int(float(r.get('bin', 0) or 0))])
    json.dump(dict(source="NYC Facilities Database (Department of City Planning), NYC Open Data set ji82-xba5, and for kind 7 the city's list of post offices, set bdha-6eqy: name, kind (see KINDS in public.py), latitude, longitude, borough, building number", list=out), open(LIST, 'w'), separators=(',', ':'), ensure_ascii=False); print(len(out), 'facilities')


def squares(site):
    """Ordinary houses: for each the outline of its largest roof, which of its walls stand on a street, and its height."""
    from facts import zigzag
    from tight import unpack
    out = []
    for f in sorted(glob.glob(f'{site}/d/*.json')):
        for key, v in json.load(open(f)).items():
            b = np.frombuffer(unpack(v), np.uint8); B, R, C, S, F, T, _ = np.frombuffer(b[:28].tobytes(), '<u4').astype(int); at = 28; o = np.array(list(map(int, key.split('_')))) * CELL
            def one(n): nonlocal at; at += n; return b[at - n:at]
            def two(n): lo = one(n).astype(np.int64); return lo | one(n).astype(np.int64) << 8
            roofs, *_ = (one(B) for _ in range(5)); n, top = two(R), two(R); one(R); d = np.stack([zigzag(two(C)), zigzag(two(C))], 1); edge = np.repeat(one(-(-C // 4)), 4)[:C] >> np.tile([0, 2, 4, 6], -(-C // 4))[:C] & 3   # as houses() in tools/windows/facts.py
            first = np.r_[0, np.cumsum(n)[:-1]]; of = np.repeat(np.arange(B), roofs); lead = np.r_[0, np.cumsum(roofs)[:-1]]; four = first[n == 4]; d[four + 3] -= d[four + 1]; start = np.cumsum(d[first[lead]], 0); step = d.copy()
            begin = start[of] + np.where(np.isin(np.arange(R), lead)[:, None], 0, d[first]); step[first] = 0; run = np.cumsum(step, 0); roof = np.repeat(np.arange(R), n); p = run - run[first][roof] + begin[roof]
            after = np.arange(C) + 1; after[first + n - 1] = first; q = p[after]; area = np.bincount(roof, p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1], R) / 2; high = np.zeros(B); np.maximum.at(high, of, top); main = np.lexsort((-np.abs(area), of))[lead]
            for i, r in enumerate(main):
                if n[r] > 2: out.append((p[first[r]:first[r] + n[r]] / 10 + o, edge[first[r]:first[r] + n[r]] == 3, high[i] / 10))
    return out


def on_house(ring, street, x, y, want=None):
    """The longest street wall of an ordinary house: (one end, other end, where it looks) or None. `want`: degrees from east; then the wall that looks most that way, if one looks within 50 degrees of it."""
    q = np.roll(ring, -1, 0); d = q - ring; long = np.hypot(*d.T); ok = street & (long >= 5)
    if not ok.any(): ok = long >= 6
    if not ok.any(): return None
    # walls in one line count as one: add up neighbours that turn less than 8 degrees
    a = np.arctan2(d[:, 1], d[:, 0]); best = None
    out = 1 if ((ring[:, 0] * q[:, 1] - q[:, 0] * ring[:, 1]).sum() > 0) else -1
    for i in np.flatnonzero(ok):
        j, k, total = i, i, long[i]
        while ok[(k + 1) % len(ring)] and (k + 1) % len(ring) != i and abs((a[(k + 1) % len(ring)] - a[i] + np.pi) % (2 * np.pi) - np.pi) < .14: k += 1; total += long[k % len(ring)]
        mid = (ring[i] + q[k % len(ring)]) / 2; score = total - .15 * math.hypot(mid[0] - x, mid[1] - y)
        if want is not None: c = math.cos(math.atan2(-d[i, 0] * out, d[i, 1] * out) - math.radians(want)); score = score * .2 + 200 * c if c > .64 else score - 1000
        if best is None or score > best[0]: best = (score, ring[i], q[k % len(ring)], total)
    _, p0, p1, total = best; t = (p1 - p0) / max(np.hypot(*(p1 - p0)), 1e-6); sign = 1 if ((ring[:, 0] * q[:, 1] - q[:, 0] * ring[:, 1]).sum() > 0) else -1; nrm = np.array([t[1], -t[0]]) * sign   # outwards: to the right of a ring that runs against the clock
    return p0, p1, math.degrees(math.atan2(nrm[1], nrm[0])) % 360


WORSHIP = r'Church(?!ill)|Cathedral|Synagogue|Temple|Chapel|Mosque|Basilica|Meeting House|Shul|Masjid|Tabernacle'
NOT = r'(Church|Chapel|Cathedral|Temple) (Street|Avenue|Parkway|Place|Court)|Hotel|Hospital|School|Tower|Building|Apartments|Terminal|Theat|Library|Academy|College|Residence|Ferry|Square|Park\b|Hall\b|House\b(?<!Meeting House)|Rectory|Convent|Parish|Center|Centre|Enclave|^St\. (Regis|Albans)$|^Church with '


HOME = re.compile(r"\b(Apartments?|Towers?|Houses?|Court|Arms|Gardens|Terrace|Manor|Village|Condominiums?|Lofts|Residences?|Cooperative|Mews|Chambers|Dwellings|Homes)\b|^The \w")
NOT_HOME = re.compile(r"Hotel|Inn\b|Suites|Church(?!ill)|Chapel|Cathedral|Synagogue|Temple|Mosque|School|Academy|Hospital|Medical|Station|Terminal|Library|Museum|College|University|Cent(er|re)|Bank|Building|Courthouse|Court House|(Supreme|County|Criminal|Family|Civil|Federal|District|Municipal) Court|Hall\b|Theat|Opera|Stadium|Arena|Mall|Market|Garage|Office|Club|Factory|Warehouse|Exchange|Custom|Fire|Police|Prison|Jail|Pier|Armory|Institute|Foundation|Society|Company|Headquarters|Studios?\b|Tower$|Plaza|Dorm|Nursing|Clinic|Shelter|Department|Store|Park\b|^The (High Line|Shed|Vessel|Cloisters|Met|Frick|Battery|Oculus|Edge|Morgan|Spiral)\b", re.I)


def home(name):
    """The name of an apartment house or estate among the names of the drawn buildings (icons.json), or None. 'The Brevard (245 East 54th Street)' gives THE BREVARD, 'Baruch Houses (7)' BARUCH HOUSES.
    Names that are an address, that we made up ('House of 9 floors, Hoboken') or that say another use (hotel, church, offices) give None."""
    n = re.sub(r'\s*\(\d+\)$', '', name); n = re.split(r' \(|, ', n)[0].strip(); n = re.sub(r'\s+\d+[A-Z]?$', '', n)
    if re.match(r'\d', n) or re.match(r'(House|Building|Office building|Tower|Block|Hall|Loft)s? (of|near|on|at) ', n) or NOT_HOME.search(n) or not HOME.search(n) or not 5 <= len(n) <= 30: return None
    return n.upper()


def worship(name):
    """The name of a house of worship among the names of the drawn buildings (icons.json), or None. 'St. Brigid's Church (119 Avenue B)' gives ST. BRIGID'S CHURCH."""
    head = re.split(r' \(|, ', name)[0].strip()
    if re.match(r'\d|Church at|Synagogue at|Former ', head) or re.search(NOT, head) or not (re.search(WORSHIP, head) or re.match(r'(St\.|Saint) ', head)): return None
    return head.upper() if 5 < len(head) <= 44 else None


def on_drawn(b, styles, z, open_=None):
    """The same on a building that is drawn one by one: the longest wall at that height, with a bonus for standing far out and a large one for a wall with nothing built before it (a street, a square)."""
    from lettering import planes, runs
    best = None; reach = max(float(np.abs(p[:, :2]).max()) for s, p in b.faces)
    for a, d, n, parts in planes(b, styles):
        for u0, u1 in runs(parts, z):
            long = u1 - u0; score = min(long, 40) + 12 * d / max(reach, 1)
            if open_ is not None and long >= 5: t_ = np.array([-n[1], n[0]]); score += 30 * open_(n * (d + 9) + t_ * (u0 + u1) / 2 + (b.x, b.y))
            if long >= 5 and (best is None or score > best[0]): best = (score, a, d, n, u0, u1)
    if best is None: return None
    _, a, d, n, u0, u1 = best; t = np.array([-n[1], n[0]]); o = n * d + (b.x, b.y); return o + t * u0, o + t * u1, a % 360


def shops(site):
    """The signs of shops (site/data/s/): where they hang and what they say, so that a public door keeps clear of them, and what is needed to take one out again."""
    from move import signs
    from tight import unpack
    files = {f: json.load(open(f)) for f in glob.glob(f'{site}/s/*.json') if not f.endswith('index.json')}; all_ = [(f, k, signs(np.frombuffer(unpack(v), np.uint8))) for f, d in files.items() for k, v in d.items()]; at = []; text = []
    for f, k, s in all_: o = np.array(list(map(int, k.split('_')))) * CELL; z = s['rest'][0] * np.where(s['rest'][3] > 40, 2., .1); at.append(np.c_[s['x'] / 10 + o[0], s['y'] / 10 + o[1], z]); text += [t.decode('utf8', 'replace') for t in s['text']]
    return (np.concatenate(at) if at else np.zeros((0, 3))), text, files, all_


def without(files, all_, gone):
    """Writes the squares of shop signs again without those marked."""
    from move import packed
    start = 0; changed = set()
    for f, k, s in all_:
        c = slice(start, start + len(s['x'])); start = c.stop
        if gone[c].any(): files[f][k] = packed(s, ~gone[c]); changed.add(f)
    for f in changed: json.dump(files[f], open(f, 'w'), separators=(',', ':'))


# A shop sign that says what a public building is (they came from registers of businesses and got a shop front): the name over the door replaces it.
SAME = [r'\b(P\.?S\.?|I\.?S\.?|M\.?S\.?|J\.?H\.?S\.?) ?\d|SCHOOL|ACADEMY', r'LIBRARY', r'ENGINE|LADDER|FDNY|FIRE DEP', r'NYPD|PRECINCT|POLICE', r'HOSPITAL|MEDICAL CENTER|HEALTH', r'COURT', r'MUSEUM', r'POST OFFICE|USPS|POSTAL', r'CHURCH|CATHEDRAL|SYNAGOGUE|TEMPLE|CHAPEL|MOSQUE', r'THEAT|PLAYHOUSE|CINEMA|MUSIC HALL|OPERA|BALLROOM', r'$^']


def free(p0, p1, near, need):
    """A stretch of the wall without shop signs: its middle, measured from p0, and whether there is one. The stretch nearest to the wall's middle wins."""
    long = float(np.hypot(*(p1 - p0))); t = (p1 - p0) / max(long, 1e-6); u = sorted(float(v) for v in (near - p0) @ t if -SHOP < v < long + SHOP); edges = [0.] + u + [long]; best = None
    for a, b, first, last in zip(edges, edges[1:], [True] + [False] * len(u), [False] * len(u) + [True]):
        a, b = a + (0 if first else SHOP), b - (0 if last else SHOP)
        if b - a >= need:
            m = min(max(long / 2, a + need / 2), b - need / 2); gap = abs(m - long / 2)
            if best is None or gap < best[0]: best = (gap, m, b - a)
    return (best[1], best[2], True) if best else (long / 2, long, False)


def main(a):
    if a[:1] == ['--fetch']: return fetch()
    rows = json.load(open(LIST))['list']; say = []; seen = np.array([place(*s) for s in SEEN]); taken = set()
    for name, kind, lat, lon, boro, bin_ in rows:
        s = said(name, kind, boro)
        if s is None: continue
        x, y = place(lat, lon); say.append((float(np.hypot(seen[:, 0] - x, seen[:, 1] - y).min()), kind != 0, len(s[0]), x, y, kind, s[0], s[1], bin_))
    stages = HERE + '/stage_list.json'   # theatres and halls known by name (tools/signs/stages.py)
    wants = {}
    for name, kind, lat, lon, boro, bin_, *faces in (json.load(open(stages))['list'] if os.path.exists(stages) else []):
        x, y = place(lat, lon); wants.update({(round(x), round(y)): faces[0]} if faces and faces[0] >= 0 else {}); say.append((float(np.hypot(seen[:, 0] - x, seen[:, 1] - y).min()), True, len(name), x, y, kind, name, '', bin_))
    say.sort(); one = []
    for rank, _, _, x, y, kind, text, sub, bin_ in say:   # one sign per building and kind: schools that share a house are named by the nearest to the middle of things, then the shortest name
        key = (bin_ or (round(x / 30), round(y / 30)), kind)
        if key in taken: continue
        taken.add(key); one.append((rank, x, y, kind, text, sub))
    if a[:1] == ['--list']:
        for rank, x, y, kind, text, sub, *_ in one: print(f'{KINDS[kind]:9}{text}' + (f'  |  {sub}' if sub else ''))
        return print(len(one), 'signs of', len(rows), 'entries')
    import shapely
    import fronts_south
    site = a[0]; all_, _ = fronts_south.read(os.path.join(site, 'icons.json')); styles = fronts_south.STYLES; hulls = np.array([shapely.MultiPoint(np.vstack([p[:, :2] for s, p in b.faces]) + (b.x, b.y)).convex_hull for b in all_], object); drawn = shapely.STRtree(hulls)
    hung, texts, files, packs = shops(site); low = hung[:, 2] < 7; spots = shapely.points(hung[:, :2]); hangs = shapely.STRtree(spots) if len(hung) else None; high = 0; gone = np.zeros(len(hung), bool)
    known = json.load(open(os.path.join(site, 'lettering.json')))['list'] if os.path.exists(os.path.join(site, 'lettering.json')) else []   # words that tools/signs/lettering.py puts on well-known buildings
    houses = squares(site); rings = np.array([shapely.Polygon(r) for r, _, _ in houses], object); tree = shapely.STRtree(rings); out = []; lost = 0; marks = []
    def open_(p): q = shapely.Point(p); return not len(tree.query(q, predicate='intersects')) and not any(shapely.intersects(hulls[k], q) for k in drawn.query(q, predicate='intersects') if hulls[k].area < 40000)
    for k, b in enumerate(all_):
        w = worship(b.name)
        if w: one.append((float(np.hypot(seen[:, 0] - b.x, seen[:, 1] - b.y).min()), b.x, b.y, 8, w, '', k))
    homes = {}   # an estate of many houses says its name once, on the house nearest to where people look
    for k, b in enumerate(all_):
        h = None if worship(b.name) else home(b.name)
        if h: r = (float(np.hypot(seen[:, 0] - b.x, seen[:, 1] - b.y).min()), b.x, b.y, 10, h, '', k); homes[h] = min(homes.get(h, r), r)
    one += homes.values()
    one.sort(key=lambda r: r[0])
    for rank, x, y, kind, text, sub, *which in one:
        pt = shapely.Point(x, y); z = 4.7 if kind == 2 else 4.5 if kind == 9 else 3.9 if kind == 10 else 3.7; got = None; drawn_one = False
        i = which or drawn.query(pt, predicate='dwithin', distance=4.); shape = None
        if len(i):
            k = min(i, key=lambda k: shapely.distance(hulls[k], pt) - (2 if shapely.contains(hulls[k], pt) else 0)); got = on_drawn(all_[k], styles, z, open_); shape = hulls[k]; drawn_one = True
        else:
            i = tree.query_nearest(pt, max_distance=30, all_matches=False)
            if len(i) and houses[i[0]][2] >= z + 1.2: got = on_house(houses[i[0]][0], houses[i[0]][1], x, y, wants.get((round(x), round(y))) if kind == 9 else None); shape = rings[i[0]]
        if got is None: lost += 1; continue
        p0, p1, turn = got; need = 7. if kind in (2, 9) else 5.5; own = [j for j in (hangs.query(shape, predicate='dwithin', distance=3.) if hangs is not None else []) if not gone[j] and re.search(SAME[kind], texts[j].upper())]; gone[own] = True
        j = hangs.query(shapely.LineString([p0, p1]), predicate='dwithin', distance=2.5) if hangs is not None else []; near = hung[[q for q in j if low[q] and not gone[q]]][:, :2] if len(j) else np.zeros((0, 2))
        u, long, clear = free(p0, p1, near, need); (X, Y) = p0 + (p1 - p0) * u / max(float(np.hypot(*(p1 - p0))), 1e-6)
        if not clear: z = 5.6; high += 1   # shops all along the wall: the name goes above their signs, without a door of its own
        if any(math.hypot(X - mx, Y - my) < 9 for mx, my in marks): lost += 1; continue
        if any(math.hypot(X - r[0], Y - r[1]) < 60 and (re.search(SAME[kind], r[10].upper()) or kind == 10 and text.removeprefix('THE ') in r[10].upper()) for r in known): lost += 1; continue   # its name is cut into its front already   # two kinds in one house share a door: the first keeps it
        if kind == 9 and len(i) and shape is not None and got is not None and drawn_one: z += .01   # a drawn building has an entrance of its own (ground-floors.js): public.js then draws no doors under the marquee
        marks.append((X, Y)); row = [round(X, 1), round(Y, 1), z, round(turn) % 360, round(min(long - 1.5, 16), 1), kind, text]
        if sub: row.append(sub)
        out.append(row)
    if gone.any(): without(files, packs, gone)
    about = 'Names of public buildings over their doors, from the NYC Facilities Database (tools/signs/public.py): [x, y, metres above the ground (5 and more: above shop signs, no door is drawn), where the wall looks in degrees from east, room in metres, kind (' + ', '.join(KINDS) + '), name, smaller second line]. Sorted from the most seen places outwards. Wall, height and size are made up.'
    json.dump(dict(about=about, list=out), open(os.path.join(site, 'public.json'), 'w'), separators=(',', ':'), ensure_ascii=False); print(int(gone.sum()), 'shop signs that named a public building taken out of s/;', len(out), 'public buildings named,', high, 'of them above shops, without a door;', lost, 'without a wall or named already')


if __name__ == '__main__': main(sys.argv[1:])
