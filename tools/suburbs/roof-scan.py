#!/usr/bin/env python3
"""Fetches the points of the federal laser scans that fall on the houses outside the city, for tools/suburbs/roof-shapes.mjs.

    pip install "laspy[lazrs]" numpy opencv-python-headless
    python3 tools/suburbs/roof-scan.py WORK site/data [square ...]        without squares: everything within 62 km of the map's middle, and the rest of northern New Jersey, nearest first

The scans are USGS 3DEP (public domain), read from their cloud copies at https://usgs-lidar-public.s3.us-west-2.amazonaws.com/ (octrees, so only the parts needed are fetched, and no deeper than 14 million points a square):
    New Jersey: "NJ_SdL5_2014" (March and April 2014, after hurricane Sandy, before the leaves); where that one ends, in Passaic and Morris County, "NJ_NW6Co_2017" (spring 2017)
    Nassau and Suffolk County: "NY_LongIsland_Z18_2014" (spring 2014)        Westchester and Putnam: "NY_FEMAR2_Central_B1_2018"        Rockland and Orange: "NY_SE4County_1_A22" (2022)        Connecticut: "CT_Statewide_2016"
Where two meet, a house takes the one that hit it more often. About 100 MB for a square of 2 km, 8 seconds each on four cores with the fits running beside it; all 2,200 squares: about 220 GB read, 32 GB kept, four to five hours. (A machine with less room: name some squares, run roof-shapes.mjs on them, delete their points.)
WORK/pts/I_J.npz keeps for each house of m/ and f/, in their order, its points: x and y from the square's corner and the height above the ground beside the house (the middle of the ground points in 10 m, filled in under houses).
Only the last echo of each pulse counts, so that a bare tree over a roof does not hide it. Run it again when tools/tight.py has changed the houses.
"""
import io, json, math, os, sys, time, glob, urllib.request
import numpy as np, laspy, cv2
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photo'))
from roofs import houses
WORK, SITE = sys.argv[1:3]
B = 'https://usgs-lidar-public.s3.us-west-2.amazonaws.com/'; SCANS = {'USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015': (2, 18), 'NJ_NW6Co_2017': (2,), 'USGS_LPC_NY_LongIsland_Z18_2014_LAS_2015': (2, 18), 'NY_FEMAR2_Central_B1_2018': (2,), 'NY_SE4County_1_A22': (2,), **{f'CT_Statewide_B{k}_2016': (2,) for k in range(1, 8)}, 'USGS_LPC_CT_Statewide_B8_2016': (2,)}   # and the classes that mean ground
def get(p, n=5):
    for k in range(n):
        try: return urllib.request.urlopen(B + p, timeout=60).read()
        except Exception as e:
            if '404' in str(e) or '403' in str(e): return None
            time.sleep(1 + k)
    raise RuntimeError(p)
R = 6378137; ABOUT = {n: json.loads(get(n + '/ept.json')) for n in SCANS}; CUBES = {n: a['bounds'] for n, a in ABOUT.items()}; H = {}
merc = lambda x, y: (math.radians(x / 84478 - 73.95) * R, math.log(math.tan(math.pi / 4 + math.radians(y / 111049 + 40.73) / 2)) * R)
def tree(name, key):
    f = f'{WORK}/hier/{name}/{key}.json'
    if not os.path.exists(f): d = get(f'{name}/ept-hierarchy/{key}.json'); os.makedirs(f'{WORK}/hier/{name}', exist_ok=True); open(f + str(os.getpid()), 'wb').write(d); os.replace(f + str(os.getpid()), f)
    return json.load(open(f))
