"""Everything that works.js draws, kind by kind, as (x, y, heading in radians, length, height, width, height of its foot, colour, a number of its own).

Real: places and outlines from OpenStreetMap, containers and trains from the aerial photos (boxes.py, trains.py), colours of tanks from the photos, places in by_eye.py read by eye. Worked out: heights of tanks and chimneys that nobody wrote down, from how wide they are.
Made up: how high the containers are stacked, yard cranes, what stands inside a switchyard, helicopters, carts beside the planes."""
import base64
import json
import math
import os
from collections import defaultdict

import numpy as np
import shapely
from scipy.spatial import cKDTree

from by_eye import CRANES, HEAPS, RACKS, SPOTS, TRAM
from photo import Photo
from plain import boxes, shapes, drawn
from trains import A_LINES, KIND, source

CELL = 500; TALL = .25; chance = lambda *v: math.sin(sum(a * b for a, b in zip(v, (12.9898, 78.233, 37.719)))) * 43758.5453 % 1; tone = lambda c: '#%02x%02x%02x' % tuple(max(0, min(255, int(v))) for v in c); rgb = lambda s: [int(s[i:i + 2], 16) for i in (1, 3, 5)]
ring = lambda o: o[3] if o[0] != 'm' else o[3][0][0]
def shape(o): r = ring(o); return shapely.Polygon(r).buffer(0) if len(r) > 3 else None
def middle(o): r = ring(o); g = shape(o); return (g.centroid.x, g.centroid.y) if g is not None and g.area else (r[0][0], r[0][1])
def oblong(g):
    """Middle, heading, length and width of the oblong around a shape."""
    q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = q[1] - q[0], q[2] - q[1]
    if np.hypot(*a) < np.hypot(*b): a, b = b, a
    c = q.mean(0); return float(c[0]), float(c[1]), math.atan2(a[1], a[0]), float(np.hypot(*a)), float(np.hypot(*b))
def height(t):
    s = t.get('height', '').strip()
    try: return float(s.split("'")[0]) * .3048 if "'" in s else float(s.split()[0])
    except (ValueError, IndexError): return None


def crowds(site):
    """Tanks that no volunteer mapped: outside the city the outlines of buildings came as oblongs, and where many exactly square ones stand close together, those were circles."""
    b = boxes(site, -40000, -40000, 30000, 30000); q = b[(b[:, 2] == b[:, 3]) & (b[:, 2] >= 9)]; around = lambda all_: np.array([len(v) for v in cKDTree(all_[:, :2]).query_ball_point(q[:, :2], 70)]); return q[(around(q) >= 5) & (around(q) > .75 * around(b))]


