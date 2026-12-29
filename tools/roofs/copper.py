"""Finds shrubs and lawns of site/data/u/ that are none: old copper roofs, roof terraces painted green, tennis courts and green glass, which the infrared summer photo takes for plants.      usage: python3 tools/roofs/copper.py WORK site/data
WORK keeps tiles of the city's photo of 2016 (450 MB); a minute or two after the first time. Writes copper.json, where these stand, squares and places as in gone.json; settle.py leaves them out. Run it again only after pack.py.
Verdigris and green paint have as much blue as green in the photo, leaves have not. A place counts when its neighbours within 12 m look the same. The larger groups were checked by eye in the photo (386 groups, about 370 right); PLANTS are those that are real."""
import collections, glob, json, math, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import cv2, numpy as np
from common import CELL, columns, packed, two, unzip
WORK, SITE = sys.argv[1:3]; N = 2 ** 19 * 256; HERE = os.path.dirname(os.path.abspath(__file__))
PLANTS = [(-1700, 7444), (-4752, 1494), (-1908, 1823), (-4876, 1388), (-2115, 2565), (-4500, -1390), (-4706, -938), (-5440, -1745), (-2918, -882), (-5374, -2194), (-3394, 5011), (-3942, 368)]   # the High Line, Rockefeller Center's roof gardens, Liberty Park ...
PHOTO = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2016/MapServer/tile/19/%d/%d'
P = []
for f in glob.glob(f'{SITE}/u/*_*.json'):
    for k, v in json.load(open(f)).items():
        i, j = map(int, k.split('_')); c = columns(unzip(v)); m = c['kind'] <= 1; P.append(np.stack([c['x'][m] / 10 + i * CELL, c['y'][m] / 10 + j * CELL], 1)); corner = np.r_[0, np.cumsum(c['ring'])]; first = np.r_[0, np.cumsum(c['rings'])]
        P.append(np.array([(c['X'][a:b].mean() / 10 + i * CELL, c['Y'][a:b].mean() / 10 + j * CELL) for s in range(c['S']) if c['Kind'][s] <= 1 for a, b in [(corner[first[s]], corner[first[s] + 1])]]).reshape(-1, 2))
P = np.unique(np.concatenate(P).round(2), axis=0); u = (P[:, 0] / 84478 - 73.95 + 180) / 360 * N; v = (1 - np.arcsinh(np.tan(np.radians(P[:, 1] / 111049 + 40.73))) / math.pi) / 2 * N; by = collections.defaultdict(list)
for n, (a, b) in enumerate(zip(u, v)): by[int(a // 256), int(b // 256)].append(n)
def get(k):
    f = '%s/%d_%d' % (WORK, *k)
    if os.path.exists(f): return
    try: b = urllib.request.urlopen(PHOTO % k[::-1], timeout=20).read()
    except Exception: b = b''
    open(f, 'wb').write(b)
def look(k):
    """How much of the metre around each place is verdigris."""
    im = cv2.imread('%s/%d_%d' % (WORK, *k)) if os.path.getsize('%s/%d_%d' % (WORK, *k)) else None; out = []
    if im is None: return out
    im = im[..., ::-1].astype(np.float32) * np.float32([1.054, 1.061, .99])
    for n in by[k]: a, b = int(u[n] % 256), int(v[n] % 256); q = im[max(0, b - 2):b + 3, max(0, a - 2):a + 3].reshape(-1, 3); out.append((n, ((q[:, 1] > q[:, 0] * 1.10) & (q[:, 2] > q[:, 0] * 1.03) & (q @ np.float32([.3, .59, .11]) > 85)).mean()))
    return out
if __name__ == '__main__':
    from scipy.spatial import cKDTree
    os.makedirs(WORK, exist_ok=True)
    with ThreadPoolExecutor(32) as t: list(t.map(get, by))
    with Pool(4) as p: R = [r for l in p.map(look, list(by), 64) for r in l]
    s = np.zeros(len(P))
    for n, o in R: s[n] = o
    near = cKDTree(P).query_ball_point(P, 12); share = np.array([s[n].mean() for n in near]); of = -np.ones(len(P), int); groups = []
    for n in np.where((share > .45) & (s > .55))[0]:
        if of[n] >= 0: continue
        todo = [n]; of[n] = len(groups); g = []
        while todo:
            a = todo.pop(); g.append(a)
            for b in near[a]:
                if of[b] < 0 and share[b] > .35: of[b] = len(groups); todo.append(b)
        groups.append(g)
    out = collections.defaultdict(list); n = 0
    for g in groups:
        x, y = (P[g].min(0) + P[g].max(0)) / 2
        if len(g) < 3 or len(g) < 8 and s[g].mean() < .6 or any(math.hypot(x - a, y - b) < 9 for a, b in PLANTS): continue
        n += 1
        for a, b in P[g]: i, j = int(a // CELL), int(b // CELL); out[f'{i}_{j}'].append((a - i * CELL, b - j * CELL))
    json.dump({k: packed(np.round(np.array(l) * 10).astype('<u2').tobytes()) for k, l in out.items()}, open(HERE + '/copper.json', 'w'), separators=(',', ':')); print(len(P), 'plants,', sum(map(len, out.values())), 'on', n, 'roofs are copper or paint')
