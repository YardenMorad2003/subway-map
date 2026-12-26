"""Turn the MTA's static GTFS timetable into site/data/network.json and timetable.json.

usage: python3 tools/build_network.py GTFS_DIR STRUCTURE_JSON OUT_DIR
STRUCTURE_JSON maps a GTFS stop id to its structure (Elevated, Subway, ...).
"""
import collections, csv, json, math, os, sys

gtfs, structure_path, out = sys.argv[1:4]
KX, KY, LON0, LAT0 = 84478, 111049, -73.95, 40.73
xy = lambda lat, lon: ((lon - LON0) * KX, (lat - LAT0) * KY)
rows = lambda f: csv.DictReader(open(os.path.join(gtfs, f), encoding='utf-8-sig'))
secs = lambda t: sum(int(v) * m for v, m in zip(t.split(':'), (3600, 60, 1)))

structure = json.load(open(structure_path))
if isinstance(structure, dict) and 'stops' in structure: structure = structure['stops']
def level(stop):
    s = structure.get(stop) or 'Subway'
    s = (s.get('structure') if isinstance(s, dict) else s).lower()
    base = {'elevated': 9, 'viaduct': 9, 'embankment': 5, 'open cut': 0, 'at grade': 0}.get(s, 0)
    return {'F22': 24, 'F23': 12, '116': 15}.get(stop, base)

side = lambda stop, d: structure[stop].get(d) or '' if isinstance(structure.get(stop), dict) else ''

# --- stations -------------------------------------------------------------
stations, sidx, parent = [], {}, {}
for r in rows('stops.txt'):
    if r['location_type'] == '1':
        sidx[r['stop_id']] = len(stations)
        x, y = xy(float(r['stop_lat']), float(r['stop_lon']))
        stations.append(dict(id=r['stop_id'], name=r['stop_name'], x=x, y=y, h=level(r['stop_id']), routes=set()))
    else:
        parent[r['stop_id']] = r['parent_station']
group = list(range(len(stations)))
def find(i):
    while group[i] != i: i = group[i]
    return i
for r in rows('transfers.txt'):
    a, b = sidx.get(r['from_stop_id']), sidx.get(r['to_stop_id'])
    if a is not None and b is not None: group[find(a)] = find(b)

# --- shapes as lists of shared nodes ---------------------------------------
raw = collections.defaultdict(list)
for r in rows('shapes.txt'): raw[r['shape_id']].append((int(r['shape_pt_sequence']), r['shape_pt_lat'], r['shape_pt_lon']))
nodes, nidx, shapes = [], {}, {}
for sid, pts in raw.items():
    line = []
    for _, la, lo in sorted(pts):
        k = (round(float(la), 5), round(float(lo), 5))
        if k not in nidx: nidx[k] = len(nodes); nodes.append(xy(*k))
        if not line or line[-1] != nidx[k]: line.append(nidx[k])
    shapes[sid] = line
edge = lambda a, b: (a, b) if a < b else (b, a)
dist = lambda a, b: math.hypot(nodes[a][0] - nodes[b][0], nodes[a][1] - nodes[b][1])
cum = {}
for sid, l in shapes.items():
    c = [0]
    for a, b in zip(l, l[1:]): c.append(c[-1] + dist(a, b))
    cum[sid] = c

def snap(sid, stops):
    """Distance along the shape for each stop, never going backwards."""
    l, c, res, start = shapes[sid], cum[sid], [], 0
    # candidates per stop, then a small dynamic programme for an increasing sequence
    best = None
    for s in stops:
        px, py = stations[s]['x'], stations[s]['y']; cand = []
        for i in range(len(l) - 1):
            ax, ay = nodes[l[i]]; bx, by = nodes[l[i + 1]]
            dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L)) if L else 0
            d = math.hypot(ax + t * dx - px, ay + t * dy - py)
            cand.append((d, c[i] + t * (c[i + 1] - c[i]), i))
        m = min(cand)[0]; cand = [q for q in cand if q[0] < m + 60]
        cur = []
        for d, at, i in cand:
            if best is None: cur.append((d, at, i, None)); continue
            prev = [b for b in best if b[1] < at + .1]
            if prev:
                p = min(prev, key=lambda b: b[0]); cur.append((p[0] + d, at, i, p))
        if not cur: raise SystemExit(f'cannot place {stations[s]["name"]} on {sid}')
        best = cur
    n = min(best, key=lambda b: b[0]); worst = n[0]
    while n: res.append((n[1], n[2])); n = n[3]
    return res[::-1], worst / len(stops)

