"""Fetches the free models (CC0) that furnish the shops of rooms.py from polyhaven.com.

usage: python3 tools/shops/fetch.py models
"""
import concurrent.futures as pool
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)


def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'model-fetch/1.0'}), timeout=60).read()


def fetch(name):
    f = json.loads(get('https://api.polyhaven.com/files/' + name))['gltf']['1k']['gltf']
    for path, v in {name + '.gltf': f, **f['include']}.items():
        p = os.path.normpath(f'{OUT}/{name}/{path}'); assert p.startswith(os.path.normpath(f'{OUT}/{name}') + os.sep)
        if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(v['url']))


if __name__ == '__main__':
    code = open(HERE + '/rooms.py').read(); every = [m['id'] if isinstance(m, dict) else m for m in json.loads(get('https://api.polyhaven.com/assets?t=models'))]; want = [n for n in every if re.search(rf"'{re.escape(n)}'", code)]
    with pool.ThreadPoolExecutor(8) as p: list(p.map(fetch, want))
    print(len(want), 'models in', OUT)
