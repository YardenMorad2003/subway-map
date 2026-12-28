"""Gives every tree in site/data/t a kind, and says which ones stand in a pit in the sidewalk.  kinds.py site/data [TREES_CSV]
Works on the files trees.py makes, once. The fourth byte of a tree changes from 6 bits of size and 1 bit for needles to: 4 bits of size, 3 of kind, 1 for a pit.
Trees on the city's list have the kind written there. All others (from the land cover) get a likely one: big spreading trees in parks, a mix elsewhere."""
import sys, os, json, base64, glob, numpy as np, pandas as pd, shapely
from scipy.spatial import cKDTree
AIRY, PLANE, EGG, NARROW, VASE, ROUND, NEEDLE, SMALL = range(8)
OF = {AIRY: 'Gleditsia Styphnolobium Sophora Gymnocladus Robinia Koelreuteria Maackia Ailanthus Cladrastis Fraxinus Juglans Phellodendron Albizia', PLANE: 'Platanus Populus Liriodendron',
      EGG: 'Pyrus Tilia Carpinus Ostrya Corylus Magnolia Eucommia Fagus Nyssa Betula Parrotia Cercidiphyllum Alnus', NARROW: 'Ginkgo Metasequoia Taxodium', VASE: 'Zelkova Ulmus Celtis',
      NEEDLE: 'Pinus Picea Tsuga Juniperus Thuja Cedrus Abies Taxus Ilex Cryptomeria Chamaecyparis', SMALL: 'Prunus Malus Crataegus Cercis Syringa Cornus Amelanchier Lagerstroemia Hibiscus Chionanthus Viburnum'}
GENUS = {g: k for k, v in OF.items() for g in v.split()}
LIKELY = {'park': [.05, .13, .12, 0, .22, .48, 0, 0], 'yard': [.13, .10, .17, .02, .10, .40, 0, .08], 'low': [.08, 0, .20, .04, .06, .24, 0, .38]}

def lines(site):
    """Points every 4 m along all streets, with how far from the middle a tree in the sidewalk can stand."""
    P, R = [], []
    for cell in json.load(open(site + '/streets.json')).values():
        for kind, _, *v in cell:
            p = np.cumsum(np.array(v, float).reshape(-1, 2), 0) / 10; d = np.hypot(*np.diff(p, axis=0).T)
            for i in range(len(d)): n = max(1, int(d[i] / 4)); P.append(p[i] + (p[i + 1] - p[i]) * (np.arange(n) / n)[:, None]); R.append(np.full(n, [17, 14, 11.5][min(kind, 2)]))
    return cKDTree(np.vstack(P)), np.concatenate(R)

if __name__ == '__main__':
    site, csv = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.environ.get('PHOTO_WORK', '/tmp/w') + '/raw/trees.csv'; rng = np.random.default_rng(3)
    packs = {f: json.load(open(f)) for f in glob.glob(site + '/t/*.json')}; keys = [(f, k) for f in packs for k in packs[f]]; raw = [np.frombuffer(base64.b64decode(packs[f][k]), np.uint8).reshape(-1, 4) for f, k in keys]; b = np.vstack(raw).copy(); before = sum(map(os.path.getsize, packs))
    if (b[:, 3] & 128).any(): sys.exit('These files have their kinds already.')
    ij = np.repeat(np.array([list(map(int, k.split('_'))) for _, k in keys]), [len(r) for r in raw], 0); a = b[:, 0].astype(np.int64) | (b[:, 1].astype(np.int64) & 15) << 8; v = b[:, 1].astype(np.int64) >> 4 | b[:, 2].astype(np.int64) << 4
    x, y = ij[:, 0] * 2000 + (a + .5) / 4096 * 2000, ij[:, 1] * 2000 + (v + .5) / 4096 * 2000; size = (b[:, 3] & 63) / 63 * 5.6 + 1.2; key = (((ij[:, 0] + 200) * 1000 + ij[:, 1] + 200) << 24) + (a << 12) + v
    t = pd.read_csv(csv, usecols=['geometry', 'genusspecies']); g = t.geometry.str.extract(r'\(([-\d.]+) ([-\d.]+)\)').astype(float).values; tx, ty = (g[:, 0] + 73.95) * 84478, (g[:, 1] - 40.73) * 111049; ti, tj = np.floor(tx / 2000), np.floor(ty / 2000)
    tk = (((ti + 200) * 1000 + tj + 200).astype(np.int64) << 24) + (np.clip((tx - ti * 2000) / 2000 * 4096, 0, 4095).astype(np.int64) << 12) + np.clip((ty - tj * 2000) / 2000 * 4096, 0, 4095).astype(np.int64); kind = t.genusspecies.fillna('').str.split().str[0].map(GENUS).fillna(ROUND).astype(int).values
    o = np.argsort(tk); at = np.clip(np.searchsorted(tk[o], key), 0, len(o) - 1); listed = tk[o][at] == key; out = kind[o][at]
    parks = [shapely.make_valid(shapely.polygons(np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10)) for p in json.load(open(site + '/base.json'))['parks'] for r in p[:1] if len(r) >= 6]; tree = shapely.STRtree(parks); inside = np.zeros(len(b), bool); inside[tree.query(shapely.points(x, y), predicate='within')[0]] = True
    for name, who in (('low', size < 2.6), ('park', (size >= 2.6) & inside), ('yard', (size >= 2.6) & ~inside)): who = who & ~listed; out[who] = rng.choice(8, who.sum(), p=LIKELY[name])
    out[(b[:, 3] & 64) > 0] = NEEDLE
    T, R = lines(site); near, i = T.query(np.c_[x, y], distance_upper_bound=20, workers=-1); pit = listed & ~inside & (near > 3) & (near < R[np.minimum(i, len(R) - 1)])
    b[:, 3] = np.round((size - 1.2) / 5.6 * 15).astype(int) | out << 4 | pit << 7; n = 0
    for (f, k), r in zip(keys, raw): packs[f][k] = base64.b64encode(b[n:n + len(r)].tobytes()).decode(); n += len(r)
    for f, v in packs.items(): json.dump(v, open(f, 'w'), separators=(',', ':'))
    print(len(b), 'trees', listed.sum(), 'on the list', pit.sum(), 'in a pit', 'kinds', np.bincount(out, minlength=8), 'MB', before / 1e6, sum(map(os.path.getsize, packs)) / 1e6)