def nodes(name, box):
    out = []; CUBE = CUBES[name]; SIDE = CUBE[3] - CUBE[0]; level = {}
    def walk(d, a, b, c, part):
        k = f'{d}-{a}-{b}-{c}'; n = part.get(k)
        if n is None: return
        s = SIDE / 2 ** d; x, y = CUBE[0] + a * s, CUBE[1] + b * s
        if x > box[2] or x + s < box[0] or y > box[3] or y + s < box[1]: return
        if n == -1:
            if (name, k) not in H: H[name, k] = tree(name, k)
            part = H[name, k]; n = part.get(k, 0)
        if n > 0: out.append(k); level[d] = level.get(d, 0) + n * (min(box[2], x + s) - max(box[0], x)) * (min(box[3], y + s) - max(box[1], y)) / s ** 2
        for q in range(8): walk(d + 1, a * 2 + (q & 1), b * 2 + (q >> 1 & 1), c * 2 + (q >> 2), part)
    if (name, 0) not in H: H[name, 0] = tree(name, '0-0-0-0')
    walk(0, 0, 0, 0, H[name, 0]); most, have = 99, 0
    for d in sorted(level):   # each depth adds points between the others: 14 million on a square, three and a half a square metre, are enough
        have += level[d]
        if have > 1.4e7: most = d; break
    return [k for k in out if int(k.split('-')[0]) <= most]
def points(name, cell):
    """The last echoes over a square: x and y from its corner, height above the ground, class."""
    i, j = map(int, cell.split('_')); a, b = merc(i * 2000 - 30, j * 2000 - 30), merc(i * 2000 + 2030, j * 2000 + 2030); ks = nodes(name, (*a, *b)); P = []
    with ThreadPoolExecutor(16) as pool:
        for d in pool.map(lambda k: get(f'{name}/ept-data/{k}.laz'), ks):
            if not d: continue
            l = laspy.read(io.BytesIO(d)); x, y = np.asarray(l.x), np.asarray(l.y); keep = (x > a[0]) & (x < b[0]) & (y > a[1]) & (y < b[1]) & (np.asarray(l.return_number) >= np.asarray(l.number_of_returns)); c = np.asarray(l.classification)[keep]
            P.append(np.c_[(np.degrees(x[keep] / R) + 73.95) * 84478 - i * 2000, (np.degrees(2 * np.arctan(np.exp(y[keep] / R)) - math.pi / 2) - 40.73) * 111049 - j * 2000, np.asarray(l.z)[keep], c].astype(np.float32))
    P = np.concatenate(P) if P else np.zeros((0, 4), np.float32); G = 206; g = P[np.isin(P[:, 3], SCANS[name])]
    if len(g) < 100: return P[:0]
    at = np.clip((g[:, 1] + 30) / 10, 0, G - 1).astype(int) * G + np.clip((g[:, 0] + 30) / 10, 0, G - 1).astype(int); n = np.bincount(at, minlength=G * G).astype(np.float32); s = np.bincount(at, g[:, 2], G * G).astype(np.float32)
    base = s.reshape(G, G); w = n.reshape(G, G); lo = None
    for sig in (.6, 1.5, 4, 12, 40): f, v = cv2.GaussianBlur(base, (0, 0), sig), cv2.GaussianBlur(w, (0, 0), sig); m = f / np.maximum(v, 1e-9); lo = np.where(v > .05, m, 0) if lo is None else np.where(done, lo, m); done = (v > .05) if sig == .6 else done | (v > .05)
    u, v = np.clip((P[:, 0] + 30) / 10 - .5, 0, G - 1.001), np.clip((P[:, 1] + 30) / 10 - .5, 0, G - 1.001); iu, iv = u.astype(int), v.astype(int); fu, fv = u - iu, v - iv; z = P[:, 2] - ((lo[iv, iu] * (1 - fu) + lo[iv, iu + 1] * fu) * (1 - fv) + (lo[iv + 1, iu] * (1 - fu) + lo[iv + 1, iu + 1] * fu) * fv)
    return np.c_[P[:, :2], z, P[:, 3]][(z > -3) & (z < 90) & ~np.isin(P[:, 3], (7,) if 18 in SCANS[name] else (7, 18))].astype(np.float32)   # without noise
