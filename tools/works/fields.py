"""The ground of Kennedy, LaGuardia and Newark: aprons, taxiways, the lines that lead a plane to its stand, the bars before the runways, jet bridges, and which planes stand where nobody's timetable says so.

Real, from OpenStreetMap: aprons, taxiways, stands with their lead-in lines, jet bridges, holding places, what a runway is paved with. Worked out: how large a plane fits a stand (from the room between its neighbours).
Made up: that a plane stands there, and its size and colours."""
import math

import numpy as np
import shapely

BOXES = {'JFK': (10400, -13300, 17800, -6600), 'LGA': (4600, 3600, 8500, 6700), 'EWR': (-21200, -7800, -16000, -1600)}
SIZES = {0: (31.7, 28.0), 1: (40, 35.8), 2: (66, 60.5)}   # length and span of a small jet, a usual one and a wide one
flat = lambda pts: [v for p, q in zip([(0, 0)] + pts[:-1], pts) for v in (round(q[0] * 10) - round(p[0] * 10), round(q[1] * 10) - round(p[1] * 10))]


def middle(o):
    p = o[3] if o[0] != 'm' else o[3][0][0]; return sum(a[0] for a in p) / len(p), sum(a[1] for a in p) / len(p)


def outline(x, y, hx, hy, size):
    """A plane whose nose wheel stands at x, y, seen from above: body, wings and tail as one shape."""
    long, span = SIZES[size]; at = lambda a, b: (x + hx * (long * .07 - a * long) - hy * b, y + hy * (long * .07 - a * long) + hx * b); w = span / 2; r = long * .05
    return shapely.union_all([shapely.Polygon([at(0, r), at(0, -r), at(1, -r), at(1, r)]), shapely.Polygon([at(.36, 0), at(.62, w), at(.67, w), at(.60, 0), at(.67, -w), at(.62, -w)]), shapely.Polygon([at(.86, 0), at(.96, w * .37), at(1, w * .37), at(1, -w * .37), at(.96, -w * .37)])])


