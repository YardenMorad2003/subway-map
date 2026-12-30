"""New Jersey's photo is not a true one from straight above: tall houses lean in it, away from the point below the plane, so the roof of a tower lies up to 40 m beside its outline and the map showed the street or a neighbour on it. This measures the lean.
lean.py WORK site/data [LOOK]      after icons.json is built; WORK keeps the photo's tiles (about 45 MB). LOOK: writes sheets there to compare, left before, right after. Needs numpy, opencv, pillow and shapely; 4 minutes the first time.
The plane flew 4,500 m high (found by trying: with 1/4500 neighbouring houses agree best). So a roof z high at P lies in the photo at P + z (P - N) / 4500, where N is the point below the plane. For every drawn building of 30 m or more all leans up to .5 are tried:
where do the edges of its roofs lie on edges in the photo? One house alone is often wrong, so the answers of the neighbours within some hundred metres are added, each turned to this place with the rule above. Where they don't agree, nothing is moved.
Written to site/data/p/lean.json: for squares of 500 m the roofs, low ones first, as in new.json, but with [shift east, shift north] in metres instead of a year. earth-worker.js draws the photo's roof on the right place with it. Measured; made up is only the plain roof (96) of houses newer than the photo."""
import collections, io, json, math, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import cv2, numpy as np, shapely
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons')); from fold import unfolded
WORK, SITE = sys.argv[1:3]; KX, KY, Z, N, G, HIGH, C, FIT, FLY, AT = 84478, 111049, 19, 2 ** 19 * 256, .4, 30, 500, 2., 4500, np.arange(-.5, .5001, .01); cv2.setNumThreads(1)
PHOTO = 'https://maps.nj.gov/arcgis/rest/services/Basemap/Orthos_Natural_2020_NJ_WM/MapServer/tile/%d/%d/%d'
# Not there yet in the spring of 2020: the photo shows a car park, earth or cranes. Seen by eye in the state's photo; they get a plain roof, as in sites.py.
LATER = ('Singh Tower', 'Bisby at Newport', 'Iconiq 777', 'RVR at Xchange', '55 Hudson Street', 'The Hendrix', '88 Regent Street', 'Stevens residence tower', 'Journal Squared 3', 'Journal Square tower', 'Journal Square Lofts', 'Vantage, second tower')
jersey = lambda x, y: x < -6300 and y > -8000 or x < -19500      # roughly; Staten Island and the city have photos of their own
def pixel(x, y): return (x / KX - 73.95 + 180) / 360 * N, (1 - math.asinh(math.tan(math.radians(y / KY + 40.73))) / math.pi) / 2 * N
def tile(i, j):
    f = f'{WORK}/{i}_{j}'
    if not os.path.exists(f):
        try: b = urllib.request.urlopen(PHOTO % (Z, j, i), timeout=20).read()
        except Exception: b = b''
        open(f, 'wb').write(b)
    try: return np.asarray(Image.open(f).convert('RGB'))
    except Exception: return None
def buildings():
    """Every drawn building of New Jersey: name, place, height and its roofs [height, outline], the highest first."""
    d = json.load(open(SITE + '/icons.json')); v = unfolded(d); at = 0; out = []
    for name, x, y, h, n in (r[:5] for r in d['list']):
        lev = collections.defaultdict(list); mine = jersey(x, y) and h >= HIGH
        for _ in range(n):
            style, c = int(v[at]), int(v[at + 1]); p = v[at + 2:at + 2 + 3 * c]; at += 2 + 3 * c
            if style or not mine or c < 3: continue
            q = np.array(p, float).reshape(-1, 3) / 20; g = shapely.Polygon(q[:, :2] + (x, y))
            if np.ptp(q[:, 2]) < 2 and g.is_valid and g.area > .5: lev[round(q[:, 2].mean())].append(g)
        L = [(z, shapely.union_all(shapely.buffer(g, .05)).simplify(.3)) for z, g in lev.items()]; L = sorted([(z, g) for z, g in L if g.area > 40 and z > 8], key=lambda l: -l[0])
        if L: out.append((name, x, y, h, L))
    return out
