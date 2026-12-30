"""Adds oil tanks that no map lists to works.json.   usage: python3 tools/works/tanks.py site/data      after pack.py, before clear.py; safe to run again

tanks.json: [x, y, radius] in metres, colour. Round things were looked for by program (OpenCV's circles) in New Jersey's aerial photo of 2020 and the city's of 2016 around the tanks already known, and each one was
looked at by eye: only what is plainly a tank with a wall is in the list, no basins, no bare foundations. Real: place, width, about the colour. By rule, as in kinds.py: the height."""
import base64, json, math, os, subprocess, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kinds import chance, write


def read(k):
    u = lambda s, t: np.frombuffer(base64.b64decode(s), t).astype(float); size = lambda v, t='<u2': u(v, t) / 10 if isinstance(v, str) else np.full(k['n'], v / 10)
    return list(zip(np.cumsum(u(k['x'], '<i4')) / 10, np.cumsum(u(k['y'], '<i4')) / 10, u(k['turn'], '<u2') / 65536 * 2 * math.pi, size(k['long']), size(k['high']), size(k['wide']), size(k['foot']), ['#' + k['colours'][int(i)] for i in u(k['dye'], 'u1')], u(k['seed'], 'u1') / 255))


if __name__ == '__main__':
    site = sys.argv[1]; path = f'{site}/works.json'; d = json.load(open(path)); all_ = read(d['kinds']['tank']); known = np.array([v[:4] for v in all_]); new = 0
    for x, y, r, colour in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/tanks.json')):
        far = np.hypot(known[:, 0] - x, known[:, 1] - y)
        if (far < .75 * np.maximum(r, known[:, 3])).any(): continue
        h = 9.5 if r < 5 else 11.5 if r < 9 else 13.5 if r < 20 else 14.6; all_.append((x, y, chance(x, y) * 6.28, r, h, r, 0, colour, chance(x, y, 3))); known = np.r_[known, [[x, y, 0, r]]]; new += 1
    d['kinds']['tank'] = write(all_); json.dump(d, open(path, 'w'), separators=(',', ':')); print(new, 'tanks added,', len(all_), 'now')
    with tempfile.NamedTemporaryFile('w', suffix='.json') as f:   # no tree stands in a tank or right beside it: two squares, one turned, are nearly the circle
        json.dump({'trees': [[v[0], v[1], (v[3] + 3) * .76, (v[3] + 3) * .76, turn] for v in all_ for turn in (0, 45)]}, f); f.flush(); subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/../places/clear_trees.py', site, f.name], check=True)
        subprocess.run(['node', os.path.dirname(os.path.abspath(__file__)) + '/../trees/out.mjs', site, f.name], check=True)