def field(code, osm, planes):
    a, b, c, d = BOXES[code]; mine = [o for o in osm if 'aeroway' in o[2] and a < middle(o)[0] < c and b < middle(o)[1] < d]; of = lambda *k: [o for o in mine if o[2]['aeroway'] in k]
    lines = [[2 if o[2]['aeroway'] == 'taxilane' else 1, int(o[2].get('surface') == 'concrete'), flat(o[3])] for o in of('taxiway', 'taxilane') if o[0] in 'wa' and o[2].get('abandoned') != 'yes' and len(o[3]) > 1]
    aprons = [[flat(r[:-1] if r[0] == r[-1] else r) for r in ring] for o in of('apron') for ring in ([[o[3]]] if o[0] == 'a' else o[3] if o[0] == 'm' else [])]
    way = shapely.STRtree(w := [shapely.LineString(o[3]) for o in of('taxiway', 'taxilane') if o[0] == 'w' and len(o[3]) > 1]); bars = []
    for o in of('holding_position'):
        if o[2].get('holding_position:type', 'runway') != 'runway': continue
        if o[0] == 'w': p, q = o[3][0], o[3][-1]
        else:
            x, y = o[3][0]; l = w[way.nearest(shapely.Point(x, y))]; s = l.project(shapely.Point(x, y)); e, f = l.interpolate(max(s - 5, 0)), l.interpolate(s + 5); long = math.hypot(f.x - e.x, f.y - e.y) or 1; nx, ny = -(f.y - e.y) / long * 11, (f.x - e.x) / long * 11; p, q = (x - nx, y - ny), (x + nx, y + ny)
        if not any(math.dist(p, r[0]) < 9 or math.dist(p, r[1]) < 9 for r in bars): bars.append([p, q])
    jets = [shapely.simplify(shapely.LineString(o[3]), .35) for o in of('jet_bridge') if o[0] == 'w' and len(o[3]) > 1]; gates = [o[3][0] for o in of('gate') if o[0] == 'n'] + [(g[1] / 10, g[2] / 10) for g in planes['gates']]; near = lambda p, l: min((math.dist(p, q) for q in l), default=1e9)
    # stands: where the line ends is where the nose wheel stops
    tips = [p for j in jets for p in (j.coords[0], j.coords[-1])]; stands = []; names = {}
    for o in of('parking_position'):
        if o[0] == 'n' or len(o[3]) < 2: continue
        p = list(map(tuple, o[3])); e = [min(near(p[0], gates), near(p[0], tips) * 1.0), min(near(p[-1], gates), near(p[-1], tips))]
        if e[0] < e[1] - 4 and e[0] < 45: p.reverse()
        l = shapely.LineString(p); f, g = l.interpolate(max(l.length - 22, 0)), l.coords[-1]; h = math.hypot(g[0] - f.x, g[1] - f.y)
        if l.length < 12 or h < 5: continue
        stands.append(dict(p=p, x=g[0], y=g[1], hx=(g[0] - f.x) / h, hy=(g[1] - f.y) / h, ref=o[2].get('ref', ''), jet=near(g, tips), size=-1))
    # which stand each gate of the timetable has: by its number, or the nearest one
    strip = lambda s: {q.strip().lstrip('ABC') if code == 'EWR' else q.strip() for q in s.replace(';', '/').split('/')} | {s}; used, mate = set(), {}
    for k, (name, x, y) in enumerate(planes['gates']):
        fits = sorted((math.dist((x / 10, y / 10), (s['x'], s['y'])), i) for i, s in enumerate(stands) if i not in used and strip(name) & strip(s['ref'])); fits = [f for f in fits if f[0] < 160]
        if fits: mate[k] = fits[0][1]; used.add(fits[0][1])
    for k, (name, x, y) in enumerate(planes['gates']):
        if k in mate: continue
        fits = sorted((math.dist((x / 10, y / 10), (s['x'], s['y'])), i) for i, s in enumerate(stands) if i not in used)
        if fits and fits[0][0] < 60: mate[k] = fits[0][1]; used.add(fits[0][1])
    # the largest plane that finds room, those at gates first
    order = sorted(range(len(stands)), key=lambda i: (i not in used, stands[i]['jet'] > 25, len(stands[i]['ref']), i)); placed = []
    for i in order:
        s = stands[i]; g = outline(s['x'], s['y'], s['hx'], s['hy'], 0)
        if all(g.distance(q) > 1.5 for _, q in placed): s['size'] = 0; placed.append((i, g))
        elif i in used: s['size'] = 0
    here = dict(placed)
    for size in (1, 2):
        for i in order:
            s = stands[i]
            if i not in here or s['size'] != size - 1: continue
            g = outline(s['x'], s['y'], s['hx'], s['hy'], size)
            if all(q is here[i] or g.distance(q) > (3 if size == 1 else 4) for q in here.values()) and (size == 1 or shapely.LineString(s['p']).length > 44): here[i] = g; s['size'] = size
    if code == "LGA":
        for s in stands: s["size"] = min(s["size"], 1)   # no wide planes there
    keep = [i for i in range(len(stands)) if i in used or i in here]; at = {i: n for n, i in enumerate(keep)}
    out = dict(lines=lines, aprons=aprons, bars=[flat(list(b)) for b in bars], jets=[[int(near(j.coords[-1], [(stands[i]['x'], stands[i]['y']) for i in keep]) > near(j.coords[0], [(stands[i]['x'], stands[i]['y']) for i in keep])), flat(list(j.coords))] for j in jets],
               stands=[[stands[i]['size'], flat(stands[i]['p'])] for i in keep], gates=[at.get(mate.get(k), -1) for k in range(len(planes['gates']))],
               paved=[int(any('concrete' == o[2].get('surface') and name.lstrip('0') in [r.lstrip('0') for r in o[2].get('ref', '').split('/')] for o in of('runway'))) for name in planes['runways']])
    print(code, len(lines), 'taxiways', len(aprons), 'aprons', len(bars), 'bars', len(jets), 'jet bridges', len(keep), 'stands:', [sum(stands[i]['size'] == s for i in keep) for s in (0, 1, 2)], 'gates without a stand:', sum(g < 0 for g in out['gates']))
    return out
