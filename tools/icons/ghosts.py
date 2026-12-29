"""Takes away "houses" that are not there: ghosts.json lists pools, ball courts, lawns, playgrounds, highway lanes, tracks and empty lots that the second source of outlines (Overture) has as buildings.

usage: python3 tools/icons/ghosts.py site/data      after clear.py; safe to run again

How they were found: of all outlines in the five boroughs that the city's own records lack and that are over 400 m2, or over 150 m2 and 8 m high, those that rise less than 1.8 m above the ground beside them in the city's laser scan of 2017
(218 and 157), looked at one by one on the city's aerial photo of 2024. Most are houses built since. Listed is only what is plainly something else; lots that are empty, a parking lot or a building site in 2024 were left out then, because a new house may stand there by now.
Since the night of December 29, 2026 those of Manhattan and the Bronx are on the list, too ("empty lot"): of 630 outlines there that are over 70 m2 and 9 m high and have no house on the city's list of today, 236 are gone in its photos of 2022 and 2024, a
tower of 143 m beside the United Nations among them. What was built since is on the city's list, and missing.py adds it. In Brooklyn, Queens and Staten Island only those were looked at that the scan of 2017 has no house for either: 87 of 227 are listed.
Each row: what is there, the height the map gave it, its outline in map metres.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from clear import far, near

if __name__ == '__main__':
    site = sys.argv[1]; marks = shapely.buffer(np.array([shapely.Polygon(p) for _, _, p in json.load(open(f'{HERE}/ghosts.json'))]), .5, join_style='mitre'); places = near(site, marks)
    if places:
        with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(places, t); t.flush(); subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, stdout=subprocess.DEVNULL)
    print(len(marks), 'ghosts;', len(places), 'taken out of d/,', len(near(site, marks)), 'left there,', far(site, marks, 'm'), 'out of m/,', far(site, marks, 'f'), 'out of f/')
