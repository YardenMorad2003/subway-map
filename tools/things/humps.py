"""Finds the speed humps of New York in the city's photo from the air and writes them to site/data/humps.json.

    humps.py CLEANED WORK site/data          needs numpy, scipy and pillow; about 12 minutes and 1.4 GB in WORK, which holds the photo's pieces and can be deleted afterwards

CLEANED holds speed-humps.geojson.gz (jknp-skuy, NYC Open Data, cleaned): the blocks with speed humps, and how many each has, not where on the block. Before every hump the city paints a white arrowhead on
the lane that comes towards it, 2.25 m long and 2.1 m wide with a small filled one inside. Along each block the photo of spring 2024 (NYC Office of Technology and Innovation, 15 cm to a pixel) is laid straight, and that shape looked for.

Measured: the place and direction of each arrowhead that was found (a likeness of .55 and more, or .46 with one for the other direction beside it; samples of both kinds were looked at). Worked out: humps in blocks where nothing shows, because of
trees, shadow, cars, or because the hump is newer than the photo; they are spread evenly over the block. The word BUMP stands 18 m before the arrowhead: the average of 213 seen in the photo, which lie within about 2 m of that.

humps.json = { about, paint: { "i_j": six numbers for each mark } } as in lanes.json (tools/streets/more.mjs): kind (14), x, y of its middle from the square's corner and its length in steps of 10 cm, direction in 1/4096 of a turn, width in steps of 5 cm; a width of 43 says that the word is painted too, which the page adds (streets.js), 42 that the block has no room for it.
"""
import collections, concurrent.futures as cf, gzip, json, math, os, sys, urllib.request
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve
Z, RES, WIDE, CELL, KX, KY = 20, .15, 16., 2000, 84478, 111049; N = 2 ** Z * 256; HUMP, WORD = 14, 18.
PHOTO = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile/{z}/{y}/{x}'


def tile(work, x, y):
    f = f'{work}/{x}_{y}.jpg'
    if not os.path.exists(f):
        for left in (3, 2, 1, 0):
            try: d = urllib.request.urlopen(PHOTO.format(z=Z, x=x, y=y), timeout=30).read(); break
            except Exception:
                if not left: return None
        open(f'{f}.{os.getpid()}', 'wb').write(d); os.replace(f'{f}.{os.getpid()}', f)
    try: return np.asarray(Image.open(f).convert('RGB'))
    except Exception: return None


