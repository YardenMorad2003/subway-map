"""Large flat roofs with the steps they really have: museums, schools, hospitals, stations, markets and factories whose roof on the map was one sheet of 3,000 square metres or more.

usage: python3 tools/shapes/large.py site/data measure [PART OF A NAME]    looks at every such roof in the laser scan and writes large.json (20 minutes; needs what tools/icons/scan_tops.py needs, and $PHOTO_WORK/foot.pkl of tools/photo/footprints.py for the years)
       python3 tools/shapes/large.py site/data icons                       cuts the roofs of the drawn buildings in icons.json (tools/icons/build.py does the same by itself at its end) and moves in tops.json what stood on them
       python3 tools/shapes/large.py site/data houses                      gives the houses of d/ their steps; after steps.py, before close.py. on_roofs.py must run afterwards for what stands on them
Both can run again: a roof that has its steps already is left alone.

The laser scan of 2017 (Jersey City and Hoboken: 2014) is laid over the roofs as the map shows them. Where it lies more than 1.2 m above or below a level roof, that part becomes a level of its own, cut along the lines in which the building's walls run.
Only parts of 30 square metres and more, wider than 2.4 m, whose height most of the scan's points share within 0.9 m: so a sloping roof stays what it was, instead of becoming stairs. Left out are houses younger than the scan, those that don't agree with it, and stadiums and terminals, which are drawn by hand (BY_HAND, with some that were rebuilt since).
large.json: "drawn" has for each building its place and [height as drawn, how much higher (or lower), rings], rings as steps from corner to corner in 0.1 m, "low" names the sunken parts whose outer walls come down with them, "vault" (only the drill hall of the 13th Regiment Armory, put in by hand from the scan) an arched roof; "houses" has rows as in steps.json.
"""
import json
import os
import re
import sys
import zlib
import base64
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../icons']; FILE = HERE + '/large.json'
SHEET, STEP, LEAST, OFF, YOUNG = 3000, .5, 30, 1.2, 2015
BY_HAND = re.compile(r'Stadium|Citi Field|Arena|Terminal [0-9ABC]|New Terminal|JFK|LaGuardia|Newark (Airport|Terminal)|Statue|Garden$|Javits|Skating|Oculus|Guggenheim|Intrepid|being built|TWA|Whitehall Terminal|133-25 37th|One Manhattan Square|PENN 2|Terminal Warehouse|Pier 57|Farley|City Tech|368 Tenth|Hoboken Terminal|Harborside Plaza 5|New York Public Library')
FRONTS = re.compile(r'Metropolitan Museum|Central Library at Grand')   # their fronts are drawn by hand, also from close by: walls stay as they are
STAIRS = .62   # this share of the points of a part must lie within 0.9 m of its height


def coded(g): g = shapely.orient_polygons(g); return [np.diff(np.round(np.array(c.coords)[:-1] * 10).astype(int), axis=0, prepend=0).ravel().tolist() for c in (g.exterior, *(r for r in g.interiors if shapely.Polygon(r).area > 9))]


def shape(rings): g = shapely.make_valid(shapely.Polygon(*[(q[0], q[1:]) for q in [[np.cumsum(np.reshape(r, (-1, 2)), 0) / 10 for r in rings]]][0])); return max(shapely.get_parts(g), key=lambda q: q.area)


def polygons(g): return [q for q in shapely.get_parts(shapely.make_valid(g)) if q.geom_type == 'Polygon'] if g.geom_type != 'GeometryCollection' else [p for q in shapely.get_parts(g) for p in polygons(q)]


# ---- what there is ----

def drawn(site):
    from fold import unfolded
    d = json.load(open(f'{site}/icons.json')); v, at = unfolded(d).astype(float), 0
    for name, x, y, _, count in d['list']:
        faces, z = [], defaultdict(float)
        for _ in range(count):
            n = int(v[at + 1]); p = v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20; at += 2 + 3 * n; faces.append(p)
            if np.ptp(p[:, 2]) < .3 and p[0, 2] > 3: z[round(p[:, 2].mean(), 1)] += shapely.Polygon(p[:, :2]).area
        if z and max(z.values()) >= SHEET and not BY_HAND.search(name): yield 'drawn', name, (x, y), faces, None


