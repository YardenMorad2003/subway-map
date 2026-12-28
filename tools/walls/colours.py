"""Chooses the colours of every building in the city.

usage: python3 tools/walls/colours.py site/data      after sample.py and tools/photo/fetch.sh

Records and rules (tools/photo/looks.py) say which walls are likely for a building; the photos say which of those fits what is seen. How a wall of a known colour shows in these photos is learned from about
10,000 landmark buildings with a recorded material: far paler than it is, and with much scatter, so the photos decide only where they are clear and otherwise leave the likely answer. Houses of one row (same
class, year and height, side by side) are read together. What older buildings without a record are likely to be made of is learned from the landmarks too. Side and back walls are read on their own: behind a stone front there is mostly plain brick.
Prints how well it does on landmarks it was not shown. Writes shapes/looks.npy, [side and back, street front] for every building, and the colours into looks.json, after those of looks.py.
"""
import glob
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import shapely
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photo'))
import looks as K
from naip import KEYS, KX, KY, RAW, W
from scene import SHAPES

PAL = np.array([p[:3] for p in K.P], float); KIND = np.array([p[3] for p in K.P]); LAB = K.lab(PAL); num = lambda names: [K.N[n] for n in names]
def feature(c): l = np.log(np.maximum(np.asarray(c, float), 6)); return np.stack([l.mean(-1), l[..., 0] - l[..., 1], l[..., 0] - l[..., 2]], -1)   # brightness, red against green, red against blue
SHOWN = feature(PAL); FAMILY = dict(red=K.RED + K.ROWRED, dark=K.DARK, tan=K.TAN + K.BUFF, white=K.WHITE, grey=K.GREY, brown=K.BROWN, stone=K.LIME + K.TERRA, granite=K.GRANITE); CENTRE = np.array([SHOWN[num(v)].mean(0) for v in FAMILY.values()])
WORDS = [(f, k) for f, w in dict(brown='brownstone|red sandstone|sandstone', white='glazed white|white brick|white glazed', grey='gray|concrete|cinder|cement block', stone='limestone|marble|cast stone|ashlar', granite='schist|fieldstone|granite|bluestone|rubble|westchester|rock-faced stone',
         tan='buff|tan |beige|yellow|blonde|ochre|amber|light brick|roman|iron-spot', red='red |orange|philadelphia|flemish|english|burned|common bond|american bond', dark='brown brick|dark brick|black brick|tapestry').items() for k in w.split('|')]
BRICKS = K.RED * 9 + K.TAN * 4 + K.DARK * 4 + K.BUFF * 2 + K.WHITE + K.GREY; ROWBRICKS = K.ROWRED * 9 + K.BROWN * 3 + K.ROWLIGHT * 2 + K.ROWPAINT * 2   # when the record only says brick


