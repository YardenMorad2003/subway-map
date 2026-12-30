"""Keeps what is known about each house outside the city (site/data/r/ with its roof, site/data/q/ with its shape from the laser scan, and site/data/fronts-nj.json with its front) in step with the houses of m/ and f/: all go by their order.

usage: python3 tools/photo/fit.py OLD site/data      OLD: a copy of site/data whose m/ and f/ still held all the houses that r/ and fronts-nj.json know (`git archive` of an earlier commit). Needs numpy; safe to run again

tools/icons/clear.py, which takes houses away, does this by itself; without it a square's roofs lose their true colours, since the count no longer fits. For anything else that takes houses out of m/ or f/ there is this.
"""
import base64
import glob
import json
import os
import sys
import zlib

import numpy as np

raw = lambda t: np.frombuffer(zlib.decompress(base64.b64decode(t), -15), np.uint8)
def packed(b): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()


def shapes(b, who):
    """The shapes of the houses `who` out of those of a square; scanned.js describes the bytes."""
    n, nb, na = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12 + n; heads = b[12:at]; many, adds = heads & 7, heads >> 3; many = np.where(many == 7, 1, many)
    def of(count):   # which blocks, or gables, belong to the houses that stay
        end = np.cumsum(count); return np.concatenate([np.arange(end[k] - count[k], end[k]) for k in who] or [np.zeros(0, int)]).astype(int)
    B, A = b[at:at + 6 * nb].reshape(6, nb)[:, of(many)], b[at + 6 * nb:].reshape(4, na)[:, of(adds)]; return np.array([len(who), B.shape[1], A.shape[1]], '<u4').tobytes() + heads[who].tobytes() + B.tobytes() + A.tobytes()


def roofs(b, who):
    """What stands on the large flat roofs of the houses `who`; tools/suburbs/roof-tops.mjs describes the bytes."""
    own, k, at = {}, 0, 4
    while at < len(b):
        gap = int(b[at]); at += 1; k += gap
        if gap < 255: long = 5 + 7 * int(b[at:at + 3].astype(int).sum()); own[k] = b[at:at + long].tobytes(); at += long; k += 1
    out, gap = np.array([len(who)], '<u4').tobytes(), 0
    for k in who:
        if k in own: out += b'\xff' * (gap // 255) + bytes([gap % 255]) + own[k]; gap = 0
        else: gap += 1
    return out


def drop(site, kind, stay):
    """`stay`: for each square how many houses it had, and which of them are still there, by number. How many lists changed."""
    tail, many = 'f' if kind == 'f' else '', 0
    for f in [*glob.glob(f'{site}/r/*.json'), *glob.glob(f'{site}/q/*.json'), f'{site}/fronts-nj.json']:
        if not os.path.exists(f): continue
        all = json.load(open(f)); new = 0
        for k, (had, who) in stay.items():
            if k + tail not in all: continue
            b = raw(all[k + tail]); own = '/q/' in f
            if (int.from_bytes(b[:4].tobytes(), 'little') if own else len(b)) == had: all[k + tail] = packed(shapes(b, np.asarray(who, int)) if own else b[who].tobytes()); new += 1
            if own and k + tail + 't' in all:
                b = raw(all[k + tail + 't'])
                if int.from_bytes(b[:4].tobytes(), 'little') == had: all[k + tail + 't'] = packed(roofs(b, np.asarray(who, int))); new += 1
        if new: json.dump(all, open(f, 'w'), separators=(',', ':')); many += new
    return many


def places(text):
    """Where the houses of a square are, boxes first, as numbers that differ; tools/tight.py describes the bytes."""
    b = raw(text); B, S, E = np.frombuffer(b[:12].tobytes(), '<u4').astype(int); at = 12
    def one(n): nonlocal at; at += n; return b[at - n:at].astype(np.int64)
    def two(n): return one(n) | one(n) << 8
    back = lambda v: np.where(v & 1, -(v + 1) // 2, v // 2)
    x, y = np.cumsum(back(two(B))), np.cumsum(back(two(B))); one(4 * B); one(S); two(S); u, w = np.cumsum(back(two(S))), np.cumsum(back(two(S)))
    return np.r_[x * 100003 + y, (u * 100003 + w) + (1 << 40)]


def follow(old, new):
    """For each house of a square now, which one it was; a house that was not there takes after the one before it in the list. None if most are others."""
    order = np.argsort(old, kind='stable'); at = np.minimum(np.searchsorted(old[order], new), len(old) - 1); found = old[order][at] == new
    if found.mean() < .7: return None
    known = np.where(found, np.arange(len(new)), -1); known = np.maximum.accumulate(known); known[known < 0] = np.argmax(found); return order[at][known]


if __name__ == '__main__':
    was, site = sys.argv[1:]
    for kind in 'mf':
        stay = {}
        for f in glob.glob(f'{was}/{kind}/*.json'):
            now = f'{site}/{kind}/{os.path.basename(f)}'; new = json.load(open(now)) if os.path.exists(now) else {}
            for k, v in json.load(open(f)).items():
                if k in new and new[k] != v:
                    a, b = places(v), places(new[k])
                    if len(a) == len(b): continue
                    who = follow(a, b) if len(a) and len(b) else None
                    if who is None: print('other houses in', kind, k)
                    else: stay[k] = len(a), who
        print(kind, len(stay), 'squares have fewer houses, or others,', drop(site, kind, stay), 'lists made to fit')
