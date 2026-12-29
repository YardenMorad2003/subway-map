"""The streets of the suburbs, as middle lines with what is known about each: site/data/w/, drawn by site/js/suburb-streets.js.

usage: python3 tools/suburbs/streets.py WORK site/data [KM]     (needs numpy and shapely; after fetch.py; two minutes; run it after anything that writes site/data/g/ or m/)

Covers what lies within KM (40) of Times Square and has no streets in site/data/g/ yet: outside the city, Hudson County and Newark. Tunnels and long bridges are left to the photo, and so is every street where it passes under a bridge; a street's bridge of up to 160 m lies flat with a wall on each side (those of highways are in raised.json).
Real (OpenStreetMap): where each street and highway runs and what sort it is, what the boards at exits say, one-way streets, lane counts where given, marked crossings, signals, most stop signs, turning circles, some sidewalks and driveways.
Worked out: where signal masts and boards stand, how wide highways are (3.6 m a lane and shoulders); the width from curb to curb, by the sort of street and its lanes (WIDE; checked against the states' photos, see README); sidewalks where nobody mapped them, by how close the houses
stand (walks()); which streets have a curb stone and lamps; stop signs at corners that have none on the map (the smaller street stops).
Made up: every driveway that is not on the map (one beside each small house, DRIVE), the cars on them, mailboxes, where cars park along the curb.

A file w/I_J.json holds 6 x 6 squares of 2 km, each the base64 of deflated bytes; whole numbers take one byte for every 7 bits, sign last, lengths in quarters of a metre from the square's corner:
  streets: how many, then for each four bytes and its line (number of points, the first, then steps):
     A: sort (0 residential, 1 small, 2 unclassified, 3 tertiary, 4 secondary, 5 primary, 6 highway, 7 ramp) | one way 8 | sidewalk left 16 | right 32 | curb stone 64 | lamps 128
     B: width in quarters of a metre      C: paint (0 none, 1 double yellow, 2 that and a dashed line each side, 3 dashes between lanes one way; on a highway 1: its cars are in highways.json) | cars park 4 | a bridge 8 | belongs to a neighbouring square 16
     D: the start in the low half, the end in the high: goes on in something not drawn 1 | stop line 2 | crossing 4 lines, 8 zebra
  driveways: how many, then for each a byte (a car stands there 1, mailbox at the curb 2, concrete 4, on the map 8, crosses a sidewalk 16), and its line from the curb to the house
  after the crossings: signal masts (x, y, the way their lights look, 256 = a whole turn), then the green boards at exits (x, y, the way they look, length of the text, the text, lines parted by |)
  turning circles: how many, then x, y and radius;   crossings between corners: how many, then x, y, direction of the street (256 = half a turn), width of the road, kind (1 lines, 2 zebra)
A street lies in the square of its middle and may reach out of it. Squares also get the streets of their neighbours that end at one of their corners (16 in C), so that every corner can be shaped alone.
"""
import base64, collections, glob, json, os, pickle, re, sys, zlib
import numpy as np, shapely, shapely.ops
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'jersey')]
CELL, U, HOME = 2000, 4, (-2999., 3109.)   # Times Square
SORT = dict(residential=0, living_street=1, service=1, unclassified=2, tertiary=3, tertiary_link=1, secondary=4, secondary_link=1, primary=5, primary_link=1, motorway=6, trunk=6, motorway_link=7, trunk_link=7)
WIDE = {0: 9.3, 1: 6.6, 2: 8.8, 3: 10.4, 4: 12.0, 5: 12.4}; ONE = {0: 7.8, 1: 5.6, 2: 7.6, 3: 8.0, 4: 8.6, 5: 7.8}; TURN = [4.5, 3.5, 4.5, 6, 7.5, 9, 9, 9]; LANE = {0: 3.2, 1: 3.0, 2: 3.2, 3: 3.3, 4: 3.4, 5: 3.5}   # metres from curb to curb, two-way and one-way; a lane where the map counts them
DECK = 160   # metres: bridges of streets up to this length are drawn
DRIVE = dict(least=45, most=420, far=42, wide=3.0)   # houses that get a driveway, by their floor area; how far from the street at most
number = lambda v: int(v) if v and v.isdigit() else 0
P2 = lambda c: (int(np.floor(c[0] / CELL)), int(np.floor(c[1] / CELL)))
chance = lambda x, y, k=0: (np.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453) % 1


