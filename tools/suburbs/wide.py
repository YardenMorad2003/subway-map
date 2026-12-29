"""How wide the streets of the suburbs really are: measures a sample in the states' aerial photos, to check WIDE and ONE in streets.py.

usage: python3 tools/suburbs/wide.py WORK [HOW_MANY]     (after streets.py; needs numpy, pillow and shapely; a few minutes, 60 KB a street)

For some hundred straight stretches without a lane count it fetches 44 m of New Jersey's photo of 2020 or New York State's latest (both free, taken before the leaves are out), turns it along the street and
reads the tone across: asphalt is grey and even, lawns, concrete and roofs are not. The width is the run of asphalt around the middle. Prints the median for each sort of street.
Trees, shade and parked cars spoil single streets, so only the medians count; a parked car makes a street narrower by its own width, which is why the upper quarter is printed too.
"""
import collections, io, os, pickle, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
NJ = 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/export'; NY = 'https://orthos.its.ny.gov/arcgis/rest/services/wms/Latest/MapServer/export'
HALF, PX = 22., .15; NAMES = ['residential', 'small', 'unclassified', 'tertiary', 'secondary', 'primary']


def photo(work, k, x, y, state):
    f = f'{work}/wide/{k}.jpg'
    if not os.path.exists(f):
        box = ','.join(f'{v:.7f}' for v in ((x - HALF) / 84478 - 73.95, (y - HALF) / 111049 + 40.73, (x + HALF) / 84478 - 73.95, (y + HALF) / 111049 + 40.73)); n = int(2 * HALF / PX)
        for t in range(3):
            try: open(f, 'wb').write(urllib.request.urlopen(f'{NJ if state == "nj" else NY}?bbox={box}&bboxSR=4326&imageSR=4326&size={n},{n}&format=jpg&f=image', timeout=40).read()); break
            except Exception: pass
    try: return np.asarray(Image.open(f).convert('RGB'), float)
    except Exception: return None


def across(pic, turn):
    """The tone of every 15 cm across the street: the middle half of the photo, averaged along it. Returns grey and how colourful, each -11 .. 11 m."""
    n = pic.shape[0]; c = (n - 1) / 2; t = np.arange(-11, 11.01, PX); s = np.arange(-13, 13.01, .45); ux, uy = np.cos(turn), np.sin(turn); X = c + (s[:, None] * ux - t[None] * uy) / PX; Y = c - (s[:, None] * uy + t[None] * ux) / PX   # rows run south; t to the left of the way
    v = pic[np.clip(np.round(Y).astype(int), 0, n - 1), np.clip(np.round(X).astype(int), 0, n - 1)]; grey = v.mean(2); rich = v.max(2) - v.min(2); return t, np.median(grey, 0), np.median(rich, 0), np.median(np.abs(grey - np.median(grey, 0)), 0)


def width(pic, turn):
    t, grey, rich, rough = across(pic, turn); mid = abs(t) < 1.6; g0, r0 = np.median(grey[mid]), np.median(rich[mid])
    if r0 > 26 or not 55 < g0 < 185: return None   # the middle is no bare asphalt: trees, shade
    road = (abs(grey - g0) < 17) & (rich < r0 + 13); k = len(t) // 2; lo = hi = k
    gap = 0
    while lo > 0 and gap < 4: lo -= 1; gap = 0 if road[lo] else gap + 1
    lo += gap; gap = 0
    while hi < len(t) - 1 and gap < 4: hi += 1; gap = 0 if road[hi] else gap + 1
    hi -= gap; w = t[hi] - t[lo] + PX
    return w if 4 < w < 21.5 and abs(t[hi] + t[lo]) < 5 else None


if __name__ == '__main__':
    work = sys.argv[1]; many = int(sys.argv[2]) if len(sys.argv) > 2 else 90; os.makedirs(f'{work}/wide', exist_ok=True); segs = pickle.load(open(f'{work}/segs.pkl', 'rb')); rng = np.random.default_rng(5); jobs = []; groups = collections.defaultdict(list)
    for k, s in enumerate(segs):
        c = s['c']; a, b = c[len(c) // 2 - 1], c[len(c) // 2]; m = (a + b) / 2
        if len(c) > 2 * 0 + 1 and np.hypot(*(b - a)) > 40 and not s['lanes'] and 'width' not in s['t'] and min(s['ends']) >= 1: groups[s['sort'], s['one'], 'nj' if m[0] < -1500 and m[1] < 26000 - (m[0] + 1500) * .55 else 'ny'].append((k, m, float(np.arctan2(*(b - a)[::-1]))))
    for key, v in sorted(groups.items()):
        for q in rng.permutation(len(v))[:many]: jobs.append((key, *v[q]))
    def one(j): key, k, m, turn = j; p = photo(work, k, m[0], m[1], key[2]); return key, None if p is None or p.std() < 3 else width(p, turn), segs[k]
    got = collections.defaultdict(list); told = collections.defaultdict(list)
    with ThreadPoolExecutor(6) as pool:
        for key, w, s in pool.map(one, jobs):
            told[key].append(s['w'])
            if w: got[key].append(w)
    for key in sorted(got):
        w = np.array(got[key]); print(f'{NAMES[key[0]]:13}{"one way" if key[1] else "two-way":9}{key[2]}  read {len(w):3} of {len(told[key]):3}   median {np.median(w):5.1f}   quarters {np.percentile(w, 25):5.1f} {np.percentile(w, 75):5.1f}   drawn {np.median(told[key]):5.1f}')
