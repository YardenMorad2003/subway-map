#!/usr/bin/env python3
"""Asks live.mjs for pictures.   go.py '{"reload": 1, "eval": "code run first", "views": [[x, y, h, D, az, polar], ...], "out": "/tmp/a", "after": "code whose value is printed"}'

A view looks at the place (x, y) of the map, h metres up, from D metres away; az 0 is a camera to the south, positive to the east; polar 1.0 looks down steeply, 1.5 almost along the ground.
One view is saved as OUT.jpg, several as OUT0.jpg, OUT1.jpg, ... Prints how many triangles and draw calls each took, and errors of the page. "reload" loads the page anew, after a change to the code.
"""
import json
import os
import sys
import time

d = os.environ.get('LIVE', '/tmp/live').rstrip('/') + '/'; n = str(time.time_ns()); start = time.time()
open(d + 'in/' + n + '.tmp', 'w').write(json.dumps(json.loads(sys.argv[1]))); os.rename(d + 'in/' + n + '.tmp', d + 'in/' + n + '.json')
while not os.path.exists(d + 'out/' + n + '.txt'):
    time.sleep(.1)
    if time.time() - start > float(os.environ.get('T', '110')): sys.exit('no answer yet')
print(open(d + 'out/' + n + '.txt').read(), round(time.time() - start, 1), 's')