# --- trips -> patterns -> timing profiles ----------------------------------
trips = {r['trip_id']: r for r in rows('trips.txt')}
times = collections.defaultdict(list)
for r in rows('stop_times.txt'):
    times[r['trip_id']].append((int(r['stop_sequence']), sidx[parent.get(r['stop_id'], r['stop_id'])], secs(r['arrival_time']), secs(r['departure_time'])))
patterns, pidx, profiles, fidx = [], {}, [], {}
table = {s: collections.defaultdict(list) for s in ('Weekday', 'Saturday', 'Sunday')}
off = 0
for tid, t in trips.items():
    st = sorted(times[tid])
    stops = tuple(s[1] for s in st)
    k = (t['route_id'], t['shape_id'], int(t['direction_id']), t['trip_headsign'], stops)
    if k not in pidx:
        pidx[k] = len(patterns)
        pos, err = snap(t['shape_id'], stops); off = max(off, err)
        patterns.append(dict(route=k[0], shape=k[1], dir=k[2], head=k[3], stops=stops, pos=pos))
        for s in stops: stations[s]['routes'].add(k[0])
    t0 = st[0][3]
    prof = (pidx[k], tuple(round((s[2] + s[3]) / 2) - t0 for s in st))
    if prof not in fidx: fidx[prof] = len(profiles); profiles.append(prof)
    table[t['service_id']][fidx[prof]].append(t0)
# A route belongs to a station only if it calls there at least 10 times on some kind of day.
calls = collections.Counter()
for day, groups in table.items():
    for pr, ts in groups.items():
        for s in set(patterns[profiles[pr][0]]['stops']): calls[s, patterns[profiles[pr][0]]['route'], day] += len(ts)
for i, s in enumerate(stations):
    s['routes'] = {r for r in s['routes'] if max(calls[i, r, d] for d in table) >= 10} or s['routes']
print('patterns', len(patterns), 'profiles', len(profiles), 'nodes', len(nodes), 'worst mean stop offset m', round(off, 1))

# --- which stations sit on which piece of track ------------------------------
on_edge = collections.defaultdict(set)
for p in patterns:
    l = shapes[p['shape']]
    for s, (d, i) in zip(p['stops'], p['pos']): on_edge[edge(l[i], l[i + 1])].add(s)

def along(p, i):
    """Edges from stop i to stop i+1 and the stations passed on the way."""
    l = shapes[p['shape']]; a, b = p['pos'][i][1], p['pos'][i + 1][1]
    es = [edge(l[j], l[j + 1]) for j in range(a, b + 1)]
    ends = {p['stops'][i], p['stops'][i + 1]}
    names = {stations[s]['name'] for s in ends}
    return es, {s for e in es for s in on_edge[e]} - ends, names

express = set()
for p in patterns:
    if p['route'] in 'JZ': continue                      # J/Z skip stops on ordinary local track
    for i in range(len(p['stops']) - 1):
        es, passed, names = along(p, i)
        if any(stations[s]['name'] not in names for s in passed): express.update(es)
for p in patterns:
    p['lanes'] = []
    for i in range(len(p['stops']) - 1):
        es, passed, names = along(p, i)
        ex = p['route'] not in 'JZ' and any(stations[s]['name'] not in names for s in passed)
        p['lanes'].append(2 if ex or sum(e in express for e in es) < len(es) * .6 else 6)

# --- height of every node -----------------------------------------------------
RAMP = 140
hs = collections.defaultdict(list)
BRIDGES = [({'M18', 'M16'}, 42), ({'Q01', 'R30'}, 42), ({'D22', 'R30'}, 42), ({'Q01', 'R31'}, 42), ({'D22', 'D24'}, 42), ({'D22', 'R31'}, 42)]
seen = set()
for p in patterns:
    key = (p['shape'], p['stops'])
    if key in seen: continue
    seen.add(key)
    l, c = shapes[p['shape']], cum[p['shape']]
    ctrl = {}
    for i in range(len(l) - 1):
        for s in on_edge[edge(l[i], l[i + 1])]:
            ax, ay = nodes[l[i]]; bx, by = nodes[l[i + 1]]
            L = c[i + 1] - c[i]
            t = ((stations[s]['x'] - ax) * (bx - ax) + (stations[s]['y'] - ay) * (by - ay)) / (L * L) if L else 0
            ctrl[s] = (c[i] + max(0, min(1, t)) * L, stations[s]['h'])
    ctrl = sorted(ctrl.values())
    spans = [(p['pos'][i][0], p['pos'][i + 1][0], top) for i in range(len(p['stops']) - 1)
             for pair, top in BRIDGES if {stations[p['stops'][i]]['id'], stations[p['stops'][i + 1]]['id']} == pair]
    j = 0
    for n, d in zip(l, c):
        while j < len(ctrl) and ctrl[j][0] < d: j += 1
        if j == 0: h = ctrl[0][1]
        elif j == len(ctrl): h = ctrl[-1][1]
        else:
            (d0, h0), (d1, h1) = ctrl[j - 1], ctrl[j]; r = min(RAMP, (d1 - d0) / 2 - 1)
            t = max(0, min(1, (d - (d0 + d1) / 2 + r) / (2 * r))) if r > 0 else .5
            h = h0 + (h1 - h0) * t * t * (3 - 2 * t)
        for a, b, top in spans:
            if a < d < b: h = max(h, top * min(1, 1.5 * math.sin(math.pi * (d - a) / (b - a)) ** 1.5))
        hs[n].append(h)