def city():
    t = open(os.path.join(HERE, '..', '..', 'site', 'js', 'suburb-trees.js')).read(); v = json.loads(re.search(r'const CITY = (\[[^\]]+\])', t).group(1)); return shapely.Polygon(np.reshape(v, (-1, 2)))


def drawn(site, cells):
    """The roads that site/data/g/ has already, for the squares asked: nothing is drawn twice."""
    out = {}
    for f in {(i // 3, j // 3) for i, j in cells}:
        name = f'{site}/g/{f[0]}_{f[1]}.json'
        if not os.path.exists(name): continue
        for k, text in json.load(open(name)).items():
            i, j = map(int, k.split('_'))
            if (i, j) not in cells: continue
            b = zlib.decompress(base64.b64decode(text), -15); at = 8; rings = []
            def n():
                nonlocal at; v = s = 0
                while True:
                    c = b[at]; at += 1; v |= (c & 127) << s; s += 7
                    if c < 128: return -(v + 1 >> 1) if v & 1 else v >> 1
            for t in range(16):
                for _ in range(n()):
                    kind = n(); n(); first = True
                    for r in range(n()):
                        m = n(); c = np.cumsum(np.array([n() for _ in range(2 * m)]).reshape(-1, 2), 0) / 10 + (t % 4 * 500 + i * CELL, t // 4 * 500 + j * CELL)
                        if kind == 0 and first and m > 2: rings.append(shapely.Polygon(c))
                        first = False
            if rings: out[i, j] = shapely.union_all(shapely.buffer(shapely.make_valid(np.array(rings, object)), 5.))
    return out


def chains(ways, keep):
    """Streets cut wherever they meet and joined again where only a note on the map changes; none longer than 280 m."""
    use = [w for w in ways if w[3]['highway'] in SORT and (w[3]['highway'] != 'service' or w[3].get('name') and not w[3].get('service')) and w[3].get('area') != 'yes']
    other = collections.Counter(n for w in ways if w[3]['highway'] not in ('footway', 'pedestrian') and w[3].get('service') not in ('driveway', 'parking_aisle', 'drive-through') for n in set(w[1])); many = collections.Counter(n for w in use for n in w[1]); bits = []
    over = np.array([shapely.LineString(w[2].astype(float)).buffer((number(w[3].get('lanes')) or 2) * 1.8 + 2.2, cap_style='flat') for w in ways if w[3].get('bridge', 'no') != 'no' and w[3]['highway'] not in ('footway', 'pedestrian', 'service')], object); above = shapely.STRtree(over); gone = set()   # under a bridge the photo shows the bridge
    for _, nodes, c, t in use:
        if t.get('oneway') == '-1': nodes, c, t = nodes[::-1], c[::-1], {**t, 'oneway': 'yes'}
        up = t.get('bridge', 'no') != 'no' or t.get('tunnel', 'no') != 'no' or number(t.get('layer', '0').lstrip('-')) != 0; key = (t['highway'], t.get('name'), t.get('oneway') == 'yes' or t.get('junction') in ('roundabout', 'circular'), t.get('lanes'), up, t.get('sidewalk'), t.get('sidewalk:both'), t.get('sidewalk:left'), t.get('sidewalk:right')); a = 0
        for b in range(1, len(nodes)):
            if b == len(nodes) - 1 or many[nodes[b]] > 1: bits.append([nodes[a], nodes[b], c[a:b + 1].astype(float), key, t, nodes[a:b + 1]]); a = b
    at = collections.defaultdict(list); [at[n].append(k) for k, b in enumerate(bits) for n in b[:2]]; done, out = set(), []; fake = -1
    def grow(k, line, tip, ids):
        while True:
            near = at[tip]
            if len(near) != 2 or near[0] == near[1]: return line, tip, ids
            q = near[0] if near[1] == k else near[1]
            if q in done or bits[q][3] != bits[k][3]: return line, tip, ids
            a, b, c, key, _, n = bits[q]
            if a != tip and key[2]: return line, tip, ids
            if a != tip: a, b, c, n = b, a, c[::-1], n[::-1]
            done.add(q); line = np.r_[line, c[1:]]; ids = ids + n[1:]; k, tip = q, b
    for k, (a, b, c, key, t, ids) in enumerate(bits):
        if k in done: continue
        done.add(k); c, b, ids = grow(k, c, b, ids)
        if not key[2]: r, a, back = grow(k, c[::-1], a, ids[::-1]); c, ids = r[::-1], back[::-1]
        whole = shapely.LineString(c); deck = key[4] and t.get('bridge', 'no') != 'no' and t.get('tunnel', 'no') == 'no' and SORT[key[0]] < 6 and whole.length <= DECK   # a short bridge of a street lies flat, as all the ground does; those of highways are in raised.json
        if whole.length < 1 or key[4] and not deck: continue
        runs = [(whole, a, b)]; hit = [] if deck else above.query(whole, predicate='intersects')
        if len(hit):
            rest = whole.difference(shapely.union_all(over[hit]))
            if whole.length - rest.length > 4:
                runs = []
                for p in sorted((p for p in shapely.get_parts(rest) if p.geom_type == 'LineString' and p.length > 6), key=lambda p: whole.project(shapely.Point(p.coords[0]))):
                    e = [a if whole.project(shapely.Point(p.coords[0])) < .05 else fake, b if whole.project(shapely.Point(p.coords[-1])) > whole.length - .05 else fake - 1]; gone.update(n for n in e if n < 0); fake -= 2; runs.append((p, *e))
        for g, a, b in runs:
            long = g.length
            if not keep(g): continue
            parts = int(np.ceil(long / 280)); cuts = [a]; pieces = []
            for q in range(parts):   # long streets in pieces, so that each lies near its square
                p = shapely.get_coordinates(shapely.ops.substring(g, long * q / parts, long * (q + 1) / parts)); pieces.append(p)
                if q < parts - 1: cuts.append(fake); fake -= 1
            cuts.append(b); legs = lambda n: len(at[n]) if n >= 0 else 2
            for q, p in enumerate(pieces): out.append(dict(c=p, a=cuts[q], b=cuts[q + 1], kind=key[0], name=key[1], one=key[2], t=t, ids=ids, deck=bool(deck), first=q == 0 and a >= 0, ends=(legs(cuts[q]), legs(cuts[q + 1])), open=[n in gone or n >= 0 and other[n] > len(at[n]) or n >= 0 and len(at[n]) == 1 and other[n] > 1 for n in (cuts[q], cuts[q + 1])]))
    return out


def houses(site, cells):
    """Outlines of the houses in site/data/m/ for the squares asked, in metres; see blocks() in site/js/shapes.js."""
    from tight import unpack
    out = []
    for name in sorted(glob.glob(f'{site}/m/*.json')):
        bi, bj = map(int, os.path.basename(name)[:-5].split('_'))
        if not any((i, j) in cells for i in range(bi * 6, bi * 6 + 6) for j in range(bj * 6, bj * 6 + 6)): continue
        for key, text in json.load(open(name)).items():
            i, j = map(int, key.split('_'))
            if (i, j) not in cells: continue
            b = np.frombuffer(unpack(text), np.uint8); boxes, shapes, corners = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
            def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
            def signed(n): v = one(n) | one(n) << 8; return np.where(v & 1, -(v + 1) // 2, v // 2)
            X, Y = np.cumsum(signed(boxes)) / 16384 * CELL, np.cumsum(signed(boxes)) / 16384 * CELL; w, d, turn = one(boxes) * .2, one(boxes) * .2, np.cumsum(one(boxes)) % 256 * np.pi / 256; at += boxes
            many = one(shapes); at += 2 * shapes; x, y = np.cumsum(signed(shapes)) * .25 + 1000, np.cumsum(signed(shapes)) * .25 + 1000; dx, dy = signed(corners) * .25, signed(corners) * .25; o = np.array([i * CELL, j * CELL])
            for q in range(boxes): c, s = np.cos(turn[q]), np.sin(turn[q]); out.append(np.array([(X[q] + u * w[q] * c - v * d[q] * s, Y[q] + u * w[q] * s + v * d[q] * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + o)
            k = 0
            for q, n in enumerate(many): out.append(np.cumsum(np.stack([np.r_[x[q], dx[k:k + n - 1]], np.r_[y[q], dy[k:k + n - 1]]], 1), 0) + o); k += n - 1
    return [h for h in out if len(h) > 2]


def walks(segs, ways, homes, floor):
    """Which side of each street has a sidewalk. From the map where it says so or draws the sidewalks of the neighbourhood; else a guess from how close the houses stand."""
    side = [w for w in ways if w[3].get('footway') == 'sidewalk']; lines = np.array([shapely.LineString(w[2].astype(float)) for w in side], object); tree = shapely.STRtree(lines); told = collections.Counter(); mids = shapely.STRtree(homes)
    for s in segs:
        g = s['g']; long = g.length; d = np.arange(min(8, long / 2), long, 12.); p = shapely.get_coordinates(shapely.line_interpolate_point(g, d)); q = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(d + 1, long))); u = q - p; u /= np.maximum(np.hypot(*u.T), 1e-9)[:, None]; n = np.c_[-u[:, 1], u[:, 0]]; got = []
        for sign in (1, -1):
            pts = shapely.points(p + sign * n * (s['w'] / 2 + 4.4)); hit = np.zeros(len(pts), bool)
            if len(lines): a, _ = tree.query(pts, predicate='dwithin', distance=4.2); hit[a] = True
            got.append(hit.mean())
        near = mids.query(g, predicate='dwithin', distance=38); s['got'] = got; s['dense'] = len(near) / max(long, 40) * 100; s['built'] = np.minimum(floor[near], 1500).sum() / 150 / max(long, 40) * 100   # houses, and floor in units of a house, to 100 m of street
    spots = shapely.STRtree(shapely.points([s['c'][len(s['c']) // 2] for s in segs])); drawn = np.array([max(s['got']) > .45 for s in segs])
    for k, s in enumerate(segs):
        t = s['t']; got = s['got']; both = t.get('sidewalk:both') or t.get('sidewalk'); l, r = t.get('sidewalk:left'), t.get('sidewalk:right'); yes = lambda v: v in ('yes', 'separate')
        if both in ('both', 'yes', 'separate') and not (l or r): s['walk'] = [True, True]; told['said by the map'] += 1
        elif both in ('left', 'right'): s['walk'] = [both == 'left', both == 'right']; told['said by the map'] += 1
        elif both in ('no', 'none') and max(got) < .3: s['walk'] = [False, False]; told['said by the map'] += 1
        elif l or r: s['walk'] = [yes(l), yes(r)]; told['said by the map'] += 1
        elif max(got) > .45: s['walk'] = [got[0] > .45, got[1] > .45]; told['drawn on the map'] += 1
        else:
            around = spots.query(s['g'], predicate='dwithin', distance=350)
            if len(around) > 5 and drawn[around].mean() > .4: s['walk'] = [False, False]; told['none drawn where most neighbours have theirs drawn'] += 1   # there the map is complete
            else: v = max(s['dense'], s['built']) > (9.5 if s['sort'] in (0, 1, 2) else 6.); s['walk'] = [v, v]; told['guessed from the houses'] += 1; s['guess'] = True
        s['curb'] = any(s['walk']) or s['dense'] > 4.5 or s['sort'] >= 4; s['lamps'] = s['sort'] >= 3 or s['dense'] > 7
    print('sidewalks:', dict(told), '| with one:', sum(any(s['walk']) for s in segs), 'of', len(segs), '| guessed yes:', sum(any(s['walk']) for s in segs if s.get('guess')))
    known = [s for s in segs if not s.get('guess') and s['sort'] == 0 and 'sidewalk' in s['t']]; print('the guess, tried on', len(known), 'neighbourhood streets where the map says: right for', sum((s['dense'] > 9.5 or s['built'] > 9.5) == any(s['walk']) for s in known))


def drives(segs, ways, homes, shapes):
    """Driveways: those on the map, and one made up for every other small house near a street."""
    tree = shapely.STRtree([s['g'] for s in segs]); out = []; real = []
    for w in ways:
        if w[3].get('service') != 'driveway': continue
        g = shapely.LineString(w[2].astype(float))
        if g.length < 5 or g.length > 90: continue
        for c in (w[2], w[2][::-1]):
            p = shapely.Point(c[0].astype(float)); k = tree.query_nearest(p, max_distance=3.)
            if len(k):
                s = segs[k[0]]; c = shapely.get_coordinates(shapely.simplify(shapely.LineString(c.astype(float)), .4)); v = c[1] - c[0]; v /= np.hypot(*v) or 1; side = 0 if (lambda q: (q[1][0] - q[0][0]) * v[1] - (q[1][1] - q[0][1]) * v[0])([shapely.get_coordinates(s['g'].interpolate(max(0, s['g'].project(p) - 1)))[0], shapely.get_coordinates(s['g'].interpolate(min(s['g'].length, s['g'].project(p) + 1)))[0]]) > 0 else 1; c[0] = c[0] + v * max(0, s['w'] / 2 - .3); out.append((c, 8 | (16 if s['walk'][side] else 0) | (1 if chance(*c[0]) < .45 and g.length > 9 else 0) | (2 if not any(s['walk']) and chance(*c[0], 1) < .8 else 0) | (4 if chance(*c[0], 2) < .25 else 0))); real.append(g); break
    made = len(out); have = shapely.STRtree(real) if real else None; taken = collections.defaultdict(list); near_ = lambda p: any(np.hypot(p[0] - q[0], p[1] - q[1]) < 4.6 for a in (-1, 0, 1) for b in (-1, 0, 1) for q in taken[int(p[0] // 5) + a, int(p[1] // 5) + b]); take = lambda p: taken[int(p[0] // 5), int(p[1] // 5)].append(p)
    for c, _ in out: take(c[0])
    ht = shapely.STRtree(shapes); area = shapely.area(shapes); mids = shapely.get_coordinates(homes)
    for k in range(len(shapes)):
        if not DRIVE['least'] < area[k] < DRIVE['most']: continue
        h = shapes[k]; near = tree.query_nearest(h, max_distance=DRIVE['far'])
        if not len(near) or have is not None and len(have.query(h, predicate='dwithin', distance=9)): continue
        s = segs[near[0]]; g = s['g']
        if s['sort'] > 3 and s['dense'] < 3: continue
        m = mids[k]; at = g.project(shapely.Point(m)); a, b = (shapely.get_coordinates(g.interpolate(v))[0] for v in (max(0, at - 1), min(g.length, at + 1))); u = b - a; u /= np.hypot(*u) or 1; n = np.array([-u[1], u[0]]); foot = shapely.get_coordinates(g.interpolate(at))[0]; off = (m - foot) @ n; sign = 1 if off > 0 else -1; c = shapely.get_coordinates(h) - m; along, deep = c @ u, c @ n * sign; e = (along.max() - along.min()) / 2; mid = (along.max() + along.min()) / 2; front = abs(off) + deep.min()
        if front < s['w'] / 2 + 2.5 or at < 6 or at > g.length - 6: continue
        first = 1 if chance(*m) < .5 else -1; done = False
        for way in (first, -first):   # beside the house, to its middle
            x = mid + way * (e + 1.9); p0 = foot + u * x + n * sign * (s['w'] / 2 - .3); p1 = foot + u * x + n * sign * (abs(off) + min(2., deep.max() * .3)); line = shapely.LineString([p0, p1])
            if not len(ht.query(line, predicate='dwithin', distance=1.55)) and not near_(p0): take(p0); out.append((np.array([p0, p1]), (16 if s['walk'][0 if sign > 0 else 1] else 0) | (1 if chance(*m, 3) < .6 else 0) | (2 if not any(s['walk']) and chance(*m, 1) < .85 else 0) | (4 if chance(*m, 2) < .22 else 0))); done = True; break
        if not done and front - s['w'] / 2 > 4.5:   # no room beside it: up to the front, where the garage would be
            x = mid + first * e * .45; p0 = foot + u * x + n * sign * (s['w'] / 2 - .3); p1 = foot + u * x + n * sign * (front - .2)
            if len(ht.query(shapely.LineString([p0, p1]), predicate='dwithin', distance=1.2)) <= 1 and not near_(p0): take(p0); out.append((np.array([p0, p1]), (16 if s['walk'][0 if sign > 0 else 1] else 0) | (1 if chance(*m, 3) < .5 and front - s['w'] / 2 > 7 else 0) | (2 if not any(s['walk']) and chance(*m, 1) < .85 else 0) | (4 if chance(*m, 2) < .3 else 0)))
    print(made, 'driveways on the map,', len(out) - made, 'made up')
    return out


def meet(segs, nodes):
    """Corners with a highway or a ramp, which halts() leaves out: signals where the map has them, else the ramp stops. Then for every corner where its curbs turn, as site/js/suburb-streets.js shapes them:
    signal masts for two of them where there are signals, and the green boards where a ramp leaves a highway."""
    lit = shapely.STRtree(shapely.points([(x, y) for _, x, y, t in nodes if t['highway'] == 'traffic_signals'])); at = collections.defaultdict(list); masts, boards, met = [], [], []; unit = lambda v: v / (np.hypot(*v) or 1)
    for s in segs:
        g = s['g']; long = g.length
        for e, n in enumerate((s['a'], s['b'])): a, b = (shapely.get_coordinates(g.interpolate(v))[0] for v in ((0, min(4, long / 2)) if e == 0 else (long, max(long / 2, long - 4)))); at[n].append(dict(s=s, e=e, p=a, v=unit(b - a), turn=np.arctan2(*(b - a)[::-1]), half=s['w'] / 2))
    for n, legs in at.items():
        if len(legs) < 3: continue
        c = legs[0]['p']; fast = [l for l in legs if l['s']['sort'] >= 6]
        if fast and len(fast) < len(legs):
            if len(lit.query(shapely.Point(c), 'dwithin', 24)): [l['s']['lit'].__setitem__(l['e'], True) for l in legs]
            else: [l['s']['halt'].__setitem__(l['e'], True) for l in fast if l['s']['sort'] == 7 and l['e'] == 1 and not any(o['s']['sort'] == 7 for o in legs if o is not l)]
        if len(fast) == len(legs):
            for l in fast:
                s = l['s']; t = s['t']
                if s['sort'] == 7 and l['e'] == 0 and s.get('first') and t.get('destination') and s['g'].length > 30:
                    words = [w.strip() for w in t['destination'].split(';') if w.strip()][:2]; road = t.get('destination:ref', '').split(';')[0].strip(); text = '|'.join(([('EXIT ' + t['junction:ref'])] if t.get('junction:ref') else []) + ([road] if road else []) + words)[:80]; p = l['p'] + l['v'] * 14 + np.array([l['v'][1], -l['v'][0]]) * (l['half'] + 2.6); any(np.hypot(p[0] - q[0], p[1] - q[1]) < 25 for q in boards[-6:]) or boards.append((p[0], p[1], np.arctan2(-l['v'][1], -l['v'][0]), text))
            continue
        legs.sort(key=lambda l: l['turn']); spots = []; [l.__setitem__('k', k) for k, l in enumerate(legs)]
        for a, b in zip(legs, legs[1:] + legs[:1]):
            d = (b['turn'] - a['turn']) % (2 * np.pi)
            if not .3 < d < np.pi - .26: continue
            h = np.sin(d / 2); r = min(TURN[max(a['s']['sort'], b['s']['sort'])], 10 * np.tan(d / 2)); p = c + (a['v'] * b['half'] + b['v'] * a['half']) / np.sin(d) + unit(a['v'] + b['v']) * (r * (1 / h - 1) + .75); spots.append((p, a, b))
        shine = any(l['s']['lit'][l['e']] for l in legs); poles = []
        if shine and spots:
            far = max(spots, key=lambda q: np.hypot(*(q[0] - spots[0][0]))); poles = [spots[0]] + ([far] if far is not spots[0] else [])
            for p, a, b in poles: masts.append((p[0], p[1], np.arctan2(-b['v'][1], -b['v'][0])))
        met.append(dict(c=c, lit=shine, spots=[(p, a['k'], b['k'], any(p is q[0] for q in poles)) for p, a, b in spots], legs=[dict(v=l['v'], half=l['half'], name=l['s']['name'], sort=l['s']['sort'], flow=(1 if l['e'] == 0 else -1) if l['s']['one'] else 0, halt=l['s']['halt'][l['e']], long=l['s']['g'].length) for l in legs]))
    print(len(masts), 'signal masts,', len(boards), 'green boards,', len(met), 'corners')
    return masts, boards, met


def number_(out, v):
    v = int(v); v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def line(out, c, o):
    q = np.round((c - o) * U).astype(int); keep = np.r_[True, np.any(np.diff(q, axis=0) != 0, 1)]; q = q[keep]; number_(out, len(q)); last = np.zeros(2, int)
    for p in q: number_(out, p[0] - last[0]); number_(out, p[1] - last[1]); last = p


if __name__ == '__main__':
    work, site = sys.argv[1:3]; far = float(sys.argv[3]) if len(sys.argv) > 3 else 40.; d = pickle.load(open(f'{work}/osm.pkl', 'rb')); town = city(); shapely.prepare(town); xs = [c for w in d['ways'][::50] for c in w[2]]; lo, hi = np.min(xs, 0) + 300, np.max(xs, 0) - 300
    cells = {(i, j) for i in range(-30, 30) for j in range(-30, 30) if np.hypot((i + .5) * CELL - HOME[0], (j + .5) * CELL - HOME[1]) < far * 1000 + 1500}; have = drawn(site, cells)
    def keep(g):
        m = shapely.get_coordinates(g.interpolate(.5, normalized=True))[0]; k = P2(m)
        if k not in cells or np.hypot(*(m - HOME)) > far * 1000 or not (lo[0] < m[0] < hi[0] and lo[1] < m[1] < hi[1]) or town.intersects(g): return False
        return k not in have or shapely.intersection(g, have[k]).length < .25 * g.length
    segs = chains(d['ways'], keep); print(len(segs), 'streets,', round(sum(shapely.LineString(s['c']).length for s in segs) / 1000), 'km')
    for s in segs:
        s['g'] = shapely.LineString(s['c']); s['sort'] = k = SORT[s['kind']]; lanes = number(s['t'].get('lanes')); s['lanes'] = lanes; w = (ONE if s['one'] else WIDE).get(k, 8.)
        if lanes > (1 if s['one'] else 2): w = max(w, lanes * LANE.get(k, 3.6) + (1.2 if k >= 4 else 2.2))
        if s['t'].get('width', '').replace('.', '').isdigit(): w = float(s['t']['width']) if 4 < float(s['t']['width']) < 30 else w
        if k >= 6: lanes = s['lanes'] = min(6, lanes) or (1 if k == 7 else (3 if s['kind'] == 'motorway' else 2) if s['one'] else 4); w = lanes * 3.6 + (3.0 if k == 7 else 3.6 if s['one'] else 2.4)   # with the shoulders
        s['w'] = min(w, 30.); s['paint'] = 0 if k >= 6 else (3 if lanes > 1 else 0) if s['one'] else 2 if lanes >= 4 else 1 if k >= 3 or lanes >= 2 and k == 2 and 'lanes' in s['t'] else 0
    own = {(i, j) for i, j in {P2(s['c'][len(s['c']) // 2]) for s in segs}}; shapes = shapely.polygons([shapely.LinearRing(h) for h in houses(site, {(i + a, j + b) for i, j in own for a in (-1, 0, 1) for b in (-1, 0, 1)})]); shapes = shapes[shapely.is_valid(shapes)]; homes = shapely.centroid(shapes); print(len(shapes), 'houses')
    walks(segs, d['ways'], homes, shapely.area(shapes))
    for s in segs:
        if s['sort'] >= 6: s['walk'] = [False, False]; s['curb'] = s['lamps'] = False
    from streets import halts   # tools/jersey: who stops at a corner
    nodes = [n for n in d['nodes'] if n[3]['highway'] in ('stop', 'traffic_signals', 'crossing')]; halts(segs, nodes); masts, boards, met = meet(segs, nodes); pickle.dump(met, open(f'{work}/corners.pkl', 'wb'))
    # crossings, at an end of a street or between corners
    where = collections.defaultdict(list); [where[n].append(k) for k, s in enumerate(segs) for n in s['ids']]; between = collections.defaultdict(list)
    for s in segs: s['cross'] = [0, 0]; s['park'] = s['sort'] <= 3 and s['curb'] and s['w'] >= 8.4 and s['dense'] > 6 and not s['deck']
    for n, x, y, t in d['nodes']:
        if t['highway'] != 'crossing' and not (t['highway'] == 'traffic_signals' and t.get('crossing') in ('marked', 'traffic_signals', 'zebra')): continue
        mark = t.get('crossing:markings') or t.get('crossing'); kind = 0 if mark in ('no', 'unmarked', 'informal') or t.get('crossing') == 'unmarked' else 1 if mark in ('lines', 'solid', 'dashes', 'traffic_signals', 'surface') else 2 if mark in ('zebra', 'ladder', 'ladder:skewed', 'zebra:double', 'zebra:bicolour', 'marked', 'uncontrolled', 'yes', 'ladder:paired', 'zebra:paired') else 0
        if not kind: continue
        for k in where.get(n, []):
            s = segs[k]; at = s['g'].project(shapely.Point(x, y)); long = s['g'].length; e = 0 if at < long / 2 else 1; gap = at if e == 0 else long - at
            if gap < 24 and s['ends'][e] >= 3: s['cross'][e] = max(s['cross'][e], kind)
            elif gap > 2 and (gap > 30 or s['ends'][e] < 3):
                a, b = (shapely.get_coordinates(s['g'].interpolate(v))[0] for v in (max(0, at - 1), min(long, at + 1))); between[P2((x, y))].append((x, y, np.arctan2(b[1] - a[1], b[0] - a[0]), s['w'], kind))
    for s in segs:   # at signals people cross on lines, if the map says nothing
        for e in (0, 1):
            if s['lit'][e] and not s['cross'][e] and s['sort'] >= 3: s['cross'][e] = 1
    rounds = collections.defaultdict(list); ends = {n: k for k, s in enumerate(segs) for n in (s['a'], s['b'])}
    for n, x, y, t in d['nodes']:
        if t['highway'] in ('turning_circle', 'turning_loop') and n in ends and (x, y) not in rounds[P2((x, y))]: s = segs[ends[n]]; rounds[P2((x, y))].append((x, y, max(8.5, min(14.5, s['w'] * 1.25))))
    posts = collections.defaultdict(list); [posts[P2(m)].append(m) for m in masts]; green = collections.defaultdict(list); [green[P2(m)].append(m) for m in boards]
    ways_ = drives(segs, d['ways'], homes, shapes); lots = collections.defaultdict(list); [lots[P2(c[0])].append((c, f)) for c, f in ways_]
    # pack: every square with its own streets and those of its neighbours that meet them
    mine = collections.defaultdict(list); at = collections.defaultdict(list)
    for k, s in enumerate(segs): s['cell'] = P2(shapely.get_coordinates(s['g'].interpolate(.5, normalized=True))[0]); mine[s['cell']].append(k); at[s['a']].append(k); at[s['b']].append(k)
    spot = {}; [spot.__setitem__(n, P2(s['c'][0 if e == 0 else -1])) for s in segs for e, n in ((0, s['a']), (1, s['b']))]; guests = collections.defaultdict(set)
    for n, legs in at.items():
        homes_ = {segs[k]['cell'] for k in legs} | {spot[n]}
        for c in homes_: guests[c].update(k for k in legs if segs[k]['cell'] != c)
    driven = set(json.load(open(f'{site}/highways.json'))) if os.path.exists(f'{site}/highways.json') else set()   # squares where site/js/bridge-traffic.js has the cars of the highways
    files = collections.defaultdict(dict); total = 0; os.makedirs(f'{site}/w', exist_ok=True); [os.remove(f) for f in glob.glob(f'{site}/w/*.json')]
    for cell in sorted(set(mine) | set(guests) | set(lots) | set(green)):
        o = np.array(cell) * CELL; b = bytearray(); rows = [(k, 0) for k in mine.get(cell, [])] + [(k, 16) for k in sorted(guests.get(cell, []))]; number_(b, len(rows))
        for k, guest in rows:
            s = segs[k]; end = [(1 if s['open'][e] else 0) | (2 if s['halt'][e] or s['lit'][e] and (not s['one'] or e == 1) else 0) | s['cross'][e] << 2 for e in (0, 1)]
            b += bytes([s['sort'] | (8 if s['one'] else 0) | (16 if s['walk'][0] else 0) | (32 if s['walk'][1] else 0) | (64 if s['curb'] else 0) | (128 if s['lamps'] else 0), int(round(s['w'] * 4)), (int('%d_%d' % s['cell'] in driven) if s['sort'] >= 6 else s['paint']) | (4 if s['park'] else 0) | (8 if s['deck'] else 0) | guest, end[0] | end[1] << 4]); line(b, shapely.get_coordinates(shapely.simplify(s['g'], .12)), o)
        own_ = lots.get(cell, []); number_(b, len(own_))
        for c, f in own_: b.append(f); line(b, c, o)
        r = rounds.get(cell, []); number_(b, len(r))
        for x, y, rad in r: number_(b, round((x - o[0]) * U)); number_(b, round((y - o[1]) * U)); number_(b, round(rad * U))
        r = between.get(cell, []); number_(b, len(r))
        for x, y, a, w, kind in r: number_(b, round((x - o[0]) * U)); number_(b, round((y - o[1]) * U)); b += bytes([int(round(a / np.pi * 256)) & 255, int(round(w * 4)), kind])
        r = posts.get(cell, []); number_(b, len(r))
        for x, y, a in r: number_(b, round((x - o[0]) * U)); number_(b, round((y - o[1]) * U)); b.append(int(round(a / np.pi * 128)) & 255)
        r = green.get(cell, []); number_(b, len(r))
        for x, y, a, text in r: number_(b, round((x - o[0]) * U)); number_(b, round((y - o[1]) * U)); q = text.encode(); b += bytes([int(round(a / np.pi * 128)) & 255, len(q)]) + q
        z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); files[cell[0] // 6, cell[1] // 6][f'{cell[0]}_{cell[1]}'] = base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()
    for (i, j), v in files.items(): t = json.dumps(v, separators=(',', ':')); total += len(t); open(f'{site}/w/{i}_{j}.json', 'w').write(t)
    json.dump(dict(cells=sorted(k for v in files.values() for k in v), about='tools/suburbs/streets.py'), open(f'{site}/w/index.json', 'w'), separators=(',', ':'))
    print(sum(map(len, files.values())), 'squares in', len(files), 'files,', round(total / 1e6, 2), 'MB;', sum(map(len, between.values())), 'crossings between corners,', sum(map(len, rounds.values())), 'turning circles')
    pickle.dump([{k: v for k, v in s.items() if k != 'g'} for s in segs], open(f'{work}/segs.pkl', 'wb'))