def houses(site):
    from missing import load
    squares, _, P, whose, tops = load(site); A = shapely.area(P); own = defaultdict(list); wide = {whose[i] for i in np.flatnonzero((A >= SHEET) & (tops > 5))}
    for i, w in enumerate(whose):
        if w in wide: own[w].append(i)
    for (k, b), l in own.items():
        q = squares[k]; lead = int(q.lead[b]); kinds = q.kind[lead:int(q.lead[b + 1])]
        if (kinds & 7).any(): continue   # has sloping roofs already
        x0, y0, x1, y1 = shapely.union_all(P[l]).bounds; at = np.round([(x0 + x1) / 2, (y0 + y1) / 2], 1); m = l[int(A[l].argmax())]; c = shapely.point_on_surface(P[m])
        yield 'houses', f'{k} {b}', tuple(at.tolist()), [(float(tops[i]), shapely.transform(P[i], lambda c: c - at)) for i in l], (round(c.x, 1), round(c.y, 1), round(float(tops[m]), 1))


# ---- the scan ----

def raster(kind, l, X, Y):
    import scan_tops as S
    if kind == 'drawn': return S.drawn(l, X, Y)
    D = np.zeros(X.shape); turn = np.zeros(90)
    for z, g in l:
        D = np.where(shapely.contains_xy(g, X, Y), np.maximum(D, z), D)
        for q in polygons(g): c = np.diff(np.array(q.exterior.coords), axis=0); n = np.hypot(*c.T); np.add.at(turn, (np.degrees(np.arctan2(c[:, 1], c[:, 0])) % 90).astype(int) % 90, n * (n > 1))
    return D, np.radians(np.convolve(np.r_[turn[-2:], turn, turn[:2]], [.3, .7, 1, .7, .3], 'valid').argmax() + .5)


def scanned(kind, at, l, threads):
    """(X, Y, the building as drawn, the scan above its street in the same heights, the way its walls run), or None where the two don't agree."""
    import scan_tops as S
    pts = np.concatenate(l)[:, :2] if kind == 'drawn' else np.concatenate([shapely.get_coordinates(g) for _, g in l]); x0, y0 = np.floor(pts.min(0)) - 6; x1, y1 = np.ceil(pts.max(0)) + 6; w, h = int((x1 - x0) / STEP), int((y1 - y0) / STEP)
    X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * STEP, y0 + (np.arange(h) + .5) * STEP); D, turn = raster(kind, l, X, Y); on = D > 3
    for scan in [4920] if at[0] < -6350 and -9000 < at[1] < 4200 else [9306]:
        L = S.heights(threads, x0 + at[0], y0 + at[1], w, h, scan)
        for _ in range(2): L = np.where(L < -90, ndimage.grey_dilation(L, 3), L)
        if (L[on] > -90).mean() < .6: return None
    around = ~ndimage.binary_dilation(on, iterations=4) & (L > -90); core = ndimage.binary_erosion(on, iterations=3) & (L > -90)
    if around.sum() < 50 or core.sum() < 400: return None
    H = ndimage.median_filter(L - np.percentile(L[around], 15), 3)
    def level(H): n, e = np.histogram((H - D)[core], np.arange(-12, 12.5, .5)); return float(e[np.convolve(n, [1, 1, 1], 'same').argmax()] + .25)
    g = level(H); q = max(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=lambda q: (np.abs(np.roll(H, q, (0, 1)) - D - g)[core] < 1).mean() - .002 * (abs(q[0]) + abs(q[1]))); H = np.roll(H, q, (0, 1)); g = level(H); agree = (np.abs(H - D - g)[core] < 1).mean()
    if abs(g) > 3 or agree < .22: return None
    return X, Y, D, H - np.median((H - D)[core & (np.abs(H - D - g) < 1)]), turn


