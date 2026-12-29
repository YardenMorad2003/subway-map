"""Fits what stands on roofs (site/data/u/) to the roofs as they are drawn now.      usage: python3 tools/roofs/settle.py site/data      a minute or two; run it again after anything that writes d/, icons.json or tops.json. A second run changes nothing

First it takes boxes away that float beside their roof, and those that tools/shapes/on_roofs.py found in the laser scan and that are not machines: shrubs, parasols and pergolas (gone.json says where they stand; the photos show what they are).
Large boxes that are pieces of a wall go (strips).
Plants and lawns on green copper, which patina.py found to be none, go too.
The shrubs on copper roofs and tennis courts go, too (copper.json, see copper.py).
Then it gives every plant, deck and panel the height of the roof under it, and leaves out those that no longer stand on one.
"""
import glob
import json
import os
import sys

import numpy as np

from common import CELL, Roofs, columns, one, packed, two, unzip

HERE = os.path.dirname(os.path.abspath(__file__)); BARE = [(-2130, -5262, 48)]   # Barclays Center: the laser saw the curve of its green roof as boxes


def fewer(raw, gone):
    """d/: a square without those boxes, and what stood on them."""
    from on_roofs import unpack
    D = unpack(raw); T = D['T']; n = len(T[0]); of = np.repeat(np.arange(D['B']), D['many']); x, y = D['start'][of, 0] + T[1], D['start'][of, 1] + T[2]; drop = near(x / 10, y / 10, gone, T[0] < 255)
    for k in range(1, n):
        if T[0][k] == 255 and of[k] == of[k - 1]: drop[k] = drop[k - 1]   # it stands on the one before it
    if not drop.any(): return raw, 0
    keep = ~drop; at, wide, body = D['before'], [1, 2, 2, 1, 1, 1, 1], b''; b = np.frombuffer(raw, np.uint8)
    for w in wide:
        for _ in range(w): body += b[at:at + n][keep].tobytes(); at += n
    head = D['head'].astype('<u4').copy(); head[5] = keep.sum(); at = 28 + 3 * D['B']; many = np.bincount(of[keep], minlength=D['B']).astype(np.uint8).tobytes()
    return head.tobytes() + raw[28:at] + many + raw[at + D['B']:D['before']] + body + raw[D['after']:], int(drop.sum())


def loose(raw):
    """d/: where boxes float, because the roof they stood on was cut away since, as around the ferry terminal of St. George."""
    import shapely
    from on_roofs import unpack
    D = unpack(raw); T = D['T']; of = np.repeat(np.arange(D['B']), D['many']); x, y = D['start'][of, 0] + T[1], D['start'][of, 1] + T[2]; at = np.r_[D['first'], len(D['p'])]; first = np.r_[0, np.cumsum(np.bincount(D['of'], minlength=D['B']))]
    P = np.array([shapely.Polygon(D['p'][at[r]:at[r + 1]]) if at[r + 1] - at[r] > 2 else shapely.Polygon() for r in range(len(at) - 1)], object); on = np.minimum(first[of] + np.where(T[0] < 255, T[0], 0), len(P) - 1); out = []
    for q in np.where((T[0] < 255) & ~(shapely.distance(P[on], shapely.points(x, y)) < 10))[0]:
        mine = np.arange(first[of[q]], first[of[q] + 1]); under = mine[shapely.distance(P[mine], shapely.Point(x[q], y[q])) < 3]
        if not len(under) or D['top'][on[q]] > D['top'][under].max() + 1.5: out.append((x[q] / 10, y[q] / 10))
    return np.array(out).reshape(-1, 2)


def near(x, y, gone, may):
    out = np.zeros(len(x), bool)
    if len(gone):
        from scipy.spatial import cKDTree
        d, _ = cKDTree(gone).query(np.stack([x, y], 1), distance_upper_bound=.3); out = np.isfinite(d) & may
    return out