def straight(work, line, pool):
    """The photo along a line of longitudes and latitudes: columns along it, rows from its left to its right side."""
    q = np.array(line, float); kx = math.cos(math.radians(q[0][1])) * 111320; m = (q - q[0]) * [kx, KY]; d = np.diff(m, axis=0); long = np.hypot(*d.T); keep = long > 0; d, m, long = d[keep], m[np.r_[True, keep]], long[keep]; s = np.r_[0, np.cumsum(long)]; n = int(s[-1] / RES)
    if n < 100: return None
    t = np.arange(n) * RES; i = np.clip(np.searchsorted(s, t, 'right') - 1, 0, len(long) - 1); u = d[i] / long[i][:, None]; o = (np.arange(int(WIDE / RES)) * RES - WIDE / 2)[:, None]
    lon = q[0][0] + (np.interp(t, s, m[:, 0]) + u[:, 1] * o) / kx; lat = np.radians(q[0][1] + (np.interp(t, s, m[:, 1]) - u[:, 0] * o) / KY); X = (lon + 180) / 360 * N; Y = (.5 - np.log((1 + np.sin(lat)) / (1 - np.sin(lat))) / (4 * math.pi)) * N
    out = np.zeros(X.shape); a, b = (X // 256).astype(int), (Y // 256).astype(int); keys = np.unique(np.stack([a.ravel(), b.ravel()], 1), axis=0)
    for (x, y), im in zip(keys, pool.map(lambda k: tile(work, *map(int, k)), keys)):
        if im is not None: k = (a == x) & (b == y); out[k] = im[(Y[k] % 256).astype(int), (X[k] % 256).astype(int)].mean(1)
    return np.minimum(out, 235)


def arrowhead():
    fine = 8; n = 19; y, x = np.mgrid[0:n * fine, 0:n * fine] / fine * RES - n * RES / 2; y = np.abs(y); arm = (np.abs(y - (1.12 - x) * .47) * math.cos(math.atan(.47)) < .16) & (x > -1.12) & (x < 1.2); inner = (x > -1.12) & (x < -.35) & (y < (-.35 - x) * .55)
    return (arm | inner).astype(float).reshape(n, fine, n, fine).mean((1, 3))


def like(g, t):
    n, z, one = t.size, t - t.mean(), np.ones_like(t); m = fftconvolve(g, one, 'same') / n; s = fftconvolve(g * g, one, 'same') / n - m * m
    return fftconvolve(g, z[::-1, ::-1], 'same') / (np.sqrt(np.maximum(s, 9.) * n) * np.sqrt((z * z).sum()))


def search(job):
    """[likeness, direction along the line, metres along it, metres to its right] for the likeliest places on one line."""
    work, line = job; pool = search.pool = getattr(search, 'pool', None) or cf.ThreadPoolExecutor(8); g = straight(work, line, pool); found = []
    if g is None: return found
    for way, t in ((1, arrowhead()), (-1, arrowhead()[:, ::-1])):
        c = like(g, t); o = (np.arange(len(c)) + .5) * RES - WIDE / 2; c[~((way * o > -2.2) & (way * o < 5.5))] = 0; c[:, :30] = 0; c[:, -30:] = 0
        for _ in range(10):
            k = np.unravel_index(np.argmax(c), c.shape)
            if c[k] < .35: break
            found.append((float(c[k]), way, float((k[1] + .5) * RES), float(o[k[0]]))); c[:, max(0, k[1] - 14):k[1] + 15] = 0
    return found


def choose(found, many):
    """The arrowheads to believe: at most one for each direction and hump."""
    found = sorted(found, reverse=True); sure = [f for f in found if f[0] >= .55 or f[0] >= .46 and any(q[1] != f[1] and q[0] >= .46 and -2 < (q[2] - f[2]) * f[1] < 9 and (q[3] - f[3]) * f[1] < -1.2 for q in found)]; out = []
    for f in sure:
        near = [q for q in out if abs(q[2] - f[2]) < 14]
        if any(q[1] == f[1] for q in near) or not near and len(groups(out)) >= max(1, many): continue
        out.append(f)
    return out


def groups(marks):
    out = []
    for f in sorted(marks, key=lambda f: f[2]):
        if out and f[2] - out[-1][-1][2] < 14: out[-1].append(f)
        else: out.append([f])
    return out


if __name__ == '__main__':
    cleaned, work, site = sys.argv[1:4]; os.makedirs(work, exist_ok=True); blocks = json.load(gzip.open(cleaned + '/speed-humps.geojson.gz'))['features']; flow = {}
    if os.path.exists(work + '/found.json'): results = json.load(open(work + '/found.json'))
    else:
        with cf.ProcessPoolExecutor(max(1, os.cpu_count() - 1)) as p: results = list(p.map(search, [(work, l) for f in blocks for l in f['geometry']['coordinates']], chunksize=8))
        json.dump(results, open(work + '/found.json', 'w'))
    # Which way a street runs, by its middle point, from the city's street lines (mid.geojson beside the photo pieces, see records.mjs).
    for f in json.load(open(work + '/mid.geojson'))['features']:
        for l in (f['geometry'] or {}).get('coordinates', []): a, b = l[0], l[-1]; flow[round(a[0] + b[0], 5), round(a[1] + b[1], 5)] = (a, f['properties']['trafdir'])
    paint, told, at = collections.defaultdict(list), collections.Counter(), 0
    for f in blocks:
        many = int(f['properties']['humps'] or 0); lines = f['geometry']['coordinates']; mine = []
        for l in lines: mine.append(choose(results[at], many)); at += 1
        have = sum(len(groups(m)) for m in mine); told['humps in the list'] += many; told['humps seen in the photo'] += have
        for l, marks in zip(lines, mine):
            m = [((c[0] + 73.95) * KX, (c[1] - 40.73) * KY) for c in l]; s = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(m, m[1:])])]; scale = s[-1] or 1
            if not have and l is max(lines, key=len) and many and scale > 40:   # nothing to be seen: spread evenly, on both lanes unless the street runs one way
                a, d = flow.get((round(l[0][0] + l[-1][0], 5), round(l[0][1] + l[-1][1], 5)), (l[0], None)); same = math.dist(a, l[0]) < 1e-5; ways = (1, -1) if d == 'TW' else ((1,) if (d != 'TF') == same else (-1,))
                for i in range(many):
                    for w in ways: marks.append((0, w, scale * (i + 1) / (many + 1) - w * 1.8, w * 1.7 if len(ways) > 1 else 0))
                told['humps worked out'] += many
            for like_, way, t, o in marks:
                if t < 3 or t > scale - 3: continue
                word = 3 < t - way * WORD < scale - 3; i = min(max(int(np.searchsorted(s, t)) - 1, 0), len(m) - 2); u = np.subtract(m[i + 1], m[i]) / max(math.dist(m[i], m[i + 1]), 1e-6); x, y = np.add(m[i], u * (t - s[i])) + np.array([u[1], -u[0]]) * o; a, b = int(x // CELL), int(y // CELL)
                paint[f'{a}_{b}'] += [HUMP, round((x - a * CELL) * 10), round((y - b * CELL) * 10), 23, round(math.atan2(way * u[1], way * u[0]) / math.tau * 4096) % 4096, 43 if word else 42]; told['arrowheads'] += 1; told['words'] += int(word)
    json.dump(dict(about='Speed humps: the arrowheads and the word painted before them; see tools/things/humps.py', paint=paint), open(site + '/humps.json', 'w'), separators=(',', ':')); print(dict(told), len(paint), 'squares', os.path.getsize(site + '/humps.json') // 1000, 'KB')