def parted(X, Y, D, H, turn, z):
    """The parts of the level roof at height z that lie higher or lower in the scan: [(how much, polygon)]."""
    from mass import tidy
    V = ndimage.binary_opening(np.abs(D - z) < .3, iterations=2)
    if V.sum() * STEP ** 2 < 400: return []
    c, s = np.cos(turn), np.sin(turn); R = np.array([[c, s], [-s, c]]); i = np.flatnonzero(V.ravel()); P = np.c_[X.ravel()[i], Y.ravel()[i]] @ R.T; u0, v0 = np.floor(P.min(0)) - 1; w, h = ((np.ceil(P.max(0)) + 1 - (u0, v0)) / STEP).astype(int)
    U, W = np.meshgrid(u0 + (np.arange(w) + .5) * STEP, v0 + (np.arange(h) + .5) * STEP); q = np.stack([U, W], -1) @ R; a, b = np.clip(((q[..., 0] - X[0, 0]) / STEP + .5).astype(int), 0, X.shape[1] - 1), np.clip(((q[..., 1] - Y[0, 0]) / STEP + .5).astype(int), 0, X.shape[0] - 1); inside = V[b, a]; E = np.clip(H[b, a] - z, .2 - z, 40)
    v = E[inside]; n, e = np.histogram(v, np.arange(v.min() - 1, v.max() + 1.5, .25)); n = np.convolve(n, [1, 1, 1, 1, 1], 'same'); n[np.abs(e[:-1] + .12) < OFF] = 0; level = [0.]
    while n.max() > 80: j = int(n.argmax()); level.append(float(np.median(v[np.abs(v - e[j] - .12) < .7]))); n[max(0, j - 5):j + 6] = 0
    level = np.array(sorted(level))
    if len(level) < 2: return []
    near = np.abs(E[..., None] - level).argmin(-1); near[~inside] = -1; votes = np.stack([ndimage.uniform_filter((near == k).astype(np.float32), 5) for k in range(len(level))]); near = np.where(inside, votes.argmax(0), -1)
    most = float(np.clip(.004 * inside.sum() * STEP ** 2, LEAST, 90)); near = tidy(near, level + 20, most); lab = near + 2; lines = []   # + 20: tidy() asks more of parts under 8 m
    for ax in (1, 0):
        n = (np.diff(lab, axis=ax) != 0).sum(1 - ax) * STEP; two = np.convolve(n, [.5, 1, .5], 'same'); at = []
        while two.max() > 3: j = int(two.argmax()); at.append(j + 1); two[max(0, j - 2):j + 3] = 0
        lines.append([0, *sorted(at), lab.shape[ax]])
    for y0, y1 in zip(lines[1], lines[1][1:]):
        for x0, x1 in zip(lines[0], lines[0][1:]): t = lab[y0:y1, x0:x1]; n = np.bincount(t[t > 1].ravel(), minlength=2) if (t > 1).any() else None; t[...] = n.argmax() if n is not None else 1
    lab = np.where(lab > 1, tidy(lab - 2, level + 20, .8 * most) + 2, 1); zero = int(np.flatnonzero(level == 0)[0]) + 2; out = []
    for k in np.unique(lab[(lab > 1) & (lab != zero)]):
        many, m = ndimage.label(lab == k)
        for p in range(1, m + 1):
            f = (many == p) & inside
            if f.sum() * STEP ** 2 < LEAST: continue
            d = float(np.median(E[f])); d = d if abs(d) >= OFF else level[k - 2]
            if (np.abs(E[f] - d) < .9).mean() < STAIRS or abs(d) < OFF: continue
            cells = [shapely.box(u0 + x0 * STEP, v0 + y0 * STEP, u0 + x1 * STEP, v0 + y1 * STEP) for y0, y1 in zip(lines[1], lines[1][1:]) for x0, x1 in zip(lines[0], lines[0][1:]) if many[y0, x0] == p]
            if cells: out += [(d, shapely.transform(t, lambda c: c @ R)) for t in polygons(shapely.union_all(cells))]
    return out


def lowered(parts, X, Y, D, H):
    """Which sunken parts reach the building's edge with no wall standing up there in the scan: the wall outside comes down with them."""
    out = []
    for k, (z, d, q) in enumerate(parts):
        if d >= 0: continue
        band = shapely.contains_xy(q, X, Y) & (np.abs(D - z) < .5) & ndimage.binary_dilation(D < z - .5, iterations=3)
        if band.sum() * STEP > 6 and (ndimage.grey_dilation(H, 3)[band] > z + d / 2).mean() < .5: out.append(k)
    return out