def buildings():
    """What is on record about every building, in the order of roofs.py."""
    foot, at, corner, top = (np.load(f'{SHAPES}/tidy_{k}.npy') for k in ('foot', 'at', 'roof_at', 'top')); F = pd.read_pickle(f'{RAW}/foot.pkl'); g = shapely.from_wkb(F.g.values); known = foot >= 0; f = np.maximum(foot, 0); text = lambda v: np.where(known, v.astype(str).str.split('.').str[0].values[f], '')
    D = pd.DataFrame(dict(x=at[:, 0], y=at[:, 1], h=np.maximum.reduceat(top, corner[:-1]), bin=text(F.bin), bbl=text(F.base_bbl), area=np.where(known, shapely.area(g)[f], 0))); year = np.where(known, pd.to_numeric(F.construction_year, errors='coerce').fillna(0).values[f], 2020)   # without an outline in the city's files: too new for them
    lot = pd.read_csv(f'{RAW}/raw/pluto.csv', dtype=str); lot['bbl'] = lot.bbl.str.split('.').str[0]; lot = lot.drop_duplicates('bbl').set_index('bbl').reindex(D.bbl.values); D['cls'] = lot.bldgclass.fillna('').values; D['year'] = np.where(year > 1700, year, pd.to_numeric(lot.yearbuilt, errors='coerce').fillna(0).values).astype(int)
    l = pd.read_csv(f'{RAW}/raw/lpc.csv', dtype=str); l = l[l.mat_prim.notna() & ~l.mat_prim.isin(['Not determined', 'Undetermined', '0'])].drop_duplicates('bin').set_index('bin').mat_prim; D['landmark'] = l.reindex(D.bin.values).values
    i = pd.read_csv(f'{RAW}/raw/fisp.csv', dtype=str).sort_values('cycle'); i['t'] = i[[c for c in i if c.startswith('exterior')]].fillna('').agg(' '.join, axis=1); D['inspected'] = i[i.t.str.strip() != ''].drop_duplicates('bin', keep='last').set_index('bin').t.reindex(D.bin.values).values
    o = pd.read_pickle(f'{RAW}/ov.pkl'); o = o[o.facade_material.notna() | o.facade_color.notna()]; a, b = shapely.STRtree(g).query(shapely.points((o.x.values + 73.95) * KX, (o.y.values - 40.73) * KY), predicate='within')
    for name, v in (('material', o.facade_material), ('colour', o.facade_color)): D[name] = np.where(known, pd.Series(v.values[a], b).groupby(level=0).first().reindex(f).values, None)
    return D


def kinds():
    """What the records say a wall is made of: the family of its colour, and its stuff where the colour isn't known."""
    global FAM, STUFF
    FAM = np.array([next((list(FAMILY).index(f) for f, k in WORDS if k in m.lower()), -1) if isinstance(m, str) and not re.search('cornice|frame|terra cotta block|wood|siding|shingle', m, re.I) else -1 for m in D.landmark])
    STUFF = np.where(FAM >= 0, FAM, [-1 if not isinstance(m, str) else 8 if 'rick' in m or m == 'Masonry' else 9 if 'ast Iron' in m else 10 if re.search('wood|siding|shingle|clapboard', m, re.I) and 'ornice' not in m else -1 for m in D.landmark])


