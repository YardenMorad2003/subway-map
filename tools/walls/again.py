"""Chooses the colours of walls once more, for the buildings whose walls sample.py read, and writes them as a table for put.py.

usage: python3 tools/walls/again.py FACTS site/data TABLE [OLD_TABLE]      after sample.py and true.py; $PHOTO_WORK as there, FACTS is facts.pkl of tools/windows/facts.py
With the table that styles.npz (tools/windows) was made for as OLD_TABLE, a wall stays of the kind it was, brick, row house, stone and so on, wherever that kind has nearly the same colour: windows go by the kind.
Needs raw/fisp.csv (tools/photo/fetch.sh) and raw/nycha.json (NYC Open Data phvi-damg, as GeoJSON) in $PHOTO_WORK; raw/parts.pkl, buildings and their parts from Overture Maps (tools/icons/parts.py), if it is there.

What is different from colours.py:
- What an older building without a record is made of is learned from records and photos together, first the stuff, then, where the stuff is brick, which brick. First the stuff is drawn, the likeliest mostly but not always, then the colour within it. Where facade inspectors wrote "brick", only which brick is open.
- How often that is right: records hidden for whole parts of town, 800 m wide, light or dark comes out right for 75 of 100 landmarks with a colour on record (always saying dark: 68) and for 68 of 100 over 20 m (always saying light: 58). Before round five it was 71 and 65; an easier test had said 77.
- Behind a front there is plain brick that nobody ever cleaned: sides and backs of older buildings are darker, duller and seldom pale, unless the photos say so.
- Light fronts from before 1950 carry soot, on some more, on some less (made up).
- Newer houses are glass only where a record says so or where glass is common; looks.py took most of them for glass, in all of the city. Of 160 newer towers above 59th Street and in the Bronx, looked up one by one, about 30 were glass, 70 red or brown brick, 35 tan, 25 grey or white panels: modern() follows that.
- Housing estates are brick, one tone for each estate; the photos say how dark. A few buildings are corrected by hand (HAND, FORCE), from what is known about them.
- The colours are what a wall really sends back (true.py). How red a red brick is, and how yellow a buff one, follows bricks measured in a laboratory (SPECTRA): the photos, through the haze, show all of them as much the same brown, but their order
  is in there, for houses over 20 m at least, so the reddest in the photos get the reddest of the measured bricks (real()).
- Where a landmark report (reports.json, from reports.py) says more than the database, the report counts: "red brick" for "brick", or that the front is painted, and in what colour. Fronts that are painted in a colour nobody wrote down get one as often as it is written elsewhere.
- The palette of looks.json is made again from all these colours, 251 as before; every place in it keeps its kind and stays near its old colour, because tall.json, landmarks.json and the towns around the city hold places in it too. The table carries it, put.py writes it.
"""
import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
import shapely
from scipy.cluster.vq import kmeans2
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingClassifier

import colours as C
import looks as K
from naip import KX, KY, RAW
from scene import SHAPES
from true import LUM, true