height = [round(sum(hs[i]) / len(hs[i]) * 10) if hs[i] else 0 for i in range(len(nodes))]

# --- track pieces to draw: edges with the routes that use them -----------------
use = collections.defaultdict(set)
count = collections.Counter()
for pr, ts in table['Weekday'].items(): count[profiles[pr][0]] += len(ts)
for i, p in enumerate(patterns):
    if count[i] < 3 and p['route'] not in ('FX', 'Z'): continue        # ignore rare diversions
    l = shapes[p['shape']]
    for j in range(p['pos'][0][1], p['pos'][-1][1] + 1): use[edge(l[j], l[j + 1])].add(p['route'])
for i, p in enumerate(patterns):
    l = shapes[p['shape']]
    for j in range(p['pos'][0][1], p['pos'][-1][1] + 1):
        e = edge(l[j], l[j + 1])
        if e not in use: use[e].add(p['route'])
adj = collections.defaultdict(list)
kind = {e: (e in express, tuple(sorted(r))) for e, r in use.items()}
for e in use: adj[e[0]].append(e); adj[e[1]].append(e)
done, tracks = set(), []
def walk(n, e):
    line = [n]; k = kind[e]
    while True:
        done.add(e); n = e[0] if e[1] == n else e[1]; line.append(n)
        nxt = [f for f in adj[n] if f not in done]
        if len(adj[n]) != 2 or not nxt or kind[nxt[0]] != k: return line
        e = nxt[0]
starts = [n for n in adj if len(adj[n]) != 2 or kind[adj[n][0]] != kind[adj[n][1]]] + list(adj)
for n in starts:
    for e in adj[n]:
        if e not in done: tracks.append([4 if kind[e][0] else 2, ','.join(kind[e][1]), walk(n, e)])

names = sorted({p['shape'] for p in patterns}); shi = {s: i for i, s in enumerate(names)}
info = {r['route_id']: r for r in rows('routes.txt')}
net = dict(
    routes={k: dict(color='#' + v['route_color'], text='#' + (v['route_text_color'] or 'FFFFFF'), name=v['route_long_name']) for k, v in info.items()},
    stations=[[s['id'], s['name'], round(s['x'] * 10), round(s['y'] * 10), s['h'] * 10, find(i), sorted(s['routes']), side(s['id'], 'north'), side(s['id'], 'south')] for i, s in enumerate(stations)],
    nodes=[v for (x, y), h in zip(nodes, height) for v in (round(x * 10), round(y * 10), h)],
    shapes=[[n, shapes[n]] for n in names], tracks=tracks,
    patterns=[[p['route'], shi[p['shape']], p['dir'], p['head'], p['stops'], [round(d[0] * 10) for d in p['pos']], p['lanes']] for p in patterns])
feed = next(rows('feed_info.txt'))
exc = collections.defaultdict(list)
for r in rows('calendar_dates.txt'): exc[r['date']].append([r['service_id'], int(r['exception_type'])])
tt = dict(version=feed['feed_version'], start=feed['feed_start_date'], end=feed['feed_end_date'], exceptions=exc,
          profiles=[[p, [b - a for a, b in zip(t, t[1:])]] for p, t in profiles],
          services={s: [[k, sorted(v)] for k, v in d.items()] for s, d in table.items()})
for n, d in (('network', net), ('timetable', tt)):
    path = os.path.join(out, n + '.json'); json.dump(d, open(path, 'w'), separators=(',', ':')); print(n, os.path.getsize(path) // 1024, 'KB')
print('tracks', len(tracks), 'express edges', len(express), 'elevated nodes', sum(h > 30 for h in height))