def patch(x0, y0, x1, y1):
    """The photo between these places, north up, G metres to a pixel."""
    u0, w0 = pixel(x0, y1); u1, w1 = pixel(x1, y0); u0, w0 = int(u0), int(w0); W, H = int(u1) - u0 + 1, int(w1) - w0 + 1; im = np.zeros((H, W, 3), np.uint8)
    for i in range(u0 // 256, (u0 + W) // 256 + 1):
        for j in range(w0 // 256, (w0 + H) // 256 + 1):
            t = tile(i, j)
            if t is None: return None
            a, b = i * 256 - u0, j * 256 - w0; p, q, r, s = max(a, 0), min(a + 256, W), max(b, 0), min(b + 256, H)
            if q > p and s > r: im[r:s, p:q] = t[r - b:s - b, p - a:q - a]
    return cv2.resize(im, (round((x1 - x0) / G), round((y1 - y0) / G)), interpolation=cv2.INTER_AREA)
def outline(g):
    """Points along the edges, one a metre, and which way each edge faces."""
    P, M = [], []
    for p in getattr(g, 'geoms', [g]):
        c = np.array(p.exterior.coords)
        for a, b in zip(c, c[1:]):
            l = np.hypot(*(b - a))
            if l > 3: t = np.arange(1, l - 1, 1.); P.append(a + (b - a) / l * t[:, None]); M.append(np.repeat([[-(b - a)[1] / l, (b - a)[0] / l]], len(t), 0))
    return (np.concatenate(P), np.concatenate(M)) if P else (np.zeros((0, 2)),) * 2
def tried(b):
    """How well the photo's edges fit this house's roofs for each lean, east by north; None without a photo."""
    *_, L = b; top = L[0][0]; far = .5 * top + 4; e = np.array([g.bounds for _, g in L]); x0, y0, x1, y1 = e[:, 0].min() - far, e[:, 1].min() - far, e[:, 2].max() + far, e[:, 3].max() + far; im = patch(x0, y0, x1, y1)
    if im is None: return None
    f = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_RGB2LAB).astype(np.float32), (0, 0), 1.6)
    gx, gy = (np.clip(s * np.stack([cv2.Sobel(f[..., k], cv2.CV_32F, *d) for k in range(3)], -1) / 8, -12, 12) for s, d in ((1, (1, 0)), (-1, (0, 1)))); S = np.zeros((len(AT),) * 2, np.float32); T = 0
    for z, g in L[:3]:
        P, M = outline(g)
        if len(P) < 12: continue
        k = max(1, len(P) // 260); P, M = P[::k], M[::k]; w = math.sqrt(g.area); T += w; Y = np.clip(((y1 - (P[:, 1][None] + AT[:, None] * z)) / G).astype(int), 0, im.shape[0] - 1)
        for i, v in enumerate(AT): X = np.clip(((P[:, 0] + v * z - x0) / G).astype(int), 0, im.shape[1] - 1); S[i] += w * np.minimum(np.sqrt(((gx[Y, X] * M[None, :, 0, None] + gy[Y, X] * M[None, :, 1, None]) ** 2).sum(-1)), 8).mean(1)
    return np.clip((S / T - np.median(S / T)) / (S.std() / T + 1e-6), -1, 5) if T else None
def agreed(near):
    """For each house the lean on which it and its neighbours agree: east, north, how clearly."""
    out = np.zeros((len(P), 3)); n = len(AT)
    for i in range(len(P)):
        D = P[i] - P; d = (D ** 2).sum(1); T = np.zeros((n, n), np.float32); s = 0
        for j in np.where(d < (2.4 * near) ** 2)[0]:
            w = math.exp(-d[j] / 2 / near ** 2) * min(H[j], 120) / 120; a, b = (int(round(q / FLY / .01)) for q in D[j]); s += w; T[max(0, a):n + a, max(0, b):n + b] += w * M[j, max(0, -a):n - a, max(0, -b):n - b]
        T /= s; k = T.argmax(); out[i] = AT[k // n], AT[k % n], T.max()
    return out
if __name__ == '__main__':
    os.makedirs(WORK, exist_ok=True); B = buildings(); want = set()
    for *_, L in B:
        e = np.array([g.bounds for _, g in L]); far = .5 * L[0][0] + 4; u0, w0 = pixel(e[:, 0].min() - far, e[:, 3].max() + far); u1, w1 = pixel(e[:, 2].max() + far, e[:, 1].min() - far); want |= {(i, j) for i in range(int(u0) // 256, int(u1) // 256 + 1) for j in range(int(w0) // 256, int(w1) // 256 + 1)}
    with ThreadPoolExecutor(24) as t: list(t.map(lambda a: os.path.exists(f'{WORK}/{a[0]}_{a[1]}') or tile(*a), want))
    with Pool(4) as p: S = p.map(tried, B, 4)
    B, M = [b for b, s in zip(B, S) if s is not None], np.array([s for s in S if s is not None]); P, H = np.array([b[1:3] for b in B], float), np.array([b[3] for b in B])
    with Pool(3) as p: near, wide, far = p.map(agreed, (150, 300, 500))
    # The points below the plane, from the houses that agree with their neighbours; then every house takes the one that fits it best.
    def at(i, v): a, b = (int(round((q + .5) * 100)) for q in v); return M[i][max(0, a - 2):a + 3, max(0, b - 2):b + 3].max() if max(abs(v[0]), abs(v[1])) < .49 else -1
    sure = [i for i in range(len(B)) if abs(near[i, :2] - wide[i, :2]).max() < .035 and near[i, 2] > 1.9 and at(i, near[i, :2]) > 2]; Q = np.array([P[i] - FLY * near[i, :2] for i in sure]); points = []
    while len(Q):
        n = ((Q[:, None] - Q[None]) ** 2).sum(-1) < 130 ** 2; k = n.sum(1).argmax()
        if n[k].sum() < 3: break
        points.append((np.median(Q[n[k]], 0), int(n[k].sum()))); Q = Q[~n[k]]
    print(len(points), 'points below the plane'); out = collections.defaultdict(list); moved = []
    for i, (name, x, y, h, L) in enumerate(B):
        c = [(at(i, v) + .6 * sum(math.exp(-((P[j] - P[i]) ** 2).sum() / 2 / 250 ** 2) * at(j, (P[j] - q) / FLY) for j in np.where(((P - P[i]) ** 2).sum(1) < 600 ** 2)[0] if j != i) / 3, at(i, v), v) for q, _ in points for v in [(P[i] - q) / FLY] if abs(v).max() < .49]
        if not c: continue
        _, fit, v = max(c, key=lambda c: c[0]); moved.append((i, v, fit))
        new = name.startswith(LATER)
        if fit < FIT and not new: continue
        for z, g in L[::-1]:
            if z * math.hypot(*v) < 1.5 and not new: continue
            for q in getattr(g, 'geoms', [g]):
                if q.area < 25: continue
                a, b, c, d = q.bounds; p = np.array(q.exterior.coords)[:-1]
                for I in range(int(a // C), int(c // C) + 1):
                    for J in range(int(b // C), int(d // C) + 1): out[f'{I}_{-J - 1}'].append([96 if new else [round(float(k), 1) for k in z * v]] + [round(float(k), 1) for k in ((p - (I * C, (J + 1) * C)) * (1, -1)).ravel()])
    json.dump(out, open(SITE + '/p/lean.json', 'w'), separators=(',', ':')); print(len(B), 'buildings', len(moved), 'moved', sum(map(len, out.values())), 'roofs', os.path.getsize(SITE + '/p/lean.json'))
    if len(sys.argv) > 3:
        os.makedirs(sys.argv[3], exist_ok=True); cells = []
        for i, v, fit in sorted(moved, key=lambda m: m[2]):
            name, x, y, h, L = B[i]; z, g = max(L, key=lambda l: l[1].area * (l[0] > .6 * L[0][0])); a, b, c, d = g.bounds; r = max(c - a, d - b) / 2 + 6; x, y = (a + c) / 2, (b + d) / 2; two = []
            for e, n in ((0, 0), v * z):
                im = patch(x + e - r, y + n - r, x + e + r, y + n + r); s = im.shape[0]; im = cv2.resize(im, (150, 150)).copy()
                for q in getattr(g, 'geoms', [g]): cv2.polylines(im, [np.round((np.array(q.exterior.coords) - (x - r, y - r)) * (1, -1) / (2 * r) * 150 + (0, 150)).astype(np.int32)], True, (255, 40, 40), 1)
                two.append(im)
            two = np.concatenate(two, 1); cv2.putText(two, f'{name[:24]} {h:.0f} {v[0]:.2f} {v[1]:.2f} {fit:.1f}', (3, 146), cv2.FONT_HERSHEY_SIMPLEX, .36, (255, 255, 0), 1); cells.append(two)
        for k in range(0, len(cells), 40): r = cells[k:k + 40]; r += [r[0] * 0] * (-len(r) % 5); Image.fromarray(np.concatenate([np.concatenate(r[q:q + 5], 1) for q in range(0, len(r), 5)])).save(f'{sys.argv[3]}/lean{k // 40}.jpg', quality=88)
