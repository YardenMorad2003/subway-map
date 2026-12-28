#!/usr/bin/env python3
"""Packs where the stairs and lifts of elevated subway stations meet the street.   python3 tools/trains/stairs.py DOORS_JSON site/data

DOORS_JSON is the MTA's list of entrances: https://data.ny.gov/resource/i9wp-a4ja.json?$limit=5000 (State of New York open data).
Writes site/data/stairs.json: for each station id a flat list of kind, x, y in tenths of a metre from the station; kind 0 = stairs or escalator, 1 = lift, 2 = station house at street level.
Measured: the places. Which way the stairs climb is worked out in site/js/viaduct.js.
"""
import json
import re
import sys

doors, site = json.load(open(sys.argv[1])), sys.argv[2]; net = json.load(open(site + '/network.json')); high = {s[0]: s for s in net['stations'] if s[4] > 4}; out = {}
for e in doors:
    ids = [i for i in re.split(r'\W+', e['gtfs_stop_id']) if i in high]
    if not ids or 'entrance_longitude' not in e: continue
    s = high[ids[0]]; x = (float(e['entrance_longitude']) + 73.95) * 84478 - s[2] / 10; y = (float(e['entrance_latitude']) - 40.73) * 111049 - s[3] / 10; kind = e['entrance_type']
    out.setdefault(ids[0], []).extend([1 if kind == 'Elevator' else 0 if 'Stair' in kind and 'House' not in kind or kind == 'Escalator' else 2, round(x * 10), round(y * 10)])
json.dump(out, open(site + '/stairs.json', 'w'), separators=(',', ':')); print(len(out), 'stations,', sum(len(v) // 3 for v in out.values()), 'ways in')
