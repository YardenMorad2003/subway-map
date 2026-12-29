#!/usr/bin/env python3
"""Collects central-outlines.json for central.py from OpenStreetMap.

usage: python3 tools/grounds/central_gather.py WORK      (needs numpy and shapely)
WORK/*.osm are pieces of OpenStreetMap that cover Central Park, from https://api.openstreetmap.org/api/0.6/map?bbox=west,south,east,north:
50 pieces of 0.0067 by 0.00365 degrees from -73.9825, 40.7640 on, one a second. Data © OpenStreetMap contributors, ODbL.
"""
import json, os, sys
import numpy as np, shapely
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osm import everything

HOUSES = {'loeb boathouse': 'r3698871', 'dairy': 'w265347588', 'tavern': 'r7459068', 'kerbs boathouse': 'w278361404', 'chess house': 'w265347597', 'swedish cottage': 'w278363049', 'ladies pavilion': 'w221918229', 'cop cot': 'w385442739', 'summerhouse': 'w265347587', 'blockhouse': 'w39243913', 'mineral springs': 'w265347585', 'imagine': 'w958999496'}
SPANS = {'pinebank arch': 'w44225587', 'bridge 24': 'w387346301', 'bridge 27': 'w179679732', 'bridge 28': 'w179679731', 'glade arch': 'w426324897', 'ramble arch': 'w700608371', 'ramble rustic': 'w45782052'}   # footbridges, as lines
DECKS = {'willowdell': 'w385460484', 'denesmouth': 'w385460490', 'greengap': 'w385461446', 'winterdale': 'w388310491', 'trefoil': 'w1120999154', 'springbanks': 'w387351393', 'glen span': 'w387386578', 'huddlestone': 'w1121218991'}   # a drive on an arch, as outlines
PARK = shapely.Polygon([[-2545, 4215], [-1870, 3835], [75, 7305], [-600, 7685]]).buffer(-8)
short = lambda g, x=0., y=0.: np.round(shapely.get_coordinates(g)[:-1] - (x, y), 1).tolist()

if __name__ == '__main__':
    E = everything(sys.argv[1]); out = dict(houses={}, spans={}, decks={}, rocks=[])
    for kind, l in (('houses', HOUSES), ('decks', DECKS)):
        for k, i in l.items(): t, g = E[i]; g = max(shapely.get_parts(g), key=lambda q: q.area); g = shapely.Polygon(g.exterior); c = g.centroid; out[kind][k] = dict(x=round(c.x, 1), y=round(c.y, 1), ring=short(g, c.x, c.y), **({'high': float(t['height'])} if 'height' in t else {}))
    for k, v in out['decks'].items():   # which way the drive runs over it
        g = shapely.Polygon(np.add(v['ring'], (v['x'], v['y']))); best = max(((shapely.intersection(l, g), l) for t, l in E.values() if 'bridge' in t and 'highway' in t and l.geom_type == 'LineString' and l.intersects(g)), key=lambda q: q[0].length, default=None)
        if best: c = shapely.get_coordinates(best[1]); d = c[-1] - c[0]; v['way'] = np.round(d / np.hypot(*d), 3).tolist()
    for k, i in SPANS.items(): out['spans'][k] = np.round(shapely.get_coordinates(E[i][1])[[0, -1]], 1).tolist()
    for i, (t, g) in sorted(E.items()):
        if t.get('natural') == 'bare_rock' and g.geom_type == 'Polygon' and g.area > 30 and PARK.contains(g.centroid): out['rocks'].append(dict(ring=short(shapely.simplify(shapely.Polygon(g.exterior), .8)), **({'name': t['name']} if 'name' in t else {})))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'central-outlines.json'), 'w'), separators=(',', ':')); print({k: len(v) for k, v in out.items()})