def measured(t, threads):
    kind, name, at, l, more = t; seen = scanned(kind, at, l, threads)
    if seen is None: return None
    X, Y, D, H, turn = seen; flat = defaultdict(list)
    for p in l:
        z, g = p if kind == 'houses' else (round(float(p[:, 2].mean()), 1), None) if np.ptp(p[:, 2]) < .3 else (0, None)
        if z > 3: flat[round(z, 1)].append(g if g is not None else shapely.make_valid(shapely.Polygon(p[:, :2])))
    out, done = [], []
    for z, g in sorted(flat.items(), key=lambda q: -q[0]):
        g = shapely.union_all(shapely.buffer(g, .05))
        if g.area < 400 or any(abs(z - o) < .35 for o in done): continue
        done.append(z)
        for d, q in parted(X, Y, D, H, turn, z):
            for q in polygons(shapely.intersection(q, shapely.simplify(g, .3))):
                q = shapely.simplify(q, .15)
                if q.geom_type == 'Polygon' and q.area >= LEAST and not q.buffer(-1.2).is_empty: out.append((z, round(d, 1), q))
    size, all_ = sum(q.area for *_, q in out), (D > 3).sum() * STEP ** 2
    if size < 200 or size < .05 * all_: return None
    was = np.abs(H - D); new = D.copy()
    for z, d, q in out: m = shapely.contains_xy(q, X, Y) & (np.abs(D - z) < .5); new[m] = z + d
    core = ndimage.binary_erosion(D > 3, iterations=2); was, now = (was[core] < 1).mean(), (np.abs(H - new)[core] < 1).mean()
    if now < was + .04: return None
    return dict(at=list(at), turn=round(float(np.degrees(turn)), 1), more=more, was=round(float(was), 2), now=round(float(now), 2), low=[] if FRONTS.search(name) else lowered(out, X, Y, D, H), parts=[[round(z, 1), d, *coded(q)] for z, d, q in out]), flat


def years(places):
    """The year each house was built, the later one of the city's footprints and its tax lots; 0 if they don't know the place."""
    import pandas as pd
    w = os.environ.get('PHOTO_WORK', '/tmp/w'); f = pd.read_pickle(w + '/foot.pkl'); number = lambda v: pd.to_numeric(v, errors='coerce').fillna(0).values; lot = lambda v: v.astype(str).str.split('.').str[0]
    G = shapely.from_wkb(f.g.values); y = number(f.construction_year); l = pd.read_csv(w + '/raw/pluto.csv', dtype=str, usecols=['bbl', 'yearbuilt']); y = np.maximum(y, lot(f.base_bbl).map(dict(zip(lot(l.bbl), number(l.yearbuilt)))).fillna(0).values)
    i, j = shapely.STRtree(G).query(shapely.buffer(shapely.points(places), 8), predicate='intersects'); out = np.zeros(len(places)); near = shapely.area(shapely.intersection(G[j], shapely.buffer(shapely.points(np.array(places)[i]), 8))) > 60; np.maximum.at(out, i[near], y[j[near]]); return out


def house(r, flat):
    """A row for steps.put(): the whole roof, with its new levels."""
    a = np.radians(r['turn']); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); cuts = [(z, d, shape(g)) for z, d, *g in r['parts']]; level = defaultdict(list)
    for z, g in flat.items():
        rest = shapely.union_all(shapely.buffer(g, .02, join_style='mitre'))
        for z_, d, q in cuts:
            if abs(z - z_) > .35: continue
            p = shapely.intersection(rest, q); rest = shapely.difference(rest, q)
            if z + d > 3.2: level[round(z + d, 1)].append(p)
        level[z].append(rest)
    flats = []
    for z, l in sorted(level.items()):
        for q in polygons(shapely.union_all(l)):
            q = shapely.simplify(shapely.buffer(shapely.buffer(shapely.transform(q, lambda c: c @ R.T), -.2, join_style='mitre'), .2, join_style='mitre'), .12)
            flats += [[round(z * 10), *coded(p)] for p in polygons(q) if p.area > 12]
    x, y, had = r['more']; return dict(x=x, y=y, had=had, at=r['at'], turn=r['turn'], flats=flats)