def square(cell, texts, out):
    if os.path.exists(f'{out}/{cell}.npz'): return cell, 0
    res = {}; sets = []; ids = {}; many = {}
    for kind, text in texts.items():
        bx, sh = houses(text); c, s_ = np.cos(bx[:, 4]), np.sin(bx[:, 4]); rings = [*np.stack([np.c_[bx[:, 0] + p * bx[:, 2] * c - q * bx[:, 3] * s_, bx[:, 1] + p * bx[:, 2] * s_ + q * bx[:, 3] * c] for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1), *sh]
        ids[kind] = np.zeros((4120, 4120), np.int32); many[kind] = len(rings)
        for q, r in enumerate(rings): cv2.fillPoly(ids[kind], [np.round((r + 30) * 2 * 16).astype(np.int32)], q + 1, shift=4)
    a, b = (merc(*(int(v) * 2000 + d for v in cell.split('_'))) for d in (0, 2000)); here = [n for n, c in ((n, v['boundsConforming']) for n, v in ABOUT.items()) if a[0] < c[3] and b[0] > c[0] and a[1] < c[4] and b[1] > c[1]]
    for name in here or list(SCANS)[:1]:   # the second only where the first hardly hit the houses
        P = points(name, cell); of = {k: v[np.clip((P[:, 1] + 30) * 2, 0, 4119).astype(int), np.clip((P[:, 0] + 30) * 2, 0, 4119).astype(int)] for k, v in ids.items()}; sets.append((P, of, {k: np.bincount(v, minlength=many[k] + 1) for k, v in of.items()}))
        if all(np.mean(n[1:] < 12) < .06 for n in sets[-1][2].values() if len(n) > 1): break
    for kind in ids:
        n = np.array([s[2][kind] for s in sets]); n[0] = n[0] * 1.5; best = n.argmax(0); took = [np.flatnonzero((of[kind] > 0) & (best[of[kind]] == q)) for q, (_, of, _) in enumerate(sets)]
        P = np.concatenate([s[0][k] for s, k in zip(sets, took)]); of = np.concatenate([s[1][kind][k] for s, k in zip(sets, took)]); k = np.argsort(of, kind='stable')
        res[kind + 'start'] = np.searchsorted(of[k], np.arange(1, many[kind] + 2)).astype(np.uint32); res[kind + 'xyz'] = P[k, :3]; res[kind + 'class'] = P[k, 3].astype(np.uint8)
    np.savez(f'{out}/{cell}.t.npz', **res); os.replace(f'{out}/{cell}.t.npz', f'{out}/{cell}.npz'); return cell, sum(len(s[0]) for s in sets)
def texts(cell, S=SITE):
    i, j = map(int, cell.split('_')); o = {}
    for k, n in (('m', 6), ('f', 12)):
        f = f'{S}/{k}/{i // n}_{j // n}.json'; d = json.load(open(f)) if os.path.exists(f) else {}
        if cell in d: o[k] = d[cell]
    return o
def everywhere():
    out = [c for f in glob.glob(f'{SITE}/m/*.json') for c, v in json.load(open(f)).items() if v]   # squares inside the city are empty in m/
    near = lambda c: (int(c.split('_')[0]) * 2000 + 1000, int(c.split('_')[1]) * 2000 + 1000); return [c for c in out if -33000 < near(c)[0] < -2500 + max(0, (near(c)[1] - 11000) * .35) and -11000 < near(c)[1] < 41000 or 16000 < near(c)[0] < 46000 and -18000 < near(c)[1] < 22000 or math.hypot(*near(c)) < 62000]
if __name__ == '__main__':
    os.makedirs(f'{WORK}/pts', exist_ok=True); order = sys.argv[3:] or sorted(everywhere(), key=lambda c: math.hypot(int(c.split('_')[0]) + 5, (int(c.split('_')[1]) - 5) * .8)); t = time.time(); done = 0
    with ProcessPoolExecutor(int(os.environ.get('CORES', 4))) as pool:
        for f in as_completed([pool.submit(square, c, texts(c), f'{WORK}/pts') for c in order]):
            done += 1
            try: r = f.result(); print(done, 'of', len(order), round(time.time() - t), 's', r[0], r[1], 'points', flush=True)
            except Exception as e: print('failed', repr(e)[:200], flush=True)
