"""Fits what stands on roofs (site/data/u/) to the roofs as they are drawn now.      usage: python3 tools/roofs/settle.py site/data      a minute or two; run it again after anything that writes d/, icons.json or tops.json. A second run changes nothing

First it takes boxes away that tools/shapes/on_roofs.py found in the laser scan and that are not machines: shrubs, parasols and pergolas (gone.json says where they stand; the photos show what they are).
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


def near(x, y, gone, may):
    out = np.zeros(len(x), bool)
    if len(gone):
        from scipy.spatial import cKDTree
        d, _ = cKDTree(gone).query(np.stack([x, y], 1), distance_upper_bound=.3); out = np.isfinite(d) & may
    return out


def fewer_tops(raw, gone):
    n = int(np.frombuffer(raw[:4], '<u4')[0]); u = np.frombuffer(raw, np.uint8, offset=4).reshape(-1, n) if n else None
    if not n: return raw, 0
    w = lambda k: u[k].astype(int) | u[k + 1].astype(int) << 8; keep = ~near(w(2) / 10, w(4) / 10, gone, np.ones(n, bool)); return (raw, 0) if keep.all() else (np.uint32(keep.sum()).tobytes() + u[:, keep].tobytes(), int((~keep).sum()))


if __name__ == '__main__':
    site = sys.argv[1]; gone = {k: np.frombuffer(unzip(v), '<u2').reshape(-1, 2) / 10 for k, v in json.load(open(HERE + '/gone.json')).items()}; lost = 0
    for f in sorted({f'{site}/d/{int(k.split("_")[0]) // 3}_{int(k.split("_")[1]) // 3}.json' for k in gone}):
        if not os.path.exists(f): continue
        d = json.load(open(f)); was = lost
        for k in d:
            if k in gone and len(gone[k]): raw, n = fewer(unzip(d[k]), gone[k]); lost += n; d[k] = packed(raw) if n else d[k]
        if lost > was: json.dump(d, open(f, 'w'), separators=(',', ':'))
    tops = json.load(open(f'{site}/tops.json')); was = lost
    for a, b, r in BARE:
        k = f'{a // CELL}_{b // CELL}'; raw = unzip(tops.get(k, packed(bytes(4)))); n = int(np.frombuffer(raw[:4], '<u4')[0]); u = np.frombuffer(raw, np.uint8, offset=4).reshape(-1, n or 1).astype(int); p = np.stack([u[2] | u[3] << 8, u[4] | u[5] << 8], 1) / 10 if n else np.zeros((0, 2))
        gone[k] = np.concatenate([gone.get(k, np.zeros((0, 2))), p[np.hypot(p[:, 0] - a % CELL, p[:, 1] - b % CELL) < r]])
    for k in tops:
        if k in gone and len(gone[k]): raw, n = fewer_tops(unzip(tops[k]), gone[k]); lost += n; tops[k] = packed(raw) if n else tops[k]
    if lost > was: json.dump(tops, open(f'{site}/tops.json', 'w'), separators=(',', ':'))
    print(lost, 'boxes were plants, parasols or pergolas'); R = Roofs(site); moved = left = all_ = 0
    for f in sorted(glob.glob(f'{site}/u/*_*.json')):
        d = json.load(open(f)); changed = False
        for k, v in d.items():
            i, j = map(int, k.split('_')); raw = unzip(v); c = columns(raw); own, fit = R.square(i, j); P, S = c['P'], c['S']
            def which(x, y): return own[np.clip((y / .5).astype(int), 0, CELL * 2 - 1), np.clip((x / .5).astype(int), 0, CELL * 2 - 1)]
            def roof(x, y, r): return np.where(fit[r, 0] != 0, fit[r, 0] + fit[r, 1] * x + fit[r, 2] * y, 0)
            x, y = c['x'] / 10, c['y'] / 10; r = which(x, y); z = roof(x, y, r); keep = (z > 4) & (np.abs(fit[r, 1:]).max(1) < .36); up = np.where(c['kind'] >= 9, .16, 0); new = z + up; shift = np.abs(new * 10 - c['z']); moved += int((keep & (shift > .6)).sum()); left += int((~keep).sum()); all_ += P
            corner = np.r_[0, np.cumsum(c['ring'])]; first = np.r_[0, np.cumsum(c['rings'])]; sz, sk, lean = [], [], []
            for s in range(S):
                a, b = corner[first[s]], corner[first[s] + 1]; x, y = c['X'][a:b] / 10, c['Y'][a:b] / 10; X, Y = np.r_[x * .8 + x.mean() * .2, x.mean()], np.r_[y * .8 + y.mean() * .2, y.mean()]; r = which(X, Y); h = roof(X, Y, r); q = int(np.argsort(h)[len(h) // 2]); g = fit[r[q], 1:]; g = g if np.abs(g).max() < .62 else np.zeros(2); sz.append(h[q] + g[0] * (x[0] - X[q]) + g[1] * (y[0] - Y[q])); sk.append(h[q] > 4); lean.append(np.round(g * 200 + 128))   # it lies on the roof under the middle one of its corners, and falls with it
            lean = np.array(lean).reshape(-1, 2)
            sz, sk = np.array(sz), np.array(sk, bool); moved += int((np.abs(sz * 10 - c['Z']) > .6).sum()) if S else 0; left += int((~sk).sum()); all_ += S
            if keep.all() and sk.all() and (shift <= .6).all() and (not S or (np.abs(sz * 10 - c['Z']) <= .6).all() and (lean[:, 0] == c['Gx']).all() and (lean[:, 1] == c['Gy']).all()): continue
            changed = True; e = c['bytes']; rk = np.repeat(sk, c['rings']) if S else np.zeros(0, bool); ck = np.repeat(rk, c['ring']) if S else np.zeros(0, bool)
            d[k] = packed(np.array([keep.sum(), sk.sum(), rk.sum(), ck.sum()], '<u4').tobytes() + b''.join(e[n][:, keep].tobytes() if n != 'z' else two(new[keep] * 10) for n in ('kind', 'x', 'y', 'z', 'a', 'b', 'turn', 'h')) + e['tone'][keep].tobytes()
                + (b''.join(e[n][:, sk].tobytes() if n != 'Z' else two(sz[sk] * 10) for n in ('Kind', 'Z', 'Turn', 'rings')) + e['Tone'][sk].tobytes() + one(lean[sk, 0]) + one(lean[sk, 1]) + e['ring'][:, rk].tobytes() + e['X'][:, ck].tobytes() + e['Y'][:, ck].tobytes() if S else b''))
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(all_, 'things on roofs,', moved, 'got another height,', left, 'no longer stand on a roof and are left out')
