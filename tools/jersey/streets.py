"""Works out the roads and sidewalks of New Jersey across from Manhattan, in the form that tools/streets/lines.py and pack.py read.

usage: python3 tools/jersey/streets.py WORK      (needs numpy, numba, opencv and shapely; run fetch.py first)

New York publishes drawings of every curb; New Jersey does not. So the curbs here are worked out:
  Known: where each street runs, its name, direction and most lane counts, where people cross and how that is marked, signals and stop signs (OpenStreetMap); from house line to house line,
  how wide the street is (the gap between the state's tax lots); and how far it is across at many crossings (OpenStreetMap draws those from sidewalk to sidewalk, on average 1.1 m over each curb, by comparing some with the state's photo).
  Worked out: the curb between two crossings, and on streets that nobody measured, where the roadway takes about three fifths of the gap, as it does on the measured ones. The rest is sidewalk.
Writes WORK/{road,side,median,plaza,line,bikes,infra2}.pkl and WORK/cells.txt, the squares that have streets here.
"""
import collections, json, os, pickle, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np, shapely
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'streets')); from lines import sides, walk
CELL, EDGE, PX = 2000, 120, .2; STREET = ('residential', 'tertiary', 'secondary', 'primary', 'unclassified', 'living_street', 'tertiary_link', 'secondary_link', 'primary_link'); FAST = ('motorway', 'trunk', 'motorway_link', 'trunk_link')
CELLS = {(i, j) for i in range(-8, 1) for j in range(-5, 8)} | {(i, j) for i in range(-11, -8) for j in range(-2, 3)}
metres = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]
number = lambda v: int(v) if v and v.isdigit() else 0
P2 = lambda c: (int(np.floor(c[0] / CELL)), int(np.floor(c[1] / CELL)))


def state(work):
    f = json.load(open(f'{work}/state.json'))['features']; return shapely.transform(shapely.union_all([shapely.build_area(shapely.MultiLineString([shapely.LineString(c) for c in x['geometry']['rings']])) for x in f]), metres)


