"""Machine floors and other large boxes on the roofs of uptown.py's buildings that the drawn shape lacks, from the city's laser scan of 2017 (scan_tops.py finds them, tops.py draws them).

usage: SCAN=dir python3 tools/icons/uptown_tops.py [PART OF]      writes machines-uptown.json; about ten minutes; as parts: 0 3, 1 3, 2 3 at the same time. Run it again after drawing more.
Left out: buildings that tops.json has already; slim boxes on buildings whose own steps and slopes were read off the scan by hand (HAND), because there they are only the edges of a slope; what looked wrong (WRONG).
"""
import fcntl
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); FILE = f'{HERE}/machines-uptown.json'
HAND = ('campus', 'large', 'spires', 'quads', 'landmarks', 'roofs', 'tiles', 'listed', 'wings', 'steeples'); WRONG = set()


def kept(name, boxes, hand):
    out = []
    for b in boxes:
        w, d, low, high = b[2:6]
        if name in WRONG or high - low < 1.5 or min(w, d) < (6 if name in hand else 3.5): continue
        if any(np.hypot(b[0] - c[0], b[1] - c[1]) < 1.5 and abs(w * d - c[2] * c[3]) < .1 * w * d for c in out): continue   # the same box twice
        out.append(b)
    return out


def hands():
    import importlib; return {b.name for m in HAND for b in importlib.import_module('uptown_' + m).buildings()}


def write(found, hand):
    lock = open(FILE + '.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX); old = json.load(open(FILE)) if os.path.exists(FILE) else {}
    for name, v in found.items():
        b = kept(name, v['boxes'], hand); old.pop(name, None)
        if b: old[name] = dict(at=v['at'], turn=v['turn'], boxes=b)
    open(FILE, 'w').write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, separators=(",", ":"))}' for k, v in sorted(old.items())) + '\n}\n'); lock.close(); os.remove(FILE + '.lock'); print(len(old), 'buildings,', sum(len(v['boxes']) for v in old.values()), 'boxes')


if __name__ == '__main__':
    import scan_tops
    import uptown
    k, n = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1); have = json.load(open(f'{HERE}/tops.json')); pool = ThreadPoolExecutor(16); found = {}
    def one(b): return b, scan_tops.tops(pool, [np.asarray(p, float) for _, p in b.faces], (b.x, b.y), 9306)
    with ThreadPoolExecutor(4) as work:
        for b, r in work.map(one, [b for b in uptown.buildings() if b.name not in have][k::n]): found[b.name] = dict(at=[b.x, b.y], turn=(r or {}).get('turn', 0), boxes=[q for q in (r or {}).get('boxes', []) if scan_tops.large(q)])
    write(found, hands())
