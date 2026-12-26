"""Turn the timetables of the LIRR, Metro-North, PATH, NJ Transit and Amtrak into site/data/rail.json, in the same form as the subway's files.

usage: python3 tools/build_rail.py OUT_JSON OUTSIDE_JSON TRACKS_JSON LI=GTFS_DIR MN=GTFS_DIR PA=GTFS_DIR NJ=GTFS_DIR AM=GTFS_DIR

OUTSIDE_JSON gets the stops each kind of trip makes beyond the map, for tools/rail_riders.py. TRACKS_JSON holds OpenStreetMap's
railway lines (several files can be joined with commas), used where a timetable's own line cuts corners.

The map covers the whole metro area. A line that leaves it would be cut at the border, and trains that go further get one last stop named "~edge"
where they leave the map. Days are written out one by one, because these railroads change their timetables often.
"""
import collections
import csv
import datetime
import heapq
import json
import math
import os
import re
import statistics
import sys

out, outside_file, tracks_file = sys.argv[1:4]; systems = dict(a.split('=', 1) for a in sys.argv[4:])
xy = lambda lat, lon: ((lon + 73.95) * 84478, (lat - 40.73) * 111049)
WEST, EAST, SOUTH, NORTH, LAST_DAY = -121000, 184000, -146000, 145000, datetime.date(2027, 5, 15)
inside = lambda p: WEST < p[0] < EAST and SOUTH < p[1] < NORTH
secs = lambda t: sum(int(v) * m for v, m in zip(t.split(':'), (3600, 60, 1)))
NAMES = {'LI': 'LIRR', 'MN': 'MNR', 'PA': 'PATH', 'NJ': 'NJT', 'AM': 'Amtrak'}
RUN_FOR = {'NJ6': 'MNR', 'NJ14': 'MNR'}   # Port Jervis and Pascack Valley: Metro-North's lines west of the Hudson, which NJ Transit runs
LEFT_OUT = {'NJ': {'1', '17'}}   # the Atlantic City line and the River Line, which run outside the metro area
COLORS = {'LI': '#0F61A9', 'MN': '#0039A6', 'PA': '#2F6DB5', 'NJ': '#F07A1C', 'AM': '#00537E'}
TITLES = {'LI': 'Long Island Rail Road', 'MN': 'Metro-North Railroad', 'PA': 'PATH', 'NJ': 'NJ Transit', 'AM': 'Amtrak'}
ON_TRACKS = {'LI': {'LIRR'}, 'MN': {'Metro-North'}, 'PA': {'PATH'}, 'NJ': {'NJ Transit', 'Amtrak', 'Port Jervis Line', 'Pascack Valley Line'}, 'AM': {'Amtrak'}}
WAYS = {'LI': ('Eastbound', 'Towards the city'), 'MN': ('From Grand Central', 'To Grand Central'), 'PA': ('To New York', 'To New Jersey'), 'NJ': ('Towards the city', 'Away from the city'), 'AM': ('Northbound', 'Southbound')}
WAYS_ON = {'NJ4': ('Northbound', 'Southbound'), 'NJ13': ('Towards Penn Station', 'Away from Penn Station')}   # light rail
# Height of the platforms above the street in metres, from memory of the lines and only roughly right. Anything not listed is at street level.
HIGH = {'Harlem-125 St': 9, 'Woodside': 8, 'Nostrand Avenue': 9, 'Jamaica': 8, 'Hollis': 6, 'Queens Village': 7, 'Bellerose': 7, 'Floral Park': 7, 'St. Albans': 8, 'Locust Manor': 7, 'Laurelton': 8, 'Rosedale': 8, 'Valley Stream': 8, 'Lynbrook': 8,
        'Rockville Centre': 8, 'Baldwin': 8, 'Freeport': 8, 'Merrick': 8, 'Bellmore': 8, 'Wantagh': 8, 'Seaford': 8, 'Massapequa': 8, 'Massapequa Park': 8, 'Amityville': 8, 'Copiague': 8, 'Lindenhurst': 8, 'Flushing Main Street': 8, 'Auburndale': 8, 'Mets-Willets Point': 4,
        'Forest Hills': 6, 'Kew Gardens': 4, 'Newark Penn Station': 8, 'PATH Harrison': 8, 'NJ38187': 10, 'Elizabeth': 7, 'North Elizabeth': 7, 'Linden': 6, 'Rahway': 7, 'NJT Newark Broad Street': 6, 'Metropark': 4, 'New Brunswick': 7}
