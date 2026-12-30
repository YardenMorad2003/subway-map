"""Puts back the houses that the map leaves out although they stand there, most of them above a subway tunnel.

usage: python3 tools/shapes/missing.py WORK site/data [<data/metro>/tracks.json]
WORK is filled by tools/windows/fetch.sh. Needs numpy pandas scipy and shapely, and for the roofs numba pyogrio pyproj opencv-python-headless. Safe to run again: whatever stands there by then is left alone. Needed again after pack.py; clear.py, on_roofs.py and the like may run before or after.

gather.py used to drop every building that touches a subway line, tunnels included, so that whole blocks along Broadway in SoHo were a blurred photo of roofs. This program compares the city's list
of buildings with what d/, icons.json and landmarks.json draw, and adds what is missing: everything on or next to a track, and anywhere else what is over 14 m high (mostly newer than the city's model).
Houses in the way of trains on a raised line, in an open cut or on a railroad in the open stay out, except those of stand.json: 94 houses, by the city's numbers for them, that were looked at one by one
in the city's photo of 2024 and stand there with a roof (some over a tunnel's mouth or beside the tracks, some lower than 14 m). With a number behind it a house gets that height instead of the city's, by guess: the
low wing of Glenn Gardens, for which the list has the height of the tower. `no` names 12 on the list that are no houses:
empty lots in the photo, a tank, stairs of raised stations, the arch of the Manhattan Bridge, the New York State Pavilion. `higher` names 17 houses that were rebuilt or finished since the model: the low one of before is taken out, the new one gets the city's height.
Real: the outline, the height and the year, and the steps of the roof where the city's model of 2014 knows the house (DA_WISE_Multipatch.zip of fetch.sh, unpacked in WORK/shapes/model); without it, and
for newer houses, the roof is one flat piece. By rule, as for all others: which walls look onto a street, and the style (tools/windows/styles.py). Borrowed from the most similar house nearby: the two
colours, and whether there are shops. Machines and tanks on these roofs come from other programs.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile
import zlib
from types import SimpleNamespace

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', d) for d in ('icons', 'windows', 'photo', '')]
from tight import pack, signed, steps, two, unpack

CELL, KX, KY = 2000, 84478, 111049
TALL, WIDE, EDGE = 16, 1500, np.array([0, 2, 4, 6])   # which ones are seen from far off, as in pack.py


def load(site):
    """All houses of d/: the squares, the file of each, all roofs as polygons, whose they are, and how high each lies."""
    squares, files, P, whose, tops = {}, {}, [], [], []
    for f in glob.glob(f'{site}/d/*.json'):
        for k, v in json.load(open(f)).items(): q = squares[k] = Square(v); files[k] = f; g, of = q.shapes(np.array([int(v) for v in k.split('_')]) * CELL); P.append(g); whose += [(k, b) for b in of]; tops.append(q.top[q.n > 2] / 10)
    return squares, files, np.concatenate(P), whose, np.concatenate(tops)


def buried(net, under):
    """For each piece of track, in the order of net['tracks']: does it lie in a tunnel? It does if it is not raised and the stations nearest to its ends are below the ground."""
    N = np.reshape(net['nodes'], (-1, 3)); S = net['stations']; deep = np.isin([s[0] for s in S], under['stations']); low = (N[:, 2] <= 4) & deep[cKDTree([s[2:4] for s in S]).query(N[:, :2])[1]]
    return [low[ids[:-1]] & low[ids[1:]] for _, _, ids in net['tracks']]


def strips(site, rails=None):
    """The ground that tracks take up: (all that gather.py kept free, what a train needs on raised lines, the same in open cuts and on the ground)."""
    net = json.load(open(f'{site}/network.json')); N = np.reshape(net['nodes'], (-1, 3)) / 10; wide, raised, cut = [], [], []
    for (lanes, _, ids), low in zip(net['tracks'], buried(net, json.load(open(f'{site}/under.json' if os.path.exists(f'{site}/under.json') else f'{HERE}/../../site/data/under.json')))):
        l = shapely.linestrings(np.stack([N[ids[:-1], :2], N[ids[1:], :2]], 1)); up = np.maximum(N[ids[:-1], 2], N[ids[1:], 2]) > .4; half = 8.6 if lanes == 4 else 4.4; wide += list(shapely.buffer(l, half + 1, cap_style='flat')); g = shapely.buffer(l, half - .6, cap_style='flat'); raised += list(g[up & ~low]); cut += list(g[~up & ~low])
    for t in json.load(open(rails))['tracks'] if rails else []:
        if t.get('tunnel') in (None, 'no') and len(t['line']) > 1: l = shapely.LineString([((x + 73.95) * KX, (y - 40.73) * KY) for x, y in t['line']]); wide.append(shapely.buffer(l, 3.5, cap_style='flat')); (raised if t.get('bridge') else cut).append(shapely.buffer(l, 2, cap_style='flat'))
    return [np.array(v) for v in (wide, raised, cut)]


def taken(G, strip):
    """How much of each outline lies on the strips, in square metres."""
    i, j = shapely.STRtree(strip).query(G, predicate='intersects'); return np.bincount(i, shapely.area(shapely.intersection(G[i], strip[j])), len(G))


def in_the_way(G, area, high, site, rails=None):
    """Which outlines touch the ground that tracks take up, and which of them really stand in the way of trains. Tunnels don't count, nor does an open cut for a tower: that was built over it."""
    wide, raised, cut = strips(site, rails); touch = np.isin(np.arange(len(G)), shapely.STRtree(wide).query(G, predicate='intersects')[0]); t = np.flatnonzero(touch); room = np.clip(.01 * area[t], 4, 40); bad = np.zeros(len(G), bool)
    bad[t] = (taken(G[t], raised) > room) | (taken(G[t], cut) > room) & (high[t] < 30); return touch, bad