CELL = 2000; share, num = C.share, C.num; FAM_OF = np.full(len(C.PAL), -1)
for i_, v_ in enumerate(C.FAMILY.values()): FAM_OF[num(v_)] = i_
GROUP = np.where(FAM_OF >= 0, FAM_OF, np.where(C.KIND == K.IRON, 8, np.where(C.KIND == K.HOUSE, 9, 10))); LUCK = .5   # the stuff each colour of the palette belongs to; 1 would give every stuff as often as it is likely, 0 always the likeliest
BRICK = [0, 1, 2, 3, 4]   # families that are bricks: red, dark, tan, white, grey
BACK = .5 * share(K.RED) + .2 * share(K.DARK) + .17 * share(K.TAN) + .03 * share(K.BUFF) + .10 * share(K.GREY)   # common brick
# red, green, blue (of the light, in thousandths) of building bricks: US Geological Survey, Spectral Library 7 (GDS347, 348, 350, 353, 354), and ECOSTRESS library of JPL (0413UUUBRK, 0097UUUBRK), seen in daylight. Dark red, medium red, bare red and smooth red ones span real()'s reds
SPECTRA = dict(dark_red=(163, 70, 53), medium_red=(255, 102, 72), bare_red=(209, 71, 38), smooth_red=(224, 132, 100), tan=(184, 98, 54), brown=(138, 107, 91), grey=(242, 226, 200))
PAINT = dict(white=('d2cfc6', 87), grey=('9a9a96', 48), red=('8c3a2e', 33), brown=('6c4a3b', 21), beige=('c3b394', 17), pink=('c08a80', 7), yellow=('cdaa66', 4), black=('3a3a3b', 2)); PAINT['cream'] = PAINT['tan'] = PAINT['buff'] = PAINT['beige']   # a coat of paint, and how many fronts the reports say wear it; the tone itself is by eye
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float); hexes = lambda s: np.array([rgb(h) for h in s.split()])
SLABS = hexes('62433b 694740 704c43 785147 81564a 895a4d 906456 987061 a07d6c')   # brick of housing estates, dark to light: the measured dark and medium red ones, then paler and duller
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
ALONE = [(17038, 90807, '8f7f6c', K.BRICK), (-2828, 87138, '7a5a4e', K.BRICK)]   # new houses that stand in d/ but in no list of the city: place in d/, a colour that fits the neighbours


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
    told = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports.json'))); D['landmark'] = [told.get(b, {}).get('front') or m for b, m in zip(D.bin, D.landmark)]; D['paint'] = [told.get(b, {}).get('paint') for b in D.bin]
    s = pd.read_csv(f'{RAW}/raw/fisp.csv', dtype=str).sort_values('cycle'); s['t'] = s[[c for c in s if c.startswith('exterior')]].fillna('').agg(' '.join, axis=1); D['inspected'] = s[s.t.str.strip() != ''].drop_duplicates('bin', keep='last').set_index('bin').t.reindex(D.bin.values).values
    if os.path.exists(f'{RAW}/raw/parts.pkl'):
        o = pd.concat([t[t.facade_material.notna()][['g', 'facade_material']] for t in pd.read_pickle(f'{RAW}/raw/parts.pkl')], ignore_index=True); a, b = shapely.STRtree(shapely.points(D.x.values, D.y.values)).query(o.g.values, predicate='contains'); D.loc[b, 'material'] = o.facade_material.values[a]
    return D


