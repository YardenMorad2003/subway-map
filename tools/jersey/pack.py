"""Puts New Jersey's streets into site/data/g/, next to the city's.

usage: python3 tools/jersey/pack.py WORK site/data      (after tools/jersey/streets.py and `python3 tools/streets/lines.py WORK`; needs numpy and shapely)

Everything is packed by tools/streets/pack.py. In squares that New York also has a part of, the two are put together; what was there of New Jersey before is taken out first, so this can be run again.
"""
import base64, collections, json, os, pickle, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np, shapely
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'streets')]
import importlib.util; spec = importlib.util.spec_from_file_location('streets_pack', os.path.join(HERE, '..', 'streets', 'pack.py')); P = importlib.util.module_from_spec(spec); sys.modules['streets_pack'] = P; spec.loader.exec_module(P)
from streets import state
CELL, TILE = 2000, 500


def tiles(b):
    """The surfaces of the 16 tiles, each as its bytes and its middle in metres from the square's corner."""
    at = 0; out = []
    def number():
        nonlocal at; v = k = 0
        while True:
            c = b[at]; at += 1; v |= (c & 127) << k; k += 7
            if c < 128: return -(v + 1 >> 1) if v & 1 else v >> 1
    for t in range(16):
        own = []; many = number()
        for _ in range(many):
            a = at; number(); number(); sums = [0, 0, 0]
            for r in range(number()):
                x = y = 0
                for _ in range(number()):
                    x += number(); y += number()
                    if r == 0: sums[0] += x; sums[1] += y; sums[2] += 1
            own.append((bytes(b[a:at]), t % 4 * TILE + sums[0] / 10 / max(1, sums[2]), t // 4 * TILE + sums[1] / 10 / max(1, sums[2])))
        out.append(own)
    return out


def bundles(b):
    n, m, s = np.frombuffer(b[:12], '<u4').tolist(); b = np.frombuffer(b[12:], np.uint8); at = 0
    def one(k): nonlocal at; at += k; return b[at - k:at]
    two = lambda k: (lambda lo, hi: lo.astype(int) | hi.astype(int) << 8)(one(k), one(k)); sort = one(2 * s).reshape(-1, 2).tolist(); x, y, a, l = np.cumsum(two(n)), two(n), two(n), two(n); phase, many = one(n), one(n); which, off = one(m), two(m); k = np.r_[0, np.cumsum(many)].tolist()
    return [(int(x[i]), int(y[i]), int(a[i]), int(l[i]), int(phase[i]), [(tuple(sort[which[q]]), int(off[q])) for q in range(k[i], k[i + 1])]) for i in range(n)]


def bound(v):
    v.sort(key=lambda g: g[0]); each = [q for g in v for q in g[5]]; sorts = [s for s, _ in collections.Counter(q[0] for q in each).most_common()]; place = {s: i for i, s in enumerate(sorts)}
    if len(sorts) > 255: raise SystemExit('more than 255 sorts of line in one square')
    two = lambda q: (lambda t: (t & 255).astype(np.uint8).tobytes() + (t >> 8).astype(np.uint8).tobytes())(np.array(q, int) & 65535); x, y, a, l, p, ls = zip(*v) if v else ((),) * 6
    return np.array([len(v), len(each), len(sorts)], '<u4').tobytes() + bytes(q for s in sorts for q in s) + two(np.diff(x, prepend=0)) + two(y) + two(a) + two(l) + bytes(p) + bytes(len(q) for q in ls) + bytes(place[s] for s, _ in each) + two([o for _, o in each])


def together(old, new, i, j, home):
    """Both parts of a square on the border."""
    out = []; away = lambda x, y: not shapely.contains_xy(home, i * CELL + x, j * CELL + y)
    for text, ours in ((old, False), (new, True)):
        b = zlib.decompress(base64.b64decode(text), -15); g = int.from_bytes(b[:4], 'little'); out.append(([[v for v in t if ours or away(*v[1:])] for t in tiles(b[8:8 + g])], [v for v in bundles(b[8 + g:]) if ours or away(v[0] / 65536 * CELL, v[1] / 65536 * CELL)]))
    ground = bytearray()
    for a, c in zip(out[0][0], out[1][0]): P.number(ground, len(a) + len(c)); ground += b''.join(v[0] for v in a + c)
    along = bound(out[0][1] + out[1][1]); z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(np.array([len(ground), len(along)], '<u4').tobytes() + bytes(ground) + along) + z.flush()).decode()


if __name__ == '__main__':
    work, site = sys.argv[1:3]; lines = pickle.load(open(f'{work}/lines.pkl', 'rb')); home = state(work); shapely.prepare(home); cells = [tuple(map(int, c.split('_'))) for c in open(f'{work}/cells.txt').read().split()]; have = {}; index = json.load(open(f'{site}/index.json')); before = collections.Counter(); total = 0
    with ProcessPoolExecutor(4, initializer=P.setup, initargs=(work, site)) as pool: made = list(pool.map(P.cell, cells))
    for i, j, text, *n in made:
        if n[0] <= 16: continue   # nothing there
        f = f'{i // 3}_{j // 3}'; k = f'{i}_{j}'
        if f not in have: have[f] = json.load(open(f'{site}/g/{f}.json')) if os.path.exists(f'{site}/g/{f}.json') else {}
        old = have[f].get(k); have[f][k] = together(old, text, i, j, home) if old else text; before['joined' if old else 'new'] += 1; total += len(text)
    for f, v in have.items(): json.dump(v, open(f'{site}/g/{f}.json', 'w'), separators=(',', ':'))
    index['g'] = sorted({*index['g'], *(k for v in have.values() for k in v)}); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':'))
    json.dump([[k, round(x, 2), round(y, 2), round(a, 3), 0] for v in lines.values() for k, x, y, a in v[2]], open(f'{work}/extra.json', 'w')); print(dict(before), total // 1024, 'KB')