def tanks(osm, site):
    out, cells = [], defaultdict(list)
    for o in osm:
        t = o[2]
        if not (t.get('man_made') in ('storage_tank', 'gasometer', 'silo') or t.get('building') in ('storage_tank', 'silo', 'tank', 'digester')) or o[0] == 'n' or t.get('location') in ('roof', 'underground') or t.get('water') == 'wastewater': continue
        g = shape(o)
        if g is None or g.area < 6 or 4 * math.pi * g.area / g.length ** 2 < .86: continue
        r = math.sqrt(g.area / math.pi); h = height(t) or (r * 1.6 if r < 3 else 9.5 if r < 5 else 11.5 if r < 9 else 13.5 if r < 20 else 14.6); x, y = g.centroid.x, g.centroid.y; cells[int(x // 700), int(y // 700)].append((x, y, r + .12, h + .15, t))
    open_ = shapely.STRtree([shape(o) for o in osm if (o[2].get('water') == 'wastewater' or o[2].get('man_made') == 'wastewater_basin') and o[0] != 'n' and len(ring(o)) > 3])   # basins mapped twice
    for k in cells: cells[k] = [v for v in cells[k] if not len(open_.query(shapely.Point(v[:2]), 'within'))]
    known = cKDTree([v[:2] for l in cells.values() for v in l])
    for x, y, w, _, _, h in crowds(site):
        if known.query((x, y))[0] > w * .2: cells[int(x // 700), int(y // 700)].append((x, y, w * .2 + .2, max(6 if w < 25 else 10, h * TALL), {}))
    for (i, j), l in cells.items():
        if not l: continue
        src = source(i * 700 + 350, j * 700 + 350); p = Photo(min(v[0] for v in l) - 5, min(v[1] for v in l) - 5, max(v[0] for v in l) + 5, max(v[1] for v in l) + 5, 18, src) if src else None
        for x, y, r, h, t in l:
            c = (205, 206, 200)
            if p:
                a = np.linspace(0, 2 * math.pi, 40, False); q = np.concatenate([p.at(x + np.cos(a) * r * f, y + np.sin(a) * r * f) for f in (.25, .5, .7)]); c = np.median(q[np.argsort(q.sum(1))][len(q) // 3:], 0); lum = c.mean(); c = lum + (c - lum) * min(1, 26 / max(np.ptp(c), 1)); c = c * (min(max(lum, 95) * 1.06, 222) / max(lum, 1))   # a tank's paint is never loud
            out.append((x, y, chance(x, y) * 6.28, r, h, r, 0, tone(np.round(np.asarray(c) / 8) * 8), chance(x, y, 3)))
    return out


def basins(osm):
    round_, pools = [], []
    for o in osm:
        t = o[2]
        if not (t.get('water') == 'wastewater' or t.get('man_made') == 'wastewater_basin') or o[0] == 'n': continue
        g = shape(o)
        if g is None or g.area < 40: continue
        x, y, h, l, w = oblong(g); c = chance(x, y)
        if 4 * math.pi * g.area / g.length ** 2 > .93: r = math.sqrt(g.area / math.pi); round_.append((x, y, h, r, 1.7, r, 0, '#b9b6ab', .3 + .6 * chance(round(x / 300), round(y / 300))))
        elif g.area / (l * w) > .86 and l < 130: pools.append((x, y, h, l, 1.2, w, 0, '#b9b6ab', .3 + .6 * chance(round(x / 300), round(y / 300))))
    return round_, pools


def parked(found):
    """Cars along the trains that trains.py found."""
    out = defaultdict(list)
    for who, pts, c, colours in found:
        q = np.array(pts); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); long = L[-1]; x, y = q[0]; kind, each, stripe = next(((k, l, s) for w, k, l, s in KIND if w in who), ('wagon', 0, None))
        if kind == 'car':
            if long < 40: continue
            if who.startswith('New York City') and min(math.dist((x, y), a) for a in A_LINES) < 900: each = 15.6
            n = max(1, round(long / (each + .5))); at = [(i + .5) * (each + .5) for i in range(n)]
        else:
            at, s = [], 0; each = 0
            while s < long - 9: l = 13.5 + 5.5 * chance(x + s, y); at.append((s + l / 2, l)); s += l + 1
        seed = chance(x, y)
        for a in at:
            m, l = a if isinstance(a, tuple) else (a, each); p, r, s = [(float(np.interp(v, L, q[:, 0])), float(np.interp(v, L, q[:, 1]))) for v in (m - l * .35, m + l * .35, m)]; h = math.atan2(r[1] - p[1], r[0] - p[0]) if math.dist(p, r) > 1 else 0
            if m > long + l * .4: continue
            col = colours[min(len(colours) - 1, int(m))] if colours else c
            if kind == 'car': out['car'].append((*s, h, l - .3, 1, 1, .35, stripe or '#8a8f92', .30 + .4 * chance(round(x), 2) if stripe else 0))
            else:
                lum = sum(col) / 3; k = chance(*s); name = 'tanker' if (lum < 75 or lum > 150) and k < .55 else 'wagon'; v = np.asarray(col, float); v = lum + (v - lum) * 1.3; low = lum < 70; out[name].append((*s, h, l - .4, .62 if low and name == 'wagon' else 1, 1, .25, tone(np.round(v * .92 / 12) * 12), chance(*s, 1)))
    return out


def under(cars):
    """Without the trains below the halls of ../icons/stations.py, which nobody sees and which would stick out of the walls. The long hall in East New York is written there only as a shape."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../icons/stations.json')
    if not os.path.exists(path): return cars
    halls = [v[:4] for v in json.load(open(path)).values()] + [[4251.7, -5755.2, -87.7, [[-88, -79], [79, -79], [79, -49.5], [-88, -49.5]]]]; spin = lambda x, y, t, l: [(x + a * math.cos(t) - b * math.sin(t), y + a * math.sin(t) + b * math.cos(t)) for a, b in l]
    over = shapely.union_all([shapely.make_valid(shapely.Polygon(spin(x, y, math.radians(t), l))) for x, y, t, l in halls]).buffer(4); shapely.prepare(over)
    return {k: [c for c in l if not over.intersects(shapely.LineString([(c[0] + e * c[3] / 2 * math.cos(c[2]), c[1] + e * c[3] / 2 * math.sin(c[2])) for e in (-1, 1)]))] for k, l in cars.items()}


def yards(found, site):
    """Stacks of containers, and the cranes on wheels that stand over them."""
    stacks, cranes = [], []; near = np.array([c[:2] for c in CRANES]); ring_ = lambda r: np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10; land = shapely.union_all([shapely.make_valid(shapely.Polygon(ring_(p[0]), [ring_(h) for h in p[1:]])) for p in json.load(open(site + '/base.json'))['land']]).buffer(-3); shapely.prepare(land)
    for name, l in found.items():
        q = np.array([v[:2] for v in l]); roofs = shapely.STRtree(shapes(site, *q.min(0) - 60, *q.max(0) + 60)); within = set(roofs.query(shapely.points(q), 'within')[0].tolist()); l = [v for i, v in enumerate(l) if i not in within and not (sum(v[4]) < 225 and v[4][2] >= v[4][0])]   # a white roof or dark shade is no box
        for x, y, d, tiers, c, long in l:
            a = math.radians(d)
            if np.hypot(*(near - (x, y)).T).min() < 30 or not land.contains(shapely.Point(x, y)): continue
            v = np.asarray(c, float); lum = v.mean(); v = (lum + (v - lum) * 1.5) * (.80 if v.max() - v.min() > 30 else .95); stacks.append((x, y, a, long, tiers * 2.6, 2.44, 0, tone(np.round(v / 16) * 16), chance(x, y)))
        if name in ('newark', 'apm', 'bayonne', 'howland'):
            some = sorted((s for s in l if s[3] > 1), key=lambda s: chance(s[0], s[1], 7)); put = []
            for x, y, d, *_ in some:
                if len(put) >= len(l) // 220 or any(math.dist((x, y), q[:2]) < 110 for q in put): continue
                crowd = sum(1 for s in l if math.dist((x, y), s[:2]) < 26 and s[2] == d)
                if crowd > 24: put.append((x, y)); cranes.append((x, y, math.radians(d), 1, 1, 1, 0, {'apm': '#b9c7d0', 'newark': '#c06a2c'}.get(name, '#c9ccc8'), chance(x, y)))
    return stacks, cranes


def power(osm):
    """Switchyards: rows of steel gates across the lot, transformers along one side. Chimneys."""
    gates, boxes, chimneys = [], [], []
    for o in osm:
        t = o[2]
        if t.get('power') == 'substation' and o[0] in 'am' and not t.get('building') and t.get('location', 'outdoor') == 'outdoor':
            g = shape(o)
            if g is None or g.area < 700 or g.area > 90000: continue
            x, y, h, l, w = oblong(g); c, s = math.cos(h), math.sin(h); inner = g.buffer(-5); at = lambda u, v: (x + u * c - v * s, y + u * s + v * c); m = 0
            for v in np.arange(-w / 2 + 10, w / 2 - 7, 15.5):
                for u in np.arange(-l / 2 + 7, l / 2 - 5, 13):
                    p = at(u, v)
                    if m > 90 or not inner.contains(shapely.Point(p)) or chance(*p) > .72: continue
                    m += 1; (boxes if chance(p[1], p[0]) < .16 else gates).append((*p, h + (math.pi / 2 if chance(p[1], 5) < .3 else 0), 1, 1, 1, 0, '#8b908f', chance(*p)))
        if t.get('man_made') == 'chimney':
            x, y = middle(o); h = height(t); g = shape(o) if o[0] != 'n' else None; r = math.sqrt(g.area / math.pi) if g is not None and g.area > 1 else None
            if any(math.dist((x, y), q) < 60 for q in ((-1940, -265), (-2011, -230), (-1906, -284), (-2059, -204), (414, 3390), (362, 3256), (327, 3199), (406, 3304))) or 2000 < x < 3100 and 6000 < y < 6900 or (not h and not r): continue   # those are drawn one by one
            h = h or min(70, max(11, 14 * r + 6)); r = r or h * .035
            if r > 9 or h < 9: continue
            k = chance(x, y); chimneys.append((x, y, k * 6, r, h, r, 0, '#8f6a55' if h < 45 and k < .6 else '#aaa79e' if k < .85 else '#c9c8c2', .8 if h > 75 and k > .3 else .2))
    return gates, boxes, chimneys


def lines(osm):
    """High-voltage lines: the towers that volunteers mapped, wires between them. Water towers."""
    pylons, wires, bulbs, seen = [], [], [], set(); masts = {(round(o[3][0][0]), round(o[3][0][1])) for o in osm if o[0] == 'n' and o[2].get('power') == 'tower'}
    for o in osm:
        t = o[2]
        if t.get('power') == 'line' and o[0] in 'wa' and t.get('location', 'overhead') == 'overhead':
            p = o[3]; high = 24 if (lambda v: v.isdigit() and int(v) < 100000)(t.get('voltage', '').split(';')[0]) else 34
            for i, (x, y) in enumerate(p):
                a, b = p[max(0, i - 1)], p[min(len(p) - 1, i + 1)]; h = math.atan2(b[1] - a[1], b[0] - a[0]); at = (round(x / 6), round(y / 6)); k = chance(x, y)
                if at not in seen and (round(x), round(y)) in masts: seen.add(at); pylons.append((x, y, h, high / 34, high / 34, high / 34, 0, '#8e9391' if k < .7 else '#6f6a62', k))
                if i: (u, v) = p[i - 1]; l = math.dist((u, v), (x, y)); sag = max(1.5, l * l / 5200); wires.append(((x + u) / 2, (y + v) / 2, math.atan2(y - v, x - u), l, sag, high / 34, max(3, high * .72 - sag), '#33373a', k)) if 20 < l < 900 else None
        if t.get('man_made') == 'water_tower':
            x, y = middle(o)
            if math.dist((x, y), (1468, 12497)) < 50 or math.dist((x, y), (-5939, 4947)) < 50 or any(math.dist((x, y), q[:2]) < 12 for q in bulbs): continue   # two towers of stone, no steel balls
            g = shape(o) if o[0] != 'n' else None; k = chance(x, y); r = min(13, max(5, math.sqrt(g.area / math.pi))) if g is not None and g.area > 30 else 7 + 3 * k; h = height(t) or 26 + 14 * k; bulbs.append((x, y, k * 6, r, h, r, 0, '#cfd8dc' if k < .7 else '#a9c2cf', k))
    return pylons, wires, bulbs


def flyers(osm):
    pads, copters = [], []
    for o in osm:
        t = o[2]
        if t.get('aeroway') != 'helipad' or o[0] == 'n' or 'ooftop' in t.get('name', ''): continue
        g = shape(o)
        if g is None or not 40 < g.area < 1600: continue
        x, y, h, l, w = oblong(g); s = min(l, w); k = chance(x, y); pads.append((x, y, h, s, 1, s, 0, '#5d6164' if k < .6 else '#8f8f88', k)); busy = -5000 < x < -4700 or -1900 < x < -1800 or -14300 < x < -14000
        if busy and k < .75 or k < .2: copters.append((x, y, h + (math.pi if k < .4 else 0) + .3 * (k - .4), 1, 1, 1, .08, ('#20252b', '#c9ccce', '#23406e', '#7c1f22')[int(k * 97) % 4], k))
    copters += [(x, y, 1.05 + .4 * (chance(x, y) - .5) + (math.pi if chance(y, x) < .5 else 0), 1, 1, 1, .1, ('#20252b', '#c9ccce', '#23406e', '#7c1f22')[int(chance(x, y) * 97) % 4], chance(x, y)) for x, y in SPOTS if chance(x, y, 4) < .7]; return pads, copters


def racks(): return [((a + c) / 2, (b + d) / 2, math.atan2(d - b, c - a), math.dist((a, b), (c, d)) + 1.6, 5.2, 2.2, 0, '#5a4c3e', chance(a, b)) for l in RACKS for (a, b), (c, d) in zip(l, l[1:])]


def jibs(osm):
    """Smaller cranes of harbours and shipyards; which way they point is made up."""
    out, works = [], shapely.STRtree([shapely.make_valid(shapely.Polygon(r)) for o in osm if o[0] in 'am' and o[2].get('landuse') in ('industrial', 'port', 'railway') for r in ([o[3]] if o[0] == 'a' else [p[0] for p in o[3]]) if len(r) > 3])
    for o in osm:
        t = o[2]; x, y = middle(o)
        if t.get('man_made') != 'crane' or 'seamark:type' not in t and not len(works.query(shapely.Point(x, y), 'intersects')) or t.get('crane:type') in ('gantry_crane', 'travel_lift', 'floor-mounted_crane', 'container_crane') or 'heritage' in t or min(math.dist((x, y), c[:2]) for c in CRANES) < 40 or any(math.dist((x, y), q[:2]) < 14 for q in out) or t.get('building') and not (-2200 < x < -1500 and -3400 < y < -2900) or 'addr:street' in t: continue
        k = chance(x, y); out.append((x, y, k * 6.28, 1, 1, 1, 0, ('#8f3b2c', '#a58a3a', '#5f6d75', '#7f8583')[int(k * 97) % 4], k))
    return out


def service(fields):
    """Carts, lorries and tankers beside the planes, near the nose and clear of the way in."""
    out = defaultdict(list)
    for f in fields.values():
        for size, v in f['stands']:
            p = np.cumsum(np.array(v, float).reshape(-1, 2), 0) / 10; (a, b), (x, y) = p[-2], p[-1]; d = math.dist((a, b), (x, y)) or 1; hx, hy = (x - a) / d, (y - b) / d; h = math.atan2(hy, hx); k = chance(x, y); half = {0: 9, 1: 12, 2: 19}[size]
            at = lambda ahead, left: (x + hx * ahead - hy * left, y + hy * ahead + hx * left)
            if k < .75: out['carts'].append((*at(-2 - 6 * k, half), h + 3.1 + k, 1, 1, 1, 0, '#ffffff', k))
            if k > .35: out['lift'].append((*at(6 + 4 * k, 8 * (k - .5)), h + math.pi / 2 + .3 * k, 1, 1, 1, 0, ('#d9dcdb', '#2e5a92', '#a33a2c', '#dfe1df')[int(k * 91) % 4], k))
            if .2 < k < .5: out['fuel'].append((*at(-7, -half - 1), h + .2 * k, 1, 1, 1, 0, '#ffffff', k))
    return out


def write(items):
    """One kind as lists: sorted by squares of 500 m, places as steps in tenths of a metre."""
    items = sorted(items, key=lambda v: (math.floor(v[0] / CELL), math.floor(v[1] / CELL), v[1], v[0])); text = lambda a, kind: base64.b64encode(np.asarray(a, kind).tobytes()).decode(); tones = sorted({v[7] for v in items})
    while len(tones) > 256: g = 24 + 8 * (len(tones) % 3); items = [(*v[:7], tone([round(q / g) * g for q in rgb(v[7])]), v[8]) for v in items]; tones = sorted({v[7] for v in items})
    at = {c: i for i, c in enumerate(tones)}; X, Y = np.round([[v[0] * 10, v[1] * 10] for v in items]).astype(int).T
    # rounding must not move a thing into another square
    for a, i in ((X, 0), (Y, 1)): c = np.array([math.floor(v[i] / CELL) for v in items]) * CELL * 10; a[:] = np.clip(a, c, c + CELL * 10 - 1)
    size = lambda i: int(round(items[0][i] * 10)) if len({v[i] for v in items}) == 1 else text([round(v[i] * 10) for v in items], '<u2')
    return dict(n=len(items), x=text(np.diff(X, prepend=0), '<i4'), y=text(np.diff(Y, prepend=0), '<i4'), turn=text([int(v[2] / (2 * math.pi) * 65536) % 65536 for v in items], '<u2'), long=size(3), high=size(4), wide=size(5), foot=size(6), dye=text([at[v[7]] for v in items], 'u1'), seed=text([int(v[8] * 255) for v in items], 'u1'), colours=[c[1:] for c in tones])


def lots(found):
    """Trailers and lone containers in lots; a coloured one is as often a container on the ground as a trailer."""
    boxes_, trailers = [], []
    for x, y, d, c in found:
        v = np.asarray(c, float); lum = v.mean(); k = chance(x, y); h = math.radians(d) + (math.pi if chance(round(x / 40), round(y / 40)) < .5 else 0); bright = np.ptp(v) < 45 and lum > 120; v = (lum + (v - lum) * (1 if bright else 1.5)) * (1.02 if bright else .82); col = tone(np.round(np.clip(v, 0, 232) / 16) * 16)
        if bright and k < .93 or k < .4: trailers.append((x, y, h, 13.4, 1, 1, 0, col, k))
        else: boxes_.append((x, y, h, 12.2, 2.6 * (1 if k < .75 else 2), 2.44, 0, col, k))
    return boxes_, trailers


def kinds(osm, fields, stacked, found, buses, trailers, site):
    stacks, gantries = yards(stacked, site); round_, pools = basins(osm); gates, transformers, chimneys = power(osm); pads, copters = flyers(osm); cars = under(parked(found)); pylons, wires, bulbs = lines(osm); carts = service(fields)
    round_tanks = tanks(osm, site); tops = shapely.STRtree([shapely.Point(t[0], t[1]).buffer(t[3] + 2) for t in round_tanks]); trailers = [v for v in trailers if not len(tops.query(shapely.Point(v[0], v[1]), 'intersects'))]; lone, trailers = lots(trailers); stacks += lone
    all_ = dict(trailer=trailers, crane=[(x, y, h, 1, 1, 1, 0, c, chance(x, y)) for x, y, h, c in CRANES], gantry=gantries, stack=stacks, tank=round_tanks, basin=round_, pool=pools, **cars, bus=buses, gate=gates, transformer=transformers, chimney=chimneys, pylon=pylons, wire=wires, ball=bulbs, pad=pads, copter=copters, rack=racks(), jib=jibs(osm), heap=[(x, y, chance(x, y) * 6, r, h, r * (.8 + .3 * chance(y, x)), 0, c, .5) for x, y, r, h, c in HEAPS], **carts)
    whole = drawn(site)   # what is drawn one by one has its own tanks, such as the eggs of Newtown Creek
    for k in ('tank', 'stack', 'ball', 'lift', 'carts'): inside = set(whole.query(shapely.points([v[:2] for v in all_[k]]), 'within')[0].tolist()); all_[k] = [v for i, v in enumerate(all_[k]) if i not in inside]
    for k, v in all_.items(): print(f'  {k}: {len(v)}')
    return {k: write(v) for k, v in all_.items() if v}, dict(at=TRAM[0], high=TRAM[1])
