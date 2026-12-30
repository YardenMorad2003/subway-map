#!/usr/bin/env python3
"""Second step for the measured small houses of the city: fetches the points of the laser scan of 2017 that fall on them and up to 3.2 m around them, for tools/shapes/small-shapes.mjs.

    pip install "laspy[lazrs]" numpy numba pyproj urllib3 opencv-python-headless
    python3 tools/shapes/small-scan.py WORK [square ...]        after small-rings.mjs. Without squares: all that have small houses. CORES=3 side by side; run again to go on after a stop

The scan: NOAA's cloud copy of "2017 NYC Topobathy Lidar" (public domain), the one tools/shapes/scan.py uses, here with all its points (about 13 last echoes a square metre). Only the last echo of each pulse counts, so that a bare tree over a roof does not hide it.
WORK/pts/I_J.bin: number of buildings (32 bits), where each one's points begin (32 bits, one more than there are buildings), then lists of x, y (16 bits, from 50 m outside the square's corner, 2100 m to 65535), z (16 bits, centimetres + 1000, as measured, not above the ground) and class (8 bits; 2 is ground).
"""
import io, json, os, sys, time
import cv2, laspy, numba, numpy as np
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
WORK = sys.argv[1]; ONLY = sys.argv[2:]; sys.argv = ['scan.py', '0', '1']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan   # get(), pieces() and the way from UTM to the map
SHIFT = (-.122, .918); PAD, FINE, REACH = 12, 4, 3.2   # as in roofs.py; metres around the square, pixels to a metre, how far around a house

@numba.njit(cache=True)
def pick(X, Y, Z, kind, back, backs, s, o, A, c, ids, size, ox, oy, px, py, pz, pk, pi):
    n = 0
    for i in range(len(X)):
        if back[i] != backs[i] or kind[i] == 7 or kind[i] == 18: continue
        a, b = X[i] * s[0] + o[0] - c[0], Y[i] * s[1] + o[1] - c[1]; x = A[0, 0] * a + A[1, 0] * b + A[2, 0] + A[3, 0] * a * b + A[4, 0] * a * a + A[5, 0] * b * b; y = A[0, 1] * a + A[1, 1] * b + A[2, 1] + A[3, 1] * a * b + A[4, 1] * a * a + A[5, 1] * b * b
        u, v = int((x - ox) * FINE), int((y - oy) * FINE)
        if u < 0 or v < 0 or u >= size or v >= size: continue
        k = ids[v, u]
        if k <= 0: continue
        px[n], py[n], pz[n], pk[n], pi[n] = int((x - ox + 50 - PAD) / 2100 * 65535), int((y - oy + 50 - PAD) / 2100 * 65535), min(65535, max(1, int((Z[i] * s[2] + o[2]) * 100 + 1000))), kind[i], k; n += 1
    return n

def square(cell):
    f = f'{WORK}/pts/{cell}.bin'
    if os.path.exists(f): return cell, 0, 0
    t = time.time(); i, j = map(int, cell.split('_')); L = json.load(open(f'{WORK}/rings/{cell}.json')); size = (2000 + 2 * PAD) * FINE; ox, oy = i * 2000 - PAD, j * 2000 - PAD; ids = np.zeros((size, size), np.int32)
    for b, small, *rings in L:
        for r in rings: cv2.fillPoly(ids, [np.round((np.array(r, float).reshape(-1, 2) / 10 + PAD) * FINE * 16 - 8).astype(np.int32)], b + 1 if small else -1, shift=4)
    far, label = cv2.distanceTransformWithLabels((ids == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); own = np.zeros(label.max() + 1, np.int32); on = ids != 0; own[label[on]] = ids[on]; ids = np.where(far < REACH * FINE, own[label], 0).astype(np.int32); del far, label, on
    m = np.array([(x, y) for x in np.linspace(-20, 2020, 6) for y in np.linspace(-20, 2020, 6)]) + (i * 2000, j * 2000); u = np.array(scan.TO_UTM.transform((m[:, 0] - SHIFT[0]) / 84478 - 73.95, (m[:, 1] - SHIFT[1]) / 111049 + 40.73)).T; c = u.mean(0); a, b = (u - c).T; A = np.linalg.lstsq(np.c_[a, b, np.ones(36), a * b, a * a, b * b], m, rcond=None)[0]
    out = []
    with ThreadPoolExecutor(16) as threads:
        names = scan.pieces(*(u.min(0) - 1), *(u.max(0) + 1), 10)
        for q in range(0, len(names), 48):   # not all at once in memory
            for raw in threads.map(lambda k: scan.get(f'ept-data/{k}.laz'), names[q:q + 48]):
                p = laspy.read(io.BytesIO(raw)); h = p.header; w = p.points; n = len(w); small = lambda v: np.asarray(v).astype(np.uint8); P = [np.empty(n, k) for k in (np.uint16, np.uint16, np.uint16, np.uint8, np.int32)]
                n = pick(*(np.ascontiguousarray(v) for v in (w.X, w.Y, w.Z)), small(p.classification), small(p.return_number), small(p.number_of_returns), np.array(h.scales), np.array(h.offsets), A, c, ids, size, float(ox), float(oy), *P); out.append([v[:n].copy() for v in P])
    x, y, z, k, o = (np.concatenate([v[q] for v in out]) if out else np.zeros(0, np.uint16) for q in range(5)); s = np.argsort(o, kind='stable'); start = np.searchsorted(o[s], np.arange(1, len(L) + 2)).astype(np.uint32)
    with open(f + '.part', 'wb') as g:
        for v in (np.array([len(L)], np.uint32), start, x[s], y[s], z[s], k[s].astype(np.uint8)): g.write(v.tobytes())
    os.replace(f + '.part', f); return cell, len(o), round(time.time() - t, 1)

if __name__ == '__main__':
    os.makedirs(f'{WORK}/pts', exist_ok=True); order = ONLY or [f[:-5] for f in sorted(os.listdir(f'{WORK}/rings'))]; t = time.time()
    with ProcessPoolExecutor(int(os.environ.get('CORES', 3))) as pool:
        for n, f in enumerate(as_completed([pool.submit(square, c) for c in order])):
            try: print(n + 1, 'of', len(order), *f.result(), 's;', round(time.time() - t), 's', flush=True)
            except Exception as e: print('failed', repr(e)[:300], flush=True)
