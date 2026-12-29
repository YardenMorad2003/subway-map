"""Lets the guessed wall colours learn from the fronts read in the 1980s tax photos, and writes a new table for put.py.

usage: python3 tools/walls/tax_learn.py WORK TABLE test          how often it is right on houses held back
       python3 tools/walls/tax_learn.py WORK TABLE NEW_TABLE     the new table (same form as TABLE, which is wall-colors-5.npz of again.py)
WORK holds facts.pkl (tools/windows/facts.py on the site/data that TABLE was put into), tax/sample.csv and tax/read.csv (tax_sample.py, tax_read.py) and raw/nycha.json (NYC Open Data phvi-damg).

What it does. A front is dark (red and brown brick, brownstone, dark shingles), medium (tan and grey) or light (white, cream, pale stone), and warm or without colour. The photos say which, for the few thousand buildings of the sample.
From those a model learns what to expect of a building by its use, age, height, size, place, the colour it has now (which knows the aerial photos) and the fronts read near it. Every building whose colour is not on record then gets
dark, medium or light as often as the model expects it, the same for houses of a row; if that is what it had, it keeps its colour, otherwise it takes a colour of its own kind of wall, as common among such buildings of its borough.
Buildings of the sample itself take what their photo shows. The kind of wall never changes, so windows stay as they are (styles.npz).
Left alone: fronts with a colour on record (landmark database, landmark reports, known.json), housing estates, glass, everything built after 1982 (the photo shows what stood there before) and everything outside the city.
The test hides whole squares of 800 m, learns from the rest, and counts on the hidden buildings how often dark or not dark agrees with their photo: for the colours as they are now, and for the new ones.
A photo is no measurement: sun and shade shift it, trees and neighbours get in the way, and fronts were painted, cleaned or rebuilt since the 1980s.
"""
import json, os, sys

import cv2
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from tax_sample import family, rowkey

DARK, LIGHT, WARM, ROW = 48., 68., 4.5, 2   # lightness (CIE L) below which a front counts as dark and above which as light; yellowness (b) from which it is warm; photos a row needs before all its houses take their tone
KX, KY = 84478, 111049; GLASS, SLAB = 3, 4; HERE = os.path.dirname(os.path.abspath(__file__))
ESTATES = [(40.7325, -73.9780, 450), (40.7480, -73.9990, 320), (40.7155, -73.9855, 230), (40.7125, -73.9775, 250), (40.7155, -73.9805, 190), (40.8145, -73.9345, 230), (40.8385, -73.8600, 700), (40.8740, -73.8290, 1400), (40.8140, -73.9585, 180), (40.7595, -73.9945, 140), (40.7375, -73.9735, 160),
           (40.7090, -74.0030, 180), (40.7915, -73.9425, 240), (40.7345, -73.8120, 650), (40.7345, -73.7800, 750), (40.6930, -73.9805, 170), (40.6480, -73.8830, 900), (40.7125, -73.9835, 170), (40.7110, -73.9960, 140), (40.8855, -73.8900, 450), (40.7610, -73.9390, 400)]   # the estates of again.py


def lab(rgb): x = cv2.cvtColor(np.asarray(rgb, np.uint8)[None], cv2.COLOR_RGB2LAB)[0].astype(float); return np.c_[x[:, 0] / 2.55, x[:, 1] - 128, x[:, 2] - 128]
def tone(L): return (np.asarray(L) >= DARK).astype(int) + (np.asarray(L) >= LIGHT)   # 0 dark, 1 medium, 2 light
def rows(F): return pd.factorize(rowkey(F))[0]   # houses of a row, as in again.py


def load(work, table):
    F = pd.read_pickle(f'{work}/facts.pkl'); T = np.load(table); P = T['palette']; gap, at = cKDTree(np.c_[T['x'], T['y']]).query(F[['x', 'y']].values, distance_upper_bound=5); F['t'] = np.where(np.isfinite(gap), at, -1); ok = F.t.values >= 0
    F['face'] = np.where(ok, T['front'][np.maximum(F.t.values, 0)], F.face); F['wall'] = np.where(ok, T['side'][np.maximum(F.t.values, 0)], F.wall); F['fam'] = [family(m) for m in F.l_mat_prim]; told = json.load(open(f'{HERE}/reports.json'))
    known = np.array([bool(told.get(b, {}).get('front')) or told.get(b, {}).get('paint') is not None for b in F.bin]) | (F.fam != '').values
    pts = shapely.points(F.mx.values, F.my.values); homes = [shapely.make_valid(shapely.transform(shapely.geometry.shape(q['geometry']), lambda p: (p - (-73.95, 40.73)) * (KX, KY))) for q in json.load(open(f'{work}/raw/nycha.json'))['features']]
    estate = np.zeros(len(F), bool); estate[shapely.STRtree(pts).query(homes, predicate='contains')[1]] = True
    for la, lo, r in ESTATES: estate |= (np.hypot(F.mx - (lo + 73.95) * KX, F.my - (la - 40.73) * KY) < r).values & (F.high > 14).values
    for x, y, *_ in json.load(open(f'{HERE}/known.json')): known |= (np.hypot(F.mx - x, F.my - y) < 25).values
    F['free'] = ok & ~known & ~estate & (F.bbl.str.len() == 10).values & (F.year > 1700).values & (F.year < 1983).values & ~np.isin(P[F.face.values, 3], [GLASS]); return F, T, P


