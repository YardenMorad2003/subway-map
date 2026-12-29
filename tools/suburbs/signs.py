"""Signs at the corners of the suburbs: names of streets, stop signs, one-way arrows and "do not enter". Writes site/data/w/s_I_J.json, one for 6 x 6 squares, read by site/js/corner-signs.js.

usage: python3 tools/suburbs/signs.py WORK site/data      (after tools/suburbs/streets.py, which leaves WORK/corners.pkl and empties w/; a minute; needs what tools/corners/pack.py needs)

Known: the names, which streets run one way, and the stop signs that OpenStreetMap has (about one in twenty). Worked out: the other stop signs (the smaller street stops, halts() in tools/jersey/streets.py),
and on which corner each pole stands, from the curbs as site/js/suburb-streets.js shapes them. Where there are signals the names hang on their masts. All in the style of the city's signs.
Each file holds `faces` and `first` as c/index.json does, and `cells`, the poles of each square. w/index.json gets the list of these files, `signs`.
"""
import collections, json, math, os, pickle, re, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util; spec = importlib.util.spec_from_file_location('corners_pack', os.path.join(HERE, '..', 'corners', 'pack.py')); C = importlib.util.module_from_spec(spec); sys.modules['corners_pack'] = C; spec.loader.exec_module(C)
CELL, BACK = 2000, .75; TURN = [4.5, 3.5, 4.5, 6, 7.5, 9, 9, 9]; unit = C.unit; turn = lambda v: round(math.atan2(v[1], v[0]) / 2 / math.pi * 256) % 256; chance = lambda p: (math.sin(p[0] * 12.9898 + p[1] * 78.233) * 43758.5453) % 1
name = lambda t: ' '.join('Ave' if w == 'Av' else 'Ln' if w == 'La' else w.lower() if re.fullmatch(r'\d+(ST|ND|RD|TH)', w) else w for w in C.name(t).split())


def poles(met):
    """What stands at the corners: {square: [(x, y, kind, [(face, way, arrow)])]}."""
    out = {}
    def pole(p, kind=1): return out.setdefault((round(p[0] / 1.5), round(p[1] / 1.5)), [np.array(p), kind, {}])
    def put(q, face, facing, arrow=0): q[2][face, turn(facing), arrow] = 1
    for m in met:
        c, legs = np.array(m['c']), m['legs']; spots = [pole(p, 2 if mast else 1) for p, _, _, mast in m['spots']]; hung = [q for q in spots if q[1] == 2] or spots[:1]; names = sorted({l['name'] for l in legs if l['name'] and l['sort'] < 6})
        for q in hung if len(names) > 1 else ():
            for n in names[:3]:
                l = next(l for l in legs if l['name'] == n); f = name(n)
                if 1 < len(f) < 30: put(q, 'g' + f, l['v'] * (np.sign(l['v'] @ (c - q[0])) or 1))
        for l in legs:
            if l['sort'] >= 6 and not l['halt']: continue
            v = l['v']; right = np.array([-v[1], v[0]]); far = max([o['half'] / max(.5, abs(o['v'][0] * v[1] - o['v'][1] * v[0])) for o in legs if abs(o['v'] @ v) < .87], default=5.) + min(TURN[l['sort']], 6) + .6   # of those who arrive; behind the round of the corner
            if l['long'] < far + 4: continue
            beside = lambda side: c + v * far + side * (l['half'] + BACK)
            if l['halt'] and not m['lit']: put(pole(beside(right)), '=stop', v)
            if l['flow'] < 0 and l['sort'] < 6 and (m['lit'] or chance(c + v) < .5): put(pole(beside(-right)), '=enter', -v)
            if l['flow'] > 0 and l['sort'] < 6 and spots:
                q = max(spots, key=lambda q: abs((q[0] - c) @ right) - ((q[0] - c) @ v) * .3); side = right * (np.sign(right @ (c - q[0])) or 1); put(q, '=oneway', side, 2 if np.array([-side[1], side[0]]) @ v > 0 else 1)
    cells = collections.defaultdict(list)
    for p, kind, signs in out.values():
        if signs: i, j = int(p[0] // CELL), int(p[1] // CELL); cells[i, j].append((p[0] - i * CELL, p[1] - j * CELL, kind, sorted(signs, key=lambda s: ('g='.index(s[0][0]), s))[:7]))
    return cells


def squeeze(b):   # the browser refuses a byte too many, which text() leaves behind at some lengths: then empty blocks at the start make it longer
    z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); q = z.compress(b) + z.flush()
    while -(-len(q) * 8 // 13) * 13 // 8 != len(q): q = b'\0\0\0\xff\xff' + q
    return C.text(q)


def book(job):
    """One file: its squares packed with a list of faces of their own."""
    key, found = job; faces = {s[0] for v in found.values() for p in v for s in p[3]}; group = {'g': sorted(f[1:] for f in faces if f[0] == 'g'), '=': sorted(f for f in faces if f[0] == '='), 'u': [], '*': []}; place = {k: {f: n for n, f in enumerate(v)} for k, v in group.items()}; seen = collections.defaultdict(list)
    for v in found.values():
        for k, p in C.one((v, place, {}))[1].items(): seen[k].append(p)
    first = {k: max(1, min(255, round(float(np.mean(v))))) for k, v in seen.items() if len(v) > 3}; done = {f'{i}_{j}': C.text(C.one((v, place, first))[0]) for (i, j), v in found.items()}; was = ''; lines = []
    for f in [w for v in group.values() for w in [*v, '']]:   # as write() in tools/corners/pack.py
        n = 0
        while n < min(len(f), len(was), 90) and f[n] == was[n]: n += 1
        lines.append(chr(33 + n) + f[n:] if f else ''); was = f
    keys = sorted(first); return key, json.dumps({'faces': squeeze('\n'.join(lines).encode()), 'first': squeeze(b''.join((a - b).to_bytes(2, 'little') for a, b in zip(keys, [0, *keys])) + bytes(first[k] for k in keys)), 'cells': done}, separators=(',', ':'))


if __name__ == '__main__':
    work, site = sys.argv[1:3]; cells = poles(pickle.load(open(f'{work}/corners.pkl', 'rb'))); index = json.load(open(f'{site}/w/index.json')); have = {tuple(map(int, k.split('_'))) for k in index['cells']}; files = collections.defaultdict(dict); total = 0
    for k, v in cells.items():
        if k in have: files[k[0] // 6, k[1] // 6][k] = v
    with ProcessPoolExecutor(4) as pool:
        for (i, j), t in pool.map(book, sorted(files.items())): open(f'{site}/w/s_{i}_{j}.json', 'w').write(t); total += len(t)
    index['signs'] = sorted(f'{i}_{j}' for i, j in files); json.dump(index, open(f'{site}/w/index.json', 'w'), separators=(',', ':'))
    print(sum(len(v) for f in files.values() for v in f.values()), 'poles,', dict(collections.Counter(s[0] if s[0][0] == '=' else 'names' for f in files.values() for v in f.values() for p in v for s in p[3])), len(files), 'files,', round(total / 1e6, 2), 'MB')