# ---- the drawn buildings ----

def near_solid(styles, colour):
    """The wall without windows that looks most like this colour: no new rows, the table of styles is nearly full."""
    if not hasattr(near_solid, 'rows') or near_solid.of != len(styles): near_solid.of = len(styles); near_solid.rows = [(k, np.array(s[8:11])) for k, s in enumerate(styles) if k and s[2] == 3 and s[11] < .12 and not s[7]]
    return min(near_solid.rows, key=lambda r: float(np.abs(np.sqrt(r[1]) - np.sqrt(colour)).sum()))[0]


def drop(faces, cuts, level):
    """The building's outer walls, where a sunken part of the roof reaches them, brought down to it with their parapets. cuts: [(height, how much, area)], level: [(height, area)] of all level roofs."""
    own = shapely.STRtree([g for _, g in level])
    for z, d, q in cuts:
        near = q.buffer(1); shapely.prepare(near); out = []
        for s, p in faces:
            lo, hi = p[:, 2].min(), p[:, 2].max(); x0, y0 = p[:, :2].min(0); x1, y1 = p[:, :2].max(0); a, b, c, e = near.bounds
            if hi < max(z - 4, z + d + .1) or hi > z + 2.6 or x1 < a or x0 > c or y1 < b or y0 > e: out.append((s, p)); continue
            if hi - lo < .3:   # the top of a parapet
                if hi < z + .3: out.append((s, p)); continue
                g = shapely.make_valid(shapely.Polygon(p[:, :2])); on = shapely.intersection(g, near)
                if on.area < .05: out.append((s, p)); continue
                for piece, up in ((on, d), (shapely.difference(g, near), 0)):
                    for t in polygons(piece):
                        for t in [t] if not len(t.interiors) else shapely.get_parts(shapely.constrained_delaunay_triangles(t)):
                            if t.area > .02: c_ = np.array(shapely.orient_polygons(t).exterior.coords)[:-1, :2]; out.append((s, np.c_[c_, np.full(len(c_), hi + up)]))
                continue
            i, j = np.unravel_index(np.hypot(*(p[:, None, :2] - p[None, :, :2]).transpose(2, 0, 1)).argmax(), (len(p), len(p))); o = p[i, :2]; way = p[j, :2] - o; long = np.hypot(*way)
            if long < .05 or np.abs((p[:, 0] - o[0]) * way[1] - (p[:, 1] - o[1]) * way[0]).max() / long > .3:   # not upright
                if lo > z - .35 and near.contains(shapely.Point(p[:, :2].mean(0))): p = p + (0, 0, d)
                out.append((s, p)); continue
            way = way / long; u = (p[:, :2] - o) @ way; line = shapely.LineString([o, o + way * long]); part = [sorted(float((np.array(c) - o) @ way) for c in (g.coords[0], g.coords[-1])) for g in shapely.get_parts(shapely.intersection(line, near)) if g.geom_type == 'LineString' and not g.is_empty]
            part = [(0 if a < 1.05 else a, long if b > long - 1.05 else b) for a, b in part if b - a > min(1.5, .6 * long)]
            if hi < z - .35 and any(hi - 1.2 < level[k][0] < hi + .2 for k in own.query(line.buffer(.4), 'intersects')): part = []   # the wall of a lower wing
            if not part or (lo > z - .35 and hi - lo > 2.6): out.append((s, p)); continue
            flat = shapely.make_valid(shapely.Polygon(np.c_[u, p[:, 2]])); turned = shapely.Polygon(np.c_[u, p[:, 2]]).exterior.is_ccw; at = 0
            def put(g, up=0):
                for t in polygons(g):
                    if t.area < .02: continue
                    c = np.array(shapely.orient_polygons(t).exterior.coords)[:-1]; c = c if turned else c[::-1]; out.append((s, np.c_[o + c[:, :1] * way, c[:, 1] + up]))
            for a, b in part:
                if a > at + .01: put(shapely.intersection(flat, shapely.box(at, -99, a, 999)))
                here = shapely.intersection(flat, shapely.box(a, -99, b, 999)); at = b
                if lo > z - .35: put(here, d)
                else: put(shapely.intersection(here, shapely.box(-1, -99, long + 1, hi + d)))
            if at < long - .01: put(shapely.intersection(flat, shapely.box(at, -99, long + 1, 999)))
        faces = out
    return faces