READ = ['L', 'rel', 'L2', 'L3', 'share', 'share2', 'k25', 'k50', 'k75', 'k90', 'kept', 'mL', 'midL', 'mid25', 'mid75', 'lo', 'hi', 'sky', 'gL', 'g25', 'g75', 'sd', 'a', 'b', 'a0', 'b0', 'a2', 'b2', 'sat', 'wide']
def measures(R): span = (R.hi - R.lo).values[:, None]; return np.c_[R[READ].values, (R[['L2', 'k50', 'k75']].values - R.lo.values[:, None]) / span, np.hypot(R.a, R.b)]
def reader(X, y): return make_pipeline(StandardScaler(), LogisticRegression(C=.05, max_iter=3000)).fit(X, y)


def photos(work, F):
    """The readings, with the building's row in F, what was seen by eye where somebody looked (0 dark, 1 medium, 2 light, else -1), and warm or not."""
    lists = [pd.read_csv(f, dtype={'bbl': str})[['bbl', 'i']] for f in (f'{work}/tax/sample.csv', f'{work}/tax/rows.csv') if os.path.exists(f)]; R = pd.read_csv(f'{work}/tax/read.csv', dtype={'bbl': str}).merge(pd.concat(lists).drop_duplicates('bbl'), on='bbl'); R = R[(R.sat >= 2.5) & (R.n >= 1500)].reset_index(drop=True)
    eye = pd.read_csv(f'{HERE}/tax_eye.csv', dtype={'bbl': str}).set_index('bbl').eye.map(dict(D=0, M=1, L=2)); R['eye'] = eye.reindex(R.bbl.values).fillna(-1).astype(int).values; R['warm'] = (R.b >= WARM).astype(int)
    R['mx'], R['my'] = F.mx.values[R.i], F.my.values[R.i]; R['free'] = F.free.values[R.i]; R['row'] = rows(F)[R.i]; return R


def toned(R, use):
    """How likely each reading is a dark, a medium, a light front: learned from the photos somebody looked at (those of `use`)."""
    X = measures(R); m = use & (R.eye.values >= 0); return full(reader(X[m], R.eye.values[m]), X)


def near(xy, R, skip=None, k=6):
    """What the photos near each place show: shares of dark, light and warm fronts among the k nearest readings, and how far they are. skip: for each place a reading not to count (its own)."""
    d, i = cKDTree(R[['mx', 'my']].values).query(xy, k=k + 1, workers=-1); i = np.minimum(i, len(R) - 1)
    if skip is not None: own = i == skip[:, None]; order = np.argsort(own, 1, kind='stable'); d, i = np.take_along_axis(d, order, 1), np.take_along_axis(i, order, 1)
    d, i = d[:, :k], i[:, :k]; w = 1 / (d + 60); w /= w.sum(1, keepdims=True); t = R[['p0', 'p1', 'p2']].values[i]; return np.c_[(t[..., 0] * w).sum(1), (t[..., 2] * w).sum(1), (R.warm.values[i] * w).sum(1), np.log(d[:, 0] + 10), np.log(d[:, -1] + 10)]


def features(F, P, hood):
    L = lab(P[:, :3]); f, w = F.face.values, F.wall.values; boro = pd.to_numeric(F.bbl.str[:1], errors='coerce').fillna(0).values
    return np.c_[F.high, np.log(F.area + 1), F.year, boro, pd.factorize(F.bldgclass.str[:1], sort=True)[0], np.minimum(pd.factorize(F.bldgclass, sort=True)[0], 250), F.numfloors, np.log1p(F.unitsres), np.log1p(F.front), F.fronts, F.small, (F.histdist != '').astype(int),
                 .4885 * F.mx + .8726 * F.my, .8726 * F.mx - .4885 * F.my, L[f], P[f, 3], L[w, 0], hood]


