"""Chooses the colours of walls once more, for the buildings whose walls sample.py read, and writes them as a table for put.py.

usage: python3 tools/walls/again.py FACTS site/data TABLE      after sample.py and true.py; $PHOTO_WORK as there, FACTS is facts.pkl of tools/windows/facts.py
Needs raw/fisp.csv (tools/photo/fetch.sh) and raw/nycha.json (NYC Open Data phvi-damg, as GeoJSON) in $PHOTO_WORK.

What is different from colours.py:
- What an older building without a record is made of is learned from records and photos together, first the stuff, then, where the stuff is brick, which brick. On landmarks over 20 m it was not shown, light or dark is right for 77 of 100, before 72.
- Behind a front there is plain brick that nobody ever cleaned: sides and backs of older buildings are darker, duller and seldom pale, unless the photos say so.
- Light fronts from before 1950 carry soot, on some more, on some less (made up).
- Housing estates are brick, one tone for each estate; the photos say how dark. A few buildings are corrected by hand (HAND, FORCE), from what is known about them.
- The colours are what a wall really sends back (true.py), and the nearest of the same kind in the palette of looks.json, which stays as it is.
"""
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier

import colours as C
import looks as K
from naip import KX, KY, RAW
from scene import SHAPES
from true import LUM, true

CELL = 2000; share, num = C.share, C.num; FAM_OF = np.full(len(C.PAL), -1)
for i_, v_ in enumerate(C.FAMILY.values()): FAM_OF[num(v_)] = i_
BRICK = [0, 1, 2, 3, 4]   # families that are bricks: red, dark, tan, white, grey
BACK = .5 * share(K.RED) + .2 * share(K.DARK) + .17 * share(K.TAN) + .03 * share(K.BUFF) + .10 * share(K.GREY)   # common brick
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float); hexes = lambda s: np.array([rgb(h) for h in s.split()])
SLABS = true(hexes('965242 9d5846 a35e4b a8624e ae6a54 b0705a b4765e b8866a be9276'), np.full(9, K.SLAB)) * np.array([.80, .85, .88, .92, .95, .98, 1, 1, 1])[:, None]   # brick of housing estates, dark to light
# estates that are not the city's: latitude, longitude, radius in metres, years they were built, tone in SLABS; the city's own come from its map
ESTATES = {'Stuyvesant Town': (40.7325, -73.9780, 450, 1940, 1955, 3), 'Penn South': (40.7480, -73.9990, 320, 1955, 1966, 4), 'Seward Park': (40.7155, -73.9855, 230, 1953, 1963, 5), 'East River Houses': (40.7125, -73.9775, 250, 1950, 1960, 4), 'Hillman': (40.7155, -73.9805, 190, 1945, 1953, 4),
           'Riverton': (40.8145, -73.9345, 230, 1943, 1952, 3), 'Parkchester': (40.8385, -73.8600, 700, 1936, 1945, 4), 'Co-op City': (40.8740, -73.8290, 1400, 1964, 1974, 6), 'Morningside Gardens': (40.8140, -73.9585, 180, 1954, 1961, 5), 'Manhattan Plaza': (40.7595, -73.9945, 140, 1973, 1979, 3),
           'Waterside': (40.7375, -73.9735, 160, 1970, 1976, 2), 'Southbridge': (40.7090, -74.0030, 180, 1966, 1973, 3), 'Franklin Plaza': (40.7915, -73.9425, 240, 1957, 1963, 6), 'Electchester': (40.7345, -73.8120, 650, 1948, 1967, 4), 'Fresh Meadows': (40.7345, -73.7800, 750, 1945, 1951, 4),
           'University Towers': (40.6930, -73.9805, 170, 1955, 1960, 5), 'Starrett City': (40.6480, -73.8830, 900, 1970, 1977, 5), 'Gouverneur Gardens': (40.7125, -73.9835, 170, 1960, 1966, 4), 'Knickerbocker Village': (40.7110, -73.9960, 140, 1932, 1936, 2), 'Amalgamated': (40.8855, -73.8900, 450, 1926, 1971, 4), 'Queensview': (40.7610, -73.9390, 400, 1949, 1959, 4)}