def recut(faces, parts, styles, low=(), vault=None):
    """faces: [(style, corners)] of a building; the same with its roofs in steps. low: the numbers of the parts whose outer walls come down with them. vault: [turn in degrees, from, to, [across, height], ...], an arched roof over the part that was sunk for it."""
    area = defaultdict(float)
    for s, p in faces:
        if s and styles[s][2] != 3 and np.ptp(p[:, 2]) > 2: area[s] += np.ptp(p[:, 2]) * np.hypot(*np.ptp(p[:, :2], axis=0))
    main = max(area, key=area.get) if area else None; s = styles[main] if area else None; wall = near_solid(styles, np.clip(np.array(s[8:11]) * .9, .05, .6) if s and s[11] < .3 and max(s[8:11]) > .05 else np.array((.27, .26, .24))); faces = list(faces); new = []
    level = [(k, float(p[:, 2].mean()), shapely.make_valid(shapely.Polygon(p[:, :2]))) for k, (_, p) in enumerate(faces) if np.ptp(p[:, 2]) < .3]; tree = shapely.STRtree([g for *_, g in level]); gone, left = {}, defaultdict(list)
    cuts = [(z, d, shape(r)) for z, d, *r in parts]
    if np.mean([any(abs(level[i][1] - z - d) < .15 for i in tree.query(shapely.point_on_surface(q), 'within')) for z, d, q in cuts]) > .6: return None   # done before
    tall = [(z, shapely.Point(p[:, :2].mean(0)).buffer(6)) for p in (p for _, p in faces) if (z := p[:, 2].max()) > min(c[0] for c in cuts) + 8]
    false = {k for k, c in enumerate(cuts) if (c[1] > 8 and c[2].area < 200 and any(z > c[0] + .5 * c[1] and g.intersects(c[2]) for z, g in tall))}   # a chimney that is drawn already
    for z in {cuts[k][0] for k in low}:   # narrow strips of the old roof between a sunken part and the edge go down with it
        own = shapely.union_all([g for _, h, g in level if abs(h - z) < .3]); rest = shapely.difference(own, shapely.union_all([q.buffer(.02) for h, _, q in cuts if abs(h - z) < .3])); thin = shapely.difference(rest, rest.buffer(-.9).buffer(1, join_style='mitre')); own = own.buffer(-.05).exterior if own.geom_type == 'Polygon' else own.boundary
        for t in polygons(thin):
            if t.area < .05 or not t.buffer(.2).intersects(own): continue
            k = max(low, key=lambda k: shapely.intersection(cuts[k][2], t.buffer(.1)).area if abs(cuts[k][0] - z) < .3 else 0); q = cuts[k][2]
            if shapely.intersection(q, t.buffer(.1)).area > .05: cuts[k] = (*cuts[k][:2], max(polygons(shapely.union_all([q, t.buffer(.06, join_style='mitre')])), key=lambda g: g.area))
    low = [k for k in low if k not in false]; every, cuts = cuts, [c for k, c in enumerate(cuts) if k not in false]
    pieces = lambda g: [q for q in polygons(g) if q.area > .05]
    for z, d, q in cuts:
        if d < 0: [gone.setdefault(level[i][0], [level[i][2]]).append(q) for i in tree.query(q, 'intersects') if abs(level[i][1] - z) < .3]
    for k, (g, *holes) in gone.items():
        zs = float(faces[k][1][:, 2].mean())
        for r in pieces(shapely.difference(g, shapely.union_all(holes))): left[k] += [(faces[k][0], np.c_[np.array(t.exterior.coords)[:3], [zs] * 3]) for t in ([r] if len(r.exterior.coords) == 4 and not len(r.interiors) else shapely.get_parts(shapely.constrained_delaunay_triangles(r))) if t.area > .02]
    faces = drop([f for k, f in enumerate(faces) if k not in gone], [(z, d, q) for k in low for z, d, q in [every[k]]], [(z, g) for _, z, g in level]) + [f for l in left.values() for f in l]
    for n, (z, d, q) in enumerate(cuts):
        q = shapely.orient_polygons(q); top = z + d; whole = not len(q.interiors) and q.convex_hull.area < q.area + .5
        for t in [q] if whole else shapely.get_parts(shapely.constrained_delaunay_triangles(q)): new.append((0, np.c_[np.array(shapely.orient_polygons(t).exterior.coords)[:-1, :2], [top] * (len(t.exterior.coords) - 1)]))
        for ring in (q.exterior, *q.interiors):
            c = np.array(ring.coords)
            for a, b in zip(c, c[1:]):
                l = np.hypot(*(b - a))
                if l < .1: continue
                m = (a + b) / 2 + np.array([(b - a)[1], -(b - a)[0]]) / l * .4; other = [z_ + d_ for z_, d_, o in cuts if abs(z_ - z) < .3 and o.contains(shapely.Point(m))]; foot = other[0] if other else z
                if d < 0 and not other and not any(abs(level[i][1] - z) < .3 for i in tree.query(shapely.Point(m), 'within')): continue   # at the edge of the building its own wall stands there
                lo, hi = sorted((foot, top))
                if hi - lo > .2 and (top > foot or not other): new.append((main if hi - lo > 6 and s else wall, np.array([(*a, lo), (*b, lo), (*b, hi), (*a, hi)] if top > foot else [(*b, lo), (*a, lo), (*a, hi), (*b, hi)])))
    if vault:
        a = np.radians(vault[0]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); at = lambda u, v, z: (*(np.array([u, v]) @ R), z); u, w, line = vault[1], vault[2], vault[3:]
        for (v, z), (v_, z_) in zip(line, line[1:]):
            new.append((0, np.array([at(u, v, z), at(w, v, z), at(w, v_, z_), at(u, v_, z_)]))); e = line[0][1] - .1; new += [(wall, np.array([at(w, v, e), at(w, v_, e), at(w, v_, z_), at(w, v, z)])), (wall, np.array([at(u, v_, e), at(u, v, e), at(u, v, z), at(u, v_, z_)]))]
    return faces + new