# Places between stations where the track changes height: (lat, lon, metres).
WEST_OF_HUDSON = [(40.7612, -74.0758, 10), (40.7720, -74.0420, 0), (40.7540, -74.0950, 6)]   # Secaucus and the mouth of the Hudson tunnels
HELL_GATE = [(40.7440, -73.9310, 0), (40.7455, -73.9180, 8), (40.7690, -73.9080, 24), (40.7823, -73.9218, 41), (40.7950, -73.9190, 22), (40.8080, -73.8990, 3), (40.7310, -74.1210, 8), (40.7440, -74.0990, 7)]
BENDS = {'MN': [(40.7855, -73.9527, 0), (40.7895, -73.9498, 9), (40.8105, -73.9345, 11), (40.8150, -73.9310, 6)], 'LI': [(40.7440, -73.9310, 0), (40.7455, -73.9180, 8), (40.6800, -73.9640, 0), (40.6790, -73.9560, 9), (40.6775, -73.9300, 9), (40.6765, -73.9230, 0)], 'PA': [], 'NJ': WEST_OF_HUDSON, 'AM': WEST_OF_HUDSON + HELL_GATE}

STAFF_ONLY = re.compile(r'Yard$|Facility$|^Boland')   # stops for railroad workers

nodes, nidx, heights, stations, shapes, patterns, tracks, routes, profiles, services = [], {}, [], [], [], [], [], {}, [], collections.defaultdict(lambda: collections.defaultdict(list))
dates = collections.defaultdict(list)


def node(p, key):
    if key not in nidx:
        nidx[key] = len(nodes); nodes.append(p); heights.append([])
    return nidx[key]


def cut(points):
    """The longest stretch of a line inside the map, with its ends exactly on the border."""
    best, run = [], []
    def border(a, b):
        t = 1
        for i, lo, hi in ((0, WEST, EAST), (1, SOUTH, NORTH)):
            for lim in (lo, hi):
                if (a[i] - lim) * (b[i] - lim) < 0: t = min(t, (lim - a[i]) / (b[i] - a[i]))
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for i, p in enumerate(points):
        if inside(p):
            if not run and i: run.append((border(p, points[i - 1]), True))
            run.append((p, False))
        elif run:
            run.append((border(points[i - 1], p), True)); best = max(best, run, key=len); run = []
    return max(best, run, key=len)