# plain buildings known to look otherwise: place on the map, radius, least height, years, true colour of sides and of the front, kind of wall
HAND = [((-4477, 1945), 130, 50, (1929, 1935), '88553f', None, K.BRICK),   # London Terrace, orange-red brick
        ((-5160, -1260), 150, 100, (1970, 1980), '8a6b58', None, K.SLAB),   # Independence Plaza, brown brick
        ((-1836, 3768), 30, 90, None, '455654', None, K.GLASS),   # 650 Madison Avenue, green glass
        ((-2153, 3319), 25, 100, None, '6b6f72', '76797b', K.PANEL),   # 10 East 53rd Street, grey metal
        ((-2359, 2601), 30, 90, None, '2f3a3c', None, K.GLASS)]   # 335 Madison Avenue, dark mirrored glass


def corners():
    """Middle and height of every building of tools/shapes, in the order of its numbers."""
    files = [(f, np.load(f)) for f in glob.glob(f'{SHAPES}/cells/*.npz')]; n = 1 + max(int(d['near'].max()) for _, d in files); at, area, high = np.full((n, 2), np.nan), np.zeros(n), np.zeros(n)
    for f, d in files:
        i, j = map(int, os.path.basename(f)[:-4].split('_')); p = d['xy'] / 10 + np.array([i, j]) * float(CELL); m = d['n']; first = np.r_[0, np.cumsum(m)][:-1]; after = np.arange(len(p)) + 1; after[first + m - 1] = first; o = np.repeat(p[first], m, 0); a, b = p - o, p[after] - o; cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
        size = np.add.reduceat(cross, first) / 2; flat = np.abs(size) < .01; mid = np.add.reduceat((a + b) * cross[:, None], first) / 6 / np.where(flat, 1, size)[:, None] + p[first]; mid[flat] = p[first][flat]; of = np.repeat(np.arange(len(d['near'])), d['count']); lead = np.lexsort((-np.abs(size), of))[np.r_[0, np.cumsum(d['count'])[:-1]]]
        top = np.zeros(len(d['near'])); np.maximum.at(top, of, d['top']); near = d['near']; at[near], area[near], high[near] = mid[lead], np.bincount(of, np.abs(size)), top
    return at, area, high


def buildings(facts):
    """The table colours.py works with, for the buildings as they stand in d/ now."""
    at, area, high = corners(); gap, i = cKDTree(np.nan_to_num(at, nan=-1e6)).query(facts[['mx', 'my']].values, workers=-1); row = np.full(len(at), -1); row[i[gap < 5]] = np.flatnonzero(gap < 5); known, f = row >= 0, np.maximum(row, 0)
    D = pd.DataFrame(dict(x=np.nan_to_num(at[:, 0]), y=np.nan_to_num(at[:, 1]), h=high, area=area, row=row, year=np.where(known, facts.year.values[f], 0), material=None, colour=None))
    for name, column in (('bin', 'bin'), ('bbl', 'bbl'), ('cls', 'bldgclass'), ('landmark', 'l_mat_prim')): D[name] = np.where(known, facts[column].values[f], '')
    D['landmark'] = D.landmark.where(~D.landmark.isin(['', 'Not determined', 'Undetermined', '0']), None)
    s = pd.read_csv(f'{RAW}/raw/fisp.csv', dtype=str).sort_values('cycle'); s['t'] = s[[c for c in s if c.startswith('exterior')]].fillna('').agg(' '.join, axis=1); D['inspected'] = s[s.t.str.strip() != ''].drop_duplicates('bin', keep='last').set_index('bin').t.reindex(D.bin.values).values; return D