def stepped(all_):
    """For tools/icons/build.py, on the finished buildings, just before they are saved."""
    from kit import STYLES
    held = json.load(open(FILE))['drawn'] if os.path.exists(FILE) else {}; n = 0
    for b in all_:
        r = held.get(b.name)
        if r and np.hypot(b.x - r['at'][0], b.y - r['at'][1]) < 1 and (f := recut(b.faces, r['parts'], STYLES, r['low'], r.get('vault'))): b.faces = f; n += 1
    print(n, 'large roofs have their steps')


def icons(site):
    from fold import folded, unfolded
    path = f'{site}/icons.json'; d = json.load(open(path)); v, at, out, rows, done = unfolded(d), 0, [], [], []; held = json.load(open(FILE))['drawn']
    for name, x, y, high, count in d['list']:
        begin = at; r = held.get(name)
        if not r:
            for _ in range(count): at += 2 + 3 * int(v[at + 1])
            out.append(v[begin:at]); rows.append([name, x, y, high, count]); continue
        faces = []
        for _ in range(count): n = int(v[at + 1]); faces.append((int(v[at]), v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20)); at += 2 + 3 * n
        new = recut(faces, r['parts'], d['styles'], r['low'], r.get('vault')) if np.hypot(x - r['at'][0], y - r['at'][1]) < 1 else None
        if not new: out.append(v[begin:at]); rows.append([name, x, y, high, count]); continue
        out.append(np.concatenate([np.r_[s, len(p), np.round(p * 20).astype(int).ravel()] for s, p in new]).astype(np.int16)); rows.append([name, x, y, high, len(new)]); done.append((x, y, r['parts'])); high_ = max(p[:, 2].max() for _, p in new); rows[-1][3] = round(float(high_), 1)
    d['list'] = rows; d['faces'] = folded(np.concatenate(out), rows); json.dump(d, open(path, 'w'), separators=(',', ':'), ensure_ascii=False); print(len(done), 'large roofs of drawn buildings have their steps'); settled(site, done)