class Rails:
    """OpenStreetMap's tracks of one railroad, to follow where the timetable's line is too coarse."""

    def __init__(self, name):
        self.next, self.grid, self.found = collections.defaultdict(dict), collections.defaultdict(list), {}
        for t in TRACKS:
            if not name & set(t['systems']): continue
            pts = [xy(la, lo) for lo, la in t['line']]; fine = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                n = max(1, math.ceil(math.dist(a, b) / 40)); fine += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n)] + [b]
            for a, b in zip(fine, fine[1:]): d = math.dist(a, b); self.next[a][b] = self.next[b][a] = d
        for p in self.next: self.grid[int(p[0] // 100), int(p[1] // 100)].append(p)
        for p in [p for p in self.next if len(self.next[p]) == 1]:   # small gaps between mapped pieces
            for d, q in self.near(p, 60)[1:]: self.next[p].setdefault(q, d + 30); self.next[q].setdefault(p, d + 30)

    def near(self, p, most):
        c, r = (int(p[0] // 100), int(p[1] // 100)), math.ceil(most / 100)
        return sorted((math.dist(p, q), q) for i in range(-r, r + 1) for j in range(-r, r + 1) for q in self.grid.get((c[0] + i, c[1] + j), []) if math.dist(p, q) < most)

    def follow(self, a, b, longest, reach=60):
        """Shortest way along the tracks from a to b, the same in both directions."""
        if b < a: way = self.follow(b, a, longest, reach); return way and way[::-1]
        if (a, b) in self.found: return self.found[a, b]
        ends = {q: d for d, q in self.near(b, reach)}; heap = [(d * 3, q, None) for d, q in self.near(a, reach)]; heapq.heapify(heap); came, best = {}, None
        while heap:
            d, p, last = heapq.heappop(heap)
            if p in came: continue
            came[p] = last
            if d > longest: break
            if p in ends: best = p; break
            for q, w in self.next[p].items():
                if q not in came: heapq.heappush(heap, (d + w, q, p))
        way = []
        while best: way.append(best); best = came[best]
        way = simplify([p for p in way[::-1] if math.dist(p, a) > 70 and math.dist(p, b) > 70]) if way else None
        self.found[a, b] = way; return way

    def through(self, stops):
        """A line along the tracks from stop to stop, or nothing if the tracks don't join them."""
        res = []
        for a, b in zip(stops, stops[1:]):
            way = self.follow(a, b, math.dist(a, b) * 2.5 + 1000, 60 if self.near(a, 60) and self.near(b, 60) else 200)
            if not way: return None
            res += way if not res or res[-1] != way[0] else way[1:]
        return res

    def refine(self, line):
        """A line with the stretches that leave the tracks replaced by the tracks."""
        on = [i for i, p in enumerate(line) if i in (0, len(line) - 1) or self.near(p, 45)]; res = [line[0]]
        for i, j in zip(on, on[1:]):
            part = line[i:j + 1]; long = sum(math.dist(a, b) for a, b in zip(part, part[1:])); mid = [((a[0] * (4 - k) + b[0] * k) / 4, (a[1] * (4 - k) + b[1] * k) / 4) for a, b in zip(part, part[1:]) for k in (1, 2, 3)]
            way = self.follow(line[i], line[j], long * 1.7 + 200) if long > 150 and any(not self.near(p, 45) for p in mid) else None
            res += (way if way is not None else part[1:-1]) + [line[j]]
        return res


def simplify(p, by=2.5):
    if len(p) < 3: return p
    (ax, ay), (bx, by_) = p[0], p[-1]; L = math.dist(p[0], p[-1]) or 1; far = [abs((bx - ax) * (y - ay) - (by_ - ay) * (x - ax)) / L for x, y in p]; i = max(range(len(p)), key=far.__getitem__)
    return simplify(p[:i + 1], by)[:-1] + simplify(p[i:], by) if far[i] > by else [p[0], p[-1]]


PLAIN = {'HOHOKUS': 'Ho-Ho-Kus', 'MIDDLETOWN NY': 'Middletown', 'MIDDLETOWN NJ': 'Middletown', 'SECAUCUS LOWER LEVEL': 'Secaucus Junction', 'SECAUCUS UPPER LEVEL': 'Secaucus Junction', 'NEW YORK PENN STATION': 'Penn Station',
         'PENN STATION LIGHT RAIL ARRIVAL': 'Newark Penn Station', 'PENN STATION LIGHT RAIL DEPARTURE': 'Newark Penn Station', 'NEWARK PENN STATION': 'Newark Penn Station', 'NEWARK BROAD ST': 'Newark Broad Street', 'BROAD STREET LIGHT RAIL STATION': 'Newark Broad Street',
         'MSU': 'Montclair State University', 'TRENTON TRANSIT CENTER': 'Trenton', 'HOBOKEN TERMINAL LIGHT RAIL STATION': 'Hoboken', 'NEWARK AIRPORT RAILROAD STATION': 'Newark Airport', 'PRINCETON JCT.': 'Princeton Junction', 'JERSEY AVE.': 'Jersey Avenue', 'BERGENLINE AVE': 'Bergenline Avenue',
         'LIBERTY STATE PARK-RIDE LIGHT RAIL STA': 'Liberty State Park', 'WAYNE/ROUTE 23 TRANSIT CENTER [RR]': 'Wayne-Route 23', 'NJPAC/CENTRE STREET LIGHT RAIL STATION': 'NJPAC-Centre Street', 'MLK DRIVE LIGHT RAIL STATION': 'MLK Drive', 'PORT IMPERIAL HBLR STATION': 'Port Imperial', 'CONVENT': 'Convent Station'}


def tidy(name):
    """NJ Transit writes station names in capitals, and some names come with more than a rider would say."""
    if name in PLAIN: return PLAIN[name]
    name = re.sub(r' (LIGHT RAIL )?(STATION|STA)$', '', name) if name.isupper() or name.endswith('STATION') and name[:1].isdigit() else name
    return re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda m: m[0].capitalize(), name.lower()).replace('1St', '1st').replace('2Nd', '2nd').replace('Th ', 'th ') if name.isupper() else name


def off_line(p, line):
    """How far a point is from a line."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L)) if L else 0; best = min(best, math.hypot(ax + t * dx - p[0], ay + t * dy - p[1]))
    return best


def amtrak(name):
    """Amtrak's station names, matched to what the other railroads call the same places."""
    name = re.sub(r' Amtrak( Station)?$', '', name); return {'Ny Moynihan Train Hall At Penn Station': 'Penn Station', 'Newark': 'Newark Penn Station', 'Newark Liberty International Airport': 'Newark Airport'}.get(name, name)


def ink(color):
    """Black or white, whichever reads better on a line's colour."""
    r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4)); return '1B1C1E' if r * .3 + g * .59 + b * .11 > 165 else 'FFFFFF'


def plausible(gaps, pos):
    """A few timetable rows give the same minute to stops miles apart: take the missing time from the longest gap beside them."""
    for i, g in enumerate(gaps):
        need = round((pos[i + 1] - pos[i]) / 36)   # no faster than 80 mph
        beside = [j for j in (i - 1, i + 1) if 0 <= j < len(gaps)]
        if g < need and beside: j = max(beside, key=gaps.__getitem__); take = min(need - g, max(0, gaps[j] - round((pos[j + 1] - pos[j]) / 36))); gaps[i] += take; gaps[j] -= take
    return tuple(gaps)


TRACKS = [t for f in tracks_file.split(',') for t in json.load(open(f))['tracks']]


def share(stations):
    """Stations with one name in one place, such as Penn Station, are one place to a rider: they get the number of the first."""
    for i, s in enumerate(stations): s['complex'] = next((o['complex'] for o in stations[:i] if o['name'] == s['name'] and s['name'] != '~edge' and math.dist((o['x'], o['y']), (s['x'], s['y'])) < 500), i)


def snap(pts, cum, stops):
    """Distance along the line for each stop, never going backwards."""
    best = None
    for px, py in stops:
        cand = []
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L)) if L else 0
            cand.append((math.hypot(ax + t * dx - px, ay + t * dy - py), cum[i] + t * (cum[i + 1] - cum[i])))
        m = min(cand)[0]; cand = [c for c in cand if c[0] < m + 80]; cur = []
        for d, at in cand:
            if best is None: cur.append((d, at, None)); continue
            prev = [b for b in best if b[1] < at + .1]
            if prev: p = min(prev, key=lambda b: b[0]); cur.append((p[0] + d, at, p))
        if not cur: return None, 1e9
        best = cur
    n = min(best, key=lambda b: b[0]); worst, res = n[0], []
    while n: res.append(n[1]); n = n[2]
    return res[::-1], worst / len(stops)