def boxes(raw, top):
    """The machines of a square, d/ and tops.json: x, y, half width, half depth, angle, height; metres."""
    from on_roofs import unpack
    out = [np.zeros((0, 6))]
    if raw: D = unpack(raw); t = [v.astype(float) for v in D['T']]; of = np.repeat(np.arange(D['B']), D['many']); out.append(np.stack([(D['start'][of, 0] + t[1]) / 10, (D['start'][of, 1] + t[2]) / 10, t[3] / 5, np.where(t[4] > 0, t[4], t[3]) / 5, t[5] / 256 * np.pi, t[6] / 10], 1)[t[0] < 255])
    n = int(np.frombuffer(top[:4], '<u4')[0]) if top else 0
    if n: u = np.frombuffer(top, np.uint8, offset=4).reshape(-1, n).astype(float); out.append(np.stack([(u[2] + u[3] * 256) / 10, (u[4] + u[5] * 256) / 10, u[6] / 5, np.where(u[7] > 0, u[7], u[6]) / 5, u[8] / 256 * np.pi, u[9] / 10], 1))
    return np.concatenate(out)


def within(x, y, B):
    """For every place the machine that it stands in, or -1."""
    from scipy.spatial import cKDTree
    out = np.full(len(x), -1)
    if not len(B) or not len(x): return out
    n = min(8, len(B)); q = cKDTree(B[:, :2]).query(np.stack([x, y], 1), k=n)[1].reshape(len(x), n)
    for a in range(n): b = B[q[:, a]]; dx, dy, c, s = x - b[:, 0], y - b[:, 1], np.cos(b[:, 4]), np.sin(b[:, 4]); out = np.where((out < 0) & (np.abs(dx * c + dy * s) < b[:, 2]) & (np.abs(dy * c - dx * s) < b[:, 3]), q[:, a], out)
    return out


def strips(raw, own, fit):
    """Large boxes on roofs that are none: 9 m high and more, with a wall of the same height or higher all along one of their sides. The scan saw the wall itself there, a step beside the drawn one, and a blank panel hid the windows, as on both sides of the Empire State Building. Their places, metres."""
    n = int(np.frombuffer(raw[:4], '<u4')[0]) if raw else 0
    if not n: return np.zeros((0, 2))
    u = np.frombuffer(raw, np.uint8, offset=4).reshape(-1, n).astype(float); x, y, a, b, w, h = (u[2] + u[3] * 256) / 10, (u[4] + u[5] * 256) / 10, u[6] / 5, np.where(u[7] > 0, u[7], u[6]) / 5, u[8] / 256 * np.pi, u[9] / 10; foot = (u[0] + u[1] * 256) / 10; out = []
    for k in np.nonzero((h >= 9) & (np.maximum(a, b) >= 1.5) & (u[7] > 0))[0]:
        c, s = np.cos(w[k]), np.sin(w[k]); t = np.linspace(-.85, .85, 9); top = foot[k] + h[k]
        for half, long, (p, q), (d, e) in ((b[k], a[k], (c, s), (-s, c)), (a[k], b[k], (-s, c), (c, s))):   # both pairs of sides: along (p, q), outwards (d, e)
            if long < 1.5: continue
            for sign in (-1, 1):
                X, Y = x[k] + p * t * long + d * sign * (half + 1.6), y[k] + q * t * long + e * sign * (half + 1.6); r = own[np.clip((Y / .5).astype(int), 0, CELL * 2 - 1), np.clip((X / .5).astype(int), 0, CELL * 2 - 1)]
                if ((fit[r, 0] + fit[r, 1] * X + fit[r, 2] * Y) > top - 2.5).mean() > .8: out.append((x[k], y[k]))
    return np.array(sorted(set(out))).reshape(-1, 2)


def fewer_tops(raw, gone):
    n = int(np.frombuffer(raw[:4], '<u4')[0]); u = np.frombuffer(raw, np.uint8, offset=4).reshape(-1, n) if n else None
    if not n: return raw, 0
    w = lambda k: u[k].astype(int) | u[k + 1].astype(int) << 8; keep = ~near(w(2) / 10, w(4) / 10, gone, np.ones(n, bool)); return (raw, 0) if keep.all() else (np.uint32(keep.sum()).tobytes() + u[:, keep].tobytes(), int((~keep).sum()))


