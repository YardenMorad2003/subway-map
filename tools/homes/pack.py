"""Pack estimated home prices into small files, one box of the map each, read by site/js/homes.js."""
import base64, collections, json, os, re, struct, zlib

import numpy as np

CELL, MOST = 2000, 1_200_000        # metres along a square; characters in a file (one artifact may hold 512 files and 256 MB in all)
ROW = '<HHHBBHBBHHHHHH'             # 24 bytes a lot; the last two are the street's place in the square's list
clip = lambda v, top: max(0, min(top, int(round(v or 0))))


def money(v):
    """Thousands of dollars in 16 bits: 14 for the figure, 2 for how many zeros follow it."""
    v = (v or 0) / 1000; zeros = 0
    while v >= 16383.5: v /= 10; zeros += 1
    return round(v) | zeros << 14


def number(text):
    """A house number in 15 bits; Queens numbers such as 107-12 set the top bit. 0 if there is none or it does not fit."""
    m = re.fullmatch(r'(\d+)(?:-(\d+))?', text or '')
    if not m: return 0
    a, b = int(m[1]), m[2]
    if b is None: return a if a < 0x8000 else 0
    return 0x8000 | a << 7 | int(b) if a < 256 and int(b) < 128 and len(b) == 2 else 0


def squares(lots):
    """The lots of one county by square: packed rows and street names. A lot is a dict: x, y, homes, kind, method, built, price, low, high, foot, sold (price, year, month, count) and address (number, street)."""
    out = {}
    for l in lots:
        i, j = int(l['x'] // CELL), int(l['y'] // CELL); rows, streets = out.setdefault((i, j), (bytearray(), {}))
        n, street = l['address'] or (None, None); at = streets.setdefault(street, len(streets)) if street else 65535; p = l['price'] or 0; s = l['sold'] or (0, 2000, 1, 0)
        rows += struct.pack(ROW, clip((l['x'] - i * CELL) / CELL * 65535, 65535), clip((l['y'] - j * CELL) / CELL * 65535, 65535), clip(l['homes'], 65535), l['kind'] | l['method'] << 3, clip((l['built'] or 1770) - 1770, 255), money(p),
                            clip(l['low'] / p * 100, 100) if p else 0, clip((l['high'] / p - 1) * 100, 255) if p else 0, clip(l['foot'], 65535), money(s[0]), (s[1] - 2000) * 12 + s[2] - 1 if s[0] else 0, clip(s[3], 65535), number(n), at)
    return {k: (bytes(rows), list(streets)) for k, (rows, streets) in out.items()}


def join(counties):
    """Put counties together; where two share a square, the second one's streets move to the end of the list."""
    out = {}
    for part in counties:
        for k, (rows, streets) in part.items():
            if k not in out: out[k] = rows, streets; continue
            first, names = out[k]; moved = bytearray(rows)
            for o in range(22, len(rows), 24):
                at, = struct.unpack_from('<H', rows, o)
                if at < 65535: struct.pack_into('<H', moved, o, at + len(names))
            out[k] = first + bytes(moved), names + streets
    return out


def split(texts, files):
    """Cut the area into this many boxes of about the same size, always across the longer side. They never overlap."""
    if files < 2 or len(texts) < 2: return [texts]
    axis = max((0, 1), key=lambda a: max(k[a] for k in texts) - min(k[a] for k in texts)); lines = collections.Counter()
    for k, v in texts.items(): lines[k[axis]] += len(v)
    if len(lines) < 2: return [texts]
    whole, best, run = sum(lines.values()), None, 0; goal = whole * (files // 2) / files
    for at in sorted(lines)[:-1]:
        run += lines[at]
        if best is None or abs(run - goal) < best[0]: best = abs(run - goal), at, run
    one = min(files - 1, max(1, round(files * best[2] / whole)))
    return split({k: v for k, v in texts.items() if k[axis] <= best[1]}, one) + split({k: v for k, v in texts.items() if k[axis] > best[1]}, files - one)


def small(rows):
    """Sorted along the streets, so that neighbours follow each other and only small steps have to be stored; then column by column, low bytes first. This takes half the space of the rows.

    Steps of the street's place, the house number, x and y (in units of 2000 / 4096 m), twice the step or, if it goes down, twice minus one; then homes, kind, year, price, low, high, foot, sold, month and count."""
    r = np.frombuffer(rows, np.uint8).reshape(-1, 24).T.astype(np.int64); word = lambda k: r[k] | r[k + 1] << 8; x, y = (np.minimum((word(k) * 4096 + 32767) // 65535, 4095) for k in (0, 2)); number, street = word(20), word(22)
    o = np.lexsort((y, x, number, number & 1, street)); two = lambda v: (v & 255).astype(np.uint8).tobytes() + (v >> 8 & 255).astype(np.uint8).tobytes()
    def steps(v): d = np.diff(v[o], prepend=0); d = (d + 32768 & 65535) - 32768; return two(np.where(d >= 0, 2 * d, -2 * d - 1))
    whole = b''.join(map(steps, (street, number, x, y))) + b''.join(r[k][o].astype(np.uint8).tobytes() for k in (*range(4, 8), *range(8, 20)))
    z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(whole) + z.flush()).decode()


def write(squares, folder):
    """One file per box; the answer is each box's first and last square, in file order."""
    os.makedirs(folder, exist_ok=True); files = []
    texts = {k: json.dumps([small(rows), streets], separators=(',', ':'), ensure_ascii=False) for k, (rows, streets) in sorted(squares.items())}
    for n, part in enumerate(split(texts, -(-sum(map(len, texts.values())) // MOST))):
        with open(f'{folder}/{n}.json', 'w') as f: f.write('{' + ','.join(f'"{i}_{j}":{v}' for (i, j), v in part.items()) + '}')
        files.append([min(i for i, _ in part), min(j for _, j in part), max(i for i, _ in part), max(j for _, j in part)])
    return files
