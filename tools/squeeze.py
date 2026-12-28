"""Packs the deflated bytes in the data's JSON files again with libdeflate, which looks longer for repeats: 1 to 7 percent smaller, and read the same way.

usage: python3 tools/squeeze.py FOLDER...      (needs the Python package "deflate"; some seconds; a file that is done already gains nothing more)

site/data/h/ is kept like this. The copy for the Claude page gets it for all its files (tools/photo/claude_page.py).
"""
import base64
import json
import multiprocessing
import os
import sys
import zlib

import deflate


def text(v):
    if isinstance(v, list): return [text(w) for w in v]
    if isinstance(v, dict): return {k: text(w) for k, w in v.items()}
    if not isinstance(v, str) or len(v) < 200 or len(v) % 4: return v
    try: b = base64.b64decode(v, validate=True); d = zlib.decompressobj(-15); raw = d.decompress(b) + d.flush()
    except ValueError: return v
    except zlib.error: return v   # bytes that are not deflated
    if not d.eof or d.unused_data: return v
    new = bytes(deflate.deflate_compress(raw, 12)); assert zlib.decompress(new, -15) == raw
    return base64.b64encode(new).decode() if len(new) < len(b) else v


def one(f):
    was = open(f, encoding='utf8').read(); now = json.dumps(text(json.loads(was)), separators=(',', ':'), ensure_ascii=False)
    if len(now) < len(was): open(f, 'w', encoding='utf8').write(now)
    return len(was), min(len(was), len(now))


def run(folders):
    files = sorted((os.path.join(d, f) for folder in folders for d, _, fs in os.walk(folder) for f in fs if f.endswith('.json')), key=os.path.getsize, reverse=True)
    with multiprocessing.Pool() as p: r = p.map(one, files, chunksize=1)
    print('squeezed', len(files), 'files from', round(sum(a for a, _ in r) / 1e6, 1), 'to', round(sum(b for _, b in r) / 1e6, 1), 'MB')


if __name__ == '__main__': run(sys.argv[1:])
