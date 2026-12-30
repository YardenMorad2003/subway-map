"""green.py SITE_DATA [I_J ...]   needs $PHOTO_WORK with foot.pkl (tools/photo/footprints.py) and street/road.pkl, side.pkl (tools/streets)

Lawns and yards as green as they are in summer. The city's photo of 2016 was taken in early spring in the outer boroughs, when grass is brown and beds are bare. The federal summer photo (NAIP, September 2022, public domain, 0.6 m) has a fourth channel in the near infrared, which plants throw back and nothing else does: that says for each metre whether something grows there, also in the shade. Where it does and neither a house nor a road nor a sidewalk stands on the city's maps, our own sheets in p/0 get the green of a lawn, darker where trees stand close; earth-worker.js then lets the sharp photo of 2016 keep its light and take this colour (`leaf` in best()). The coarser sheets in p/1 get the same change, averaged.
Measured: where it is green, and how much. Made up: the tone. Each changed sheet notes its number in p/green.json, so running it again changes nothing."""
import json, os, sys, time, urllib.request
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np, pandas as pd, rasterio, shapely
from rasterio.warp import Resampling, reproject

W = os.environ.get('PHOTO_WORK', '/tmp/w'); KX, KY, LON, LAT, N, M = 84478, 111049, -73.95, 40.73, 2048, 32; R = 2000 / N; S = {}
API = 'https://planetarycomputer.microsoft.com/api/'
def token():
    f = W + '/naip/token.json'
    if not os.path.exists(f) or time.time() - os.path.getmtime(f) > 1200:
        with open(f + str(os.getpid()), 'wb') as o: o.write(urllib.request.urlopen(API + 'sas/v1/token/naip', timeout=60).read())
        os.replace(f + str(os.getpid()), f)
    return json.load(open(f))['token']

def summer(i, j, year):
    """How much grows in a square of 2 km, 0 to 255 for NDVI 0 to 1, with M pixels around it."""
    f = f'{W}/naip/{year}_{i}_{j}.png'
    if os.path.exists(f): return cv2.imread(f, 0)
    n = N + 2 * M; x0, y1 = i * 2000 - M * R, (j + 1) * 2000 + M * R; T = rasterio.Affine(R / KX, 0, x0 / KX + LON, 0, -R / KY, y1 / KY + LAT); out = np.zeros((4, n, n), 'uint8')
    box = (x0 / KX + LON, (y1 - n * R) / KY + LAT, (x0 + n * R) / KX + LON, y1 / KY + LAT); u = API + 'stac/v1/search?collections=naip&limit=60&bbox=%f,%f,%f,%f&datetime=%s-01-01/%s-12-31' % (*box, year, year)
    for q in json.load(urllib.request.urlopen(u, timeout=60))['features']:
        a = np.zeros_like(out)
        with rasterio.open('/vsicurl/' + q['assets']['image']['href'] + '?' + token()) as s: reproject(rasterio.band(s, [1, 2, 3, 4]), a, dst_transform=T, dst_crs='EPSG:4326', resampling=Resampling.average, num_threads=2)
        k = (out == 0).all(0) & (a > 0).any(0); out[:, k] = a[:, k]
        if (out > 0).any(0).all(): break
    r, _, _, near = out.astype(np.float32); v = np.clip((near - r) / (near + r + 1), 0, 1); cv2.imwrite(f, (v * 255).astype(np.uint8)); return (v * 255).astype(np.uint8)

