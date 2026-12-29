#!/bin/sh
# Harbours, rail yards, airports, power stations: writes site/data/works.json and takes the houses that stood in for oil tanks out of the city's shapes.
#   tools/works/fetch.sh WORK site/data      needs python3 with osmium, numpy, scipy, shapely and pillow, and node; an hour and a half, much of it loading aerial photos (kept in $TILES)
set -e; HERE="$(cd "$(dirname "$0")" && pwd)"; W="$1"; SITE="$(cd "$2" && pwd)"; mkdir -p "$W"
[ -f "$W/NewYork.osm.pbf" ] || curl -L -o "$W/NewYork.osm.pbf" https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf
python3 "$HERE/extract.py" "$W/NewYork.osm.pbf" "$W/osm.json"
python3 "$HERE/boxes.py" "$W/boxes.json"; python3 "$HERE/trains.py" "$W/osm.json" "$W/trains.json"; python3 "$HERE/buses.py" "$W/osm.json" "$W/buses.json"; python3 "$HERE/trailers.py" "$W/osm.json" "$SITE" "$W/trailers.jsonl"
python3 "$HERE/pack.py" "$W/osm.json" "$W/boxes.json" "$W/trains.json" "$W/buses.json" "$W/trailers.jsonl" "$SITE"; python3 "$HERE/ashore.py" "$SITE"; python3 "$HERE/clear.py" "$SITE"
