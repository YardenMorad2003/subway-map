"""Leads the lanes on to a great bridge where they stop short of it: the city's street plan begins the Goethals Bridge's 80 m after the cables end, and that piece of road lay bare, without lines or cars.
join.py site/data      after pack.py; can be run again"""
import base64, json, math, sys, zlib
file = sys.argv[1] + '/bridges.json'; B = json.load(open(file)); done = 0


def split(d):
    """A square's bytes: what comes before the lanes, the lanes [[number, width, way, lamps, sign], points], and the rest. As raised() in site/js/bridge-shapes.js reads it."""
    at = 0
    def n():
        nonlocal at; v, k = 0, 1
        while True:
            c = d[at]; at += 1; v += (c & 127) * k; k *= 128
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    def line(m, size):
        out, was = [], [0] * 3
        for _ in range(m): q = [n() for _ in range(size)]; was = [a + b for a, b in zip(was, q)]; out.append(was)
        return out
    for _ in range(n()):
        n()
        for _ in range(n()): line(n(), 4)
    a = at; lanes = [[[n() for _ in range(5)], line(n(), 3)] for _ in range(n())]
    return d[:a], lanes, d[at:]


def pack(lanes):
    out = bytearray()
    def n(v):
        v = 2 * v if v >= 0 else -2 * v - 1
        while v > 127: out.append(v & 127 | 128); v >>= 7
        out.append(v)
    n(len(lanes))
    for head, line in lanes:
        for v in head: n(v)
        n(len(line)); was = [0] * 3
        for p in line:
            for a, b in zip(p, was): n(a - b)
            was = p
    return bytes(out)


for key, code in B['tiles'].items():
    i, j = map(int, key.split('_')); a, lanes, z = split(zlib.decompress(base64.b64decode(code), -15)); assert split(a + pack(lanes) + z)[1] == lanes; new = False
    for g in B['great']:
        (u, v), (x, y) = g['way'], g['at']
        for e, s in ((-1, g['s'][0]), (1, g['s'][1])):
            for head, line in lanes:
                for w in (0, -1):
                    p = line[w]; dx, dy = i * 1000 + p[0] / 10 - x - u * s, j * 1000 + p[1] / 10 - y - v * s; along, off = (dx * u + dy * v) * e, dy * u - dx * v
                    if g['name'] != 'Goethals' or not 20 < along < 100 or abs(off) > g['half']: continue
                    q = [round((x + u * s - v * off - i * 1000) * 10), round((y + v * s + u * off - j * 1000) * 10), round(g['high'][0 if e < 0 else -1] * 10)]; line.insert(0 if w == 0 else len(line), q); new = True; done += 1; print(g['name'], key, 'on by', round(along), 'm')
    if new: c = zlib.compressobj(9, zlib.DEFLATED, -15); B['tiles'][key] = base64.b64encode(c.compress(a + pack(lanes) + z) + c.flush()).decode()
if done: json.dump(B, open(file, 'w'), separators=(',', ':'), ensure_ascii=False)