def rows(d): return (d.bbl.str[:6] + d.cls + d.year.astype(str) + (d.h // 1.5).astype(int).astype(str)).values.astype(object)   # the same for houses of a row: block, class, year and height


def stuff():
    """What every older building is probably made of: [building, family], and how likely that is cast iron or wood."""
    n = len(D); seen = SEEN.sum((1, 2)); mean = (LOOK * SEEN[..., None]).sum((1, 2)) / np.maximum(seen, 1e-6)[:, None]; mean[seen < 3] = np.nan; letter = D.cls.str[:1]; tall = D.h.values > 20
    X = np.c_[D.h, np.log(D.area + 1), np.where(D.year > 1700, D.year, np.nan), pd.to_numeric(D.bbl.str[:1], errors='coerce'), pd.factorize(letter, sort=True)[0], np.minimum(pd.factorize(D.cls, sort=True)[0], 250), np.where(SEEN[..., None] > 2, LOOK, np.nan).reshape(n, -1), SEEN.reshape(n, -1), mean, .4885 * D.x + .8726 * D.y, .8726 * D.x - .4885 * D.y, *(D.inspected.fillna('').astype(str).str.contains(w, case=False).astype(float) for w in ('brick', 'stone|terra', 'concrete'))]   # the last ones: how far uptown and how far east, and what the facade inspectors wrote
    old = ((D.year > 1700) & (D.year < 1946) & (letter.isin(list('CDSOKLHEMWRNIP')) | D.cls.isin(['A4', 'A5', 'A9', 'B1', 'B3', 'B9']) & (D.year < 1931) & D.bbl.str[:1].isin(['1', '2', '3']))).values; out = []
    for m, y, weight, more, width in ((C.STUFF >= 0, C.STUFF, 3., 5., 11), (np.isin(C.FAM, BRICK), C.FAM, 4., 8., len(C.FAMILY))):
        g = HistGradientBoostingClassifier(max_iter=120 if width == 11 else 100, learning_rate=.06, max_leaf_nodes=15 if width == 11 else 12, min_samples_leaf=25, l2_regularization=more, early_stopping=False, random_state=1).fit(X[m], y[m], sample_weight=np.where(tall[m], weight, 1.)); p = np.zeros((n, width), np.float32); p[np.ix_(old, g.classes_)] = g.predict_proba(X[old]); out.append(p)
    U, B = out; made, rest = U[:, :8] + U[:, 8:9] * B, U[:, 9:11]; row = pd.factorize(rows(D))[0]; many = np.bincount(row)[:, None]; mean = lambda v: np.stack([np.bincount(row, c) for c in v.T], 1)[row] / many[row]; return np.where(old[:, None], mean(made), 0), np.where(old[:, None], mean(rest), 0)   # houses of a row were built together


def tint(b, s, e, luck):
    """True colours of palette entries e on side s of some buildings: lighter or darker, warmer or cooler, by what the photos show beyond the chosen colour."""
    w = SEEN[b, s, 1]; rest = LOOK[b, s, 1] - np.c_[C.SHOWN[e], np.ones(len(b))] @ C.MODEL[1][0]; k = w / (w + 8); light = np.clip(rest[:, 0] * 1.3, -.28, .2) * k + (1 - k) * .09 * luck.clip(-1.5, 1.5); rg, rb = np.clip(rest[:, 1] * .7, -.05, .05) * k, np.clip(rest[:, 2] * .7, -.09, .09) * k
    return true(np.clip(C.PAL[e] * np.exp(np.stack([light + (rg + rb) / 3, light + (rb - 2 * rg) / 3, light + (rg - 2 * rb) / 3], 1)), 8, 250), C.KIND[e])


def real(b, s, e, c, luck):
    """The same colours with the red and yellow of real bricks: c, true colours of palette entries e on side s of some buildings."""
    v = (c / 255) ** 2.2; l = v @ LUM; rg, rb = np.log(v[:, 0] / v[:, 1]), np.log(v[:, 0] / v[:, 2]); fam, kind = FAM_OF[e], C.KIND[e]; soft = np.isin(kind, [K.GLASS, K.IRON, K.PANEL, K.WORKS, 9])
    red = ~soft & ((fam == 0) | (fam < 0) & (rg > .42) & (l < .26)); tan = ~soft & ((fam == 2) | (fam < 0) & (rg > .12) & (rb > .28) & ~red); dark, brown = ~soft & (fam == 1), ~soft & (fam == 5)
    w = SEEN[b, s, 1]; k = np.where(D.h.values[b] > 20, .85, .45) * w / (w + 8); show = (LOOK[b, s, 1, 1] - (np.c_[C.SHOWN[e], np.ones(len(b))] @ C.MODEL[1][0])[:, 1]) / .045; g = np.random.default_rng(11).normal(size=(len(D), 2))[b]; g[:, 0] = .7 * luck.clip(-1.5, 2.5) / 1.2 + .5 * g[:, 0]   # houses of a row are nearly alike
    t = norm.cdf(k * show.clip(-2.5, 2.5) + np.sqrt(1 - k * k) * g[:, 0]); old = (D.year.values[b] < 1940) & (D.year.values[b] > 1700); calm = np.where(s == 0, .84, 1) * np.where(old, .9, 1)
    a = np.select([red, tan, dark, brown], [.50 + .56 * t, .15 + .24 * t, .18 + .34 * t, .40 + .26 * t], rg) * np.where(red | tan | dark | brown, calm, 1); z = np.select([red, tan, dark, brown], [1.25 * a + .03 + .07 * g[:, 1], .42 + .62 * t + .06 * g[:, 1], 1.45 * a + .06, 1.25 * a + .10], rb)
    m = red | tan | dark | brown; l = np.where(red, np.clip(l, .06, .175), l); n = np.stack([np.ones(len(b)), np.exp(-a), np.exp(-z)], 1); n = n / (n @ LUM)[:, None] * l[:, None]; return np.where(m[:, None], np.clip(n, .004, 1) ** (1 / 2.2) * 255, c)


def painted(b, front):
    """Fronts with a coat of paint, by the landmark reports: their places in b and true colours."""
    names = [k for k in PAINT if k not in ('cream', 'tan', 'buff')]; many = np.array([PAINT[k][1] for k in names], float); out, at = [], []; words = D.paint.values[b]
    for n in np.flatnonzero([isinstance(q, str) for q in words]):
        g = np.random.default_rng(int(D.bin.values[b[n]])); q = words[n]
        if q == '':
            if C.KIND[front[n]] not in (K.BRICK, K.ROW, K.STONE): continue
            light = LOOK[b[n], 1, 1, 0] * min(SEEN[b[n], 1, 1] / 10, 1); p = many * np.array([1 if (K.lab(rgb(PAINT[k][0])[None])[0, 0] > 62) == (light > 0) else .45 for k in names]); q = g.choice(names, p=p / p.sum())
        v = (rgb(PAINT[q][0]) / 255) ** 2.2 * np.exp(g.normal(0, .13)) * np.exp(g.normal(0, .035, 3)); at.append(n); out.append(np.clip(v, .004, .8) ** (1 / 2.2) * 255)
    return np.array(at, int), np.array(out).reshape(-1, 3)


def choose(b):
    """Kinds and true colours of some buildings: sides, front."""
    P, fit = C.prior(b, np.zeros((len(D), 11))), C.fits(b, 1, C.MODEL); told = [C.likely(r) for r in D.iloc[b].itertuples()]; sure = np.array([v[1] for v in told]); q = np.flatnonzero(np.isin(sure, (.75, .85)) & (MADE[b].sum(1) + REST[b].sum(1) > 0) & (D.h.values[b] < 120)); made, rest = MADE[b[q]].copy(), REST[b[q]].copy()
    for i, n in enumerate(q):   # where the inspectors wrote "brick", only which brick is open
        if sure[n] == .85:
            ok = set(FAM_OF[num(told[n][0])]); ok |= set(BRICK) if 0 in ok else set(); may = np.isin(np.arange(8), list(ok)); left = made[i, may].sum()
            if left > .02: made[i] = np.where(may, made[i], 0) / left; rest[i] = 0
            else: made[i] = [share(told[n][0])[FAM_OF == g].sum() for g in range(8)]; rest[i] = 0
    P[q] = .12 * P[q] + .88 * (made @ C.BY[:8] + rest @ C.BY[9:11])
    L = fit[q]   # the photos had their say about the stuff, now they only choose within it
    for i, names in enumerate(C.FAMILY.values()): k = FAM_OF == i; top = L[:, k].max(1, keepdims=True); L[:, k] -= top + np.log((np.exp(L[:, k] - top) * share(names)[k]).sum(1, keepdims=True) + 1e-30)
    k = FAM_OF < 0; L[:, k] -= L[:, k].max(1, keepdims=True); fit[q] = L
    seed = pd.util.hash_array(rows(D.iloc[b])); luck = np.stack([np.random.default_rng(int(s)).gumbel(size=len(C.PAL)) for s in seed]); spread = lambda side: (.3 + .7 * np.exp(-SEEN[b, side].sum(1) / 8))[:, None]   # houses of a row get the same luck
    wide = spread(1); wide[q] = np.maximum(wide[q], .45)
    # first the stuff, with some luck, then the colour within it: judged one by one, a stuff with many colours in the palette would lose to one with few
    mass = np.stack([P[q][:, GROUP == g].sum(1) for g in range(11)], 1); mine = (np.log(mass + 1e-9) + np.where(D.h.values[b[q]] > 20, .7, 1)[:, None] * LUCK * np.stack([np.random.default_rng(int(s) ^ 0x5bd1).gumbel(size=11) for s in seed[q]]).reshape(-1, 11)).argmax(1); fit[q] = np.where(GROUP[None] == mine[:, None], fit[q], -1e6)
    front = (np.log(P + 1e-12) + fit + luck * wide).argmax(1); kind = C.KIND[front]
    old = (D.year.values[b] < 1946) & (D.h.values[b] < 110) & np.isin(kind, [K.BRICK, K.ROW, K.STONE, K.IRON]); pale = np.isin(kind, [K.STONE, K.IRON]) | np.isin(front, num(K.BROWN + K.ROWLIGHT + K.ROWPAINT)) | np.isin(FAM_OF[front], [2, 3, 4, 6, 7]); own = np.zeros_like(P); own[np.arange(len(b)), front] = 1
    Q = np.where(old[:, None], np.where(pale[:, None], .1 * own + .9 * BACK, .45 * own + .55 * BACK), own); side = np.where(old, (np.log(Q + 1e-7) + C.fits(b, 0, C.MODEL) + luck * spread(0)).argmax(1), front)
    s, f = (real(b, i, e, tint(b, i, e, luck[:, 0]), luck[:, 1]) for i, e in ((0, side), (1, front))); f = f * np.where((D.year.values[b] < 1950) & (kind != K.HOUSE), 1 - np.clip(((f / 255) ** 2.2 @ LUM - .24) / .12, 0, 1) * .32 * np.random.default_rng(7).random(len(D))[b], 1)[:, None] ** (1 / 2.2)
    m = old & (side != front); v = (s[m] / 255) ** 2.2; grey = (v @ LUM)[:, None]; s[m] = (np.clip(grey + (v - grey) * .85, .004, 1) * .9) ** (1 / 2.2) * 255; at, coat = painted(b, front); f[at] = coat; return C.KIND[side], s, kind, f


RED_, TAN_, GREY_, SLAB_ = .7 * share(K.RED) + .3 * share(K.DARK), .7 * share(K.TAN) + .3 * share(K.BUFF), .62 * share(K.PAN) + .1 * share(K.ALUM) + .28 * share(K.GREY + K.WHITE[:1]), share(K.REDSLAB * 3 + K.WHITE + K.GREY)
STUCCO = share(K.GREY + K.BUFF[:2] + K.WHITE[:1] + K.PAN[:2])
def modern(b):
    """Buildings that looks.py takes for glass: which of them are, and otherwise what they are made of. Returns those that are not: their numbers, kinds and true colours of sides and front."""
    keep, out, sort = [], [], []; busy = [(-3050, -4250, 900), (-900, -300, 900), (700, 2050, 900), (-650, 1900, 500), (-3150, -3150, 450)]   # downtown Brooklyn, Williamsburg, Long Island City and Dumbo have more glass than other places across the river
    for i, r in zip(b, D.iloc[b].itertuples()):
        t, c, y, home = r.inspected.upper() if isinstance(r.inspected, str) else '', r.cls[:1], r.year or 2016, r.cls[:1] in 'RDCSAB'; south = r.bbl[:1] == '1' and .4885 * r.x + .8726 * r.y < 5370; some = any(np.hypot(r.x - u, r.y - v) < w for u, v, w in busy) and r.h > 30; stuff = None   # 96th Street
        if C.likely(r, False)[1] == 1.: p = 1.
        elif isinstance(r.material, str): p = float(r.material in ('glass', 'mirror')); stuff = {'brick': .75 * RED_ + .25 * TAN_, 'stone': TAN_, 'plaster': STUCCO}.get(r.material, GREY_)
        elif 'BRICK' in t or 'MASONRY' in t: p = .35 if 'CURTAIN' in t and 'GLASS' in t and (south or some) else 0.; stuff = (.5 if south else .65) * RED_ + (.5 if south else .35) * TAN_
        elif 'STUCCO' in t: p = .15; stuff = .5 * STUCCO + .5 * GREY_
        elif 'GLASS' in t: p = (.5 if any(q in t for q in ('CONCRETE', 'STONE', 'SHEET METAL')) else .9) * (1 if south or some else .7); stuff = GREY_
        elif 'CONCRETE' in t or 'METAL' in t: p = .15; stuff = GREY_
        elif y < 1946: p = .4 if south and c in 'OKH' else 0.; stuff = .5 * RED_ + .5 * TAN_
        elif y < 1975: p = 0. if home else 1. if south and c in 'OKH' else .4 if c == 'O' else .1; stuff = SLAB_ if home else .4 * RED_ + .4 * TAN_ + .2 * GREY_   # hospitals and schools of those years are brick
        elif y < 1998: p = (.15 if south else 0.) if home else 1. if south and c in 'OKH' else .5 if c == 'O' else .15; stuff = .6 * RED_ + .2 * TAN_ + .2 * GREY_
        elif home: p = (.33 if c in 'R' else .2) if south else .35 if some else 0.
        elif c == 'H': p = .35 if south else .12
        elif c in 'OL': p = .7 if south else .45
        elif c in 'IW': p = .5 if south else .3   # new hospitals, universities
        else: p = .4 if south or some else .12
        if stuff is None: stuff = .3 * RED_ + .3 * TAN_ + .4 * GREY_ if south else .45 * RED_ + .2 * TAN_ + .35 * GREY_
        g = np.random.default_rng(pd.util.hash_array(np.array([r.bbl + '_' + r.cls if r.bbl else r.bin or f'{r.x:.0f} {r.y:.0f}'], object))[0]); a = g.random(); redder = SEEN[i, :, 1].sum() > 8 and (LOOK[i, :, 1, 1] * SEEN[i, :, 1]).sum() / SEEN[i, :, 1].sum() > .07
        if a >= p * (.3 if redder and p < 1 else 1): keep.append(i); out.append(stuff); sort.append((g.gumbel(size=len(C.PAL)), g.random() < .35 and r.h < 32))
    i, P, luck, infill = np.array(keep), np.array(out), np.array([v[0] for v in sort]), np.array([v[1] for v in sort]); front = (np.log(P + 1e-12) + C.fits(i, 1, C.MODEL) + luck).argmax(1); side = np.where(infill, (np.log(STUCCO + 1e-12) + luck).argmax(1), front)   # houses squeezed into a row have plaster on their sides
    return i, C.KIND[side], real(i, 0, side, tint(i, 0, side, luck[:, 0]), luck[:, 1]), C.KIND[front], real(i, 1, front, tint(i, 1, front, luck[:, 0]), luck[:, 1])


def estates():
    """Which estate a building belongs to, or -1, and the tone of each estate."""
    homes = json.load(open(f'{RAW}/raw/nycha.json'))['features']; ground = [shapely.make_valid(shapely.transform(shapely.geometry.shape(q['geometry']), lambda p: (p - (-73.95, 40.73)) * (KX, KY))) for q in homes]; a, b = shapely.STRtree(shapely.points(D.x.values, D.y.values)).query(ground, predicate='contains'); of = np.full(len(D), -1); of[b] = a; of[D.h.values < 9] = -1; tone = {}
    for i, (la, lo, r, y0, y1, t) in enumerate(ESTATES.values(), len(homes)): of[((np.hypot(D.x - (lo + 73.95) * KX, D.y - (la - 40.73) * KY) < r) & (D.h > 14) & D.year.between(y0, y1)).values & (of < 0)] = i; tone[i] = t
    for i in range(len(homes)):
        b = of == i; w = SEEN[b, :, 1]; l = (LOOK[b, :, 1] * w[..., None]).sum((0, 1)) / max(w.sum(), 1e-6); t = np.clip(l[0] - (l[1] - .05), -.2, .18) if w.sum() > 12 else np.random.default_rng(i).uniform(-.15, .08); tone[i] = int(round(1 + (t + .2) / .38 * 7))
    return of, tone


def again(palette, colour, kind, much):
    """The palette for these colours: for each kind as many places as before, spread so that rare colours have one too, and each place the new colour nearest to its old one."""
    new = palette.copy(); r = np.random.default_rng(3)
    for q in np.unique(kind):
        e = np.flatnonzero(palette[:, 3] == q); m = np.flatnonzero(kind == q)
        if len(m) < 50 * len(e) or len(e) < 4: continue
        x = K.lab(colour[m]); bins = pd.factorize((np.round(x / 5).astype(int) + 60) @ [1000000, 1000, 1])[0]; w = much[m] / np.bincount(bins, much[m])[bins] ** .55; c, near = kmeans2(x[r.choice(len(m), min(len(m), 80000), p=w / w.sum())], len(e), iter=40, minit='++', seed=2); near = cKDTree(c).query(x)[1]
        n = np.bincount(near, much[m], len(e)); mean = np.stack([np.bincount(near, colour[m][:, z] * much[m], len(e)) for z in range(3)], 1) / np.maximum(n, 1e-9)[:, None]; L = K.lab(palette[e, :3]); a, b = linear_sum_assignment(((L[:, None] - K.lab(mean)[None]) ** 2).sum(-1)); new[e[a], :3] = np.round(np.clip(mean[b], 8, 250))
    return new


def counted(b, of):
    """How the front of each building, and its sides, came to their colour: counts for the README."""
    colour = (C.FAM[b] >= 0) | np.array([isinstance(q, str) and q != '' for q in D.paint.values[b]]); stuff_ = (C.STUFF[b] >= 0) | (of[b] >= 0) | D.inspected.notna().values[b] | D.material.map(lambda m: isinstance(m, str)).values[b]; city, high = D.bbl.str[:1].values[b] == '1', D.h.values[b] > 20
    for s, side in ((1, 'fronts'), (0, 'sides')):
        seen = SEEN[b, s].sum(1) >= 8; how = np.select([colour & (s == 1), stuff_ & (s == 1), seen], [0, 1, 2], 3)
        for name, m in (('all', np.ones(len(b), bool)), ('Manhattan', city), ('over 20 m', high)): n = np.bincount(how[m], minlength=4); print(side, name, m.sum(), '| colour on record %d, material on record and tone from photos or by chance %d, read from photos %d, guessed by age, use and place %d' % tuple(n))


def nearest(colour, kind, palette):
    x, L, out = K.lab(colour), K.lab(palette[:, :3]), np.zeros(len(colour), np.uint8)
    for q in np.unique(kind): m, e = kind == q, np.flatnonzero(palette[:, 3] == q); out[m] = e[cKDTree(L[e]).query(x[m])[1]]
    return out


def kept(colour, kind, was, palette):
    """nearest(), but of the kind the wall had before, if that looks the same."""
    a = nearest(colour, kind, palette); b = nearest(colour, was, palette); far = np.sqrt(((K.lab(palette[b, :3]) - K.lab(colour)) ** 2).sum(1)); same = (kind != K.GLASS) & (was != K.GLASS) & (far < 9); print('of another kind than before:', (palette[a, 3] != was).sum(), 'and with near colours kept', (palette[np.where(same, b, a), 3] != was).sum()); return np.where(same, b, a)


if __name__ == '__main__':
    F = pd.read_pickle(sys.argv[1]); D = C.D = buildings(F); C.kinds(); LOOK, SEEN = C.LOOK, C.SEEN = C.seen(); C.MODEL = C.learn(np.ones(len(D), bool)); MADE, REST = stuff(); of, tone = estates()
    cell = pd.factorize((D.x // 400).astype(int) * 10000 + (D.y // 400).astype(int))[0]; b = np.flatnonzero(((np.bincount(cell, SEEN.sum((1, 2)) > 0) > 3)[cell] | (of >= 0)) & (D.row >= 0).values)   # squares where walls were read
    with Pool(4) as p: ks, s, kf, f = (np.concatenate(v) for v in zip(*p.map(choose, np.array_split(b, 48), chunksize=1)))
    d = json.load(open(sys.argv[2] + '/looks.json')); palette = np.array(d['palette']); assert d.get('true'), 'run true.py first'
    row = np.maximum(D.row.values, 0); chosen = np.zeros(len(D), bool); chosen[b] = True; glass = (palette[F.face.values[row], 3] == K.GLASS) & (D.row >= 0).values & ~chosen; glass[b] = kf == K.GLASS; i, ks_, s_, kf_, f_ = modern(np.flatnonzero(glass)); print(glass.sum(), 'taken for glass,', len(i), 'of them are not')
    b = np.r_[b, i[~chosen[i]]]; ks, kf, s, f = np.r_[ks, ks_[~chosen[i]]], np.r_[kf, kf_[~chosen[i]]], np.r_[s, s_[~chosen[i]]], np.r_[f, f_[~chosen[i]]]; at = np.full(len(D), -1); at[b] = np.arange(len(b)); ks[at[i]], kf[at[i]], s[at[i]], f[at[i]] = ks_, kf_, s_, f_
    for i in np.unique(of[b][of[b] >= 0]): m = of[b] == i; s[m] = f[m] = SLABS[tone[i]] * np.exp(np.random.default_rng(i).normal(0, .03)); ks[m] = kf[m] = K.SLAB
    counted(b, of); x, y, h, year = (D[c].values[b] for c in ('x', 'y', 'h', 'year'))
    for (u, v), r, low, years, side, front, k in HAND: m = (np.hypot(x - u, y - v) < r) & (h > low) & ((year >= years[0]) & (year <= years[1]) if years else True); s[m], f[m], ks[m], kf[m] = rgb(side), rgb(front or side), k, k
    row = D.row.values[b]; much = np.sqrt(D.area.values[b] + 60) * h; palette = again(palette, np.r_[s, f], np.r_[ks, kf], np.r_[much, much])
    was = [palette[F[c].values[row], 3] for c in ('wall', 'face')]
    if len(sys.argv) > 4: T = np.load(sys.argv[4]); gap, k = cKDTree(np.c_[T['x'], T['y']]).query(F[['x', 'y']].values[row], distance_upper_bound=5); m = np.isfinite(gap); [w.__setitem__(m, palette[T[c][k[m]], 3]) for w, c in zip(was, ('side', 'front'))]
    q = nearest(np.array([rgb(v[2]) for v in ALONE]), np.array([v[3] for v in ALONE]), palette); put = lambda old, more: np.r_[old, more]
    np.savez_compressed(sys.argv[3], x=put(F.x.values[row], [v[0] for v in ALONE]).astype(np.int32), y=put(F.y.values[row], [v[1] for v in ALONE]).astype(np.int32), side=put(kept(s, ks, was[0], palette), q).astype(np.uint8), front=put(kept(f, kf, was[1], palette), q).astype(np.uint8), palette=palette.astype(np.uint8)); print(len(b), 'buildings')
