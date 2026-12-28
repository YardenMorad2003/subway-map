#!/bin/sh
# Reads the colours of the city's walls from leaning federal photos, and gives every building its colours: site/data/looks.json, and what shapes/pack.py needs.
# usage: sh tools/walls/fetch.sh site/data      after tools/shapes/roofs.py and tools/photo/fetch.sh, whose $PHOTO_WORK it shares. About 3 GB of photos and an hour on 4 cores.
# Needs numpy pandas shapely scipy numba opencv-python-headless rasterio scikit-learn
set -e
export PHOTO_WORK="${PHOTO_WORK:-/tmp/w}"; W="$PHOTO_WORK/walls"; D=$(dirname "$0"); mkdir -p "$W"
[ -s "$W/streets.csv" ] || curl -fsSG --retry 4 -o "$W/streets.csv" https://data.cityofnewyork.us/resource/inkn-q76z.csv --data-urlencode '$limit=200000' --data-urlencode '$select=the_geom,full_street_name,rw_type'
all() { for i in 0 1 2 3; do python3 "$@" $i 4 & done; wait; }
all "$D/naip.py"; python3 "$D/streets.py"; all "$D/lean.py" score; python3 "$D/lean.py" fit; all "$D/sun.py" score; python3 "$D/sun.py" fit; all "$D/sample.py"; python3 "$D/colours.py" "$1"; python3 "$D/true.py" "$1"
[ -s "$PHOTO_WORK/raw/nycha.json" ] || curl -fsSG --retry 4 -o "$PHOTO_WORK/raw/nycha.json" https://data.cityofnewyork.us/resource/phvi-damg.geojson --data-urlencode '$limit=5000'
# then, once tools/shapes/pack.py and tools/windows/facts.py have run: python3 tools/walls/again.py FACTS site/data TABLE && python3 tools/walls/put.py TABLE site/data