def chains(ways, home):
    """The streets, cut wherever they meet, and put together again where only a note on the map changes."""
    use = [w for w in ways if w[3].get('highway') in STREET + FAST or w[3].get('highway') == 'service' and w[3].get('name') and not w[3].get('service') and w[3].get('area') != 'yes']
    many = collections.Counter(n for w in use for n in w[1]); ends = collections.Counter(n for w in use for n in (w[1][0], w[1][-1])); bits = []
    for i, nodes, c, t in use:
        if t.get('oneway') == '-1': nodes, c, t = nodes[::-1], c[::-1], {**t, 'oneway': 'yes'}
        up = t.get('bridge', 'no') != 'no' or t.get('tunnel', 'no') != 'no' or number(t.get('layer', '0').lstrip('-')) != 0; key = (t['highway'], t.get('name'), t.get('oneway') == 'yes' or t['highway'] in ('motorway', 'motorway_link', 'trunk_link') or t.get('junction') == 'roundabout', t.get('lanes'), up); a = 0
        for b in range(1, len(nodes)):
            if b == len(nodes) - 1 or many[nodes[b]] > 1: bits.append([nodes[a], nodes[b], c[a:b + 1], key, t]); a = b
    at = collections.defaultdict(list); [at[n].append(k) for k, b in enumerate(bits) for n in b[:2]]; legs = {n: len(v) for n, v in at.items()}; done, out = set(), []
    def grow(k, line, tip):   # onward from one end, while the street stays the same
        while True:
            near = at[tip]
            if len(near) != 2 or near[0] == near[1]: return line, tip
            q = near[0] if near[1] == k else near[1]
            if q in done or bits[q][3] != bits[k][3]: return line, tip
            a, b, c, key, _ = bits[q]
            if a != tip and key[2]: return line, tip
            if a != tip: a, b, c = b, a, c[::-1]
            done.add(q); line = np.r_[line, c[1:]]; k, tip = q, b
    for k, (a, b, c, key, t) in enumerate(bits):
        if k in done: continue
        done.add(k); c, b = grow(k, c, b)
        if not key[2]: r, a = grow(k, c[::-1], a); c = r[::-1]
        if np.hypot(*np.diff(c, axis=0).T).sum() < 1: continue
        m = c[len(c) // 2]
        if home.intersects(shapely.LineString(c)) and P2(m) in CELLS: out.append(dict(c=c, a=a, b=b, kind=key[0], name=key[1], one=key[2], up=key[4], t=t, ends=(legs[a], legs[b])))
    return out


def gaps(job):
    """How far it is from each street's line to the lots on both sides."""
    (i, j), own = job; X, Y = i * CELL - EDGE, j * CELL - EDGE; n = int((CELL + 2 * EDGE) / PX); pic = np.ones((n, n), np.uint8)
    for k in LOTS[1].query(shapely.box(X, Y, X + n * PX, Y + n * PX)):
        for q in shapely.get_parts(LOTS[0][k]):
            if q.geom_type == 'Polygon': cv2.fillPoly(pic, [np.round((shapely.get_coordinates(r) - (X, Y)) / PX * 16 - 8).astype(np.int32) for r in [q.exterior, *q.interiors]], 0, shift=4)
    out = []
    for k, c in own:
        w = walk(shapely.LineString(c), 2.)
        if w is None: out.append((k, None)); continue
        at, p, d, long = w; q = (p - (X, Y)) / PX; lr = sides(pic, q[:, 0], q[:, 1], -d[:, 1], d[:, 0], 32 / PX) * PX; ok = (lr > 0).all(1) & (lr < 31.5).all(1) & (lr.sum(1) > 6); trim = (at > min(12, long / 4)) & (at < long - min(12, long / 4)); ok &= trim
        out.append((k, None if ok.sum() < max(2, .3 * trim.sum()) else (*np.percentile(lr[ok], 40, axis=0).tolist(), float(ok.mean()))))
    return out


def setup(work):
    global LOTS
    LOTS = lots(work)


def lots(work):
    g, about = pickle.load(open(f'{work}/lots.pkl', 'rb')); g = shapely.from_wkb(g); s = json.load(open(f'{work}/roadlots.json')) if os.path.exists(f'{work}/roadlots.json') else []; keep = np.ones(len(g), bool); keep[s] = False; g = g[keep]; return g, shapely.STRtree(g)


def widths(segs, crossings):
    """Fills in w, the way from curb to curb, l and r, from there to the lots, and s, how far the road's middle lies to the left of the line."""
    tree = shapely.STRtree([s['g'] for s in segs]); way = lambda c: (lambda v: np.arctan2(v[1], v[0]))(c[-1] - c[0]); told = collections.Counter()
    for g, end in crossings:   # drawn from sidewalk to sidewalk
        for k in tree.query(g, predicate='intersects'):
            if abs(np.sin(way(segs[k]['c']) - way(end))) > .93 and 5 < g.length < 24 and segs[k]['kind'] in STREET: segs[k]['across'].append(g.length)
    names = collections.defaultdict(list); [names[s['name'], s['one']].append(s) for s in segs if s['name']]
    for k, s in enumerate(segs):   # the other half of a divided street
        s['twin'] = None
        if s['one'] and s['kind'] in STREET:
            m = shapely.line_interpolate_point(s['g'], .5, normalized=True); u = way(s['c']); near = [(m.distance(segs[q]['g']), q) for q in tree.query(m.buffer(24)) if q != k and segs[q]['one'] and np.cos(u - way(segs[q]['c'])) < -.95 and segs[q]['name'] == s['name']]
            if near and 3 < min(near)[0] < 24: d, q = min(near); p = shapely.get_coordinates(shapely.ops.nearest_points(segs[q]['g'], m)[0])[0]; v = p - shapely.get_coordinates(m)[0]; s['twin'] = (d, 1 if np.cos(u) * v[1] - np.sin(u) * v[0] > 0 else -1)
    for s in segs:
        row = s['row']; lanes = number(s['t'].get('lanes')); s['lanes'] = lanes; s['s'] = 0.; fast = s['kind'] in FAST; least = {'residential': 7.2, 'living_street': 5., 'service': 4.6}.get(s['kind'], 8.4) if not s['one'] else 5.2
        if fast: s['w'] = (lanes or (1 if 'link' in s['kind'] else 3)) * 3.6 + (3. if 'link' in s['kind'] else 4.2) + (0 if s['one'] else 1.); s['l'] = s['r'] = 0.; told['highways'] += 1; continue
        if s['twin']:
            side = s['twin'][1]; full = (row[0] if side < 0 else row[1]) if row else None; w = (lanes or 2) * 3.2 + .8; out = max(1.5, min(5., full - w / 2 - 2.3)) if full and full - w / 2 > 2 else 2.4
            if full and full - w / 2 > 4.6: w += 2.3; s['s'] = -side * 1.15   # cars park at the outer curb
            s['w'] = w; s['l'], s['r'] = (out, .0) if side < 0 else (.0, out); told['halves of divided streets'] += 1; continue
        near = names.get((s['name'], s['one']), []); mine = s['across'] or [v for q in near if q['row'] and row and abs(sum(q['row'][:2]) - sum(row[:2])) < 1.5 and shapely.distance(q['g'], s['g']) < 500 for v in q['across']]; full = sum(row[:2]) if row else None
        if mine: w = float(np.median(mine)) - 2.2; told['crossings measured'] += 1
        elif full: w = (.58 if s['one'] else .63) * full; told['three fifths of the gap'] += 1
        else: w = {'residential': 9.1, 'service': 6., 'living_street': 7.}.get(s['kind'], 11.) if not s['one'] else 8.; told['by the sort of street'] += 1
        if full: w = min(w, full - 2 * min(2.4, .16 * full)); w = max(w, min(least, full - 1.6)); s['s'] = (row[0] - row[1]) / 2 if abs(row[0] - row[1]) < 9 else 0.; s['l'] = s['r'] = min(7., (full - w) / 2)
        else: w = max(w, least); s['l'] = s['r'] = 2.4
        if lanes and (not full or full > lanes * 3 + 3): w = max(w, lanes * 3.)
        s['w'] = min(w, 26.)
        if s['t'].get('sidewalk') == 'no' and not full or s['kind'] == 'service' and not full: s['l'] = s['r'] = 0.
    print(dict(told))


def shift(c, by):
    """A line moved to its left."""
    if abs(by) < .05: return c
    q = shapely.offset_curve(shapely.LineString(c), by, join_style='mitre', mitre_limit=2); q = shapely.get_coordinates(q)
    return q if len(q) > 1 else c


def stretched(c, a, b):
    c = np.array(c); u = c[0] - c[1]; v = c[-1] - c[-2]; c[0] = c[0] + u / (np.hypot(*u) or 1) * a; c[-1] = c[-1] + v / (np.hypot(*v) or 1) * b; return c


def shapes(segs):
    """Roads with rounded corners, and what is left between them and the lots."""
    at = collections.defaultdict(list); road = []; ground = []
    for k, s in enumerate(segs): at[s['a']].append((k, 0)); at[s['b']].append((k, 1))
    for k, s in enumerate(segs):
        c = shapely.get_coordinates(shapely.simplify(shapely.LineString(s['m']), .05)); reach = []; tips = []
        for n in (s['a'], s['b']):
            rest = [segs[q] for q, _ in at[n] if q != k]; tips.append(len(at[n]) == 2); reach.append(max((q['w'] / 2 - .4 for q in rest), default=0.) if len(at[n]) > 2 else 0.)
        line = shapely.LineString(stretched(c, *reach)); body = shapely.buffer(line, s['w'] / 2, cap_style='flat', join_style='round', quad_segs=4); ends = [shapely.buffer(shapely.Point(c[e]), s['w'] / 2, quad_segs=4) for e, t in zip((0, -1), tips) if t]; s['road'] = shapely.union_all([body, *ends]) if ends else body; road.append(s['road'])
        if s['l'] + s['r'] > 0:
            line = shapely.LineString(stretched(c, *[v + 5 if v else 0. for v in reach])); parts = [shapely.buffer(line, sign * (s['w'] / 2 + e + .4), single_sided=True, join_style='mitre', mitre_limit=2) for sign, e in ((1, s['l']), (-1, s['r'])) if e > 0]; ground += [shapely.make_valid(q) for q in parts]
    for n, v in at.items():
        if len(v) < 3: continue
        own = [k for k, _ in v]; p = shapely.Point(segs[v[0][0]]['c'][0 if v[0][1] == 0 else -1]); disc = p.buffer(26); g = shapely.intersection(shapely.union_all([segs[k]['road'] for k in own]), disc); r = 4.2 if all(segs[k]['kind'] in STREET + ('service',) for k in own) else 7.; road.append(shapely.intersection(shapely.buffer(shapely.buffer(g, r, quad_segs=3), -r, quad_segs=3), p.buffer(24)))
    return shapely.make_valid(np.array(road, object)), np.array(ground, object)


def cut(job):
    (i, j), g, r = job; box = shapely.box(i * CELL - 40, j * CELL - 40, (i + 1) * CELL + 40, (j + 1) * CELL + 40); near = LOTS[0][LOTS[1].query(box)]; r = shapely.union_all(shapely.from_wkb(r)); g = shapely.union_all(shapely.from_wkb(g), grid_size=.02)
    g = shapely.difference(shapely.difference(g, shapely.union_all(near, grid_size=.02), grid_size=.02), r, grid_size=.02); g = shapely.buffer(shapely.buffer(g, -.35, join_style='mitre'), .35, join_style='mitre'); inside = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)
    return [(i, j), shapely.to_wkb([p for p in shapely.get_parts(shapely.intersection(g, inside.buffer(.5))) if p.geom_type == 'Polygon' and p.area > 2])]


