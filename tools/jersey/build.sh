#!/bin/bash
# Builds New Jersey's streets: downloads what is needed (once, about 230 MB) and changes site/data/g/, o/, v/ and index.json. About six minutes. May be run again.
#   bash tools/jersey/build.sh WORK site/data      (needs numpy, scipy, numba, opencv, shapely, osmium, pandas, pyproj and pillow for Python, and node)
set -e; W=$1; S=$2; T=$(cd "$(dirname "$0")/.." && pwd)
python3 $T/jersey/fetch.py $W; python3 $T/jersey/streets.py $W; python3 $T/streets/lines.py $W $(cat $W/cells.txt); mv $W/lines_some.pkl $W/lines.pkl
python3 $T/jersey/pack.py $W $S; python3 $T/jersey/things.py $W $S
node $T/life/far.mjs; python3 $T/life/jersey.py $S          # cars from the air, taken from the same streets
node $T/streets/check.mjs --fix $(cat $W/cells.txt) | tail -1    # nothing stands in the road
python3 $T/jersey/signs.py $W $S    # last, because names hang on the signals where those stand now