if __name__ == '__main__':
    site = sys.argv[1]; gone, copper, patina = ({k: np.frombuffer(unzip(v), '<u2').reshape(-1, 2) / 10 for k, v in json.load(open(HERE + n)).items()} for n in ('/gone.json', '/copper.json', '/patina.json')); lost = 0; copper = {k: np.concatenate([w[k] for w in (copper, patina) if k in w]) for k in {*copper, *patina}}
    tops = json.load(open(f'{site}/tops.json')); live = {}
    for f in sorted(glob.glob(f'{site}/u/*_*.json')):   # a small box with a plant, a parasol or a pergola of its size in it is that plant: buildings drawn since have boxes in slightly other places than gone.json says
        name = f'{site}/d/{os.path.basename(f)}'; d = json.load(open(name)) if os.path.exists(name) else {}
        for k, v in json.load(open(f)).items():
            c = columns(unzip(v)); live_ = c['kind'] < 4; x, y, r, h = c['x'][live_] / 10, c['y'][live_] / 10, np.maximum(c['a'], c['b'])[live_] / 10, c['h'][live_] / 20; B = boxes(unzip(d[k]) if k in d else b'', unzip(tops[k]) if k in tops else b''); q = within(x, y, B); b = B[q] if len(B) else np.zeros((len(x), 6)); ok = (q >= 0) & (b[:, 2:4].max(1) < np.minimum(2.2 * r + .3, 3.2)) & (b[:, 5] < h + 1.2)
            if ok.any(): live[k] = B[np.unique(q[ok]), :2]
    for f in sorted(glob.glob(f'{site}/d/*_*.json')):
        for k, v in json.load(open(f)).items():
            q = loose(unzip(v))
            if len(q): gone[k] = np.concatenate([gone.get(k, np.zeros((0, 2))), q])
    for k, v in live.items(): gone[k] = np.concatenate([gone.get(k, np.zeros((0, 2))), v])
    for a, b, r in BARE:
        k = f'{a // CELL}_{b // CELL}'; raw = unzip(tops.get(k, packed(bytes(4)))); n = int(np.frombuffer(raw[:4], '<u4')[0]); u = np.frombuffer(raw, np.uint8, offset=4).reshape(-1, n or 1).astype(int); p = np.stack([u[2] | u[3] << 8, u[4] | u[5] << 8], 1) / 10 if n else np.zeros((0, 2))
        gone[k] = np.concatenate([gone.get(k, np.zeros((0, 2))), p[np.hypot(p[:, 0] - a % CELL, p[:, 1] - b % CELL) < r]])
    R = Roofs(site); n = 0
    for k in tops:
        if np.frombuffer(unzip(tops[k])[:4], '<u4')[0]:
            v = strips(unzip(tops[k]), *R.square(*map(int, k.split('_'))))
            if len(v): gone[k] = np.concatenate([gone.get(k, np.zeros((0, 2))), v]); n += len(v)
    print(n, 'large boxes were pieces of a wall')
    for f in sorted({f'{site}/d/{int(k.split("_")[0]) // 3}_{int(k.split("_")[1]) // 3}.json' for k in gone}):
        if not os.path.exists(f): continue
        d = json.load(open(f)); was = lost
        for k in d:
            if k in gone and len(gone[k]): raw, n = fewer(unzip(d[k]), gone[k]); lost += n; d[k] = packed(raw) if n else d[k]
        if lost > was: json.dump(d, open(f, 'w'), separators=(',', ':'))
    was = lost
    for k in tops:
        if k in gone and len(gone[k]): raw, n = fewer_tops(unzip(tops[k]), gone[k]); lost += n; tops[k] = packed(raw) if n else tops[k]
    if lost > was: json.dump(tops, open(f'{site}/tops.json', 'w'), separators=(',', ':'))
    print(lost, 'boxes were plants, parasols or pergolas, or floated'); R.files.clear(); R.spill.clear(); moved = left = all_ = machines = 0
    for f in sorted(glob.glob(f'{site}/u/*_*.json')):
        d = json.load(open(f)); changed = False
        for k, v in d.items():
            i, j = map(int, k.split('_')); raw = unzip(v); c = columns(raw); own, fit = R.square(i, j); P, S = c['P'], c['S']
            def which(x, y): return own[np.clip((y / .5).astype(int), 0, CELL * 2 - 1), np.clip((x / .5).astype(int), 0, CELL * 2 - 1)]
            def roof(x, y, r): return np.where(fit[r, 0] != 0, fit[r, 0] + fit[r, 1] * x + fit[r, 2] * y, 0)
            x, y = c['x'] / 10, c['y'] / 10; r = which(x, y); z = roof(x, y, r); in_ = within(x, y, boxes(R.raw(i, j) and unzip(R.raw(i, j)), unzip(tops[k]) if k in tops else b'')) >= 0; machines += int(in_.sum()); paint = copper.get(k, []); keep = ~in_ & ~near(x, y, paint, c['kind'] <= 1) & (z > 4) & (np.abs(fit[r, 1:]).max(1) < .36); up = np.where(c['kind'] >= 9, .16, 0); new = z + up; shift = np.abs(new * 10 - c['z']); moved += int((keep & (shift > .6)).sum()); left += int((~keep).sum()); all_ += P
            corner = np.r_[0, np.cumsum(c['ring'])]; first = np.r_[0, np.cumsum(c['rings'])]; sz, sk, lean = [], [], []
            for s in range(S):
                a, b = corner[first[s]], corner[first[s] + 1]; x, y = c['X'][a:b] / 10, c['Y'][a:b] / 10; X, Y = np.r_[x * .8 + x.mean() * .2, x.mean()], np.r_[y * .8 + y.mean() * .2, y.mean()]; r = which(X, Y); h = roof(X, Y, r); q = int(np.argsort(h)[len(h) // 2]); g = fit[r[q], 1:]; g = g if np.abs(g).max() < .62 else np.zeros(2); sz.append(h[q] + g[0] * (x[0] - X[q]) + g[1] * (y[0] - Y[q])); sk.append(h[q] > 4 and not (c['Kind'][s] == 0 and near(x[:-1] * 0 + x.mean(), y[:-1] * 0 + y.mean(), copper.get(k, []), True).any())); lean.append(np.round(g * 200 + 128))   # it lies on the roof under the middle one of its corners, and falls with it
            lean = np.array(lean).reshape(-1, 2)
            sz, sk = np.array(sz), np.array(sk, bool)
            if S: at = [slice(corner[first[s]], corner[first[s] + 1]) for s in range(S)]; sk &= ~near(np.array([c['X'][a].mean() / 10 for a in at]), np.array([c['Y'][a].mean() / 10 for a in at]), paint, c['Kind'] <= 1)
            moved += int((np.abs(sz * 10 - c['Z']) > .6).sum()) if S else 0; left += int((~sk).sum()); all_ += S
            if keep.all() and sk.all() and (shift <= .6).all() and (not S or (np.abs(sz * 10 - c['Z']) <= .6).all() and (lean[:, 0] == c['Gx']).all() and (lean[:, 1] == c['Gy']).all()): continue
            changed = True; e = c['bytes']; rk = np.repeat(sk, c['rings']) if S else np.zeros(0, bool); ck = np.repeat(rk, c['ring']) if S else np.zeros(0, bool)
            d[k] = packed(np.array([keep.sum(), sk.sum(), rk.sum(), ck.sum()], '<u4').tobytes() + b''.join(e[n][:, keep].tobytes() if n != 'z' else two(new[keep] * 10) for n in ('kind', 'x', 'y', 'z', 'a', 'b', 'turn', 'h')) + e['tone'][keep].tobytes()
                + (b''.join(e[n][:, sk].tobytes() if n != 'Z' else two(sz[sk] * 10) for n in ('Kind', 'Z', 'Turn', 'rings')) + e['Tone'][sk].tobytes() + one(lean[sk, 0]) + one(lean[sk, 1]) + e['ring'][:, rk].tobytes() + e['X'][:, ck].tobytes() + e['Y'][:, ck].tobytes() if S else b''))
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(all_, 'things on roofs,', moved, 'got another height,', left, 'no longer stand on a roof or', f'({machines})', 'stand in a machine and are left out')