def settled(site, done):
    """What tops.json put on these roofs goes up or down with them; what the scan had there because the roof was too low goes."""
    path = f'{site}/tops.json'; T = json.load(open(path)); cuts = [(z, d, shapely.transform(shape(r), lambda c: c + (x, y))) for x, y, parts in done for z, d, *r in parts]
    if not cuts: return
    tree = shapely.STRtree([g for *_, g in cuts]); moved = gone = 0
    for k, text in T.items():
        b = np.frombuffer(zlib.decompress(base64.b64decode(text), -15), np.uint8).copy(); n = int(np.frombuffer(b[:4].tobytes(), '<u4')[0])
        if not n: continue
        # Ten planes a byte wide follow for z, x, y (low byte, then high byte), half width, half depth, turn, height; what comes behind them is kept as it is.
        rows = b[4:].reshape(-1, n).copy(); z, x, y = (rows[q].astype(int) | rows[q + 1].astype(int) << 8 for q in (0, 2, 4)); high = rows[9].astype(int); keep = np.ones(n, bool); corner = np.array([int(v) for v in k.split('_')]) * 2000
        i, j = tree.query(shapely.points(np.c_[x, y] / 10 + corner), 'within')
        for t, c in zip(i, j):
            zc, d, _ = cuts[c]
            if abs(z[t] / 10 - zc) > .5: continue
            if d > 0 and high[t] / 10 < d + 1.5 and not rows[8, t] % 2: keep[t] = False; gone += 1   # it was this part of the roof; an odd turn marks a real machine from the city's list (machines.py)
            else: z[t] += round(d * 10); high[t] -= round(d * 10) if d > 0 and not rows[8, t] % 2 else 0; moved += 1
        if not len(i): continue
        rows[0], rows[1], rows[9] = z & 255, z >> 8, high; f = zlib.compressobj(9, zlib.DEFLATED, -15); T[k] = base64.b64encode(f.compress(np.array([keep.sum()], '<u4').tobytes() + rows[:, keep].tobytes()) + f.flush()).decode()
    json.dump(T, open(path, 'w'), separators=(',', ':')); print(moved, 'things moved with their roof,', gone, 'gone')


if __name__ == '__main__':
    site, what, *only = sys.argv[1:]
    if what == 'icons': icons(site)
    elif what == 'houses': import steps; print(steps.put(site, json.load(open(FILE))['houses']), 'large houses of d/ have their steps')
    else:
        todo = [t for t in (*drawn(site), *houses(site)) if not only or only[0].lower() in t[1].lower()]; threads = ThreadPoolExecutor(24); old = json.load(open(FILE)) if os.path.exists(FILE) and only else dict(drawn={k: r for k, r in json.load(open(FILE))['drawn'].items() if 'vault' in r} if os.path.exists(FILE) else {}, houses=[]); skip = years([t[4][:2] if t[4] else t[2] for t in todo]) >= YOUNG; print(len(todo), 'large roofs,', int(skip.sum()), 'younger than the scan', flush=True); n = 0
        def one(t):
            try: return t, measured(t, threads)
            except Exception as e: print(t[1], repr(e)[:200], flush=True); return t, None
        with ThreadPoolExecutor(6) as work:
            for t, r in work.map(one, [t for t, s in zip(todo, skip) if not s]):
                if not r: continue
                r, flat = r; n += 1; print(f"{t[1][:50]:50s} {t[2]} agrees {r['was']} -> {r['now']}, {len(r['parts'])} parts", flush=True)
                if t[0] == 'drawn': r.pop('more'); old['drawn'][t[1]] = r if 'vault' not in old['drawn'].get(t[1], {}) else old['drawn'][t[1]]
                else: old['houses'].append(house(r, flat))
        json.dump(old, open(FILE, 'w'), separators=(',', ':'), ensure_ascii=False); print(n, 'roofs with steps,', os.path.getsize(FILE) // 1024, 'KB')