def stuff():
    """What every older building is probably made of: [building, family], and how likely that is cast iron or wood."""
    n = len(D); seen = SEEN.sum((1, 2)); mean = (LOOK * SEEN[..., None]).sum((1, 2)) / np.maximum(seen, 1e-6)[:, None]; mean[seen < 3] = np.nan; letter = D.cls.str[:1]; tall = D.h.values > 20
    X = np.c_[D.h, np.log(D.area + 1), np.where(D.year > 1700, D.year, np.nan), pd.to_numeric(D.bbl.str[:1], errors='coerce'), pd.factorize(letter, sort=True)[0], np.minimum(pd.factorize(D.cls, sort=True)[0], 250), np.where(SEEN[..., None] > 2, LOOK, np.nan).reshape(n, -1), SEEN.reshape(n, -1), mean]
    old = ((D.year > 1700) & (D.year < 1946) & (letter.isin(list('CDSOKLHEMWRNIP')) | D.cls.isin(['A4', 'A5', 'A9', 'B1', 'B3', 'B9']) & (D.year < 1931) & D.bbl.str[:1].isin(['1', '2', '3']))).values; out = []
    for m, y, weight, more, width in ((C.STUFF >= 0, C.STUFF, 3., 5., 11), (np.isin(C.FAM, BRICK), C.FAM, 4., 8., len(C.FAMILY))):
        g = HistGradientBoostingClassifier(max_iter=120 if width == 11 else 100, learning_rate=.06, max_leaf_nodes=15 if width == 11 else 12, min_samples_leaf=25, l2_regularization=more, early_stopping=False, random_state=1).fit(X[m], y[m], sample_weight=np.where(tall[m], weight, 1.)); p = np.zeros((n, width), np.float32); p[np.ix_(old, g.classes_)] = g.predict_proba(X[old]); out.append(p)
    U, B = out; return U[:, :8] + U[:, 8:9] * B, U[:, 9:11]