def model(X, p):
    """Learns the tone from readings that are not sure: each counts for every tone as much as it is likely to be it."""
    n, k = p.shape; return HistGradientBoostingClassifier(max_iter=120, learning_rate=.05, max_leaf_nodes=10, min_samples_leaf=40, l2_regularization=4., categorical_features=[3, 4], random_state=1).fit(np.tile(X, (k, 1)), np.repeat(np.arange(k), n), sample_weight=p.T.ravel() + 1e-6)


def draw(p, seed):
    """One class for each row of p, as likely as p says; the same seed gives the same luck."""
    u = np.array([np.random.default_rng(int(s)).random() for s in seed]); return np.minimum((u[:, None] > np.cumsum(p, 1)).sum(1), p.shape[1] - 1)


def full(m, X, n=3): p = np.zeros((len(X), n)); p[:, m.classes_] = m.predict_proba(X); return p


def mates(R, read, least=1):
    """For each reading what the other photos of its row say (their mean), or nan where there are fewer than `least` others."""
    out = np.full((len(R), 3), np.nan)
    for idx in R.groupby('row').indices.values():
        if len(idx) > least:
            total = read[idx].sum(0)
            for j in idx: out[j] = (total - read[j]) / (len(idx) - 1)
    return out


def test(work, table):
    F, T, P = load(work, table); R = photos(work, F); L = lab(P[:, :3])[:, 0]; now = tone(L[F.face.values[R.i]]); cell = (R.mx // 800).astype(int) * 10000 + (R.my // 800).astype(int); fold = (pd.util.hash_array(cell.values) % 5).astype(int); p3, read = np.zeros((len(R), 3)), np.zeros((len(R), 3))
    for k in range(5):
        t = toned(R, fold != k); read[fold == k] = t[fold == k]; R['p0'], R['p1'], R['p2'] = t.T; a, b = np.flatnonzero((fold != k) & R.free.values), np.flatnonzero(fold == k); A = R.iloc[a].reset_index(drop=True)
        Xa = features(F.iloc[A.i], P, near(A[['mx', 'my']].values, A, np.arange(len(A)))); Xb = features(F.iloc[R.i.values[b]], P, near(R[['mx', 'my']].values[b], A)); p3[b] = full(model(Xa, t[a]), Xb)
    got = draw(p3, pd.util.hash_array(rows(F)[R.i].astype(str).astype(object)) % 2**32); e = R.eye.values; m = R.free.values & (e >= 0)
    print(len(R), 'photos read;', (e >= 0).sum(), 'of them looked at by eye,', m.sum(), 'of these are buildings without a colour on record')
    print('dark, medium, light of 100 by eye: %d %d %d' % tuple(100 * np.bincount(e[m], minlength=3) / m.sum()), '| in the table now: %d %d %d' % tuple(100 * np.bincount(now[m], minlength=3) / m.sum()), '| as the photos are read, all %d: %d %d %d' % (R.free.sum(), *(100 * read[R.free.values].mean(0))))
    def score(q, lines):
        t = e[q]
        for label, v in lines: print(f'   {label:58s} {100 * np.mean((v > 0) == (t > 0)):5.1f} {100 * np.mean(v == t):5.1f} {100 * np.mean(np.abs(v - t) == 2):5.1f}')
    head = 'of 100: right on dark or not dark / the same of dark, medium, light / far off (dark for light or light for dark)'
    for name, q in (('all', m), ('Manhattan', m & (F.bbl.str[:1].values[R.i] == '1')), ('over 20 m', m & (F.high.values[R.i] > 20)), ('low houses outside Manhattan', m & (F.high.values[R.i] <= 20) & (F.bbl.str[:1].values[R.i] != '1'))):
        print(f'-- {name}, {q.sum()} buildings held back, {head}'); score(q, (('colours as they are now', now[q]), ('the photo of the building itself, as the reader reads it', read[q].argmax(1)), ('no photo: new colours by the model, drawn as a table would be', got[q]), ('no photo: the likeliest answer of the model', p3[q].argmax(1)), ('always medium', np.ones(q.sum(), int))))
    for least in (1, 2):
        mate = mates(R, read, least); q = m & ~np.isnan(mate[:, 0]); print(f'-- rows of alike houses, {q.sum()} buildings held back whose row has at least {least} other photo{"s" * (least > 1)}:'); score(q, (('colours as they are now', now[q]), ('the photos of other houses of the row, as read', np.nan_to_num(mate[q]).argmax(1)), ('the photo of the building itself, as read', read[q].argmax(1))))
        by_eye = mates(R[e >= 0].reset_index(drop=True), np.eye(3)[e[e >= 0]], least); full_ = np.full((len(R), 3), np.nan); full_[e >= 0] = by_eye; q = m & ~np.isnan(full_[:, 0])
        if q.sum(): score(q, ((f'other houses of the row, seen by eye ({q.sum()} buildings)', np.nan_to_num(full_[q]).argmax(1)),))
    k = (e >= 0) & F.fam.isin(['red', 'dark', 'tan', 'white', 'stone']).values[R.i]; rec = F.fam.isin(['tan', 'white', 'stone']).values[R.i]; print(f'-- the landmark records ({k.sum()} fronts recorded as red or dark brick, or as tan or white brick, limestone or marble) agree with the eye on dark or not dark: {100 * np.mean((e[k] > 0) == rec[k]):.1f}')


def table(work, old, new):
    F, T, P = load(work, old); R = photos(work, F); t = toned(R, np.ones(len(R), bool)); seen = R.eye.values >= 0; t[seen] = np.eye(3)[R.eye.values[seen]]; LAB = lab(P[:, :3]); L = LAB[:, 0]; kind = P[:, 3]; row = rows(F); free = F.free.values   # what somebody saw counts before the reader
    want, hot = np.full(len(F), -1), np.zeros(len(F), int); n = np.bincount(R.row, minlength=row.max() + 1); many = n >= ROW; by = np.stack([np.bincount(R.row, t[:, k], len(n)) for k in range(3)], 1); warm = np.bincount(R.row, R.warm, len(n)) / np.maximum(n, 1)
    m = free & many[row]; want[m] = by[row[m]].argmax(1); hot[m] = warm[row[m]] >= .5; own = free[R.i.values]; want[R.i.values[own]] = t[own].argmax(1); hot[R.i.values[own]] = R.warm.values[own]   # first the row, then the building's own photo
    b = np.flatnonzero(want >= 0); face = F.face.values[b]; had = tone(L[face]); boro = F.bbl.str[:1].values[b]; out = face.copy(); change = np.flatnonzero(want[b] != had); seed = pd.util.hash_array(row[b].astype(str).astype(object)) % 2**32
    count = np.zeros((6, 251)); np.add.at(count, (pd.to_numeric(F.bbl.str[:1], errors='coerce').fillna(0).astype(int).clip(0, 5).values, F.face.values), 1); is_warm = (LAB[:, 2] >= 7.5) | (LAB[:, 1] >= 5)   # of the palette's true colours
    for (k, t_, h, bo), g in pd.DataFrame(dict(k=kind[face[change]], t=want[b][change], h=hot[b][change], bo=boro[change], n=change)).groupby(['k', 't', 'h', 'bo']).n:
        e = np.flatnonzero((kind == k) & (tone(L) == t_)); e2 = e[is_warm[e] == bool(h)]; e = e2 if len(e2) else e
        if not len(e): continue   # this kind of wall has no such tone
        w = count[int(bo), e] + count[:, e].sum(0) * .02 + 1e-3; luck = np.array([np.random.default_rng(int(s) ^ 0x1980).random() for s in seed[g.values]]); was = had[g.values]
        for step in np.unique(was):   # one tone further: only the half of the colours that lies nearer to the old tone, because where dark ends and medium begins is a matter of the photo's exposure and of the eye
            q = np.ones(len(e), bool) if abs(step - t_) > 1 or len(e) < 2 else (L[e] <= np.median(L[e])) if step < t_ else (L[e] >= np.median(L[e])); c, v = e[q], w[q]; i = g.values[was == step]; out[i] = c[np.minimum(np.searchsorted(np.cumsum(v / v.sum()), luck[was == step]), len(c) - 1)]   # houses of a row take the same
    front = T['front'].copy(); front[F.t.values[b]] = out; print(len(R), 'photos,', own.sum(), 'buildings take the tone of their own photo,', len(b) - own.sum(), 'that of their row;', (out != face).sum(), 'of them change colour')
    print('dark, medium, light of 100 among them before: %d %d %d' % tuple(100 * np.bincount(had, minlength=3) / len(b)), 'after: %d %d %d' % tuple(100 * np.bincount(tone(L[out]), minlength=3) / len(b))); np.savez_compressed(new, x=T['x'], y=T['y'], side=T['side'], front=front, palette=P)


if __name__ == '__main__': test(*sys.argv[1:3]) if sys.argv[3] == 'test' else table(*sys.argv[1:4])