def seen():
    """How each building's walls look in the photos, against walls of the city lit alike: [building, side or street front, shade or sun, 5 figures], and how well they are seen."""
    acc, weight = np.zeros((len(D), 2, 2, 5)), np.zeros((len(D), 2, 2))
    for key in KEYS:
        A = np.concatenate([np.load(f) for f in glob.glob(f'{W}/s/{key}/*.npy')]); A = A[(A[:, 1] >= 6) & ((A[:, 0] % 2 == 0) | (A[:, 3] > .1))]; who = A[:, 0].astype(int); b, f, lit, cos = who // 4, who % 4 // 2, who % 2, A[:, 3]; haze = np.percentile(A[A[:, 1] >= 20][:, 5:8], 1, 0) * .85
        M, B = np.log(np.maximum(A[:, 8:11] - haze, 6)), np.log(np.maximum(A[:, 11:14] - haze, 8)); q = pd.DataFrame(np.stack([B.mean(1), B[:, 0] - B[:, 1], B[:, 0] - B[:, 2], M[:, 0] - M[:, 1], M[:, 0] - M[:, 2]], 1))
        alike = np.where(lit == 1, np.digitize(cos, (.18, .28, .4, .52, .64, .76)), 10 + A[:, 16].astype(int)); flight = (A[:, 14] // 25).astype(int) * 10 + (A[:, 15] // 12).astype(int); place = np.floor(D.x.values[b] / 1500).astype(int) * 1000 + np.floor(D.y.values[b] / 1500).astype(int); green = (q[3] - q[3].groupby(alike).transform('median') < -.09) & (A[:, 1] < 400)
        for z in range(5):
            e = q[z] - q[z].groupby(alike).transform('median')
            for by, share in (([lit, flight], 1.), ([lit, place, flight], .6)): g = e.groupby(by); n = g.transform('size'); e = e - g.transform('median') * n / (n + 150) * share
            q[z] = e
        w = np.minimum(A[:, 1], 600) ** .5 * np.clip(A[:, 4] * 3, .3, 1) * np.where(lit == 1, np.clip(cos * 2.2, .3, 1), 1) * np.where(green, .1, 1); np.add.at(acc, (b, f, lit), np.clip(q.values, -1.5, 1.5) * w[:, None]); np.add.at(weight, (b, f, lit), w)
    Z = acc / np.maximum(weight, 1e-6)[..., None]; same = pd.factorize(D.cls + '_' + D.year.astype(str))[0]; P = np.c_[D.x, D.y]; d, i = cKDTree(P).query(P, k=16, distance_upper_bound=50, workers=-1); j = np.where(i < len(D), i, 0)
    row = (i < len(D)) & (same[j] == same[:, None]) & (np.abs(D.h.values[j] - D.h.values[:, None]) < 1.3) & (D.cls.values != '')[:, None]; row[:, 0] = True; w = np.minimum(weight[j], 15) * row[:, :, None, None]; total = w.sum(1); Z2 = (Z[j] * w[..., None]).sum(1) / np.maximum(total, 1e-6)[..., None]
    lot, name = pd.factorize(D.bbl + '_' + (D.h // 4).astype(int).astype(str)); many = (np.bincount(lot)[lot] > 3) & (D.bbl != '').values & (D.h > 12).values; w = np.minimum(weight, 15) * many[:, None, None]   # and so are the towers of a housing estate
    a, t = np.zeros((len(name), *Z.shape[1:])), np.zeros((len(name), 2, 2)); np.add.at(t, lot, w); np.add.at(a, lot, Z * w[..., None]); Z2[many], total[many] = (a / np.maximum(t, 1e-6)[..., None])[lot[many]], t[lot[many]]; return Z2, total


BINS = ((2, 6), (6, 14), (14, 1e9))
def learn(use):
    """How a colour shows in the photos, x = [colour, 1] S, and how much it scatters when badly, fairly or well seen; in shade and in sun."""
    out = []
    for lit in (0, 1):
        m = use & (FAM >= 0) & (SEEN[:, 1, lit] >= 4); X = np.c_[CENTRE[FAM[m]], np.ones(m.sum())]; k = np.bincount(FAM[m], minlength=8)[FAM[m]] ** -.35; x = LOOK[m, 1, lit]; S = np.linalg.solve((X * k[:, None] ** 2).T @ X + np.diag([3, 3, 3, 0]) * m.sum() * 2e-4, (X * k[:, None] ** 2).T @ x); e = x - X @ S
        out.append((S, [np.linalg.inv(np.cov(e[(SEEN[m, 1, lit] >= a) & (SEEN[m, 1, lit] < b)].T) + np.eye(5) * 1e-4) for a, b in BINS]))
    return out


def fits(b, side, model, these=None):
    """How well each colour of the palette, or of `these`, fits what the photos show of these buildings."""
    these = SHOWN if these is None else feature(these); L = np.zeros((len(b), these.shape[-2]))
    for lit, trust in ((1, 1.), (0, .5)):
        S, scatter = model[lit]; mean = these @ S[:3] + S[3]; w = SEEN[b, side, lit]
        for (lo, hi), P in zip(BINS, scatter): q = np.flatnonzero((w >= lo) & (w < hi)); d = LOOK[b[q], side, lit][:, None] - (mean if mean.ndim == 2 else mean[q]); L[q] -= .5 * trust * np.einsum('abc,cd,abd->ab', d, P, d)
    return L


def likely(r, records=True):
    """The walls a building may have, as a list of palette names, and how sure that is."""
    k = r.cls or ('O4' if r.h > 60 else 'D1' if r.year > 2010 and r.h > 12 else 'C1'); boro = r.bbl[:1] or '1'
    if r.h > 60 and k[0] in 'EFGQTUVZ': k = 'O4'
    v = K.TOWERS.get(r.bin) or r.h > 60 and next((c for (x, y), c in K.PLACES.items() if abs(r.x - x) + abs(r.y - y) < 60), None)
    if v: return v, 1.
    if records and isinstance(r.landmark, str):
        v = K.landmark(r.landmark, k, r.h)
        if v: plain = v in (K.RED, K.ROWRED) and not any(w in r.landmark.lower() + ' ' for w in ('red ', 'flemish', 'philadelphia', 'english')); return (ROWBRICKS if v is K.ROWRED else BRICKS) if plain else v, .97
    if records and isinstance(r.material, str) and r.material in K.OSM and (r.h > 40 or not isinstance(r.inspected, str)): v = K.OSM[r.material]; return BRICKS if r.material == 'brick' else v, .95
    if records and isinstance(r.inspected, str):
        v = K.inspected(r.inspected, r.year, r.h)
        if v: return v, .85
    return K.guess(k, r.year, r.h, r.area, boro, False), .75


MASONRY = [K.RED, K.DARK, K.TAN, K.BUFF, K.WHITE, K.GREY, K.LIME, K.GRANITE]; ROWS = [K.ROWRED, K.ROWRED, K.BROWN, K.ROWLIGHT, K.ROWPAINT]; HOMES = [K.SID, K.HBRICK]
def wide(v):
    """Other walls of the same sort, should the photos insist."""
    kind = {KIND[i] for i in num(v)}; own = HOMES if K.HOUSE in kind else ROWS if K.ROW in kind else [K.GL, K.DKGL, K.PAN, K.WHITE, K.GREY, K.TAN] if K.GLASS in kind else [K.WORK] if K.WORKS in kind else MASONRY; out = np.zeros(len(PAL))
    for g in own: out[num(g)] += 1 / len(g) / len(own)
    return out


def habits(use):
    """What older buildings are made of, by class, year, height, size and borough: [building, family], learned from the landmarks in `use`; zeros for buildings unlike them."""
    X = np.c_[D.h, np.log(D.area + 1), np.where(D.year > 1700, D.year, np.nan), pd.to_numeric(D.bbl.str[:1], errors='coerce').fillna(0), pd.factorize(D.cls.str[:1], sort=True)[0], np.minimum(pd.factorize(D.cls, sort=True)[0], 250)]; m = use & (STUFF >= 0)
    old = (D.year.values > 1700) & (D.year.values < 1946) & ((D.cls.str[:1].isin(list('CDSOKLHEMWRNIP')) | D.cls.isin(['A4', 'A5', 'A9', 'B1', 'B3', 'B9']) & (D.year < 1931) & D.bbl.str[:1].isin(['1', '2', '3']))).values
    g = HistGradientBoostingClassifier(max_iter=60, learning_rate=.1, max_leaf_nodes=12, min_samples_leaf=30, l2_regularization=5., early_stopping=False).fit(X[m], STUFF[m]); out = np.zeros((len(D), len(FAMILY) + 3), np.float32); out[np.ix_(old, g.classes_)] = g.predict_proba(X[old]); return out


def prior(b, usual, records=True):
    """How likely every colour of the palette is for some buildings, before looking at photos."""
    known, P = {}, np.empty((len(b), len(PAL)))
    for n, row in enumerate(D.iloc[b].itertuples()):
        v, sure = likely(row, records); k = (tuple(v), sure)
        if k not in known: known[k] = sure * share(v) + (1 - sure) * wide(v)
        P[n] = known[k]
        if sure == .75 and usual[b[n], 0] > 0: q = usual[b[n]]; P[n] = .25 * P[n] + .75 * (q[:8] @ BY[:8] + q[8] * (.4 * BY[8 if row.h > 22 or row.cls[:1] not in 'ABCSNRK' else 11] + .6 * q[:5] @ BY[:5] / max(q[:5].sum(), 1e-4)) + q[9:11] @ BY[9:11])   # "brick" alone is as often red or tan as where the colour is on record
    return P


def share(v): out = np.zeros(len(PAL)); np.add.at(out, num(v), 1 / len(v)); return out
BY = np.stack([share(v) for v in [*FAMILY.values(), BRICKS, K.IRONS, K.SID, ROWBRICKS]]); BACK = .4 * share(K.RED) + .1 * share(K.DARK) + .25 * share(K.TAN) + .1 * share(K.BUFF) + .15 * share(K.GREY)


def choose(b):
    """Palette entries and finished colours of some buildings: side, front."""
    P = prior(b, USUAL); seed = pd.util.hash_array((D.bbl.str[:6] + D.cls + D.year.astype(str) + (D.h // 1.5).astype(int).astype(str)).values[b].astype(object)) if len(b) else []; luck = np.stack([np.random.default_rng(int(s)).gumbel(size=len(PAL)) for s in seed]); spread = lambda side: (.3 + .7 * np.exp(-SEEN[b, side].sum(1) / 8))[:, None]   # unseen rows differ from one another, houses of a row don't
    front = (np.log(P + 1e-12) + fits(b, 1, MODEL) + luck * spread(1)).argmax(1); old = (D.year.values[b] < 1946) & (D.h.values[b] < 75) & np.isin(KIND[front], [K.BRICK, K.ROW, K.STONE, K.IRON]); fancy = np.isin(KIND[front], [K.STONE, K.IRON]) | np.isin(front, num(K.BROWN + K.ROWLIGHT + K.ROWPAINT))
    own = np.zeros_like(P); own[np.arange(len(b)), front] = 1; Q = np.where(old[:, None], np.where(fancy[:, None], .12 * own + .88 * BACK, .5 * own + .5 * BACK), own); side = np.where(old, (np.log(Q + 1e-7) + fits(b, 0, MODEL) + luck * spread(0)).argmax(1), front); out = []
    for s, e in ((0, side), (1, front)):   # then lighter or darker, warmer or cooler, by part of what is left over
        w = SEEN[b, s, 1]; S = MODEL[1][0]; rest = LOOK[b, s, 1] - np.c_[SHOWN[e], np.ones(len(b))] @ S; k = w / (w + 8); light = np.clip(rest[:, 0] * 1.1, -.2, .16) * k; rg, rb = np.clip(rest[:, 1] * .7, -.05, .05) * k, np.clip(rest[:, 2] * .7, -.09, .09) * k; out += [e, PAL[e] * np.exp(np.stack([light + (rg + rb) / 3, light + (rb - 2 * rg) / 3, light + (rg - 2 * rb) / 3], 1))]
    return out


def test():
    """Landmarks with a recorded colour, judged as if nobody had written it down, by a model that has not seen their part of town."""
    part = np.random.default_rng(0).integers(0, 4, 400000)[pd.factorize((D.x // 800).astype(int) * 1000 + (D.y // 800).astype(int))[0]]; r = np.random.default_rng(1); usual = [habits(part != q) for q in range(4)]
    for high in (0, 20):
        b = np.flatnonzero((FAM >= 0) & (D.h > high) & (SEEN[:, 1].max(1) >= 6)); light = np.isin(FAM[b], [2, 3, 4, 6, 7]); target = np.array([LAB[num(v)].mean(0) for v in FAMILY.values()])[FAM[b]]; P = np.stack([share(likely(q, False)[0]) for q in D.iloc[b].itertuples()]); Q, L = np.zeros_like(P), np.zeros_like(P)
        for q in range(4): m = part[b] == q; Q[m] = np.log(prior(b[m], usual[q], False) + 1e-7); L[m] = fits(b[m], 1, learn(part != q))
        for name, e in (('rules alone', np.array([r.choice(len(PAL), p=p) for p in P])), ('with habits', Q.argmax(1)), ('and photos', (Q + L).argmax(1))): print(f'over {high} m, {len(b)} landmarks, {name}: light or dark right {((LAB[e][:, 0] > 59) == light).mean():.0%}, off by {np.sqrt(((LAB[e] - target) ** 2).sum(1)).mean():.1f}', flush=True)


if __name__ == '__main__':
    site = sys.argv[1]; D = buildings(); kinds(); LOOK, SEEN = seen(); test(); every = np.ones(len(D), bool); MODEL, USUAL = learn(every), habits(every)
    with ProcessPoolExecutor(4) as pool: side, s, front, f = (np.concatenate(v) for v in zip(*pool.map(choose, np.array_split(np.arange(len(D)), 64))))
    b = np.flatnonzero(D.colour.map(lambda c: bool(re.fullmatch('#[0-9A-Fa-f]{6}', str(c))) and len(set(str(c)[1:].lower())) > 2) & D.landmark.isna() & ~D.bin.isin(list(K.TOWERS))); own = np.array([K.colour(c) for c in D.colour[b]], float); l = own.mean(1, keepdims=True)
    gain = pd.Series(np.diff(fits(b, 1, MODEL, np.stack([f[b], own], 1)))[:, 0]).groupby(D.colour[b].values).transform('mean').values > -.25; b, own = b[gain], (own * np.clip(l, 45, 215) / np.maximum(l, 1))[gain]; s[b] = f[b] = own; print(len(b), 'buildings in a colour that a volunteer picked from a picture and that fits ours')
    print('seen in the photos:', round((SEEN.sum((1, 2)) > 6).mean() * 100), '% of buildings,', round((SEEN.sum((1, 2)) > 6)[D.h > 20].mean() * 100), '% of those over 20 m'); colours, kinds = np.r_[s, f], np.r_[KIND[side], KIND[front]]; palette, look = [list(p) for p in K.P], np.zeros(len(colours), np.uint8); r = np.random.default_rng(0)
    room = 255 - len(palette); much = np.tile(D.h.values * np.sqrt(D.area.values + 60), 2); size = np.bincount(kinds, much, 10) ** .5; size = np.floor(size / size.sum() * room).astype(int)   # by how much wall there is
    for k in np.flatnonzero(size):
        m = np.flatnonzero(kinds == k); x = K.lab(np.clip(colours[m], 12, 245)); c, _ = kmeans2(x[r.choice(len(m), min(len(m), 60000), p=much[m] / much[m].sum())], max(size[k], 1), iter=25, minit='++', seed=1); near = cKDTree(c).query(x, workers=-1)[1]; look[m] = len(palette) + near; total = np.bincount(near, minlength=len(c)); mean = np.stack([np.bincount(near, colours[m][:, z], len(c)) for z in range(3)], 1) / np.maximum(total, 1)[:, None]; palette += [[*(int(round(v)) for v in np.clip(q, 12, 245)), int(k)] for q in mean]
    look = look.reshape(2, -1).T; np.save(f'{SHAPES}/looks.npy', look); d = json.load(open(site + '/looks.json')); d['palette'] = palette; print(len(palette), 'colours,', size)
    # the same buildings seen from afar
    foot = np.load(f'{SHAPES}/tidy_foot.npy'); known = np.flatnonzero(foot >= 0); tree = shapely.STRtree(shapely.from_wkb(pd.read_pickle(f'{RAW}/foot.pkl').g.values[foot[known]])); of = lambda x, y: next(iter(known[tree.query(shapely.Point(x, y), predicate='within')]), None)
    import base64
    def redo(name, places, keep=lambda i: False): v = bytearray(base64.b64decode(d['by'][name])); hit = [of(*p) for p in places]; n = 0; [v.__setitem__(i, int(look[b, 1])) for i, b in enumerate(hit) if b is not None and not keep(i)]; d['by'][name] = base64.b64encode(bytes(v)).decode(); print(name, sum(b is not None for b in hit), 'of', len(hit))
    marks = json.load(open(site + '/landmarks.json')); redo('tall', [shapely.Polygon(K.ring(q)).centroid.coords[0] if len(q) > 7 else K.ring(q)[0] for q in json.load(open(site + '/tall.json'))]); redo('landmarks', [(m['x'] / 10, m['y'] / 10) for m in marks], lambda i: marks[i]['name'] in K.KNOWN); json.dump(d, open(site + '/looks.json', 'w'), separators=(',', ':'))
