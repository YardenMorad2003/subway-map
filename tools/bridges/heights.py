"""How high every bridge deck is above the streets near it. The map's ground is flat, so the height of the land itself has to be taken away.

usage: python3 tools/bridges/heights.py WORK site/data      (after scan.py)

Writes to WORK: street.pkl, the height of the streets' ground on a grid of 20 m wherever there are decks; deck.npz, the points of the decks (x, y, z above the sea, h above the streets) and of the
towers; prof.pkl, the highways, bridges and ramps of the street plan as places 8 m apart; land.pkl, the map's land.
"""
import json
import pickle
import re
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree

W, SITE = sys.argv[1:3]
RAISED = re.compile(r'tunnel|bridge|brg|expressway|expwy|viaduct|thruway|turnpike|parkway|pkwy|highway|hwy|drive$|fdr|ramp|exit|entrance|bqe|deegan|br$', re.I)


def along(c, step):
    """Places along a line."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(round(s[-1] / step)) + 1)); return s, t, np.c_[np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])]


land = []
for p in json.load(open(f'{SITE}/base.json'))['land']: r = [np.cumsum(np.array(q).reshape(-1, 2), 0) / 10 for q in p if len(q) > 5]; land.append(shapely.make_valid(shapely.Polygon(r[0], r[1:])))
land = shapely.union_all(land); pickle.dump(land, open(f'{W}/land.pkl', 'wb')); shapely.prepare(land)
Z = [np.load(f'{W}/pts/{i}.npz') for i in range(4)]; deck, ground = (np.concatenate([z[k] for z in Z]).astype(float) for k in ('deck', 'ground')); up = np.concatenate([z['up'] for z in Z]); G, P = pickle.load(open(f'{W}/ts.pkl', 'rb')); T = shapely.STRtree(G)

# --- the ground of ordinary streets, and the water at 0
pts = np.concatenate([along(c, 8)[2] for v in json.load(open(f'{SITE}/streets.json')).values() for _, name, *q in v if not (name and RAISED.search(name)) for c in [np.cumsum(np.array(q).reshape(-1, 2), 0) / 10] if np.hypot(*np.diff(c, axis=0).T).sum() > 1])
pts = np.delete(pts, np.unique(T.query(shapely.points(pts), predicate='dwithin', distance=6)[0]), 0); d, i = cKDTree(ground[:, :2]).query(pts, k=5, distance_upper_bound=9); ok = np.isfinite(d[:, 2]); pts = pts[ok]; z = np.array([np.median(ground[b[np.isfinite(a)], 2]) for a, b in zip(d[ok], i[ok])])
water = np.stack(np.meshgrid(np.arange(-24000, 22000, 40), np.arange(-27000, 21500, 40)), -1).reshape(-1, 2).astype(float); water = water[~shapely.contains_xy(land, *water.T)]; water = water[np.isfinite(cKDTree(deck[::20, :2]).query(water, distance_upper_bound=400)[0])]
at = np.r_[np.c_[pts, z], np.c_[water, np.zeros(len(water))]]; trust = np.r_[np.ones(len(pts)), np.full(len(water), 2.)]; tree = cKDTree(at[:, :2])
def street(q): d, i = tree.query(q, k=48); w = trust[i] * np.exp(-(d / 45) ** 2 / 2) + trust[i] * 1e-3 / (1 + (d / 60) ** 4); return (w * at[i, 2]).sum(1) / w.sum(1)
key = np.unique(np.floor(deck[:, :2] / 20).astype(int), axis=0); v = np.concatenate([street(key[a:a + 100000] * 20. + 10) for a in range(0, len(key), 100000)]); pickle.dump((key, v), open(f'{W}/street.pkl', 'wb')); look = {tuple(k): x for k, x in zip(key.tolist(), v)}
np.savez(f'{W}/deck.npz', p=np.c_[deck, deck[:, 2] - np.array([look[tuple(q)] for q in np.floor(deck[:, :2] / 20).astype(int).tolist()])].astype(np.float32), up=up)

# --- highways, bridges and ramps of the street plan
S = []
for f in json.load(open(f'{W}/raw/inkn.geojson'))['features']:
    if f['properties']['rw_type'] not in ('2', '3', '9'): continue   # highway, bridge, ramp
    for c in f['geometry']['coordinates']:
        c = np.array(c)[:, :2]; c = np.c_[(c[:, 0] + 73.95) * 84478, (c[:, 1] - 40.73) * 111049]; s, t, q = along(c, 8)
        if s[-1] >= 2: S.append(dict(c=c, s=s, q=q, t=t, **{k: f['properties'][k] for k in ('full_street_name', 'rw_type', 'from_level_code', 'to_level_code', 'number_travel_lanes', 'streetwidth', 'trafdir', 'physicalid')}))
pickle.dump(S, open(f'{W}/prof.pkl', 'wb')); print(len(deck), 'points on decks,', len(S), 'stretches of road')