for system, folder in systems.items():
    rows = lambda f: csv.DictReader(open(os.path.join(folder, f), encoding='utf-8-sig')) if os.path.exists(os.path.join(folder, f)) else []
    info = {r['route_id']: r for r in rows('routes.txt') if r['route_id'] not in LEFT_OUT.get(system, ()) and r.get('route_type', '2') in ('0', '1', '2')}; parent = {r['stop_id']: r.get('parent_station') or r['stop_id'] for r in rows('stops.txt')}
    place = {r['stop_id']: (r['stop_name'].strip(), xy(float(r['stop_lat']), float(r['stop_lon']))) for r in rows('stops.txt')}
    if system == 'NJ': place = {s: (tidy(n), p) for s, (n, p) in place.items()}
    if system == 'AM': place = {s: (amtrak(n), p) for s, (n, p) in place.items()}; place['STS'] = ('New Haven-State St', place['STS'][1]); place['EWR'] = (place['EWR'][0], xy(40.704415, -74.190717))   # its own point is at the terminals, not at the station
    if system == 'PA': place = {s: ({'Newark': 'Newark Penn Station'}.get(n, n), p) for s, (n, p) in place.items()}; one = {}; parent = {s: one.setdefault(place[s][0], s) for s in parent}   # each platform is listed as its own station
    kept = {r['trip_id'] for r in rows('trips.txt') if r['route_id'] in info}
    times = collections.defaultdict(list)
    for r in rows('stop_times.txt'):
        if r['arrival_time'] and r['trip_id'] in kept: times[r['trip_id']].append((int(r['stop_sequence']), parent[r['stop_id']], secs(r['arrival_time']), secs(r['departure_time'])))
    # NJ Transit draws a line for every train, so trains with the same stops share the first one.
    shape_of, first_with = {}, {}
    for r in rows('trips.txt'):
        if r['trip_id'] in kept: shape_of[r['trip_id']] = first_with.setdefault((r['route_id'], tuple(s[1] for s in sorted(times[r['trip_id']]))), r['shape_id']) if system == 'NJ' else r['shape_id']
    calls = {t: [s[1] for s in sorted(v)] for t, v in times.items()}
    if system == 'AM':   # a few trains come without a line, so they borrow one from a train that makes all the same stops
        ways = collections.defaultdict(list)
        for r in rows('trips.txt'):
            if r['shape_id']: ways[r['direction_id']].append((calls[r['trip_id']], r['shape_id']))
        for r in rows('trips.txt'):
            if not r['shape_id']: near = [s for s in calls[r['trip_id']] if inside(place[s][1])]; shape_of[r['trip_id']] = next((v for c, v in ways[r['direction_id']] if [s for s in c if s in near] == near and (len(near) == len(calls[r['trip_id']]) or not inside(place[c[0]][1]) or not inside(place[c[-1]][1]))), '')
    on_line = {v: calls[t] for t, v in shape_of.items() if t in calls}
    raw, drawn = collections.defaultdict(list), set(shape_of.values())
    for r in rows('shapes.txt'):
        if r['shape_id'] in drawn: raw[r['shape_id']].append((int(r['shape_pt_sequence']), round(float(r['shape_pt_lat']), 5), round(float(r['shape_pt_lon']), 5)))
    # Which days each service runs: from the weekly calendar where there is one, then the exceptions.
    runs = collections.defaultdict(set)
    for r in rows('calendar.txt'):
        d, end = (datetime.datetime.strptime(r[k], '%Y%m%d').date() for k in ('start_date', 'end_date'))
        while d <= min(end, LAST_DAY):
            if r[('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')[d.weekday()]] == '1': runs[r['service_id']].add(d)
            d += datetime.timedelta(1)
    for r in rows('calendar_dates.txt'):
        d = datetime.datetime.strptime(r['date'], '%Y%m%d').date(); (runs[r['service_id']].add if r['exception_type'] == '1' else runs[r['service_id']].discard)(d)
    used = {r['service_id'] for r in rows('trips.txt') if r['trip_id'] in kept}; days = sorted(set().union(*(v for s, v in runs.items() if s in used))); first = days[0]
    # Part of a timetable can end before the rest (NJ Transit's trains before its light rail), so the end is the last day with a normal number of trips.
    trips_of = collections.Counter(r['service_id'] for r in rows('trips.txt') if r['trip_id'] in kept); total = {d: sum(trips_of[k] for k in used if d in runs[k]) for d in days}
    final = max(d for d in days if total[d] >= .9 * statistics.median(total[e] for e in days if e.weekday() == d.weekday()))
    lines, rails, since = {}, Rails(ON_TRACKS[system]), datetime.date(2026, 12, 21)
    redrawn = [0, 0]   # lines far off the tracks: still wrong, and drawn again from stop to stop
    for sid, pts in raw.items():
        ll = [q[1:] for q in sorted(pts)]; ll = [p for i, p in enumerate(ll) if not i or p != ll[i - 1]]; at = {xy(*p): p for p in ll}; whole = rails.refine([xy(*p) for p in ll])
        if system in ('NJ', 'AM'):
            stops = [place[k][1] for k in on_line[sid] if inside(place[k][1])]; near = lambda p: min(range(len(whole)), key=lambda i: math.dist(whole[i], p)); a, b = near(stops[0]), near(stops[-1])
            if a > b: stops.reverse(); a, b = b, a
            if any(off_line(p, whole) > 200 for p in stops) or system == 'NJ' and any(not rails.near(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), 300) for p, q in zip(whole, whole[1:])):
                way = rails.through(stops); redrawn[bool(way)] += 1
                if way: whole = (whole[:a] if a else []) + way + (whole[b + 1:] if b < len(whole) - 1 else [])
        line = cut(whole)
        if len(line) < 2: continue
        ids = [node(p, (system, at.get(p, (round(p[0]), round(p[1]))))) for p, _ in line]; P = [p for p, _ in line]; cum = [0]
        for a, b in zip(P, P[1:]): cum.append(cum[-1] + math.dist(a, b))
        lines[sid] = (ids, P, cum, line[0][1], line[-1][1]); L = cum[-1]
        lines[sid + '-back'] = (ids[::-1], P[::-1], [L - v for v in cum[::-1]], line[-1][1], line[0][1])   # PATH uses one line for both directions
    sidx, shi, pidx, fidx = {}, {}, {}, {}
    def station(s, edge=None):
        k = edge or s
        if k not in sidx:
            sidx[k] = len(stations); name, p = place[s] if not edge else ('~edge', edge)
            stations.append(dict(id=system + (s if not edge else f'~{len(stations)}'), name=name, x=p[0], y=p[1], h=0 if edge else HIGH.get(f'{system}{s}', HIGH.get(f'{NAMES[system]} {name}', HIGH.get(name, 0))), routes=set(), ways=WAYS[system]))
        return sidx[k]
    trips, off, lost = collections.defaultdict(set), 0, 0
    for t in rows('trips.txt'):
        if t['trip_id'] not in kept: continue
        on = runs.get(t['service_id'])
        shape = shape_of[t['trip_id']] + ('-back' if system == 'PA' and t['direction_id'] == '1' else '')
        if not on or shape not in lines: lost += 1; continue
        ids, P, cum, open_start, open_end = lines[shape]; st = [s for s in sorted(times[t['trip_id']]) if not STAFF_ONLY.search(place[s[1]][0])]; keep = [i for i, s in enumerate(st) if inside(place[s[1]][1])]
        if not keep or len(st) < 2: continue
        if system == 'AM':   # some of Amtrak's lines are drawn the other way round
            ends = [min(range(len(P)), key=lambda i: math.dist(P[i], place[st[j][1]][1])) for j in (keep[0], keep[-1])]
            if ends[0] > ends[1]: shape += '-back'; ids, P, cum, open_start, open_end = lines[shape]
        a, b = keep[0], keep[-1]; route = system + t['route_id']; head = place[st[-1][1]][0] + (' via Hoboken' if t['route_id'] == 'ATW' else '') if system == 'PA' else re.sub(' Union (Station|Passenger Terminal)$', '', place[st[-1][1]][0]) if system in ('NJ', 'AM') else t['trip_headsign'] or place[st[-1][1]][0]; k = (route, shape, int(t['direction_id'] or 0), head, tuple(s[1] for s in st[a:b + 1]), a > 0, b < len(st) - 1)
        if k not in pidx:
            pos, err = snap(P, cum, [place[s][1] for s in k[4]])
            if pos is None: raise SystemExit(f'cannot place stops of {t["trip_id"]}: {[place[s][0] for s in k[4]]}')
            if err > off: off = err
            stops = [station(s) for s in k[4]]
            if k[5] and open_start and pos[0] > 50: stops, pos = [station(None, P[0])] + stops, [0] + pos
            if k[6] and open_end and pos[-1] < cum[-1] - 50: stops, pos = stops + [station(None, P[-1])], pos + [cum[-1]]
            if len(stops) < 2: pidx[k] = None
            else:
                pidx[k] = len(patterns); patterns.append(dict(route=route, sid=(system, shape), dir=k[2], head=head, stops=stops, pos=pos, trips=0, outside=[[place[s[1]][0] for s in st[:a]], [place[s[1]][0] for s in st[b + 1:]]]))
                if (system, shape) not in shi: shi[system, shape] = len(shapes); shapes.append((f'{system}{shape}', ids))
                patterns[-1]['shape'] = shi[system, shape]
                for s in stops: stations[s]['routes'].add(route)
        if pidx[k] is None: continue
        p = patterns[pidx[k]]; clock = [(s[2] + s[3]) / 2 for s in st[a:b + 1]]
        # Crossing the border: share the time to the first or last stop outside by straight-line distance.
        if stations[p['stops'][0]]['name'] == '~edge':
            near, far = p['pos'][1], math.dist(place[st[a - 1][1]][1], place[st[a][1]][1]); clock = [clock[0] - (clock[0] - st[a - 1][3]) * min(1, near / max(far, near, 1))] + clock
        if stations[p['stops'][-1]]['name'] == '~edge':
            near, far = p['pos'][-1] - p['pos'][-2], math.dist(place[st[b][1]][1], place[st[b + 1][1]][1]); clock = clock + [clock[-1] + (st[b + 1][2] - clock[-1]) * min(1, near / max(far, near, 1))]
        t0 = round(clock[0]); key = (pidx[k], plausible([max(20, round(y - x)) for x, y in zip(clock, clock[1:])], p['pos']), t0); trips[key] |= on
    # Trips that run on the same days form one service. After the published timetable ends, repeat its last ordinary week.
    names = {}
    for (p, gaps, t0), on in trips.items():
        s = names.setdefault(frozenset(on), f'{system}{len(names)}'); f = (p, gaps)
        if f not in fidx: fidx[f] = len(profiles); profiles.append([p, list(gaps)])
        services[s][fidx[f]].append(t0); patterns[p]['trips'] += len(on)
    for on, s in names.items():
        d = max(first, since)
        while d <= LAST_DAY:
            like = d
            while like > final: like -= datetime.timedelta(7)
            if like in on: dates[d.strftime('%Y%m%d')].append(s)
            d += datetime.timedelta(1)
    for r, v in info.items():
        if system == 'AM': v['route_color'] = v['route_text_color'] = ''   # Amtrak gives every train the same pale blue, which can't be seen on the map
        routes[system + r] = dict(color='#' + (v.get('route_color') or COLORS[system][1:]), text='#' + (v.get('route_text_color') or ink(v.get('route_color') or COLORS[system][1:])), name=v['route_long_name'] or v.get('route_short_name'), system=RUN_FOR.get(system + r, NAMES[system]))
    routes[NAMES[system]] = dict(color=COLORS[system], text='#FFFFFF', name=TITLES[system], system=NAMES[system])
    # Track pieces, split where the set of branches changes.
    use = collections.defaultdict(set)
    for p in patterns:
        if p['sid'][0] != system: continue
        l, cum = lines[p['sid'][1]][0], lines[p['sid'][1]][2]
        for i in range(len(l) - 1):
            if cum[i + 1] > p['pos'][0] - 1 and cum[i] < p['pos'][-1] + 1: use[min(l[i], l[i + 1]), max(l[i], l[i + 1])].add(p['route'])
    kind, adj, done = {e: tuple(sorted(r)) for e, r in use.items()}, collections.defaultdict(list), set()
    for e in use: adj[e[0]].append(e); adj[e[1]].append(e)
    for n in [n for n in adj if len(adj[n]) != 2 or kind[adj[n][0]] != kind[adj[n][1]]] + list(adj):
        for e in adj[n]:
            if e in done: continue
            line, k, m = [n], kind[e], n
            while True:
                done.add(e); m = e[0] if e[1] == m else e[1]; line.append(m); nxt = [f for f in adj[m] if f not in done]
                if len(adj[m]) != 2 or not nxt or kind[nxt[0]] != k: break
                e = nxt[0]
            tracks.append([2, ','.join(k), line])
    # Heights: level at stations and bends, sloping between them.
    seen = set()
    for p in patterns:
        if p['sid'][0] != system or p['sid'] in seen: continue
        seen.add(p['sid']); ids, P, cum = lines[p['sid'][1]][:3]; ctrl = []
        for (nm, q), h in [((s['name'], (s['x'], s['y'])), s['h']) for s in stations if s['id'].startswith(system) and s['name'] != '~edge'] + [(('', xy(la, lo)), h) for la, lo, h in BENDS[system]]:
            (d,), e = snap(P, cum, [q])
            if e < 160: ctrl.append((d, h))
        ctrl.sort(); j = 0
        for n, d in zip(ids, cum):
            while j < len(ctrl) and ctrl[j][0] < d: j += 1
            if not ctrl: h = 0
            elif j == 0: h = ctrl[0][1]
            elif j == len(ctrl): h = ctrl[-1][1]
            else:
                (d0, h0), (d1, h1) = ctrl[j - 1], ctrl[j]; r = min(300, (d1 - d0) / 2 + .1); t = max(0, min(1, (d - (d0 + d1) / 2 + r) / (2 * r))); h = h0 + (h1 - h0) * t * t * (3 - 2 * t)
            heights[n].append(h)
    print(f'{system}: {len(lines)} lines, {len(names)} sets of days, {redrawn[1]} lines redrawn along the tracks and {redrawn[0]} not, {sum(len(v) for s in names.values() for v in services[s].values())} trips, {lost} left out, stops within {off:.0f} m of the track, timetable {first} to {final}')

for s in stations: s['ways'] = WAYS_ON.get(min(s['routes'], default=''), s['ways'])
share(stations)
data = dict(routes=routes, stations=[[s['id'], s['name'], round(s['x'] * 10), round(s['y'] * 10), round(s['h'] * 10), s['complex'], sorted(s['routes']), *s['ways']] for i, s in enumerate(stations)],
            nodes=[v for (x, y), h in zip(nodes, heights) for v in (round(x * 10), round(y * 10), round(sum(h) / len(h) * 10) if h else 0)], shapes=shapes, tracks=tracks,
            patterns=[[p['route'], p['shape'], p['dir'], p['head'], p['stops'], [round(d * 10) for d in p['pos']], [2] * (len(p['stops']) - 1)] for p in patterns],
            profiles=profiles, services={s: [[k, sorted(v)] for k, v in d.items()] for s, d in services.items()}, dates=dates)
json.dump(data, open(out, 'w'), separators=(',', ':')); json.dump([p['outside'] for p in patterns], open(outside_file, 'w'))
print(f'{len(stations)} stations, {len(nodes)} points, {len(patterns)} patterns, {len(profiles)} timings, {os.path.getsize(out) // 1024} KB')
