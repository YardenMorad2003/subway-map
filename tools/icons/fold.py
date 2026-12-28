"""The faces of icons.json, written small. As a plain list they are, for each face, its style, its number of corners and the corners, all in 16 bits; more than half of the corners stand there three times or more.

folded(v, list): text for icons.json. Deflated, in base64: uint32 F faces, C corners, U different corners, and then, each as all low bytes and all high bytes:
  [F] style   [F] corners   [C] how many different corners of its building ago this one was, or 0 for a new one   [U] x, [U] y, [U] z of the new ones: the step from the new one before it, which is 0, 0, 0 for the first of a building, zigzag
unfolded(d): the plain list again, from the whole of icons.json. site/js/shapes.js has the same.
"""
import base64
import zlib

import numpy as np


def halves(a): return np.ascontiguousarray(np.asarray(a).astype('<u2')).view(np.uint8).reshape(-1, 2).T.tobytes()


def folded(v, rows):
    v = np.asarray(v).tolist(); at, style, many, ago, new = 0, [], [], [], []
    for *_, faces in rows:
        seen, last = {}, (0, 0, 0)
        for _ in range(faces):
            n = v[at + 1]; style.append(v[at]); many.append(n); at += 2
            for i in range(at, at + 3 * n, 3):
                p = (v[i], v[i + 1], v[i + 2]); k = seen.get(p)
                if k is None: ago.append(0); new.append((p[0] - last[0], p[1] - last[1], p[2] - last[2])); seen[p] = len(seen); last = p
                else: ago.append(len(seen) - k)
            at += 3 * n
    assert at == len(v) and max(ago) < 65536; s = np.array(new, np.int64); s = np.abs(s) * 2 - (s < 0); assert s.max() < 65536
    z = zlib.compressobj(9, zlib.DEFLATED, -15); z = z.compress(np.array([len(style), len(ago), len(s)], '<u4').tobytes() + b''.join(map(halves, (style, many, ago, *s.T)))) + z.flush(); return base64.b64encode(z).decode()


def unfolded(d):
    b = np.frombuffer(zlib.decompress(base64.b64decode(d['faces']), -15), np.uint8); F, C, U = (int(q) for q in np.frombuffer(b[:12].tobytes(), '<u4')); at = 12

    def take(n): nonlocal at; a = b[at:at + n].astype(np.int64) | b[at + n:at + 2 * n].astype(np.int64) << 8; at += 2 * n; return a
    style, many, ago = take(F), take(F), take(C); s = np.stack([take(U) for _ in range(3)], 1); s = np.where(s & 1, -(s + 1 >> 1), s >> 1); assert at == len(b)
    faces = np.array([r[4] for r in d['list']]); corner = np.r_[0, np.cumsum(many)]; first = corner[np.r_[0, np.cumsum(faces)[:-1]]]; new = np.cumsum(ago == 0); own = np.zeros(C, bool); own[first] = True   # the first corner of a building is always new
    s = np.cumsum(s, 0); start = new[first] - 1; base = np.where(start[:, None] > 0, s[start - 1], 0); s -= np.repeat(base, np.diff(np.r_[start, U]), 0); P = s[np.where(ago == 0, new - 1, new - ago)]
    out = np.empty(2 * F + 3 * C, np.int16); at = np.arange(F) * 2 + corner[:-1] * 3; out[at], out[at + 1] = style, many; at = np.arange(C) * 3 + np.repeat(np.arange(F) * 2 + 2, many)
    for k in range(3): out[at + k] = P[:, k]
    return out