class Square:
    """The columns of one square of d/, see pack.py, and new houses at their end."""
    def __init__(self, text):
        b = np.frombuffer(unpack(text), np.uint8); B, R, C, S, F, T, styled = (int(v) for v in np.frombuffer(b[:28].tobytes(), '<u4')); at = 28
        def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
        def double(n): return one(n) | one(n) << 8
        def back(n): v = double(n); return np.where(v & 1, -(v + 1 >> 1), v >> 1)
        self.roofs, self.wall, self.face, self.many, self.small = (one(B) for _ in range(5)); self.n, self.top, self.kind = double(R), double(R), one(R); self.x, self.y = back(C), back(C); self.edge = (one(-(-C // 4))[:, None] >> EDGE & 3).ravel()[:C]
        self.foot = double(F); self.sloping = one(3 * S); self.things = one(9 * T); self.style = one(B if styled else 0); self.row = one(max(0, styled - 1)); assert at == len(b); self.styled = styled
        self.first = np.r_[0, np.cumsum(self.n)]; lead = np.r_[0, np.cumsum(self.roofs)]; self.start = np.cumsum(np.c_[self.x, self.y][self.first[lead[:-1]]], 0); self.lead = lead

    def shapes(self, corner):
        """Every roof as a polygon in map metres, and the building it belongs to."""
        d = np.c_[self.x, self.y].astype(np.int64); first, n = self.first[:-1], self.n; of = np.repeat(np.arange(len(self.roofs)), self.roofs); four = first[n == 4]; d[four + 3] -= d[four + 1]; begin = self.start[of] + np.where(np.isin(np.arange(len(n)), self.lead)[:, None], 0, d[first]); d[first] = 0
        run = np.cumsum(d, 0); at = np.repeat(np.arange(len(n)), n); p = (run - run[first][at] + begin[at]) / 10 + corner; ok = n > 2; keep = ok[at]
        return shapely.make_valid(shapely.polygons(shapely.linearrings(p[keep], indices=(np.cumsum(ok) - 1)[at[keep]]))), of[ok]

    def add(self, rings, wall, face, small, style):
        """rings: [(corners in 0.1 m from the square's corner, foot of the wall under each edge in metres or nan for none, height in metres, which edges look onto a street)]"""
        last = self.start[-1] if len(self.start) else np.zeros(2, int); begin = rings[0][0][0]; xy = []
        for k, (p, *_) in enumerate(rings):
            d = np.diff(p, axis=0, prepend=p[:1]); d[0] = p[0] - begin if k else begin - last
            if len(p) == 4: d[3] = p[3] - (p[0] + p[2] - p[1])
            xy.append(d)
        xy = np.concatenate(xy); grow = lambda name, v: setattr(self, name, np.r_[getattr(self, name), v]); grow('x', xy[:, 0]); grow('y', xy[:, 1]); foot = np.concatenate([f for _, f, _, _ in rings]); grow('edge', np.select([np.isnan(foot), foot > 0, np.concatenate([e for *_, e in rings])], [1, 2, 3], 0)); grow('foot', np.round(foot[foot > 0] * 10).astype(np.int64)); self.start = np.r_[self.start, [begin]]
        for name, v in dict(roofs=len(rings), wall=wall, face=face, many=0, small=small, n=[len(p) for p, *_ in rings], top=[round(h * 10) for _, _, h, _ in rings], kind=[8 * (9 if h > 6 and shapely.Polygon(p).area > 4000 else 3) for p, _, h, _ in rings]).items(): grow(name, v)
        if self.styled: grow('style', style & 127)   # + 128 means that it shares a number with its row, which would need an entry in `row`: a house set anew stands alone

    def text(self):
        byte = lambda v: np.asarray(v).astype(np.uint8).tobytes(); e = np.pad(self.edge, (0, -len(self.edge) % 4)).reshape(-1, 4); head = np.array([len(self.roofs), len(self.n), len(self.x), len(self.sloping) // 3, len(self.foot), len(self.things) // 9, self.styled], '<u4').tobytes()
        return pack(head + b''.join(byte(v) for v in (self.roofs, self.wall, self.face, self.many, self.small)) + two(self.n) + two(self.top) + byte(self.kind) + two(signed(self.x).astype(np.int64)) + two(signed(self.y).astype(np.int64)) + byte((e << EDGE).sum(1)) + two(self.foot) + b''.join(byte(v) for v in (self.sloping, self.things, self.style, self.row)))


def ring(q):
    """A polygon as one ring, counterclockwise, with a slit to each courtyard, and the foot of the wall under each edge (none along slits)."""
    a = np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]; foot = np.zeros(len(a))
    for hole in q.interiors:
        if shapely.Polygon(hole).area < 6: continue
        b = np.array(hole.coords)[:-1]; b = b[::-1] if hole.is_ccw else b; far = np.hypot(*(a[:, None] - b[None]).transpose(2, 0, 1)); i, j = np.unravel_index(far.argmin(), far.shape); none = [np.nan]
        a = np.concatenate([a[:i + 1], b[j:], b[:j + 1], a[i:]]); foot = np.concatenate([foot[:i], none, np.zeros(len(b)), none, foot[i:]])
    return a, foot


def models(W, G, high, year):
    """The roofs of the houses that the city's model of 2014 knows and that still have that height: {number: [(corners, feet, height)]}."""
    os.environ['PHOTO_WORK'] = W; sys.path.insert(0, HERE); sys.modules.pop('roofs', None)   # tools/photo has a roofs.py, too
    from roofs import tidy; from gather import pieces; from model import AREAS, ground, read; best, out = np.full(len(G), .7), {}
    for area in AREAS:
        if not os.path.exists(f'{W}/shapes/da{area}.npz'): read(area)
        P, n, base, top, _, _ = ground(area); P = shapely.from_wkb(P); i, j = shapely.STRtree(P).query(G, predicate='intersects'); both = shapely.area(shapely.intersection(G[i], P[j])); share = both / (shapely.area(G[i]) + shapely.area(P[j]) - both); off = np.abs(top[j] - base[j] - high[i]); ok = (share > .7) & ((off < np.maximum(3.5, .15 * high[i])) | (year[i] < 2013) & (off < np.maximum(8, .35 * high[i])))
        if not ok.any(): continue
        d = pieces(area); at = np.r_[0, np.cumsum(d['n'])]
        for i, j, share in zip(i[ok], j[ok], share[ok]):
            if share <= best[i]: continue
            p = np.flatnonzero(d['b'] == n[j]); c = np.concatenate([np.arange(at[q], at[q + 1]) for q in p]) if len(p) else p
            if not len(p): continue
            m, xy, low = tidy(d['n'][p] * np.where(d['ccw'][p], 1, -1), d['xy'][c], d['low'][c].astype(float) - base[j], 1.5); rings, a = [], 0
            for q in np.flatnonzero(m): f = low[a:a + m[q]]; f = np.where(f >= .5, np.maximum(f - 1.5, 0), f); f[f < 1] = 0; rings.append((xy[a:a + m[q]] / 10, f, d['top'][p[q]] - base[j])); a += m[q]
            if rings: best[i] = share; out[i] = sorted(rings, key=lambda r: -shapely.Polygon(r[0]).area)[:120]
    return out


def streetward(rings, tree, lines):
    """For each ring, which edges look onto a street less than 42 m away with no house in between, as in tools/walls/streets.py."""
    out = []
    for a, foot, _ in rings:
        b = np.roll(a, -1, 0); v = b - a; l = np.hypot(*v.T); n = np.c_[v[:, 1], -v[:, 0]] / np.maximum(l, .01)[:, None]; look = np.zeros(len(a), bool)
        for k in np.flatnonzero((foot == 0) & (l > 1.5)):
            m = (a[k] + b[k]) / 2 + n[k] * .6; p = shapely.Point(m)
            for s in lines.query(p, predicate='dwithin', distance=42):
                way = shapely.shortest_line(p, lines.geometries[s]); c = shapely.get_coordinates(way); d = c[1] - c[0]
                if way.length > 2 and d @ n[k] > .6 * way.length and not len(tree.query(shapely.LineString([c[0] + d / way.length, c[1]]), predicate='intersects')): look[k] = True; break
        out.append(look)
    return out


def far(site, l):
    """Adds outlines and heights to f/, what is seen from further away; tools/tight.py describes the bytes."""
    from fit import drop; files, stay = {}, {}
    for g, h in l: c = np.array(g.exterior.coords)[:-1]; i, j = (int(v // CELL) for v in c.mean(0)); files.setdefault(f'{i // 12}_{j // 12}', {}).setdefault(f'{i}_{j}', []).append((c, h))
    for name, squares in files.items():
        f = f'{site}/f/{name}.json'; d = json.load(open(f)) if os.path.exists(f) else {}
        for k, new in squares.items():
            mid = (np.array([int(v) for v in k.split('_')]) + .5) * CELL; b = np.frombuffer(unpack(d[k]) if k in d else bytes(12), np.uint8); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
            def raw(n): nonlocal at; at += n; return b[at - n:at]
            def double(n): v = raw(2 * n).astype(np.int64); return v[:n] | v[n:] << 8
            back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2); boxes = raw(8 * B).tobytes(); n, high, x, y, u, w = raw(S), double(S), np.cumsum(back(double(S))), np.cumsum(back(double(S))), double(E), double(E); assert at == len(b)
            p = [np.round((c - mid) * 4).astype(np.int64) for c, _ in new]; e = signed(np.concatenate([np.diff(q, axis=0) for q in p])).astype(np.int64); n = np.r_[n, [len(q) for q in p]]; u, w = np.r_[u, e[:, 0]], np.r_[w, e[:, 1]]
            if B + S: stay[k] = B + S, np.minimum(np.arange(B + len(n)), B + S - 1)   # in the lists that hold a byte for each house a new one takes after the last
            d[k] = pack(np.array([B, len(n), len(u)], '<u4').tobytes() + boxes + n.astype(np.uint8).tobytes() + two(np.r_[high, [round(h * 10) for _, h in new]]) + two(steps(np.r_[x, [q[0, 0] for q in p]])) + two(steps(np.r_[y, [q[0, 1] for q in p]])) + two(u) + two(w))
        json.dump(d, open(f, 'w'), separators=(',', ':'))
    drop(site, 'f', stay)


if __name__ == '__main__':
    W, site = sys.argv[1:3]; import clear; from styles import ID, NAMES, pick; known = json.load(open(f'{HERE}/stand.json')); squares, files, P, whose, tops = load(site); hulls = [shapely.convex_hull(shapely.MultiPoint(np.reshape(m['v'], (-1, 3))[:, :2] / 10 + (m['x'] / 10, m['y'] / 10))) for m in json.load(open(f'{site}/landmarks.json'))]; drawn = np.concatenate([P, clear.drawn(site), hulls]); tree = shapely.STRtree(drawn)
    D = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(glob.glob(f'{W}/raw/foot.*.csv'))], ignore_index=True); D = D[D.the_geom.notna()].drop_duplicates('the_geom').reset_index(drop=True); G = shapely.make_valid(shapely.transform(shapely.from_wkt(D.the_geom.values), lambda p: (p - (-73.95, 40.73)) * (KX, KY)))
    bins = D.bin.fillna('').str.split('.').str[0]; area, high, year = shapely.area(G), pd.to_numeric(D.height_roof, errors='coerce').fillna(0).values * .3048, pd.to_numeric(D.construction_year, errors='coerce').fillna(0).values.astype(int); print(len(P), 'roofs drawn,', len(G), 'buildings on record', flush=True)
    listed = bins.isin(known['stand']).values; own = bins.map(known['stand']).astype(float).values; high = np.where(own > 0, own, high); grown = np.flatnonzero(bins.isin(map(str, known['higher'])).values); i, j = tree.query(G[grown], predicate='intersects'); ok = j < len(P); i, j = i[ok], j[ok]; big = shapely.area(shapely.intersection(G[grown][i], P[j])) > .1 * area[grown][i]
    now = np.zeros(len(grown)); np.maximum.at(now, i[big], tops[j[big]]); grown = grown[now < .8 * high[grown]]
    if len(grown):   # the low houses that these have replaced
        marks = shapely.buffer(G[grown], 1); places = clear.near(site, marks)
        if places:
            with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
        print(len(grown), 'houses are higher by now;', len(places), 'low ones taken out of d/,', clear.far(site, marks, 'f'), 'out of f/', flush=True); squares, files, P, whose, tops = load(site); drawn = np.concatenate([P, clear.drawn(site), hulls]); tree = shapely.STRtree(drawn)
    touch, bad = in_the_way(G, area, high, site, *sys.argv[3:4]); want = (area >= 18) & (high >= 2.5) & (touch | (high > 14) & (area > 60)); blocked = want & bad & ~listed; want = (want & ~bad | listed) & ~bins.isin(map(str, known['no'])).values
    for x, y, r in json.load(open(f'{HERE}/../places/gone.json'))['buildings']: want &= ~shapely.dwithin(G, shapely.Point(x, y), r)   # squares.json has something better there
    w = np.flatnonzero(want); i, j = tree.query(G[w], predicate='intersects'); there = np.bincount(i, shapely.area(shapely.intersection(G[w][i], drawn[j])), len(w)); w = w[(there < .3 * area[w]) & ~np.isin(w, grown)]; w = np.r_[w, grown]; twice = shapely.STRtree(G[w]); i, j = twice.query(G[w], predicate='intersects')
    same = (i < j) & (shapely.area(shapely.intersection(G[w][i], G[w][j])) > .5 * area[w][j]); w = np.delete(w, np.unique(j[same])); print(len(w), 'missing;', int((area[w] * high[w]).sum()), 'm3;', int(blocked.sum()), 'stand in the way of trains', flush=True)
    if not len(w): sys.exit()

    lot = pd.read_csv(f'{W}/raw/pluto.csv', dtype=str); lot['bbl'] = lot.bbl.str.split('.').str[0]; lot = lot.drop_duplicates('bbl').set_index('bbl'); past = pd.read_csv(f'{W}/lpc.csv', dtype=str).drop_duplicates('bin').set_index('bin'); bbl = D.base_bbl.fillna('').str.split('.').str[0]; palette = json.load(open(f'{site}/looks.json'))['palette']
    lots = pd.Series((high > 14) & (area > 45)).groupby(bbl).sum(); use = lambda k: str(lot.bldgclass.get(bbl[k], '') or '').replace('nan', ''); streets = []
    for l in json.load(open(f'{site}/streets.json')).values(): streets += [shapely.LineString(np.cumsum(np.reshape(s[2:], (-1, 2)), 0) / 10) for s in l if len(s) > 5]
    lines = shapely.STRtree(streets); mid = shapely.point_on_surface(P); spot = cKDTree(shapely.get_coordinates(mid)); middle = shapely.get_coordinates(shapely.point_on_surface(G[w])); everything = shapely.STRtree(np.concatenate([drawn, G[w]])); foot = shapely.STRtree(G); seen, distant = {}, []; real = models(W, G[w], high[w], year[w]) if os.path.isdir(f'{W}/shapes/model') else {}; print(len(real), 'of them with the roof of the city\'s model', flush=True)
    for nth, (k, at) in enumerate(zip(w, middle)):
        best, twin = 1e9, None   # the most similar house nearby lends its colours
        for near in spot.query_ball_point(at, 160):
            s, b = whose[near]; q = squares[s]
            if (s, b) in seen: gap = seen[s, b]
            else: r = foot.query(mid[near], predicate='within'); seen[s, b] = gap = (year[r[0]], high[r[0]], use(r[0])[:1], area[r[0]]) if len(r) else (0, 0, '', 1)
            if not gap[1]: continue
            far_off = np.hypot(*(shapely.get_coordinates(mid[near])[0] - at)) / 60 + abs(gap[0] - year[k]) / 20 + abs(gap[1] - high[k]) / 10 + .7 * (gap[2] != use(k)[:1]) + .7 * abs(np.log(gap[3] / area[k])) + 9 * (palette[q.face[b]][3] in (1, 5) and (high[k] > 16 or area[k] > 400))
            if far_off < best: best, twin = far_off, (q.wall[b], q.face[b], q.small[b] >> 1)
        wall, face, shops = twin or (0, 0, 0); g = shapely.simplify(G[k], .15); parts = [q for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and q.area >= 8]; rings = real.get(nth) or [(*ring(q), high[k]) for q in parts]; look = streetward(rings, everything, lines); front = max((np.hypot(*(np.roll(a, -1, 0) - a).T)[e].max() for (a, *_), e in zip(rings, look) if e.any()), default=0)
        old = past.loc[D.bin[k]] if D.bin[k] in past.index else {}; word = lambda n: str(old.get(n) or '').replace('nan', ''); num = pd.to_numeric(lot.unitsres.get(bbl[k], 0), errors='coerce')
        r = SimpleNamespace(kind=palette[face][3], high=high[k], front=front, area=area[k], year=int(year[k]), bldgclass=use(k), l_style_prim=word('style_prim'), l_style_sec=word('style_sec'), l_build_type=word('build_type'), unitsres=num if num == num else 0, numbldgs=lots.get(bbl[k], 1), estate=lots.get(bbl[k], 1) > 3)
        s = '%d_%d' % tuple(at // CELL); q = squares.get(s)
        if q is None: continue
        corner = np.array([int(v) for v in s.split('_')]) * CELL; ready = [(np.round((a - corner) * 10).astype(np.int64), foot, top, e) for (a, foot, top), e in zip(rings, look)]; q.add(ready, wall, face, (2 * shops if front else 0) + int(area[k] < 45 and high[k] < 5), ID[pick(r, zlib.crc32(b'%d %d' % tuple(ready[0][0][0])) / 2 ** 32)]); q.new = getattr(q, 'new', 0) + 1
        for a, _, top in rings:
            g = shapely.make_valid(shapely.Polygon(a)); big = top >= TALL and g.area > (15 if top > 60 else 40) or area[k] >= WIDE and g.area > 200
            if big: distant += [(v, top) for v in shapely.get_parts(shapely.simplify(g, .8)) if v.geom_type == 'Polygon' and v.area > 15 and len(v.exterior.coords) < 250]
    for f in sorted({files[k] for k, q in squares.items() if hasattr(q, 'new')}):
        d = json.load(open(f)); d.update({k: squares[k].text() for k in d if hasattr(squares[k], 'new')}); json.dump(d, open(f, 'w'), separators=(',', ':'))
    far(site, distant); print(sum(getattr(q, 'new', 0) for q in squares.values()), 'houses put back,', len(distant), 'roofs of them seen from far off as well')