def init():
    cv2.setNumThreads(1); os.environ.update(GDAL_HTTP_PROXY=os.environ.get('HTTPS_PROXY', ''), GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2')
    if os.path.exists(os.path.expanduser('~/.ccr/ca-bundle.crt')): os.environ['CURL_CA_BUNDLE'] = os.path.expanduser('~/.ccr/ca-bundle.crt')
    for k in ('foot', 'road', 'side'):
        g = pd.read_pickle(W + '/foot.pkl').g.values if k == 'foot' else pd.read_pickle(f'{W}/street/{k}.pkl')[0]; S[k] = shapely.from_wkb(list(g)); S[k + 't'] = shapely.STRtree(S[k])

def fill(k, x0, y1, n):
    a = np.zeros((n, n), np.uint8); box = shapely.box(x0, y1 - n * R, x0 + n * R, y1)
    for g in S[k][S[k + 't'].query(box)]:
        for p in getattr(g, 'geoms', [g]):
            if p.is_empty or p.geom_type != 'Polygon': continue
            cv2.fillPoly(a, [((np.array(q.coords)[:, :2] - (x0, y1)) * (8 / R, -8 / R)).round().astype(np.int32) for q in (p.exterior, *p.interiors)], 1, shift=3)
    return a

def ramp(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def one(job):
    data, i, j = job; f = f'{data}/p/0/{i}_{j}.webp'; ours = cv2.imread(f)[..., ::-1].astype(np.float32); n = N + 2 * M; x0, y1 = i * 2000 - M * R, (j + 1) * 2000 + M * R
    try: v = summer(i, j, 2022).astype(np.float32) / 255
    except Exception as e: return i, j, None, str(e)[:80]
    hard = np.maximum(fill('foot', x0, y1, n), np.maximum(fill('road', x0, y1, n), fill('side', x0, y1, n))); free = 1 - cv2.GaussianBlur(hard.astype(np.float32), (0, 0), .6)
    grows = ramp(.12, .30, cv2.GaussianBlur(v, (0, 0), .8)) * free; wood = ramp(.35, .60, cv2.GaussianBlur(v, (0, 0), 3))   # thick leaves all around: the ground lies in the shade of trees
    c = np.s_[M:M + N, M:M + N]; grows, wood = grows[c][..., None], wood[c][..., None]; L = (ours @ np.array([.3, .59, .11], np.float32))[..., None]
    to = np.clip(L, 62, 118); to = to + (np.minimum(to, 84) - to) * .6 * wood; lawn = to * np.array([.90, 1.13, .56], np.float32) * (1 - wood) + to * np.array([.88, 1.12, .62], np.float32) * wood
    green = ramp(1.10, 1.22, ours[..., 1] / np.maximum(np.maximum(ours[..., 0], ours[..., 2]), 1))[..., None]; k = grows * (1 - .5 * green) * .9   # what is green already keeps half of its own tone
    new = ours + (lawn - ours) * k; cv2.imwrite(f, np.clip(new, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 60])
    d = cv2.resize(new - ours, (512, 512), interpolation=cv2.INTER_AREA); return i, j, d.astype(np.float16), float(grows.mean())

if __name__ == '__main__':
    data = sys.argv[1]; os.makedirs(W + '/naip', exist_ok=True); note = data + '/p/green.json'; done = set(json.load(open(note)) if os.path.exists(note) else [])
    all_ = [tuple(map(int, s[:-5].split('_'))) for s in sorted(os.listdir(data + '/p/0'))]; want = {tuple(map(int, s.split('_'))) for s in sys.argv[2:]}; jobs = [(data, i, j) for i, j in all_ if f'{i}_{j}' not in done and (not want or (i, j) in want)]; coarse = {}; area = 0
    with ProcessPoolExecutor(int(os.environ.get('CORES', 4)), initializer=init) as pool:
        for i, j, d, share in pool.map(one, jobs):
            if d is None: print(i, j, share, flush=True); continue
            coarse.setdefault((i // 4, j // 4), []).append((i % 4, j % 4, d)); done.add(f'{i}_{j}'); area += share * 4
    for (I, J), l in coarse.items():
        f = f'{data}/p/1/{I}_{J}.webp'; a = cv2.imread(f)
        if a is None: continue
        a = a[..., ::-1].astype(np.float32)
        for u, v, d in l: a[(3 - v) * 512:(4 - v) * 512, u * 512:(u + 1) * 512] += d
        cv2.imwrite(f, np.clip(a, 0, 255).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 66])
    json.dump(sorted(done), open(note, 'w'), separators=(',', ':')); print(len(jobs), 'sheets,', round(area, 1), 'km2 with something growing outside of houses and streets')