def choose(b):
    """Kinds and true colours of some buildings: sides, front."""
    P, fit = C.prior(b, np.zeros((len(D), 11))), C.fits(b, 1, C.MODEL); sure = np.array([C.likely(r)[1] for r in D.iloc[b].itertuples()]); q = np.flatnonzero((sure == .75) & (MADE[b].sum(1) + REST[b].sum(1) > 0) & (D.h.values[b] < 120)); P[q] = .12 * P[q] + .88 * (MADE[b[q]] @ C.BY[:8] + REST[b[q]] @ C.BY[9:11])
    L = fit[q]   # the photos had their say about the stuff, now they only choose within it
    for i, names in enumerate(C.FAMILY.values()): k = FAM_OF == i; top = L[:, k].max(1, keepdims=True); L[:, k] -= top + np.log((np.exp(L[:, k] - top) * share(names)[k]).sum(1, keepdims=True) + 1e-30)
    k = FAM_OF < 0; L[:, k] -= L[:, k].max(1, keepdims=True); fit[q] = L
    seed = pd.util.hash_array((D.bbl.str[:6] + D.cls + D.year.astype(str) + (D.h // 1.5).astype(int).astype(str)).values[b].astype(object)); luck = np.stack([np.random.default_rng(int(s)).gumbel(size=len(C.PAL)) for s in seed]); spread = lambda side: (.3 + .7 * np.exp(-SEEN[b, side].sum(1) / 8))[:, None]   # houses of a row get the same luck
    wide = spread(1); wide[q] = np.maximum(wide[q], .45); front = (np.log(P + 1e-12) + fit + luck * wide).argmax(1); kind = C.KIND[front]
    old = (D.year.values[b] < 1946) & (D.h.values[b] < 110) & np.isin(kind, [K.BRICK, K.ROW, K.STONE, K.IRON]); pale = np.isin(kind, [K.STONE, K.IRON]) | np.isin(front, num(K.BROWN + K.ROWLIGHT + K.ROWPAINT)) | np.isin(FAM_OF[front], [2, 3, 4, 6, 7]); own = np.zeros_like(P); own[np.arange(len(b)), front] = 1
    Q = np.where(old[:, None], np.where(pale[:, None], .1 * own + .9 * BACK, .45 * own + .55 * BACK), own); side = np.where(old, (np.log(Q + 1e-7) + C.fits(b, 0, C.MODEL) + luck * spread(0)).argmax(1), front); out = []
    for s, e in ((0, side), (1, front)):   # lighter or darker, warmer or cooler, by what the photos show beyond the chosen colour
        w = SEEN[b, s, 1]; rest = LOOK[b, s, 1] - np.c_[C.SHOWN[e], np.ones(len(b))] @ C.MODEL[1][0]; k = w / (w + 8); light = np.clip(rest[:, 0] * 1.3, -.28, .2) * k + (1 - k) * .09 * luck[:, 0].clip(-1.5, 1.5); rg, rb = np.clip(rest[:, 1] * .7, -.05, .05) * k, np.clip(rest[:, 2] * .7, -.09, .09) * k
        out.append(true(np.clip(C.PAL[e] * np.exp(np.stack([light + (rg + rb) / 3, light + (rb - 2 * rg) / 3, light + (rg - 2 * rb) / 3], 1)), 8, 250), C.KIND[e]))
    s, f = out; f = f * np.where((D.year.values[b] < 1950) & (kind != K.HOUSE), 1 - np.clip(((f / 255) ** 2.2 @ LUM - .24) / .12, 0, 1) * .32 * np.random.default_rng(7).random(len(D))[b], 1)[:, None] ** (1 / 2.2)
    m = old & (side != front); v = (s[m] / 255) ** 2.2; grey = (v @ LUM)[:, None]; s[m] = (np.clip(grey + (v - grey) * .72, .004, 1) * .88) ** (1 / 2.2) * 255; return C.KIND[side], s, kind, f


def estates():
    """Which estate a building belongs to, or -1, and the tone of each estate."""
    homes = json.load(open(f'{RAW}/raw/nycha.json'))['features']; ground = [shapely.make_valid(shapely.transform(shapely.geometry.shape(q['geometry']), lambda p: (p - (-73.95, 40.73)) * (KX, KY))) for q in homes]; a, b = shapely.STRtree(shapely.points(D.x.values, D.y.values)).query(ground, predicate='contains'); of = np.full(len(D), -1); of[b] = a; of[D.h.values < 9] = -1; tone = {}
    for i, (la, lo, r, y0, y1, t) in enumerate(ESTATES.values(), len(homes)): of[((np.hypot(D.x - (lo + 73.95) * KX, D.y - (la - 40.73) * KY) < r) & (D.h > 14) & D.year.between(y0, y1)).values & (of < 0)] = i; tone[i] = t
    for i in range(len(homes)):
        b = of == i; w = SEEN[b, :, 1]; l = (LOOK[b, :, 1] * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-6); t = np.clip(l[0] - (l[1] - .05), -.2, .18) if w.sum() > 12 else np.random.default_rng(i).uniform(-.15, .08); tone[i] = int(round(1 + (t + .2) / .38 * 7))
    return of, tone


def nearest(colour, kind, palette):
    x, L, out = K.lab(colour), K.lab(palette[:, :3]), np.zeros(len(colour), np.uint8)
    for q in np.unique(kind): m, e = kind == q, np.flatnonzero(palette[:, 3] == q); out[m] = e[((x[m][:, None] - L[e][None]) ** 2).sum(-1).argmin(1)]
    return out


if __name__ == '__main__':
    F = pd.read_pickle(sys.argv[1]); D = C.D = buildings(F); C.kinds(); LOOK, SEEN = C.LOOK, C.SEEN = C.seen(); C.MODEL = C.learn(np.ones(len(D), bool)); MADE, REST = stuff(); of, tone = estates()
    cell = pd.factorize((D.x // 400).astype(int) * 10000 + (D.y // 400).astype(int))[0]; b = np.flatnonzero(((np.bincount(cell, SEEN.sum((1, 2)) > 0) > 3)[cell] | (of >= 0)) & (D.row >= 0).values)   # squares where walls were read
    with Pool(4) as p: ks, s, kf, f = (np.concatenate(v) for v in zip(*p.map(choose, np.array_split(b, 48), chunksize=1)))
    for i in np.unique(of[b][of[b] >= 0]): m = of[b] == i; s[m] = f[m] = SLABS[tone[i]] * np.exp(np.random.default_rng(i).normal(0, .03)); ks[m] = kf[m] = K.SLAB
    x, y, h, year = (D[c].values[b] for c in ('x', 'y', 'h', 'year'))
    for (u, v), r, low, years, side, front, k in HAND: m = (np.hypot(x - u, y - v) < r) & (h > low) & ((year >= years[0]) & (year <= years[1]) if years else True); s[m], f[m], ks[m], kf[m] = rgb(side), rgb(front or side), k, k
    d = json.load(open(sys.argv[2] + '/looks.json')); palette = np.array(d['palette']); assert d.get('true'), 'run true.py first'; row = D.row.values[b]
    np.savez_compressed(sys.argv[3], x=F.x.values[row].astype(np.int32), y=F.y.values[row].astype(np.int32), side=nearest(s, ks, palette), front=nearest(f, kf, palette)); print(len(b), 'buildings')
