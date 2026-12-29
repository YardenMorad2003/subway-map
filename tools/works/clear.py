"""Takes the plain buildings out of site/data (d/, m/, f/) where works.json has an oil tank, a heap of salt or a harbour crane, which had been drawn as houses.

usage: python3 tools/works/clear.py site/data      after tools/works/pack.py; needed again after tools/shapes/pack.py and tools/tight.py; safe to run again. Needs numpy, shapely, pandas and node"""
import base64
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../icons', HERE + '/..']
from clear import far, near


def marks(site):
    out = []
    for name, grow in (('tank', .4), ('heap', -4), ('jib', 7.5)):
        k = json.load(open(site + '/works.json'))['kinds'][name]; get = lambda f, kind: np.frombuffer(base64.b64decode(k[f]), kind).astype(float) if isinstance(k[f], str) else np.full(k['n'], float(k[f])); out.append(shapely.buffer(shapely.points(np.cumsum(get('x', '<i4')) / 10, np.cumsum(get('y', '<i4')) / 10), np.maximum(get('long', '<u2') / 10 + grow, .5)))
    return np.concatenate(out)


if __name__ == '__main__':
    site = sys.argv[1]; m = marks(site); places = near(site, m)
    if places:
        with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', HERE + '/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    print(len(m), 'tanks, heaps and cranes;', len(places), 'houses taken out of d/,', far(site, m, 'm'), 'out of m/,', far(site, m, 'f'), 'out of f/')
