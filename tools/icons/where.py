"""Where the famous buildings of icons.json stand, so that ordinary shapes can be left out there."""
import base64
import json
import os

import numpy as np
import shapely

from fold import unfolded


def faces(site):
    """The faces of each one, corner by corner, in map metres."""
    d = json.load(open(f'{site}/icons.json')); v, at = unfolded(d).astype(float), 0
    for _, x, y, _, count in d['list']:
        l = []
        for _ in range(count): n = int(v[at + 1]); l.append(v[at + 2:at + 2 + 3 * n].reshape(-1, 3) / 20 + (x, y, 0)); at += 2 + 3 * n
        yield l


def outlines(site):
    """The ground each one covers seen from above, in map metres, in the order of the list."""
    out = []
    for l in faces(site): l = np.array([shapely.Polygon(p[:, :2]) for p in l]); out.append(shapely.buffer(shapely.union_all(shapely.make_valid(l[shapely.area(l) > .5])), .5, join_style='mitre'))
    return np.array(out)


def onto(site, x, y, z, nx, ny, reach=4., around=2):
    """Signs were placed on the simpler shapes. Moves those next to a famous building straight in or out, onto its wall at that height."""
    x, y = np.array(x, float), np.array(y, float); at = shapely.STRtree(shapely.points(x, y)); moved = 0
    for shape, l in zip(outlines(site), faces(site)):
        for k in at.query(shapely.buffer(shape, around), predicate='contains'):
            best = None
            for p in l:
                if p[:, 2].min() > z[k] or p[:, 2].max() < z[k] or np.ptp(p[:, 2]) < .5: continue
                q = np.roll(p, -1, 0); cut = (p[:, 2] - z[k]) * (q[:, 2] - z[k]) <= 0; cut &= np.abs(p[:, 2] - q[:, 2]) > 1e-6; p, q = p[cut], q[cut]
                if len(p) < 2: continue
                e = (p + (q - p) * ((z[k] - p[:, 2]) / (q[:, 2] - p[:, 2]))[:, None])[:, :2] - (x[k], y[k]); a, b = e @ (-ny[k], nx[k]), e @ (nx[k], ny[k]); i, j = a.argmin(), a.argmax()
                if a[i] <= 0 <= a[j] and a[j] - a[i] > .3: d = b[i] + (b[j] - b[i]) * -a[i] / (a[j] - a[i]); best = d if abs(d) < reach and (best is None or abs(d) < abs(best)) else best
            if best is not None and abs(best) > .3: x[k] += nx[k] * best; y[k] += ny[k] * best; moved += 1
    print(moved, 'signs moved onto the walls of famous buildings'); return x, y


def under(shapes, marks, share=.6):
    """Which of the shapes lie mostly within those outlines."""
    shapes = np.asarray(shapes); gone = np.zeros(len(shapes), bool); i, j = shapely.STRtree(marks).query(shapes, predicate='intersects'); covered = np.bincount(i, shapely.area(shapely.intersection(shapes[i], marks[j])), len(shapes)); return covered > share * np.maximum(shapely.area(shapes), 1)


def trimmed(m, marks):
    """A shape of landmarks.json, often a whole lot with a tower on it, without the faces that stand where a drawn building stands now: a low base around it stays. None if next to nothing is left."""
    v = np.reshape(m['v'], (-1, 3)) / 10 + (m['x'] / 10, m['y'] / 10, 0); t = np.reshape(m['i'], (-1, 3)); mid, top = shapely.points(v[t].mean(1)[:, :2]), v[t][:, :, 2].max(1)
    near = marks[shapely.intersects(marks, shapely.convex_hull(shapely.MultiPoint(v[:, :2])))]
    if not len(near): return m
    here = shapely.union_all(near); shapely.prepare(here); go = shapely.dwithin(here, mid, 1.) | (top > max(30, .4 * v[:, 2].max())) & shapely.dwithin(here, mid, 6.)
    if not go.any(): return m
    t = t[~go]; a, b, c = (v[t[:, k], :2] for k in range(3)); (px, py), (qx, qy) = (b - a).T, (c - a).T; flat = np.abs(px * qy - py * qx) / 2
    if flat.sum() < 60: return None
    used, new = np.unique(t, return_inverse=True); high = v[used][:, 2].max()
    return {**m, 'name': m['name'] if high > .8 * m['h'] else '', 'h': round(float(min(m['h'], high)), 1), 'v': np.reshape(m['v'], (-1, 3))[used].ravel().tolist(), 'i': new.ravel().tolist()}


WRONG = [(-131, 4137), (8879, 1552), (8872, 1544), (1622, 8856), (-1747, 2344), (-1865, 2503), (-4263, -1497), (-2906, -17437), (-585, 3528), (-534, 3531), (-4803, -2272)]   # towers of the lists that nobody sees: 524 East 74th Street was never built (an empty lot in the photo of 2024), nor anything at 305 East 44th and 211 East 45th Street (no building on the city's list, low roofs in the photo), the jail at 124 White Street is torn down, the New York State Pavilion's lookouts (tools/places/rides.py draws them), a second copy of The Arches; the Parachute Jump as a block (tools/places/rides.py draws it), and 1194 and 1196 York Avenue and 102 Fulton Street twice, 75 and 66 m high over the 17, 38 and 37 m that they have


def clear(site):
    """Takes what icons.json draws now out of landmarks.json, tall.json, tall_nj.json and tall_metro.json, and their colours out of looks.json."""
    marks, looks = outlines(site), json.load(open(f'{site}/looks.json'))
    if os.path.exists(f'{site}/raised.json'): marks = np.r_[marks, [shapely.Polygon(np.reshape(r, (-1, 2))) for r in json.load(open(f'{site}/raised.json')).get('gone', [])]]   # towers of bridges that tools/bridges/beyond.mjs draws

    def ring(q): p = np.reshape(q[2:], (-1, 2)).astype(float) / 10; p = np.cumsum(p, 0) if len(p) > 1 else p; return shapely.Polygon(p) if len(p) > 2 else shapely.Point(p[0]).buffer(1)
    for name in ('landmarks', 'tall', 'tall_nj', 'tall_metro'):
        l = json.load(open(f'{site}/{name}.json')); colours = base64.b64decode(looks['by'][name]); assert len(colours) == len(l)
        if name == 'landmarks': new = [trimmed(m, marks) for m in l]; print(sum(n is not None and n is not m for n, m in zip(new, l)), 'landmarks keep only their base')
        else: g = [shapely.make_valid(ring(m)) for m in l]; new = [None if u or any(shapely.dwithin(shapely.centroid(q), shapely.Point(p), 6) for p in WRONG) else m for m, q, u in zip(l, g, under(g, marks))]
        print(name, 'less', new.count(None), 'of', len(l)); json.dump([m for m in new if m is not None], open(f'{site}/{name}.json', 'w'), separators=(',', ':')); looks['by'][name] = base64.b64encode(bytes(c for c, m in zip(colours, new) if m is not None)).decode()
    json.dump(looks, open(f'{site}/looks.json', 'w'), separators=(',', ':'))