if __name__ == '__main__':
    import shapely.ops
    work = sys.argv[1]; d = pickle.load(open(f'{work}/osm.pkl', 'rb')); home = state(work); shapely.prepare(home); segs = chains(d['ways'], home); print(len(segs), 'streets')
    for s in segs: s['g'] = shapely.LineString(s['c']); s['across'] = []
    # A few "lots" are streets themselves: those that a street runs along for most of their length.
    if not os.path.exists(f'{work}/roadlots.json'):
        g = shapely.from_wkb(pickle.load(open(f'{work}/lots.pkl', 'rb'))[0]); t = shapely.STRtree(g); flat = [s for s in segs if not s['up']]; a, b = t.query([s['g'] for s in flat], predicate='intersects'); long = collections.Counter()
        for x, y in zip(a, b): long[int(y)] += shapely.intersection(flat[x]['g'], g[y]).length
        json.dump([k for k, v in long.items() if v > 25 and v * 40 > g[k].area], open(f'{work}/roadlots.json', 'w'))
    group = collections.defaultdict(list); [group[P2(s['c'][len(s['c']) // 2])].append((k, s['c'])) for k, s in enumerate(segs)]
    with ProcessPoolExecutor(4, initializer=setup, initargs=(work,)) as pool:
        for part in pool.map(gaps, sorted(group.items())):
            for k, v in part: segs[k]['row'] = v
        flat = [s for s in segs if not s['up']]; cross = [(shapely.LineString(w[2]), w[2]) for w in d['ways'] if w[3].get('footway') == 'crossing' and home.contains(shapely.Point(w[2][0]))]
        widths(flat, cross)
        for s in flat: s['m'] = shift(s['c'], s['s'])
        road, ground = shapes(flat); rt, gt = shapely.STRtree(road), shapely.STRtree(ground); cells = sorted({P2(c) for s in flat for c in s['c']} & CELLS); jobs = []
        for i, j in cells: b = shapely.box(i * CELL - 40, j * CELL - 40, (i + 1) * CELL + 40, (j + 1) * CELL + 40); jobs.append(((i, j), shapely.to_wkb(ground[gt.query(b)]), shapely.to_wkb(road[rt.query(b)])))
        side = [w for _, part in pool.map(cut, jobs) for w in part]
    put = lambda n, v: pickle.dump(v, open(f'{work}/{n}.pkl', 'wb')); put('road', (shapely.to_wkb(road), None)); put('side', (side, None)); put('median', ([], None))
    walks = [shapely.make_valid(shapely.Polygon(w[2])) for w in d['ways'] if w[3].get('highway') == 'pedestrian' and w[3].get('area') == 'yes' and w[1][0] == w[1][-1] and len(w[1]) > 3 and home.contains(shapely.Point(w[2][0]))]; put('plaza', (shapely.to_wkb(np.array(walks, object)), None))
    rows, bikes = [], []
    for s in flat:
        t = s['t']; one = s['one']; no = 'no' in (t.get('parking:both'), t.get('parking:lane:both')); w = s['w']; lanes = s['lanes'] or (1 if one and w < 11.4 else 2 if one or w < 16 else 4); free = w - lanes * (2.8 if s['kind'] == 'residential' else 3.)
        park = 0 if no or s['kind'] in FAST + ('service',) or 'link' in s['kind'] or s['l'] + s['r'] == 0 else 1 if s['twin'] else 2 if free > 4.2 else 1 if free > 2 else 0
        rows.append(dict(rw_type='9' if 'link' in s['kind'] and s['kind'] in FAST else '2' if s['kind'] in FAST else '1', trafdir='FT' if one else 'TW', status='2', from_level_code='13', to_level_code='13', number_travel_lanes=str(lanes), number_park_lanes=str(park), boroughcode='0', name=s['name'], osm=s['kind']))
        way = {t.get(k) for k in ('cycleway', 'cycleway:both', 'cycleway:right', 'cycleway:left')}; kind = 'Protected Path' if 'track' in way else 'Conventional' if 'lane' in way else 'Shared' if 'shared_lane' in way else None
        if kind and s['kind'] in STREET: bikes.append((shapely.LineString(s['m']), dict(status='Current', onoffst='ON', ft_facilit=kind, tf_facilit=None, bikedir='2' if t.get('cycleway:right:oneway') == 'no' or t.get('cycleway:left:oneway') == 'no' else '1')))
    put('line', (shapely.to_wkb([shapely.LineString(s['m']) for s in flat]), rows)); put('bikes', (shapely.to_wkb(np.array([b[0] for b in bikes], object)), [b[1] for b in bikes]))
    marks = {n: w[3] for w in d['ways'] if w[3].get('footway') == 'crossing' for n in w[1][1:-1]}; back = lambda x, y: shapely.to_wkb(shapely.Point(x / 84478 - 73.95, y / 111049 + 40.73)); points = []
    for n, x, y, t in d['nodes']:
        k = t.get('highway')
        if k in ('crossing', 'traffic_signals', 'stop') or t.get('amenity') == 'post_box':
            if k == 'crossing': t = {**{q: v for q, v in marks.get(n, {}).items() if q.startswith('crossing')}, **t}
            points.append(dict(geometry=back(x, y), source_tags=list(t.items()), **{'class': k or 'post_box'}))
            if k == 'crossing' and t.get('crossing') == 'traffic_signals': points.append(dict(geometry=back(x, y), source_tags=[], **{'class': 'traffic_signals'}))
    put('infra2', points); os.makedirs(f'{work}/raw', exist_ok=True); json.dump(dict(features=[]), open(f'{work}/raw/bus.geojson', 'w')); open(f'{work}/cells.txt', 'w').write(' '.join(f'{i}_{j}' for i, j in cells))
    pickle.dump([{k: v for k, v in s.items() if k not in ('g', 'road')} for s in segs], open(f'{work}/segs.pkl', 'wb')); print(len(flat), 'on the ground,', len(side), 'sidewalks,', len(cells), 'squares')
