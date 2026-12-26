"""Pack estimated home prices into small square files, read by site/js/homes.js."""
import base64, collections, json, os, re, struct

CELL, SIDE = 2000, 2        # metres along a square; squares along a file (one artifact may hold 512 files in all)
clip = lambda v, top: max(0, min(top, int(round(v or 0))))


def money(v):
    """Thousands of dollars in 16 bits: 14 for the figure, 2 for how many zeros follow it."""
    v = (v or 0) / 1000; zeros = 0
    while v >= 16383.5: v /= 10; zeros += 1
    return round(v) | zeros << 14


def number(text):
    """A house number in 15 bits; Queens numbers such as 107-12 set the top bit. None if it does not fit."""
    m = re.fullmatch(r'(\d+)(?:-(\d+))?', text or '')
    if not m: return None
    a, b = int(m[1]), m[2]
    if b is None: return a if 0 < a < 0x8000 else None
    return 0x8000 | a << 7 | int(b) if a < 256 and int(b) < 128 and len(b) == 2 else None


def pack(lots, folder):
    """Each lot is a dict: x, y, homes, kind, built, price, low, high, foot, sold (price, year, month, count) and address (number, street)."""
    cells = collections.defaultdict(list)
    for l in lots: cells[int(l['x'] // CELL), int(l['y'] // CELL)].append(l)
    os.makedirs(folder, exist_ok=True); files = collections.defaultdict(dict)
    for (i, j), here in sorted(cells.items()):
        streets, out = {}, bytearray()
        for l in here:
            n, street = l.get('address') or (None, None); n = number(n); at = 65535 if n is None or not street else streets.setdefault(street, len(streets)); p = l['price'] or 0; s = l.get('sold') or (0, 2000, 1, 0)
            out += struct.pack('<HHHBBHBBHHHHHH', clip((l['x'] - i * CELL) / CELL * 65535, 65535), clip((l['y'] - j * CELL) / CELL * 65535, 65535), clip(l['homes'], 65535), l['kind'], clip((l['built'] or 1770) - 1770, 255), money(p),
                               clip(l['low'] / p * 100, 100) if p else 0, clip((l['high'] / p - 1) * 100, 255) if p else 0, clip(l['foot'], 65535), money(s[0]), (s[1] - 2000) * 12 + s[2] - 1 if s[0] else 0, clip(s[3], 65535), n or 0, at)
        files[f'{i // SIDE}_{j // SIDE}'][f'{i}_{j}'] = [base64.b64encode(out).decode(), list(streets)]
    for name, v in files.items(): json.dump(v, open(f'{folder}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    return sorted(files)
